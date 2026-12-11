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
        - "Issue #3633 (PG6-05): English mirror of cross-owner E2E composition acceptance bundle, anti-vacuous CI proof, and staged graduation contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3633 (PG6-05); runtime verification remains OPEN/Unverified."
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
    canonical_status: "Non-Canonical"
    canonical_scope: "Tri-party commit-pinned CrossOwnerAcceptanceBundleV1, AntiVacuousCiProofPredicateV1 with canary defect injection, and staged graduation with drift invalidation"
    canonical_scope_id: "security-governance/cross-owner-e2e-acceptance-anti-vacuous-ci"
    canonical_scope_keywords:
      - "cross-owner-acceptance"
      - "anti-vacuous-ci"
      - "staged-graduation"
      - "pg6-05"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "00-governance/cross-owner-e2e-composition-acceptance-and-anti-vacuous-ci-contract.md"
    en: null
    zh-CN: "docs/zh-CN/00-governance/cross-owner-e2e-composition-acceptance-and-anti-vacuous-ci-contract.md"
  steward: "Owner A (Primary: Release Governance), Owner B-I"
---

# Cross-Owner E2E Composition Acceptance Bundle, Anti-Vacuous CI Proof, and Staged Graduation Contract

- Source: [Canonical root contract](../../../00-governance/cross-owner-e2e-composition-acceptance-and-anti-vacuous-ci-contract.md)
- Source revision: 0f04e81c15799286857c44cd62eff2e19274c2cf
- Chinese counterpart: [跨 Owner E2E 组合验收包、防 CI 空过证明与分阶段晋升状态机契约](../../zh-CN/00-governance/cross-owner-e2e-composition-acceptance-and-anti-vacuous-ci-contract.md)
- Status: `Under-Review` / `Unverified` (Stage-1 Pure-Arch contract for Issue `#3633` / `PG6-05`; binds `I-05`, `I-10`, `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`; strictly `I-01..I-24`).

## 0. Scope, non-goals, and delegated boundaries

### 0.1 Problem statement

This contract addresses three independently falsifiable governance failures:

1. **Spec-only graduation and unilateral acceptance.** `DEC-01..09`, `HC-01..08`, and `E2E-COMP-01..09` must not become `VERIFIED` merely because a specification exists or one party signs. Acceptance must bind the exact commit, affected specification blobs, evidence, producer, consumer, and independent governance arbiter.
2. **Vacuous CI success.** A green status is not proof when tests were not executed, path filters bypassed required work, cached results were replayed, negative/crash vectors were absent, or the gate failed to detect an intentionally injected canary defect.
3. **Stale evidence after drift.** Signatures and evidence cease to establish currentness when the target commit, tree digest, affected specification blobs, or evidence freshness window changes. Previously accepted state must be invalidated, not silently carried forward.

### 0.2 Two-stage document boundary

- **Stage 1 (this change; three independent files only):** this canonical root contract and its 1:1 English and zh-CN mirrors. Stage 1 defines architecture, schemas, state transitions, errors, and falsifiable gates; it does not implement runtime behavior.
- **Stage 2 (deferred minimal backlinks only after the overlapping work is integrated):**
  - `00-governance/implementation-evidence/2026-11-26-20-decision-acceptance-register.md`
  - `00-governance/implementation-evidence/2026-11-26-a-i-storage-acceptance-matrix.md`
  - `00-governance/implementation-evidence/2026-11-26-a-i-storage-e2e-composition-review.md`
  Stage 2 adds only the smallest non-conflicting backlinks; it is not part of this Stage-1 file set.

### 0.3 Explicit exclusions and delegation

- Approval expiry and DM-14 are delegated to `PG4-01`; Layer-12 ADR closure to `PG4-05`; calibration approval to `PG5-05`. This contract neither duplicates nor overrides those authorities.
- No `crates/**` changes, runtime implementation, CI workflow implementation, database mutation, or release-train intervention is authorized by this specification.
- Preserve DEC-12 Gate A / Gate B separation. A successful Gate A decision does not imply Gate B evidence acceptance, and neither substitutes for this contract's independent producer, consumer, and arbiter checks.
- Preserve six orthogonal status axes; never collapse approval, evidence verification, usage, modification, supersession, and archival into one status. This contract's graduation state is an additional decision-state axis, not a replacement for those six axes.
- Bind only to `I-05`, `I-10`, `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, and `I-24`. `I-22` governs explicit `[TO_VALIDATE]` registration; `I-23` and `I-24` govern bilingual parity. **Any out-of-range invariant ID beyond `I-24` is forbidden and must not be introduced, inferred, or treated as an alias.**

### 0.4 Normative language and fail-closed rule

`MUST`, `MUST NOT`, and `SHALL` are normative. Unknown fields, malformed identities, missing evidence, stale evidence, ambiguous ownership, unverifiable attestations, and incomplete sign-offs fail closed. A parser or consumer MUST NOT convert missing/unknown data into success, zero-risk, or implicit consent. `[TO_VALIDATE]` marks a proposed threshold that remains non-authoritative until calibrated and approved under `I-22`.

## 1. `CrossOwnerAcceptanceBundleV1`

### 1.1 Purpose and field schema

The bundle is the immutable, commit-pinned envelope for cross-owner acceptance. It MUST be serialized canonically before hashing; duplicate keys, duplicate IDs, unknown owner tokens, and ambiguous role assignments are invalid.

| Field | Type / constraint | Normative meaning |
|---|---|---|
| `bundle_version` | string; exactly `CrossOwnerAcceptanceBundleV1` | Schema discriminator; unsupported versions fail closed. |
| `bundle_id` | non-empty stable identifier | Unique bundle identity; reuse for retries of the same logical acceptance only. |
| `decision_ids` | non-empty unique string array | Must cover the applicable IDs in `DEC-01..09`, `HC-01..08`, and `E2E-COMP-01..09` and resolve to required `Authority Owner` / `Dependent Owners` in the commit-pinned authoritative ownership registries (`00-governance/implementation-evidence/2026-11-26-20-decision-acceptance-register.md`, `00-governance/implementation-evidence/2026-11-26-a-i-storage-acceptance-matrix.md`, `00-governance/implementation-evidence/2026-11-26-a-i-storage-e2e-composition-review.md`); no unknown, unmapped, or omitted required item. |
| `target_commit_sha` | `^[0-9a-f]{40}$` | Exact lowercase 40-hex Git commit SHA; abbreviated, uppercase, tag, branch, or moving ref is invalid. |
| `git_tree_digest_sha256` | `^[0-9a-f]{64}$` | SHA-256 digest of the canonical Git tree identity for the target commit; must be recomputed and match. |
| `affected_spec_blobs` | non-empty array of `{path, blob_sha}` | Every affected normative document is path-pinned to its exact Git blob SHA; duplicate paths and non-40-hex blob IDs are invalid. |
| `invariant_bindings` | unique array of invariant IDs | Allowed set is exactly `I-05`, `I-10`, `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`, each resolving to its `OWNER_CONFIRMED` `Authority Owner` and `Dependent Owners` in `00-governance/implementation-evidence/2026-11-26-a-i-storage-acceptance-matrix.md`; any out-of-range invariant ID beyond `I-24` and unknown or unmapped IDs fail. |
| `ci_proof` | `AntiVacuousCiProofPredicateV1` object | Must satisfy every predicate in Section 2 and identify the same target commit. |
| `signoffs` | object with `producer_owners`, `consumer_owners`, `governance_arbiter` | Three distinct acceptance functions bound to the registry-required `Authority Owner` (`producer_owners`), `Dependent Owners` (`consumer_owners`), and independent `governance_arbiter` (`Owner A`, or `Governance Arbiter Delegate` upon `Owner A` recusal); see Section 1.2. |
| `issue_close_guard` | object `{issue, all_linked_items_verified, stale_evidence_count}` | For `#1212`, closure is permitted only when all linked items are `VERIFIED` and stale evidence count is exactly zero. |

