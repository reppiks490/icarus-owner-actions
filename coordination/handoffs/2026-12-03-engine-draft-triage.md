# Engine draft triage — 2026-12-03

Session: `codebuff-20261203-blocker-sweep` (Codebuff). Observed at
**2026-12-03T05:45Z** with `gh pr view`, `gh api repos/.../pulls/<n>`, and
`gh pr checks`. **Read-only:** this document does not edit, un-draft, merge, or
approve any PR. It grants no execution or production-decision authority.

Scope: `reppiks490/Icarus-engine` #260, #142, #209, #141. All four are drafts.
Check counts are the hosted checks reported at the head below; they are not a
re-run against current `main`.

## Summary

| PR | Head | Base | Mergeable (REST) | Checks at head | Gate in body | Gate state | Blocking now |
|---|---|---|---|---|---|---|---|
| #260 | `0f49b38ed983` | `main` | `true` / `clean` | 15 pass, 1 skip | Native Windows + owner-PC runtime verification; broader data/adapter findings; companion #485 | **Not satisfied** | #485 owner-PC gate; stale body sentence; branch five weeks behind main |
| #142 | `dfb18e96805f` | `claude/r01-c2-prereg` (`72f5bdb8`) | `true` / `clean` against that base | 12 pass | #137 merged; second review of leakage/null/costs/fills/ledger | #137 **satisfied**; second review **not recorded** | Stale stacked base (14,162 behind main); no second review |
| #209 | `15401aac4d51` | `claude/r01-fr1-code` (= `dfb18e96`, #142 head) | `true` / `clean` against that base | 14 pass | #137 merged; settled complete-day rule; recoverable versioned archives | #137 **satisfied**; remaining two **not satisfied** | Ambiguous unversioned explorer overlap; stale frozen snapshots; stacked on #142 |
| #141 | `ba05a182b4aa` | `main` | `true` / `clean` | 12 pass | Fresh exact-head peer review; keep draft; separate scope for real packages | **Not verifiably satisfied** | No public review at `ba05a182`; owner decision required |

`gh pr view --json mergeable,mergeStateStatus` reported `UNKNOWN` for #260 and
#141 at this time; the REST `/pulls/<n>` values above are the computed ones. For
#142 and #209, `clean` is only against their stacked base, not `main`.

## #260 — Harden Engine authentication and federated data status

- Head `0f49b38ed983`, base `main`, draft, 3 commits, 14 files, +291/−12.
- Checks at head: **15 pass, 1 skip** (last updated 2026-10-26T21:51:26Z).
- Change surface: `icarus_engine/cli.py`, `server.py`, `dashboard.html`,
  `tools/provider_supplemental_transport.py`, auth/transport tests,
  `start-engine-background.ps1`, manifest and two MCP event records. It does
  **not** touch `.github/workflows/interrepo-peer-intelligence.yml`.

### Stale sentence (quoted exactly)

> The scheduled-only peer export contract remains unchanged after review.

This predates #292–#297. Peer export is no longer scheduled-only, and saying it
is unchanged invites a reviewer to assume the old cron contract still applies.

### Proposed replacement wording

