# Codex handoff — ICARUS federation blocker sweep (2026-12-03)

Session: `codebuff-20261203-blocker-sweep` (Codebuff). This grants no live
execution authority.

**Evidence ledger:** `coordination/evidence/codebuff-20261203-blocker-sweep.json`.
Claim IDs below (`GATE-*`, `HB-*`, `PR485-*`, `CLOSE-*`, `DRAFT-*`, `SAFE-*`)
resolve there to a statement, repo, pinned ref, observation time, source and
snapshot flag. Events under `coordination/events/` are immutable history; the
ledger is the current index. Claims marked `snapshot:true` drift and must be
refetched before acting.

## 0. Invariants (SAFE-01..SAFE-03)

- `execution_authorized=false`; live broker arming remains disabled.
- The peer-packet freshness bound is still **1800 s** (`SAFE-02`).
- The live packet reports `execution_authorized`, `production_decision_authorized`
  and `peer_write_authorized` all false (`SAFE-01`).
- No credentials, provider spend, live orders, or scheduler authority was added.
- `reppiks490/Icarus` and `reppiks490/Icarus-engine` remain one source-qualified
  federation; coordination records live in `reppiks490/icarus-owner-actions`.

## 1. Engine peer-freshness heartbeat (GATE-01..GATE-08)

Merged `#292`–`#297`: a 20-minute chain heartbeat, every entry point chain-mode,
the successor dispatched before the first export with three bounded retries, the
dispatch moved to the **first job step** before checkout (`#296`), and structural
ordering gates that fail if the queue step stops being first or the `DISPATCHED`
guard moves after the export (`#297`).

Merged SHAs, merge times and the 12 passing checks per PR: `GATE-01..GATE-06`.
The three structural assertions are mutation-checked (`GATE-07`): a dummy setup
step before the queue step, a job-level `if: false`, or moving the guard after
the first export each fail the contract; restoring passes. Local contract:
**29 passed** (`GATE-08`).

**Why the queue step is still inline.** It runs before `actions/checkout`, so it
cannot call a checked-out `tools/` script. Extracting the post-checkout export
and push loops is possible; extracting the queue step would reintroduce the
strandable window #296 closed. Do not "simplify" it into a repo script.

## 2. Live heartbeat: the handoff happened (HB-13..HB-21, LIVE-01..LIVE-05)

