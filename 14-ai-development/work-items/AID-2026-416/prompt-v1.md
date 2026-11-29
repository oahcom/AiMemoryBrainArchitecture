
# AID-2026-416 — Expose captured checker failures in CI logs

## Repository and task

Repository: `oahcom/AiMemoryBrainArchitecture`.

The task is to repair a silent-failure mode in the `Prompt-to-commit trace (ratchet)` job, specifically the `Generate auditable main and PR snapshots` step in `.github/workflows/gates.yml`.

The step invokes `scripts/ci/check_prompt_commit_trace.py` four times. Each invocation redirects stdout to a file under `$RUNNER_TEMP`. The step uses `set -euo pipefail`.

## Observed defect

When a checker exits non-zero, the job log may contain only the generic GitHub Actions exit-code message. The checker diagnostic is redirected into a file and is not printed to the job log. Because `set -e` stops the shell at the first non-zero command, the remaining commands do not run.

A reproduced diagnostic was:

`RATCHET NEW_FINDINGS:AID-2026-350:NO_TRACE`

followed by exit code 1.

The same failure mode applies to all four invocations:

1. Base emit to `main-baseline.stdout.json`.
2. Head emit to `pr-snapshot.stdout.json`.
3. Base summary to `main-summary.json`.
4. Head summary to `pr-summary.json`.

## Required behavior

For every checker invocation:

- Preserve the stdout artifact at the exact existing output path.
- Do not remove stdout redirection by discarding the artifact.
- If the checker exits non-zero, print its stdout and stderr to the Actions job log.
- Print the exact checker exit code.
- Exit with the same non-zero code.
- Do not continue to later checker invocations after a failure.
- Do not use `|| true`, ignore errors, or change checker policy.
- On success, preserve stdout in the artifact and continue forwarding stderr.
- Do not rewrite or interpret the checker's JSON output.

## Implementation contract

A reusable wrapper may be added. It must:

1. Accept an output-file path, a `--` separator, and a child command.
2. Capture the child's stdout and stderr.
3. Write stdout byte-for-byte to the specified output file.
4. Forward stderr when the child succeeds.
5. On non-zero exit, print both captured streams and the exit code to the job log.
6. Return the child's original non-zero exit code.

## Offline tests

Add `scripts/ci/test_run_captured.py` using only the Python standard library.

Tests must exercise:

- A failing child process: non-zero status is propagated, stdout and stderr are visible in the log, and stdout is preserved in the output file.
- A successful child process: status zero is returned, stdout is preserved in the output file without being duplicated to the log, and stderr is forwarded.

The test module must be explicitly invoked from a `run:` block in `.github/workflows/gates.yml` so `scripts/ci/check_test_reachability.py` counts it as reachable.

## Workflow scope

Change only the four checker invocations in the `Generate auditable main and PR snapshots` step and the existing regression-test invocation needed to run the new test module.

Keep all four existing output paths and all checker arguments unchanged.

Do not change `scripts/ci/check_prompt_commit_trace.py`, ratchet criteria, branch protection, required contexts, or merge-queue policy.

## Base and identity

The work-item base commit is:

`b6196c47da929d137e751671787484e489d7d23b`

The implementing AI session identifier supplied for this task is:

`6b0bd471-41f8-83ea-b6d5-dee2d9c47362`

## Delivery requirements

Provide exact replacement/create blocks for all code, workflow, and work-item files. Include an offline unittest suite and the local validation command list. Do not claim that the coordinator has applied the changes, run the tests, opened a PR, obtained independent review, or received Owner acceptance.