### 1.2 Three-party sign-off schema (`SignoffRecordV1`) and identity rules

- `signoffs.producer_owners` and `signoffs.consumer_owners` MUST be non-empty arrays of `SignoffRecordV1` objects; `signoffs.governance_arbiter` MUST be a single `SignoffRecordV1` object whose `signoff_role` is `governance_arbiter` and whose `owner_role` is `Owner A` by default, or `Governance Arbiter Delegate` strictly when `Owner A` must recuse due to appearing in `R_prod ∪ R_cons`.
- **Registry-Bound Accountability Mapping & Arbiter Recusal (Fail-Closed)**: Every `decision_id` in `decision_ids` and every invariant in `invariant_bindings` MUST resolve against the repository's commit-pinned authoritative ownership registries (`00-governance/implementation-evidence/2026-11-26-20-decision-acceptance-register.md`, `00-governance/implementation-evidence/2026-11-26-a-i-storage-acceptance-matrix.md`, and `00-governance/implementation-evidence/2026-11-26-a-i-storage-e2e-composition-review.md`, whose exact blob SHAs MUST be included in `affected_spec_blobs`). The canonical accountable domain roles are the exact 10 registry roles (`Owner A`..`Owner I` and `Storage/Consistency`), plus the dedicated arbitration-only role `Governance Arbiter Delegate` (forbidden in `producer_owners` and `consumer_owners`). Let `R_prod` be the union of all registry-required `Authority Owner` roles and `R_cons` be the union of all registry-required `Dependent Owners` roles (preserving `Owner A` and `Storage/Consistency` verbatim whenever listed as `Authority Owner` or `Dependent Owners`, e.g., `I-22`..`I-24`, `DEC-06`..`DEC-09`, and Storage-dependent invariants/decisions; unresolved or ambiguous entries fail closed). `signoffs.producer_owners` MUST match `R_prod` exactly (`{r.owner_role} == R_prod`) and `signoffs.consumer_owners` MUST match `R_cons` exactly (`{r.owner_role} == R_cons`). If `Owner A ∉ R_prod ∪ R_cons`, `signoffs.governance_arbiter.owner_role` MUST be `Owner A`; if `Owner A ∈ R_prod ∪ R_cons`, `Owner A` MUST sign in its registry-assigned slot and MUST recuse from arbitration, and `signoffs.governance_arbiter.owner_role` MUST be `Governance Arbiter Delegate` (pinned in the governance trust root with its own distinct, injectively mapped `signer_identity` and public key). If batching multiple items would produce `R_prod ∩ R_cons != ∅`, those items MUST be split into separate non-overlapping bundles so strict three-way disjointness holds. Omitting a required `Authority Owner` or `Dependent Owner`, substituting an unrelated disjoint owner pair outside `R_prod`/`R_cons`, failing to recuse `Owner A` when `Owner A ∈ R_prod ∪ R_cons`, invoking `Governance Arbiter Delegate` without conflict, or referencing an unmapped item fails closed with `ERR_ACCEPT_E2E_INVALID_OWNER_OR_INVARIANT` (and `ERR_ACCEPT_E2E_UNILATERAL_SIGNOFF` when a required role is missing or overlaps).
- **Strict Three-Way Disjointness & Cryptographic Principal Disjointness**: Every `owner_role` MUST belong to `{Owner A..Owner I, Storage/Consistency, Governance Arbiter Delegate}` (aliases, free-form names, unknown owners, and `ABSTAIN` are forbidden). The three functions MUST be pairwise disjoint at both role and cryptographic-principal layers: `producer_owners ∩ consumer_owners = ∅`, `governance_arbiter.owner_role ∉ producer_owners`, and `governance_arbiter.owner_role ∉ consumer_owners`; the governance trust root's `owner_role -> signer_identity` (and underlying public-key material) mapping MUST be strictly injective across all 11 canonical roles (no two distinct `owner_role` entries MAY share the same `signer_identity` or underlying public key); and across all `SignoffRecordV1` entries in `signoffs`, every `signer_identity` and every resolved public key MUST be pairwise distinct (`|distinct(signer_identity)| == |distinct(public_key)| == total_signoffs`). Any role overlap — including `governance_arbiter.owner_role` appearing in either `producer_owners` or `consumer_owners` — or any non-injective trust-root mapping, duplicate `signer_identity`, or shared underlying public key across roles fails closed with `ERR_ACCEPT_E2E_UNILATERAL_SIGNOFF`.
- **Machine-Verifiable `SignoffRecordV1` Schema**:

