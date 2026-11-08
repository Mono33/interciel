# Interciel development

The public Civic & Rights preview lives in **`apps/civic/`**. The inherited Jarvis code remains in place for later private Studio adaptation. They are separate applications: Civic imports no Jarvis modules, uses no Jarvis credentials and calls no desktop tools.

## Run the Civic preview

From the repository root, use the existing environment:

```sh
source .venv/bin/activate
python apps/civic/server.py --port 8089
```

Open **http://127.0.0.1:8089**. Keep the terminal open; Control-C stops the preview. The Civic app itself only needs Python 3.10+ standard library, so `python3 apps/civic/server.py --port 8089` also works without activating the environment. No API key, Node build, database or dependency installation is needed to run it.

Use a narrow browser window or responsive mode to test the mobile layout. This loopback preview is accessible only on this computer, not from a separate phone. If port 8089 is occupied, select a free port with `--port`. The older sibling preview on port 8088 is not the canonical application.

## Verify

From the repository root:

```sh
python3 scripts/interciel_inventory.py --check
cd apps/civic
python3 -m unittest discover -s tests -p 'test_*.py' -v
node --test tests/domain.test.js
```

The JavaScript test runner requires Node 22+. Node is only needed for those tests. The inventory must continue to show no inherited tool changes for this milestone. Its 105 tools are preserved in source; this does not mean all Windows-specific tools run on macOS.

## What to try

1. Explore all four permanent destinations on desktop and at 390 px / 320 px widths.
2. Enter “What does equality mean?” in the homepage composer. It searches existing topics; it does not call an AI model. Try an unknown topic to see its honest coverage limit.
3. Read Article 3, original text and authority context, and answer the reflection question.
4. Complete a **fictional** concern, edit the generated account, review it and download it. Editing requires a fresh review; no report is sent.
5. Switch destinations and return to the draft. Then clear the session and verify the draft and conversation disappear. Refresh also clears them.
6. Check the historical law-change example and consultation directory filters.

## Next backend decision

Keep a provider-neutral boundary for later OpenAI, Anthropic and Ollama adapters. The founder's first preference is their OpenAI API, with `gpt-6-astra` or `gpt-6.1-sol` as candidate model names. These are **recorded preferences, not verified API availability or configured model IDs**. Verify the account's available API model IDs, evaluate source-grounded responses and select an explicit model before connecting it. Do not infer API access from model names displayed in the Codex app.

No provider is connected in Civic at this milestone; no API keys are requested or added to frontend code. Future credentials belong in the separate backend. Voice is also disconnected. The orb visibly represents that future capability.

Future branches can join the shared application shell when usable. Studio remains a separate private application with its own permissions and data. No empty branch switcher or public desktop-tool access has been introduced.

## Checkpoints and provenance

Local branch: `interciel/civic-foundation`. The first checkpoint, `10c37c8`, preserves the imported M1 frontend before redesign and its 105-tool inventory. The following M1.1 commit contains the new identity and entrance. No remote push or deployment was requested.

The original logo was provided by the founder and is preserved unchanged at `apps/civic/public/assets/interciel-logo.png`. The earlier standalone frontend is left intact as a legacy copy. The inherited source license and notices remain in place.

See [Civic details](apps/civic/README.md), [M1.1 validation](docs/interciel_m1_1.md), and [inherited test baseline](docs/interciel_baseline.md).
