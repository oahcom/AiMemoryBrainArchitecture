---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: "2026-12-03"
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-988/prompt-v1.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-03"
      last_verification_note: "Execution details and cargo check and clippy results are recorded, but calibration sampling remains insufficient and independent verification has not been established."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-988"
      - "NT-10"
      - "session evidence"
      - "calibration results"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-988 Session Evidence

## 1. Work item identity

- Work item: AID-2026-988
- Tracking issue: #2184
- Batch: First batch
- Scope: NT-10 concurrent stress benchmark suite and offline calibration skeleton
- Repository: oahcom/AiMemoryBrainArchitecture
- Branch: bench/aid-2026-956-nt10-calibration
- HEAD: 3bc78e4d4bb0c2218b0d409d50219bfc6cb5925b
- Base branch: main
- Base commit: e0bcb4b81984ac65174ad5a5c7a5098e1fe52535

## 2. AI session and prompt provenance

- Implementing AI session: 6b0ffd99-d1f4-83e9-bde1-59fe4c5805f5
- Platform: ChatGPT (web)
- Account: acct7
- Session reference status: RECORDED
- Prompt delivery method: local `chatgpt_send.py`
- Prompt file: `14-ai-development/work-items/AID-2026-988/prompt-v1.md`
- Prompt SHA-256: b7b60228f642b24f9a330d8836313afed4f6c5ef451b9f40581d485c2e87b82c
- Git blob SHA: ce0da54276ab07f88c4011dacd6d5322bc5dfcc5
- Prompt size: 72050 bytes
- Prompt provenance: RECORDED_SNAPSHOT
- Related issue: #2184

## Session identity declaration

implementing_ai_session: 6b0ffd99-d1f4-83e9-bde1-59fe4c5805f5
session_reference_status: RECORDED

## 3. Implementation iteration record

The implementation proceeded through four correction rounds.

### Round 1: Initial implementation

The initial version established the brain-bench package, NT-10 scenario structure, calibration module, and benchmark entry point.

The initial implementation required subsequent corrections to dependency declarations, imports, and integer ceiling division compatibility.

The earlier implementation record also identified a digest constant typo, an overly specific StorageError type match, and elapsed-time placeholders. These were implementation defects requiring correction rather than accepted benchmark behavior.

### Round 2: Dependency correction

The dependency declarations were corrected to align the benchmark package with the available workspace dependencies and offline build requirements.

Compiler diagnostic:
The exact original compiler diagnostic text for this round is not present in the preserved evidence supplied for this work item. No reconstructed compiler quotation is asserted as verbatim output.

Correction outcome:
The dependency configuration was revised. Final offline cargo check subsequently passed.

### Round 3: Import correction

The imports and error-handling references were corrected to align with the APIs actually available to the benchmark package.

Compiler diagnostic:
The exact original compiler diagnostic text for this round is not present in the preserved evidence supplied for this work item. No reconstructed compiler quotation is asserted as verbatim output.

Correction outcome:
The import and type-reference issues were addressed. Final offline cargo check subsequently passed.

### Round 4: div_ceil correction

The integer ceiling-division implementation was corrected to use a compatible implementation for the applicable Rust toolchain and integer types.

Compiler diagnostic:
The exact original compiler diagnostic text for this round is not present in the preserved evidence supplied for this work item. No reconstructed compiler quotation is asserted as verbatim output.

Correction outcome:
The ceiling-division compatibility issue was addressed. Final offline cargo check and clippy subsequently passed.

## 4. Delivered benchmark scenarios

The first NT-10 batch retains all nine required scenarios.

| ID | Scenario | Implementation status | Evidence interpretation |
|---|---|---|---|
| NT-10.1 | Concurrent Forget + Read | Implemented | Independent SQLite handles and concurrent threads |
| NT-10.2 | Concurrent Forget + Index | Implemented | SQLite FTS5 and Forget visibility gate |
| NT-10.3 | Multi-tenant scan | Implemented | Multiple tenant-scoped MemoryStore fixtures |
| NT-10.4 | Oversized Scope | Implemented | Large scope collection and MemoryStore read |
| NT-10.5 | Long read transaction + WAL growth | Unsupported | Requires production transaction/snapshot API |
| NT-10.6 | T1 online Forget latency | Implemented | MemoryStore::forget_memory |
| NT-10.7 | T2 physical cleanup latency | Unsupported | Requires physical cleanup API and receipt |
| NT-10.8 | Power-loss / crash recovery | Unsupported | Requires crash injection and interrupted-transaction fixtures |
| NT-10.9 | Idempotent retry | Implemented | Repeated Forget with identical reason digest |

Unsupported scenarios are deliberately retained through ScenarioOutcome::Unsupported with explicit reasons.

They are not counted as passing tests or successful measurements.

## 5. Final verification

### 5.1 Offline compilation

Command:

```bash
cargo check -p brain-bench --all-targets --offline
```

Result: passed.

### 5.2 Offline clippy

Command:

```bash
cargo clippy -p brain-bench --all-targets --offline -- -D warnings
```

Result: zero errors and zero warnings.

### 5.3 Initial benchmark run

The first benchmark run was executed with `--sample-size 10`.

The sample count is insufficient for calibration and does not establish any calibration conclusion or validated runtime parameter.

### 5.4 Remaining work

- Real calibration remains pending and must be run on a dedicated machine with the required sample count.
- Independent review has not been assigned.
- No calibration conclusion is asserted by this evidence record.

## 6. Session execution record

The session completed four correction rounds:

1. Initial code skeleton.
2. Dependency shape correction.
3. Import and API reality checks.
4. `div_ceil` clippy correction.

The prompt was delivered through the local `chatgpt_send.py` workflow using `14-ai-development/work-items/AID-2026-988/prompt-v1.md`.

The final recorded verification results are the successful offline `cargo check` and zero-warning, zero-error offline `cargo clippy` runs documented above. The first benchmark run used `--sample-size 10` and is not sufficient to support calibration conclusions.