> Engine peer export is now a chain-mode 20-minute heartbeat (#292–#297), with
> the successor dispatched as the first job step before checkout and the 1800 s
> freshness gate unchanged. This candidate does not modify that workflow or its
> bounds.

### Other gates and next action

- The body's companion gate (`reppiks490/Icarus#485`) is still open: 41 pass,
  1 skip, draft, behind the owner's native Windows and PC capture/rendered-UI
  checks. #260 should land with or after that sign-off, not before.
- The branch is `mergeable: true` but five weeks behind main; its 15 checks ran
  on the October head. Merge current `main` into the branch, correct the
  sentence above, rerun the full check set, and re-read the auth/transport diff
  against current main before requesting review.
- **Next action:** update the branch and body and rerun CI. Do not merge until
  #485's owner sign-off is recorded.

## #142 — R01-C2 FR-1 code (draft)

- Head `dfb18e96805f`, base **`claude/r01-c2-prereg`** at `72f5bdb866d1`
  (the pre-squash head of #137), draft, 1 commit, 3 files, +1,259.
- Checks at head: **12 pass** (last updated 2026-10-11T19:19:53Z).
- Compare against current `main`: **3 ahead, 14,162 behind**, `diverged`.

### Gate state

- Body: “Do not merge or run on real data until #137 is approved and merged.”
  #137 **is merged** as `a88ed02543bf` at 2026-12-03T02:02:45Z. This gate is
  satisfied but the PR body and base branch still reflect the pre-merge stack.
- Body: “The registration says the code merges only after a second review
  covering leakage, the null, costs, fills and the ledger.” GitHub reports
  **0 reviews and 0 comments** on #142. No second review is recorded.
- The PR still targets the stale `claude/r01-c2-prereg` branch, not `main`, so
  a green check on that base is not a green check against today's main.

### Next action

1. Retarget the PR to `main` (or merge `main` into the branch and retarget).
2. Run the CL suite at the new head: `python -m pytest tests_cl -q
   -p no:cacheprovider` (the body claims 188 passed; re-verify).
3. Request the second review explicitly against the five named areas; record it
   on the PR, not only in a body paragraph.
4. Update the body to state that #137 merged at `a88ed025`.
5. Keep it draft; do not run real data.

## #209 — Repair FR-1 provenance and fail closed

- Head `15401aac4d51`, base **`claude/r01-fr1-code`** at `dfb18e96805f`
  (exactly #142's head), draft, 4 commits, 6 files, +859/−68.
- Checks at head: **14 pass** (last updated 2026-10-25T16:18:15Z).
- The branch includes the #252 merge at `15401aac…`, so the outer-run lock is
  present at this head.

### Stack direction (correction)

#209's base is #142's head, so **#209 is stacked on #142**, not the reverse.
The durable handoff's phrase that #142 is “stacked behind #209” is backwards.
Merge order is #142 first, then #209; neither can go to `main` while #142 is
still based on the old prereg branch.

### Gate state

- Body: “Real FR-1 evaluation still requires the preregistration #137 to merge,
  a settled complete-day rule, and recoverable versioned historical archives.”
  #137 is merged (satisfied); the complete-day rule and versioned archives are
  still blocked by “ambiguous unversioned explorer overlap and stale frozen
  historical snapshots.”
- Body: “Independent review at `54edacb05760…` was clear.” GitHub records only
  an owner `COMMENTED` review at 2026-10-25T15:24:37Z, which is the body update;
  the clear review itself is not in the PR's review metadata. Treat it as a
  body claim, not independently verified here.
- The body's validation counts (47 focused, 215 CL, 1,130 app) predate the
  #252 merge; the 14 checks at `15401aac` are the current hosted evidence.

### Next action

1. Wait for #142's retarget/merge path; then retarget #209 to `main`.
2. Merge current `main`, rerun the 14 checks, and re-run the focused synthetic
   suite at the new head.
3. Resolve or explicitly keep blocked the unversioned explorer overlap and the
   stale frozen snapshots; do not run real FR-1 or write a real ledger.
4. Keep the review claim only if the review text can be linked.

## #141 — Atlas advisory finite-model decision value

- Head `ba05a182b4aa`, base `main`, draft, 12 commits, 29 files, +2,863.
- Checks at head: **12 pass** (last updated 2026-10-25T15:24:28Z).
- Change surface is `research_allocation/**` plus the reserved
  `tests/test_research_allocation.py` shim; no workflow change.

### Gate state

- Body: “Claude's earlier review covered prototype `15cad18d` only; this larger
  implementation requires a fresh exact-head peer review.”
- Public review comments:
  - 2026-10-11, Claude, at `15cad18d`: scope/overlap only, no blocking findings
    for a draft.
  - 2026-10-15, Codex: “no blocking findings”, 84 tests passed; the comment does
    not state the head SHA.
  - 2026-10-16: “I've completed the exact-head review”, no SHA and no findings.
- The body asserts “Fresh independent review CLEAR” at `ba05a182`, but no public
  comment or review at `ba05a182` records that result. **The gate is not
  verifiably satisfied from PR metadata**, even if the body is accurate.
- The body also says real decision packages, adapters and equal-budget benefit
  evaluation require separately agreed bounded scope; that work is not in this
  PR and should not be inferred from it.

### Next action

1. Post the fresh review at `ba05a182` with findings or an explicit clear, so
   the gate is public and pinned to the head.
2. Owner decides whether to un-draft; do not merge without that decision.
3. No runtime adapter, provider call, spend, or live scheduling change.

## Satisfied-but-unrecorded gates

- **#142 and #209:** the #137 merge gate is satisfied (`a88ed025`, merged
  2026-12-03T02:02:45Z), but both PR bodies still present it as pending. #142's
  base branch is still #137's old head.
- **#141:** the body claims the fresh exact-head review is clear, but the public
  record stops at `15cad18d`/an un-pinned 2026-10-15 review. The gate may be
  satisfied in fact; it is not satisfied *in the PR record*.
- **#209:** the `54edacb0` clear review is a body claim, not PR review metadata.

## Boundaries

- No PR here is authorized to merge by this triage.
- No live execution, provider request, spend, credential change, or scientific
  trial/ledger write is proposed.
- `execution_authorized` and `production_decision_authorized` remain false.
