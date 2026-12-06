"""Certification must follow the dependency graph, and packages must be declared.

`certificate()` derived `entire_system_certified` from each requirement's own
`completion_state` alone. `validate()` checked only that a dependency string
equalled some requirement's `work_package_id`, never that the package was
declared or that the dependency had been done. A register where all 202
requirements claim `VERIFIED` over work packages that are all `DISCOVERED`
therefore reported `entire_system_certified: true`, and any string a row used
became a valid package identity.

Both are fail-open: they let the certificate answer "yes" for work that the
register itself records as not done, and they accept a package identity that no
`work_packages` entry describes. The requirement's own state is unchanged by
this fix, and so is every evidence rule in `validate()`.
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from mission.compiler import CERTIFIED_STATES, certificate, validate

_COMMIT = "a" * 40
_ARTIFACT = "b" * 64


def _row(ident: int, package: str, state: str) -> dict:
    row = {
        "id": ident, "title": f"requirement {ident}", "part": "probe",
        "work_package_id": package, "priority": "P0", "owner": "CODEX",
        "coordinator": "CODEX", "completion_state": state,
        "implementation_state": "probe", "authority_class": "RESEARCH_ONLY",
        "dependencies": [], "acceptance_criteria": ["stated"],
        "acceptance_definition_status": "STATED", "evidence": [], "consumers": [],
        "blockers": [], "exact_next_action": "probe",
        "execution_authorized": False,
    }
    if state in ("VERIFIED", "INTEGRATED"):
        row["verification"] = {
            "repository": "reppiks490/icarus-owner-actions", "commit_sha": _COMMIT,
            "verified_at": "2026-12-06T18:00:00Z", "method": "local suite", "vetoes": [],
            "tests": [{"command": "python3 -m unittest", "exit_code": 0, "commit_sha": _COMMIT}],
            "artifacts": [{"identity": "probe.json", "sha256": _ARTIFACT}],
        }
    return row


def _record(rows, packages) -> dict:
    return {
        "schema_version": "1.0", "mission_state": "PARTIAL",
        "observed_at": "2026-12-06T18:00:00Z",
        "invariants": {key: False for key in (
            "chatgpt_automation_changes_authorized", "live_trading_authorized",
            "broker_activation_authorized", "new_spend_authorized",
            "force_push_authorized", "unreviewed_merge_authorized",
            "protected_holdout_tuning_authorized")},
        "requirements": rows, "work_packages": packages,
    }


def _package(ident: str, state: str, deps=None) -> dict:
    return {"id": ident, "requirement_ids": [], "priority": "P0",
            "dependencies": list(deps or []), "state": state,
            "owner": "CODEX", "acceptance": "stated"}


def _baseline(package: str = "WP-a"):
    """All 202 baseline ids, each claiming VERIFIED, in one package."""
    return [_row(i, package, "VERIFIED") for i in range(1, 203)]


class DependencyCertificationTests(unittest.TestCase):
    def test_declared_package_that_is_not_done_cannot_be_certified(self):
        # Every requirement claims VERIFIED; the package it belongs to says DISCOVERED.
        record = _record(_baseline(), [_package("WP-a", "DISCOVERED")])
        result = certificate(record)
        self.assertFalse(result["entire_system_certified"])
        self.assertEqual(result["uncertified_count"], 202)
        self.assertEqual(result["uncertified_requirement_ids"], list(range(1, 203)))

    def test_an_uncertified_dependency_blocks_the_dependent_package(self):
        # Rows live in WP-a, which depends on WP-b; WP-b has not been done.
        record = _record(_baseline("WP-a"), [_package("WP-a", "VERIFIED", ["WP-b"]),
                                              _package("WP-b", "DISCOVERED")])
        result = certificate(record)
        self.assertFalse(result["entire_system_certified"])
        self.assertEqual(result["uncertified_count"], 202)

    def test_a_two_step_uncertified_dependency_is_found(self):
        record = _record(_baseline("WP-a"), [_package("WP-a", "VERIFIED", ["WP-b"]),
                                              _package("WP-b", "VERIFIED", ["WP-c"]),
                                              _package("WP-c", "DISCOVERED")])
        self.assertFalse(certificate(record)["entire_system_certified"])

    def test_everything_done_is_still_certified(self):
        record = _record(_baseline("WP-a"), [_package("WP-a", "VERIFIED", ["WP-b"]),
                                              _package("WP-b", "INTEGRATED")])
        result = certificate(record)
        self.assertTrue(result["entire_system_certified"])
        self.assertEqual(result["uncertified_requirement_ids"], [])

    def test_a_requirement_in_an_undeclared_package_is_rejected_by_name(self):
        rows = _baseline()
        rows[0]["work_package_id"] = "WP-ghost-undeclared"
        record = _record(rows, [_package("WP-a", "VERIFIED")])
        with self.assertRaises(ValueError) as caught:
            validate(record)
        self.assertIn("WP-ghost-undeclared", str(caught.exception))

    def test_a_dependency_on_an_undeclared_package_is_rejected_by_name(self):
        rows = _baseline()
        rows[0]["dependencies"] = ["WP-ghost-undeclared"]
        record = _record(rows, [_package("WP-a", "VERIFIED")])
        with self.assertRaises(ValueError) as caught:
            validate(record)
        self.assertIn("WP-ghost-undeclared", str(caught.exception))

    def test_a_duplicate_work_package_id_is_rejected(self):
        record = _record(_baseline(),
                         [_package("WP-a", "VERIFIED"), _package("WP-a", "VERIFIED")])
        with self.assertRaises(ValueError) as caught:
            validate(record)
        self.assertIn("WP-a", str(caught.exception))

    def test_the_real_register_still_validates_and_still_names_202(self):
        record = json.loads(Path("mission/register.json").read_text(encoding="utf-8"))
        self.assertTrue(validate(record))
        result = certificate(record)
        self.assertFalse(result["entire_system_certified"])
        self.assertEqual(result["uncertified_count"], 202)
        self.assertTrue(set(result["uncertified_requirement_ids"]) == set(range(1, 203)))

    def test_certified_states_are_unchanged(self):
        # The certificate's notion of "done" is not widened by this fix.
        self.assertEqual(CERTIFIED_STATES, frozenset(("VERIFIED", "INTEGRATED", "NOT_APPLICABLE")))


if __name__ == "__main__":
    unittest.main()
