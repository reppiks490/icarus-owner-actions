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

| PR | What changed |
|---|---|
| #292 | Replaced the throttled cron with a 20-minute chain heartbeat: 15 refreshes, `HEARTBEAT_SECONDS=1200`, `timeout-minutes: 350`, same-repo `workflow_dispatch` successor. |
| #293 | Every entry point (`workflow_run`, `push`, `schedule`, `workflow_dispatch`) is chain-mode; removed the job-level `workflow_run` skip that could occupy the queue without replacing itself. |
| #294 | Dispatched the successor before the first export, with a one-export-then-fail fallback. |
| #295 | Added three bounded retries with increasing backoff around the dispatch. |
| #296 | Moved the dispatch to the **first job step**, before checkout/setup/pip install, using `--repo "$GITHUB_REPOSITORY"`; records `DISPATCHED` for the export step. |
| #297 | Test-only: asserts the queue step is the **first** step, the `DISPATCHED` guard precedes the first export, and no job-level `if:` can skip the export job. |

Merged SHAs, merge times and the 12 passing checks per PR: `GATE-01..GATE-06`.
The three structural assertions are mutation-checked (`GATE-07`): a dummy setup
step before the queue step, a job-level `if: false`, or moving the guard after
the first export each fail the contract; restoring passes. Local contract:
**29 passed** (`GATE-08`).

**Why the queue step is still inline.** It runs before `actions/checkout`, so it
cannot call a checked-out `tools/` script. Extracting the post-checkout export
and push loops is possible; extracting the queue step would reintroduce the
strandable window #296 closed. Do not "simplify" it into a repo script.

```bash
cd <engine-worktree>
PYTHONPATH=. python -m pytest tests_engine/test_peer_export_workflow.py tests_engine/test_interrepo_bridge.py -q
```

## 2. Live heartbeat, attributed (HB-01..HB-18)

Twelve consecutive refreshes were observed through commit `a33570c7` at
05:46:51Z (`HB-01..HB-12`); this is the 05:47Z snapshot, and later
refreshes are expected. The cadence is 20m02s–20m05s, about 20m03s (`HB-13`).
**All twelve came from run `47016739064`** (push, head `69099802`, started
02:04:18Z), the #292 chain (`HB-14`). They are not proof that the queue-first
code has run live.

The handoff is estimated at **~06:47Z**: first export 02:06:16Z plus 14 sleeps
(nominal 1200 s gives 06:46:16Z; observed cadence gives ~06:46:58Z). The estimate
is not a commitment (`HB-15`). At 05:47:23Z the packet was 32 s old, inside the
1800 s bound (`HB-17`).

Pending run IDs churn by single-slot design (`HB-16`): `47039876455` was
replaced, `47040742710` was pending at 05:18Z, `47042596233` at 05:26Z, and
`47043261660` at 05:31Z. The newest pending run wins. Do not anchor on an ID,
and do not dispatch duplicates to "unstick" one.

What still needs live proof after ~06:47Z (`HB-18`):

1. The first run on the queue-first version exports its first packet.
2. Its first step queues the successor before checkout. `gh workflow run` prints
   no run ID; the step log says `PEER_HEARTBEAT_SUCCESSOR_QUEUED=1`, and the
   successor appears as a `workflow_dispatch` run created after the handoff.
3. The export step runs (`PEER_HEARTBEAT_REFRESH=<n>` lines, no dispatch-failure
   message). `DISPATCHED=1` is written to `$GITHUB_ENV`, **not printed**.
4. The successor takes over and starts its own 20-minute cadence.
5. To exercise the failure path, do **not** induce it in this repository while
   the chain is live: the step dispatches `--ref main` into the same global
   concurrency group, so a failing test can replace the real pending successor.
   Use a fork or a renamed copy with its own concurrency group.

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

The commit history is in the ledger (`PR485-02..PR485-07`). In order:
`9c8d227e58` merged main `9b960cc0` and resolved the two conflicts;
`3a24eebc` **dropped the obsolete duplicate** scroll-highlight case (it is a
child of the merge, not the merge); `4634bd2e` restored real-browser coverage;
`94440d1a` made it a true regression (removing `updateScrollFocus(true)` times
out after 30 s; restoring gives 12 passed); `745d5e97` fixed the DOM-churn
fixture; `5eed0659` fixed the retryable busy-409 setup race. Do not repeat the
older claim that `3a24eebc` merged main.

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

Open drafts stay behind their gates (`DRAFT-01..DRAFT-04`):

| PR | Gate |
|---|---|
| `Icarus-engine#260` | Auth hardening companion to #485; land with or after the #485 PC verification. Its body predates #292 and still claims the scheduled-only export contract is unchanged; rebase and correct that sentence before review. |
| `Icarus-engine#142` | FR-1 code. The #137 gate is satisfied, but #209 is stacked on it, and it still needs the second leakage/null/cost/fill/ledger review. |
| `Icarus-engine#209` | FR-1 repair; review was clear at `54edacb0`, but ambiguous unversioned explorer overlap and stale frozen historical snapshots remain explicitly blocked. |
| `Icarus-engine#141` | Atlas advisory; prospective-evidence gate and owner-review-only handoff hashes. |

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

## 6. Verification commands

```bash
# Engine contract (expect 29 passed)
cd <engine-worktree>
PYTHONPATH=. python -m pytest tests_engine/test_peer_export_workflow.py tests_engine/test_interrepo_bridge.py -q

# Optional: prove the ordering gates bite
# insert a dummy step before the queue step, add "if: false" at four-space
# indentation under the export job, or move the DISPATCHED guard after the
# first export; each must fail the contract above.

# World immersion + real-browser regression (expect 12 passed)
cd <icarus-worktree>
ICARUS_REQUIRE_WORKSPACE_BROWSER=1 python -m pytest tests_engine/test_world_immersion.py -q

# Workspace admission race (expect 2 passed, repeatedly)
ICARUS_REQUIRE_WORKSPACE_BROWSER=1 python -m pytest tests_engine/test_workspace_dashboard_browser.py -q \
  -k "unrelated_config_completion or input_draft_conflict"

# Coordination records
cd <owner-actions-worktree>
python -m coordination_fabric validate
python -m coordination_fabric compile
```

## 7. Do not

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
