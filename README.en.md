# Interciel AI

**Understand, create and act with artificial intelligence.**

*[Version française](README.md)*

Interciel AI is **Louis Mono’s company project**. This repository brings together the first applications of a broader platform: tools for understanding rights, participating in society and creating conversations that put the human voice at their centre.

Development proceeds through local prototypes that can be tested in a browser. **Interciel Studio is the current priority.** Civic & Rights remains a full branch with four permanent entry points. Further branches will be introduced progressively.

## Applications

| Space | Available today |
| --- | --- |
| **Interciel Studio** | French interviews, voice recording, prepared or generated questions, transcription, review and audio export. |
| **Civic & Rights** | Know the Law, Raise a Concern, Law Changes and Public Consultations. The first source-based conversation focuses on Article 3 of the Italian Constitution. |
| **Inherited Jarvis engine** | Existing voice assistant and tools retained for gradual adaptation. These features are not all integrated into the new applications. |

These are **local prototypes**, not yet a public production platform. Each application’s guide documents its capabilities and limitations.

## Run from the repository

The current development machine already has a Python `.venv`. These commands use it directly; activation is unnecessary. A fresh clone requires an environment and the dependencies described in the application guides.

**Studio — interviews and review:**

```sh
.venv/bin/python apps/studio/server.py --port 8092
```

Open [Interciel Studio](http://127.0.0.1:8092). See the [Studio guide](apps/studio/README.md) for voice, models and exports.

**Civic & Rights — in another terminal:**

```sh
.venv/bin/python apps/civic/server.py --port 8089
```

Open [Civic & Rights](http://127.0.0.1:8089). If that port is occupied, use `--port 8090`. See the [Civic guide](apps/civic/README.md).

These addresses work on this computer. A narrow browser viewport tests the mobile layout; it does not make the server reachable from a separate phone.

## Studio: from recording to interview

- **Prepared questions:** a guided interview without generated follow-ups.
- **Local follow-ups:** Whisper transcription, Ollama question generation and Piper speech, with the required dependencies and models installed.
- **OpenAI follow-ups:** the configured model generates questions from selected transcripts. A configured key is not proof of access: the account needs model access and sufficient credit. Transcription and speech synthesis are independent choices.

Recording saves an answer without approving it automatically. In the review workspace:

1. Listen, then click **Approuver cette réponse audio** to approve the audio.
2. Transcribe or correct the words actually spoken, then click **Valider la transcription**. Typing “je valide” in the text does not approve anything.
3. Use **Enregistrer une suite** to record a missing ending. Written editorial notes remain separate from the voice.
4. Download the originals or the balanced listening copy, then listen to the result.

Each interview has its own question count: a two-question test is separate from the six-question political pilot. Original takes are retained; audio approval and transcript review are tracked separately.

## Repository and development

- [`apps/studio/`](apps/studio/README.md): creation and interview workspace.
- [`apps/civic/`](apps/civic/README.md): Civic & Rights application.
- [`INTERCIEL.md`](INTERCIEL.md): Civic development notes and verification commands.
- [`docs/interciel_baseline.md`](docs/interciel_baseline.md): inherited inventory and preservation baseline.
- `core/`, `jarvis/`, `tools/`, `desktop_agent/` and other inherited modules: retained capabilities to adapt as the project develops.

Check preservation of the **105 inherited tools**:

```sh
.venv/bin/python scripts/interciel_inventory.py --check
```

Secrets and private interview data belong in local files ignored by Git, not source code, screenshots or commits. Remote-provider modes transmit the data needed for the selected function; local and OpenAI modes remain distinct.

## Origins and inherited documentation

Interciel builds on [sosoj92’s jarvis-assistant-vocal](https://github.com/sosoj92/jarvis-assistant-vocal). Interciel names the company project and its new applications; “Jarvis” identifies the inherited engine and its technical references.

The complete earlier guides are preserved: [French Jarvis guide](README.jarvis.fr.md) · [English Jarvis guide](README.jarvis.en.md). They describe the inherited project and its prerequisites, including Windows; use the commands above for Interciel applications.

The original [MIT licence and copyright notice](LICENSE) are retained. Dependencies and models may carry separate licences; see the [Studio third-party notices](apps/studio/THIRD_PARTY.md).
