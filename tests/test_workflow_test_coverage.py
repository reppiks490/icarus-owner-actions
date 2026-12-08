"""Every test module must be run by a workflow, and gates must stay gates.

The contract job used to discover only ``test_coordination*.py``, so the
publication, board-age and clock-bound tests never ran in CI and a pull request
could merge a red suite while the job stayed green. A pattern and a path filter
are configuration, not behaviour, so these tests read them directly. They also
hold the workflows to their own exit codes: a gate that ends in ``|| true``
reports success while verifying nothing.
"""
from __future__ import annotations

import fnmatch
from pathlib import Path
import re
import unittest

WORKFLOWS = Path(".github/workflows")
TESTS = Path("tests")
# Anything that makes a failing command report success. Every step in these
# workflows is a gate, so none of them has a legitimate use for one.
NEUTRALISERS = ("|| true", "|| exit 0", "; true", "set +e", "continue-on-error: true")


def _workflows() -> dict[str, str]:
    return {path.name: path.read_text(encoding="utf-8")
            for path in sorted(WORKFLOWS.glob("*.yml"))}


def _discover_patterns(text: str) -> list[str]:
    """Every ``unittest discover`` pattern in a workflow (default ``test*.py``)."""
    return [match.group(1) or "test*.py"
            for match in re.finditer(
                r"unittest discover -s tests(?: -p ['\"]([^'\"]+)['\"])?", text)]


def _paths(text: str, trigger: str) -> list[str] | None:
    """The globs under one trigger's ``paths:``; None when it has no such trigger.

    Each trigger block is read on its own: reading the whole ``on:`` section
    would let a ``push`` filter satisfy an assertion about ``pull_request``.
    """
    section = re.search(
        rf"^  {trigger}:\s*\n(.*?)(?=^  \S|^[^\s#]|\Z)", text, re.M | re.S)
    if section is None:
        return None
    return re.findall(r"^\s+- ['\"]?([^'\"\n]+?)['\"]?$", section.group(1), re.M)


class WorkflowTestCoverageTests(unittest.TestCase):
    def test_every_test_module_is_discovered(self):
        modules = sorted(path.name for path in TESTS.glob("test_*.py"))
        self.assertTrue(modules, "no test modules found")
        patterns = [pattern for text in _workflows().values()
                    for pattern in _discover_patterns(text)]
        uncovered = [name for name in modules
                     if not any(fnmatch.fnmatch(name, pattern) for pattern in patterns)]
        self.assertEqual(
            uncovered, [],
            f"no workflow step runs {uncovered}; discover patterns are {patterns}",
        )

    def test_a_workflow_running_tests_is_triggered_by_their_changes(self):
        modules = sorted(path.name for path in TESTS.glob("test_*.py"))
        problems: dict[str, list[str]] = {}
        for name, text in _workflows().items():
            patterns = _discover_patterns(text)
            if not patterns:
                continue
            running = [module for module in modules
                       if any(fnmatch.fnmatch(module, pattern) for pattern in patterns)]
            for trigger in ("pull_request", "push"):
                paths = _paths(text, trigger)
                if paths is None:
                    continue
                missed = [f"tests/{module}" for module in running
                          if not any(fnmatch.fnmatch(f"tests/{module}", path)
                                     for path in paths)]
                if missed:
                    problems[f"{name} ({trigger})"] = missed
        self.assertEqual(problems, {})

    def test_mission_register_validates_pushes_to_main(self):
        # The register was checked only on pull requests, so the commit that
        # landed on main was never validated and a direct push got nothing.
        text = _workflows()["mission-register.yml"]
        push = re.search(
            r"^  push:\s*\n(.*?)(?=^  \S|^[^\s#]|\Z)", text, re.M | re.S)
        self.assertIsNotNone(push, "mission-register no longer runs on pushes to main")
        self.assertRegex(
            push.group(1), r"(?m)^    branches:\s*\[['\"]?main['\"]?\]$",
            "mission-register's push trigger no longer targets main",
        )
        self.assertEqual(
            set(_paths(text, "push") or []),
            {"mission/**", "tests/test_mission_*.py",
             ".github/workflows/mission-register.yml"},
            "mission-register's push path filter drifted",
        )

    def test_mission_job_runs_the_certificate_suite_on_both_events(self):
        workflow = _workflows()["mission-register.yml"]
        for event in ("push", "pull_request"):
            self.assertIn("tests/test_mission_*.py", _paths(workflow, event))
        self.assertIn("unittest discover -s tests -p 'test_mission_*.py'", workflow)

    def test_gates_are_present_and_cannot_be_neutralised(self):
        # #157: the publication verify step passed with `|| true` appended.
        # #159: the board gate could be deleted outright, or suffixed with
        # `|| true`, and the whole suite stayed green. Both are exit-code
        # wiring, so one test holds every workflow to it.
        workflows = _workflows()
        self.assertIn("python -m coordination_fabric check",
                      workflows["coordination-fabric.yml"])
        for name, text in workflows.items():
            for neutraliser in NEUTRALISERS:
                self.assertNotIn(
                    neutraliser, text,
                    f"{name} neutralises an exit code with {neutraliser!r}",
                )

    def test_the_scheduled_run_is_the_only_strict_check(self):
        # #161: the scheduled run is the only caller with the board comparison
        # enabled; every other trigger is deliberately staleness-only. Flipping
        # or removing this branch turns drift detection off while CI stays green.
        text = _workflows()["coordination-fabric.yml"]
        branch = 'if [ "$GITHUB_EVENT_NAME" = "schedule" ]; then'
        self.assertIn(branch, text,
                      "the scheduled run is no longer the strict check (branch missing or changed)")
        then_at = text.index(branch)
        else_at = text.index("else", then_at)
        strict_at = text.index("MAX_AGE_MINUTES=45", then_at)
        loose_at = text.index('extra="--staleness-only"')
        self.assertLess(strict_at, else_at,
                        "the schedule branch must tighten the limit to 45 minutes")
        self.assertGreater(loose_at, else_at,
                           "only non-schedule runs may be staleness-only")

if __name__ == "__main__":
    unittest.main()
