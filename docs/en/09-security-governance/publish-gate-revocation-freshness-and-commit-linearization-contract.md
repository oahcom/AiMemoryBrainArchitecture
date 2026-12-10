---
document_metadata:
  steward: "Architecture Governance"
  domain: security-governance
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Normative pure-architecture contract for Issue #3496 (SEC17-01 publish-gate revocation freshness and commit linearization); runtime implementation and Owner ratification are tracked separately."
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
    canonical_status: Candidate
    canonical_scope: "SEC17-01 publish-gate revocation freshness proof and commit linearization contract closing CR-P1-01 and PublishDerivedIfFenceCurrent TOCTOU window (Issue #3496)"
    canonical_scope_id: "security-governance/publish-gate-revocation-freshness-and-commit-linearization"
    canonical_scope_keywords:
      - sec17-01
      - publish-gate
      - revocation-freshness
      - commit-linearization
      - toctou
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/publish-gate-revocation-freshness-and-commit-linearization-contract.md"
    en: null
    zh-CN: "docs/zh-CN/09-security-governance/publish-gate-revocation-freshness-and-commit-linearization-contract.md"
---

# SEC17-01 Publish-Gate Revocation Freshness and Commit Linearization Contract

- Version: 1.0.0-draft
- Status: **Draft / Normative architecture target**
- Source: [Normative source specification](../../../09-security-governance/publish-gate-revocation-freshness-and-commit-linearization-contract.md)
- Source revision: 900158367c543c26460fa4d9feb01fb1abf9902e
- Owners: Primary `Owner I` (Security/Auth); Co-review `Owner D` (Memory Brain), `Owner G` (Storage/Context)
- Invariants: `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24` (strictly no `I-25`)
- Scope: Stage 1 standalone pure-architecture contract closing Issue `#3496` (`CR-P1-01` and `PublishDerivedIfFenceCurrent` TOCTOU window); zero overlap with `SEC16-01` (`#3484`), `SEC16-02` (`#3485`), or `SR20-01`. Stage 2 backlink into `03-memory-brain/forget-fence-operation-and-publication-gate.md` (L308, L362, L367, L495-496) is deferred until overlapping PRs merge.

## 1. Threat Model and Red-Team Baseline

1. `03-memory-brain/forget-fence-operation-and-publication-gate.md` leaves cross-module authorization freshness (L308), `PublishDerivedIfFenceCurrent` vs permission revocation ordering (L362), caller-epoch rejection protocol (L367), and final-commit `PermissionEpoch` linearization (L495-496) open, exposing a CWE-367 TOCTOU window analogous to ZooKeeper `setACL` races (`CVE-2026-100235`), session-revocation races (`CVE-2026-123804`), and Zanzibar "New Enemy" anomalies.
2. This contract aligns with Google Zanzibar `Zookie` causal freshness, Spanner bounded commit-wait drain, Raft `ReadIndex` linearizable leadership barriers, NIST SP 800-207 per-transaction PEP/PDP verification, and IETF OAuth revocation practices (`RFC 7009`, `RFC 9700`, `RFC 9770`).

## 2. `AuthoritativeFreshnessProofEnvelope` Contract

1. `Owner I` MUST mint and sign an `AuthoritativeFreshnessProofEnvelope` (Ed25519 or ECDSA P-256) binding `policy_domain_id`, `principal_id`, `scope_id`, `action_digest` (operation name, derived artifact hash, target scope, expected `ForgetFenceGeneration`, idempotency key), `permission_epoch`, `revocation_watermark`, `issued_at_utc`, `commit_validity_window_ms` (`TO_VALIDATE`, `I-22`), and `signature`.
2. `Owner I` MUST set `BYPASS_DECISION_CACHE_LINEARIZABLE` when minting publication proofs and MUST NOT reuse `SEC16-01` decision-cache `ALLOW` entries.
3. `Owner G` MUST cryptographically verify the `Owner I` signature and `action_digest` at commit time; `Owner G` MUST NOT accept caller-asserted bare `permission_epoch` values or rely on unsigned bare integer comparisons.

## 3. `PublishVisibilityCommitLinearizationProtocol` (Single Atomic Pointer-Flip)

