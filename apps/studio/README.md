# Interciel Studio — first interview prototype

A local French interview workspace for Louis Mono, based on **De l’intelligence artificielle à l’intelligence vibratoire**. The author’s website confirms the title and lists a 2023 French publication. The manuscript was not supplied; the private ChatGPT conversation could not be retrieved. `brief.json` separates verified metadata from proposed editorial questions. No answers or book excerpts are invented.

## Run

From the repository root:

```sh
.venv/bin/python apps/studio/server.py --port 8092
```

Open http://127.0.0.1:8092 in a normal desktop browser. Use headphones. The microphone activates only after clicking **Enregistrer ma réponse** and granting browser permission. **Terminer ma réponse** saves the take. Each take can last up to three minutes; the five-minute episode target is guidance, not a forced cutoff. Keep the tab foregrounded while recording.

The four questions cover definition, a concrete example, the distinction between metaphor/experience/evidence, and the reader’s takeaway. Click the Jarvis audio player to listen. There is no automatic playback.

**Guided rehearsal:** fixed questions, local Piper speech, real microphone recording. No API key needed. Transcription is optional and can be entered manually. Fixed questions are explicitly labelled; they are not represented as adaptive AI.

**Adaptive interview:** the opening is prepared; up to three subsequent questions are generated from the selected answer transcripts with OpenAI. Transcribe the selected take or type/correct your own words before requesting a follow-up. Original transcriptions and edited text are stored separately. No voice cloning, invented author speech, autonomous research or inherited computer tools.

## Local speech

This machine already has `piper-tts` installed in the repository venv. A pinned French model has been downloaded to ignored `data/voices/`. To set it up again:

```sh
.venv/bin/python apps/studio/install_voice.py
```

This downloads approximately 63 MB from the public `rhasspy/piper-voices` repository and verifies published file checksums. It does not upload recordings. See `THIRD_PARTY.md` and the retained model card for provenance and licensing distinctions. This is a provisional French voice; it is not a final Jarvis voice decision.

`STUDIO_VOICE=piper` is the default. Optional adapters: `macos`, `elevenlabs`, `none`. macOS `say` was detected but produced empty files in this execution environment; empty output is now rejected rather than presented as usable audio. Piper was verified to generate non-silent speech.

FFmpeg and ffprobe must be available. Original browser audio is kept; WebM playback uses a WAV derivative because browser-created WebM can omit duration metadata.

## OpenAI setup

```sh
.venv/bin/python apps/studio/setup.py
```

Enter the key in the hidden terminal prompt, never in chat or frontend code. The script creates an owner-only, Git-ignored `apps/studio/.env`; it does not overwrite an existing file. Restart the server and reload the browser afterward.

Default text model: `gpt-6.1-sol`; setup also accepts `gpt-6-astra`. Transcription: `gpt-transcribe` through `/v1/audio/transcriptions`. No legacy singular `language` parameter is sent to that model. Provider keys are server-only. The Studio does not read Civic `.env`, inherited `config.yaml`, memories or credentials.

The OpenAI Responses request uses `store:false`, a bounded question schema and no tools. This is not a promise of zero provider retention. Textual conversation is transmitted only for adaptive follow-ups; selected audio only when **Transcrire avec OpenAI** is pressed. ElevenLabs, when explicitly configured, receives question text for speech. Local Piper sends neither question text nor recordings to a provider.

Live OpenAI and ElevenLabs behaviour remain unverified without credentials. Automated fixtures do not establish model quality, account access or costs. Per-episode attempt limits bound retries (8 follow-ups, 12 transcriptions, 12 speech attempts); there are no silent retries. These counts are not monetary spending caps.

## Saved data and recovery

`data/<session-id>/session.json` and audio files stay on this Mac, outside the public static directory and ignored by Git. The session stores the brief snapshot, question origins, take IDs, durations and selected takes. All takes are retained. The current question can be retaken; earlier questions remain in the history. Pause/resume and completed sessions survive a server restart.

A stopped recording is stored temporarily in IndexedDB before local upload. Failed uploads can be retried with the same take ID without duplicates, or downloaded. Successful uploads clear the browser recovery copy. Audio still being captured is in memory: a browser crash, sleep, tab closure or device interruption before stopping can lose the in-progress take. This is a prototype, not a broadcast recorder with continuous disk journaling. Browser private mode or unavailable IndexedDB prevents recording rather than silently promising recovery.

The server is loopback-only with strict Host/Origin checks, bounded inputs, serialized writes and no access logs. It is a single-user local preview, not an authenticated hosted service. Other local processes with your filesystem/account access can read recordings. No automatic cloud backup, deletion or publication is performed. Phone access over a network is not configured.

## Export

**Télécharger l’entretien (.zip)** includes:

- Original audio for Jarvis and all your saved takes.
- `session.json` with timestamps, selections and provenance.
- `transcript.md`, explicitly marking untranscribed or text-only answers.
- `listening.wav`, ordered selected takes at 48 kHz mono with 0.4-second gaps, when conversion succeeds.
- `LIRE-MOI.txt` and third-party attribution.

The listening copy is an assembly, not a continuous real-time timeline or normalized production master. Missing audio is explicitly listed as a partial export; typed text is never synthesized as Louis’s voice. Upsampling does not improve the original recording’s quality. The original recordings remain available even if assembly fails.

## Validation

```sh
.venv/bin/python -m unittest discover -s apps/studio/tests -v
```

