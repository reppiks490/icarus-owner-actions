# ICARUS: remote-only integration and CI recovery handoff

**Evidence captured:** 2026-12-09 (America/Chicago). **Mode:** read-only GitHub investigation, plus isolated synthetic patch verification. **Canonical repository:** `reppiks490/Icarus`. **No shared repository mutations, deployment, PC access, broker changes, provider calls, or paid operations.**

**Purpose:** Let an agent fix an identified exact-head CI failure and integrate existing work, without inventing another independent Icarus system or requiring the owner's computer.

## Executive finding

The unified research workspace [PR #602](https://github.com/reppiks490/Icarus/pull/602) failed two workflows at head `563d644211882c86bdf69be6ad57805b50ae820a`, both because of **one source-text policy failure** in `tools/unified_ecosystem_replay.py:48`: `subprocess.check_output(..., text=True)` omits an explicit UTF-8 encoding. The Linux `engine` Verify chunk reports **1 failed, 1,215 passed, 2 skipped, 95 subtests passed**. The `tests` workflow's Linux `engine` job fails on the same exact test, while its Windows engine, mobile and Windows Python 3.10 restart/setup jobs passed in that run. This is a concrete and narrowly fixable CI failure, **not evidence that the complete branch is ready after the correction**.

The only exact changed-file intersection among the eight recent PRs checked is `icarus_engine/server.py`, changed by **#602 and #607**. Their route additions are functionally distinct, but must be composed and tested against one base. `#602` also changes `dashboard.html` and `blackbox.html`, paths currently reserved by another active investigation session: do not use this handoff to overwrite that work.

## Checked source identities and observed CI status

`main` observed at `85a069f6c45273c8a6c2ce350b23a9129d80eb76`. The following entries refer to workflow runs associated with **each PR head SHA** when retrieved, not to a merged tree, physical owner runtime, or all possible tests.

| PR | Scope | Head SHA (prefix) | Exact-head Actions observed | Changed files | State |
|---|---|---|---|---:|---|
| [#611](https://github.com/reppiks490/Icarus/pull/611) | Provider preflight contract | `759e7f01` | 1 success, 2 in progress | 1 | Open |
| [#610](https://github.com/reppiks490/Icarus/pull/610) | Verify receipt comparison | `fe426e5b` | 3 success | 4 | Draft |
| [#609](https://github.com/reppiks490/Icarus/pull/609) | Horizon/dashboard styling and observation | `b5534631` | 4 success, 2 in progress | 10 | Open |
| [#607](https://github.com/reppiks490/Icarus/pull/607) | Icarus II workbench | `792bc028` | 8 success | 8 | Draft |
| [#606](https://github.com/reppiks490/Icarus/pull/606) | Workspace input conflict preview | `47e07a69` | 5 success | 2 | Draft |
| [#605](https://github.com/reppiks490/Icarus/pull/605) | Oracle/Horizon paired comparison | `994ee199` | 3 success | 2 | Draft |
| [#602](https://github.com/reppiks490/Icarus/pull/602) | Unified research and replay | `563d6442` | **6 success, 2 failure** | 13 | Draft |
| [#601](https://github.com/reppiks490/Icarus/pull/601) | Mobile read-only evidence | `b6449cc1` | 3 success | 6 | Draft |

**Important:** A PR marked mergeable by GitHub and a passing set of individual workflows do not establish that its composition with other PRs is correct. The in-progress entries can change; refresh them before any engineering decision.

## Failure diagnosis: #602

- **Source at exact PR head:** [`tools/unified_ecosystem_replay.py`](https://github.com/reppiks490/Icarus/blob/563d644211882c86bdf69be6ad57805b50ae820a/tools/unified_ecosystem_replay.py#L47-L48). Source blob `5dd2a56008840af4d8abc8ae1dcc49340e1725db`.
- **Existing policy test:** [`test_production_tree_pins_literal_utf8`](https://github.com/reppiks490/Icarus/blob/85a069f6c45273c8a6c2ce350b23a9129d80eb76/tests_engine/test_source_text_encoding.py#L197-L201).
- **Failure in Verify engine job:** [Run 48242109393](https://github.com/reppiks490/Icarus/actions/runs/48242109393); failed job `148096555323`.
- **Failure in tests Linux engine job:** [Run 48242109321](https://github.com/reppiks490/Icarus/actions/runs/48242109321); failed job `148091442729`.
- **Observed diagnostic:** `tools/unified_ecosystem_replay.py:48: subprocess: text I/O must pin a literal UTF-8 encoding`.
- **Minimal correction:** add `encoding="utf-8"` to this exact `subprocess.check_output` call; retain `text=True`, the argument list, `.strip()`, pin-check logic, and existing error propagation.
- **Candidate patch:** `ICARUS_PR_602_UTF8_FIX.patch` next to this document.
- **Isolated proof:** `python3 verify_patch.py` in this package: **3/3 tests passed on the disposable synthetic fixture** (negative check, patch application + actual local Git readback, and one-line scope). The real full repo policy scan/CI **was not executed here** because no authorized checkout/runner was available in this chat.

### Claimable repair procedure

1. Re-read the current central coordination bus and claim the narrow target `reppiks490/Icarus:tools/unified_ecosystem_replay.py` for an isolated #602 repair branch. Do not assume the older coordinator snapshot is still current.
2. Fetch #602's latest head and confirm the unmodified `_git` call still matches this patch. If another agent fixed it, do not reapply.
3. Apply `ICARUS_PR_602_UTF8_FIX.patch` against that branch. Do not edit tests or relax UTF-8 policy.
4. Run `python -m pytest tests_engine/test_source_text_encoding.py -q`, `python -m icarus_engine.source_integrity --check`, and the branch's relevant replay tests with only the pinned lawful/synthetic inputs. Ensure all requested checks actually execute; do not turn a missing fixture into a false green.
5. Let GitHub Actions rerun `verify` and `tests` against the new head. Record all workflow conclusions, the exact source SHA, and test summaries. If anything remains red, keep the PR blocked and diagnose the current failing job.
6. Publish an evidence-backed coordination `HANDOFF` to the owner of #602; don't claim full readiness or merge merely because the single failure is corrected.

## Source conflict: #602 + #607

Exact intersecting changed file: `icarus_engine/server.py`.

- **#607** adds `ICARUS_II_OPERATOR_REPORT` configuration, a `/icarus-ii` page, and an authenticated/owner-restricted `/icarus-ii/operator-checks` endpoint with a configured absolute-path requirement and controlled missing/malformed responses.
- **#602** extends existing research resources to `research_assets` (`/unified-system`, its JS and CSS), adds the owner-restricted `/api/unified-system` as-of snapshot route, and adds read-only POST denial.
- **Combined acceptance:** keep both sets of routes; preserve token/owner checks and workspace/host validation; prevent unauthorized report reads; reject invalid selectors; preserve the research-only and execution-disarmed contract. Do not silently rename away or bypass a route.
- **Recommended tests:** `tests_engine/test_icarus_ii_http.py`, `tests_engine/test_unified_system.py`, `tests_engine/test_unified_ecosystem_replay.py`, plus relevant existing server route/access tests and current Verify/CI. A combined-source test is still needed; the separate PR test results do not substitute for it.

Rebase/reconcile #602 from its recorded base `700ab60e...` against a fresh canonical main; #607 was recorded against `85a069f6...`. Resolve the server combination on an isolated integration branch after explicit coordination, not on a protected main branch or through a blind automatic merge.

### Additional integration adjacency (not exact file collisions)

- **#602** edits `icarus_engine/dashboard.html` and `icarus_engine/blackbox.html`, currently reserved by the active `chatgpt-20261209-superpowers-investigation-2108` session. Treat this as an explicit coordination dependency even though its new branch is not yet part of the eight-PR filename matrix.
- **#609** edits `icarus_engine/experience-ui.js`, `experience-ui.css`, browser tests and its design documentation. The current coordination bus reserves those exact paths. Avoid parallel UI rewrites; validate integrated DOM and mobile behavior once its latest CI reaches a terminal state.
- **#610** changes Verify comparison/evidence helpers but not `icarus_engine/verify.py`; **#607** edits `verify.py`. There is no exact filename collision, but a combined Verify receipt/test pass remains important before calling the two features compatible.
- **#601** is limited to mobile gateway projections and their tests. Its passing CI does not establish physical device pairing or live engine access.
- **#605/#606** have disjoint direct file changes from the other recent PRs, but their tests describe bounded research/workspace semantics, not production trading qualification.
- **#611** concerns provider preflight authorization-contract tests. No provider credentials, billing, collection, account access, or ownership changes were performed here.

## Suggested integration order

1. **Repair #602's observed encoding failure** using the one-line patch and fresh exact-head CI, without starting any new UI feature.
2. **Inspect and test #602 + #607 server composition** on an isolated integration branch. Route and auth contracts first; visual integration second.
3. **Complete #609's outstanding exact-head CI and inspect real frontend screenshots** (including empty state, mobile, Main/CC workspaces) before adoption. Do not present the synthetic preview as a running dashboard observation.
4. **Bring #605/#606/#610 into the integrated verification matrix** as independent modules; check bounded evidence, source identity, workspace inheritance, and Verify receipt meaning.
5. **Qualify #601 mobile observation separately** with its paired gateway contract and a physical-device acceptance record only when an authorized route is available. No owner PC is needed to complete steps 1–4 using a supported GitHub/cloud CI workflow.

### Handoff checklist for the next agent

- [ ] Fresh main SHA and each PR head SHA recorded.
- [ ] `coordination/START_HERE.md`, `ACTIVE.md`, `collisions.json`, applicable directives re-read.
- [ ] Narrow plan/claim published; overlapping active owner contacted through the bus if needed.
- [ ] #602 explicit UTF-8 source call checked and fixed only if still present.
- [ ] Full relevant source checker and genuine replay tests run; outputs recorded.
- [ ] New exact-head Verify and tests GitHub Actions are terminal and conclusions recorded.
- [ ] #602/#607 server route merger independently tested, with owner/viewer/unauthenticated/invalid-selector cases.
- [ ] #609 work and existing investigation reservations respected.
- [ ] No deployment, PC restart, broker arming, licensed data transfer or paid provider use.
- [ ] Completion statement distinguishes **implemented**, **test verified**, **integrated**, **deployed**, and **observed on owner device**.

## Coordinator provenance and boundary

- Authoritative coordination: [`coordination/START_HERE.md`](https://github.com/reppiks490/icarus-owner-actions/blob/main/coordination/START_HERE.md); [`ACTIVE.md`](https://github.com/reppiks490/icarus-owner-actions/blob/main/coordination/ACTIVE.md); [`collisions.json`](https://github.com/reppiks490/icarus-owner-actions/blob/main/coordination/collisions.json).
- `ACTIVE.md` generated `2026-12-09T21:26:47.582790Z` reports **6 current sessions**, **66 stale/reclaimable**, and **0 compiled active reservation collisions**. That **does not** mean pending PR diffs have no overlap; the checked #602/#607 exact intersection is real.
- Current reservations include `chatgpt-20261209-horizon-dashboard-design` and `chatgpt-20261209-superpowers-investigation-2108`; both must be treated as active until refreshed.
- This package is **not** a GitHub PR, a merge, a deployed artifact, or an owner-machine validation. It is a verified source-grounded handoff and an independently tested one-line patch candidate.
