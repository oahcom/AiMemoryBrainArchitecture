---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: Architecture Governance (candidate approval-envelope schema; Owner I sign-off pending)
  lifecycle:
    approval:
      decision_status: Draft
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - 'Issue #3384 (SEC13-05); candidate only; no normative approval asserted'
    evidence_verification:
      verification_status: Unverified
      last_verification_note: English mirror synchronized 1:1 with canonical source; Owner approval and implementation verification are pending.
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_scope: approval-records-schema-v2
    canonical_scope_id: security-governance/approval-records-schema-v2
    canonical_scope_keywords:
      - approval-records
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: 09-security-governance/approval-records/SCHEMA-v2.md
---
# Approval Records Schema v2 (`aimba.approval.envelope/v2`) and Legacy Cold-Seal Contract
- Source: [Normative source specification](../../../../09-security-governance/approval-records/SCHEMA-v2.md)
- Source revision: cc9ebc3eeb89a2d87ce05db5fb9563fd517ffd5b
> **Contract status:** `Draft / Candidate` (pending Owner I and Architecture Governance sign-off; tracked by Issue `#3384` / `SEC13-05`). Does not mutate existing `APR-2026-0001..0043.yaml` records or assert runtime implementation.
## 1. Purpose and Scope
Existing approval records `09-security-governance/approval-records/APR-2026-0001.yaml` through `APR-2026-0043.yaml` (43 files) are unsigned plaintext YAML records (schema v1). To eliminate approval forgery, single-signer abuse, silent history rewriting, and replay (`RT-04`), this contract defines: - **Zero-Mutation Legacy Cold Seal (`APR-2026-LEGACY-SEAL.dsse.yaml`)** anchoring `APR-2026-0001..0043.yaml` without rewriting historical files; ; **Mandatory DSSE Multi-Signature Envelope (`aimba.approval.envelope/v2`)** effective starting at `APR-2026-0044`; ; **Fail-Closed Verification Rules** aligned with `ADR-TEC-008` §6 and `GATE-SEC-04`.
## 2. Legacy Cold-Seal Anchor (`APR-2026-0001..0043.yaml`)
- **Zero Historical Mutation**: Existing `APR-2026-0001.yaml`..`APR-2026-0043.yaml` MUST NOT be edited or re-serialized in place. ; **Deterministic Merkle Root**: Dual-signer governance computes the RFC 9162 domain-separated Merkle root (leaf `0x00 || sha256(file_bytes)` ordered lexicographically by `APR-2026-0001.yaml`..`APR-2026-0043.yaml`, interior node `0x01 || L || R`) and seals it in `09-security-governance/approval-records/APR-2026-LEGACY-SEAL.dsse.yaml`. ; **Genesis Chain Anchor**: `APR-2026-0044` MUST set `prev_apr_digest` to the SHA-256 digest of `APR-2026-LEGACY-SEAL.dsse.yaml`, establishing an unbroken cryptographic chain from legacy records into v2.
## 3. `aimba.approval.envelope/v2` DSSE Envelope Specification
Every approval record from `APR-2026-0044` onward MUST be encoded as a DSSE PAE envelope (`payloadType = "application/vnd.aimba.approval.envelope.v2+json"`) carrying a base64-encoded JSON/canonical payload conforming to the following schema: - Field=`schema_version` | Type=Integer (`2`) | Mandatory Constraint=Fixed literal `2` ; Field=`envelope_type` | Type=String | Mandatory Constraint=Fixed literal `"aimba.approval.envelope/v2"` ; Field=`record_id` | Type=String (`APR-YYYY-NNNN`) | Mandatory Constraint=Strictly monotonic sequence starting at `APR-2026-0044`; reuse prohibited ; Field=`prev_apr_digest` | Type=64-hex SHA-256 | Mandatory Constraint=SHA-256 digest of the immediately preceding approval envelope (or `APR-2026-LEGACY-SEAL.dsse.yaml` for `APR-2026-0044`) ; Field=`target_scope_digest` | Type=64-hex SHA-256 | Mandatory Constraint=Cryptographic digest of the exact target document(s)/commit/contract scope being approved ; Field=`decision` | Type=Enum (`APPROVED\ | Mandatory Constraint=REJECTED\ ; Field=`required_signatures` | Type=Integer (`>= 2`) | Mandatory Constraint=Minimum threshold of valid independent DSSE signatures; MUST be `>= 2` ; Field=`distinct_roles_required` | Type=Boolean (`true`) | Mandatory Constraint=Fixed `true`; at least two signatures MUST originate from distinct governance roles (e.g. `Owner-I` + `Architecture-Governance` or `Domain-Owner` + `Security-Reviewer`) ; Field=`signers` | Type=Array of `{key_id, role, signed_at}` | Mandatory Constraint=Declares expected signer identities and roles bound to the DSSE `signatures[]` array ; Field=`transparency_anchor` | Type=Object `{log_id, log_index, sth_root_sha256, inclusion_proof}` | Mandatory Constraint=External transparency-log / Witness timestamp anchor (e.g. Sigstore Bundle / RFC 9162 STH) preventing backdating ; Field=`expires_at` / `revocation_ref` | Type=Optional ISO-8601 / digest | Mandatory Constraint=Optional validity bound or superseding revocation pointer
### 3.1 Canonical Structure Illustration (Informative)
`payloadType: "application/vnd.aimba.approval.envelope.v2+json" ; payload: "<base64-encoded aimba.approval.envelope/v2 JSON>" ; signatures: ; - keyid: "<signer-1-key-id>" ; sig: "<base64-dsse-pae-signature-1>" ; - keyid: "<signer-2-key-id>" ; sig: "<base64-dsse-pae-signature-2>"`
## 4. Fail-Closed Verification Rules & `GATE-SEC-04`
Verifiers MUST enforce all six checks before accepting any `APR-2026-0044+` record; failure of any check MUST reject the approval fail-closed: - **DSSE PAE Integrity**: Verify `payloadType == "application/vnd.aimba.approval.envelope.v2+json"` and verify every signature over DSSE PAE bytes. ; **Multi-Signature Quorum**: Assert `valid_signatures >= required_signatures >= 2`. ; **Distinct Role Separation**: Assert `distinct_roles_required == true` and at least two valid signers belong to distinct authenticated roles (rejecting single-signer or same-role duplicate signatures). ; **Unbroken Digest Chain**: Assert `prev_apr_digest` equals the exact SHA-256 of the preceding record (or `APR-2026-LEGACY-SEAL.dsse.yaml` for `APR-2026-0044`). ; **Target Scope Binding**: Assert `target_scope_digest` matches the exact approved artifact digest (rejecting cross-document replay). ; **Transparency Anchor Verification**: Verify `transparency_anchor` inclusion against a trusted Witness / transparency-log STH. ; **`GATE-SEC-04` Acceptance Assertion**: Injecting (1) payload tampering, (2) single-signature submission, (3) two signatures from the same role, and (4) cross-target/stale-chain replay MUST yield `100%` rejection.
## 5. External Authoritative References
- [DSSE (Dead Simple Signing Envelope)](https://github.com/secure-systems-lab/dsse) ; [Sigstore Bundle Specification](https://docs.sigstore.dev/about/bundle/) ; [RFC 9162: Certificate Transparency Version 2.0](https://www.rfc-editor.org/info/rfc9162/) ; [NIST SP 800-53 Rev. 5 AU-9: Protection of Audit Information](https://csf.tools/reference/nist-sp-800-53/r5/au/au-9/)