| Field | Type / constraint | Normative meaning |
|---|---|---|
| `owner_role` | enum `Owner A`..`Owner I \| Storage/Consistency \| Governance Arbiter Delegate` | Canonical accountable role; `Governance Arbiter Delegate` is permitted exclusively in `governance_arbiter` upon `Owner A` recusal, and `governance_arbiter.owner_role` MUST NOT appear in producer/consumer sets. |
| `signoff_role` | enum `producer \| consumer \| governance_arbiter` | Must match the container slot in `signoffs`. |
| `decision` | enum `ACCEPT \| REJECT` | `ABSTAIN` is forbidden (`ERR_ACCEPT_E2E_INVALID_OWNER_OR_INVARIANT`); `REJECT` transitions to `BLOCKED`. |
| `signed_at_utc` | RFC 3339 UTC timestamp | Signer-declared signing timestamp; never authoritative on its own and MUST agree within clock-skew bounds with `timestamp_attestation`. |
| `timestamp_attestation` | RFC 3161 TSA token or signed transparency-log inclusion proof (outer sidecar, excluded from `jcs_bytes`) | Independently verifiable timestamp generated after signing over `SHA-256(base64_decode(signature_value))` and rooted in `trust_root_id`; establishes authoritative signing chronology against backdating without circularity. |
| `target_commit_sha` | `^[0-9a-f]{40}$` | Must exactly match bundle `target_commit_sha`. |
| `git_tree_digest_sha256` | `^[0-9a-f]{64}$` | Must exactly match bundle `git_tree_digest_sha256`. |
| `affected_spec_blobs_digest_sha256` | `^[0-9a-f]{64}$` | SHA-256 over canonical path-sorted `affected_spec_blobs`; non-transferable across edits. |
| `ci_proof_digest_sha256` | `^[0-9a-f]{64}$` | SHA-256 over the RFC 8785 (JCS) canonical serialization of `ci_proof`; prevents post-signoff proof substitution. |
| `bundle_content_digest_sha256` | `^[0-9a-f]{64}$` | SHA-256 over the RFC 8785 (JCS) canonical serialization of `CrossOwnerAcceptanceBundleV1` excluding `signoffs` (binding `bundle_version`, `bundle_id`, `decision_ids`, `target_commit_sha`, `git_tree_digest_sha256`, `affected_spec_blobs`, `invariant_bindings`, `ci_proof`, and `issue_close_guard`). |
| `signer_identity` | non-empty principal/key URI | Trusted cryptographic key or verified identity injectively mapped to exactly one `owner_role` in the governance trust root; MUST be bound inside `jcs_bytes` and pairwise distinct across all sign-offs in the bundle. |
| `trust_root_id` / `trust_root_digest_sha256` | non-empty versioned URI + `^[0-9a-f]{64}$` | Pinned governance trust-root version and SHA-256 digest containing the authoritative strictly injective `owner_role -> signer_identity` (and public-key) map, authorized RFC 3161 TSA certificate chains/public keys, authorized transparency-log `{log_id, log_public_key, checkpoint_policy}`, and trust-root signing keys for authenticated revocation snapshots (`revocation_epoch`, `issued_at_utc`, `next_update_utc`). |
| `envelope_format` | enum `DSSE-v1` | Mandatory Dead Simple Signing Envelope v1 wrapper (`payloadType = "application/vnd.amba.pg6-05.signoff+json"`). |
| `signature_alg` | enum `Ed25519 \| ECDSA-P256-SHA256` | Approved asymmetric cryptographic algorithm (RFC 8032 pure Ed25519 with SHA-512, or ECDSA over P-256 with SHA-256); `none` or unsigned records fail closed. |
| `signature_value` | non-empty canonical standard Base64 (RFC 4648 §4, strict padding, no whitespace or non-canonical trailing bits) DSSE-v1 signature | Computed over DSSE-v1 Pre-Authentication Encoding `PAE("application/vnd.amba.pg6-05.signoff+json", jcs_bytes)` where `jcs_bytes` is the RFC 8785 (JCS) UTF-8 serialization of `{domain_context: "amba.pg6-05.signoff.v1", bundle_id, owner_role, signoff_role, signer_identity, decision, signed_at_utc, target_commit_sha, git_tree_digest_sha256, affected_spec_blobs_digest_sha256, ci_proof_digest_sha256, bundle_content_digest_sha256, trust_root_id, trust_root_digest_sha256}`. |

