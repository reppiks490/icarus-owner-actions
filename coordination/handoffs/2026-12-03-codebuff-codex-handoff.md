# Codex handoff — ICARUS federation blocker sweep (2026-12-03)

Session: `codebuff-20261203-blocker-sweep` (Codebuff). This is the durable
handoff for the next worker: what changed, what was observed, what remains
owner-side, and the commands that reproduce each check. It grants no live
execution authority.

## 0. Invariants that still hold

- `execution_authorized = false`; live broker arming remains disabled.
- The peer-packet freshness bound is still **1800 s**; no gate was weakened.
- The live packet reports `execution_authorized`, `production_decision_authorized`
  and `peer_write_authorized` all false.
- No credentials, provider spend, live orders, or scheduler authority was added.
- `reppiks490/Icarus` and `reppiks490/Icarus-engine` remain one source-qualified
  federation; coordination records live in `reppiks490/icarus-owner-actions`.

## 1. Engine peer-freshness heartbeat (merged through #297)

| PR | Squash | Merged (UTC) | What it does |
|---|---|---|---|
| #292 | `690998024e41` | 02:04:15 | Replaces the throttled cron with a 20-minute heartbeat: 15 refreshes, `HEARTBEAT_SECONDS=1200`, `timeout-minutes: 350`, and a same-repo `workflow_dispatch` successor. |
| #293 | `ca6d51bdaf42` | 02:25:51 | Every entry point (`workflow_run`, `push`, `schedule`, `workflow_dispatch`) is chain-mode; removes the job-level `workflow_run` skip that could occupy the queue without replacing itself. |
| #294 | `84a12fd26453` | 03:00:48 | Dispatches the successor before the first export, with a one-export-then-fail fallback. |
| #295 | `d70f83ac45b6` | 03:20:09 | Three bounded retries with increasing backoff around the successor dispatch. |
| #296 | `ee02ac133b24` | 05:04:16 | Moves the dispatch to the **first job step**, before checkout/setup/pip install, using `--repo "$GITHUB_REPOSITORY"`; records `DISPATCHED` for the export step; keeps the one-export-then-fail fallback. 12 checks passed. |
| #297 | `584c683e1ff6` | 05:24:24 | Test-only: asserts the queue step is the **first** step, the `DISPATCHED` guard precedes the first export, and no job-level `if:` can skip the export job. All three mutation-checked. 12 checks passed. |

Files: `.github/workflows/interrepo-peer-intelligence.yml`,
`tests_engine/test_peer_export_workflow.py`,
`tests_engine/test_interrepo_bridge.py`.

Producer contract tests: **29 passed** locally. The structural assertions were
each proven by mutation: inserting a dummy setup step before the queue step,
adding a job-level `if: false`, or moving the `DISPATCHED` guard after the first
export each makes the contract fail; restoring the workflow passes. This matters
because the earlier `for attempt in 1 2 3` substring also matched the push
loop's `for attempt in 1 2 3 4 5`, so deleting the retry would not have failed.

```bash
cd <engine-worktree>
PYTHONPATH=. python -m pytest tests_engine/test_peer_export_workflow.py tests_engine/test_interrepo_bridge.py -q
```

## 2. Live heartbeat evidence and attribution

Eleven consecutive packet commits were observed through 05:26:48Z (a snapshot,
not a terminal count; the series advances about every 20m03s) in
`automation_intelligence/interrepo/latest.json`:

| Commit | Committed (UTC) | Delta |
|---|---|---|
| `f99e2d2d` | 02:06:16 | — |
| `b033e7b7` | 02:26:21 | 20m05s |
| `8c9f1e27` | 02:46:24 | 20m03s |
| `725fcd3f` | 03:06:27 | 20m03s |
| `e0446bbb` | 03:26:30 | 20m03s |
| `f284079f` | 03:46:33 | 20m03s |
| `79cd754e` | 04:06:35 | 20m02s |
| `882c6d2e` | 04:26:38 | 20m03s |
| `b32fb256` | 04:46:41 | 20m03s |
| `252ef7bb` | 05:06:45 | 20m04s |
| `15cc7ae8` | 05:26:48 | 20m03s |

