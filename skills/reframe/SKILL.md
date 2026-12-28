---
name: reframe
description: Use when the user asks what experts call a problem, wants terminology from related fields, or invokes $reframe or /reframe to turn a rough idea into a precise technical brief.
---

# Reframe

Work from the user's original wording and the relevant files or code. If only a summary is available, ask for the missing material when it would change the interpretation. Respond in the user's language and include the standard English term when it helps them search.

## Identify the problem

If several interpretations fit, show the two or three strongest candidates. Give each a technical name and one observable sign that distinguishes it. Explain which interpretation the evidence favors. If the evidence is tied, ask the question that would settle it.

## Teach the vocabulary

Rank 8–12 terms by how much they would change a design choice, implementation, or acceptance test. Give each term a short entry covering four points.

- A one-sentence definition in plain language.
- The phrase, behavior, or code location it describes.
- A direct link to a project, paper, or system that uses it in this sense.
- A concrete instruction the user could give an agent using that term.

Open each source and check the passage in context. Drop unsupported citations. If verification is unavailable, say so. Prefer a shorter list to filler.

## Borrow from other fields

Choose 2–3 fields that deal with the same underlying constraint. For each, explain the shared mechanism, where the analogy fails, and which terms or techniques transfer to this problem.

## Rewrite the brief

Flag overlooked constraints, failure modes, or trade-offs that could change the solution. Keep open questions separate from confirmed requirements.

Finish with a standalone rewrite the user can hand to another agent. Preserve the original goal, scope, and constraints. Use only terms that make the requested behavior or success criteria more precise.

<!-- Inspired by https://github.com/cursor/plugins/blob/main/pstack/skills/reframe/SKILL.md -->
