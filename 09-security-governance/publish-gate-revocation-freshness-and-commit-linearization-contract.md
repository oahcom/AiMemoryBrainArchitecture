---
document_metadata:
  domain: "security-governance"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3496 (SEC17-01 / CR-P1-01): AuthoritativeFreshnessProofEnvelope and PublishVisibilityCommitLinearizationProtocol"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3496 (SEC17-01); runtime conformance remains OPEN/Unverified."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Candidate"
    canonical_scope: "Cryptographic revocation freshness proof envelope and atomic visibility commit linearization closing CR-P1-01 and PublishDerivedIfFenceCurrent TOCTOU"
    canonical_scope_id: "security-governance/publish-gate-revocation-freshness-linearization"
    canonical_scope_keywords:
      - "publish-gate"
      - "revocation-freshness"
      - "commit-linearization"
      - "cr-p1-01"
      - "sec17-01"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: "docs/en/09-security-governance/publish-gate-revocation-freshness-and-commit-linearization-contract.md"
    zh-CN: "docs/zh-CN/09-security-governance/publish-gate-revocation-freshness-and-commit-linearization-contract.md"
  steward: "Owner I (Primary: Security/Auth), Owner D (Memory Brain), Owner G (Storage/Context)"
---
# Publish Gate Revocation Freshness and Commit Linearization Contract (`SEC17-01` / `CR-P1-01`)

