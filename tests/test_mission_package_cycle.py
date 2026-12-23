"""A cycle among declared work packages must be rejected.

Cycle detection used to walk only requirement-level dependencies, so a declared
`work_packages[].dependencies` cycle — the graph the certificate itself walks —
was accepted: a register with `WP-preservation` depending on `WP-inventory` and
back returned `exit 0` and printed a certificate.

This is the regression test for that. It fails on the compiler before the declared
package edges joined the checked graph and passes after.
"""
from __future__ import annotations

import unittest

from mission.compiler import validate


def _row(ident: int, package: str) -> dict:
    return {
        "id": ident, "title": f"requirement {ident}", "work_package_id": package,
        "priority": "P0", "owner": "CODEX", "completion_state": "DISCOVERED",
        "dependencies": [], "acceptance_criteria": ["stated"],
        "blockers": [], "execution_authorized": False,
    }


def _record(packages) -> dict:
    return {
        "schema_version": "1.0", "mission_state": "PARTIAL",
        "observed_at": "2026-12-06T18:00:00Z",
        "invariants": {key: False for key in (
            "chatgpt_automation_changes_authorized", "live_trading_authorized",
            "broker_activation_authorized", "new_spend_authorized",
            "force_push_authorized", "unreviewed_merge_authorized",
            "protected_holdout_tuning_authorized")},
        "requirements": [_row(i, "WP-a") for i in range(1, 203)],
        "work_packages": packages,
    }


def _package(ident: str, state: str, deps=None) -> dict:
    return {"id": ident, "requirement_ids": [], "priority": "P0",
            "dependencies": list(deps or []), "state": state,
            "owner": "CODEX", "acceptance": "stated"}


class PackageCycleTests(unittest.TestCase):
    def test_a_two_package_cycle_is_rejected(self):
        record = _record([_package("WP-a", "VERIFIED", ["WP-b"]),
                          _package("WP-b", "VERIFIED", ["WP-a"])])
        with self.assertRaises(ValueError) as caught:
            validate(record)
        self.assertIn("cycle", str(caught.exception))

    def test_a_self_cycle_is_rejected(self):
        record = _record([_package("WP-a", "VERIFIED", ["WP-a"])])
        with self.assertRaises(ValueError) as caught:
            validate(record)
        self.assertIn("cycle", str(caught.exception))

    def test_a_three_package_cycle_is_rejected(self):
        record = _record([_package("WP-a", "VERIFIED", ["WP-b"]),
                          _package("WP-b", "VERIFIED", ["WP-c"]),
                          _package("WP-c", "VERIFIED", ["WP-a"])])
        with self.assertRaises(ValueError) as caught:
            validate(record)
        self.assertIn("cycle", str(caught.exception))

    def test_an_acyclic_chain_still_validates(self):
        record = _record([_package("WP-a", "VERIFIED", ["WP-b"]),
                          _package("WP-b", "INTEGRATED")])
        self.assertTrue(validate(record))


if __name__ == "__main__":
    unittest.main()
