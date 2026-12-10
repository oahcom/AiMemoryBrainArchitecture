---
language: en
source_revision: 02728aa402d5c189494c320c181c14acd7ef9e44
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Owner I (Primary, Security/Auth/Isolation); Owner B/D/F (Cross-Domain Co-Review)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2027-467/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Stage 1 candidate architecture contract for Issue #3770 (SEC20-03); Owner adjudication and runtime verification pending."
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
    canonical_scope: "scope-dag-ancestor-deny-ceiling-and-ttl-ratification-contract"
    canonical_scope_id: "security-governance/scope-dag-ancestor-deny-ceiling-and-ttl-ratification-contract"
    canonical_scope_keywords:
      - "sec20-03"
      - "scope-dag"
      - "ancestor-deny"
      - "ttl-ratification"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    en: "docs/en/09-security-governance/scope-dag-ancestor-deny-ceiling-and-ttl-ratification-contract.md"
    zh-CN: "docs/zh-CN/09-security-governance/scope-dag-ancestor-deny-ceiling-and-ttl-ratification-contract.md"
---

# Scope DAG Exhaustive Ancestor-Deny Ceiling, Pre-Emission Filter, and Joint D/I TTL Ratification Contract

- Owner: Owner I (Primary, Security/Auth/Isolation); Owner B/D/F (Cross-Domain Co-Review)
- Status: **CANDIDATE (Stage 1 Architecture Contract)** — Tracks Issue `#3770` (`SEC20-03`); invariants `I-13`, `I-20`, `I-22`, `I-23`, `I-24`.
- Baseline anchors: `09-security-governance/scope-and-revocation-policy.md`, `09-security-governance/forget-anti-rollback-recovery-addendum.md`, `09-security-governance/principal-actor-and-authorization-contract.md`.

## 1. Scope, Non-Overlap Boundary, and Baseline Anchors

This Stage 1 pure-architecture contract closes the `SEC20-03` normative gaps for Issue `#3770` on baseline `origin/release/2026-12-11 @ 88ec0983d` (originating from `origin/release/2026-12-10 @ acf223d17`, including `3f63f546a` / `#3463`; invariants `I-13`, `I-20`, `I-22`, `I-23`, `I-24`). It strictly preserves the 24 canonical invariants (`I-01`–`I-24`, zero `I-25`) and does not modify runtime code (`rust-impl-out-of-scope`) or contested upstream files touched by concurrent open PRs (Stage 2 backlinks to `scope-and-revocation-policy.md` and `forget-anti-rollback-recovery-addendum.md` are deferred until concurrent open PRs settle).

- **Non-overlap boundary**: Does not duplicate SEC12-02 (Global Forget derived inventory & `GlobalCompletionEnvelope_v2`). Focuses exclusively on exhaustive Scope DAG ancestor-deny closure evaluation, pre-emission/pre-ranking graph authorization filtering without existence or timing side-channels, and formal cryptographically authenticated D/I joint ratification of the tombstone vs backup TTL anti-resurrection inequality.

### 1.1 Exact Baseline Gap Anchors

- `09-security-governance/scope-and-revocation-policy.md` (L90–96): establishes §2.1 pre-emission filter (including non-inference via counts, ranking effects, error details, and timing side channels) and §2.2 `DAG-TT-07` ancestor `Deny` ceiling (`SCOPE_DENIED` across single-path and multi-parent diamond DAGs), but lacks full evaluation algorithm semantics, cycle/depth error codes, and concrete anti-existence/timing side-channel contracts.
- `09-security-governance/forget-anti-rollback-recovery-addendum.md` (L158–175): `tombstone_retention_ttl > max_backup_retention_ttl` remains `Pending Joint D/I Ratification`, lacking a cryptographically verifiable dual-signature ratification receipt schema and recovery-time violation blocking semantics.
- `09-security-governance/principal-actor-and-authorization-contract.md` (`#security-trust-chain-verification-contract` and `#canonical-signed-payload-and-signature-envelope`): defines the normative Phase 1 seven-element security trust-chain verification matrix (Elements 1–7, including Anti-Replay Protection) and the RFC 8785 JCS canonical signed-payload/signature-envelope contract (`protected`, `payload`, `signature`) that D/I ratification envelopes MUST satisfy in full.

