# Codex handoff — ICARUS federation blocker sweep (2026-12-03)

Session: `codebuff-20261203-blocker-sweep` (Codebuff). This is the durable
handoff for the next worker: what changed, what was observed, what remains
owner-side, and the commands that reproduce each check. It grants no live
execution authority.

## 0. Invariants that still hold

- `execution_authorized = false`; live broker arming remains disabled.
- The peer-packet freshness bound is still **1800 s**; no gate was weakened.
- No credentials, provider spend, live orders, or scheduler authority was added.
- `reppiks490/Icarus` and `reppiks490/Icarus-engine` remain one source-qualified
  federation; coordination records live in `reppiks490/icarus-owner-actions`.

## 1. Engine peer-freshness heartbeat (merged, plus one open PR)

| PR | Squash | Merged (UTC) | What it does |
|---|---|---|---|
| #292 | `690998024e41` | 02:04:15 | Replaces the throttled cron with a 20-minute heartbeat: 15 refreshes, `HEARTBEAT_SECONDS=1200`, `timeout-minutes: 350`, and a same-repo `workflow_dispatch` successor. |
| #293 | `ca6d51bdaf42` | 02:25:51 | Every entry point (`workflow_run`, `push`, `schedule`, `workflow_dispatch`) is chain-mode; removes the job-level `workflow_run` skip that could occupy the queue without replacing itself. |
| #294 | `84a12fd26453` | 03:00:48 | Dispatches the successor before the first export, with a one-export-then-fail fallback. |
| #295 | `d70f83ac45b6` | 03:20:09 | Three bounded retries with increasing backoff around the successor dispatch. |
| #296 | `ee02ac133b24` | 05:04:16 | Moves the dispatch to the **first job step**, before checkout/setup/pip install, using `--repo "$GITHUB_REPOSITORY"`; records `DISPATCHED` for the export step; scopes the retry contract to the queue step so deleting the retry fails the test. 12 checks passed; squash `c33744492572`. |

Files: `.github/workflows/interrepo-peer-intelligence.yml`,
`tests_engine/test_peer_export_workflow.py`,
`tests_engine/test_interrepo_bridge.py`.

Before #296 the workflow/test were byte-identical to `origin/main` (verified
with `git diff --stat origin/main -- ...`). Producer contract tests: **29
passed**. A mutation that reduces the queue retry to one attempt fails
`test_every_peer_workflow_entry_point_continues_the_heartbeat`; restoring it
passes. That is the evidence that the retry gate is real: the previous
`for attempt in 1 2 3` substring also matched the push loop's
`for attempt in 1 2 3 4 5`.

```bash
cd <engine-worktree>
PYTHONPATH=. python -m pytest tests_engine/test_peer_export_workflow.py tests_engine/test_interrepo_bridge.py -q
```

## 2. Live heartbeat evidence and attribution

Nine consecutive packet commits are observed in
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

At 04:59Z the packet's `observed_at` was `2026-12-03T04:46:41Z`, **772 s** old —
inside the 1800 s bound.

**Attribution.** These refreshes were produced by run **`47016739064`**
(head `69099802`, the #292 chain, started 02:04:18Z). They are *not* proof that
#293–#296 have run live. Its first export was 02:06:16Z and 15 refreshes require
14 sleeps of 1200 s, so the handoff is **~06:47Z** (02:06:16 + 4h40m). The merged
version is now queued as run **`47039876455`** (head `ee02ac13`, the #296 merge);
it replaced 47028005627 by single-slot design and takes over at the ~06:47Z
handoff. A pending or cancelled *pending* run is not a broken chain; do not
dispatch a duplicate to "unstick" it.

What still needs live proof after ~06:47Z:

1. The first run on the new version exports its first packet.
2. Its first step queues the successor before checkout; check the step log and
   the dispatched run id.
3. The export step proceeds with `DISPATCHED=1`.
4. The successor takes over and starts its own 20-minute cadence.
5. If a dispatch failure is induced, do it on a scratch branch, never on main
   during a live window; the fallback exports once and fails visibly.

`cl-federation-watch` remains the external monitor; the 4×-daily schedule remains
restart insurance, not the clock.

## 3. Icarus #485 (still draft, owner gate)

PR: `reppiks490/Icarus#485`, branch `codex/icarus-cloud-readiness-20261026`,
head **`5eed06594c3556f027ecdd5c50b3ec7ad297cd7c`**, `MERGEABLE`, draft.
At this writing: **39 checks pass, 1 skipped, `engine-windows` pending**; the
hosted `ui-visual-contract` browser job passed.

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
cases 5/5 green. A full 96-test workspace browser serial run showed one failure
at `test_common_controls_csv_and_ledger_navigation_keep_identity` (the injected
busy 409 consumed the client's retry budget while the real startup lock was
still held, so the receipt was `None`); that test passed **2/2 in isolation** and
the hosted job passed, so CI is authoritative. Do not claim the whole file green
from a partial local run. If it recurs under load, wait for the workspace lock
to be free before injecting the artificial busy rather than raising the client's
retry count.

**Remaining gate (cannot be done from CI):** the PR body requires the three
native Windows contracts and actual PC capture / rendered-UI checks before
restarting. Until the owner performs them, the PR stays draft and unmerged even
if every hosted check is green. The same applies to Engine `#260`.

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

## 6. Residual risk

- `test_access_control` has a 500 ms latency bound that was observed at 516 ms
  once on a superseded run. Current heads pass. Do not raise it without evidence;
  remove the timing sensitivity properly if it recurs.
- The chain depends on GitHub honoring same-repo `workflow_dispatch` from
  `GITHUB_TOKEN` and on the 6-hour job ceiling. `timeout-minutes: 350` and 15
  refreshes leave margin. After #296, the only unqueued-successor paths are the
  runner never starting the job or all three dispatch attempts failing; the
  latter exports once, fails visibly, and leaves the schedule/watch as recovery.
- `browser_depth.cjs` and the workspace browser suite remain timing-sensitive by
  nature (live polling, Chromium). The identified races are fixed; the suites are
  not immune to machine load.

## 7. Verification commands

```bash
# Engine contract (expect 29 passed)
cd <engine-worktree>
PYTHONPATH=. python -m pytest tests_engine/test_peer_export_workflow.py tests_engine/test_interrepo_bridge.py -q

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
- Do not treat pending heartbeat runs as failures.
