# Repository work and verification — December 9, 2026

Session: `chatgpt-20261209-repository-evidence-integrity`

## Delivered result

This work inventoried **43 accessible repositories** and delivered **seven reviewable contributions across six repositories**: five new draft pull requests and two existing drafts refreshed against current main. Source files and integration trees were checked against the published Git objects after publication. The changes remain drafts.

The portfolio sweep is an inventory and prioritized review. It does not claim that every file in all 43 repositories was audited. [Portfolio coverage](portfolio-coverage.json) preserves every repository name, the original metadata snapshots, the depth of review, and historical PR-count semantics. [Verification evidence](verification-evidence.json) records the exact contribution heads, local validation, independent reviews and integration evidence. [Hosted checks](hosted-checks.json) records every observed job and its exact head.

### Contributions

| Repository and PR | Delivered behavior | Local validation |
| --- | --- | --- |
| [Icarus #610](https://github.com/reppiks490/Icarus/pull/610) | Compare supplied Verify receipts by revision, environment and executed file coverage; reject missing, failed or inconsistent evidence | 142 related Verify tests passed; source integrity checked 805 files with zero errors and 98 existing warnings |
| [Icarus-engine #326](https://github.com/reppiks490/Icarus-engine/pull/326) | Validate all federation events before source eligibility can filter them out | 104 focused tests and 3 subtests passed; 3,640 event files scanned with zero findings; 4 exact legacy blob exemptions retained |
| [Owner Actions #179](https://github.com/reppiks490/icarus-owner-actions/pull/179) | Reject archive replay when persisted bytes or receipt references are corrupt | 158 complete-suite tests passed; focused corruption regressions and 16 concurrent imports through 8 connections passed |
| [Daedalus #15](https://github.com/reppiks490/daedalus-research-os/pull/15) | Keep unreadable price measurements and undefined shadow AUC explicitly unavailable | 70 complete-suite tests passed; 32-file static audit passed |
| [Daedalus #16](https://github.com/reppiks490/daedalus-research-os/pull/16) | Require measured temporal and ablation evidence before awarding robustness or passing promotion gates | 84 complete-suite tests passed; 32-file static audit and independent review passed |
| [Causal Router #12](https://github.com/reppiks490/icarus-causal-router/pull/12) | Refresh existing SQLite fixture cleanup draft while preserving newer split-feedback isolation changes | 54 tests passed in the integrated Linux tree |
| [Oracle Blackbox #6](https://github.com/reppiks490/icarus-oracle-blackbox/pull/6) | Refresh canonical session-date validation while retaining newer Phase XXII tests | 26 integrated Phase XXII tests passed; frozen benchmark bytes unchanged |

Test counts describe their own scopes and overlap. They must not be added together as a unique portfolio-wide suite count.

### Exact published revisions

| Contribution | Head |
| --- | --- |
| Icarus #610 | `fe426e5b7299f78ecbff15b84bc4703cb022f046` |
| Icarus-engine #326 | `a1aacf246dfd6a9c9b2696846d8ecc51525562e3` |
| Owner Actions #179 | `6ce4e4525951d6db6ff27633ab4b1b187c591c07` |
| Daedalus #15 | `c997632aa8f179627076babe4fa348264e3366f1` |
| Daedalus #16 | `7e6f43210ebed8ce678dfa1ef3ef8687b4739292` |
| Causal Router #12 | `4b62f2601187df59461847b613a2ff303a89492f` |
| Oracle Blackbox #6 | `8cf4d3fb776ca8969bed9474aaddbd6feac131a4` |

## Why these repairs matter

### Verify evidence and local comparison

The new comparison command is:

```bash
python -m icarus_engine.verify_compare baseline/ candidate/ --out comparison.json
```

It reads existing chunk receipts, validates their canonical digests, and records input hashes. It checks integer counts, per-file execution, command coverage, missing files, recorded failures, source revisions and optional CI revision consistency. Platform and Python differences produce separate environment cohorts rather than an unsupported comparison.

Its explicit scope is `supplied_chunk_receipts`, with `full_suite_verified=false`. A collection of supplied receipts cannot establish full-suite completion. Output also cannot alias or hardlink over the input evidence. Independent review produced additional failing-first cases for numeric overflow, hardlink output aliases and contradictory CI/source revisions; all were fixed before publication.

**A distinct native runner/assembler gap remains.** The composition session reserves `icarus_engine/verify.py`; this contribution does not modify it. The inspected assembler can still accept some digest-valid receipts lacking sufficient execution evidence. A zero process exit can also mask mixed pass/fail JUnit evidence in its execution path. The [native assembly handoff](native-verify-assembly.md) includes the inspected baseline, integration guidance and a [proposed regression patch](verify-assembly-regressions.patch). Those proposed cases are failing baseline evidence, not passing release evidence.

### Federation events

The previous monitor filtered some sources before validating their event structures. The replacement scanner validates every event first and then applies source eligibility. A source must remain a literal nonblank string even when optional producer envelope checks are relaxed. Malformed contract structures yield explicit findings rather than crashing or silently bypassing validation.

The exact four legacy Git blob exemptions remain limited to their original missing envelope fields. They confer no new source attribution or authority. The broader receipts/research-runs store gap tracked in Engine issue #306 remains separate; this work does not invent schemas for those stores.

### Archive replay

A uniqueness conflict previously allowed an archive import to return success without establishing that the already stored ZIP bytes and digest/receipt relationship were still intact. The repair compares persisted evidence inside the same SQLite transaction before treating a replay as valid. Corruption aborts the import without replacing damaged bytes or creating new successful receipt evidence.

Valid replays remain idempotent. Independent concurrency verification produced one blob and one receipt from 16 imports through 8 connections, with SQLite integrity and foreign-key checks clean.

### Daedalus measurement availability

The first draft addresses reporting. Unreadable OHLC values no longer become a flatness ratio of 1.0. Only complete finite rows enter that measurement, and the added counts explicitly describe the inspected sample. Truly flat measured prices retain their value. Empty or single-class shadow outcomes now have unavailable AUC rather than an invented 0.5.

The second draft addresses acceptance decisions. A globally two-class fixture can contain entirely single-class temporal blocks; those blocks previously appeared to survive. Temporal eligibility now uses the same finite prediction-and-return row filter as the actual evaluator. Unavailable blocks retain their place in the denominator, have explicit counts, and cannot survive.

Unavailable development ablations now retain nullable base/drop values and receive no stability credit. The actual pipeline forwards the unavailable drop to a guarded promotion check, which fails that gate without a numeric exception. Measured chance AUC, measured zero drop and finite positive drop remain valid measurements. Generic numeric metrics, conservative permutation policy and unrelated omitted-argument defaults were kept outside this repair.

**The two drafts were also verified together.** Their exact patches applied cleanly to main `2682e24ec4caf8a29a7a002685d3612848c64c06`. The complete combined suite passed **92 tests, zero failures/errors/skips** on Python 3.12.16 with resource warnings treated as errors and numerical threads limited to one. Tested combined tree: `4c516809e1704f047ad19a4d93755a9f046773b9`. Both drafts remain independently based and reviewable.

External consumers of the newly nullable measurements must preserve unavailable values as unavailable. The checked-in numerical and serialization consumers were traced during review.

### Refreshing existing work

Causal Router #12 and Oracle #6 were updated with ordinary two-parent merge commits using expected-head leases. Their source changes were not duplicated into new PRs, and no default-branch source merge was performed.

The Oracle patch remains byte-identical to its original two-file change. The integrated benchmark remains 5,659 bytes with SHA-256 `0bc3137cba32183538dcfe80fc90558a3af34751336acba8cf6921009eec39ac`, identical to current main. This evidence covers the checked-in Phase XXII seed, not the separate V14 archive or predictive/device acceptance.

## Hosted validation snapshot

Observed December 9, 2026, **12:47:22–12:48:26 p.m. CST** / **18:47:22–18:48:26 UTC**. All seven PRs were open drafts at the exact heads above. Workflow and job pagination was complete.

| Contribution | Pull-request jobs | Separate push jobs |
| --- | --- | --- |
| Icarus #610 | 1 passed; 5 queued | 1 passed; 2 running; 2 queued |
| Icarus-engine #326 | **7 passed; complete** | 1 passed |
| Owner Actions #179 | **3 passed; complete** | None observed |
| Daedalus #15 | **5 applicable jobs passed**; 2 expected schedule-only skips | None observed |
| Daedalus #16 | 4 queued; 2 expected schedule-only skips | None observed |
| Causal Router #12 | 6 passed; final assurance job queued; 2 expected schedule-only skips | None observed |
| Oracle Blackbox #6 | No hosted checks observed | None observed |

There were zero failed jobs and zero unexpected skips in this snapshot. The expected skips are the daily drift and scheduled assurance jobs, whose exact-head workflows restrict them to scheduled events. Counts cover instantiated jobs only; Icarus's Verify plan had not yet created its downstream chunk matrix.

Oracle has no Actions runs, check runs or commit statuses at this head, and its workflow directory is absent. Its local 26-test result is not a hosted pass. Pending or absent checks must remain pending or absent in downstream dashboards.

## Findings from the wider portfolio

- **CSV evidence lab issue #8 is already repaired on main.** Inspection of `70d67c834818a3d7ad17f556b551b534bbd87ff7` confirms that reconciliation preserves excluded AION members/status counts and refuses equivalence when any member was not compared. The still-open issue did not justify a duplicate patch.
- **Cinematic Studio security issue #234 is already repaired by [PR #237](https://github.com/reppiks490/new/pull/237)** on canonical development branch `feat/cinematic-orchestrator-v1`, exact commit `9c47b2ac335c57d1f4b133c6e4519285dfb612d5`. All 47 existing Host/Bearer/auth tests passed in a fresh local run, and 11 hosted checks were successful on that feature revision. The repository's different default branch remains a deliberate distinction. No GPU, deployment or device proof follows from these tests.
- **Cash Flow's red source-review gate is actionable evidence.** [Run 48192899996](https://github.com/reppiks490/cash-flow-/actions/runs/48192899996) processed 16 sources: 8 changed, 1 fetch error, 2 requiring manual handling and 5 unchanged. The review step intentionally failed after writing its report. Source changes require review; this was not diagnosed as a runner/install failure.
- **UMBRA has a substantial stacked draft queue.** The snapshot showed 42 open PRs, with existing draft fixes #54/#53 for issues #20/#23. Its synthetic fleet success does not establish production acceptance. Repository-wide push activity also did not mean main had a newer source revision.
- **Historical PR counts are snapshots.** The coverage artifact retains 194 open Cash Flow PRs, 11 in the effort-instructions repository, and the smaller reviewed queues with their original observation context. These numbers are not asserted as current after this session's publications.

The coverage artifact separates four bounded source/PR reviews outside the six canonical repositories, seven activity triages, and 26 metadata-only triages. The six canonical repositories received their own instruction, coordination and active-work review. The evidence supports these stated depths.

## Other active work observed

Other sessions are advancing [Icarus #609](https://github.com/reppiks490/Icarus/pull/609) for the Horizon dashboard, [#605](https://github.com/reppiks490/Icarus/pull/605) and [#606](https://github.com/reppiks490/Icarus/pull/606) for release candidates, [Owner Actions #177](https://github.com/reppiks490/icarus-owner-actions/pull/177) for offline rehearsal and [#178](https://github.com/reppiks490/icarus-owner-actions/pull/178) for inventory impact. These are other sessions' contributions. Their reserved source paths were preserved.

## Remaining integration work

1. Recheck the pending hosted jobs against the exact published heads before source release. Do not inherit success from older branch revisions.
2. Integrate the native Verify runner/assembler regressions and shared validator after coordinating with the composition session. The durable handoff includes the exact remaining defect.
3. Preserve nullable Daedalus measurements in external readers.
4. Treat local test results, hosted checks, benchmark reproducibility and actual deployed/device acceptance as separate evidence.
5. Use the portfolio snapshot to prioritize the existing source-review and stacked-PR queues. Inventory coverage alone is not completion evidence.

No source default-branch merge, deployment, device restart, live broker action, provider collection or credential extraction was performed. Coordination records and this handoff were published separately from source changes.
