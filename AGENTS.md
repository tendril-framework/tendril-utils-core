# tendril-utils-core

Start with agents/context.md and agents/handoff.md. Read the sibling
`../tendril-development/AGENTS.md`, authority rules, grants and indexed
context for this assignment. No global configuration is required.
If unavailable, report the gap and defer decisions requiring shared context.
Do not scan other repositories.

Reviews are read-only. Implementers may edit this package alone within their
assignment. Propose changes to shared interfaces, cross-package architecture
or central records in the handoff. Only an explicitly authorized architecture
delegate may decide within the granted scope. The owner controls authority,
acceptance and publication. Never infer permission from repository access.

Keep imports independent of applications. Document supported inputs, outputs,
dependencies, failure modes and side effects. Preserve native shared namespaces.
Add typed implementation, consumer tests, docs and an Unreleased entry together.
Run tox and record evidence and limitations in the handoff.

## Interface history

Before changing an interface, look up its module and symbol in
[agents/interfaces.yaml](agents/interfaces.yaml). Check the cited callers and
tests within scope. An empty list means no verified caller is recorded.
Distinguish the reason for a design from a guess about its history.

When assigned to this package, update affected entries with the change.
When you find a caller of another package, give its maintainer the provider
symbol, caller revision, source location and behaviour relied on in the handoff.
Do not edit siblings or search beyond the assignment. Keep private evidence
out of public repositories and flag stale references for rechecking.
