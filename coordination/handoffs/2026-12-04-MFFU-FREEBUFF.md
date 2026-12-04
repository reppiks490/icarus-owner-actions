# MFFU engineering continuation — Freebuff entry point

**Date:** 2026-12-04. **Status:** unfinished, paper/synthetic/readback only; live arming disabled.

## Read this first

The owner authorized continuation of the MFFU integration in ICARUS, with no live orders or credentials. Use a separate Freebuff session and branch, not the owner's running engine or the original Codex worktree. Do not start from main alone: the entire unmerged stack is essential. This handoff contains the published Codex work and subsequent ChatGPT changes; it is not a copy of the original private chat transcript.

- Repository: https://github.com/reppiks490/Icarus
- Latest integrated development branch: `chatgpt/mffu-durable-readback-20261204`
- Exact source checkpoint: `ab071f82f5a5d47f84b8e58b8f0b5c144271a91b`
- Source tree: https://github.com/reppiks490/Icarus/tree/ab071f82f5a5d47f84b8e58b8f0b5c144271a91b
- Complete source archive: https://github.com/reppiks490/Icarus/archive/ab071f82f5a5d47f84b8e58b8f0b5c144271a91b.zip
- Coordination issue: https://github.com/reppiks490/Icarus/issues/515
- Current PR: https://github.com/reppiks490/Icarus/pull/530
- Exact-head focused checks: https://github.com/reppiks490/Icarus/actions/runs/47417377959

All four draft PRs are stacked, not merged. The latest checkpoint contains their published ancestry. Do not independently merge or force-push any layer.

| PR | Branch | Published checkpoint |
|---|---|---|
| [513](https://github.com/reppiks490/Icarus/pull/513) | codex/six-firms-icarus-20261203 | b852ed32234118f5f4080670132260b87871da06 |
| [514](https://github.com/reppiks490/Icarus/pull/514) | chatgpt/mffu-strategy-seam-20261203 | 3dd13eca18987844d4ecd494979fa4c2c1fffeb5 |
| [517](https://github.com/reppiks490/Icarus/pull/517) | codex/mffu-device-lifecycle-20261204 | b934264500c0144b74b25d253487ad7ed0a488cc |
| [530](https://github.com/reppiks490/Icarus/pull/530) | chatgpt/mffu-durable-readback-20261204 | ab071f82f5a5d47f84b8e58b8f0b5c144271a91b |

## Start in Freebuff's own environment

Read the current coordination files at https://github.com/reppiks490/icarus-owner-actions/tree/main/coordination, especially START_HERE.md, ACTIVE.md, collisions.json, owner_status.json and directives. Establish your own session and narrow claims. For an existing independent checkout with clean working files, fetch the development branch and create a fresh uniquely named branch in a separate worktree. Do not use reset --hard or overwrite local modifications. If using a new environment, clone the source into a new directory:

```sh
git clone --single-branch --branch chatgpt/mffu-durable-readback-20261204 https://github.com/reppiks490/Icarus.git Icarus-MFFU-Freebuff
cd Icarus-MFFU-Freebuff
git log -1 --format='%H %s'
git switch -c freebuff/mffu-continuation-20261204 ab071f82f5a5d47f84b8e58b8f0b5c144271a91b
git status --short --branch
```

Check the current remote branch/PR first; if it advanced, review and preserve newer commits. The pinned command above is for reproducing this checkpoint, not erasing later work. On a storage-constrained owner PC prefer cloud or an existing isolated authorized checkout; don't create redundant local clones. Use Python 3.11 in a new virtual environment. The focused tests need pytest and tzdata:

```sh
python -m pip install pytest tzdata
python -m pytest -q tests_engine/test_mffu_readback_journal.py tests_engine/test_mffu_ninjatrader_bridge.py tests_engine/test_mffu_policy.py tests_engine/test_mffu_order_lifecycle.py tests_engine/test_mffu_simulation_lifecycle.py tests_engine/test_mffu_risk_evidence.py tests_engine/test_mffu_readback_reconciliation.py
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
- Latest ab071f82f5a5d47f84b8e58b8f0b5c144271a91b: Linux 75 tests passed, Windows 75 tests passed; https://github.com/reppiks490/Icarus/actions/runs/47417377959. Full regression workflows must be checked on latest head, not assumed from prior green runs.
- Genuine NinjaTrader SDK compilation, account-owner Simulation E2E, actual agreement, account-specific margin and complete execution history remain unverified. The owner PC previously lacked the NinjaTrader Core DLL. Do not interpret a static source check, synthetic test, or SDK-file inventory as an actual platform compile.

## Remaining engineering and verification gates

1. Finish reviewing the exact-head PR530 checks. Add HTTP integration tests for receipt storage failure, account identity, session expiry, duplicate/conflicting payloads, disconnect/restart and unchanged empty command response. Validate SQLite retention/permissions and contention under bounded load. Surface partial comparison on the owner panel without marking it verified.
2. Build a stronger **offline** reconciliation harness against explicit complete synthetic snapshots, ordered execution identities, baseline positions, corrections, fees and independently known expected results. Verify restart/replay and missing-data handling. Do not derive real broker positions or firm P&L from an incomplete callback window.
3. Expand synthetic lifecycle fault coverage: disconnected transport, late/duplicate acknowledgments, ambiguous outcomes, partial cancellation and replacement, protective-order failure, restart with working orders, stale evidence. Compare actual strategy proposal stream to replay expectations; paper fills are not broker confirmations.
4. Verify current official MFFU rules from source and exact account-specific agreement, program, stage, size, add-ons, drawdown/session alignment, holiday schedule, permitted instruments, scaling, news restrictions and per-contract margin. Keep conflicting or missing values blocked. Do not manufacture provider receipts or infer futures leverage from account balance.
5. Obtain genuine NinjaTrader SDK on an authorized account-owner device and compile the actual AddOn inside NinjaTrader, then validate connection/readback in the owner's Simulation session. No credential collection, copying or real trades. Build evidence-backed integration tests and preserve exact logs, versions and immutable source head. No hosted preview qualifies local broker integration.
6. Maintain no-live-arming owner constraint. Actual submit/cancel/change/flatten/protection transport and broker-confirmed strategy-ledger reconciliation remain incomplete. Any future work must first honor platform/account permissions and remain within explicitly approved simulation-only scope; do not add an active live order path or bypass risk gates. The MFFU build is NOT ready for live funded-account execution.
7. Review and reconcile the stack with current main without rewriting history or losing unique commits, preserve the original Codex branch and local modifications. No merge until relevant exact-head verification and coordination approval. Mobile is not a release requirement for the friend's desktop. Do not upgrade his already working paper installation with this draft integration until qualified.

## Working instructions for Freebuff

Act on the remaining engineering tasks, not just status reports. Use the repository's TDD process, keep the work isolated, record exact test commands/results and commits on issue 515 and the coordination bus. Continue on a new branch; preserve running systems. Report what is implemented versus tested versus externally blocked. Do not request or expose credentials, do not enable broker arming, and do not claim readiness from synthetic tests alone. Keep MFFU priority; no unrelated creative or mobile work.
