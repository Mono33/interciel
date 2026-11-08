# Civic M1.1 — repository integration and conversation entrance

Implemented 8 November 2026 on `interciel/civic-foundation`.

## Delivered

- The existing Civic application is versioned under `apps/civic/`. The original sibling directory is preserved as a legacy copy. Baseline commit `10c37c8` captures the earlier interface before redesign, the inherited-tool inventory and the prior development-dependency changes.
- The canonical preview runs on port 8089. Root READMEs link to `INTERCIEL.md`, which provides repository launch and verification commands. Civic needs only Python standard library to run; the existing root virtual environment can be used.
- The original founder-provided logo is copied unchanged. Purple `#41228E`, white surfaces, one welcoming question and a central conversation area replace the dense dashboard entrance.
- All four destinations remain permanently accessible through sticky navigation. Learning and the five-step concern journey remain independent. Longer material and editable drafts use their existing dedicated views.
- The composer performs local keyword navigation and labels itself explicitly as collection search, with AI disconnected. It handles natural questions containing known keywords, unknown topics and escaped user text. It does not generate legal answers or classify narratives.
- The familiar wave orb is retained in violet as a small, disabled future voice control. It requests no microphone access.
- Session clearing also removes conversation messages and unfinished composer text; refresh clears everything. Download requests use an attached anchor and delay Blob URL revocation for browser compatibility.
- The founder's OpenAI preference and candidate model names are recorded as unverified future choices. No provider, credential, voice engine or shared Jarvis runtime was connected.

## Validation

| Check | Result |
| --- | --- |
| JavaScript domain tests | 10 passed, including collection search and existing concern/draft boundaries. |
| Python HTTP boundary tests | 6 passed, including the original logo asset, host restriction, traversal prevention and rejection of incident submissions. |
| Inherited preservation inventory | No changed, removed or added modules/capabilities; all 105 decorated tools remain. |
| JavaScript syntax / Git whitespace | Passed. |
| Desktop browser | Home, local query, Article 3 explanation/original/authority, reflection and keyboard tab navigation exercised. |
| Narrow layout | All four destinations exercised at a measured 320 CSS-pixel width with no horizontal overflow. A 390 CSS-pixel layout was also exercised during concern/filter testing. |
| Concern flow | Urgent-help gate blocks progress; category and setting required; fictional account preserved; editable draft; edits revoke review; navigation away/back retains draft; unsupported category shows no claimed matching route. |
| Other destinations | Historical amendment labels retained; Italy/EU directory filters each show their matching card. |
| Session behavior | Clear removes conversation and resets concern eligibility; unknown-topic response shown; refresh removes conversation. |
| Download | Button enables only after review and triggers the local Blob download request. The embedded browser did not expose a completion event or a newly saved file. Actual file persistence remains unverified in this run; check it in your normal local browser. |

The embedded browser's viewport screenshots showed scaling/tiling artifacts during device emulation. Layout-width assertions above use the measured DOM viewport and scroll width. This is not a physical-phone acceptance test.

The inherited full Jarvis test suite was not rerun for these frontend changes. Its previously observed macOS/Windows and missing-browser limitations are recorded in `interciel_baseline.md`; no inherited runtime/tool implementation was changed to alter that baseline.

## Acceptance and remaining scope

Follow the walkthrough in `INTERCIEL.md` with fictional data. In particular, download a reviewed draft in a normal local browser and open the text file to confirm the exact edited account is saved. This remains a local founder preview, not a published or reviewed legal service.

Content review, a versioned source registry, backend provider adapters, grounded AI responses, voice, authenticated persistence, actual-device hosting and future branches/Studio remain future increments. Existing explanations still carry their pending-review labels. No automatic filing or external submission occurs.

No remote push or deployment is included. Source preservation is not a claim that every inherited Windows feature runs on this Mac.
