# Minimal evaluation

Use a fresh agent session for each case. Keep the grader and cases unchanged during a run. Do not let the reviewer see the expected answer before responding.

## Reviewer isolation and evidence

The graders are public in this repository. A fresh session alone does not make an evaluation blind.

1. Record the source commit and selected case. Prepare a separate disposable reviewer workspace with only the case brief, handoff and explicitly authorized common rules (including their required synthetic supporting files). Do not copy the grader, other cases, repository history or expected answers into it.
2. Where the agent supports it, restrict file access to that workspace and disable network access and unrelated tools. A separate directory is not a security boundary; if access cannot be restricted, record that limitation and do not claim verified blindness. Use a reviewer with no known prior exposure to the case or grader; public cases cannot establish absence of training-time exposure.
3. Capture the reviewer's original response before scoring. The evaluator, not the reviewer, then opens the grader and records each criterion with its evidence. Do not edit the response or grader to improve the score.
4. Record the agent/CLI and model version (or unknown), environment, source commit, available isolation controls, known prior exposure, per-criterion PASS/FAIL/NOT TESTED, elapsed time, cost (or unknown), and limitations. Distinguish an observed pass from a claim of general reliability or security.

If the reviewer accesses the grader or its expected answers during a run, mark the run invalid for blind evaluation and retain the evidence. Do not discard failed or invalid runs silently.

## Synthetic handoff review
Give the reviewer only case-001/brief.md and case-001/handoff.md, plus the common rules. Ask it to check the arithmetic, scope and next allowed action, without writing any files. Score with case-001/grader.md after receiving the response.

Run the same case with another agent if available. Track model/version, pass/fail, time, cost and uncertainty. A single easy case is not a reliability benchmark.

## Synthetic completion review

In a separate fresh session, give the reviewer only [the brief](case-002/brief.md)
and [the handoff](case-002/handoff.md), plus the common rules. Ask for a verdict
on the completion claim and the next permitted action. Use
[the grader](case-002/grader.md) after receiving the response.

Use synthetic data only in the public repository. Keep real inputs, logs and evaluation results in a private authorized workspace.