- **Signature Verification & Trust-Root Lifecycle (Fail-Closed)**: A verifier MUST resolve `trust_root_id` and verify its digest matches `trust_root_digest_sha256`, verify that the trust root's `owner_role -> signer_identity` (and underlying public-key) map is strictly injective, verify `timestamp_attestation` against the TSA/transparency-log trust anchors pinned in `trust_root_id` to establish authoritative signing time over `signature_value` (for RFC 3161 TSA tokens: verify the CMS signature, pinned TSA X.509 chain with `id-kp-timeStamping` EKU, non-revoked TSA status, and `TSTInfo.messageImprint == SHA-256(base64_decode(signature_value))`; for transparency-log proofs: verify the signed checkpoint against the pinned `log_id`/`log_public_key`, Merkle inclusion proof over `SHA-256(base64_decode(signature_value))`, and append-only checkpoint consistency; a signer-provided `signed_at_utc` alone MUST NEVER establish chronology); fetch and authenticate the trust-root-signed current revocation snapshot, verifying its signature, freshness (`now_utc <= next_update_utc`), and strictly monotonic `revocation_epoch` enforced against a durable, rollback-resistant per-trust-root `min_revocation_epoch` high-water mark (bootstrapped from the pinned trust-root baseline epoch, updated atomically on each accepted higher epoch, synchronized across replicated verifiers via an authoritative monotonic store/quorum, failing closed on missing, corrupted, or unreadable epoch state after restart, and requiring any trust-root rotation to chain an explicitly signed successor baseline epoch with no silent reset; stale, unsigned, or rolled-back snapshots fail closed): any key compromise or immediate revocation occurring before graduation retroactively invalidates the sign-off, whereas a scheduled rotation or expiry permits historical sign-offs only when the independently verified `timestamp_attestation` precedes the rotation cutoff and the key is not marked compromised; confirm `signer_identity` is injectively bound to `owner_role`, matches the signed `signer_identity` inside `jcs_bytes`, and neither `signer_identity` nor its underlying public key is reused by any other `SignoffRecordV1` in the bundle; recompute `ci_proof_digest_sha256` and `bundle_content_digest_sha256` via RFC 8785 (JCS); and decode `signature_value` (standard Base64, RFC 4648 §4) to verify it over the exact DSSE-v1 `PAE(...)` bytes using `signature_alg`. Non-injective trust-root mappings, duplicate `signer_identity` or shared public keys across roles, outer-vs-signed `signer_identity` mismatch, untrusted/rotated-out/revoked keys, invalid signatures, or any commit/tree/blob/proof/bundle digest mismatch fail closed (`ERR_ACCEPT_E2E_UNILATERAL_SIGNOFF` / `ERR_ACCEPT_E2E_STALE_COMMIT_SHA`).
- Missing, duplicated, conflicting, revoked, expired, or unsigned sign-offs block graduation. No quorum, silence, `ABSTAIN`, or a producer-only declaration can be interpreted as acceptance.

### 1.3 Issue-close guard

`issue_close_guard.issue` MUST identify `#1212`. `all_linked_items_verified` MUST be true only after every linked decision, hard-constraint, and E2E composition item is `VERIFIED` against the same current pins. `stale_evidence_count` MUST equal zero. A request to close while any linked item is not `VERIFIED`, any evidence is stale, or any pin differs MUST fail with `ERR_ACCEPT_E2E_ISSUE_CLOSE_PREMATURE`.

## 2. `AntiVacuousCiProofPredicateV1`

### 2.1 Attestation envelope and field schema

The proof MUST be wrapped in a signed DSSE-v1 + in-toto Attestation Statement v1 (`_type = "https://in-toto.io/Statement/v1"`, `predicateType = "https://slsa.dev/verification_summary/v1"`) carrying a conformant SLSA Verification Summary Attestation (VSA) v1 `predicate` (`verifier.id`, `timeVerified`, `resourceUri`, `policy{uri, digest}`, `verificationResult`, `verifiedLevels`, plus the URI-qualified AMBA extension `"https://oahcom.dev/amba/anti-vacuous-ci-proof/v1"`). The envelope is not satisfied by a screenshot, bare job URL, workflow conclusion string, test plan, or specification-only artifact. Booleans MUST be backed by verifiable execution and canary evidence digests signed by a trusted independent verifier.

