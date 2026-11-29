import io
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import wave
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine import Engine
from providers import Settings, Providers, StudioError
from server import Server, ROOT


def wav_bytes():
    out = io.BytesIO()
    with wave.open(out, 'wb') as handle:
        handle.setparams((1, 2, 48000, 0, 'NONE', 'not compressed'))
        handle.writeframes(b'\0' * 48000)
    return out.getvalue()


class FakeProviders:
    def __init__(self):
        self.settings = Settings(key='fixture-not-a-real-key')
        self.history = None
        self.transcriptions = 0
    def speak(self, text, target):
        target = target.with_suffix('.wav')
        target.write_bytes(wav_bytes())
        return target
    def followup(self, brief, turns):
        self.history = json.loads(json.dumps(turns))
        return 'TEST FIXTURE : quel exemple illustre ce que vous venez de dire ?'
    def transcribe(self, path):
        self.transcriptions += 1
        return 'TEST FIXTURE : ma réponse enregistrée.'


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.p = FakeProviders()
        self.brief = json.loads((ROOT / 'brief.json').read_text())
        self.e = Engine(self.temp.name, self.brief, self.p)
    def tearDown(self):
        self.temp.cleanup()
    def audio(self, s, aid='a'*32):
        return self.e.add_audio(s['id'], s['turns'][-1]['id'], aid, wav_bytes(), 'audio/wav')
    def test_no_key_guided_works_and_adaptive_refused(self):
        self.p.settings.key = ''
        s = self.e.create('guided')
        self.assertEqual(s['turns'][0]['origin'], 'prepared')
        self.assertTrue(s['turns'][0]['audio'])
        with self.assertRaises(StudioError): self.e.create('adaptive')
    def test_saved_audio_is_idempotent_and_retakes_survive(self):
        s = self.audio(self.e.create('guided'))
        s = self.audio(s)
        self.assertEqual(len(s['turns'][0]['answers']), 1)
        s = self.audio(s, 'b'*32)
        self.assertEqual(len(s['turns'][0]['answers']), 2)
        self.assertEqual(s['turns'][0]['selected'], 'b'*32)
        s = self.e.select(s['id'], s['turns'][0]['id'], 'a'*32)
        self.assertEqual(s['turns'][0]['selected'], 'a'*32)
    def test_webm_playback_derivative_keeps_original(self):
        import subprocess
        source=Path(self.temp.name)/'fixture.wav'; source.write_bytes(wav_bytes())
        webm=Path(self.temp.name)/'fixture.webm'
        subprocess.run(['ffmpeg','-v','error','-y','-i',str(source),'-c:a','libopus',str(webm)],check=True)
        s=self.e.create('guided')
        s=self.e.add_audio(s['id'],s['turns'][0]['id'],'c'*32,webm.read_bytes(),'audio/webm;codecs=opus')
        name=s['turns'][0]['answers'][0]['audio']
        playback=self.e.media(s['id'],name)
        self.assertEqual(playback.suffix,'.wav')
        self.assertEqual((self.e.folder(s['id'])/name).read_bytes(),webm.read_bytes())
        with wave.open(str(playback)) as handle:self.assertGreater(handle.getnframes(),0)
    def test_invalid_audio_is_not_saved(self):
        s = self.e.create('guided')
        with self.assertRaises(StudioError): self.e.add_audio(s['id'], s['turns'][0]['id'], 'a'*32, b'x'*1000, 'audio/wav')
        self.assertFalse(list(self.e.folder(s['id']).glob('louis-*')))
    def test_recording_survives_failed_cloud_request(self):
        s = self.audio(self.e.create('adaptive'))
        with patch.object(self.p, 'transcribe', side_effect=StudioError('offline', 503)):
            with self.assertRaises(StudioError): self.e.transcribe(s['id'], s['turns'][0]['id'])
        restored = self.e.load(s['id'])
        self.assertTrue(self.e.media(s['id'], restored['turns'][0]['answers'][0]['audio']).exists())
    def test_transcript_edits_preserve_original_and_selected_history(self):
        s = self.audio(self.e.create('adaptive'))
        tid = s['turns'][0]['id']
        s = self.e.transcribe(s['id'], tid)
        s = self.e.save_text(s['id'], tid, 'Une correction de mes propres mots.', 'a'*32)
        s = self.e.transcribe(s['id'], tid)
        self.assertEqual(self.p.transcriptions, 1)
        self.assertTrue(s['turns'][0]['answers'][0]['originalTranscript'].startswith('TEST FIXTURE'))
        s = self.e.next(s['id'], tid)
        self.assertEqual(self.p.history[0]['answers'][0]['text'], 'Une correction de mes propres mots.')
        self.assertEqual(s['turns'][1]['origin'], 'openai')
    def test_no_transcript_does_not_fabricate_followup(self):
        s = self.audio(self.e.create('adaptive'))
        with self.assertRaises(StudioError): self.e.next(s['id'], s['turns'][0]['id'])
        self.assertIsNone(self.p.history)
    def test_pause_and_stale_turn_do_not_accept_audio(self):
        s = self.audio(self.e.create('guided'))
        tid = s['turns'][0]['id']
        self.e.pause(s['id'])
        with self.assertRaises(StudioError): self.audio(s, 'b'*32)
        self.e.pause(s['id'])
        self.e.next(s['id'], tid)
        with self.assertRaises(StudioError): self.e.add_audio(s['id'], tid, 'b'*32, wav_bytes(), 'audio/wav')
    def test_four_questions_complete_and_export_real_files(self):
        s = self.e.create('guided')
        for i in range(4):
            s = self.audio(s, str(i)*32)
            s = self.e.next(s['id'], s['turns'][-1]['id'])
        self.assertEqual(s['status'], 'completed')
        with zipfile.ZipFile(io.BytesIO(self.e.export(s['id']))) as archive:
            self.assertIn('listening.wav', archive.namelist())
            self.assertEqual(len([n for n in archive.namelist() if n.startswith('audio/')]), 9)
            self.assertIn('transcription non fournie', archive.read('transcript.md').decode())
            with wave.open(io.BytesIO(archive.read('listening.wav')), 'rb') as handle:
                self.assertEqual(handle.getframerate(), 48000)
                self.assertGreater(handle.getnframes(), 48000)
    def test_path_traversal_and_unlisted_media_denied(self):
        with self.assertRaises(StudioError): self.e.load('../.env')
        s = self.e.create('guided')
        with self.assertRaises(StudioError): self.e.media(s['id'], 'session.json')
        with self.assertRaises(StudioError): self.e.media(s['id'], '../providers.py')
    def test_voice_failure_keeps_question(self):
        with patch.object(self.p, 'speak', side_effect=StudioError('voice offline')):
            s = self.e.create('guided')
        self.assertEqual(self.e.load(s['id'])['turns'][0]['question'], self.brief['questions'][0])
        self.assertEqual(s['turns'][0]['speechError'], 'voice offline')
    def test_partial_export_is_explicit(self):
        s = self.e.create('guided')
        self.e.save_text(s['id'], s['turns'][0]['id'], 'Texte uniquement.')
        with zipfile.ZipFile(io.BytesIO(self.e.export(s['id']))) as archive:
            self.assertIn('COPIE PARTIELLE', archive.read('LIRE-MOI.txt').decode())

    def test_completed_review_preserves_audio_and_transcript_history(self):
        s=self.audio(self.e.create('guided'))
        tid=s['turns'][0]['id']; sid=s['id']; path=self.e.folder(sid)/s['turns'][0]['answers'][0]['audio']
        original=path.read_bytes()
        self.e.transcribe(sid,tid); self.e.end(sid)
        s=self.e.save_text(sid,tid,'Texte corrigé.', 'a'*32)
        s=self.e.review(sid,tid,'a'*32)
        self.assertTrue(s['turns'][0]['answers'][0]['reviewedAt'])
        s=self.e.save_text(sid,tid,'Nouvelle correction.', 'a'*32)
        take=s['turns'][0]['answers'][0]
        self.assertIsNone(take['reviewedAt'])
        self.assertEqual(take['revisions'][-1]['text'],'Texte corrigé.')
        self.assertTrue(take['originalTranscript'].startswith('TEST FIXTURE'))
        self.assertEqual(path.read_bytes(),original)
        with self.assertRaises(StudioError):self.e.add_audio(sid,tid,'b'*32,wav_bytes(),'audio/wav')
        with self.assertRaises(StudioError):self.e.next(sid,tid)
        self.assertEqual(self.e.load(sid)['status'],'completed')

    def test_local_transcription_keeps_manual_text_no_cloud_fallback(self):
        s=self.audio(self.e.create('guided'));sid=s['id'];tid=s['turns'][0]['id']
        self.e.save_text(sid,tid,'Mes corrections manuelles.','a'*32)
        with patch.object(self.p,'transcribe_local',return_value='Texte machine.',create=True):
            s=self.e.transcribe(sid,tid,'local')
        a=s['turns'][0]['answers'][0]
        self.assertEqual(a['text'],'Mes corrections manuelles.')
        self.assertEqual(a['originalTranscript'],'Texte machine.')
        self.assertEqual(a['originalTranscriptSource'],'local')
        self.assertEqual(self.p.transcriptions,0)
        with self.assertRaises(StudioError):self.e.transcribe(sid,tid,'invalid')

    def test_six_question_pilot_is_frozen_per_session(self):
        political=json.loads((ROOT/'brief-politics.json').read_text())
        self.e.briefs['politics']=political
        first=self.e.create('guided');second=self.e.create('guided','politics')
        political['title']='Later edit'
        self.assertNotEqual(second['brief']['title'],political['title'])
        for i in range(6):second=self.e.next(second['id'],second['turns'][-1]['id'],skip=True)
        self.assertEqual(len(second['turns']),6)
        self.assertEqual(second['status'],'completed')
        self.assertEqual(self.e.load(first['id'])['brief']['maxQuestions'],4)
        with self.assertRaises(StudioError):self.e.create('guided','missing')

    def test_balanced_export_keeps_original_and_reports_processing(self):
        s=self.audio(self.e.create('guided')); self.e.end(s['id'])
        raw=self.e.folder(s['id'])/s['turns'][0]['answers'][0]['audio']
        before=raw.read_bytes()
        with zipfile.ZipFile(io.BytesIO(self.e.export(s['id'],balanced=True))) as z:
            self.assertIn('listening-balanced.wav',z.namelist())
            self.assertIn('listening.wav',z.namelist())
            report=json.loads(z.read('audio-processing.json'))
            self.assertEqual(report['profile']['truePeakDBTP'],-1.5)
            self.assertEqual(z.read('audio/'+raw.name),before)
        self.assertEqual(raw.read_bytes(),before)

    def test_audio_approval_independent_of_transcript(self):
        s=self.audio(self.e.create('guided'));sid=s['id'];tid=s['turns'][0]['id']
        s=self.e.review(sid,tid,'a'*32,'audio')
        stamp=s['turns'][0]['answers'][0]['audioReviewedAt']
        self.assertTrue(stamp)
        s=self.e.transcribe(sid,tid)
        self.assertEqual(s['turns'][0]['answers'][0]['audioReviewedAt'],stamp)
        self.assertIsNone(s['turns'][0]['answers'][0]['reviewedAt'])
        s=self.e.notes(sid,tid,'a'*32,'Ma suite écrite exacte.')
        self.assertNotIn('suite écrite',s['turns'][0]['answers'][0]['text'])
        with zipfile.ZipFile(io.BytesIO(self.e.export(sid))) as z:
            self.assertIn('Note éditoriale',z.read('transcript.md').decode())
            self.assertIn('Ma suite écrite exacte.',z.read('transcript.md').decode())

    def test_completed_continuation_preserved_selected_and_exported(self):
        s=self.audio(self.e.create('guided'));sid=s['id'];tid=s['turns'][0]['id']
        original=(self.e.folder(sid)/s['turns'][0]['answers'][0]['audio']).read_bytes()
        self.e.transcribe(sid,tid);self.e.review(sid,tid,'a'*32,'audio');self.e.end(sid)
        s=self.e.add_audio(sid,tid,'b'*32,wav_bytes(),'audio/wav',parent='a'*32)
        s=self.e.add_audio(sid,tid,'b'*32,wav_bytes(),'audio/wav',parent='a'*32)
        a=s['turns'][0]['answers'][0]
        self.assertEqual(len(a['continuations']),1)
        self.assertEqual(s['status'],'completed')
        self.assertEqual(s['turns'][0]['selected'],'a'*32)
        self.assertIsNone(a['audioReviewedAt']);self.assertTrue(a['transcriptStale'])
        with self.assertRaises(StudioError):self.e.review(sid,tid,'a'*32)
        self.assertEqual((self.e.folder(sid)/a['audio']).read_bytes(),original)
        self.assertTrue(self.e.media(sid,a['continuations'][0]['audio']).exists())
        def duration():
            with zipfile.ZipFile(io.BytesIO(self.e.export(sid))) as z:
                self.assertIn('audio/'+a['continuations'][0]['audio'],z.namelist())
                with wave.open(io.BytesIO(z.read('listening.wav'))) as audio:return audio.getnframes()/audio.getframerate()
        included=duration()
        s=self.e.transcribe(sid,tid)
        self.assertFalse(s['turns'][0]['answers'][0]['transcriptStale'])
        self.assertIn('[Suite enregistrée]',s['turns'][0]['answers'][0]['text'])
        self.e.continuation(sid,tid,'a'*32,'b'*32,False)
        self.assertAlmostEqual(included-duration(),0.9,places=2)
        with self.assertRaises(StudioError):self.e.add_audio(sid,tid,'c'*32,wav_bytes(),'audio/wav',parent='missing')

    def test_five_minute_audio_is_not_truncated_at_old_limit(self):
        audio=io.BytesIO()
        with wave.open(audio,'wb') as w:
            w.setparams((1,2,8000,0,'NONE','not compressed'));w.writeframes(b'\0'*8000*2*190)
        s=self.e.create('guided',max_seconds=300);tid=s['turns'][0]['id']
        s=self.e.add_audio(s['id'],tid,'a'*32,audio.getvalue(),'audio/wav')
        self.assertEqual(s['turns'][0]['answers'][0]['duration'],190)
        with zipfile.ZipFile(io.BytesIO(self.e.export(s['id']))) as z:
            with wave.open(io.BytesIO(z.read('listening.wav'))) as w:self.assertGreater(w.getnframes()/w.getframerate(),190)
        shorter=self.e.create('guided',max_seconds=180)
        with self.assertRaises(StudioError):self.e.add_audio(shorter['id'],shorter['turns'][0]['id'],'b'*32,audio.getvalue(),'audio/wav')
        with self.assertRaises(StudioError):self.e.create('guided',max_seconds=900)

    def test_local_followup_without_cloud_key_and_failure_keeps_answer(self):
        self.p.settings.key=''
        with patch('providers.local_model_ready',return_value=True):s=self.e.create('local')
        sid=s['id'];tid=s['turns'][0]['id'];self.e.save_text(sid,tid,'Les citoyens doivent pouvoir contester une décision.')
        with patch.object(self.p,'followup_local',side_effect=StudioError('offline'),create=True):
            with self.assertRaises(StudioError):self.e.next(sid,tid)
        self.assertEqual(len(self.e.load(sid)['turns']),1)
        with patch.object(self.p,'followup_local',return_value='Qui doit examiner ce recours ?',create=True):s=self.e.next(sid,tid)
        self.assertEqual(s['turns'][1]['origin'],'ollama')
        self.assertIsNone(self.p.history)


