# M2 — content foundation and first text-conversation integration

Implementation date: 8 November 2026. Branch: `interciel/civic-foundation`.

## Scope and status

The application has a real OpenAI Responses API adapter and the browser/server path to use it. At implementation handoff, no Civic OpenAI API key was configured, so **no live OpenAI answer or account access has been verified**. The missing-key state is explicit. Automated fixtures are confined to tests and never masquerade as live model responses.

The content foundation is implemented: one registry drives source metadata, Article 3, the historical constitutional-change example and the existing directories. Only the two verified primary-text paragraphs of Article 3 are eligible AI evidence. Editorial explanations and route descriptions remain pending review and are excluded from the AI prompt.

## Architecture

- `content/registry.json` and `content_registry.py`: versions, original passages, hashes, jurisdiction/language, translation linkage, applicable dates, source checks, review state, withdrawal and recheck eligibility.
- `settings.py`, `setup_openai.py`: explicit Civic-only server configuration and hidden terminal key setup. No inherited credential reads.
- `providers.py`: provider-neutral protocol and OpenAI adapter. Responses API, structured output, no tools, `store:false`, fixed API endpoint, bounded response, timeout and sanitized errors. Sol defaults to low reasoning; Astra is configurable.
- `conversation.py`: validates bounded untrusted history, binds answers to the current content release, checks citation IDs and supplies canonical passages/URLs. Out-of-scope responses use a fixed coverage explanation rather than unchecked model prose.
- `server.py`: same-origin loopback HTTP boundary, read-only content/status APIs and a bounded POST chat endpoint. No incident endpoint, access logs, conversation database or Jarvis imports.
- `public/assets/conversation.js`: memory-only turns, bounded replay, cancellation, no late-reply resurrection, no automatic retry. A browser fetch-binding bug found during UI testing was corrected.
- `public/assets/app.js`: separate Ask Interciel/local-search modes; pending/error states; expandable citations; existing four journeys retained.

The source registry is loaded on startup. Content/config changes require a restart; the request carries a release ID so older clients receive a reload-required response. Recheck source dates before advancing expiry. Expiry and withdrawal are deterministic evidence gates; prompt constraints and valid citation IDs are not a proof of legal accuracy.

## Source provenance

Article 3 was checked on 8 November 2026 against the [Senate official indexed text](https://www.senato.it/istituzione/la-costituzione/principi-fondamentali/articolo-3) and corroborated with the [Camera publication, printed page 7 / PDF page 15](https://giovani.camera.it/public/documenti/CostituzioneRegolamento.pdf#page=15). Direct Senate retrieval returned a JavaScript anti-bot page, so that retrieval is not represented as a successful full-page fetch. Editorial cross-references are omitted from the stored constitutional passage; typographic apostrophes are normalized in the transcription. The hashes protect the stored passage text, not the entire remote publication.

The other source records preserve the previous milestone's check dates and limitations; they were not newly promoted to verified AI evidence. No professional reviewer or approved translation is invented.

API implementation checked against [Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs), [GPT-6 Astra](https://developers.openai.com/api/docs/models/gpt-6-astra), [GPT-6.1 Sol](https://developers.openai.com/api/docs/models/gpt-6.1-sol), and [OpenAI data controls](https://developers.openai.com/api/docs/guides/your-data). `store:false` is not zero provider retention. The interface explains cloud transmission and distinguishes it from the local concern flow.

## Validation

Validation result: **23 Python tests and 15 JavaScript tests passed**. The content validator, JavaScript syntax check, Git whitespace check and 105-tool preservation inventory also passed.

Offline suites exercise source eligibility/expiry/withdrawal/hash checks; request origin/host/body/history bounds; citation rejection; provider response parsing and sanitized failures; no-key handling; local concurrency/rate limits; follow-up replay; clear/cancel races; and existing concern behavior. No real API usage is part of offline tests.

Browser checks covered the actual no-key state, local search, registry-backed Article 3 original/explanation/authority/reflection, historical dates and consultation filters. An isolated, clearly labelled test-provider server exercised the full frontend-to-backend reply path, expandable citations, a follow-up and clearing. The cited conversation fit a measured 320 CSS-pixel viewport without horizontal overflow. The concern wizard and source directory were also exercised at that width.

The fixture server is only for local UI verification, is separate from the actual preview and is stopped after testing. It does not establish OpenAI connectivity, model quality, instruction adherence or source entailment. The live smoke runner performs status/citation checks on general and fictional prompts; qualified review must still assess actual answers.

Inherited source preservation is checked independently. The previous full Jarvis test baseline is not a passing macOS release gate and was not rerun for this isolated Civic change.

## Remaining verification

1. Configure the founder's key, restart the actual app and verify one real reply plus a follow-up.
2. Run the explicit live smoke suite and review answers for grounding, scope and unsupported legal assertions; compare Astra/Sol if useful.
3. Obtain professional editorial review before presenting this as an approved public legal-information service.
4. Verify the downloaded fictional draft in a normal browser; the earlier embedded-browser limitation remains.

No voice, live legal-update feed, expanded remedies database, persistent cases, production hosting or private Studio execution has been introduced. The long-term Civic scope remains broader than this first Article 3 slice.
