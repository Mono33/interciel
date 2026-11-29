"""Durable local interview sessions. Media stays outside the public asset directory."""
import copy
import io
import json
import re
import shutil
import subprocess
import threading
import time
import uuid
import zipfile
from pathlib import Path
from providers import StudioError

AUDIO_TYPES = {'audio/webm': '.webm', 'audio/mp4': '.m4a', 'audio/ogg': '.ogg',
               'audio/wav': '.wav', 'audio/x-wav': '.wav', 'audio/mpeg': '.mp3'}
ID = re.compile(r'^[a-f0-9]{32}$')


def valid_id(value):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise StudioError('Identifiant invalide.', 404)
    return value


def audio_info(path, max_seconds=300):
    probe = shutil.which('ffprobe')
    if not probe:
        raise StudioError('FFmpeg / ffprobe est nécessaire pour sauvegarder les prises.', 503)
    try:
        result = subprocess.run([probe, '-v', 'error', '-protocol_whitelist', 'file,pipe',
                                 '-format_whitelist', 'wav,mp3,mov,matroska,webm,ogg,aac,aiff,flac',
                                 '-show_entries', 'format=duration:stream=codec_type,duration', '-of', 'json', str(path)],
                                capture_output=True, check=True, timeout=15)
        data = json.loads(result.stdout)
        if not any(s.get('codec_type') == 'audio' for s in data['streams']):
            raise ValueError()
        duration = float(data.get('format', {}).get('duration') or next(
            (s['duration'] for s in data['streams'] if s.get('duration')), 0))
        # Some browser WebM files omit duration. Decode to a temporary PCM file to measure.
        if not duration:
            pcm = path.with_suffix('.probe.wav')
            try:
                convert(path, pcm, max_seconds + 6)
                import wave
                with wave.open(str(pcm), 'rb') as handle:
                    duration = handle.getnframes() / handle.getframerate()
            finally:
                pcm.unlink(missing_ok=True)
        if not 0.2 <= duration <= max_seconds + 5:
            raise StudioError(f'Une prise doit durer entre 0,2 seconde et {max_seconds // 60} minutes.')
        return round(duration, 3)
    except (subprocess.SubprocessError, ValueError, KeyError, OSError):
        raise StudioError('Audio invalide ou illisible. Conservez votre copie locale.') from None


def convert(source, target, max_seconds=None):
    subprocess.run([shutil.which('ffmpeg') or 'ffmpeg', '-v', 'error', '-y', '-protocol_whitelist', 'file,pipe',
                    '-format_whitelist', 'wav,mp3,mov,matroska,webm,ogg,aac,aiff,flac',
                    '-i', str(source), *(['-t', str(max_seconds)] if max_seconds else []), '-ar', '48000', '-ac', '1', '-c:a', 'pcm_s16le', str(target)],
                   capture_output=True, check=True, timeout=40)