At 05:29Z the packet's `observed_at` was `2026-12-03T05:26:47Z`, **12 s** old —
inside the 1800 s bound.

**Attribution.** These refreshes were produced by run **`47016739064`**
(head `69099802`, the #292 chain, started 02:04:18Z). They are *not* proof that
#293–#297 have run live. Its first export was 02:06:16Z and 15 refreshes require
14 sleeps of 1200 s, so the handoff is **~06:47Z** (02:06:16 + 4h40m).

The merged queue-first version waits in the single pending slot. **The run ID
churns** every time a new event enters the group: it was `47040742710`
(head `874d9d49`) at 05:18Z, then three `workflow_run` attempts on `afa360cf`
were created at 05:26:12/20/29 and replaced, leaving `47042596233` pending.
Any such number is a snapshot. Do not anchor on it; the mechanism is "one
running export plus one pending run, newest pending wins". Pending and
replaced-pending runs are not broken chains; do not dispatch duplicates to
"unstick" one.

What still needs live proof after ~06:47Z:

1. The first run on the queue-first version exports its first packet.
2. Its first step queues the successor before checkout. `gh workflow run` prints
   no run ID; the step log says `PEER_HEARTBEAT_SUCCESSOR_QUEUED=1`, and the
   successor appears as a `workflow_dispatch` run created after the handoff.
3. The export step proceeds with `DISPATCHED=1`.
4. The successor takes over and starts its own 20-minute cadence.
5. To exercise the failure path, do **not** induce it in this repository while
   the chain is live: the step dispatches `--ref main` into the same global
   concurrency group, so a failing test can replace the real pending successor.
   Use a fork or a renamed copy with its own concurrency group. The fallback
   exports once and fails visibly when it does occur.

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

# The export step's DISPATCHED value
gh run view <run-id> --log | grep -E "DISPATCHED|refresh_packet"
```

Do not wait on a fixed ID: pending entries are replaced by later pushes and
`workflow_run` events by design.

`cl-federation-watch` remains the external monitor; the 4×-daily schedule remains
restart insurance, not the clock.

## 3. Icarus #485 (still draft, owner gate)

PR: `reppiks490/Icarus#485`, branch `codex/icarus-cloud-readiness-20261026`,
head **`5eed06594c3556f027ecdd5c50b3ec7ad297cd7c`**, `MERGEABLE`, draft.
Final hosted state at this writing: **41 checks pass, 1 skipped, 0 pending or
failed**, including `engine-windows`, `engine-windows-python310-restart-setup`,
both Windows contract jobs, `dashboard-scroll` and `ui-visual-contract`.

History in this sweep, in order:

- `3a24eebc` — merged main (`9b960cc0`) and resolved two conflicts:
  `dashboard.html` keeps the candidate's accessible button tabs plus main's
  OMNIGENESIS tab/styles/view; `world-immersion.js` takes main's file (main
  already had the forced reconciliation; the conflict was CRLF churn).
- `94440d1a` — replaces the dropped browser case with a real-Chromium regression.
  Mutation evidence: removing `updateScrollFocus(true)` from `rebuildTopology`
  makes it time out after 30 s; restoring gives **12 passed** in
  `tests_engine/test_world_immersion.py`. The main test in that file is only a
  Node VM unit test, and the removed fixture lacked
  `data-world-topology-node`, so the old case never measured panels.
- `94440d1a` also failed the pre-existing `browser_depth.cjs` DOM-churn fixture
  (`line 259 DOM-churn fixture must keep the real pointer over a topology
  panel`) because dashboard polling can reorder panels between sampling and the
  one-frame re-check. `745d5e97` makes that fixture retry from fresh geometry;
  both reconciliation assertions are unchanged. The failure was **not** caused by
  the PR's product code.