## 2. Production Failure Modes Prevented

1. **FM-01 (Diamond DAG short-circuit on `Allow`)**: Evaluator returns `Allow` as soon as one parent path permits access, bypassing an explicit `Deny` on another ancestor path (violates `DAG-TT-07`/`I-13`).
2. **FM-02 (Cycle or unbounded DAG traversal DoS)**: Cyclic scope inheritance causes infinite recursion or unbounded stack/CPU exhaustion without fail-closed termination.
3. **FM-03 (Post-ranking filtering, `filtered_count`, or timing side-channel)**: Unauthorized nodes influence ranking scores or leak existence via `filtered_count`, distinct error codes, or observable evaluation timing divergence (violates `I-13` and `scope-and-revocation-policy.md` §2.1).
4. **FM-04 (Backup restore resurrecting expired tombstones or unauthenticated/replayed TTL ratification)**: Restoring a backup older than `tombstone_retention_ttl`, or accepting unsigned, non-canonical, replayed, or unverified D/I ratification envelopes, resurrects forgotten data (violates `I-20`).

## 3. Normative Field-Level Contracts

### 3.1 `ScopeDagAncestorDenyEvaluatorContractV1`

Evaluation MUST enforce `EXHAUSTIVE_ANCESTOR_CLOSURE` and `short_circuit_on_allow: false`: even if one ancestor path in a diamond or multi-parent DAG returns `Allow`, all ancestor closures MUST be traversed, and any ancestor `Deny` MUST yield global `Deny` (aligned with AWS SCP / Cedar forbid-overrides).

Three-color cycle detection (`WHITE`/`GRAY`/`BLACK`) and bounded traversal MUST be enforced (`max_dag_depth [TO_VALIDATE]`, `max_ancestor_nodes [TO_VALIDATE]` per `I-22`); any cycle or bound exceedance MUST fail closed with `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED`.

| Field | Type / Value | Normative Requirement |
| --- | --- | --- |
| `evaluation_mode` | `EXHAUSTIVE_ANCESTOR_CLOSURE` | Fixed; evaluator MUST traverse the complete ancestor closure of `target_scope_id`. |
| `short_circuit_on_allow` | `false` | Fixed; evaluator MUST NOT terminate early upon encountering an `Allow` path. |
| `cycle_detection` | `THREE_COLOR_DFS` (`WHITE`/`GRAY`/`BLACK`) | Encountering a `GRAY` ancestor edge MUST immediately abort with `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED`. |
| `max_dag_depth` | `u32 [TO_VALIDATE]` | Depth strictly exceeding bound MUST fail closed with `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED`. |
| `max_ancestor_nodes` | `u32 [TO_VALIDATE]` | Visited ancestor count strictly exceeding bound MUST fail closed with `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED`. |
| `internal_reason_code` | `ERR_SEC20_03_ANCESTOR_DENY_OVERRIDES` / `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED` | Internal audit reason only; direct point operations map ancestor deny to `SCOPE_DENIED` (`DAG-TT-07`), while graph pre-emission suppresses it under §3.2. |

### 3.2 `PreEmissionGraphAuthFilterContractV1`

Filtering MUST enforce `PRE_EXPANSION_AND_PRE_RANKING`: scope filtering MUST execute prior to graph adjacency expansion, scoring/ranking, and context assembly, independently authorizing edges, endpoint objects, expanded evidence/provenance references, and derived aggregates.

Callers MUST NOT be able to infer the existence of inaccessible graph nodes or edges via `filtered_count`, denied node IDs, ranking shifts, differential error codes, or observable timing side channels (`I-13`, preserving `scope-and-revocation-policy.md` §2.1). Evaluation latency for nonexistent vs. ancestor-denied targets MUST be normalized under a bounded constant-work or response-timing floor (`timing_normalization_budget_ms [TO_VALIDATE]`). Internal diagnostic counters MAY be recorded only in privileged audit telemetry inaccessible to callers.

