# PR #485 owner checklist — native Windows and PC capture sign-off

Session: `codebuff-20261203-blocker-sweep` (Codebuff). Written
2026-12-03T05:45Z from `reppiks490/Icarus#485`'s body plus the repository's own
recovery guides. **Owner-only. CI cannot satisfy this checklist.**

Candidate: `reppiks490/Icarus#485`, branch
`codex/icarus-cloud-readiness-20261026`, head
**`5eed06594c3556f027ecdd5c50b3ec7ad297cd7c`**, draft, `MERGEABLE`.

Hosted state at this writing: **41 checks pass, 1 skipped, 0 pending or failed**,
including `engine-windows`, both Windows contract jobs, `dashboard-scroll` and
`ui-visual-contract`. Passing hosted checks do **not** satisfy the owner gate.

Sources used (all at the candidate head unless noted):

- `#485` body: “execute the three native Windows contracts and actual PC
  capture/rendered-UI checks before restarting.”
- `docs/recovery/PC_CODEX_HANDOFF.md` — exact three-test command and the
  candidate-worktree procedure.
- `docs/recovery/cloud-audit-20261026/agent-06-pc.md` — the three missing
  contracts, inventory/readback list, Windows boundaries.
- `docs/recovery/PRIME_AS_IS_RESTART.md` — capture/backup/apply/verify/launch
  commands. It pins an older release (`a21507b8…`); **do not reuse its
  `RELEASE_COMMIT` or its active-checkout step** — use the candidate SHA below.

## Why CI cannot satisfy this

- Hosted `windows-latest` is not the owner's Windows installation: console API,
  symlink privileges and the actual running engine/private state differ.
- The symlink contract may skip on a host that cannot create an unprivileged
  file symlink. A skip is **not** a pass and must be recorded explicitly.
- Rendered PC pages, sustained warm health, saved asset selections, and the
  capture/apply/verify receipts are owner-PC observations. Cloud screenshots are
  not that evidence.
- Tokens and private captures must stay local; never commit or paste them.

## Preconditions

- The owner has approved a restart window. This checklist does not authorize
  one.
- The existing engine stays running until the capture succeeds.
- Do not reset, clean, automatically stash, pull into, or detach the active
  checkout `C:\Users\tripl\Icarus-as-is`.
- Do not start a second engine, the account/broker bridge, or phone pairing.
- Live broker arming remains disabled.

## 0. Inventory the current state

PowerShell:

```powershell
$Repo = 'C:\Users\tripl\Icarus-as-is'
git -C $Repo status --short --branch
git -C $Repo rev-parse HEAD
git -C $Repo worktree list
Get-NetTCPConnection -LocalPort 8791 -State Listen |
  Select-Object LocalAddress,LocalPort,OwningProcess
```

Record: running executable/source path and root, listener PID/port, saved asset
selection, and the current Main NQ inputs (chart type, fill source, security
source, timeframe, session, quantity). If the checkout has local edits, preserve
them; do not reset.

## 1. Create the isolated candidate worktree

PowerShell:

```powershell
$Branch   = 'codex/icarus-cloud-readiness-20261026'
$Expected = '5eed06594c3556f027ecdd5c50b3ec7ad297cd7c'
git -C $Repo fetch origin "refs/heads/${Branch}:refs/remotes/origin/${Branch}"
if ($LASTEXITCODE) { throw 'Fetch failed; preserve local state' }
$Actual = git -C $Repo rev-parse "refs/remotes/origin/$Branch"
if ($LASTEXITCODE -or $Actual -ne $Expected) { throw 'Candidate SHA mismatch' }
$Candidate = "C:\Users\tripl\Icarus-cloud-$($Expected.Substring(0,12))"
if (Test-Path -LiteralPath $Candidate) { throw 'Inspect existing candidate; do not overwrite' }
git -C $Repo worktree add --detach $Candidate $Expected
if ($LASTEXITCODE) { throw 'Worktree creation failed' }
```

Expected: `$Candidate` is `C:\Users\tripl\Icarus-cloud-5eed06594c35` and
`git -C $Candidate rev-parse HEAD` equals the candidate SHA. The active checkout
is untouched.

## 2. Prepare the candidate environment (Git Bash)

```bash
cd "/c/Users/tripl/Icarus-cloud-5eed06594c35"
bash scripts/start-as-is.sh --setup --help
PY="$PWD/.venv/Scripts/python.exe"
test -x "$PY"
"$PY" -c "import sys; assert sys.version_info >= (3,10), sys.version"
```

