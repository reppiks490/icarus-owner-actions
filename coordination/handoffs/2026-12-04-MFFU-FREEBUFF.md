# MFFU engineering continuation — Freebuff entry point

**Date:** 2026-12-04. **Status:** unfinished, paper/synthetic/readback only; live arming disabled.

## Read this first

The owner authorized continuation of the MFFU integration in ICARUS, with no live orders or credentials. Use a separate Freebuff session and branch, not the owner's running engine or the original Codex worktree. Do not start from main alone: the entire unmerged stack is essential. This handoff contains the published Codex work and subsequent ChatGPT changes; it is not a copy of the original private chat transcript.

- Repository: https://github.com/reppiks490/Icarus
- Latest integrated development branch: `chatgpt/mffu-durable-readback-20261204`
- Exact source checkpoint: `d9ee61e08cb11da463654e509b654d72cc95c7ea`
- Source tree: https://github.com/reppiks490/Icarus/tree/d9ee61e08cb11da463654e509b654d72cc95c7ea
- Complete source archive: https://github.com/reppiks490/Icarus/archive/d9ee61e08cb11da463654e509b654d72cc95c7ea.zip
- Coordination issue: https://github.com/reppiks490/Icarus/issues/515
- Current PR: https://github.com/reppiks490/Icarus/pull/530
- Exact-head focused checks: https://github.com/reppiks490/Icarus/actions/runs/47423387218
- Completed five-job qualification (95 focused + 6 HTTP tests per OS, browser passed): a20c80d24702e84ae61e9275f9b4d0985b80f4a7 — https://github.com/reppiks490/Icarus/actions/runs/47422475302
- Isolated main merge rehearsal: https://github.com/reppiks490/Icarus/pull/531 (draft, do not merge).

All four draft PRs are stacked, not merged. The latest checkpoint contains their published ancestry. Do not independently merge or force-push any layer.

