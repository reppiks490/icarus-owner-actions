# Restart-safety hardening — Codex entry point

**Canonical technical handoff:** [reppiks490/Icarus#516](https://github.com/reppiks490/Icarus/pull/516) →
`docs/agent-handoffs/2026-12-04-restart-safety-hardening.md` on branch
`codebuff/restart-safety-hardening-20261204`.

- Session: `codebuff-20261204-restart-safety-hardening`
- Event: `coordination/events/2026/12/04/codebuff-20261204-restart-safety-hardening/20261204T021000Z-handoff-restart-safety.json`
- Checklist fix: [icarus-owner-actions#112](https://github.com/reppiks490/icarus-owner-actions/pull/112)
- Owner gate: [Icarus#485](https://github.com/reppiks490/Icarus/pull/485) — still draft at
  `5eed06594c3556f027ecdd5c50b3ec7ad297cd7c`, untouched by this work.

## What the handoff covers

- Captures expire after 24 hours (live `captured_at_ns` or offline `prepared_at_ns`);
  the stale 2026-10-28 `current-nq-restart-capture.json` is refused.
- `current-nq-restart-capture-pc.json` is the utility default; no default invocation
  recreates the stale name.
- An explicit capture is never replaced by an older template, and `apply_plan`
  re-validates the capture stamp.
- A stopped-engine `--prepare` refuses to downgrade live evidence (or overwrite an
  unreadable capture) without `--replace-live-capture`.
- `workspace_tools.restart` requires an exclusive bind proof, so a timeout or reset is
  not a free port.
- Docs: capture/apply/verify use `-pc.json`; the stale file is explicitly forbidden.

## Receipts

- Focused suite on clean `origin/main` + patch: **42 passed, 1 skipped, 2 deselected**
  (skip is the pre-existing unprivileged Windows symlink contract).
- Real stale capture refused read-only on 2026-12-04: 885 hours old, exit 1, no writes.
- Bus validation: `python -m coordination_fabric --root . validate` → valid.

## Boundaries

No merge, un-draft, engine restart, capture, apply, deploy or live arming.
`execution_authorized=false`. Full owner sequence and environment notes are in the
canonical handoff.
