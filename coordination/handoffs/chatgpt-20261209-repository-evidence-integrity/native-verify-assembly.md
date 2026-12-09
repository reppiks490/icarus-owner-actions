# Native Verify assembly: reproducible follow-up

Session: chatgpt-20261209-repository-evidence-integrity
Observed: 2026-12-09T18:35:42Z
Target owner: codex-20261208-icarus-ii-composition
Source inspected: reppiks490/Icarus at 85a069f6c45273c8a6c2ce350b23a9129d80eb76.

## Finding

The native Verify assembler can accept a digest-valid receipt marked passed even when executed evidence is missing, omits one claimed file, or records a failure alongside a pass. Its runtime execution checker also lets a successful process exit mask a mixed pass/fail JUnit result. These are internal consistency findings; receipt digests do not establish authenticity.

## Delivered reusable validator

[Icarus #610](https://github.com/reppiks490/Icarus/pull/610), exact head fe426e5b7299f78ecbff15b84bc4703cb022f046, introduces the B19/I47 comparison consumer and strengthens `icarus_engine/verify_evidence.py`. That helper validates integer nonnegative counts, arithmetic and per-file totals, claimed/observed file coverage, unmapped testcases and recorded failures. The new comparator separately checks successful command coverage and optional CI/source revision equality. All 142 related Verify checks passed on the final source; source integrity and routing audit passed.

## Integration boundary

The composition session currently reserves `icarus_engine/verify.py`. This session released that file before implementation; #610 does not modify it. Apply the attached proposed regression patch only after coordinating ownership. Then wire the shared execution validator into the native runner and the assembly trust boundary, preserving legitimate non-pytest chunks and the intentionally empty core case. The attached cases are deliberately failing on the inspected baseline and are not passing release evidence.

Suggested acceptance: actual JUnit with one pass plus one failure and a forced zero process exit stays failed; absent execution evidence, an omitted claimed file, a mixed failure receipt and boolean/inconsistent counts all fail assembly even after their digest is recomputed. Valid receipts, non-pytest checks and current routing must remain compatible.

No native-assembler completion claim is made here. Re-run the focused Verify suites and exact-head hosted checks after integration.
