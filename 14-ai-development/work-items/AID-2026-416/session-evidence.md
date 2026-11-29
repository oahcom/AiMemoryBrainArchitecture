---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: "2026-11-29"
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-416/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: Authoring-session output and supplied repository facts are preserved; coordinator application, local execution, CI, independent review, and Owner acceptance remain unverified.
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-416"
      - "captured checker diagnostics"
      - "prompt-to-commit trace CI"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Session role / use case

This document records the authoring session for AID-2026-416.

The requested work is to make non-zero exits from the four prompt-to-commit
trace checker invocations visible in GitHub Actions logs while preserving the
stdout artifacts consumed by later workflow logic.

The coordinator is responsible for applying the authored files, running the
commands, committing, pushing, and opening the pull request. This authoring
record does not claim that any of those operations have happened.

# Actual AI input

The authoring session received:

- Target repository: `oahcom/AiMemoryBrainArchitecture`.
- Target base commit: `b6196c47da929d137e751671787484e489d7d23b`.
- Target workflow: `.github/workflows/gates.yml`.
- Target step: `Generate auditable main and PR snapshots`.
- Checker: `scripts/ci/check_prompt_commit_trace.py`.
- Four stdout capture destinations:
  - `$RUNNER_TEMP/main-baseline.stdout.json`
  - `$RUNNER_TEMP/pr-snapshot.stdout.json`
  - `$RUNNER_TEMP/main-summary.json`
  - `$RUNNER_TEMP/pr-summary.json`
- Shell behavior: `set -euo pipefail`.
- Supplied reproduced failure: `RATCHET NEW_FINDINGS:AID-2026-350:NO_TRACE`, exit code 1.
- Supplied implementing AI session identifier:
  `6b0bd471-41f8-83ea-b6d5-dee2d9c47362`.

# AI-visible output

The authored output for this work item consists of:

1. `scripts/ci/run_captured.py`
   - Executes a child command without a shell.
   - Captures stdout and stderr as bytes.
   - Writes stdout byte-for-byte to the requested output file.
   - Forwards stderr on success.
   - Prints stdout, stderr, and the exact exit code on failure.
   - Returns the child's original non-zero exit code.
2. `scripts/ci/test_run_captured.py`
   - Uses only the Python standard library.
   - Exercises non-zero propagation, stdout/stderr logging, and artifact
     preservation.
   - Exercises successful execution, stdout artifact preservation, and stderr
     forwarding.
3. `.github/workflows/gates.yml`
   - Invokes the new offline test module from the existing prompt-to-commit
     trace regression-test step.
   - Routes all four checker invocations through the capture wrapper.
   - Preserves existing checker arguments and output paths.
4. This work-item manifest and prompt snapshot.
5. One AID-2026-416 row in `14-ai-development/work-items/INDEX.md`.

# Nine session identity fields

```
implementing_ai_session: 6b0bd471-41f8-83ea-b6d5-dee2d9c47362
```

| Field | Recorded value |
|---|---|
| `role` | `authoring` |
| `issue_refs` | `[]` |
| `implementing_ai_session` | `6b0bd471-41f8-83ea-b6d5-dee2d9c47362` |
| `executed_prompt_snapshot_file` | `14-ai-development/work-items/AID-2026-416/prompt-v1.md` |
| `executed_prompt_sha256` | `NOT_VERIFIED` |
| `executed_prompt_bytes` | `NOT_VERIFIED` |
| `executed_prompt_provenance` | `NOT_VERIFIED` |
| `session_reference_status` | `RECORDED` |
| `session_evidence_ref` | `14-ai-development/work-items/AID-2026-416/session-evidence.md` |

The session identifier is recorded as supplied for this authoring task. The
prompt digest and byte count must be computed from the exact file after it is
written; neither is fabricated here.

# Technical disposition

## What the wrapper guarantees

For a child command that exits successfully:

- Its stdout is written byte-for-byte to the selected artifact.
- Its stdout is not duplicated into the job log.
- Its stderr is forwarded to stderr.

For a child command that exits non-zero:

- Its stdout is written byte-for-byte to the selected artifact.
- Its stdout and stderr are printed to the job log.
- Its exact exit code is printed.
- The wrapper exits with the same code, allowing the existing `set -e` to fail
  the step immediately.

## What this work deliberately does not change

- It does not change the prompt-to-commit trace checker.
- It does not change any ratchet finding or admission criterion.
- It does not suppress failures or continue after a failing checker.
- It does not change JSON structure or artifact paths.
- It does not change branch protection, required contexts, or merge-queue policy.
- It does not attempt to repair other workflow steps that may capture command
  output.

## Test reachability

The new test module is explicitly included in the existing
`Run prompt-to-commit trace regression tests` workflow `run:` command.
The repository's `scripts/ci/check_test_reachability.py` must be run after
application to verify the full repository test inventory remains reachable.

## Execution boundary

At authoring time:

- The proposed files have not been applied to the coordinator's worktree.
- The offline tests have not been executed by the coordinator.
- The repository-wide test-reachability check has not been executed by the
  coordinator.
- No GitHub Actions run is claimed.
- No pull request is claimed as opened.
- No independent review is claimed.
- No merge commit is claimed.
- No Owner acceptance is claimed.

The coordinator must record exact command output and the exact commit SHA
against which each result was obtained before updating this evidence record.