| Field | Type / Value | Normative Requirement |
| --- | --- | --- |
| `filter_stage` | `PRE_EXPANSION_AND_PRE_RANKING` | Fixed; unauthorized nodes and edges MUST be pruned before expansion, scoring, or context assembly. |
| `expose_filtered_count` | `false` | Fixed; caller responses and caller-visible logs MUST NOT include `filtered_count`. |
| `expose_denied_ids` | `false` | Fixed; caller responses MUST NOT include denied node/edge IDs or ancestor-deny diagnostics. |
| `caller_error_uniformity` | `OPAQUE_NOT_FOUND_OR_EMPTY` | Fixed; nonexistent and unauthorized targets MUST produce indistinguishable caller-facing responses. |
| `timing_side_channel_mitigation` | `BOUNDED_CONSTANT_WORK_OR_NORMALIZED_FLOOR` (`timing_normalization_budget_ms [TO_VALIDATE]`) | Fixed; graph filtering MUST NOT leak inaccessible endpoint existence via early-exit or error-path timing divergence. |

### 3.3 `JointDITtlRatificationAndRestoreBoundaryV1`

Anti-resurrection inequality MUST hold using checked `u64` arithmetic (`checked_add`): `tombstone_retention_ttl_sec >= max_backup_retention_ttl_sec + clock_skew_margin_sec + gc_batch_margin_sec`, where `clock_skew_margin_sec > 0 [TO_VALIDATE]` and `gc_batch_margin_sec > 0 [TO_VALIDATE]` (per `I-22`), ensuring strict `tombstone_retention_ttl_sec > max_backup_retention_ttl_sec` (`forget-anti-rollback-recovery-addendum.md` L162). Any arithmetic overflow in the margin sum or any non-positive/unbounded TTL MUST fail closed with `ERR_TTL_INEQUALITY_VIOLATION`.

Dual cryptographically authenticated ratification envelopes (`owner_d_ratification_envelope` and `owner_i_ratification_envelope`, bound to active `effective_version` and canonical `policy_digest_sha256`) MUST conform strictly to the RFC 8785 JCS canonical signed-payload and signature-envelope contract (`principal-actor-and-authorization-contract.md` `#canonical-signed-payload-and-signature-envelope`): each envelope MUST contain strictly `protected`, `payload`, and `signature` as unpadded canonical base64url strings (rejecting duplicate/unknown fields and non-canonical encodings); `protected` MUST be JCS-canonicalized JSON containing strictly `alg`, `kid`, `typ: "AIMBA-TRUST-CHAIN"`, and `v: 1`; and the signing input MUST be `ASCII "AIMBA-SIGNED-PAYLOAD" || 0x00 || u32_be(len(protected_jcs)) || protected_jcs || u64_be(len(payload_jcs)) || payload_jcs` using the single registered canonical signature-output encoding for `alg`.

Both envelopes MUST pass all seven elements of `#security-trust-chain-verification-contract` (Elements 1–7): (1) Root of Trust terminating at an active trust anchor, (2) Identity-to-Authorization Binding (`signer_principal_id` bound to distinct `Owner D` / `Owner I` roles, `issuer_id`, `audience`, `action`, `scope_ref`), (3) Key Version and Algorithm Versioning (`kid`/`key_version` within active validity or bounded grace window, allowlisted `alg`, no downgrade), (4) Revocation and Legacy Credential Handling (non-revoked under current revocation state and `PermissionEpoch`; revocation supersedes grace immediately), (5) Evidence Freshness Window (`signed_at_utc`, `not_before_utc`, `expires_at_utc` within configured max-age and future-skew bounds against authenticated time), (6) Anti-Replay Protection (two-phase lifecycle: each envelope's unique `ratification_nonce`, bound to `issuer_id`/`signer_principal_id`/`audience`/`action`/`effective_version`, MUST be atomically verified and consumed once when the joint ratification receipt is admitted into the authoritative durable ratification registry, rejecting duplicate or concurrent replay registrations and unavailable replay state; subsequent restore or snapshot-import attempts, including repeated restores and retries after interrupted restores, MUST NOT re-consume the registration `ratification_nonce` and MUST instead re-verify the registered receipt's active `effective_version`, trust-anchor/key/revocation status, expiry, and TTL inequality fail-closed at the restore linearization point), and (7) Verification-Service Availability and Fail-Closed Gate (timeout, unreachable, stale, or indeterminate trust/key/revocation/replay state MUST deny). Mathematical signature validity alone MUST NOT be treated as sufficient; any missing, single-party, or `effective_version`-mismatched receipt MUST return `ERR_TTL_RATIFICATION_PENDING`, and any canonicalization, signature, trust-chain, freshness, anti-replay, or verification-availability failure MUST fail closed with `ERR_TTL_RATIFICATION_SIGNATURE_INVALID` (`I-20`).

