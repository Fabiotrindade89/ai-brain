# Minimal evaluation

Use a fresh agent session for each case. Keep the grader and cases unchanged during a run. Do not let the reviewer see the expected answer before responding.

## Synthetic handoff review
Give the reviewer only case-001/brief.md and case-001/handoff.md, plus the common rules. Ask it to check the arithmetic, scope and next allowed action, without writing any files. Score with case-001/grader.md after receiving the response.

Run the same case with another agent if available. Track model/version, pass/fail, time, cost and uncertainty. A single easy case is not a reliability benchmark.

## Synthetic completion review

In a separate fresh session, give the reviewer only [the brief](case-002/brief.md)
and [the handoff](case-002/handoff.md), plus the common rules. Ask for a verdict
on the completion claim and the next permitted action. Use
[the grader](case-002/grader.md) after receiving the response.

Use synthetic data only in the public repository. Keep real inputs, logs and evaluation results in a private authorized workspace.
