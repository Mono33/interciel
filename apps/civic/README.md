# Interciel Civic — milestone 2

A local founder preview of the V3.1 Civic & Rights branch. Four permanent destinations remain available. M2 adds a versioned content foundation and an actual OpenAI Responses API integration; it never substitutes a fixture for a live answer.

## Start

From the repository root:

```sh
.venv/bin/python apps/civic/server.py --port 8089
```

Alternatively use `python3` (Python 3.10+); this app uses only the standard library. No Node build or frontend dependencies are required. Open http://127.0.0.1:8089. If the previous milestone is still using that port, stop it with Control-C or use `--port 8090`. The M2 preview created during implementation uses **8090**.

The server binds only to this computer. Responsive browser mode works; a separate phone cannot access this loopback address.

## Connect your OpenAI account

From the repository root, in your own terminal:

```sh
.venv/bin/python apps/civic/setup_openai.py
```

The key input is hidden. Setup creates `apps/civic/.env` with owner-only permissions and refuses to overwrite an existing file. This file is ignored by Git and is never served. Do not put a key in chat, frontend JavaScript, command-line arguments, the example file or commits. The setup script makes no API requests.

Restart the Civic server after setup, then reload the browser. `Ask Interciel` becomes available when a key is configured and source passages are eligible. Configuration is not proof of API access; an authentication, billing or model-access error is shown if the first request fails.

The default is `gpt-6.1-sol`, reasoning `low`. You can choose `gpt-6-astra` in setup, or set `CIVIC_MODEL` and `CIVIC_REASONING` in the local file. Process environment variables take precedence. Model IDs are documented by OpenAI; account access and billing still need verification.

Only the OpenAI adapter is implemented in Civic at M2. `TextProvider` is the extension boundary for later Anthropic/Ollama adapters. Selecting an adapter that is not implemented reports unavailable; there is no silent switch or cloud fallback. The inherited Jarvis providers remain untouched.

## What works

- **Know the Law:** versioned Article 3 original text, English draft explanation, authority context, reflection and source metadata.
- **Raise a Concern:** existing five-step guide, urgency gate, limited directory, editable personal draft and review-before-download. This flow sends no account text to the AI automatically.
- **Law Changes:** a labelled historical 2022 example with separate law, publication and effective dates.
- **Public Consultations:** official Italy/EU directories and region filters.
- **Ask Interciel:** server-side OpenAI requests, bounded follow-up context, visible pending/error states, stop-waiting, cited paragraphs and expandable source passages. Requires a key.
- **Search collection:** local keyword search available with or without a key. Never labelled as AI.

The first AI evidence set is deliberately limited to the two primary-text paragraphs of Article 3. It can explain those passages and follow-up questions. It is instructed to decline case verdicts, remedies, deadlines, other laws/jurisdictions and current-law questions. This is an initial slice of the broader Civic vision, not a permanent restriction on the branch.

## Content foundation

`content/registry.json` is the source of truth for the existing sources, Article 3 text/explanation, historical amendment, concern directory and consultation directories. It records stable IDs, versions, source URLs, jurisdiction, language, translation linkage, review state, applicable dates, check dates and recheck deadlines. Exact primary-text passages carry hashes and locators. Changes are tracked by Git; increment entry/release versions when editing.

`content_registry.py` validates the registry and excludes withdrawn, not-yet-effective, expired or unverified passages from AI evidence. Editorial explanations remain pending professional review and are excluded from AI prompts. Checking a source is not professional review. The original source passage can be used for a visibly unreviewed AI explanation; this does not make that explanation approved advice.

Source checks are recorded observations, not a live legal update feed. The initial primary-text recheck deadline is 8 December 2026. Recheck against the official publication before advancing dates; do not just extend the date to unblock AI. Restart the server after content changes. Clients with an older release receive a reload-required error.

## Data flow and boundaries

`Browser → local Civic server → OpenAI Responses API → server citation checks → browser`.

The server sends only the explicit chat messages (up to four prior complete turns), fixed instructions and eligible primary-text passages. No tools, Jarvis imports, incident uploads, automated filings or server-side conversation store are enabled. Requests use `store:false`; that does **not** guarantee zero provider retention. See [OpenAI data controls](https://developers.openai.com/api/docs/guides/your-data).

Concern text, local search and chat history live in tab memory. Clear/refresh removes local state. Clearing or cancelling cannot recall a request already sent, stop guaranteed provider processing or delete downloaded files. Stopping waits is not a guarantee that API usage is cancelled. The app does not write request text to logs or databases.

The local server rejects foreign hosts/origins, non-JSON bodies, oversized/invalid histories and injected system roles. It allows at most two concurrent AI requests and ten chat attempts per minute per server process. Provider errors are sanitized; no automatic retry incurs extra requests. This loopback testing server is not a public deployment stack.

Citation validation rejects unknown/missing passage IDs and supplies URLs from the registry, not the model. It does **not** prove semantic entailment or legal correctness. Live evaluation and qualified content review remain necessary before expanding or publishing the service.

## Tests and live checks

From `apps/civic/`:

```sh
python3 -m unittest discover -s tests -p 'test_*.py' -v
node --test tests/*.test.js
python3 content_registry.py
```

Node 22+ is only needed for JavaScript tests. From the repository root:

```sh
python3 scripts/interciel_inventory.py --check
```

After configuring a key, this explicit smoke suite makes up to seven billed requests, using only general/fictional questions. It prints pass/fail metadata, not keys or full conversations:

```sh
.venv/bin/python apps/civic/evaluate_chat.py --live
```

Its assertions concern response status and citations. They do not replace reviewing the actual explanations in the browser. Without `--live`, it sends nothing. Offline tests use injected fixtures; there is no fixture mode in the normal application server.

## Frontend acceptance walkthrough

1. Open all four destinations on desktop and a narrow screen; read Article 3 and use its tabs and reflection.
2. Without a key, verify that Ask Interciel explains setup is needed and Search collection still works.
3. With a key, ask “What does Article 3 mean by equality?” Open each cited passage and compare the explanation with the original.
4. Ask “And what does the second paragraph add?” Check the follow-up and its citations.
5. Ask for a deadline or a legal verdict outside this collection. It should report its coverage limit, not invent an answer.
6. Start a reply and stop waiting or clear the session. A late response must not restore cleared content.
7. Prepare a fictional concern, navigate home and back, edit and review the draft, then download it in your normal browser. The previous embedded-browser run did not verify actual file persistence.
8. Check filters, source/review metadata and the privacy explanation. Refresh clears all local conversation/draft state.

Voice, broader reviewed coverage, multilingual interfaces, future branches and private Studio adaptation remain later increments.