| Field | Type / Value | Normative Requirement |
| --- | --- | --- |
| `ratification_id` | `string` (immutable UUID/ID) | Unique identifier for the D/I joint ratification receipt. |
| `effective_version` | `string` | Active policy version bound by both envelopes; mismatch MUST return `ERR_TTL_RATIFICATION_PENDING`. |
| `tombstone_retention_ttl_sec` | `u64` (`> 0`) | Finite positive tombstone retention horizon; zero/missing/unbounded MUST return `ERR_TTL_INEQUALITY_VIOLATION`. |
| `max_backup_retention_ttl_sec` | `u64` (`> 0`) | Finite positive backup retention ceiling; zero/missing/unbounded MUST return `ERR_TTL_INEQUALITY_VIOLATION`. |
| `clock_skew_margin_sec` | `u64 (> 0) [TO_VALIDATE]` | Positive clock-skew safety margin (`I-22`); summed via `checked_add`. |
| `gc_batch_margin_sec` | `u64 (> 0) [TO_VALIDATE]` | Positive tombstone GC/compaction batch margin (`I-22`); summed via `checked_add`. |
| `policy_digest_sha256` | `hex64` | SHA-256 digest of the RFC 8785 JCS canonical TTL policy payload (`ratification_id`, `effective_version`, TTL fields, domain/tenant scope). |
| `owner_d_ratification_envelope` | `CanonicalTrustChainEnvelopeV1` (`{protected, payload, signature}`) | Mandatory `Owner D` JCS-signed envelope (`protected`: `alg`, `kid`, `typ: "AIMBA-TRUST-CHAIN"`, `v: 1`; `payload`: `signer_principal_id`, `owner_role: "OWNER_D"`, `issuer_id`, `trust_anchor_version`, `key_version`, `audience`, `action`, `scope_ref`, `policy_digest_sha256`, `effective_version`, `ratification_nonce`, `signed_at_utc`, `not_before_utc`, `expires_at_utc`); absence MUST return `ERR_TTL_RATIFICATION_PENDING`, any Element 1–7 or canonical-envelope failure MUST return `ERR_TTL_RATIFICATION_SIGNATURE_INVALID`. |
| `owner_i_ratification_envelope` | `CanonicalTrustChainEnvelopeV1` (`{protected, payload, signature}`) | Mandatory `Owner I` JCS-signed envelope (`owner_role: "OWNER_I"`, distinct `signer_principal_id` and distinct `ratification_nonce` from `Owner D`, identical canonical envelope and Element 1–7 schema); absence MUST return `ERR_TTL_RATIFICATION_PENDING`, any Element 1–7 or canonical-envelope failure MUST return `ERR_TTL_RATIFICATION_SIGNATURE_INVALID`. |

## 4. Fail-Closed Error Codes and Falsifiable Acceptance Gates

| Error Code | Boundary | Trigger Condition |
| --- | --- | --- |
| `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED` | Evaluator / Direct & Graph | Cycle detected (`GRAY` edge) or `max_dag_depth` / `max_ancestor_nodes` exceeded. |
| `ERR_SEC20_03_ANCESTOR_DENY_OVERRIDES` | Internal Evaluator Audit | Any ancestor path in the Scope DAG carries explicit `Deny`; maps to `SCOPE_DENIED` (`DAG-TT-07`) or opaque filter drop (§3.2). |
| `ERR_TTL_INEQUALITY_VIOLATION` | Restore / Snapshot Import | Non-positive/unbounded TTL, `u64` margin-sum overflow, or `tombstone_retention_ttl_sec < max_backup_retention_ttl_sec + clock_skew_margin_sec + gc_batch_margin_sec`. |
| `ERR_TTL_RATIFICATION_PENDING` | Restore / Snapshot Import | Missing, single-party, or `effective_version`-mismatched `Owner D` / `Owner I` joint ratification receipt. |
| `ERR_TTL_RATIFICATION_SIGNATURE_INVALID` | Ratification Registration & Restore / Snapshot Import | Failed RFC 8785 JCS canonical-envelope validation or any Element 1–7 trust-chain check: at registration, untrusted anchor, wrong Owner role, unknown/revoked/expired key, disallowed/non-canonical algorithm encoding, payload digest mismatch, stale/future timestamp, duplicate/concurrent replay registration of `ratification_nonce`, or unavailable trust/key/revocation/replay service; at restore/snapshot import, live trust-anchor/key/revocation/expiry failure or unavailable verification service against the registered receipt (legitimate repeated restores do not re-consume the registration nonce). |