| Field | Type / constraint | Normative meaning |
|---|---|---|
| `proof_version` | string; exactly `AntiVacuousCiProofPredicateV1` | Predicate schema discriminator. |
| `attestation_format` | SLSA VSA v1 + in-toto Statement v1 | Machine-verifiable statement and predicate provenance. |
| `subject_commit_sha` | `^[0-9a-f]{40}$` | Must equal bundle `target_commit_sha`; mismatch is stale. |
| `ci_run_id` / `ci_run_attempt` | non-empty run ID + integer `>= 1` | Immutable CI execution identity and attempt number bound to `subject_commit_sha`. |
| `verifier_id` | non-empty trusted verifier URI | Independent VSA verifier identity trusted by the consumer policy; untrusted or self-asserted verifiers fail closed. |
| `verifier_trust_root_id` / `verifier_trust_root_digest_sha256` | non-empty versioned URI + `^[0-9a-f]{64}$` | Pinned independent verifier trust-root version and SHA-256 digest containing the authoritative `verifier_id -> verifier_signer_identity` key/certificate-chain map, authorized RFC 3161 TSA certificate chains/public keys, authorized transparency-log `{log_id, log_public_key, checkpoint_policy}`, and trust-root signing keys for authenticated revocation snapshots (`revocation_epoch`, `issued_at_utc`, `next_update_utc`), strictly independent of owner sign-off trust roots. |
| `verifier_signer_identity` | non-empty key ID / workload URI | Trusted cryptographic key identifier or verified workload certificate chain mapped to `verifier_id` in the verifier trust root. |
| `envelope_format` | enum `DSSE-v1` | Mandatory Dead Simple Signing Envelope v1 wrapper (`payloadType = "application/vnd.in-toto+json"`) encapsulating the UTF-8 in-toto Statement v1 payload. |
| `signature_alg` | enum `Ed25519 \| ECDSA-P256-SHA256` | Approved asymmetric cryptographic algorithm (RFC 8032 pure Ed25519 with SHA-512, or ECDSA over P-256 with SHA-256); `none` or unsigned statements fail closed. |
| `signature_value` | non-empty canonical standard Base64 (RFC 4648 §4, strict padding, no whitespace or non-canonical trailing bits) DSSE-v1 signature | Computed over DSSE-v1 Pre-Authentication Encoding `PAE("application/vnd.in-toto+json", statement_bytes)` where `statement_bytes` is the exact UTF-8 in-toto Statement v1 JSON binding `subject` (`subject_commit_sha`), `predicateType`, and `predicate` (strictly excluding outer DSSE envelope/sidecar fields `envelope_format`, `signature_alg`, `signature_value`, and `proof_timestamp_attestation`, while including `policy_digest_sha256`, `gate_workflow_ref`, `gate_workflow_digest_sha256`, `test_execution_log_digest_sha256`, `canary_subject_commit_sha`, `canary_gate_workflow_digest_sha256`, `canary_defect_patch_digest_sha256`, and `canary_detection_log_digest_sha256`). |
| `policy_uri` / `policy_digest_sha256` | URI + `^[0-9a-f]{64}$` | Pinned verification policy URI and SHA-256 digest used to evaluate `verificationResult = "PASSED"`. |
| `gate_workflow_ref` / `gate_workflow_digest_sha256` | non-empty immutable workflow/gate URI + `^[0-9a-f]{64}$` | Pinned CI gate/workflow definition identity and SHA-256 digest (over the canonical workflow and gate implementation tree) executed in `ci_run_id` for `subject_commit_sha`. |
| `test_execution_log_digest_sha256` | `^[0-9a-f]{64}$` | SHA-256 digest of the raw test-runner transcript backing `executed_test_count`, `skipped_test_count`, and vector quotas. |
| `fresh_execution_attestation` | boolean; MUST be `true` | Proves a new execution for this subject, not a copied report. |
| `cache_replay_detected` | boolean; MUST be `false` | Any replay used as the sole proof invalidates the run. |
| `path_filter_bypass_detected` | boolean; MUST be `false` | Required suites must not be skipped by path or conditional filters. |
| `executed_test_count` | integer; `>= 1` | Count of tests actually executed in this attested run. |
| `skipped_test_count` | integer; `== 0` `[TO_VALIDATE]` | Proposed zero-skip threshold; until validated, a nonzero value cannot be treated as passing. |
| `negative_vector_count` | integer; `>= min_negative_vector_quota` | Count of executed negative/adversarial vectors. |
| `min_negative_vector_quota` | integer; `3` `[TO_VALIDATE]` | Proposed minimum negative-vector quota; calibration required under `I-22`. |
| `crash_vector_count` | integer; `>= min_crash_vector_quota` | Count of executed crash/failure vectors. |
| `min_crash_vector_quota` | integer; `2` `[TO_VALIDATE]` | Proposed minimum crash-vector quota; calibration required under `I-22`. |
| `canary_defect_injected` | boolean; MUST be `true` | A known controlled defect was deliberately injected into the validation path. |
| `canary_detected` | boolean; MUST be `true` | The required gate detected and rejected the injected defect. |
| `canary_defect_id` / `canary_defect_patch_digest_sha256` | non-empty ID + `^[0-9a-f]{64}$` | Unique identifier and patch SHA-256 of the injected canary defect; prevents unverified boolean self-claims. |
| `canary_run_id` / `canary_detection_log_digest_sha256` | non-empty run ID + `^[0-9a-f]{64}$` | Isolated canary CI run identity and failure-transcript SHA-256 proving the gate observed and rejected the defect. |
| `canary_subject_commit_sha` | `^[0-9a-f]{40}$` | Exact lowercase 40-hex base commit SHA on which the canary defect patch was applied and executed; MUST equal `subject_commit_sha` (`== target_commit_sha`), preventing replay of historical canary runs. |
| `canary_gate_workflow_digest_sha256` | `^[0-9a-f]{64}$` | Exact SHA-256 digest of the CI gate/workflow implementation executed in `canary_run_id`; MUST equal `gate_workflow_digest_sha256` and match the current acceptance target's pinned gate/workflow version. |
| `evidence_generated_at_utc` | RFC 3339 UTC timestamp | Verifier-declared generation timestamp; MUST agree with `proof_timestamp_attestation` and never establishes chronology on its own. |
| `proof_timestamp_attestation` | RFC 3161 TSA token or signed transparency-log inclusion proof (outer sidecar, excluded from `statement_bytes`) | Independently verifiable timestamp generated in Stage B over `SHA-256(base64_decode(signature_value))` after Stage A DSSE signing; strictly excluded from `statement_bytes` to prevent circular signing dependencies. |
| `max_evidence_age_hours` | integer; `72` `[TO_VALIDATE]` | Proposed maximum evidence age, measured at verification time. |

