# ICARUS #602 × #607 native HTTP composition — review and acceptance contract

**Prepared:** 2026-12-09 · **Type:** source-qualified agent handoff, **not** a combined implementation or successful combined test. This file contains no executable Icarus source changes, credentials, or production-deployment instructions.

## Baselines and collision

- [#602](https://github.com/reppiks490/Icarus/pull/602) head `563d644211882c86bdf69be6ad57805b50ae820a`, base observed `700ab60e07152e24ceb5a9e411f6df730c665cd0`: [server diff](https://github.com/reppiks490/Icarus/pull/602/files). Adds owner-authenticated `/api/unified-system`, static `/unified-system` assets, and an explicit POST rejection.
- [#607](https://github.com/reppiks490/Icarus/pull/607) head `792bc0281b8aa6dbc94b0d7b2039edf70b7de393`, base observed `85a069f6c45273c8a6c2ce350b23a9129d80eb76`: [server diff](https://github.com/reppiks490/Icarus/pull/607/files). Adds public `/icarus-ii` workbench and owner-only archived operator report.
- Both modify **`icarus_engine/server.py`**; the eight-PR filename matrix has no other exact-path intersection. A separate **active** investigation session also reserves that file. **Do not start a conflicting edit without publishing explicit cooperation records in the canonical [coordination bus](https://github.com/reppiks490/icarus-owner-actions/blob/main/coordination/START_HERE.md).**
- PR #615 is a **separate**, one-line UTF-8 policy repair stacked on #602 and does not solve server composition. Do not confuse its passing source-integrity checks with a cross-PR server contract pass.

## Observed standalone route contracts

| Route | PR | Authentication and selectors | Expected successful behavior | Negative contracts |
|---|---|---|---|---|
| `GET /icarus-ii?from=cc4` | #607 | Public catalog route; context selector for navigation | 200 HTML containing registered builds/integrations, no-store, CC4 navigation | Missing or corrupt configured operator report must **not** suppress main catalog |
| `GET /icarus-ii/operator-checks` | #607 | Valid owner bearer required; **no query selectors**; configured report must be absolute path | 200 sanitized archived check summary matching declared head and build reference | 401 unauthenticated, 403 viewer, 400 any query, 404 absent/relative configuration, 503 corrupt/invalid configured report; **no raw private_note leak** |
| `GET /unified-system` and `/unified-system.js` / `.css` | #602 | Public static research resources; no query selectors | 200 nonempty corresponding HTML/JS/CSS; no-store inherited from server | Selector rejection and missing/damaged asset behavior must remain consistent with existing static-asset handling |
| `GET /api/unified-system[?as_of=<timestamp>]` | #602 | Authenticated **owner only**; at most one `as_of` query selector | 200 read-only scoped snapshot, with `execution_authorized === false` | 401 unauthenticated, 403 viewer, 400 empty/malformed/duplicate `as_of`, 400 unrecognized key |
| `POST /api/unified-system` | #602 | No mutation permitted | None | 405, no side effects, response says `execution_authorized: false` |
| `GET /blackbox` plus original Atlas resources | Existing | Existing behavior preserved | Pre-existing asset availability and blackbox research routes unchanged | No accidental renaming from `blackbox_assets` → `research_assets`, no asset omissions |

**Source of test evidence:** #607's `tests_engine/test_icarus_ii_http.py` at exact head includes `test_shared_page_serves_complete_catalog_and_uses_existing_subsystems_navigation`, `test_archived_checks_require_owner_and_match_revision_without_leaking_report`, `test_broken_archive_keeps_catalog_available` and conditional Chromium layout tests. #602's `tests_engine/test_unified_system.py` includes `test_owner_http_surface_and_assets`, explicit owner/viewer and duplicate-selector cases. Those tests each ran on their own branches; **a combined tree is not yet verified**.

## Combined-source test matrix that still must be executed

Create a *new, isolated* integration branch after coordination; use one temporary loopback server and synthetic journal fixtures only. Retain every route and every test already present on both branches.

| ID | Combined scenario | Required assertion | Source coverage prior to composition |
|---|---|---|---|
| C01 | Both static research and Icarus II page routes share one server | `/icarus-ii`, `/unified-system`, original `/blackbox`, and CC4 dashboard all respond 200 with content and correct content-type | Separate tests only |
| C02 | Owner may inspect both protected endpoints | Both `/icarus-ii/operator-checks` and `/api/unified-system` work on the **same** owner session; neither mutates state | Separate tests only |
| C03 | Guest / unauthenticated access | Both protected endpoints return 401; public catalog/static assets remain intentionally public | Separate tests only |
| C04 | View-only access token | Both protected endpoints return 403 without fallback to public responses or returning private operator bytes | Separate tests only |
| C05 | `as_of` query validation | Empty, invalid, duplicate, or unexpected selectors are rejected by `/api/unified-system`; valid cutoff remains bounded | Covered for #602 alone |
| C06 | Operator-checks query validation | Any query on `/icarus-ii/operator-checks` gets 400, even if the server also recognizes `as_of` elsewhere | Covered for #607 alone |
| C07 | Configuration and archive failures | No operator report → 404, corrupt report → 503, while `/icarus-ii` and `/unified-system` still render | Partial #607 coverage, not combined |
| C08 | Read-only POST behavior | `POST /api/unified-system` remains 405 and `execution_authorized: false`; no new mutation route from #607 | Covered for #602 alone |
| C09 | Host, workspace and authorization boundaries | Existing `_workspace_context_ok`, bad-host validation, owner token handling and no-store headers apply to both routes in one server | Requires combined regression |
| C10 | Frozen source and evidence meaning | `/api/unified-system` cannot treat synthetic replay as broker-live or production evidence; Icarus II sanitized operator checks only expose authorized summary values | Separate source semantics, combined inspection required |
| C11 | Cross-route error isolation | Missing configuration for one subsystem cannot break or leak the other; unchanged existing Blackbox resources remain available | Requires combined regression |
| C12 | Main/CC/mobile navigation acceptance | Both workbenches link back into existing dashboard without duplicate stale DOM state; responsive real-browser screenshots are independently captured | Hosted UI evidence remains separate from source CI |

### Suggested minimal server test, *after* acquiring the route reservation

1. Start `serve(Portfolio(Journal(":memory:"), temporary_dir), 0, token=<owner-test-token>, start=False)` with an isolated environment using `ICARUS_FEED=file` and an ephemeral `ICARUS_II_OPERATOR_REPORT` fixture.
2. Exercise C01–C11 using `http.client.HTTPConnection` and freshly issued viewer token via the existing `/admin/access/add` test path. Use no external provider, port, order or broker call.
3. Run `python -m pytest tests_engine/test_icarus_ii_http.py tests_engine/test_unified_system.py tests_engine/test_unified_ecosystem_replay.py -q`. Conditional Chromium coverage is **skipped unless explicitly enabled** and cannot be claimed from a plain unit run.
4. Run the source-text policy test `tests_engine/test_source_text_encoding.py`, source-integrity checks, current Verify and relevant Linux/Windows tests on the **exact combined SHA**. Record run IDs and job conclusions, not merely a summary.
5. Qualify browser/mobile adoption **separately**, with screenshot evidence against an authenticated or explicitly synthetic instance. Never infer a PC restart or live release from this test matrix.

## Decision and blocker semantics

- **Ready for isolated work:** the two server patches are source-inspected and their responsibilities mapped.
- **Not yet established:** merged Python server correctness, cross-route authorization, combined source test pass, Chromium visual parity, physical PC/mobile adoption, provider/broker qualification, or any live execution.
- **Current reservation:** `chatgpt-20261209-superpowers-investigation-2108` covers `icarus_engine/server.py`; another agent needs explicit mutual `cooperate` records before editing that file while the reservation is active.
- **Hand off to owning engineers:** #602 research workstream and #607 Icarus II workbench should coordinate the combined contract. The cloud-only audit and #615 encoding repair should not be used as an excuse to bypass those owners.

**Status: acceptance plan only. No combined implementation, server test execution, merge, deployment, runtime restart, trading or provider work performed.**
