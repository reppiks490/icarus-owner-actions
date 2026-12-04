# Restart-safety hardening — Codex entry point

**Canonical technical handoff:** [reppiks490/Icarus#516](https://github.com/reppiks490/Icarus/pull/516) →
`docs/agent-handoffs/2026-12-04-restart-safety-hardening.md` on branch
`codebuff/restart-safety-hardening-20261204` (code commit `4cf5dcc0c9f7`; later commits
are documentation only).

- Session: `codebuff-20261204-restart-safety-hardening`
- Event: `coordination/events/2026/12/04/codebuff-20261204-restart-safety-hardening/20261204T021000Z-handoff-restart-safety.json`
- Checklist fix: [icarus-owner-actions#112](https://github.com/reppiks490/icarus-owner-actions/pull/112)
- Owner gate: [Icarus#485](https://github.com/reppiks490/Icarus/pull/485) — still draft at
  `5eed06594c3556f027ecdd5c50b3ec7ad297cd7c`, untouched by this work.

## Receipts

- Focused suite on clean `origin/main` + patch: **42 passed, 1 skipped, 2 deselected**
  (skip is the pre-existing unprivileged Windows symlink contract).
- Real stale `current-nq-restart-capture.json` refused read-only on 2026-12-04: 885 hours
  old at that check, exit 1, no writes.
- Bus validation: `python -m coordination_fabric --root . validate` → valid.

The canonical handoff carries the six behavior changes, exact reproduction commands,
hosted-CI state, prior work in this workstream, the owner sequence and environment notes.

Boundaries: no merge, un-draft, restart, capture, apply, deploy or live arming;
`execution_authorized=false`.
