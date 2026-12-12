# ICARUS remote integration — Superpowers agent handoff (2026-12-09)

**Status:** Documented on an isolated documentation branch; the narrowly scoped source repair is proposed separately in [draft PR #615](https://github.com/reppiks490/Icarus/pull/615). **Neither source change nor documentation has been merged or deployed. No runtime changes, PC access, broker arming, provider spend or credential access.**

## Start here

The main technical report is [REMOTE_INTEGRATION_HANDOFF.md](REMOTE_INTEGRATION_HANDOFF.md). It records the eight-PR exact-head review, current source identities, CI workflow evidence, one reproducible #602 failure, the sole direct PR file overlap (#602/#607), active coordination conflicts, and a claimable continuation checklist.

Files in this package:

| File | Purpose |
| --- | --- |
| [REMOTE_INTEGRATION_HANDOFF.md](REMOTE_INTEGRATION_HANDOFF.md) | Verified source-qualified remote audit and next-agent plan |
| [ICARUS_PR_602_UTF8_FIX.patch](ICARUS_PR_602_UTF8_FIX.patch) | Unapplied one-line candidate correction for #602's explicit UTF-8 source policy violation |
| [integration_snapshot.json](integration_snapshot.json) | Machine-readable PR heads/status and evidence snapshot; historical, not a live CI monitor |
| [verify_patch.py](verify_patch.py) | Three isolated synthetic fixture checks for the patch; **not** the full ICARUS test suite |
| [SERVER_ROUTE_COMPOSITION_ACCEPTANCE.md](SERVER_ROUTE_COMPOSITION_ACCEPTANCE.md) | Source-qualified #602/#607 combined native HTTP-route acceptance matrix and security gates; **not** a passing combined-server test |

**Archive context:** The original technical report was written before this GitHub documentation branch existed. Its closing line saying the package was "not a GitHub PR" means the *underlying Icarus source patch was not submitted, merged, or deployed*. This handoff is now being published via a separate **owner-actions documentation-only PR**, not as a source change to `reppiks490/Icarus`.

The original four-file local ZIP was validated with `unzip` and byte-for-byte comparisons before publishing these text artifacts to GitHub. Fresh isolated verification on 2026-12-09 ran `python3 verify_patch.py`: **3 tests passed**. The published README and files must still be reviewed for factual freshness after any additional PR pushes.

## Scope and earlier work

1. **Ecosystem/inventory research.** Reviewed the owner-provided ICARUS arsenal list as a *historical catalog*, not proof that every listed provider/tool is installed or available. Read previous Icarus engineering guidance, canonical repos and ongoing PRs, and distinguished source branch from actual owner PC deployment.
2. **Horizon/Product Design review attempt.** Read [PR #609's synthetic standalone preview](https://github.com/reppiks490/Icarus/blob/b5534631b9df9d6a384d80976130b552bf72bfce/docs/ui/horizon-observatory-20261209/preview.html) and inspected source integration behavior. The hosted Observatory was behind interactive sign-in; browser access did not result in verified screenshots or a complete authenticated product walkthrough. **No finished visual/accessibility audit is claimed.** Do not treat the synthetic fixture as live portfolio evidence.
3. **Cloud-only technical investigation.** Inspected Icarus PRs #601, #602, #605, #606, #607, #609, #610 and #611, their exact changed filenames, Actions attached to recorded heads, two failed #602 job logs, and the relevant server route patches and source encoding policy.
4. **Fix candidate, not a shipped repair.** Diagnosed `tools/unified_ecosystem_replay.py:48` at #602's recorded head `563d644211882c86bdf69be6ad57805b50ae820a` and prepared a single-line patch adding `encoding="utf-8"` to the `subprocess.check_output` invocation. Tested it on a disposable synthetic fixture with actual `git apply` and Git readback, *not* the full original repository or CI. Do not claim #602 is fixed until the owner of that PR applies and verifies it.

## Subsequent cloud-only source repair (separate PR)

After this historical audit, the verified one-line UTF-8 candidate was committed **only** to a new isolated branch stacked atop the #602 head. See **[Icarus draft PR #615](https://github.com/reppiks490/Icarus/pull/615)** at commit `6f354dddcbdec10dbfd9678a24f7727d2e6c295e`, based on `codex/unified-ecosystem-20261209`. An independent GitHub compare reports exactly one changed file, `tools/unified_ecosystem_replay.py`, with one insertion and one deletion; the source was fetched back and matched. The parent #602 branch and `main` were not changed by this fix.

**Verification distinction:** isolated synthetic patch checks passed (3/3), but exact-head hosted `verify`, `tests`, and `source-integrity` checks were newly queued/in progress at the last observation. Do **not** infer those have passed or that integration/deployment has been completed. Tracking coordination session: `chatgpt-20261209-unified-replay-utf8-2146`. [Follow-up branch and CI](https://github.com/reppiks490/Icarus/pull/615) must be re-read for current results.

## Grounded findings

- #602's two failing workflows at recorded head `563d6442` share one root-cause regression: `tests_engine/test_source_text_encoding.py::test_production_tree_pins_literal_utf8` flags an unpinned encoding. See [Verify run 48242109393](https://github.com/reppiks490/Icarus/actions/runs/48242109393) and [tests run 48242109321](https://github.com/reppiks490/Icarus/actions/runs/48242109321).
- **Only exact path collision in the eight-PR matrix:** #602 and #607 both change `icarus_engine/server.py`. Their route additions differ but require combined authorization and read-only contract tests before integration.
- #609 controls existing native Horizon styling/inspector paths and has an active session reservation. An additional active investigation session reserves `dashboard.html`, `blackbox.html`, and `server.py`. **Never modify those files without coordination**.
- The coordination bus shows no current *compiled reservation* collisions at the last inspection, which is different from PR diff overlap. Its authoritative state is [ACTIVE.md](../../ACTIVE.md) and [collisions.json](../../collisions.json); refresh both before any edits.
- PRs passing their own workflows do not constitute a combined release pass or physical PC/mobile adoption proof.

## Next-agent checklist

1. Read [START_HERE](../../START_HERE.md), [coordination README](../../README.md), [ACTIVE](../../ACTIVE.md), [collisions](../../collisions.json), owner status and relevant directives. Use a **new session ID**, do not reuse this one.
2. Select the narrow workstream: #602 fix or #602/#607 composition. Publish a new `PLAN` / `CLAIM` before mutating the actual Icarus repository, after checking reserved paths.
3. For #602, verify the unmodified call still exists, apply the candidate patch on an isolated branch, run the real `test_source_text_encoding.py` and replay tests, then exact-head hosted Verify and Linux/Windows CI. Never relax the encoding policy or silently skip missing fixtures.
4. For #602/#607 composition, merge their **routes** on a fresh isolated base with authorization, invalid-selector, method-denial, owner/viewer, and workspace-isolation tests. Respect active `server.py` reservation before touching it.
5. Verify #609 visually with actual screenshots and separate synthetic/live labeling, then evaluate #601 mobile evidence with device-specific authority; these are distinct gates.
6. Publish findings back to the central bus with exact SHAs and run IDs. **Do not** change account/provider credentials, paid usage, live broker authority, private PC state, or protected runtime on the strength of this handoff.

## Source of authority

Canonical GitHub repos: [Icarus](https://github.com/reppiks490/Icarus), [Icarus-engine](https://github.com/reppiks490/Icarus-engine), and [icarus-owner-actions](https://github.com/reppiks490/icarus-owner-actions). Coordination rules, owner boundaries and current claims take priority over stale handoff snapshots.

**Classification:** documentation, reproducible synthetic proof, and unmerged guidance. No qualified trading, live source evidence, runtime status, or production rollout is implied.
