---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Owner I (Primary); Owner C / E / H / A / D (co-review)"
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
        - "14-ai-development/work-items/AID-2027-144/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Stage 1 candidate security contract for Issue #3408; Owner adjudication and runtime verification pending."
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
    canonical_scope: "security-conformance-evidence-and-accepted-receipt-contract"
    canonical_scope_id: "security-governance/security-conformance-evidence-and-accepted-receipt-contract"
    canonical_scope_keywords:
      - "conformance-evidence"
      - "version-pinned-acceptance"
      - "accepted-receipt"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/security-conformance-evidence-and-accepted-receipt-contract.md"
    zh-CN: "docs/zh-CN/09-security-governance/security-conformance-evidence-and-accepted-receipt-contract.md"
---

# Security Conformance Evidence Bundle, Version-Pinned Owner Acceptance, Cross-Layer Identity Binding, and Crypto-Shreddable Durable Accepted Receipt Contract

- Source: [Normative source specification](../../../09-security-governance/security-conformance-evidence-and-accepted-receipt-contract.md)
- Source revision: 044ffae0d1d8c52cb288f9907e8cf627f55ccf90
- Owner: Owner I (Primary); Owner C / E / H / A / D (co-review)
- Status: **CANDIDATE (Stage 1 Architecture Contract)** — Tracks Issue `#3408` (`SEC14-05`); umbrella `#1872`; invariants `I-05`, `I-12`, `I-13`, `I-20`, `I-23`, `I-24`.
- Baseline anchors: `09-security-governance/README.md` (lines 116–117: `DG-OPEN-04/05`) and `09-security-governance/principal-actor-and-authorization-contract.md` (lines 265–266: `INT-P1-03/04`).

## 1. Scope and Phase 1 boundary

This contract closes `DG-OPEN-04/05` and `INT-P1-03/04` by defining machine-verifiable security conformance evidence bundles, blob-pinned Owner acceptance, 8-field cross-layer event identity binding (`C -> H -> I -> E`), and crypto-shreddable durable accepted receipts. Stage 2 pointer updates to `README.md` and `principal-actor-and-authorization-contract.md` are deferred to a separate follow-up PR. Runtime Rust types and storage engines are out of scope (`rust-impl-out-of-scope`).

## 2. `SecurityConformanceEvidenceBundle` and `VersionPinnedOwnerAcceptance`

Conformance evidence MUST combine **OSCAL v1.1.2 + in-toto Statement/v1 + SLSA Verification Summary Attestation (VSA)** semantics covering all five restored core security specifications (`security-and-identity-overview.md`, `principal-actor-and-authorization-contract.md`, `scope-and-revocation-policy.md`, `forget-retention-backup-and-erasure-policy.md`, `audit-and-exception-governance.md`).

- `VersionPinnedOwnerAcceptance` MUST pin each covered specification's 40-character `git_blob_sha`, signing Owner role, UTC issue timestamp, and verification gate digest.
- Acceptance state machine: `PENDING -> VALID_PINNED -> STALE_INVALIDATED`. If any covered specification changes by even 1 byte (`git_blob_sha` mismatch), acceptance MUST automatically transition to `STALE_INVALIDATED` and fail closed to block release. Unpinned verbal or stale approvals MUST NOT pass release gates.

## 3. `ProducerEventIdentityBinding` (`C -> H -> I -> E` 8-field lock)

Every cross-layer event traversing Agent Integration (`C`) -> BMCP (`H`) -> Security Governance (`I`) -> Compiler (`E`) MUST immutably carry and hop-validate all 8 fields (`I-05`):

| # | Field | Normative contract & fail-closed rule |
|---|---|---|
| 1 | `event_id` | Globally unique `UUIDv7`; missing or malformed IDs MUST be rejected. |
| 2 | `origin_principal_id` | Authenticated initiating principal; MUST NOT be overwritten by intermediaries. |
| 3 | `acting_producer_id` | Immediate authenticated producer/adapter emitting the hop. |
| 4 | `delegation_chain` | Ordered delegation hops with hard ceiling `len <= 4`; `len > 4` MUST be rejected fail-closed. |
| 5 | `effective_scope_digest` | Cryptographic digest of the active `ScopeRef` bound at ingress. |
| 6 | `taint_labels` | Strictly monotonic set inclusion (`taint_in ⊆ taint_out`); downstream hops MUST NOT strip or launder any label and any removal triggers fail-closed rejection (`I-12`). |
| 7 | `env_tier` | Strict lattice `PROD > STAGING > DEV`; higher-tier events MUST NOT be downgraded to lower-tier policy, and any hop with `env_tier_out < env_tier_in` triggers fail-closed rejection (`I-13`). |
| 8 | `binding_signature` | Detached signature over RFC 8785 JCS canonical encoding of fields 1–7 carrying signer `key_id` and `alg`; invalid, untrusted, or revoked-key signatures MUST be rejected fail-closed before downstream ingestion. |

