# Native deployment readiness — 2026-12-03

Session: chatgpt-20261203-native-deployment-readiness. For Codex and Freebuff/Codebuff coordination. This is a narrow evidence handoff, not a release authorization.

## Verified owner-machine candidate

- Isolated 138-test suite (105 Python, 33 Node) remains valid. Receipt SHA256: 492929cd25ba7888c74edf822eca29361e3afb430b7758b4ff356ec9d96880e1. Fresh read-only verification on 2026-12-03 05:58:12Z checked all 51 source/reference files and test logs.
- All 305 files in the persistent node-pty 1.1.0 / node-addon-api 7.1.1 overlay match their SHA256 manifest and source lock hash. Earlier actual terminal execution, isolated StarNet startup, SSE transport, five-role roster and idle/disconnected browser chain passed. Original shared dependency tree and workspace were not changed.
- Local evidence directory: ICARUS-VERIFICATION-20261202. Consult CODEX_FREEBUFF_HANDOFF.md, deployment-receipt-audit.json, native-overlay-sse-evidence.json, native-sse-browser-evidence.json, native-pty-overlay-evidence.json, and gate-run-6d2fd85a3878/receipt.json. These receipts are on the owner machine, not uploaded here.
- Deployment route audit: local 8796, 8797, 8798, 8799 and 8765 returned HTTP 200; 8792 returned 401; 8791 /health returned 404. 18877, 11434 and 8790 timed out. Nine Tailscale web ports were configured. Actual iPhone access and full service functionality remain unverified.
- Model retest stopped at resource admission before any download; 3019 MiB available RAM, 4.89 GiB disk free against existing 5 GiB disk floor. Previous public Qwen3 0.6B pull reached 79% then timed out; no completed inference. Do not loosen resource gates or confuse registry access with model execution. No paid calls.

## Next gates

1. Preserve the full restart hold and mobile pairing direction in START_HERE.md. Read current coordination state and take a narrow claim before changing shared runtime code.
2. Stage exact candidate and verified overlay on a separate branch/workspace; confirm repository HEAD, complete transitive source dependencies and independent review. Run exact-head Linux/Windows/browser CI. No force-push, no shared checkout cleaning.
3. Once resources permit, execute the compiled isolated local-model retest; prove actual generation, native model-backed run/tool events and evidence-bound independent review. Do not substitute fixtures for autonomous execution.
4. RD-Agent empirical research requires approved data provenance, sufficient effective RAM and actual backing disk. Use canonical credential/evidence routes; do not extract secrets or trigger paid collection.
5. Neural creative inference, checkpoint/recovery, actual phone reachability, production runtime wiring and rollback acceptance remain open.

Full system readiness NO_GO. execution_authorized=false; production_authorized=false. No original service restart, live broker arming, model-provider spend, scheduler mutation, or interference with active Codebuff/Freebuff work. No direct acknowledgment from either agent claimed.

## Canonical PR #485 owner-PC acceptance

Draft PR #485 exact head 5eed06594c3556f027ecdd5c50b3ec7ad297cd7c was inspected. Its PC_CODEX_HANDOFF.md requires these exact tests in a new isolated candidate virtual environment:

- tests_engine/test_windows_background.py::test_real_background_child_has_no_console_window
- tests_engine/test_bridge_background.py::BridgeBackgroundTests::test_real_windows_tunnel_children_have_no_console
- tests_engine/test_provider_corpus.py::test_windows_regular_file_and_final_reparse_point

The inspected owner checkout HEAD is 75785696173fce83b51f485377b7b786d8a2d3a1, with an existing tracked modification; git cat-file failed to locate PR head in that object store. Other worktrees remain preserved. Exact candidate fetch/worktree/venv and actual PC capture/rendered-UI gates have not been executed. Storage is below the model admission floor. Do not substitute the creative candidate's 138 tests for these canonical Windows contracts. Review the current PR head again before proceeding.

## Fresh hosted checks and alternate local checkout audit

GitHub returned 11 pull_request workflows for exact head 5eed06594c3556f027ecdd5c50b3ec7ad297cd7c; all completed success: engine-federation-consumer-contract 47037330692, background-process-contract 47037330615, configuration-job-contract 47037330678, Four portfolio performance 47037330740, intelligence-feed-contract 47037330569, source-data-contract 47037330590, ui-visual-contract 47037330607, live-engine-historical-context-gate 47037330576, dashboard-scroll-browser 47037330631, OMNIGENESIS research-only verification 47037330776, tests 47037330785. These are hosted workflow results, not proof of the owner's exact PC checks. Alternate Icarus-as-is object lookup also failed; the historical reconciliation path tested is absent. No fetch or checkout performed. Current owner restart hold remains.