Expected: the launcher prints `ICARUS source revision: 5eed06594c35` (or the
full SHA), the candidate Python path, private-state path and URLs, then exits
without starting the engine. Stop if the source revision is not the candidate.

## 3. Three native Windows contracts

PowerShell, with the candidate interpreter:

```powershell
$Py = Join-Path $Candidate '.venv\Scripts\python.exe'
& $Py -m pytest -q `
  tests_engine/test_windows_background.py::test_real_background_child_has_no_console_window `
  tests_engine/test_bridge_background.py::BridgeBackgroundTests::test_real_windows_tunnel_children_have_no_console `
  tests_engine/test_provider_corpus.py::test_windows_regular_file_and_final_reparse_point
if ($LASTEXITCODE) { throw 'Native Windows verification failed' }
```

Expected: exit 0 with **3 passed**. Record each result:

| Contract | Expected | Observed (pass/skip/fail) |
|---|---|---|
| `test_real_background_child_has_no_console_window` | pass; child reports `GetConsoleWindow() == 0` | |
| `BridgeBackgroundTests::test_real_windows_tunnel_children_have_no_console` | pass; both ngrok/cloudflared launch shapes hide the console | |
| `test_windows_regular_file_and_final_reparse_point` | pass; regular file `HISTORICAL_CONTEXT_CONSUMED`, symlink `UNAVAILABLE` | |

If the provider test raises `OSError` while creating the symlink, it skips with
`Runner cannot create an unprivileged Windows file symlink`. Record the skip and
why; do not silently count it as a pass.

Hosted note: `background-process-contract` runs the first two on
`windows-latest` Python 3.11; `test.yml` collects `test_provider_corpus.py`.
That is hosted-runner evidence, not owner-PC evidence.

## 4. Capture current Main NQ while the engine runs

Git Bash. The token prompt is hidden; do not print or store the token.

```bash
set -euo pipefail
export ICARUS_HOME="$HOME/Icarus"
if [[ -z "${ICARUS_CAPTURE_TOKEN:-}" ]]; then
  read -r -s -p 'Dashboard token used by the running launcher (Enter if default icarus or engine stopped): ' ICARUS_CAPTURE_TOKEN </dev/tty
  printf '\n'
  ICARUS_CAPTURE_TOKEN="${ICARUS_CAPTURE_TOKEN:-${ICARUS_TOKEN:-icarus}}"
fi
export ICARUS_CAPTURE_TOKEN
PY="$HOME/Icarus-cloud-5eed06594c35/.venv/Scripts/python.exe"
"$PY" -m icarus_engine.restart_defaults \
  --root "$ICARUS_HOME" --prepare \
  --capture-output "$ICARUS_HOME/current-nq-restart-capture-pc.json" \
  --port 8791
unset ICARUS_CAPTURE_TOKEN
```

Capture, apply and verify must all use this `-pc.json` path. Never substitute the
stale `current-nq-restart-capture.json` prepared 2026-10-28: its NQ values were
never observed live. A follow-up utility revision also writes `-pc.json` by default
and refuses captures older than 24 hours; until the candidate includes it, enforce
the same rule by re-capturing whenever the restart is postponed.

Expected JSON fields:

- `status`: `PREPARED`
- `capture_file`: `…/Icarus/current-nq-restart-capture-pc.json`
- `baseline_sha256`: 64 hex characters
- `basis`: `captured_live_main_nq` when the engine answered;
  `saved_main_nq_resolution` only if the engine is genuinely stopped. If the
  engine is running but the capture says `saved_main_nq_resolution`, stop and
  diagnose; do not accept it.
- `overview`: `timeframe`, `session`, `qty_contracts`, and
  `asset_exceptions` for ETH/SOL (30 minutes, session off, quantity 25)

Stop if preparation fails, if the basis is not the expected one, or if the
overview does not match the intended Main NQ setup.

## 5. Inspect the capture before stopping anything

Read the JSON (no token inside) and record the baseline SHA-256, timeframe,
session, quantity and the chart/input identity. The capture utility already
rejects a changed configuration between its two reads; do not edit the file.

## 6. Stop the owning launcher

Press **Ctrl+C once** in the original launcher and wait for it to exit. Do not
kill Python processes by name. Confirm port 8791 is no longer listening.

## 7. Back up private state

```bash
BACKUP="$HOME/Icarus-backup-$(date -u +%Y%m%dT%H%M%SZ)"
test ! -e "$BACKUP"
cp -a "$ICARUS_HOME" "$BACKUP"
printf 'Private-state backup: %s\n' "$BACKUP"
```

Expected: the directory exists and contains the journals, settings and
workspaces. Record the path; keep it until the candidate is verified and the
owner accepts it.

## 8. Apply and verify the captured defaults

Use the candidate interpreter; the engine is stopped.

```bash
PY="$HOME/Icarus-cloud-5eed06594c35/.venv/Scripts/python.exe"
CAPTURE="$HOME/Icarus/current-nq-restart-capture-pc.json"