| PR | Branch | Published checkpoint |
|---|---|---|
| [513](https://github.com/reppiks490/Icarus/pull/513) | codex/six-firms-icarus-20261203 | b852ed32234118f5f4080670132260b87871da06 |
| [514](https://github.com/reppiks490/Icarus/pull/514) | chatgpt/mffu-strategy-seam-20261203 | 3dd13eca18987844d4ecd494979fa4c2c1fffeb5 |
| [517](https://github.com/reppiks490/Icarus/pull/517) | codex/mffu-device-lifecycle-20261204 | b934264500c0144b74b25d253487ad7ed0a488cc |
| [530](https://github.com/reppiks490/Icarus/pull/530) | chatgpt/mffu-durable-readback-20261204 | d9ee61e08cb11da463654e509b654d72cc95c7ea |

## Start in Freebuff's own environment

Read the current coordination files at https://github.com/reppiks490/icarus-owner-actions/tree/main/coordination, especially START_HERE.md, ACTIVE.md, collisions.json, owner_status.json and directives. Establish your own session and narrow claims. For an existing independent checkout with clean working files, fetch the development branch and create a fresh uniquely named branch in a separate worktree. Do not use reset --hard or overwrite local modifications. If using a new environment, clone the source into a new directory:

```sh
git clone --single-branch --branch chatgpt/mffu-durable-readback-20261204 https://github.com/reppiks490/Icarus.git Icarus-MFFU-Freebuff
cd Icarus-MFFU-Freebuff
git log -1 --format='%H %s'
git switch -c freebuff/mffu-continuation-20261204 d9ee61e08cb11da463654e509b654d72cc95c7ea
git status --short --branch
```

Check the current remote branch/PR first; if it advanced, review and preserve newer commits. The pinned command above is for reproducing this checkpoint, not erasing later work. On a storage-constrained owner PC prefer cloud or an existing isolated authorized checkout; don't create redundant local clones. Use Python 3.11 in a new virtual environment. The focused tests need pytest and tzdata:

```sh
python -m pip install pytest tzdata
python -m pytest -q tests_engine/test_mffu_readback_journal.py tests_engine/test_mffu_ninjatrader_bridge.py tests_engine/test_mffu_policy.py tests_engine/test_mffu_order_lifecycle.py tests_engine/test_mffu_simulation_lifecycle.py tests_engine/test_mffu_risk_evidence.py tests_engine/test_mffu_readback_reconciliation.py tests_engine/test_mffu_offline_reconciliation.py tests_engine/test_mffu_sdk_preflight.py
```

Use repository dependency/CI instructions for full engine integration tests. Never test against the owner runtime DB or actual account credentials. Synthetic fixtures only until genuine, owner-approved platform verification is available.

## What Codex and previous sessions implemented

Read the actual PR descriptions/diffs and the corresponding files, not just this summary.

- PR513: six prop-firm panels, MFFU-first owner pairing and local NinjaTrader account/positions/order readback. Exact program/stage/size/variant selection, public rules preview, one-use code, owner setup guide, stable AddOn downloads. No order route.
- PR514: strategy intent observer seam in emulator/mirrored emulator/runtime. Proposals only, live-bar capture distinct from historical replay, fail-closed observer errors. No broker authority.
- PR517: attach observer to existing/future asset runners; bounded proposal assessment; AddOn local-origin checks, Simulation mode validation, execution/order callbacks and retries; execution Add/Update/Remove semantics, current-session execution count, owner-only account binding, blocked policy conditions. Builder daily-loss sources conflict, leaving threshold unqualified. No actual order commands or broker fill reconciliation.
- Codex's two uncommitted local edits were re-read on the owner PC: installer error example and README command changed default port 8765 to 8791. Both corrections are already represented in downstream source (installer and README), so no additional recovery patch is required. Original dirty worktree was not modified.
- Codex exact #517 head passed all six recorded workflows: tests 47377875445, UI visual 47377875562, configuration 47377875051, performance 47377875230, intelligence 47377875542, OMNIGENESIS 47377875248. This does not mean actual NinjaTrader compile or owner Simulation was verified.

## ChatGPT continuation changes

- `icarus_engine/mffu_readback_journal.py`: bounded private SQLite normalized lifecycle receipts, durable commit before acknowledgment, exact account-name scope, duplicate detection across restart/window eviction, payload conflict rejection, storage failures return 503 and clear observation, 100,000 receipt cap without silent deletion. This is private evidence, not an order/strategy ledger.
- `icarus_engine/mffu_ninjatrader_bridge.py`: receipt integration; authenticated invalid heartbeat invalidates stale display, session expiry at exact boundary, clock rollback cannot extend freshness, no freshness resurrection from archive. Status contains partial readback comparison only while fresh.
- `icarus_engine/mffu_readback_reconciliation.py`: compare bounded callback window by order/execution IDs; handle corrections/removals, duplicate Adds, unmatched observations, conflicts and orphan corrections; report observed quantity matches/mismatches. Never claims full history, positions, strategy reconciliation or execution qualification.
- `icarus_engine/mffu_simulation_lifecycle.py`: isolated deterministic synthetic reference model for submit, partial/full fills, duplicate/conflicting IDs, cancel, replace, protective pairs, flatten, replay, and position mismatch comparison. Fills explicitly supplied by fixtures. No network/API/runtime integration.
- `icarus_engine/mffu_risk_evidence.py`: synthetic evidence contract checking exact account, age, required verification flags, finite values, required/available margin, loss floor, daily loss threshold, closed session and news windows. Caller booleans are synthetic inputs, not evidence of actual firm approval. No route to live authorization.
- `integration/mffu-ninjatrader/Test-IcarusMffuPrerequisites.ps1`: read-only installation/assembly/source inventory, always marks SDK compile and owner E2E unverified.
- Tests: `tests_engine/test_mffu_readback_journal.py`, `test_mffu_simulation_lifecycle.py`, `test_mffu_risk_evidence.py`, `test_mffu_readback_reconciliation.py`.
- Workflow: `.github/workflows/mffu-durable-readback.yml`. Existing engine integration remains blocked for order commands. See `docs/integrations/MFFU.md` and `integration/mffu-ninjatrader/README.md` for existing connection instructions.

## Exact evidence

- 58 focused tests passed on each OS at 0a9a65e320cf12e7cdfa050924a7d2069bd3dfb2; https://github.com/reppiks490/Icarus/actions/runs/47416073026.
- 71 focused tests passed on each OS at 804332f96c3d851173db9834bf1f5d1b283cf5a4; Windows PowerShell parser passed; https://github.com/reppiks490/Icarus/actions/runs/47417126819.
- Earlier ab071f82f5a5d47f84b8e58b8f0b5c144271a91b: Linux 75 tests passed, Windows 75 tests passed; https://github.com/reppiks490/Icarus/actions/runs/47417377959. Full regression workflows must be checked on latest head, not assumed from prior green runs.
- Genuine NinjaTrader SDK compilation, account-owner Simulation E2E, actual agreement, account-specific margin and complete execution history remain unverified. The owner PC previously lacked the NinjaTrader Core DLL. Do not interpret a static source check, synthetic test, or SDK-file inventory as an actual platform compile.

## Remaining engineering and verification gates

1. Finish reviewing the newest exact-head PR530 checks. Real HTTP tests, SQLite contention/concurrent duplicate tests and owner-panel comparison are now implemented. Finish the latest browser gate, true server-process restart and transport-loss tests, durable retention/permissions and bounded-load benchmarking. Do not treat account readback as strategy reconciliation.
2. Build a stronger **offline** reconciliation harness against explicit complete synthetic snapshots, ordered execution identities, baseline positions, corrections, fees and independently known expected results. Verify restart/replay and missing-data handling. Do not derive real broker positions or firm P&L from an incomplete callback window.
3. Expand synthetic lifecycle fault coverage: disconnected transport, late/duplicate acknowledgments, ambiguous outcomes, partial cancellation and replacement, protective-order failure, restart with working orders, stale evidence. Compare actual strategy proposal stream to replay expectations; paper fills are not broker confirmations.
4. Verify current official MFFU rules from source and exact account-specific agreement, program, stage, size, add-ons, drawdown/session alignment, holiday schedule, permitted instruments, scaling, news restrictions and per-contract margin. Keep conflicting or missing values blocked. Do not manufacture provider receipts or infer futures leverage from account balance.
5. Obtain genuine NinjaTrader SDK on an authorized account-owner device and compile the actual AddOn inside NinjaTrader, then validate connection/readback in the owner's Simulation session. No credential collection, copying or real trades. Build evidence-backed integration tests and preserve exact logs, versions and immutable source head. No hosted preview qualifies local broker integration.
6. Maintain no-live-arming owner constraint. Actual submit/cancel/change/flatten/protection transport and broker-confirmed strategy-ledger reconciliation remain incomplete. Any future work must first honor platform/account permissions and remain within explicitly approved simulation-only scope; do not add an active live order path or bypass risk gates. The MFFU build is NOT ready for live funded-account execution.
7. Review and reconcile the stack with current main without rewriting history or losing unique commits, preserve the original Codex branch and local modifications. No merge until relevant exact-head verification and coordination approval. Mobile is not a release requirement for the friend's desktop. Do not upgrade his already working paper installation with this draft integration until qualified.

## Working instructions for Freebuff

Act on the remaining engineering tasks, not just status reports. Use the repository's TDD process, keep the work isolated, record exact test commands/results and commits on issue 515 and the coordination bus. Continue on a new branch; preserve running systems. Report what is implemented versus tested versus externally blocked. Do not request or expose credentials, do not enable broker arming, and do not claim readiness from synthetic tests alone. Keep MFFU priority; no unrelated creative or mobile work.


## Continuation checkpoint — subsequent ChatGPT work

Source checkpoint: `466c8b7645200317e5807d372bb6f71eb1634e68` (19 files changed relative to PR517; current PR530 is a draft and mergeable in GitHub's structural check only). All prior published ancestry preserved. The new owner-only server access control, malformed callback invalidation and stricter product/risk preview are actual engine changes. The broker order command endpoint still returns no orders.

### Actual server integration
- `tests_engine/test_mffu_http.py` exercises the real loopback HTTP server with synthetic accounts: owner/viewer permission checks, legacy workspace privacy, one-use code, token supersession, duplicate/conflicting events, private SQLite commits, 503 storage failure and malformed callbacks, query rejection, empty commands. It has five tests.
- Before the repair, Linux job 145341508468 at run 47418793138 reproduced two failures: viewer telemetry returned 200 and invalid-token malformed events were validated before authentication. After the repair, all five HTTP tests passed on Linux and Windows.
- `icarus_engine/server.py`: owner-only direct account readback; private MFFU details suppressed on legacy command-center snapshots unless authenticated as owner. Authenticated malformed callback JSON invalidates the active readback. Unknown tokens cannot clear another session.
- `icarus_engine/mffu_ninjatrader_bridge.py`: authenticate lifecycle callback before validation; clear fresh observation on invalid authenticated event or journal failure. Old invalid-field tests now isolate each case with a fresh heartbeat and prove new events cannot be accepted until a valid heartbeat returns.
- Added real SQLite write-lock contention and eight concurrent duplicate receipt requests; verify no false acknowledgment, intact database and exact-once receipt.

### Risk preview
- `icarus_engine/mffu_policy.py`: reject boolean/string/nonfinite account risk metrics and snapshot times; explicit regular product hours for HE/LE and ZC in America/Chicago, in addition to the firm-wide session. ZS/ZM/ZL/ZW public schedule rows conflict with or are ambiguous relative to exchange schedules; report a source conflict instead of inferring availability. These are additional blockers, not broker qualification. Holiday hours, exact agreement and margin are still unresolved.
- Sources rechecked 2026-12-04: https://help.myfundedfutures.com/en/articles/9735811-futures-instrument-list ; https://help.myfundedfutures.com/en/articles/8230009-news-trading-policy ; https://help.myfundedfutures.com/en/articles/14290805-builder-plan-50k-a-comprehensive-guide ; https://help.myfundedfutures.com/en/articles/13745661-payout-policy-overview-best-and-fastest-prop-firm-payouts ; https://www.cmegroup.com/markets/agriculture/oilseeds/soybean/specs . Builder DLL conflict persists; do not invent enforceable threshold. The two-minute release window and current restricted products remain public rules rather than account-specific proof.

### Owner panel
- `icarus_engine/connections-ui.js`: fresh partial order/execution comparison shows quantity matches/mismatches, unmatched executions, corrections, conflicts, missing identities and duplicates. Explicitly says complete history/strategy reconciliation not verified; stale status removes comparison on refresh.
- `tests_engine/test_connections_layout_browser.py::test_mffu_comparison_panel_uses_real_readback_and_never_claims_reconciliation` uses actual local HTTP callbacks and Chromium, not a mocked bridge payload. Dedicated browser job is included on latest source head; inspect actual result before claiming pass.

### Verified checkpoint and commands
- `f522cb8035459c4ee4e26e6ea9d19564e01bdb2a`: 84 focused tests + 5 HTTP tests passed on **each** Windows and Linux, all four dedicated jobs succeeded, including Windows prerequisite script parse. https://github.com/reppiks490/Icarus/actions/runs/47419483153 .
- Newer `466c8b7645200317e5807d372bb6f71eb1634e68` includes the owner panel and browser test; the exact-head five-job workflow is https://github.com/reppiks490/Icarus/actions/runs/47419651295 . Recheck conclusions; the earlier green checkpoint is not proof of browser success.
- Earlier full regression run at ab071f82f5a5d47f84b8e58b8f0b5c144271a91b: four auxiliary workflows passed; full tests and visual-contract were cancelled as later commits superseded them. Do not mark broad regression verified.
- Reproduce HTTP tests from an isolated venv: `python -m pip install -e ".[dev,bridge]" "cryptography>=44,<47"` then `python -m pytest -q tests_engine/test_mffu_http.py`.
- For browser: `python -m pip install playwright`, `python -m playwright install chromium` (Linux system deps may be needed), then `python -m pytest -q tests_engine/test_connections_layout_browser.py::test_mffu_comparison_panel_uses_real_readback_and_never_claims_reconciliation`.
- Next priorities: latest exact-head browser and full regression fixes; explicit baseline/ordered offline fill reconciliation, genuine NinjaTrader SDK compile, owner-operated Simulation readback, actual account rules and margin. No transport that places or modifies real orders, no live arming. The existing working independent paper ZIP is unchanged. Do not deploy this unfinished branch to it.



## Third continuation checkpoint — reconciliation, restart, release qualification

Latest integrated source: `d9ee61e08cb11da463654e509b654d72cc95c7ea`. Draft #530 now has 24 changed files relative to Codex #517. Original #513/#514/#517 ancestry and the earlier verified checkpoints remain intact. Do not mistake this branch for an installed or live-qualified release.

### Implemented and verified foundation
- Fixed the browser test to select the real My Funded Futures firm in the dropdown. Previous failure showed the new comparison in the DOM but hidden because another firm was selected. No weakening of the visibility assertion.
- `icarus_engine/mffu_offline_reconciliation.py` and `tests_engine/test_mffu_offline_reconciliation.py`: strictly synthetic complete-fixture verifier. Explicit starting positions, contiguous sequence coverage, exact execution identity and Add/Update/Remove handling, Decimal fee comparisons and mismatch reporting. Rejects unknown schemas, missing baseline/coverage, orphan corrections, duplicates, changed identities and malformed quantities/fees. Does not reconcile actual broker records, calculate real account P&L, or authorize orders.
- `tests_engine/test_mffu_http.py`: additional real isolated server-process test. Commit an observation while discarding its HTTP response; terminate the process; restart using the same private state directory; confirm old bridge token is rejected, fresh pairing is required, replay is deduplicated, current observation window remains empty, SQLite integrity check passes and commands remain empty. No actual order transport.
- Exact checkpoint `a20c80d24702e84ae61e9275f9b4d0985b80f4a7`: all five dedicated jobs passed: 95 focused + 6 actual HTTP integration tests per OS, one real Chromium browser test. https://github.com/reppiks490/Icarus/actions/runs/47422475302 .

### Broad regression repair
- Full Linux engine test job 145344535734 on earlier head failed 30 intelligence gateway/command plane tests with FastAPI telemetry get_logger signature error. Previous fully green Codex job 145197868413 used FastAPI 0.165.1, MCP 2.3.0, OpenTelemetry API 1.45.3; the failed install used same FastAPI/MCP and API 1.46.0.
- `pyproject.toml` optional bridge dependency pins the prior-green API 1.45.3. Dedicated regression job (pip check plus command plane, gateway review/security/SSE/WebSocket) passed 64 tests on head a431833e1106da9b2854df602243bbf6d6cd52f9, job 145356019100. This is a candidate compatibility repair verified against the affected suite, not yet full regression approval. Review upstream compatibility and security before removing or carrying pin into a final release.
- `connections-ui.js`: client clears previous telemetry before refresh, on owner token input, failed refresh and hidden tab; uses request generation to discard stale responses; limits display duration to remaining five-second observation freshness minus request elapsed time. New browser test advances the browser clock to assert expiry and checks invalid-token clearing. Earlier browser pass preceded these extensions.
- Exact extended UI/dependency checkpoint a431833e1106da9b2854df602243bbf6d6cd52f9, run 47422964155 status at this handoff: dependency-regression=success; http-integration (ubuntu-latest)=success; readback (windows-latest)=success; http-integration (windows-latest)=success; readback (ubuntu-latest)=success; browser-integration=success.

### SDK and account-specific evidence
- Actual read-only inspection of NQMoney_Machine: NinjaTrader.Core.dll absent, NinjaTrader.Gui.dll absent, NinjaTrader desktop process absent, free C drive ~3704 MiB. Did not install software or touch existing worktrees. Genuine SDK compile cannot be performed in this environment.
- `integration/mffu-ninjatrader/Test-IcarusMffuPrerequisites.ps1` now records assembly/file versions, SHA256, managed metadata and installed AddOn source hash versus expected hash. It omits absolute paths and private account data and always reports actual compile, Simulation and execution authority false. Test uses placeholder DLLs and mismatched source; cannot count as real SDK qualification. Updated integration README explains genuine owner-device compile/evidence steps. Official source: https://static.ninjatrader.com/support/helpGuides/nt8/compiling.htm .
- Extended synthetic `mffu_risk_evidence.py` to distinguish explicit no-DLL from missing/conflicted daily loss rule, require complete session calendar coverage even when events list empty, validate session start/end and USD margin/account currency. No actual account rules are established by this model.
- Rechecked MFFU official news and Builder sources on 2026-12-04: https://help.myfundedfutures.com/en/articles/8230009-news-trading-policy ; https://help.myfundedfutures.com/en/articles/11802636-traders-evaluation-simplified ; https://help.myfundedfutures.com/en/articles/17005296-builder-plan-100k-comprehensive-guide ; https://help.myfundedfutures.com/en/articles/13745661-payout-policy-overview-best-and-fastest-prop-firm-payouts . General payout overview and specific stage/plan daily-loss descriptions differ. Retain explicit account-specific rule blocker; no live calendar or margin qualified.

### Main integration rehearsal and newest gates
- Main snapshot 18ba53a483c604480010918f9ae4bebdd1a254bc diverged 45 commits from common merge-base 6922c7727c58ab275592b1c1c5a4cd31bfe86a38, stack 175 commits. Comparison reports no changed-path intersection (80 main / 39 stack files). This does not prove compatibility.
- Created **draft PR #531** https://github.com/reppiks490/Icarus/pull/531 targeting isolated base branch `chatgpt/mffu-main-rehearsal-20261204` at that exact main snapshot. GitHub reports mergeable; no merge or deployment. Combined PR CI must be reviewed separately. Full regression gate: https://github.com/reppiks490/Icarus/actions/runs/47423582880 . Do not merge the rehearsal.
- Exact current six-job run https://github.com/reppiks490/Icarus/actions/runs/47423387218 at d9ee61e08cb11da463654e509b654d72cc95c7ea. Observed at publication: readback (ubuntu-latest)=queued; http-integration (windows-latest)=queued; dependency-regression=queued; http-integration (ubuntu-latest)=queued; readback (windows-latest)=queued; browser-integration=queued. Recheck before claiming any latest-head pass. Full suite and browser must not be inferred from earlier green checkpoints.

### Prioritized remaining work for Freebuff
1. Read current exact-head CI, investigate new failures rather than skipping tests. Recheck dependency pin and both original PR #530 and isolated main rehearsal #531.
2. Keep offline fixture verifier separate from actual broker evidence. Next develop complete read-only broker history acquisition/sequence and explicit baseline provenance only in authorized Simulation, then compare actual execution identities, fees and position snapshots to independent expected state. No inference of completeness from partial callbacks.
3. Continue safe synthetic lifecycle fault scenarios (partial protective fills, late callbacks, ambiguous cancel/change outcome and recovery), but actual submit/cancel/change/flatten/protection transport and strategy-ledger reconciliation are not implemented. Do not route live orders or bypass no-arming constraint.
4. Obtain genuine SDK on authorized account owner's device; actual NinjaScript Editor compilation and account-owner-operated Simulation readback/connection verification remain external gates. Preflight hashes/metadata are only evidence inventory. Do not install on storage-constrained owner PC or upgrade working independent paper ZIP with this unfinished branch.
5. Obtain exact account agreement and rule clarification, reliable account-specific margin/product/session/holiday/news evidence. Do not accept caller booleans or public preview as qualification. Keep all risk gates fail closed.
6. Preserve original local Codex modifications and running ICARUS, no force pushes, no merging without exact-head green and coordination approval. Keep live arming disabled.

