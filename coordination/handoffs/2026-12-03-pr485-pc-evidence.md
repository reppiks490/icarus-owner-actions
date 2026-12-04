# PR #485 owner-PC verification evidence — 2026-12-03

Canonical source: this handoff. Event records are chronological history.

**Extended 2026-12-04:** restart-safety hardening (24-hour capture expiry, safe
`-pc.json` default, no live-evidence downgrade, bind-proof port check) is published
as [`reppiks490/Icarus#516`](https://github.com/reppiks490/Icarus/pull/516). Codex
entry point:
[`2026-12-04-restart-safety-codex-handoff.md`](2026-12-04-restart-safety-codex-handoff.md).
Checklist fix: [`#112`](https://github.com/reppiks490/icarus-owner-actions/pull/112).

Session: `codebuff-20261203-pc-owner-gate` (Codebuff). Candidate:
`reppiks490/Icarus#485`, head
**`5eed06594c3556f027ecdd5c50b3ec7ad297cd7c`**. Procedure:
[`2026-12-03-pr485-owner-checklist.md`](2026-12-03-pr485-owner-checklist.md).

**Verdict:** Freebuff reached the PC and completed the checks that do not
require the owner token or a restart. **The gate is not signed off.** Live
capture needs the running dashboard token; apply/launch need an owner-approved
restart window and a decision on the symlink skip. The engine was not stopped,
replaced, or restarted. `execution_authorized=false`; live arming remains off.

> The earlier `WAITING` event records the initial 3.13 setup and a broad
> "completed checks" phrase; this handoff and the 09:06Z UPDATE supersede it.

## Host and candidate

| Item | Observed |
|---|---|
| Host / user | `NQMoney_Machine` / `tripl`; filesystem, Git and loopback worked |
| Running engine | `source-a215`, PID `14132`, `127.0.0.1:8791`, started 01:35 local |
| Health at 08:55Z | `ok=true`, `warm=true`, 35 assets; the only engine on 8791 |
| Active checkout | `C:\Users\tripl\Icarus-as-is`, detached `8929c966`, clean, untouched |
| Candidate worktree | `C:\Users\tripl\Icarus-cloud-5eed06594c35`, detached `5eed0659`, clean |
| Candidate runtime | `.venv` Python **3.10.11**, pytest 9.2.0 (rebuilt to match the runtime) |

`scripts/start-as-is.sh --setup --help` exited `0`. The candidate `.venv` was
then rebuilt with the active Python 3.10 interpreter so the exact checklist
commands are reproducible. The setup was rerun after the rebuild (exit `0`) and
the exact contracts passed again. The Desktop browser panel did not attach;
headless Chromium reached the same local pages, so this is a panel limitation,
not a loopback failure.

## Native Windows contracts

Exact command from the candidate worktree:

```bash
./.venv/Scripts/python.exe -m pytest -q -rs -p no:cacheprovider \
  tests_engine/test_windows_background.py::test_real_background_child_has_no_console_window \
  tests_engine/test_bridge_background.py::BridgeBackgroundTests::test_real_windows_tunnel_children_have_no_console \
  tests_engine/test_provider_corpus.py::test_windows_regular_file_and_final_reparse_point
```

Observed **2 passed, 1 skipped**, exit `0`.

| Contract | Result | Evidence |
|---|---|---|
| background child has no console window | **PASS** | candidate run |
| bridge tunnel children have no console | **PASS** | candidate run |
| regular file and final reparse point | **SKIP** | `Runner cannot create an unprivileged Windows file symlink` (`test_provider_corpus.py:191`) |

A skip is not a pass. This remains unresolved until the owner enables the
Windows symlink privilege/Developer Mode and reruns, or explicitly accepts the
recorded skip.

## Current Main NQ values

`GET /api/inputs/NQ` returned `NQ` / `rth` / preset `NQ-20m-ultracoded`, chart
`heikin_ashi`, timeframe **5**, fill/security `chart`/`chart`, quantity **4**,
`use_session=true`. The preset name says 20 minutes but the actual chart is 5;
the owner should confirm this is the intended Main NQ setup.

## Capture state

`C:\Users\tripl\Icarus\current-nq-restart-capture.json` is unusable:
`baseline.basis=saved_main_nq_resolution`, prepared **2026-10-28T04:12:41Z**,
`execution_authorized=false`. The engine was live when inspected, so the
checklist requires rejecting this basis. **Checklist steps 8 and 14 still name
that stale canonical file; replace their `CAPTURE` path with
`current-nq-restart-capture-pc.json` (the commands below do).**

Observed failure facts:

- An earlier `--prepare` run exited `1` with `TimeoutError` and wrote no
  capture. The exact request stage was not recorded; do not claim it reached
  the endpoint.
- A fresh `--prepare` retry with the placeholder token `icarus` returned
  `HTTPError: HTTP Error 401: Unauthorized` after 4 seconds and wrote no file.
  Authentication is the current blocker.

The owner dashboard token is not available to this process and was **not** read
from launcher memory, environment, registry, browser storage, or logs. Enter it
locally; never put it in chat, a commit, or a log.

Owner-only capture (Git Bash, hidden input; distinct path to avoid the stale
file):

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
`baseline_sha256`, and the expected overview. After checklist steps 6–7 stop the
launcher and back up the root, use the **same** path for apply and verify:

```bash
CAPTURE='C:/Users/tripl/Icarus/current-nq-restart-capture-pc.json'
./.venv/Scripts/python.exe -m icarus_engine.restart_defaults \
  --root 'C:/Users/tripl/Icarus' --capture-file "$CAPTURE" --apply
./.venv/Scripts/python.exe -m icarus_engine.restart_defaults \
  --root 'C:/Users/tripl/Icarus' --capture-file "$CAPTURE" --verify
```

## Rendered PC baseline

Read-only headless Chromium at 1440x1000 against the live engine:

- `/` returned **200** and the cinematic intro rendered.
- Four canvases and 24 controls exist behind the intro; dashboard content was
  **not** visually verified without the token.
- `innerWidth == scrollWidth == 1440`; no horizontal overflow.
- Two console errors, both expected **401** resource errors without a token.
- `/dashboards/connections` **200**; `/status/public` **401** unauthenticated;
  `/dashboards/cc1` exceeded an 8-second curl timeout on the busy old engine.
- Local uncommitted screenshot: `C:\tmp\live-main-pw.png`.

This is a baseline only, not candidate evidence and not a readiness certificate.

## Remaining owner decisions

1. **Token:** supply it locally and obtain `captured_live_main_nq`.
2. **Symlink:** enable the privilege and rerun, or explicitly accept the skip.
3. **Restart:** approve the window, then follow checklist steps 6–14, launch the
   candidate, require warm health, and render Main, `/status/public`, CC1–CC4
   and Connections with freshness, scroll-highlight and workspace-isolation
   checks.
4. Only then sign off and consider un-drafting #485.

No bridge, phone pairing, live arming, apply, restart or #485 code change was
performed. The engine remains live.