"$PY" -m icarus_engine.restart_defaults \
  --root "$HOME/Icarus" --capture-file "$CAPTURE" --apply

"$PY" -m icarus_engine.restart_defaults \
  --root "$HOME/Icarus" --capture-file "$CAPTURE" --verify
```

Expected:

- `--apply`: `status` `APPLIED` (or `UNCHANGED` if nothing differs),
  `baseline_sha256`, `changed_files`, `backup_directory` (present when
  `APPLIED`) under `Icarus/audit/restart-defaults/`,
  `execution_authorized: false`.
- the capture must still be current: re-capture with the engine listening instead
  of reusing an aged file (the follow-up utility enforces a 24-hour limit).
- `--verify`: `status` `VERIFIED` with `changed_files: []`. If it reports
  changed files or exits nonzero, stop; do not launch.

The utility makes its own hash-tracked backup in addition to step 7.

## 9. Set a unique owner token

The updated source rejects the old `icarus` placeholder. Enter a new value when
prompted; keep it in the password manager. Never record it in this document, a
log, or a screenshot.

```bash
read -r -s -p 'Enter a unique owner token for the updated engine: ' ICARUS_TOKEN </dev/tty
printf '\n'
export ICARUS_TOKEN
"$PY" -c "from icarus_engine.access_control import resolve_owner_token; resolve_owner_token()"
```

Expected: exit 0 with no token output. If it rejects the value, choose another;
do not fall back to the placeholder.

## 10. Launch the paper candidate

Git Bash, from the candidate worktree, keeping the window open:

```bash
cd "/c/Users/tripl/Icarus-cloud-5eed06594c35"
bash scripts/start-as-is.sh --root "$HOME/Icarus" \
  --feed yahoo \
  --assets NQ,ES,YM,GC,SI,BTC
```

Use the owner's intended non-live feed/assets if they have changed; do not guess
a different live source. Expected banner: source `5eed06594c35`, candidate
Python, private-state path, saved workspace/journal counts, Main and CC URLs.
Do not start the bridge or phone pairing from this launcher.

## 11. Warm health

Second Git Bash window:

```bash
set -euo pipefail
HEALTH_PY="$HOME/Icarus-cloud-5eed06594c35/.venv/Scripts/python.exe"
test -x "$HEALTH_PY"
export ICARUS_EXPECTED_ASSETS="NQ,ES,YM,GC,SI,BTC"
read -r -s -p 'Dashboard token used by the launcher (hidden): ' ICARUS_VERIFY_TOKEN </dev/tty
printf '\n'
test -n "$ICARUS_VERIFY_TOKEN"

ready=false; health_json=''
warm_deadline=$((SECONDS + 300))
while (( SECONDS < warm_deadline )); do
  health_json="$(curl --noproxy 127.0.0.1 --max-time 3 -fsS http://127.0.0.1:8791/healthz 2>/dev/null || true)"
  if [[ -n "$health_json" ]] && printf '%s' "$health_json" | "$HEALTH_PY" -c '
import json, os, sys
h = json.load(sys.stdin)
e = sorted(os.environ["ICARUS_EXPECTED_ASSETS"].split(","))
a = sorted(h.get("assets", []))
raise SystemExit(0 if h.get("ok") is True and h.get("warm") is True and a == e else 1)
'; then
    ready=true; break
  fi
  sleep 1
done
if [[ "$ready" != true ]]; then
  printf 'Engine did not report warm:true with the expected assets within five minutes. Last /healthz: %s\n' "${health_json:-<no response>}" >&2
  echo 'Keep the launcher open; inspect Icarus/logs/engine.log; do not start a second engine.' >&2
  exit 1
