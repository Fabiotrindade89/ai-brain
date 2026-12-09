# AI-BRAIN

*A [Trinverge Labs](https://github.com/trinverge-labs) project.*

**Shared memory and disciplined workflows for AI coding agents.**

AI-BRAIN is a local-first, model-agnostic starter template for coordinating AI agents using plain Markdown and Git. It is not a new model, hosted service, or autonomous orchestrator.

## Why
Agents often repeat work, lose context between sessions, or claim completion without evidence. AI-BRAIN provides a small shared reference for decisions, scope, task contracts, handoffs, and independent review.

## Quick start
1. Use this repository as a template. Keep the populated working copy private and local by default.
2. Fill in PROFILE.md, PRIORITIES.md, PERMISSIONS.md and DECISIONS.md. Keep project-specific information in separately authorized workspaces.
3. Start your agent in that working directory and explicitly ask it to consult the applicable instructions. AGENTS.md is the common entry point; CLAUDE.md points to it. Check your agent's actual loading behavior.
4. Copy templates/brief.md for a bounded task. Define 3–5 observable acceptance criteria.
5. Produce a handoff using templates/handoff.md; ask a different agent in a fresh session to review the result using templates/review.md.
6. Try the synthetic exercise in evals/README.md. Record failures and propose improvements before changing the rules.

No additional dependencies, API keys or paid services are required by the template itself. Running an external AI agent is subject to that provider's availability, terms and costs.

## Scope and status
Early MVP. A private precursor was exercised in a small two-agent documentary pilot, including a handoff and detection of a deliberately incorrect total. The public template is a separately authored, generic edition, not the private installation or its history. Broad model compatibility, automatic loading, technical isolation, reliability and productivity improvements have not been established for this public edition.

Markdown instructions and Git are not security boundaries. Use real least-privilege controls and do not give agents access to secrets or unrelated projects. See SECURITY.md.

## Design principles
- One canonical reference for shared decisions, not a copy of every agent's memory.
- Explicit authorization; reversible changes; evidence before declaring success.
- Independent review and reproducible evaluation.
- Keep the system small. Add infrastructure only when a measured need exists.

## Related research — Project EVE

Anthropic's Frontier Red Team, [Project EVE: Claude plays MMORPGs](https://www.anthropic.com/research/project-eve-claude-plays-mmorpgs) (6 November 2026), studied cooperation among AI agents in a virtual world. Teams coordinated roles effectively but rarely identified a teammate explicitly instructed to sabotage the mission. Limited-access Opus monitors detected only 30–40% of saboteurs when calibrated to a false-positive rate of at most 5%. The experiment does not demonstrate spontaneous malicious intent.

These observations motivate AI-BRAIN's emphasis on independent review, verifiable handoffs and recorded decisions. Agreement among agents is not proof of correctness; critical claims should be checked against observable evidence, dissent should remain visible, and technical permissions must be enforced outside Markdown instructions. Separation of duties and reliable audit trails are design considerations, not security guarantees. This external study does not evaluate or validate AI-BRAIN itself.

## Contributing
Feedback, reproducible examples and small improvements are welcome. See CONTRIBUTING.md.

MIT license applies to the original material in this repository. No third-party agent skills or proprietary project files are included.