## 4. `DurableAcceptedReceipt` and `ReceiptRetentionHorizonPolicy`

- **fsync-before-ACK**: The server MUST reach the durable commit point (local WAL `fsync` in single-node mode; quorum-acknowledged `fsync` across a majority in replicated mode) before returning `AcceptedReceipt`; any crash prior to commit MUST NOT emit a forged success receipt.
- **Zero PII & Crypto-Shredding (`I-20`)**: Receipts MUST NOT store plaintext PII or unsalted content hashes. Subject linkage MUST use `HMAC-SHA256(K_subject, canonical_subject_id)` paired with `subject_salt_key_id`; destroying cryptographic key `K_subject` (and all backup/replica copies referenced by `subject_salt_key_id`) upon Forget performs irreversible de-identification.
- **Retention horizons (`ReceiptRetentionHorizonPolicy`)**: `T0 = 90d` (standard operational receipts), `T1 = 365d` (high-sensitivity security change receipts), `T2 = Statutory Hold` (bounded by minimum-predicate statutory hold). Operators MAY shorten `T0` within policy bounds but MUST NOT retain plaintext PII under any tier.
- **Merkle transparency log delegation**: Tamper-evident Merkle ledger anchoring delegates directly to the existing `SEC13-05` contract and is not duplicated here.

## 5. Red-team acceptance gates (`GATE-SEC-EVD-01..06`)

| Gate ID | Falsifiable assertion |
|---|---|
| `GATE-SEC-EVD-01` | Modifying any covered security spec by 1 byte flips `VersionPinnedOwnerAcceptance` to `STALE_INVALIDATED` and blocks release 100%. |
| `GATE-SEC-EVD-02` | Cross-layer event with `len(delegation_chain) == 5` is rejected 100% at the ingress boundary. |
| `GATE-SEC-EVD-03` | Any downstream attempt to drop a `taint_labels` entry or downgrade `env_tier` (`PROD -> DEV`) is rejected 100%. |
| `GATE-SEC-EVD-04` | Fault injection before WAL/Quorum `fsync` proves callers never receive a forged `AcceptedReceipt`. |
| `GATE-SEC-EVD-05` | Payload scan proves zero PII and zero unsalted content hashes; destroying cryptographic key `K_subject` (referenced by `subject_salt_key_id`, including backups/replicas) breaks subject correlation (`I-20`). |
| `GATE-SEC-EVD-06` | Stage 1 PR achieves zero file collision and 100% `docs/{en,zh-CN}` parity (`I-23`/`I-24`). |

## 6. Authoritative references and verification boundary

References: [NIST OSCAL v1.1.2 Component Definition](https://pages.nist.gov/OSCAL-Reference/models/v1.1.2/component-definition/json-definitions/), [OSCAL Assessment Results](https://pages.nist.gov/OSCAL-Reference/models/v1.1.2/assessment-results/json-reference/), [in-toto Attestation v1](https://github.com/in-toto/attestation/blob/main/spec/README.md), [SLSA VSA](https://slsa.dev/verification_summary), [SLSA v1.1](https://slsa.dev/spec/v1.1/), [W3C VC Data Integrity](https://www.w3.org/TR/vc-data-integrity/), [IETF SCITT SCRAPI](https://datatracker.ietf.org/doc/draft-ietf-scitt-scrapi/), [RFC 9162](https://datatracker.ietf.org/doc/html/rfc9162), [NIST SP 800-53 Rev 5 Upd 1](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final), [EU GDPR 2016/679](https://eur-lex.europa.eu/legal-content/en/ALL/?uri=CELEX%3A32016R0679). Runtime enforcement tests: `NOT RUN` (`rust-impl-out-of-scope`).
