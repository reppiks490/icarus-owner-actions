# Icarus task inventory

Run from the repository root with Python 3.10 or later and an authenticated GitHub CLI. The command reads open issues and PRs across the twelve repositories listed in `coordination_fabric/tasks.py`. The list covers the canonical runtime, Engine, Owner Actions, the system hub, research satellites, and the donor dossier repository. Supply repeated `--repo OWNER/NAME` arguments to choose a different set.

```sh
python -m coordination_fabric.tasks --json inventory.json --html inventory.html
```

Open the HTML file locally to search titles, select repositories, and filter by item type or check status. Both files carry the end of the collection interval. JSON also includes its start, exact PR head SHAs, review decisions, and timestamps. Reports contain titles and links visible to the authenticated GitHub account.

Each issue lists open PRs in the selected repositories for which GitHub returned a formal closing reference. A prose mention or an already merged fix can leave an issue with zero linked open PRs. A missing or mismatched head rollup appears as unknown. A check rollup describes CI at the observed head. Review and merge decisions remain separate.

Pagination covers issues, pull requests, and closing references. A repository that fails mid-read appears under errors and is excluded from item counts. The process writes the available results and exits with status 1 when any repository is incomplete. GitHub can change during the collection interval.

## Include subsystem validation

Add `--hub-report /path/to/divine-providence/provenance/validation_report.json` to show the measured test counts, compile results, and cross-system contract outcomes beside repository work. The report records the source file's SHA-256 and its own generation time. The optional input is local and the dashboard works offline. The scope comes from the hub's declaration and must agree with the listed systems. Older reports display unspecified scope. Scoped runs retain their omissions. A check marked failed stays visible in the table.

For a failed head, the inventory also reads the named check runs and commit statuses on that exact commit. A failed detail lookup preserves the observed rollup and displays an explicit missing-detail message. Use **View checks** to see the PR's current GitHub check details.

## Include recorded federation health

Pass `--federation-report federation_health.json --engine-commit <full-sha>` with the Engine monitor report from that revision. The dashboard shows the verdict, the time the monitor checked, its reasons, and a link to the exact source. The JSON includes the SHA-256 of the original bytes. A recorded RED or UNKNOWN is a valid observation. An unreadable or inconsistent report is labeled unavailable, and the command retains the task list and exits with status 1. The monitor can retain an earlier observation while its findings stay the same.
