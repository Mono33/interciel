# Interciel preservation baseline — 7 November 2026

Inherited reference: `5be1c2de654d8f3b44c34c9234d971f6e9653d8a`.

All inherited source features remain in this repository. No tool implementation was changed or removed. At M1, `../interciel_civic` was a separate public-facing local frontend and no checkpoint had been committed. M1.1 brings that application into this repository at `apps/civic/` and creates local checkpoints. The inherited Jarvis application remains the private Studio adaptation source; the public app does not import it. See [the M1.1 record](interciel_m1_1.md).

## Reproducible preservation check

`docs/interciel_capabilities.json` records 105 decorated tool functions across 45 tool-bearing modules, plus hashes for all 46 Python files under `tools/` (including `__init__.py`). The inventory parses Python source without importing tools or reading configuration/credentials.

```sh
python3 scripts/interciel_inventory.py --check
```

Any removed, changed or added module/capability makes the check nonzero. A change is a review signal, not an assertion that intentional adaptation is forbidden. Preserve the original record; document deliberate future migrations rather than silently regenerating the baseline to hide changes.

To reconstruct the original record explicitly:

```sh
python3 scripts/interciel_inventory.py --ref 5be1c2de654d8f3b44c34c9234d971f6e9653d8a --output /tmp/interciel-original-capabilities.json
```

This source-preservation check does not prove that a feature works on every OS or replace behavioral tests. Features outside `tools/` also remain untouched, as shown by the Git diff.

## Environment and inherited tests

The original lockfile installed with `uv sync --frozen` on Python 3.13.7 / macOS ARM64. Pytest was then added as a development dependency; existing runtime package versions were not deliberately upgraded. `.venv` is local and ignored.

The tests ran against an isolated `git archive` copy of the inherited commit, using the new environment. No personal configuration or credential files were copied. A normal full-suite collection stopped with two errors; rerunning with `--continue-on-collection-errors` gave:

```text
15 failed, 428 passed, 8 skipped, 1 warning, 2 errors,
229 subtests passed in 44.32s
```

The failure count includes failing unittest subtests. This is the inherited baseline, not a passing release gate.

| Group | Observed cause |
| --- | --- |
| Astra / gesture collection and dependent security assertions | `tools/souris.py` imports `ctypes.windll.user32`, unavailable on macOS; failed registration cascades into missing-tool assertions. |
| Spotify and web application routing tests | Tests patch Windows-only `os.startfile`, absent on macOS. |
| Morning journal / signal PDF and layout tests | The lockfile's Playwright Chromium executable is not installed in its expected cache. |

These are environment/platform limitations observed in this run. Their presence does not establish that all remaining features are operational; those paths were not fully exercised. Existing tests were not weakened, removed or rewritten to make the numbers green.

## Next Studio work

Make tool discovery explicit and platform-aware, then introduce a tested private Studio profile. Audit direct imports and startup side effects as well as the dynamic loader. A configuration file alone does not create isolation. Extract conversation/provider and later voice interfaces only where the public product needs them; keep desktop control, messaging, credentials and personal memory outside the public process.

No capability-enforcement profile, shared production engine or provider integration is claimed as implemented by this milestone.