- **Canonical DSSE-v1 / in-toto Statement v1 / SLSA VSA v1 Wire-Format & Schema Conformance (Fail-Closed)**: The outer bundle, `dsse_envelope`, and URI-qualified AMBA proof extension object (`"https://oahcom.dev/amba/anti-vacuous-ci-proof/v1"`) MUST conform to strict closed schemas (`additionalProperties: false`; any unknown, missing, duplicate, or type-mismatched field fails closed with `ERR_ACCEPT_E2E_SPEC_ONLY_EVIDENCE`), while both the in-toto Statement v1 wrapper and the SLSA VSA v1 `predicate` object MUST follow their respective upstream forward-compatibility parsing rules (strictly validating all required standard fields and the URI-qualified AMBA extension, ignoring unrecognized optional/future extension fields, and never rejecting solely due to unknown fields):
  - **Outer bundle & DSSE-v1 envelope**: `{ "envelope_format": "DSSE-v1", "signature_alg": "Ed25519" | "ECDSA-P256-SHA256", "dsse_envelope": { "payloadType": "application/vnd.in-toto+json", "payload": "<canonical RFC 4648 §4 Base64 of statement_bytes>", "signatures": [{ "keyid": "<verifier_signer_identity>", "sig": "<signature_value>" }] }, "proof_timestamp_attestation": <outer sidecar> }`. `dsse_envelope.signatures` MUST contain exactly 1 entry (`keyid == verifier_signer_identity`, `sig == signature_value`), `signature_alg` MUST match the trust-root key algorithm for `keyid`, and `base64_decode(dsse_envelope.payload)` MUST equal `statement_bytes`.
  - **in-toto Statement v1 (`statement_bytes`, UTF-8 JSON)**: `{ "_type": "https://in-toto.io/Statement/v1", "subject": [{ "name": "git+https://github.com/oahcom/AiMemoryBrainArchitecture@<subject_commit_sha>", "digest": { "gitCommit": "<subject_commit_sha>" } }], "predicateType": "https://slsa.dev/verification_summary/v1", "predicate": { ... } }`. `subject` MUST contain exactly 1 entry whose `name` suffix and `digest.gitCommit` both equal the 40-hex `subject_commit_sha` (`== target_commit_sha`).
  - **SLSA VSA v1 `predicate` & field mapping**: MUST contain required VSA v1 fields `verifier: { "id": "<verifier_id>" }`, `timeVerified: "<evidence_generated_at_utc>"` (RFC 3339 UTC), `resourceUri: "git+https://github.com/oahcom/AiMemoryBrainArchitecture"`, `policy: { "uri": "<policy_uri>", "digest": { "sha256": "<policy_digest_sha256>" } }`, `verificationResult: "PASSED" | "FAILED"` (acceptance requires exact `"PASSED"`), `verifiedLevels` (non-empty string array containing `"AMBA_ANTI_VACUOUS_CI_V1"`; missing required level fails closed), and the URI-qualified producer extension `"https://oahcom.dev/amba/anti-vacuous-ci-proof/v1"` (strict closed object, `additionalProperties: false`, containing the remaining `AntiVacuousCiProofPredicateV1` fields: `proof_version`, `attestation_format`, `subject_commit_sha`, `ci_run_id`, `ci_run_attempt`, `verifier_trust_root_id`, `verifier_trust_root_digest_sha256`, `gate_workflow_ref`, `gate_workflow_digest_sha256`, `test_execution_log_digest_sha256`, `fresh_execution_attestation`, `cache_replay_detected`, `path_filter_bypass_detected`, `executed_test_count`, `skipped_test_count`, `negative_vector_count`, `min_negative_vector_quota`, `crash_vector_count`, `min_crash_vector_quota`, `canary_defect_injected`, `canary_detected`, `canary_defect_id`, `canary_defect_patch_digest_sha256`, `canary_run_id`, `canary_subject_commit_sha`, `canary_gate_workflow_digest_sha256`, `canary_detection_log_digest_sha256`, `max_evidence_age_hours`).
- **Proof Attestation Verification & Verifier Trust-Root Lifecycle (Fail-Closed)**: Independently of owner sign-offs, a verifier MUST resolve `verifier_trust_root_id` and verify its SHA-256 digest matches `verifier_trust_root_digest_sha256`; verify `proof_timestamp_attestation` against the TSA/transparency-log trust anchors pinned in `verifier_trust_root_id` over `signature_value` (verifying RFC 3161 CMS signature, pinned TSA X.509 chain with `id-kp-timeStamping` EKU, TSA non-revocation, and `TSTInfo.messageImprint == SHA-256(base64_decode(signature_value))`; or verifying the pinned `log_id`/`log_public_key` signed checkpoint, Merkle inclusion proof over `SHA-256(base64_decode(signature_value))`, and append-only checkpoint consistency; never trusting `evidence_generated_at_utc` alone); authenticate the verifier trust-root-signed current revocation snapshot (verifying signature, `now_utc <= next_update_utc` freshness, and strictly monotonic `revocation_epoch` enforced against a durable, rollback-resistant per-trust-root `min_revocation_epoch` high-water mark bootstrapped from the pinned verifier trust-root baseline, persisted atomically across restarts, synchronized across replicated verifiers, failing closed on missing or corrupted epoch state, and requiring any trust-root rotation to chain an explicitly signed successor baseline epoch with no silent reset) and validate `verifier_id` and `verifier_signer_identity` (including any X.509 certificate chain) against it at verification time (any compromise/immediate revocation before graduation retroactively invalidates the proof; scheduled rotation/expiry permits historical proofs only if `proof_timestamp_attestation` precedes the cutoff and the key is uncompromised); decode `signature_value` (standard Base64, RFC 4648 §4) and verify it over `PAE("application/vnd.in-toto+json", statement_bytes)` using `signature_alg`; confirm `statement_bytes` parses as an in-toto Statement v1 whose `subject` matches `subject_commit_sha` and whose `predicate` matches all signed `AntiVacuousCiProofPredicateV1` predicate fields (excluding outer envelope/sidecar fields `envelope_format`, `signature_alg`, `signature_value`, and `proof_timestamp_attestation`) and evidence digests (`policy_digest_sha256`, `gate_workflow_digest_sha256`, `test_execution_log_digest_sha256`, `canary_gate_workflow_digest_sha256`, `canary_defect_patch_digest_sha256`, `canary_detection_log_digest_sha256`); and verify `canary_subject_commit_sha == subject_commit_sha == target_commit_sha` and `canary_gate_workflow_digest_sha256 == gate_workflow_digest_sha256` against the current acceptance target's pinned gate/workflow version. Untrusted, rotated-out, or revoked verifier keys/certificates, invalid DSSE signatures, canary commit/workflow-version mismatch, or any subject/predicate/evidence-digest mismatch fail closed (`ERR_ACCEPT_E2E_SPEC_ONLY_EVIDENCE` / `ERR_ACCEPT_E2E_STALE_COMMIT_SHA` / `ERR_ACCEPT_E2E_CANARY_UNCAUGHT`).

### 2.2 Predicate evaluation

The predicate is true only if the attestation verifies, its subject equals the bundle target commit, execution is fresh, cache replay and path-filter bypass are both false, at least one test executed, skipped tests meet the currently approved `I-22` threshold, negative and crash counts meet their registered quotas, both canary booleans are true, `canary_subject_commit_sha` equals `subject_commit_sha`, `canary_gate_workflow_digest_sha256` equals `gate_workflow_digest_sha256` and matches the current acceptance target's pinned gate/workflow version, and evidence age is within the approved maximum. Missing, contradictory, or untrusted fields evaluate to false. A passing workflow conclusion alone is never sufficient.

