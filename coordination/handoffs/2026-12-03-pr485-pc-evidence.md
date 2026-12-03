# PR #485 owner-PC verification evidence — 2026-12-03

Session: `codebuff-20261203-pc-owner-gate` (Codebuff). Written
2026-12-03T08:55Z. Candidate: `reppiks490/Icarus#485`, branch
`codex/icarus-cloud-readiness-20261026`, head
**`5eed06594c3556f027ecdd5c50b3ec7ad297cd7c`**.

**Verdict: Freebuff reached the PC and completed the non-destructive checks.
The gate is not signed off.** The live NQ capture needs the running dashboard
token, and the apply/launch steps need an owner-approved restart window. The
engine was **not** stopped, replaced, or restarted. `execution_authorized=false`
and live broker arming remains disabled.

## Connection and host inventory

- Host `NQMoney_Machine`, user `tripl`; local filesystem, Git and loopback HTTP
  all worked from Freebuff.
- Running engine: `source-a215`, PID `14132`, `127.0.0.1:8791`, started
  2026-12-03 01:35 local. `/healthz` returned `ok=true`, `warm=true`, 35 assets
  at 08:55Z. It remained the only engine on 8791.
- Active checkout `C:\Users\tripl\Icarus-as-is`: detached HEAD `8929c966`,
  clean. It was not reset, cleaned, stashed, pulled into, or detached by this
  session.
- Candidate worktree created at the checklist path
  `C:\Users\tripl\Icarus-cloud-5eed06594c35`, detached at `5eed0659`, clean.
  Candidate `.venv` created by `scripts/start-as-is.sh --setup --help`;
  setup exited `0`; interpreter is Python 3.13.17 (project requires >=3.10).
- The Desktop browser panel did not attach (it reported that it was not
  rendered). Local headless Chromium reached the same live pages, so this is a
  panel-attachment limitation, not a PC or loopback failure.

## Current Main NQ values (live, unauthenticated read)

`GET /api/inputs/NQ` returned the current Main NQ record:

| Field | Observed |
|---|---|
| asset / session / preset | `NQ` / `rth` / `NQ-20m-ultracoded` |
| chart type | `heikin_ashi` |
| timeframe | `5` |
| fill source / security source | `chart` / `chart` |
| quantity | `4` contracts |
| `use_session` | `true` |

This is the actual current chart (5-minute), not the 20-minute preset name.
The owner should confirm it is the intended Main NQ setup before any restart.

## Native Windows contracts

Run with the candidate worktree and the candidate `.venv` interpreter:

```text
tests_engine/test_windows_background.py::test_real_background_child_has_no_console_window
tests_engine/test_bridge_background.py::BridgeBackgroundTests::test_real_windows_tunnel_children_have_no_console
tests_engine/test_provider_corpus.py::test_windows_regular_file_and_final_reparse_point
```

Observed: **2 passed, 1 skipped**, exit `0`.

| Contract | Result | Evidence |
|---|---|---|
| background child has no console window | **PASS** | candidate run, `..s` |
| bridge tunnel children have no console | **PASS** | candidate run, `..s` |
| regular file and final reparse point | **SKIP** | `Runner cannot create an unprivileged Windows file symlink` (`test_provider_corpus.py:191`) |

The skip is **not** a pass. It is the same unprivileged-symlink limitation the
checklist says must be recorded; this host cannot create the test symlink
without elevation. A hosted pass cannot replace it.

## Capture is currently invalid

`C:\Users\tripl\Icarus\current-nq-restart-capture.json` exists but is not usable:

- `schema_version`: `icarus-current-nq-capture-v1`
- `baseline.basis`: **`saved_main_nq_resolution`**
- `prepared_at_ns`: `1793160761297017100` = **2026-10-28T04:12:41Z**
- `execution_authorized`: `false`

The engine was live when this file was inspected, so the checklist says reject
this basis and diagnose. The file predates this session by five weeks and its
`overview` is absent; it must not be used for apply or sign-off.

A fresh authenticated capture was attempted with the former placeholder token.
The capture endpoint correctly rejected it:

- `GET /api/workspace-runtime` with `Bearer icarus` → **HTTP 401**
  `{"detail": "authentication required"}`.
- No fresh capture file was written by the failed attempt (the CLI also hit a
  transient connect timeout while the old server was busy; no fallback was
  accepted).

**The running dashboard token is not available to this process and was not
read from the launcher's memory, environment, registry, browser storage, or
logs.** It must be supplied by the owner through a local secret file or entered
in a hidden local prompt. Do not paste it into chat, this repository, or a log.

## Rendered baseline of the running PC

Read-only headless Chromium at 1440x1000 against the live engine:

- `GET /` → **200**, title `DIVINE PROVIDENCE: THE HEART OF ICARUS`.
- The first paint is the cinematic intro (`SKIP INTRO`); four chart canvases
  and 24 controls are present behind it.
- `innerWidth == scrollWidth == 1440` — no horizontal overflow.
- Two console errors, both expected **401** resource errors because the page was
  rendered without the owner token.
- The page is readable and renders; API-backed values cannot be judged without
  authentication.
- `GET /dashboards/connections` → **200**.
- `GET /status/public` → **401** without a token.
- `GET /dashboards/cc1` exceeded an 8-second curl timeout while the engine was
  busy. This is the old `source-a215` behavior the candidate's bounded/cached
  workspace reads are intended to address; it is **not** candidate evidence.

Because #485 is not running, these are baseline observations only. They do not
satisfy the post-launch rendered-UI table and are not a readiness certificate.

## Remaining owner-gated steps

1. **Live capture** — owner supplies the dashboard token locally (or runs the
   hidden-token capture command). Re-run `restart_defaults --prepare` and require
   `status=PREPARED`, `basis=captured_live_main_nq`, a 64-hex
   `baseline_sha256`, and the overview matching the intended Main NQ.
2. **Restart window** — explicit owner approval. Stop the owning launcher with
   Ctrl+C once, confirm 8791 is free, back up `C:\Users\tripl\Icarus`, then apply
   and verify the capture with the candidate interpreter.
3. **Candidate launch and rendered checks** — launch the paper candidate, require
   warm health with the launched assets, then check Main, `/status/public`,
   CC1-CC4 and Connections over HTTP and in the PC browser, including freshness,
   scroll-highlight and workspace isolation.
4. Only then complete the checklist sign-off and consider un-drafting #485.
   Do not merge it before every line is observed.

The three native contracts are not enough by themselves, and a skip is not a
pass. The engine remains live, no bridge or phone pairing was started, no live
arming was touched, and #485 remains a draft.
