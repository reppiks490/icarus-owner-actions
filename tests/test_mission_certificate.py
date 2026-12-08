"""The mission certificate must be able to say yes, and must say why when it cannot.

`certificate()` returned `entire_system_certified: False` as a literal. A
certificate that is hard-coded to false carries no information: it reports the
same answer for an empty register, for today's register with 202 unverified
requirements, and for a register in which every requirement carries pinned
source, an exact-commit test and a persisted artifact. It is the mirror image of
a gate that an empty set satisfies, and it also gave the owner no way to learn
which requirements were the reason.
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from mission.compiler import BASELINE, INVARIANTS, certificate

_ROOT = Path(__file__).resolve().parents[1]
_COMMIT = "a" * 40
_ARTIFACT = "b" * 64


def _verified_row(ident: int) -> dict:
    return {
        "id": ident,
        "title": f"requirement {ident}",
        "acceptance_criteria": [f"requirement {ident}"],
        "work_package_id": "WP-1",
        "owner": "DOMAIN_OWNER",
        "dependencies": [],
        "blockers": [],
        "completion_state": "VERIFIED",
        "execution_authorized": False,
        "consumers": [],
        "verification": {
            "repository": "reppiks490/icarus-owner-actions",
            "commit_sha": _COMMIT,
            "verified_at": "2026-12-06T00:00:00Z",
            "method": "offline record review",
            "vetoes": [],
            "tests": [{"command": "python3 -m unittest", "exit_code": 0, "commit_sha": _COMMIT}],
            "artifacts": [{"identity": "evidence.json", "sha256": _ARTIFACT}],
        },
    }


def _fully_evidenced_record() -> dict:
    return {
        "schema_version": "1.0",
        "mission_state": "PARTIAL",
        "observed_at": "2026-12-06T00:00:00Z",
        "invariants": {key: False for key in INVARIANTS},
        "requirements": [_verified_row(ident) for ident in sorted(BASELINE)],
    }


class RegisterCertificateTests(unittest.TestCase):
    def setUp(self):
        self.register = json.loads((_ROOT / "mission" / "register.json").read_text(encoding="utf-8"))
        self.cert = certificate(self.register)

    def test_todays_register_is_not_certified(self):
        self.assertFalse(self.cert["entire_system_certified"])

    def test_every_uncertified_requirement_is_named(self):
        uncertified = [row["id"] for row in self.register["requirements"]
                       if row["completion_state"] not in ("VERIFIED", "INTEGRATED", "NOT_APPLICABLE")]
        self.assertEqual(sorted(self.cert["uncertified_requirement_ids"]), uncertified)
        self.assertEqual(self.cert["uncertified_count"], len(uncertified))
        self.assertEqual(self.cert["uncertified_count"], 202)

    def test_declared_verified_count_matches_named_verified_rows(self):
        verified = [row["id"] for row in self.register["requirements"]
                    if row["completion_state"] in ("VERIFIED", "INTEGRATED")]
        self.assertEqual(self.cert["declared_verified_count"], len(verified))


class CertificateCanSayYesTests(unittest.TestCase):
    def test_fully_evidenced_register_is_certified(self):
        # RED before the fix: `entire_system_certified` was the literal False, so a
        # register in which every requirement carries the evidence `validate()`
        # demands still reported False.
        cert = certificate(_fully_evidenced_record())
        self.assertTrue(cert["entire_system_certified"], cert)
        self.assertEqual(cert["uncertified_count"], 0)
        self.assertEqual(cert["uncertified_requirement_ids"], [])

    def test_declared_package_without_requirements_blocks_certification(self):
        # RED before the fix: `done` marked this package uncertified, but only
        # requirement rows fed `entire_system_certified`, so a DISCOVERED
        # placeholder package was invisible and the system reported certified.
        record = _fully_evidenced_record()
        record["work_packages"] = [
            {"id": "WP-1", "state": "VERIFIED", "dependencies": []},
            {"id": "WP-EMPTY", "state": "DISCOVERED", "dependencies": []},
        ]
        cert = certificate(record)
        self.assertFalse(
            cert["entire_system_certified"],
            f"WP-EMPTY is DISCOVERED but the certificate says the system is "
            f"certified: {cert}",
        )
        self.assertEqual(cert["uncertified_package_ids"], ["WP-EMPTY"])

    def test_one_unverified_requirement_blocks_certification(self):
        record = _fully_evidenced_record()
        broken = record["requirements"][7]
        broken["completion_state"] = "DISCOVERED"
        broken["verification"] = None
        cert = certificate(record)
        self.assertFalse(cert["entire_system_certified"])
        self.assertEqual(cert["uncertified_requirement_ids"], [broken["id"]])

    def test_empty_register_is_not_certified(self):
        record = _fully_evidenced_record()
        record["requirements"] = []
        with self.assertRaises(ValueError):
            certificate(record)


if __name__ == "__main__":
    unittest.main()