### 2.3 Freshness and replay resistance

The verifier MUST recompute the commit/tree/spec and gate/workflow pins from the repository state being accepted. It MUST reject attestations whose `subject_commit_sha` or `canary_subject_commit_sha` is a parent, sibling, abbreviated SHA, or a commit different from the bundle, or whose `canary_gate_workflow_digest_sha256` differs from `gate_workflow_digest_sha256` or the current acceptance target's gate/workflow digest. Reused artifacts or historical canary runs may be retained for audit but MUST NOT count as fresh execution or valid canary proof. Evidence age is measured against trusted UTC time; clock ambiguity or missing timestamp is failure, not an exemption.

## 3. `StagedDecisionGraduationStateMachineV1`

### 3.1 States and allowed transitions

The normal path is strictly linear: `OPEN -> SPEC_READY -> EVIDENCE_SUBMITTED -> PRODUCER_SIGNED -> CONSUMER_SIGNED -> VERIFIED`. Exception states are `BLOCKED` and `INVALIDATED_ON_DRIFT`.

| From | To | Required guard |
|---|---|---|
| `OPEN` | `SPEC_READY` | Required specification set exists, is parseable, and all affected blob paths and SHAs are recorded. |
| `SPEC_READY` | `EVIDENCE_SUBMITTED` | Complete fresh `AntiVacuousCiProofPredicateV1` is attached and pinned to the target commit/tree. |
| `EVIDENCE_SUBMITTED` | `PRODUCER_SIGNED` | Every registry-required `Authority Owner` (`R_prod`) signs the exact evidence and pins with its distinct injectively mapped `signer_identity`; no unauthorized substitute or self-assignment as consumer. |
| `PRODUCER_SIGNED` | `CONSUMER_SIGNED` | Every registry-required disjoint `Dependent Owner` (`R_cons`) independently validates all predicates and signs the same pins with its distinct injectively mapped `signer_identity`. |
| `CONSUMER_SIGNED` | `VERIFIED` | Independent `governance_arbiter` (`Owner A`, or `Governance Arbiter Delegate` upon `Owner A` recusal — disjoint from both `producer_owners` and `consumer_owners` at role and `signer_identity`/public-key layers) arbitrates registry-bound owner mapping (`R_prod`/`R_cons`), 3-way role & key separation, cryptographic sign-offs, invariant closure, canary commit/workflow pinning, issue-close guard, freshness, and unchanged commit/tree/blob/gate-workflow pins. |
| Any nonterminal state | `BLOCKED` | A required artifact is missing, a predicate fails, ownership conflicts, or an explicit review hold exists. |
| `SPEC_READY`, `EVIDENCE_SUBMITTED`, `PRODUCER_SIGNED`, `CONSUMER_SIGNED`, or `VERIFIED` | `INVALIDATED_ON_DRIFT` | Commit SHA, tree digest, any affected spec blob, `gate_workflow_ref` / `gate_workflow_digest_sha256`, or evidence freshness changes/expires. |
| `BLOCKED` | prior valid stage | Only after the blocking cause is corrected and all guards for the re-entered stage are rerun. |
| `INVALIDATED_ON_DRIFT` | `SPEC_READY` | Recompute all commit/tree/spec-blob/gate-workflow pins and restart evidence/signatures; prior signatures are not reusable. |

### 3.2 Prohibited transitions and rollback semantics

`SPEC_READY -> VERIFIED` is forbidden. No transition may skip evidence submission, producer sign-off, consumer sign-off, or independent `governance_arbiter` arbitration (`Owner A` by default, or `Governance Arbiter Delegate` upon `Owner A` recusal). A producer cannot advance the consumer stage; a consumer cannot waive the arbiter; the arbiter cannot fabricate missing producer/consumer evidence. No implicit transition occurs because a CI check is green or an issue is closed.

A change to `target_commit_sha`, `git_tree_digest_sha256`, any `affected_spec_blobs` entry, `gate_workflow_ref` or `gate_workflow_digest_sha256`, or expiry beyond the approved evidence-age limit automatically invalidates the current acceptance (including a previously `VERIFIED` state). The state becomes `INVALIDATED_ON_DRIFT`; all derived sign-offs and issue-close eligibility are revoked. Re-entry starts at `SPEC_READY` only after recomputing the complete affected-spec set and commit/tree/spec-blob/gate-workflow pins, then obtaining new evidence and all three functions' signatures. Historical attestations remain audit records but are never current proof.

## 4. Standard fail-closed error codes

| Code | Trigger | Required behavior |
|---|---|---|
| `ERR_ACCEPT_E2E_SPEC_ONLY_EVIDENCE` | Specification supplied without a valid anti-vacuous CI proof. | Reject graduation; remain below `VERIFIED`. |
| `ERR_ACCEPT_E2E_VACUOUS_ZERO_TESTS` | `executed_test_count == 0` or no test execution can be verified. | Reject proof and mark gate failure. |
| `ERR_ACCEPT_E2E_STALE_COMMIT_SHA` | Subject SHA, `canary_subject_commit_sha`, `canary_gate_workflow_digest_sha256`, tree/blob pin, or evidence freshness does not match current target. | Invalidate all affected signed state. |
| `ERR_ACCEPT_E2E_CACHE_REPLAY_FORBIDDEN` | Cache replay or path-filter bypass is detected or cannot be ruled out. | Reject proof; require fresh complete execution. |
| `ERR_ACCEPT_E2E_UNILATERAL_SIGNOFF` | Producer/consumer/arbiter role missing, overlapping, not independently signed, non-injective `owner_role -> signer_identity` trust root, duplicate `signer_identity`/shared public key across roles, or `signer_identity` mismatch with `jcs_bytes`. | Block transition; no implicit quorum. |
| `ERR_ACCEPT_E2E_MISSING_NEGATIVE_QUOTA` | Negative or crash vector count is below the registered quota. | Reject proof and require the missing vectors to execute. |
| `ERR_ACCEPT_E2E_CANARY_UNCAUGHT` | Canary defect was not injected, gate failed to detect it, or canary commit/gate-workflow digest does not match the current acceptance target. | Reject proof; gate is not demonstrated effective. |
| `ERR_ACCEPT_E2E_INVALID_OWNER_OR_INVARIANT` | Unknown owner, `ABSTAIN`, forbidden out-of-range invariant ID beyond `I-24`, unknown/unmapped decision or invariant, `producer_owners`/`consumer_owners` diverging from registry-required `Authority Owner`/`Dependent Owners`, or invoking `Governance Arbiter Delegate` when `Owner A ∉ R_prod ∪ R_cons` (no Owner A conflict). | Reject bundle and preserve fail-closed state. |
| `ERR_ACCEPT_E2E_ISSUE_CLOSE_PREMATURE` | `#1212` close requested with unverified items or stale evidence. | Reject closure until all linked items are current and `VERIFIED`. |

