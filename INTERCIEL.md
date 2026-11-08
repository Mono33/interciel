# Interciel development

The public Civic & Rights application is at **`apps/civic/`**. It now has a versioned content registry and a server-side OpenAI text-conversation adapter. The original Jarvis application remains in place for future private Studio adaptation; Civic imports none of its tools or credentials.

## Run the current application

From this repository:

```sh
.venv/bin/python apps/civic/server.py --port 8089
```

Open http://127.0.0.1:8089. Python 3.10+ standard library is sufficient; `python3` also works without the virtual environment. If an older server occupies 8089, stop it with Control-C or use `--port 8090`. The M2 implementation preview is running at **http://127.0.0.1:8090**.

## Enable real text conversation

Run in your own terminal; never paste the key into chat:

```sh
.venv/bin/python apps/civic/setup_openai.py
```

The hidden prompt saves the key only in the ignored `apps/civic/.env` file. Restart the server and reload the browser afterward. Sol (`gpt-6.1-sol`) is the default; Astra (`gpt-6-astra`) is selectable. Both IDs are in the current official API documentation, but your account's access/billing is not verified until a real call succeeds.

No key is required for Article 3, the concern wizard, historical changes, directories or local collection search. Missing configuration never produces a fake AI reply.

## What changed in M2

- Existing content now comes from a versioned registry, with source/review metadata and explicit primary-text evidence eligibility.
- Ask Interciel uses OpenAI when configured, supports follow-ups and displays citations to the exact original passages.
- The first AI scope is Article 3; unchecked explanations are excluded from its evidence. Broader Civic goals and all four permanent destinations remain intact.
- Concern drafts stay local and are never automatically included in conversation requests.
- Anthropic and Ollama remain extension options behind a provider interface; their Civic adapters are not yet implemented. Inherited Jarvis providers and all 105 tools remain preserved.

See [Civic setup, architecture and test walkthrough](apps/civic/README.md), [M2 validation and limitations](docs/interciel_m2.md), and [inherited preservation baseline](docs/interciel_baseline.md).

## Verify

```sh
.venv/bin/python scripts/interciel_inventory.py --check
.venv/bin/python apps/civic/content_registry.py
cd apps/civic
python3 -m unittest discover -s tests -p 'test_*.py' -v
node --test tests/*.test.js
```

Node 22+ is needed only for the JavaScript tests. API requests are excluded from those tests. Once configured, an explicit live smoke suite is available with `python3 evaluate_chat.py --live` (up to seven billed requests).

The repository branch is `interciel/civic-foundation`. Earlier local checkpoints `10c37c8` and `b873108` preserve the imported baseline and simpler interface. The original sibling preview remains a legacy copy. The original logo and inherited license/notices remain intact. No remote push or deployment is included in this work.