**19 automated tests passed.** Checks cover real file validation/assembly, take idempotency, retakes, stale requests, paused sessions, recovery after provider failure, original transcript preservation, selected-answer context, missing-key states, path/origin boundaries, output parsing and rejection of empty macOS speech.

Browser verification in Edge confirmed the landing page, guided session creation, the opening audio, and recovery of the founder’s first recorded answer after a server restart. The founder initiated the microphone capture. No cloud transcription or live adaptive model call was performed. Mobile microphone recording and subjective voice quality require further user testing.

The existing Civic app and inherited Jarvis source files are unchanged. This implementation lives only under `apps/studio`; recordings and voice weights are not source files.


## Relecture et deuxième pilote — 28 novembre 2026

Un entretien terminé ouvre l’atelier de relecture : choix d’une réponse et d’une prise,
écoute, transcription locale ou OpenAI explicite, corrections, historique et validation.
Une correction invalide la validation précédente. Les transcriptions initiales et les
pistes originales sont conservées. La validation est celle de l’auteur, pas un fact-check.
Le bouton de transcription n’écrase pas un texte déjà corrigé.

Le sélecteur d’épisode propose le premier livre (4 questions, repère de 5 min) et
« IA, pouvoir et choix de société » (6 questions, repère de 8 min). Chaque entretien
conserve une copie de son brief. Modifier un brief ne réécrit pas les anciens entretiens.
Les sources contextuelles sont dans `brief-politics.json`; le manuscrit n’a pas été fourni.

La transcription locale utilise faster-whisper / Whisper small (français, CPU int8).
Modèle dans `data/models/whisper-small`, ignoré par Git. Source :
https://huggingface.co/Systran/faster-whisper-small/tree/536b0662742c02347bc0e980a01041f333bce120
(fichiers config.json, model.bin, tokenizer.json, vocabulary.txt). Aucune bascule
silencieuse vers le cloud. Installer `faster-whisper` dans le venv si absent.

L’export équilibré ajoute `listening-balanced.wav` et `audio-processing.json` à l’archive.
FFmpeg applique une normalisation mesurée par clip, puis sur l’assemblage mono :
-19 LUFS, plafond -1,5 dBTP, 48 kHz. Les silences entre clips restent de 0,4 s.
Aucun retrait de mots, aucune réduction de bruit et aucune modification des sources.
Les mesures effectives sont incluses; les signaux silencieux sont conservés sans gain.
Ce rendu est une copie d’écoute, pas une validation éditoriale ni une publication.

Les clés restent uniquement dans `.env` (0600, ignoré par Git). Une clé d’un autre
projet OpenAI conserve les droits et la facturation de ce projet. Configurée ne signifie
pas testée avec succès : le fournisseur peut refuser un appel pour crédits insuffisants.


## Mode adaptatif local, suites audio et validations séparées

Démarrer Ollama en local si nécessaire, puis Studio depuis la racine du dépôt :

```sh
OLLAMA_HOST=127.0.0.1:11434 OLLAMA_NO_CLOUD=1 ollama serve
# Dans un autre terminal :
.venv/bin/python apps/studio/server.py --port 8092
```

Si Ollama est déjà démarré, ne lancez pas un second serveur. Le sélecteur propose
« Entretien adaptatif local ». `STUDIO_LOCAL_MODEL` choisit un modèle déjà installé
(par défaut `gemma3:4b`). Studio vérifie sa présence et refuse les modèles distants.
Le connecteur utilise uniquement 127.0.0.1:11434, sans proxy, sans clé et sans repli cloud.
Le mode OpenAI reste une option explicite. Le choix de voix reste indépendant :
Piper est local; une voix ElevenLabs configurée utiliserait le cloud.

La boucle est volontairement contrôlée : enregistrer → transcrire sur ce Mac →
relire → demander une relance → écouter Jarvis. Le modèle reçoit les trois derniers
échanges au maximum (texte borné), pas les notes éditoriales, ni Civic ou les outils
Jarvis. Les relances locales portent l’origine `ollama`. Le modèle est figé dans
la session; un changement de configuration demande un nouvel entretien.

Les nouvelles sessions proposent 3 ou 5 minutes par prise (5 par défaut). Une
alerte visuelle et un compteur préviennent 30 secondes avant l’arrêt. Les sessions
anciennes conservent leur limite de 3 minutes. Les exports ne tronquent plus les
prises à l’ancienne limite de 185 secondes.

Dans un entretien terminé, « Enregistrer une suite » ajoute un clip à la prise
sélectionnée (4 suites maximum). Chaque suite peut être incluse/exclue sans être
supprimée. L’export conserve toutes les pistes et assemble les suites incluses
après leur prise d’origine. Il s’agit d’un ajout, pas d’un raccord éditorial sans
couture : réécouter le passage pour éviter une répétition. Le micro ne se déclenche
que sur clic; les nouvelles suites utilisent aussi la récupération IndexedDB.

Les validations sont séparées : `audioReviewedAt` approuve l’audio; `reviewedAt`
valide la transcription. `editorialNote` conserve les ajouts écrits et les exporte
comme notes, sans les transformer en voix. Une suite modifiée invalide la validation
de l’assemblage et marque la transcription à actualiser. Les anciens textes restent
conservés dans les révisions; la première transcription automatique reste intacte.

Vérification :

```sh
.venv/bin/python -m unittest discover -s apps/studio/tests -q
```

Le test réel local a utilisé une copie d’une réponse déjà enregistrée : Whisper,
Gemma 3 4B, puis Piper, avec le connecteur cloud désactivé pendant le test. Le test
ne remplace pas une nouvelle prise micro par l’auteur ni une écoute du raccord.