> **Status**: `Under-Review` / `Unverified` (Pure-Architecture Stage-1 Contract for Issue `#3496`; binds `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`; invariant set unchanged). Complements `03-memory-brain/forget-fence-operation-and-publication-gate.md` (Stage-2 back-links deferred for zero collision); does not repeat `SEC16-01`, `SEC16-02`, or `SR20-01`.
## 1. `AuthoritativeFreshnessProofEnvelope` (`Owner I` -> `Owner G`, `I-13`, `I-22`)
- **Fields**: `policy_domain_id`, `principal_id`, `scope_id`, `action_digest` (operation name, derived-artifact digest, normalized target scope, expected `ForgetFenceGeneration`, idempotency key), `permission_epoch`, `revocation_watermark`, `issued_at_utc`, `commit_validity_window_ms` (`[TO_VALIDATE]`), and `signature` (Ed25519 / ECDSA P-256 by `Owner I`).
- **Prohibitions**: Strictly forbids caller-reported bare `permission_epoch`, bare integer ordering without envelope validation, and `SEC16-01` cache reuse (mandates `BYPASS_DECISION_CACHE_LINEARIZABLE`).
## 2. `PublishVisibilityCommitLinearizationProtocol` (`I-16`, `I-20`)
- **Atomic Pointer-Flip**: Eliminates the "gate-approved but asynchronously visible" TOCTOU window (`CWE-367`). Phase 1: `Owner D` stages `STAGED_INVISIBLE`; `Owner G` verifies the proof, `ForgetFenceGeneration` (`I-20`), `PermissionEpoch`, and `revocation_watermark` in one `SERIALIZABLE` / row-locked CAS transaction and atomically flips to `VISIBLE`.
- **Phase 2+ (Dual `ReadIndex` + Barrier)**: `Owner I` issues the proof via Raft `ReadIndex`; `Owner G` confirms leadership via Raft `ReadIndex` and executes `CAS_FLIP_VISIBLE` in Raft apply. `Owner I` MUST NOT return `REVOCATION_EFFECTIVE` until receiving durable `RevocationFenceBarrier` ACK from `Owner G` or draining `commit_validity_window_ms + max_clock_skew_ms` (`[TO_VALIDATE]`).
- **Error Precedence**: `1) ERR_CALLER_EPOCH_FORBIDDEN > 2) ERR_LINEARIZATION_INDETERMINATE_FAIL_CLOSED > 3) ERR_FRESHNESS_PROOF_EXPIRED > 4) ERR_REVOCATION_PRECEDED_COMMIT`. Timeout retries obey `I-16` and MUST re-acquire a fresh proof from `Owner I`.
## 3. Falsifiable Acceptance Gates (`GATE-SEC17-01-01`..`06`)
- `GATE-SEC17-01-01`: Run 1,000 concurrent publish/revoke pairs with injected delays; after `REVOCATION_EFFECTIVE`, zero stale proofs become visible and blocked commits return `ERR_REVOCATION_PRECEDED_COMMIT`.
- `GATE-SEC17-01-02`: Warm decision cache with `ALLOW`, revoke, require `cache_hit = false`, and reject every old-proof replay at `Owner G`.
- `GATE-SEC17-01-03`: Reject caller-supplied epoch, modified scope/artifact digest, and non-Owner-I signatures with `ERR_CALLER_EPOCH_FORBIDDEN`.
- `GATE-SEC17-01-04`: Delay Raft apply past validity window and inject future timestamps outside approved skew; reject with `ERR_FRESHNESS_PROOF_EXPIRED`.
- `GATE-SEC17-01-05`: Isolate a retired `Owner G` leader or partition the I/G barrier channel; return `ERR_LINEARIZATION_INDETERMINATE_FAIL_CLOSED` and prove same-idempotency-key retries cannot bypass a committed revoke.
- `GATE-SEC17-01-06`: Verify all numeric thresholds are `[TO_VALIDATE]` (`I-22`) and root/EN/ZH are 1:1 (`I-23`/`I-24`).
## 4. Validation, ordering, and retry contract
### 4.1 Proof verification
`Owner G` MUST validate the signature against trusted `Owner I` keys and the canonical `action_digest` before consuming any field; the proof is single-action and single-scope. Consumers MUST NOT infer order from caller-supplied integers; freshness comes from `Owner I`'s linearizable read and signed watermark. `issued_at_utc` and `commit_validity_window_ms` use documented trusted-time/skew policy (`[TO_VALIDATE]` under `I-22`, no production defaults); invalid, expired, or out-of-skew proofs are rejected before visibility.
### 4.2 Linearization and revoke-effective semantics
In Phase 1, the atomic CAS is the sole visibility point (`STAGED_INVISIBLE` -> `VISIBLE`); preflight checks never authorize asynchronous flips. In Phase 2+, `Owner I`/`Owner G` `ReadIndex` and durable Raft apply + idempotency record decide commit outcome. A lost response after apply is indeterminate: callers MUST reconcile the same idempotency key and MUST NOT issue a new visible attempt assuming abort. `Owner I` publishes `REVOCATION_EFFECTIVE` only after durable `RevocationFenceBarrier` ACK or full `commit_validity_window_ms + max_clock_skew_ms` drain (`[TO_VALIDATE]`); otherwise both revoke completion and publish visibility fail closed.
### 4.3 Deterministic failure matrix
| Condition | Required outcome |
|---|---|
| Caller epoch, altered scope/artifact/action, or non-Owner-I signature | `ERR_CALLER_EPOCH_FORBIDDEN`; no visibility write |
| I/G `ReadIndex` quorum/leader failure, retired leader, or missing barrier ACK | `ERR_LINEARIZATION_INDETERMINATE_FAIL_CLOSED`; no visibility write or `REVOCATION_EFFECTIVE` |
| Expired proof, out-of-skew `issued_at_utc`, or apply past validity window | `ERR_FRESHNESS_PROOF_EXPIRED`; no visibility write |
| Committed revoke watermark/barrier precedes visibility linearization | `ERR_REVOCATION_PRECEDED_COMMIT`; no visibility write |
| Lost commit response or unprovable outcome | `ERR_LINEARIZATION_INDETERMINATE_FAIL_CLOSED`; reconcile same idempotency key |
| Partition, split-brain, or quorum loss | Fail closed as indeterminate; after healing re-read authority and acquire fresh proof (`I-16`) |

Overlapping conditions follow §2 precedence (`ERR_REVOCATION_PRECEDED_COMMIT` only when authoritative ordering is proven). Any timeout or leadership-change retry MUST obtain a fresh proof and revalidate `action_digest` and idempotency key under `I-16`.
## 5. Conformance gates and evidence status
`GATE-SEC17-01-01..06` are acceptance criteria, not test execution evidence; **runtime/integration/concurrency tests: `NOT RUN`**. Numeric gate values remain test targets or `[TO_VALIDATE]` (`I-22`); `I-23`/`I-24` govern bilingual conformance; `I-01..I-24` are unchanged.
## 6. External references and implementation boundary
Raft ReadIndex, Zanzibar causal freshness, Spanner commit-wait, NIST SP 800-207, and OAuth revocation guidance are design references only (no implementation, certification, or repository SLO claims). Pure architecture contract: zero crate, Rust, Python CI, or runtime code changes.
## 7. Relationship to the existing Forget Fence contract
Stage 1 adds only this canonical contract and its EN/ZH mirrors; back-links into `03-memory-brain/forget-fence-operation-and-publication-gate.md` are deferred until overlapping PR `#3461` stabilizes, without waiving follow-up traceability.