fi
printf 'Warm engine health: %s\n' "$health_json"
```

Expected: `ok:true`, `warm:true`, and the asset list exactly matches
`ICARUS_EXPECTED_ASSETS`, within 300 seconds. Record the JSON. If it fails,
keep the launcher open and inspect the log; do not refresh repeatedly.

## 12. HTTP page checks

```bash
check_http() {
  local label="$1" url="$2" code
  code="$(curl --noproxy 127.0.0.1 --max-time 10 -sS -o /dev/null -w '%{http_code}' \
    -H "Authorization: Bearer $ICARUS_VERIFY_TOKEN" "$url")"
  printf '%s HTTP %s\n' "$label" "$code"
  [[ "$code" == 200 ]]
}
check_http Main http://127.0.0.1:8791/
check_http 'Public status' http://127.0.0.1:8791/status/public
for panel in cc1 cc2 cc3 cc4 connections; do
  check_http "$panel" "http://127.0.0.1:8791/dashboards/$panel"
done
```

Expected: every line `HTTP 200`. Open Main, `/status/public`, CC1–CC4 and
Connections in the PC browser; each page must render.

## 13. Rendered-UI checks on the actual PC

Record each as render/no-render, with any console error and a local screenshot
path (never committed):

| Surface | Check | Result |
|---|---|---|
| Main | charts and asset cards render; bar age and feed diagnostics visible | |
| Main | status/chart freshness updates after the automatic deadline; no frozen status | |
| Main | scroll a long panel: highlight follows the pointer; ordinary scrolling stays smooth | |
| CC1–CC4 | each workspace loads its panels; toggles affect only the selected workspace | |
| CC1–CC4 | controls, CSV and ledger navigation keep the workspace identity | |
| Connections | page renders; no bridge or phone process started | |

The last two are the surfaces behind the PR's workspace reliability changes and
the local serial timing flake; they are observations, not a full readiness
certificate.

## 14. Re-run the defaults verifier

```bash
"$PY" -m icarus_engine.restart_defaults \
  --root "$HOME/Icarus" \
  --capture-file "$HOME/Icarus/current-nq-restart-capture-pc.json" --verify
```

Expected: `status: VERIFIED`, `changed_files: []`.

## 15. Sign-off block

Copy this into the PR comment or the owner-actions handoff after every line is
filled. Do not check a box that was not observed.

```text
PR #485 owner sign-off
Candidate SHA: 5eed06594c3556f027ecdd5c50b3ec7ad297cd7c
Worktree: C:\Users\tripl\Icarus-cloud-5eed06594c35
Operator / host / UTC:
[ ] Candidate SHA matched after fetch; active checkout untouched
[ ] Native contract 1: PASS / SKIP / FAIL  evidence:
[ ] Native contract 2: PASS / SKIP / FAIL  evidence:
[ ] Native contract 3: PASS / SKIP / FAIL  evidence:
    (a skip is not a pass; reason recorded:)
[ ] Capture: status PREPARED, basis captured_live_main_nq,
    baseline_sha256, overview matched intended Main NQ
[ ] Private-state backup path and existence verified:
[ ] Apply: status, changed_files, backup_directory
[ ] Verify: status VERIFIED, changed_files []
[ ] Unique owner token set; value not recorded anywhere
[ ] Launch banner source = candidate SHA; no bridge/phone started
[ ] /healthz: ok=true, warm=true, assets exactly as launched; JSON saved
[ ] Main, /status/public, CC1-CC4, Connections all HTTP 200 and rendered
[ ] Rendered-UI observations recorded (freshness, scroll, workspace isolation)
Limitations observed:
CI cannot satisfy this checklist; hosted windows-latest is not this PC.
execution_authorized=false; live broker arming remains disabled.
```

## Rollback

If the candidate fails before sign-off: stop the candidate launcher, confirm
port 8791 is free, restore the step-7 backup, and retain the old checkout,
environment and backup. Restore only after stopping the failed engine. Do not
start a second engine to compare.

## Do not

- Do not un-draft or merge #485 before this sign-off.
- Do not treat a hosted green check, a skipped symlink contract, or a cloud
  screenshot as owner-PC evidence.
- Do not reset, clean, stash or pull into `C:\Users\tripl\Icarus-as-is`; create
  the detached candidate worktree instead.
- Do not kill Python by name or start a second engine.
- Do not paste the dashboard token, owner token, or private captures into the
  repository, a PR, a log, or this handoff.
- Do not arm live broker execution or start the account bridge.