- `745d5e97` then surfaced a different race in the candidate's workspace suite:
  a setup config write with `expected_revision: 0` returned
  `409 "selected workspace is busy; retry after its current operation"`.
  `WorkspaceAPI.mutation_lock` is non-blocking and startup power/job transitions
  can hold `configuration_lock` just after dashboard load; the revision was 0 on
  both sides, so this was admission, not lost data. `5eed0659` retries only that
  documented busy detail (a revision conflict also returns 409 and must not be
  retried), bounded at 10 s. Reproduced **3 failures in 5 local runs** before;
  **5/5 pass** after. The hosted browser job then passed.

Local evidence: `test_world_immersion.py` 12 passed; the two workspace browser
cases 5/5 green. The full 96-test workspace browser serial run is not
deterministic under load: `test_common_controls_csv_and_ledger_navigation_keep_identity`
failed once because the injected busy 409 consumed the client's three retries
while the real startup lock was still held, so the receipt was `None`; it passed
**2/2 in isolation** and the hosted job passed. Treat the hosted job as
authoritative, and do not call the whole file locally green from a partial run.
If it recurs, wait for the lock to be free before injecting the artificial busy
rather than raising the client's retry count.

**Remaining gate (cannot be done from CI):** the PR body requires executing the
three native Windows contracts and the actual PC capture / rendered-UI checks
before restarting. Until the owner performs them, the PR stays draft and unmerged
even though every hosted check is green. The same applies to Engine `#260`.

## 4. Closed / merged elsewhere

- `reppiks490/Icarus` **issue #504** (peer-packet freshness) — CLOSED
  2026-12-03T02:28:46Z with evidence and the concurrency correction.
- `reppiks490/Icarus-engine` **issue #291** (`[CL] Federation health`) — CLOSED
  2026-12-03T02:11:34Z.
- `Icarus-engine#137` (FR-1 pre-registration) — MERGED `a88ed025`.
- `Icarus-engine#173` and `#167` — CLOSED as superseded coordination snapshots.

These are **issues**, not pull requests; `gh pr view 504` / `291` will fail. Use
`gh issue view`.

## 5. Intentional open drafts (do not force)

| PR | Gate |
|---|---|
| `Icarus-engine#260` | Auth hardening companion to #485; land with or after the #485 PC verification. Its body still says the scheduled-only peer export contract is unchanged, which predates #292; it needs a rebase and that sentence corrected before review against current main. |
| `Icarus-engine#142` | FR-1 code. Its original "do not merge until #137" gate is satisfied (#137 merged `a88ed025`), but it is stacked behind #209 and still needs the second leakage/null/cost/fill/ledger review named in its body. |
| `Icarus-engine#209` | FR-1 repair; independent review was clear at `54edacb0`, but ambiguous unversioned explorer overlap and stale frozen historical snapshots remain explicitly blocked. |
| `Icarus-engine#141` | Atlas advisory; prospective-evidence gate and owner-review-only handoff hashes. |

## 6. Residual risk and known cleanup

- The heartbeat workflow is still ~200 lines of inline bash with three retry
  loops (push 5×, queue 3×, rebase). Extracting `tools/peer_heartbeat.sh` and
  unit-testing it would cut roughly 30–40% and give one testable owner; it was
  not done in this sweep to avoid churn during a live window.
- `test_access_control` has a 500 ms latency bound that was observed at 516 ms
  once on a superseded run. Current heads pass. Do not raise it without evidence;
  remove the timing sensitivity properly if it recurs.
- The chain depends on GitHub honoring same-repo `workflow_dispatch` from
  `GITHUB_TOKEN` and on the 6-hour job ceiling. After #296/#297, the only
  unqueued-successor paths are the runner never starting the job or all three
  dispatch attempts failing; the latter exports once, fails visibly, and leaves
  the schedule/watch as recovery.
- `browser_depth.cjs` and the workspace browser suite remain timing-sensitive by
  nature (live polling, Chromium). The identified races are fixed; the suites are
  not immune to machine load.

## 7. Verification commands

```bash
# Engine contract (expect 29 passed)
cd <engine-worktree>
PYTHONPATH=. python -m pytest tests_engine/test_peer_export_workflow.py tests_engine/test_interrepo_bridge.py -q

# Optional: prove the ordering gates bite
# insert a dummy step before the queue step, or add "if: false" at 4-space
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
