# ICARUS master agent worklog and handoff directive

This directive applies to every agent and subagent working on ICARUS, Divine Providence, MFFU, Pepe/Qwen, research, dashboards, or related repositories, across all chats, hosts, and devices. The [coordination bus](../START_HERE.md) is the canonical starting point. A worker must be able to resume from shared files and evidence without the owner signing in on another device or reconstructing a conversation.

## Before work starts

1. Read this directive, applicable `AGENTS.md` files, the latest relevant handoff, and the current owner, reservation, and collision records. Record what you read. Check the recorded checkout, revision, and process or job state against current evidence.
2. Create a unique append-only worklog before any edit or state change. Use the repository's task handoff location when one exists. In a projectless workspace use `work/handoffs/<task>/<agent>.md`. Use a new log for each worker and preserve other workers' logs.
3. Record the task, owner goal, UTC start, chat and parent identifiers where shareable, repository and remote, worktree, branch, base and HEAD, staged, unstaged and untracked state, assigned paths, authority boundaries, and expected next owner. Publish `PLAN` or `CLAIM` with narrow repository-qualified targets before changing shared code, UI, workflows, data contracts, or documentation, including paths with no existing reservation.
4. Resolve unclear ownership or overlapping reservations using the coordination bus. Keep the uncertain paths read-only and advance independent work.
5. Include this directive in every delegation. Give the recipient this canonical link or attach the full directive if the recipient cannot reach the repository. Confirm the recipient has a workspace or shared destination for evidence.

## Record every action

After each task-related tool action or atomic work unit, append a dated entry. Include searches, API reads, edits, builds, tests, downloads, commits, browser actions, and decisions. Batch repetitive reads only when the entry lists the queries, counts and errors. For each entry capture:

- UTC timestamp and worker or chat identity.
- Tool or command, parameters, working directory, and target paths.
- Actual outcome, exit status, counts, hashes, and location of supporting evidence where available.
- Files or external state changed, resulting commit or artifact, and an explicit statement when there were no changes.
- Decisions, assumptions, ownership changes, failures, blockers, and the next action.

Keep substantive output with the worklog or in an access-controlled artifact. Record credential variable names and whether access was established when relevant. Redact secret values and keep private account details, local-only identifiers, private transcripts, and licensed data within their authorized access boundary.

## Make the next handoff usable on another host

Before pausing, switching workers or devices, or claiming completion, append a `HANDOFF` section to the worklog and publish the corresponding coordination event. Include:

1. Status (`complete`, `partial`, or `blocked`), current owner, and proposed next owner.
2. Repository, worktree or reproducible checkout instructions, remote, branch, base and HEAD, and staged, unstaged and untracked state.
3. Exact changed and relevant paths, line references for findings, and immutable commit, run or deliverable references.
4. Verification commands and observed results, including failures and skipped checks. State which work is proposed, implemented, run, verified, merged, or published.
5. External side effects, or an explicit statement that there were none.
6. Remaining issues and dependencies, access gaps, decisions, and the next concrete path or command.
7. Readback evidence. Reopen the completed handoff, compute its SHA-256, and verify that the destination is accessible to the receiving worker. Put the verified link, digest, and access requirements in the coordination record when they are safe for that record's audience. For restricted material, publish a public-safe dependency label and deliver the link and digest to the authorized worker through an access-controlled channel. Keep signed URLs, private endpoints, and sensitive paths out of public records. If an artifact is tied to a local drive, copy or attach the shareable handoff and supporting evidence to a destination the receiving worker can read.

Report `HANDOFF FILE: <absolute path or verified shared link>` in the agent's result. A local path can accompany the shared link. A worker prohibited from writing files or publishing events returns the same evidence in the final response, explains the restriction, and identifies an authorized shared destination. An authorized parent writes and verifies the allowed handoff and publishes any required event. If no authorized destination is available, record the access gap and the evidence still needed before further delegation or a completion claim.

The receiver must read the handoff, verify the recorded state, account for any discrepancy, and resume from the recorded next action. The parent reads each returned handoff before delegating onward or using the result as completion evidence. A small task can use a single entry that contains the necessary evidence.

This directive documents work and access. Existing ownership, access permissions, credential handling, data rights, and execution controls apply.