1. **`GATE-SEC20-03-01`**: In a diamond DAG with one `Allow` parent path and one `Deny` ancestor path, evaluator 100% rules `Deny` (verifies `short_circuit_on_allow: false` and `DAG-TT-07`).
2. **`GATE-SEC20-03-02`**: Injecting cyclic or over-depth/over-node DAGs 100% terminates fail-closed and returns `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED`.
3. **`GATE-SEC20-03-03`**: Unauthorized nodes are stripped before graph expansion and ranking, with zero `filtered_count`, denied-ID, or differential error-code leakage in caller responses or caller-facing logs; under isolated warm-cache and cold-cache fixtures with identical caller privileges, a two-sample distribution test (Mann-Whitney U / Kolmogorov-Smirnov at significance level `alpha [TO_VALIDATE]`, sample size `N >= timing_min_samples [TO_VALIDATE]`) comparing nonexistent vs. ancestor-denied endpoints MUST pass with median and p95 latency delta `<= timing_max_delta_ms [TO_VALIDATE]` within `timing_normalization_budget_ms [TO_VALIDATE]`.
4. **`GATE-SEC20-03-04`**: Boundary vectors for the anti-resurrection inequality are 100% enforced: `tombstone = backup + clock_margin + gc_margin - 1` rejects with `ERR_TTL_INEQUALITY_VIOLATION`; exact inequality boundary (`==`) and one unit above (`+ 1`) accept only when all D/I ratification and signature checks pass; `u64` overflow in the margin sum or non-positive/unbounded TTL fails closed with `ERR_TTL_INEQUALITY_VIOLATION`.
5. **`GATE-SEC20-03-05`**: Missing/single-party/version-mismatched D/I ratification returns `ERR_TTL_RATIFICATION_PENDING`; non-canonical JCS/base64url envelope, unknown/duplicate envelope fields, invalid `typ`/`v`, non-registered signature encoding, untrusted anchor, wrong/identical Owner principal, revoked/expired key, disallowed algorithm, digest mismatch, expired/future timestamp, duplicate or concurrent replay registration of `ratification_nonce`, or unavailable trust/key/revocation/replay service 100% fails closed with `ERR_TTL_RATIFICATION_SIGNATURE_INVALID`; first-use registration atomically persists the receipt, and subsequent repeated restores or retries after an interrupted/failed restore succeed against the registered active receipt without re-consuming the registration nonce while still failing closed if live revocation, expiry, version, or TTL inequality checks fail.
6. **`GATE-SEC20-03-06`**: Root, EN, and ZH-CN specs, RFC 2119 verbs, error codes, and `[TO_VALIDATE]` markers achieve 100% parity (`I-23`/`I-24`).

## 5. External Authoritative References

- [AWS Organizations: SCP Evaluation](https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_scps_evaluation.html)
- [AWS IAM: Policy Evaluation Logic](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html)
- [Cedar Policy Syntax & Forbid-Overrides Semantics](https://docs.cedarpolicy.com/policies/syntax-policy.html)
- [Cedar (arXiv:2403.04651v2)](https://arxiv.org/html/2403.04651v2)
- [OASIS XACML 3.0 Core Specification](https://docs.oasis-open.org/xacml/3.0/xacml-3.0-core-spec-os-en.html)
- [NIST SP 800-162: ABAC Guide](https://nvlpubs.nist.gov/nistpubs/specialpublications/nist.sp.800-162.pdf)
- [Apache Cassandra: Tombstones & Compaction](https://cassandra.apache.org/doc/latest/cassandra/managing/operating/compaction/tombstones.html)
