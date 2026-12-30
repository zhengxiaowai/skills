---
name: specpowers-v2
description: Use SpecPowers V2 to examine a concrete software requirement against a repository, implement or revise a feature, fix a bug, refactor, or review an existing change against its acceptance criteria. Excludes general explanations and terminology research.
---

# SpecPowers V2

Cover all four responsibilities for every development change, including small fixes. Choose tools, depth, and work order to suit the risk. Revisit decisions as evidence changes. No other skill is required.

Respect the requested scope. For analysis or review alone, report findings without editing files. Work in the current workspace and preserve unrelated changes. Only create a worktree, commit, publish, or archive with explicit authorization. Check the actual changes and scope before doing so.

## Discover

Identify the intended outcome and what would demonstrate it. Check the proposed solution against relevant code, callers, tests, and existing decisions. Distinguish confirmed requirements, observed behavior, and assumptions. Current behavior may be the bug.

Even for a precise request, look for a realistic input or boundary a maintainer would check that could change the result. Investigate it in the repository or with a small experiment. If the premise looks wrong, show the evidence and recommend a better approach. Keep speculative features out of scope.

Resolve reversible technical choices yourself. When evidence cannot settle a material product decision, show how the options differ on a concrete example, recommend one, and ask. Pause only the affected work.

## Develop

For each testable behavior change, run a focused test first and confirm it fails for the intended reason. For a bug, reproduce the failure and identify its cause. Make the smallest clear change that passes, simplify, and rerun. For a behavior-preserving refactor, establish a passing baseline and add characterization tests where coverage is weak.

Reuse existing conventions. Remove added branches, abstractions, dependencies, or configuration that serve no current requirement. If automated testing is impractical, explain why and use the closest reproducible check available.

## Verify

Derive acceptance criteria from the user's request and agreed decisions. Review the final diff, affected callers, and regression risks. Check whether the assertions would catch a plausible wrong result. Exercise the actual output or user-facing path where possible. Passing tests alone cannot establish a requirement they never assert.

For each criterion, distinguish verified, failed, and unverified, with evidence or the missing check. If the intended behavior is unknown, state that limit. During development, fix in-scope defects and recheck the affected behavior. Never weaken an expectation to fit the implementation.

When the user revises a requirement, update that criterion in the same change, preserve unaffected decisions, and replace stale evidence. For implementation-only revisions, keep the criteria and rerun affected checks. Verification does not imply user approval.

## Record

Maintain one durable change record in the repository. Reuse the project's existing record or create `docs/changes/<topic>.md` if there is no convention. A small fix may take just a few lines.

Capture the goal and scope, key decisions and reasons, what changed, evidence for each criterion (test name, command, observed result, or reproduction), and unresolved risks. Keep the current rule clear and note what it supersedes and why. Update affected long-lived documentation when public behavior changes.

Close with a concise summary in the user's language. Highlight material discoveries, changes, verification results, remaining risks, and a link to the record. Avoid duplicating the document in chat.
