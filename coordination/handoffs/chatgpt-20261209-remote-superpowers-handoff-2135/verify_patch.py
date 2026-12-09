"""Bounded proof for the isolated ICARUS #602 UTF-8 correction.

This verifies patch shape, red/green encoding detection, and actual Git readback
in a disposable synthetic fixture. It does NOT run the full ICARUS test suite.
"""
from __future__ import annotations

import ast
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
PATCH = ROOT / "ICARUS_PR_602_UTF8_FIX.patch"
ORIGINAL = '''import subprocess

def _git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()


def _load_native_apis(siblings):
    return None
'''


def subprocess_call_has_literal_utf8(code: str) -> bool:
    tree = ast.parse(code)
    calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
             and isinstance(node.func, ast.Attribute)
             and isinstance(node.func.value, ast.Name)
             and node.func.value.id == "subprocess"
             and node.func.attr == "check_output"]
    if len(calls) != 1:
        raise AssertionError("Expected exactly one Git subprocess call")
    call = calls[0]
    encoding = next((kw.value for kw in call.keywords if kw.arg == "encoding"), None)
    return isinstance(encoding, ast.Constant) and encoding.value == "utf-8"


class PatchProof(unittest.TestCase):
    def test_unfixed_call_is_rejected(self) -> None:
        self.assertFalse(subprocess_call_has_literal_utf8(ORIGINAL))

    def test_patch_applies_and_pins_utf8(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            path = folder / "tools" / "unified_ecosystem_replay.py"
            path.parent.mkdir()
            path.write_text(ORIGINAL, encoding="utf-8")
            process = subprocess.run(["git", "apply", "--check", str(PATCH)], cwd=folder,
                                     capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(process.returncode, 0, process.stderr)
            process = subprocess.run(["git", "apply", str(PATCH)], cwd=folder,
                                     capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(process.returncode, 0, process.stderr)
            updated = path.read_text(encoding="utf-8")
            self.assertTrue(subprocess_call_has_literal_utf8(updated))
            self.assertEqual(updated.replace(', encoding="utf-8"', ''), ORIGINAL)

            namespace: dict[str, object] = {}
            exec(compile(updated, str(path), "exec"), namespace)
            repo = folder / "sample_git"
            subprocess.run(["git", "init", "-q", str(repo)], check=True)
            self.assertEqual(namespace["_git"](repo, "rev-parse", "--is-inside-work-tree"), "true")

    def test_unchanged_scope_and_no_side_effects(self) -> None:
        patch = PATCH.read_text(encoding="utf-8")
        changes = [line for line in patch.splitlines() if line.startswith(("+", "-"))
                   and not line.startswith(("+++", "---"))]
        self.assertEqual(len(changes), 2)
        self.assertIn('text=True, encoding="utf-8"', changes[1])
        self.assertNotIn("shell=True", patch)


if __name__ == "__main__":
    unittest.main(verbosity=2)