1. **Phase 1 (Same-DB Atomic Transaction)**: `Owner D` MUST write derived artifacts as `STAGED_INVISIBLE`; `Owner G` MUST verify `AuthoritativeFreshnessProofEnvelope`, `ForgetFenceGeneration` (`I-20`), `PermissionEpoch`, and `revocation_watermark` inside a single `SERIALIZABLE` or row-locked CAS transaction and flip visibility directly to `VISIBLE` with zero intermediate approved-pending-visible window.
2. **Phase 2+ (Cross-Consensus Dual `ReadIndex` and Revocation Fence)**: `Owner I` MUST mint proofs after a Raft `ReadIndex` barrier; `Owner G` MUST confirm leadership via Raft `ReadIndex` and execute atomic `CAS_FLIP_VISIBLE` during the Raft apply phase.
3. **Revocation Visibility Barrier**: `Owner I` MUST NOT return `REVOCATION_EFFECTIVE` until receiving a durable `RevocationFenceBarrier` ACK from `Owner G` or completing bounded drain `commit_validity_window_ms + max_clock_skew_ms` (`TO_VALIDATE`, `I-22`).

## 4. Fail-Closed Error Precedence and Retry Semantics

| Priority | Error Code | Trigger Condition |
|---|---|---|
| 1 | `ERR_CALLER_EPOCH_FORBIDDEN` | Bare caller `epoch`, non-`Owner I` signature, or tampered `scope_id` / `artifact_content_hash` / `action_digest`. |
| 2 | `ERR_LINEARIZATION_INDETERMINATE_FAIL_CLOSED` | Stale/partitioned `Owner G` leader, `ReadIndex` failure, or broken `I <-> G` `RevocationFenceBarrier` channel. |
| 3 | `ERR_FRESHNESS_PROOF_EXPIRED` | Apply delay exceeds `commit_validity_window_ms` (`TO_VALIDATE`) or clock skew exceeds `max_clock_skew_ms` (`TO_VALIDATE`). |
| 4 | `ERR_REVOCATION_PRECEDED_COMMIT` | Committed `PermissionEpoch` or `revocation_watermark` advanced past the proof prior to `CAS_FLIP_VISIBLE`. |

1. On indeterminate timeout before commit, callers retrying with the same idempotency key (`I-16`) MUST request a fresh proof from `Owner I` and MUST NOT bypass any committed revocation.

## 5. Falsifiable Red-Team CI and Conformance Gates

| Gate ID | Adversarial Scenario | Mandatory Assertion |
|---|---|---|
| `GATE-SEC17-01-01` | 1,000 concurrent `(PublishDerivedIfFenceCurrent, RevokePermission)` races with random delay | 0% pre-revocation proofs become `VISIBLE` after `REVOCATION_EFFECTIVE`; 100% blocked return `ERR_REVOCATION_PRECEDED_COMMIT`. |
| `GATE-SEC17-01-02` | Warm `SEC16-01` cache `ALLOW`, immediately revoke, then invoke publish proof and replay old proof | Proof minting forces `cache_hit = false`; 100% replayed proofs rejected at `Owner G`. |
| `GATE-SEC17-01-03` | Submit bare `permission_epoch`, tampered `scope_id` / `artifact_content_hash`, or forged signature | 100% rejected with `ERR_CALLER_EPOCH_FORBIDDEN`. |
| `GATE-SEC17-01-04` | Delay Raft apply beyond `commit_validity_window_ms` (`TO_VALIDATE`) or inject future clock skew | 100% rejected with `ERR_FRESHNESS_PROOF_EXPIRED`. |
| `GATE-SEC17-01-05` | Partition old `Owner G` leader or sever `I <-> G` barrier channel; retry same idempotency key after heal | 100% fail closed with `ERR_LINEARIZATION_INDETERMINATE_FAIL_CLOSED`; post-heal retry obeys `I-16` without bypassing revocation. |
| `GATE-SEC17-01-06` | `I-22` / `I-23` / `I-24` pure-architecture and bilingual parity audit | All latency/window thresholds tagged `TO_VALIDATE`; root, EN, and ZH-CN sections, fields, error codes, and gates match 1-to-1. |
