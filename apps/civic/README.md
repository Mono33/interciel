# Interciel Civic — milestone 1.1

A local, frontend-first implementation of the V3.1 Civic & Rights vision. All four destinations exist from the start. This is a founder testing preview, not a reviewed public service.

## Start and test

Use Python 3.10 or newer. No Node installation, build step, database or API key is needed to run the application.

From this directory (`apps/civic`):

```sh
python3 server.py --port 8089
```

Open <http://127.0.0.1:8089>. On macOS, `start.command` runs the same command from this directory. Keep its terminal open while testing; Control-C stops the server. If port 8089 is in use, reuse the existing preview or choose another port with `--port`.

This server listens only on the local machine. A phone on Wi-Fi cannot reach it. Resize the desktop browser for mobile testing; an actual-device preview will need a separately reviewed hosting/network setup.

## Working scope

| Destination | Implemented now |
| --- | --- |
| Know the Law | Article 3: both original Italian paragraphs, English explanation, limited authority context, source metadata, reflection question. |
| Raise a Concern | Adult/Italy scope and urgency gate; category and setting; factual account; limited directory; editable text draft; review before download. |
| Law Changes | One historical 2022 example distinguishing law date, publication and entry into force. |
| Public Consultations | Italian and EU official directories, working region filters and participation guidance. |

The homepage also has a conversation-shaped local topic search; AI chat is explicitly not connected. Mobile navigation includes all four destinations. The interface is English; Italian and French interfaces are future increments. Official Italian Article 3 text is preserved alongside the English explanation.

No AI chat, voice, evidence upload, case persistence, automated submission or general legal routing is connected. UNAR is an informational directory option for selected categories; the app does not classify narratives or determine jurisdiction. All explanations and route descriptions remain pending professional editorial review. “Who decides?” is a first content structure, not a complete authority/remedies map.

## Manual acceptance walkthrough

1. Open every permanent navigation shortcut; check that each has real, correctly labelled content.
2. Read Article 3; switch its three tabs and answer the reflection question. Check the official source.
3. Start a fictional concern. “I need urgent help” must stop normal progression. Switch back to continue.
4. Choose a category and setting. Enter fictional text with punctuation; check that the generated draft preserves it.
5. Confirm that download is disabled until reviewed. Edit the draft; confirm review must be repeated. Download and inspect the text file.
6. Use Clear session. Reopen the guide and confirm it starts empty. Refresh while a fictional draft is present and confirm it is cleared.
7. Check the consultation filters and local search, including no-results feedback.
8. Repeat at narrow screen widths. Keyboard users can use the skip link and arrow keys between article tabs.

## Data and architecture

- `server.py`: read-only, loopback HTTP preview server; public assets only; no incident API or access logs.
- `public/assets/domain.js`: source allowlist, concern progression, directory mapping and draft generation.
- `public/assets/app.js`: routes, views and in-memory interaction state.
- `public/assets/styles.css`, `tokens.css`, `interciel-logo.png`: responsive design and identity.

There are no third-party frontend dependencies, analytics, cookies or application browser storage. Entered text stays in JavaScript memory. Refresh and Clear session remove that state; downloaded files remain on the device. This describes application behavior, not protection against browser extensions, OS snapshots or a compromised device. External links do not include entered text and suppress referrers.

The app does not import the inherited Jarvis application, use its credentials, call its tools or share its memory. Preserving Jarvis does not mean giving a public Civic app desktop permissions. A future shared engine must expose narrow interfaces and explicit public capabilities.

## Automated checks

Python tests need no additional packages. JavaScript tests use Node 22+ with its built-in test runner.

```sh
python3 -m unittest discover -s tests -p 'test_*.py' -v
node --test tests/domain.test.js
```

The automated suite includes 6 HTTP-boundary tests and 10 domain tests. See `../../docs/interciel_m1_1.md` for this milestone’s validation and scope.

## Next increments

1. Review founder feedback on this frontend, then publish a small editorially reviewed Article 3/topic set and the first precise concern route. Keep all four destinations.
2. Replace inline content with a versioned content/source registry: source status, jurisdiction, applicable dates, reviewer, translation linkage, and withdrawal of stale guidance. Expand the authority context with reviewed legal bases and scrutiny mechanisms.
3. Extract the selected Jarvis conversational interfaces behind a separate public service and test source-grounded answers. Do not import the full tool loader. Return citations and uncertainty; keep draft generation and optional actions under user control.
4. Add reviewed Italian and French experiences, then push-to-talk using the same content and permission boundaries. Test each increment in this frontend.

This application is versioned at `apps/civic/` inside the Interciel repository. The earlier sibling preview is retained as a legacy copy; this directory is now the canonical application. Local Git checkpoints are recorded on `interciel/civic-foundation`. No push or deployment is part of this milestone.