class Engine:
    def __init__(self, root, brief, providers, briefs=None):
        self.root, self.brief, self.providers = Path(root), brief, providers
        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.briefs = briefs or {"book": brief}

    def folder(self, sid):
        return self.root / valid_id(sid)

    def load(self, sid):
        try:
            return json.loads((self.folder(sid) / 'session.json').read_text())
        except FileNotFoundError:
            raise StudioError('Entretien introuvable.', 404) from None

    def save(self, session):
        folder = self.folder(session['id'])
        temp = folder / 'session.tmp'
        temp.write_text(json.dumps(session, ensure_ascii=False, indent=2))
        temp.replace(folder / 'session.json')

    def public(self, session):
        return copy.deepcopy(session)

    def list_sessions(self):
        result = []
        for folder in self.root.iterdir():
            if folder.is_dir() and ID.fullmatch(folder.name):
                try:
                    s = self.load(folder.name)
                    result.append({**{k: s[k] for k in ('id', 'created', 'mode', 'status')}, 'title': s['brief']['title']})
                except (StudioError, ValueError, KeyError):
                    pass
        return sorted(result, key=lambda s: s['created'], reverse=True)[:40]

    def create(self, mode, pilot="book", max_seconds=300):
        if type(max_seconds) is not int or max_seconds not in {180, 300}:
            raise StudioError("Durée invalide : choisissez 3 ou 5 minutes.")
        if not isinstance(pilot, str) or pilot not in self.briefs:
            raise StudioError("Épisode inconnu.")
        brief = self.briefs[pilot]
        if mode not in {'guided', 'adaptive', 'local'}:
            raise StudioError('Mode invalide.')
        if mode == 'adaptive' and not self.providers.settings.key:
            raise StudioError('OpenAI n’est pas configuré. Le mode guidé reste disponible.', 503)
        if mode == 'local':
            from providers import local_model_ready
            if not local_model_ready(self.providers.settings.local_model):
                raise StudioError('Démarrez Ollama avec le modèle local configuré.', 503)
        sid = uuid.uuid4().hex
        self.folder(sid).mkdir(mode=0o700)
        s = {'id': sid, 'created': time.time(), 'mode': mode, 'status': 'active',
             'maxAnswerSeconds': max_seconds, 'localModel': self.providers.settings.local_model if mode == 'local' else None,
             'brief': copy.deepcopy(brief), 'turns': [], 'closing': None,
             'usage': {'followups': 0, 'transcriptions': 0, 'speech': 0}}
        self.add_question(s, s['brief']['questions'][0], 'prepared')
        return s

    def add_question(self, s, question, origin):
        turn = {'id': uuid.uuid4().hex, 'question': question, 'origin': origin, 'answers': [],
                'selected': None, 'audio': None, 'speechError': None, 'skipped': False}
        s['turns'].append(turn)
        self.save(s)  # Text survives a synthesis failure.
        self.speech(s, turn)

    def speech(self, s, turn):
        if turn.get('audio'):
            path = self.folder(s['id']) / turn['audio']
            if path.is_file() and path.stat().st_size > 100:
                return
            turn['audio'] = None
        if s['usage']['speech'] >= 12:
            raise StudioError('Limite de tentatives vocales atteinte pour cet entretien.', 429)
        s['usage']['speech'] += 1
        self.save(s)
        text = turn['question']
        if turn is s['turns'][0]:
            text = s['brief']['intro'] + ' ' + text
        try:
            path = self.providers.speak(text, self.folder(s['id']) / ('jarvis-' + turn['id']))
            turn['audio'] = path.name
            turn['voice'] = self.providers.settings.voice
            turn['speechError'] = None
        except StudioError as error:
            turn['speechError'] = str(error)
        self.save(s)

    def turn(self, s, tid):
        valid_id(tid)
        found = next((t for t in s['turns'] if t['id'] == tid), None)
        if found is None:
            raise StudioError('Question introuvable.', 404)
        return found

    def writable_turn(self, s, tid):
        turn = self.turn(s, tid)
        if s['status'] != 'active' or turn is not s['turns'][-1]:
            raise StudioError('Cette question est déjà close ou l’entretien est en pause.', 409)
        return turn

    def add_audio(self, sid, tid, aid, body, mime, parent=None):
        s = self.load(sid)
        t = self.turn(s, tid) if parent and s['status'] == 'completed' else self.writable_turn(s, tid)
        container = t['answers']
        base = None
        if parent:
            base = next((a for a in t['answers'] if a['id'] == parent and a.get('audio')), None)
            if not base:
                raise StudioError('Prise d’origine introuvable.', 404)
            container = base.setdefault('continuations', [])
        valid_id(aid)
        if any(a['id'] == aid for a in container):
            return s  # Idempotent retry after a lost HTTP response.
        if len(container) >= (4 if parent else 8):
            raise StudioError('Maximum de huit prises par question atteint.', 429)
        ext = AUDIO_TYPES.get(mime.split(';')[0])
        if not ext or not 100 <= len(body) <= 20_000_000:
            raise StudioError('Format ou taille audio non accepté.')
        name = 'louis-' + aid + ext
        path = self.folder(sid) / name
        if path.exists():
            raise StudioError('Identifiant audio déjà utilisé.', 409)
        path.write_bytes(body)
        try:
            duration = audio_info(path, s.get("maxAnswerSeconds", 180))
        except Exception:
            path.unlink(missing_ok=True)
            raise
        take = {'id': aid, 'audio': name, 'duration': duration, 'text': '', 'originalTranscript': None,
                'transcriptSource': None, 'savedAt': time.time()}
        container.append(take)
        if base:
            take['included'] = True
            base.setdefault('audioApprovals', []).append({'at': base.get('audioReviewedAt'), 'changedAt': time.time()})
            base['audioReviewedAt'] = None
            base['reviewedAt'] = None
            base['transcriptStale'] = True
        else:
            t['selected'] = aid
        self.save(s)
        return s

    def save_text(self, sid, tid, text, aid=None):
        if not isinstance(text, str) or len(text) > 12000:
            raise StudioError('Texte trop long (12 000 caractères maximum).')
        s = self.load(sid)
        t = self.turn(s, tid) if aid else self.writable_turn(s, tid)
        if aid:
            take = next((a for a in t['answers'] if a['id'] == aid), None)
            if take is None:
                raise StudioError('Prise introuvable.', 404)
        else:
            if not text.strip() or len(t['answers']) >= 8:
                raise StudioError('Saisissez une réponse; huit prises maximum.')
            take = {'id': uuid.uuid4().hex, 'audio': None, 'duration': 0, 'originalTranscript': None,
                    'savedAt': time.time(), 'transcriptSource': 'manual'}
            t['answers'].append(take)
        if take.get('text', '') != text.strip():
            take.setdefault('revisions', []).append({'text': take.get('text', ''), 'at': time.time(), 'reviewedAt': take.get('reviewedAt')})
            take['reviewedAt'] = None
        take['text'] = text.strip()
        take['transcriptSource'] = 'edited' if take.get('originalTranscript') is not None else 'manual'
        t['selected'] = take['id']
        self.save(s)
        return s

    def select(self, sid, tid, aid):
        s = self.load(sid)
        t = self.turn(s, tid)
        if not any(a['id'] == aid for a in t['answers']):
            raise StudioError('Prise introuvable.', 404)
        t['selected'] = aid
        self.save(s)
        return s

    def transcribe(self, sid, tid, source='openai'):
        if source not in {'openai', 'local'}:
            raise StudioError('Source de transcription invalide.')
        s = self.load(sid)
        t = self.turn(s, tid)
        take = next((a for a in t['answers'] if a['id'] == t['selected']), None)
        if not take or not take['audio']:
            raise StudioError('Enregistrez d’abord votre réponse.')
        if take.get('originalTranscript') is not None and not take.get('transcriptStale'):
            return s  # Do not overwrite corrections or bill a duplicate click.
        if s['usage']['transcriptions'] >= 12:
            raise StudioError('Limite de transcriptions atteinte pour cet entretien.', 429)
        s['usage']['transcriptions'] += 1
        self.save(s)
        path = self.folder(sid) / take['audio']
        transcriber = self.providers.transcribe_local if source == 'local' else self.providers.transcribe
        text = transcriber(path)
        for clip in take.get('continuations', []):
            if clip.get('included', True):
                text += '\n\n[Suite enregistrée]\n' + transcriber(self.folder(sid) / clip['audio'])
        if take.get('transcriptStale'):
            take.setdefault('revisions', []).append({'text': take.get('text', ''), 'at': time.time(), 'reviewedAt': take.get('reviewedAt')})
            take['text'] = ''
        take['transcriptStale'] = False
        # Keep any manually entered text; machine output is a separate immutable reference.
        take.setdefault('machineTranscripts', []).append({'text': text, 'source': source, 'at': time.time()})
        take.update(originalTranscript=take.get('originalTranscript') or text, transcriptSource=source if not take.get('text') else 'edited',
                    originalTranscriptSource=source, reviewedAt=None)
        if not take.get('text'):
            take['text'] = text
        self.save(s)
        return s

    def review(self, sid, tid, aid, kind="text"):
        if kind not in {"text", "audio"}:
            raise StudioError("Validation invalide.")
        s = self.load(sid)
        t = self.turn(s, tid)
        take = next((a for a in t['answers'] if a['id'] == aid), None)
        if not take or (kind == 'text' and (not take.get('text', '').strip() or take.get('transcriptStale'))) or (kind == 'audio' and not take.get('audio')):
            raise StudioError('Relisez et sauvegardez un texte avant de le valider.')
        take['reviewedAt' if kind == 'text' else 'audioReviewedAt'] = time.time()
        self.save(s)
        return s

    def notes(self, sid, tid, aid, text):
        if not isinstance(text, str) or len(text) > 12000:
            raise StudioError('Note invalide.')
        s = self.load(sid)
        t = self.turn(s, tid)
        take = next((a for a in t['answers'] if a['id'] == aid), None)
        if take is None:
            raise StudioError('Prise introuvable.', 404)
        take.setdefault('noteHistory', []).append({'text': take.get('editorialNote', ''), 'at': time.time()})
        take['editorialNote'] = text.strip()
        self.save(s)
        return s

    def continuation(self, sid, tid, aid, cid, included):
        if not isinstance(included, bool):
            raise StudioError('Sélection invalide.')
        s = self.load(sid)
        t = self.turn(s, tid)
        take = next((a for a in t['answers'] if a['id'] == aid), None)
        clip = next((c for c in (take or {}).get('continuations', []) if c['id'] == cid), None)
        if clip is None:
            raise StudioError('Suite introuvable.', 404)
        if clip.get('included', True) != included:
            clip['included'] = included
            take['audioReviewedAt'] = None
            take['reviewedAt'] = None
            take['transcriptStale'] = True
        self.save(s)
        return s

    def next(self, sid, tid, skip=False):
        s = self.load(sid)
        t = self.writable_turn(s, tid)
        take = next((a for a in t['answers'] if a['id'] == t['selected']), None)
        if not skip and not take:
            raise StudioError('Enregistrez ou saisissez une réponse, ou passez la question.')
        if not skip and s['mode'] in {'adaptive', 'local'} and (not take.get('text', '').strip() or take.get('transcriptStale')):
            raise StudioError('Transcrivez ou saisissez votre réponse avant la relance adaptative.')
        if len(s['turns']) >= s['brief'].get('maxQuestions', 4):
            return self.end(sid)
        if s['mode'] == 'guided':
            question, origin = s['brief']['questions'][len(s['turns'])], 'prepared'
        else:
            if s['usage']['followups'] >= 8:
                raise StudioError('Limite de relances atteinte pour cet entretien.', 429)
            s['usage']['followups'] += 1
            self.save(s)
            if s['mode'] == 'local':
                if s.get('localModel') != self.providers.settings.local_model:
                    raise StudioError('Le modèle local a changé depuis le début de cet entretien.', 409)
                question = self.providers.followup_local(s['brief'], s['turns'])
                origin = 'ollama'
            else:
                question = self.providers.followup(s['brief'], s['turns'])
                origin = 'openai'
        t['skipped'] = bool(skip)
        self.add_question(s, question, origin)
        return s

    def pause(self, sid):
        s = self.load(sid)
        if s['status'] == 'completed':
            raise StudioError('Entretien terminé.', 409)
        s['status'] = 'paused' if s['status'] == 'active' else 'active'
        self.save(s)
        return s

    def end(self, sid):
        s = self.load(sid)
        if s['status'] == 'completed':
            return s
        s['status'] = 'completed'
        s['closing'] = {'id': uuid.uuid4().hex, 'question': s['brief']['closing'], 'audio': None, 'speechError': None}
        self.save(s)
        self.speech(s, s['closing'])
        return s

    def media(self, sid, name):
        s = self.load(sid)
        names = {t['audio'] for t in s['turns']}
        names.update(a['audio'] for t in s['turns'] for a in t['answers'])
        names.update(c['audio'] for t in s['turns'] for a in t['answers'] for c in a.get('continuations', []))
        if s['closing']:
            names.add(s['closing']['audio'])
        if not name or name not in names:
            raise StudioError('Fichier introuvable.', 404)
        original = self.folder(sid) / name
        # Browser-produced WebM often lacks a duration/index. Preserve the original,
        # but serve a PCM listening derivative for predictable playback and seeking.
        if original.suffix == '.webm':
            playback = original.with_suffix('.playback.wav')
            if not playback.is_file():
                temporary = original.with_suffix('.playback.tmp.wav')
                try:
                    convert(original, temporary)
                    temporary.replace(playback)
                except (OSError, subprocess.SubprocessError):
                    temporary.unlink(missing_ok=True)
                    raise StudioError('Copie de lecture indisponible; le fichier original est sauvegardé.', 503) from None
            return playback
        return original

    def export(self, sid, balanced=False):
        s = self.load(sid)
        folder = self.folder(sid)
        lines = [f"# {s['brief']['title']}", '', 'Louis Mono × Jarvis — prototype',
                 f"Mode : {s['mode']}. Voix Jarvis synthétique. Statut : {s['status']}.", '',
                 'Les réponses appartiennent à l’auteur; les questions ne constituent pas un résumé vérifié du livre.', '',
                 '## Introduction', s['brief']['intro'], '']
        media, sequence, missing = set(), [], []
        for index, turn in enumerate(s['turns'], 1):
            lines += [f'## Question {index} — Jarvis ({turn["origin"]})', turn['question'], '']
            if turn['audio']:
                media.add(turn['audio']); sequence.append(turn['audio'])
            else:
                missing.append(f'Question {index}: voix Jarvis absente')
            selected = next((a for a in turn['answers'] if a['id'] == turn['selected']), None)
            for take in turn['answers']:
                if take['audio']:
                    media.add(take['audio'])
                media.update(c['audio'] for c in take.get('continuations', []))
            if selected:
                lines += [('Louis — texte validé :' if selected.get('reviewedAt') else 'Louis — texte à relire :'), selected.get('text') or '[Audio enregistré; transcription non fournie.]', '']
                if selected['audio']:
                    sequence.append(selected['audio'])
                    sequence.extend(c['audio'] for c in selected.get('continuations', []) if c.get('included', True))
                else:
                    missing.append(f'Question {index}: réponse texte sans audio')
                if selected.get('editorialNote'):
                    lines += ['Note éditoriale de Louis — distincte de la transcription audio :', selected['editorialNote'], '']
                if selected.get('transcriptStale'):
                    lines += ['[Transcription à actualiser après modification des suites audio.]', '']
            else:
                lines += ['[Sans réponse enregistrée.]', '']
                missing.append(f'Question {index}: sans réponse')
        if s['closing']:
            lines += ['## Conclusion — Jarvis', s['closing']['question']]
            if s['closing']['audio']:
                media.add(s['closing']['audio']); sequence.append(s['closing']['audio'])
        output = io.BytesIO()
        with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as archive:
            archive.writestr('session.json', json.dumps(s, ensure_ascii=False, indent=2))
            archive.writestr('transcript.md', '\n'.join(lines))
            for name in sorted(media):
                archive.write(folder / name, 'audio/' + name)
            note = 'Prises originales conservées. Copie d’écoute : prises sélectionnées dans l’ordre, pauses de 0,4 s ajoutées; pas une timeline temps réel ni un master normalisé.\n'
            if sequence and shutil.which('ffmpeg'):
                import tempfile, wave
                try:
                    with tempfile.TemporaryDirectory(dir=folder) as temp:
                        dest = Path(temp) / 'listening.wav'
                        with wave.open(str(dest), 'wb') as merged:
                            merged.setparams((1, 2, 48000, 0, 'NONE', 'not compressed'))
                            for index, name in enumerate(sequence):
                                wav = Path(temp) / f'{index}.wav'
                                convert(folder / name, wav)
                                with wave.open(str(wav), 'rb') as original:
                                    merged.writeframes(original.readframes(original.getnframes()))
                                merged.writeframes(b'\0' * 38400)
                        archive.write(dest, 'listening.wav')
                        if balanced:
                            from mastering import balanced_mix
                            polished, report = balanced_mix([folder / n for n in sequence], Path(temp))
                            archive.write(polished, 'listening-balanced.wav')
                            archive.writestr('audio-processing.json', json.dumps(report, indent=2))
                            note += 'Copie équilibrée supplémentaire : -19 LUFS mono, plafond -1,5 dBTP; mêmes prises et pauses, aucun retrait de mots.\n'
                except (OSError, subprocess.SubprocessError, wave.Error):
                    note += 'Échec du mixage : les pistes originales restent disponibles.\n'
            else:
                note += 'Copie d’écoute indisponible (pas d’audio ou FFmpeg absent).\n'
            if missing:
                note += 'COPIE PARTIELLE — éléments sans audio :\n' + '\n'.join(missing)
            note += '\nVoix locale de prototype : Piper / fr_FR-siwis-medium. Voir THIRD_PARTY.md pour les sources et attributions.\n'
            attribution = Path(__file__).parent / 'THIRD_PARTY.md'
            if attribution.is_file():
                archive.write(attribution, 'THIRD_PARTY.md')
            archive.writestr('LIRE-MOI.txt', note)
        return output.getvalue()
