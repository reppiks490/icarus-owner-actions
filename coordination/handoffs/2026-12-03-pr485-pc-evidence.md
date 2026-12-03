# PR #485 owner-PC verification evidence — 2026-12-03

Session: `codebuff-20261203-pc-owner-gate` (Codebuff). Candidate:
`reppiks490/Icarus#485`, head
**`5eed06594c3556f027ecdd5c50b3ec7ad297cd7c`**. Procedure:
[`2026-12-03-pr485-owner-checklist.md`](2026-12-03-pr485-owner-checklist.md).

**Verdict:** Freebuff reached the PC and completed every check that does not
require the owner token or a restart. **The gate is not signed off.** The live
NQ capture needs the running dashboard token, and apply/launch need an
owner-approved restart window. The engine was not stopped, replaced, or
restarted. `execution_authorized=false`; live broker arming remains disabled.

## Host and candidate

| Item | Observed |
|---|---|
| Host / user | `NQMoney_Machine` / `tripl`; filesystem, Git and loopback worked |
| Running engine | `source-a215`, PID `14132`, `127.0.0.1:8791`, started 01:35 local |
| Health at 08:55Z | `ok=true`, `warm=true`, 35 assets; the only engine on 8791 |
| Active checkout | `C:\Users\tripl\Icarus-as-is`, detached `8929c966`, clean, untouched |
| Candidate worktree | `C:\Users\tripl\Icarus-cloud-5eed06594c35`, detached `5eed0659`, clean |
| Candidate runtime | `.venv` Python **3.10.11** (matches the active runtime), pytest 9.2.0 |

`scripts/start-as-is.sh --setup --help` completed with exit `0`. The candidate
`.venv` was then rebuilt on the active Python 3.10 interpreter so the restart
environment matches the runtime and the exact checklist commands are
reproducible.

## Native Windows contracts

Exact command, run from the candidate worktree with its `.venv`:

```bash
./.venv/Scripts/python.exe -m pytest -q -rs -p no:cacheprovider \
  tests_engine/test_windows_background.py::test_real_background_child_has_no_console_window \
  tests_engine/test_bridge_background.py::BridgeBackgroundTests::test_real_windows_tunnel_children_have_no_console \
  tests_engine/test_provider_corpus.py::test_windows_regular_file_and_final_reparse_point
```

Observed: **2 passed, 1 skipped**, exit `0`.

| Contract | Result | Evidence |
|---|---|---|
| background child has no console window | **PASS** | candidate run |
| bridge tunnel children have no console | **PASS** | candidate run |
| regular file and final reparse point | **SKIP** | `Runner cannot create an unprivileged Windows file symlink` (`test_provider_corpus.py:191`) |

The skip is **not** a pass. It remains an unresolved gate: enable the Windows
symlink privilege/Developer Mode and rerun, or have the owner explicitly accept
the recorded skip. The native contracts alone do not sign off #485.

## Current Main NQ values (live public read)

`GET /api/inputs/NQ` returned:

| Field | Observed |
|---|---|
| asset / session / preset | `NQ` / `rth` / `NQ-20m-ultracoded` |
| chart type | `heikin_ashi` |
| timeframe | `5` |
| fill / security source | `chart` / `chart` |
| quantity | `4` contracts |
| `use_session` | `true` |

The preset name says 20 minutes, but the actual chart is 5 minutes. The owner
should confirm this is the intended Main NQ setup before applying restart
defaults.

## Capture state

`C:\Users\tripl\Icarus\current-nq-restart-capture.json` is unusable:

- `baseline.basis`: **`saved_main_nq_resolution`**
- `prepared_at_ns`: `1793160761297017100` = **2026-10-28T04:12:41Z**
- `execution_authorized`: `false`

The engine was live when this was inspected, so the checklist requires
rejecting this basis. The file predates this session and has no usable overview.

Two distinct failures occurred when trying to replace it:

1. The CLI `--prepare` attempt ended in `TimeoutError` during its initial
   connect probe while the old server was busy; it did not reach the capture
   endpoint and wrote no file.
2. A direct `GET /api/workspace-runtime` with the former placeholder token
   returned **HTTP 401** `{"detail": "authentication required"}`.

The owner dashboard token is not available to this process. It was **not** read
from launcher memory, environment, registry, browser storage, or logs. The
token must be entered locally; do not put it in chat, a commit, or a log.

Owner-only hidden-token capture (Git Bash; writes a separate file):

```bash
cd /c/Users/tripl/Icarus-cloud-5eed06594c35
read -r -s -p 'Running dashboard token: ' ICARUS_CAPTURE_TOKEN; printf '\n'
export ICARUS_CAPTURE_TOKEN
./.venv/Scripts/python.exe -m icarus_engine.restart_defaults \
  --root 'C:/Users/tripl/Icarus' --prepare \
  --capture-output 'C:/Users/tripl/Icarus/current-nq-restart-capture-pc.json' \
  --port 8791
unset ICARUS_CAPTURE_TOKEN
```

Require `status=PREPARED`, `basis=captured_live_main_nq`, a 64-hex
`baseline_sha256`, and the expected overview. Do not apply a saved-settings
capture while the engine is live.

## Rendered PC baseline

Read-only headless Chromium at 1440x1000 against the live engine:

- `/` returned **200**; the cinematic intro rendered.
- Four chart canvases and 24 controls exist behind the intro, but the dashboard
  content itself was **not** visually verified without the owner token.
- `innerWidth == scrollWidth == 1440`; no horizontal overflow.
- Two console errors, both expected **401** resource errors without a token.
- `/dashboards/connections` returned **200**.
- `/status/public` returned **401** unauthenticated.
- `/dashboards/cc1` exceeded an 8-second curl timeout while the old engine was
  busy. This is old `source-a215` behavior, not candidate evidence.

Local, uncommitted screenshot: `C:\tmp\live-main-pw.png` (downscaled copy
`C:\Users\tripl\AppData\Local\Temp\live-main-small.jpg`). The Desktop browser
panel did not attach; headless Chromium was used for the same local pages, so
this is a panel limitation, not a loopback failure.

This is a baseline only. It does not satisfy the post-launch rendered-UI table
and is not a readiness certificate.

## Remaining gate

1. Owner supplies the running dashboard token locally and obtains
   `captured_live_main_nq` for the current values above.
2. Resolve the symlink contract explicitly: enable the privilege and rerun, or
   record an owner-accepted skip.
3. Explicitly approve the restart window. Follow checklist steps 6–14: stop the
   owning launcher once, confirm 8791 is free, back up `C:\Users\tripl\Icarus`,
   apply, verify, launch the candidate, and check warm health.
4. Render Main, `/status/public`, CC1–CC4 and Connections on the PC and record
   freshness, scroll-highlight and workspace isolation. Only then sign off and
   consider un-drafting #485.

No bridge, phone pairing, live arming, apply, restart, or #485 code change was
performed. The engine remains live.
