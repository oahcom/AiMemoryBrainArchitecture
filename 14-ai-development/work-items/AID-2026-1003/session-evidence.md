# Session Evidence: AID-2026-1003

## Work Item

- Work item: `AID-2026-1003`
- Tracking issue: `#2184`
- Related merged pull request: `#2595`
- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base branch: `main`
- Base commit: recorded by `manifest.yaml`
- Claim reference: `refs/heads/aid-claims/AID-2026-1003`
- Claim ledger: claim registration is tracked through the `work-item-claims` governance ledger

## Machine-readable identity

```text
implementing_ai_session: 6b0ffd99-d1f4-83e9-bde1-59fe4c5805f5
session_reference_status: RECORDED
```

## Implementation Authoring Session

- Role: `implementation_authoring`
- ChatGPT session ID: `6b0ffd99-d1f4-83e9-bde1-59fe4c5805f5`
- Session reference status: `RECORDED`
- Issue reference: `#2184`
- Related pull request: `#2595`

The implementation corrections and documentation in this work item were
produced by the recorded ChatGPT implementation-authoring session. The
independent review decision identifying the three post-merge defects was
also issued by this same recorded session.

The local operator performs mechanical file placement and executes local
verification commands. The operator's file placement and command execution
are not represented as ChatGPT tool execution.

## Post-Merge Defect Corrections

This work item addresses three defects identified in the merged PR #2595
snapshot:

1. The AID-2026-1000 `session-evidence.md` retained unresolved
   `__PROMPT_SHA256__` and `__PROMPT_BLOB_SHA__` tokens. This work records
   the supplied prompt snapshot SHA-256, Git blob SHA, and byte count
   `48061`.
2. The `MINIMUM_REPETITIONS` documentation in `stability.rs` described
   collected samples as independent repetitions. This work corrects the
   terminology and clarifies that the samples do not represent independent
   process-level repetitions.
3. The NT-10 harness terminated with exit status 1 if a scenario became
   `Unsupported` during the Criterion measurement loop, while
   `CALIBRATION.md` described `Unsupported` only as a skip. This work
   explicitly distinguishes an initial `Unsupported` result, which is
   skipped before measurement, from a transition to `Unsupported` during
   measurement, which is reported and terminates the process with exit
   status 1.

The earlier review decision was `CHANGES REQUIRED`. The review and the
implementation-authoring work are attributed to the same recorded session.

## CI Identifier Width Corrections

The following CI validation changes are included:

- `scripts/ci/bind_claim_to_pull_request.py`: the AID identifier expression
  accepts three- or four-digit suffixes.
- `scripts/ci/check_repository_hygiene.py`: the work-item manifest path
  expression accepts three- or four-digit suffixes.
- `scripts/ci/test_work_item_id_width.py`: two test cases cover valid
  four-digit suffixes and invalid suffix widths.

## Delivered Files

- `benchmarks/brain-bench/benches/calibration/stability.rs`
- `benchmarks/brain-bench/benches/nt10.rs`
- `benchmarks/brain-bench/CALIBRATION.md`
- `14-ai-development/work-items/AID-2026-1000/session-evidence.md`
- `scripts/ci/bind_claim_to_pull_request.py`
- `scripts/ci/check_repository_hygiene.py`
- `scripts/ci/test_work_item_id_width.py`
- `14-ai-development/work-items/AID-2026-1003/manifest.yaml`
- `14-ai-development/work-items/AID-2026-1003/session-evidence.md`
- `14-ai-development/work-items/AID-2026-1003/prompt-v1.md`
- `14-ai-development/work-items/INDEX.md`

## Verification Evidence

The following structural corrections are recorded in this work item:

- The AID-2026-1000 session evidence prompt identifiers and byte count
  are specified using the supplied recorded values.
- The claim binding and repository hygiene expressions are specified to
  accept four-digit AID suffixes.
- Two corresponding identifier-width tests are included.

Local Rust check, Clippy, formatting, and Python unit test results have not
yet been supplied by the local operator. They are therefore not recorded
as passed verification.

No `cargo bench` command is claimed as executed for this work item. No
benchmark measurements, Criterion intervals, or calibration values are
claimed.

## Not claimed

- No calibration value or `[待实测校准]` parameter is claimed to be calibrated, approved, or promoted to a production default.
- No cross-process stability conclusion is claimed.
- No `Unsupported` scenario is claimed to have passed, been measured, or produced a successful performance result.
- No interrupted Criterion run is claimed to be a valid measurement.
- No dedicated calibration-host validation is claimed.
- No production crate or production retrieval path is claimed to have been modified.
- No `cargo bench` result or performance conclusion is claimed.
- No local check, Clippy, formatting, or Python unit test result is claimed as passed until supplied by the operator.

## Review Status

- Review required: `true`
- Review status: `PENDING`
- Reviewer identity: `NOT_ASSIGNED`
- Reviewed base SHA: not recorded
- Reviewed head SHA: not recorded