The #292 slot holder ran fifteen refreshes and completed **success** at
06:47:07Z (`LIVE-01`); its last packet was `15d39ccc` at 06:47:00Z. The queued
queue-first run **`47043261660`** (workflow_run, head `e72e33a8`, contains
#296/#297) started at **06:47:10Z**. Its first step, "Queue the successor
heartbeat before setup can fail", completed **before checkout**, and a
`workflow_dispatch` successor **`47052710231`** (head `15d39ccc`) appeared at
**06:47:14Z** (`LIVE-02`, `LIVE-03`). The old holder dispatched only once, at
02:06:19Z, so this successor is the new first step's.

The run then completed checkout/setup and exported its first packet
**`185c2e71` at 06:51:00Z** (`LIVE-04`); the export step is still inside its
15-refresh window. The exact `PEER_HEARTBEAT_SUCCESSOR_QUEUED=1` line is only
downloadable after the run completes; the step success plus the successor
creation are the live proxy (`LIVE-05`). Confirm that line and the successor's
own first step when the run ends — then the chain is self-sustaining.

Pending run IDs churn by single-slot design (`HB-16`): `47039876455` was
replaced, `47040742710` was pending at 05:18Z, `47042596233` at 05:26Z, and
`47043261660` at 05:31Z. Current snapshot (07:16Z): `47043261660` holds the slot
in progress, `47052710231` is cancelled, and `47056634823` (`8188ba24`) is the
newest pending run. The newest pending run wins. Do not anchor on an ID, and do
not dispatch duplicates to "unstick" one.

What remains (`HB-18`, `LIVE-05`):

1. The exact `PEER_HEARTBEAT_SUCCESSOR_QUEUED=1` line in the first step log,
   downloadable only after run `47043261660` completes its 15-refresh window.
   The step's success and the 06:47:14Z successor creation are the live proof
   already observed; do not claim the line itself was seen.
2. The 06:47:14Z successor `47052710231` was cancelled by 07:16:48Z and replaced
   by pending `47056634823` (`8188ba24`), so it will never start. No dispatched
   successor has started or dispatched its own successor; until one does, do not
   call the chain recursively proven. Other workflow_run triggers can replace a
   queued successor, so always re-read the newest pending run before acting.
3. The export path is running (`PEER_HEARTBEAT_REFRESH` lines; `DISPATCHED` is in
   `$GITHUB_ENV`, not printed). A dispatch-retry failure has not been induced and
   must not be induced in this repository while live: the step dispatches
   `--ref main` into the same concurrency group. Use a fork.

To find the current state instead of guessing IDs:

```bash
# Who holds the slot, and what is queued behind it
gh run list --workflow=interrepo-peer-intelligence.yml --status in_progress \
  --json databaseId,headSha,startedAt,event
gh run list --workflow=interrepo-peer-intelligence.yml --status pending \
  --json databaseId,headSha,createdAt,event

# The first step's proof on the post-handoff run
gh run view <run-id> --log | grep -E "PEER_HEARTBEAT_SUCCESSOR_QUEUED|Successor dispatch"

# The successor it queued (created after the run's startedAt)
gh run list --workflow=interrepo-peer-intelligence.yml --event workflow_dispatch \
  --limit 5 --json databaseId,status,headSha,createdAt

# The export step's export path (DISPATCHED is not printed)
gh run view <run-id> --log | grep -E "PEER_HEARTBEAT_REFRESH|refresh_packet|Successor dispatch failed"
```

`cl-federation-watch` remains the external monitor; the 4×-daily schedule is
restart insurance, not the clock.

Operational reference (mechanics, failure modes, gates):
`reppiks490/Icarus-engine:docs/agent-handoffs/PEER_HEARTBEAT_RUNBOOK.md`
(Engine #298, `DOC-01`).

## 3. Icarus #485 (PR485-01..PR485-10)

PR `reppiks490/Icarus#485`, branch `codex/icarus-cloud-readiness-20261026`,
head **`5eed06594c3556f027ecdd5c50b3ec7ad297cd7c`**, draft and `MERGEABLE`.
Hosted state: **41 checks pass, 1 skipped, 0 pending or failed** (`PR485-08`),
including `engine-windows`, both Windows contract jobs, `dashboard-scroll` and
the browser job.

Commit history and parentage: `PR485-02..PR485-07` (`9c8d227e` is the merge;
`3a24eebc` and `4634bd2e` are its children; then `94440d1a`, `745d5e97`,
`5eed0659`). The ledger is the only place that lists them.

**Remaining gate (`PR485-09`, owner-side):** the PR body requires executing the
three native Windows contracts and the actual PC capture / rendered-UI checks
before restarting. Until the owner performs them, the PR stays draft and
unmerged even though every hosted check is green. The same applies to Engine
`#260`. No claim is made here that the rendered UI was seen.

Local evidence (`PR485-10`): `test_world_immersion.py` 12 passed; the two
workspace browser cases 5/5 green. The full 96-test workspace browser serial run
is not deterministic under load: `test_common_controls_csv_and_ledger_navigation_keep_identity`
returned a `None` receipt once after the injected busy 409, then passed 2/2 in
isolation; the hosted browser job passed. Treat the hosted job as authoritative;
do not call the whole file locally green from a partial run.

## 4. Closed elsewhere and intentional drafts

Closed/merged (`CLOSE-01..CLOSE-04`): Icarus issue #504 (peer freshness) at
02:28:46Z; Engine issue #291 ([CL] Federation health) at 02:11:34Z; Engine #137
merged `a88ed025`; Engine #173/#167 closed as superseded coordination snapshots.
These are issues, not pull requests; use `gh issue view` for #504/#291.

Open drafts stay behind their gates (`DRAFT-01..DRAFT-04`). Per-PR head, base,
checks, gate and blocker are in
`coordination/handoffs/2026-12-03-engine-draft-triage.md`; do not force them.
One body correction is worth making: #260 still says the scheduled-only export
contract is unchanged, which predates #292.

## 5. Residual risk

- The queue step must stay inline before checkout (section 1). Only the
  post-checkout export/push loops are safe to extract; the queue step is not.
- `test_access_control` retains a 500 ms latency bound observed at 516 ms once
  on a superseded run. Current heads pass; do not raise it without evidence.
- The chain depends on GitHub honoring same-repo `workflow_dispatch` from
  `GITHUB_TOKEN` and on the 6-hour job ceiling. After #296/#297, the remaining
  unqueued-successor paths are the runner never starting the job or all three
  dispatch attempts failing; the latter exports once, fails visibly, and leaves
  the schedule/watch as recovery.
- `browser_depth.cjs` and the workspace browser suite stay timing-sensitive by
  nature (live polling, Chromium). The identified races are fixed; the suites are
  not immune to machine load.
- The heartbeat workflow remains ~200 lines of inline bash. That is partly
  irreducible because of the pre-checkout queue step; the post-checkout loops
  are the realistic extraction target.

## 6. Verification

Heartbeat discovery, step-log markers, failure modes and the mutation checks are
in `Icarus-engine:docs/agent-handoffs/PEER_HEARTBEAT_RUNBOOK.md` (`DOC-01`), not
repeated here. Locally reproduced evidence: Engine contract **29 passed**; world
immersion **12 passed**; the two workspace admission cases **2/2**. Coordination
records: `python -m coordination_fabric validate` (now also validates the
evidence ledger and summary ranges).

## 7. Parallel UI work (separate session)

`reppiks490/Icarus#508` is a presentation-only redesign of `/command` from
session `codebuff-20261203-orbital-command-design`. It changes only
`intelligence-command.css` and `.html`; every id, form name and the JavaScript
are unchanged, and there is no execution or gate change. Final head `8e4e6817`
passed every exact-head engine, Windows and mobile check and merged as
`fce20348` at 08:30:13Z. Coordination claim `#102` merged as `1bbe879`; the
correcting UPDATE `#103` merged as `72954d8`. This does not affect the
heartbeat or #485.

## 8. Do not

- Do not arm live broker execution or reinterpret paper connectivity as live.
- Do not lower the 1800 s freshness bound, the source-contract assertions, or the
  lane-witness checks to make CI pass.
- Do not cancel the concurrency slot holder, force-push the heartbeat branch, or
  delete branches to "clean up" the queue.
- Do not mark #485 ready or merge it before the owner's PC capture/rendered-UI
  check; do not claim that check was performed here.
- Do not treat pending heartbeat runs as failures, and do not anchor on a pending
  run ID — it churns by design.
- Do not induce a dispatch failure in this repository while the chain is live;
  it dispatches into the same group and can replace the real successor.