class WireTests(unittest.TestCase):
    def test_prompt_and_payload_boundary(self):
        provider = Providers(Settings(key='fixture-secret'))
        response = {'status':'completed','output':[{'type':'message','content':[{'type':'output_text','text':json.dumps({'question':'Que signifie ce mot pour vous ?'})}]}]}
        turns=[{'question':'Votre idée ?', 'selected':'chosen', 'answers':[{'id':'old','text':'old take'}, {'id':'chosen','text':'Mes mots actuels.'}]}]
        with patch('providers.request_bytes', return_value=json.dumps(response).encode()) as send:
            question = provider.followup({'scope':'Le manuscrit est absent.'}, turns)
        payload=json.loads(send.call_args.args[1])
        self.assertFalse(payload['store'])
        self.assertNotIn('tools',payload)
        self.assertEqual(payload['input'][-1]['content'],'Mes mots actuels.')
        self.assertNotIn('fixture-secret',json.dumps(payload))
        self.assertIn('N’invente',payload['instructions'])
        self.assertEqual(question,'Que signifie ce mot pour vous ?')
    def test_refusal_incomplete_and_invalid_question_rejected(self):
        p=Providers(Settings(key='fixture'))
        for raw in ({'status':'incomplete'}, {'status':'completed','output':[]}, {'bad':True}):
            with patch('providers.request_bytes',return_value=json.dumps(raw).encode()):
                with self.assertRaises(StudioError): p.followup({},[])
    def test_empty_macos_output_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / 'speech'
            def fake_run(args, **kwargs):
                if args[0].endswith('ffmpeg'):
                    with wave.open(args[-1], 'wb') as w:
                        w.setparams((1, 2, 48000, 0, 'NONE', 'not compressed'))
            with patch('providers.subprocess.run', side_effect=fake_run), patch.object(Settings, 'public', return_value={'speech': True}):
                with self.assertRaises(StudioError): Providers(Settings(voice='macos')).speak('Bonjour.', target)
    def test_settings_never_expose_keys(self):
        public=Settings(key='secret',eleven_key='private').public()
        self.assertNotIn('secret',json.dumps(public))
        self.assertNotIn('private',json.dumps(public))

    def test_local_payload_has_no_credentials_and_ignores_notes(self):
        p=Providers(Settings(key='must-not-leak'))
        turns=[{'question':'Qui décide ?', 'selected':'a', 'answers':[{'id':'a','text':'Les citoyens.','editorialNote':'SECRET NOTE'}]}]
        with patch('providers.local_model_ready',return_value=True),patch('providers.local_request',return_value={'done':True,'message':{'content':'{"question":"Comment les choisir ?"}'}}) as send:
            p.followup_local({'title':'Politique'},turns)
        payload=json.dumps(send.call_args.args[1])
        self.assertNotIn('must-not-leak',payload);self.assertNotIn('SECRET NOTE',payload)
        self.assertIn('Les citoyens.',payload)
        self.assertNotIn('tools',send.call_args.args[1])

    def test_remote_ollama_model_is_not_local_ready(self):
        from providers import local_model_ready
        with patch('providers.local_request',side_effect=[{'models':[{'name':'remote:4b','size':5000000}]},{'remote_host':'https://example.com'}]):
            self.assertFalse(local_model_ready('remote:4b'))
        with patch('providers.local_request') as call:
            self.assertFalse(local_model_ready('example:cloud'));call.assert_not_called()


class HTTPTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.server=Server(('127.0.0.1',0),Engine(self.temp.name,json.loads((ROOT/'brief.json').read_text()),FakeProviders()))
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.url=f'http://127.0.0.1:{self.server.server_port}'
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join();self.temp.cleanup()
    def test_origin_content_type_private_files(self):
        for path in ('/.env','/data/session.json','/providers.py'):
            with self.assertRaises(HTTPError) as e: urlopen(self.url+path)
            self.assertEqual(e.exception.code,404)
        req=Request(self.url+'/api/sessions',data=b'{"mode":"guided"}',headers={'Content-Type':'application/json','Origin':'https://evil.example'})
        with self.assertRaises(HTTPError) as e: urlopen(req)
        self.assertEqual(e.exception.code,403)
        req=Request(self.url+'/api/sessions',data=b'{}',headers={'Content-Type':'text/plain','Origin':self.url})
        with self.assertRaises(HTTPError) as e: urlopen(req)
        self.assertEqual(e.exception.code,415)
    def test_create_resume_and_microphone_policy(self):
        req=Request(self.url+'/api/sessions',data=b'{"mode":"guided"}',headers={'Content-Type':'application/json','Origin':self.url})
        with urlopen(req) as r: s=json.load(r)
        with urlopen(self.url+'/api/sessions/'+s['id']) as r:
            self.assertEqual(json.load(r)['id'],s['id'])
            self.assertEqual(r.headers['Permissions-Policy'],'camera=(), microphone=(self), geolocation=()')
    def test_busy_and_bad_host(self):
        self.server.busy.acquire()
        try:
            req=Request(self.url+'/api/sessions',data=b'{"mode":"guided"}',headers={'Content-Type':'application/json','Origin':self.url})
            with self.assertRaises(HTTPError) as e:urlopen(req)
            self.assertEqual(e.exception.code,409)
        finally:self.server.busy.release()
        with self.assertRaises(HTTPError) as e:urlopen(Request(self.url+'/api/status',headers={'Host':'evil.example'}))
        self.assertEqual(e.exception.code,403)

    def test_completed_review_http_and_briefs(self):
        with urlopen(self.url+'/api/briefs') as response:self.assertIn('book',json.load(response))
        def post(action,data):
            with urlopen(Request(self.url+action,data=json.dumps(data).encode(),headers={'Content-Type':'application/json','Origin':self.url})) as response:return json.load(response)
        s=post('/api/sessions',{'mode':'guided','pilot':'book'});base='/api/sessions/'+s['id'];tid=s['turns'][0]['id']
        s=post(base+'/text',{'turn':tid,'text':'Réponse à vérifier.'});aid=s['turns'][0]['selected']
        post(base+'/end',{})
        post(base+'/text',{'turn':tid,'take':aid,'text':'Réponse corrigée.'})
        s=post(base+'/review',{'turn':tid,'take':aid})
        self.assertTrue(s['turns'][0]['answers'][0]['reviewedAt'])
        self.assertEqual(s['status'],'completed')

    def test_slow_audio_download_does_not_block_navigation(self):
        import socket
        e=self.server.engine;s=e.create('guided')
        path=e.folder(s['id'])/s['turns'][0]['audio']
        path.write_bytes(wav_bytes()*500)
        client=socket.create_connection(('127.0.0.1',self.server.server_port),timeout=2)
        try:
            request=f"GET /api/sessions/{s['id']}/media/{path.name} HTTP/1.1\r\nHost: 127.0.0.1:{self.server.server_port}\r\n\r\n"
            client.sendall(request.encode());client.recv(256)
            with urlopen(self.url+'/api/sessions',timeout=2) as response:self.assertEqual(response.status,200)
        finally:client.close()


if __name__=='__main__':unittest.main()
