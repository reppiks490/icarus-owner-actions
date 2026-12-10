# MFFU offline copy audit compatibility handoff

Status partial. Codex retains the isolated offline audit lane. [Draft #637](https://github.com/reppiks490/Icarus/pull/637) is published at a2faf5484ffb50a163ef42db01eca5a063e7d3f1 on codex/mffu-readback-store-audit-20261210. It follows 1be21b3c7092ee8bfe35c60990c858f432eccdc4. The worktree is clean. The three change paths remain icarus_engine/mffu_readback_store_audit.py, tests_engine/test_mffu_readback_store_audit.py and docs/integrations/MFFU_DURABLE_READBACK_AUDIT.md. The [merged #629](https://github.com/reppiks490/Icarus/pull/629) remains the separate underlying durable-readback behavior.

## Cases fixed

- The initial audit could interpret a missing normalized account-session hash marker as missing readback data. A synthetic plaintext-session copy with later-shaped tables reproduced that false receipt-only count. The current audit requires account_session_hash_v1 value 1 and returns INDETERMINATE/NORMALIZED_SESSION_FORMAT_UNSUPPORTED if unsupported. Earlier writer history introduced the hash migration and normalized facts together. The audit does not assume missing older tables establish a persistence gap.
- A malformed normalized digest could be materialized and counted as a missing raw receipt. The current reader bounds the projected SQLite values, validates event ID and digest shape and known fact kinds, and reports malformed data as indeterminate. Valid conflicting fact kinds still count as a discrepancy.

## Verification and use

- All 171 local MFFU tests passed. The full source-integrity check conformed with 857 files, zero errors, and 98 warnings within ceilings. Seven new synthetic regression cases cover metadata and malformed value rejection. Independent CLI probes reproduced the old behavior and verified the corrected errors, valid Unicode MATCHED and empty cohorts, sidecar rejection, sorted redacted output, and matching before/after file hashes.
- Reviewer verified exact corrected product bytes, code SHA-256 15109BD735F9A0D897614A3AEEF26CDE4F1588814F9429FE39FDC3EA11F6E5C5. The independent review SHA-256 is B34879A916477274F119B0944BB01423BF146A9588912D1460D35EA6C13BD305. Private fixture details are retained in the Codex chat evidence. The corrected PR checks restarted and must be verified at the new head.
- Use the [operator guide](https://github.com/reppiks490/Icarus/blob/a2faf5484ffb50a163ef42db01eca5a063e7d3f1/docs/integrations/MFFU_DURABLE_READBACK_AUDIT.md) for caller-selected quiescent digest-bound copies. The tool summarizes recorded persistence and scope agreement. Copy capture provenance, fact body, ordering, execution projection, strategy ledger and account-specific Simulation evidence remain separate. No real account store, credential, provider, broker, deployment or runtime was accessed or changed.

Next owner Codex. Recheck exact-head hosted results and keep the audit separate from credentialed Simulation work. Use the [owner coordination entrypoint](https://github.com/reppiks490/icarus-owner-actions/blob/main/coordination/START_HERE.md) for live scope.