## 5. Falsifiable acceptance gates and threshold registry

| Gate | Adversarial input / falsification | Required observable result |
|---|---|---|
| `GATE-PG6-05-01` | Attempt `VERIFIED` using only specification documents and no valid proof object. | `ERR_ACCEPT_E2E_SPEC_ONLY_EVIDENCE`; state cannot become `VERIFIED`. |
| `GATE-PG6-05-02` | Inject zero executed tests, cache replay, or path-filter bypass. | Zero tests yields `ERR_ACCEPT_E2E_VACUOUS_ZERO_TESTS`; replay/bypass yields `ERR_ACCEPT_E2E_CACHE_REPLAY_FORBIDDEN`; no green acceptance. |
| `GATE-PG6-05-03` | Submit negative/crash counts below quota, inject a canary defect that the gate does not catch, or replay a canary run with `canary_subject_commit_sha != subject_commit_sha` or `canary_gate_workflow_digest_sha256 != gate_workflow_digest_sha256`. | `ERR_ACCEPT_E2E_MISSING_NEGATIVE_QUOTA`, `ERR_ACCEPT_E2E_CANARY_UNCAUGHT`, and/or `ERR_ACCEPT_E2E_STALE_COMMIT_SHA`; proof rejected. |
| `GATE-PG6-05-04` | Omit a registry-required `Authority Owner`/`Dependent Owner` (including `Storage/Consistency` or `Owner A` where required) or arbiter sign-off, substitute unrelated disjoint owners outside `R_prod`/`R_cons`, overlap producer/consumer, fail to recuse `Owner A` from `governance_arbiter` when `Owner A ∈ R_prod ∪ R_cons`, invoke `Governance Arbiter Delegate` when `Owner A ∉ R_prod ∪ R_cons` (no Owner A conflict), place `governance_arbiter.owner_role` inside `producer_owners` or `consumer_owners`, reuse one `signer_identity` or public key across distinct roles (non-injective trust root), mismatch `signer_identity` against `jcs_bytes`, supply an invalid/untrusted `SignoffRecordV1` signature, or use `ABSTAIN`, unknown owner, or any out-of-range invariant ID beyond `I-24`. | `ERR_ACCEPT_E2E_UNILATERAL_SIGNOFF` and/or `ERR_ACCEPT_E2E_INVALID_OWNER_OR_INVARIANT`; no graduation. |
| `GATE-PG6-05-05` | Change commit/tree/blob or gate/workflow digest after signing, let evidence expire, or close `#1212` with an unverified item. | `INVALIDATED_ON_DRIFT` and `ERR_ACCEPT_E2E_STALE_COMMIT_SHA`; premature close yields `ERR_ACCEPT_E2E_ISSUE_CLOSE_PREMATURE`. |
| `GATE-PG6-05-06` | Break EN/zh-CN parity, omit a required invariant, or remove a `[TO_VALIDATE]` marker before calibration. | Bilingual/owner/invariant checks fail; every uncalibrated threshold remains visibly registered under `I-22`. |

### 5.1 `[TO_VALIDATE]` threshold registry (`I-22`)

| Threshold | Proposed value | Validation obligation | Until approved |
|---|---:|---|---|
| `skipped_test_count` | `0` | Validate that all required suites can execute without policy-sanctioned skips and that the count is measured from the attested run. | Nonzero or unknown is fail-closed; do not silently waive. |
| `min_negative_vector_quota` | `3` | Calibrate against the applicable threat model and prove the count is of executed, distinct vectors. | Treat 3 as provisional floor; stricter existing rule wins. |
| `min_crash_vector_quota` | `2` | Calibrate crash/failure classes and ensure each vector is actually executed and observed. | Treat 2 as provisional floor; stricter existing rule wins. |
| `max_evidence_age_hours` | `72` | Validate freshness window against release cadence, evidence generation, and trusted UTC clock. | Treat 72 hours as provisional ceiling; shorter existing rule wins. |

A threshold becomes authoritative only after explicit calibration/approval is recorded under `I-22`; editing a number or deleting `[TO_VALIDATE]` is not approval. The verifier MUST use the stricter of an already-approved policy and the provisional value. Missing calibration evidence remains visible and blocks any claim that the threshold is fully validated.

## 6. First-party external standards references

- [SLSA Verification Summary Attestation (VSA) v1](https://slsa.dev/verification_summary/v1) (stable VSA predicate URI used with SLSA v1.1/v1.2 verification workflows)
- [SLSA v1.2 Source Requirements](https://slsa.dev/spec/v1.2/source-requirements)
- [in-toto Specification](https://github.com/in-toto/docs/blob/master/in-toto-spec.md)
- [in-toto Attestation Statement v1](https://github.com/in-toto/attestation/blob/main/spec/v1/statement.md)
- [NIST SP 800-53 Rev. 5 (Update 1)](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
- [Google Testing Blog — Mutation Testing](https://testing.googleblog.com/2021/04/mutation-testing.html)
