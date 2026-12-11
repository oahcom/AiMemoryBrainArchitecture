---
document_metadata:
  domain: architecture
  role: decision-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# ADR-TEC-008: Observability, Audit, and Telemetry Stack

- **Status**: `PROPOSED` (candidate only; pending independent Owner review and freeze sign-off; authoring implies neither approval nor implementation)
- **Related Issue**: `#3142`, `#1865`, `#3384`; register §6 ; **Bilingual Counterpart**: [ADR-TEC-008.md](./ADR-TEC-008.md) (Shape-3 co-located 1:1 reciprocal bilingual pair, consistent with `ADR-TEC-001..010`; per `scripts/check_document_management.py` DM-12, `document_metadata.bilingual_counterpart.{en,zh-CN,mirrors}` strictly require `docs/en/` or `docs/zh-CN/` prefixes, so frontmatter fields remain `null` to satisfy DM-12 until `docs/{en,zh-CN}/13-engineering-decisions/adr/` mirrors are established)

## Context

Cross-layer reads/writes, Forget operations, and async compilation require end-to-end trace correlation. Standardizing on OpenTelemetry and log export alone does not defend against four high-severity attack surfaces: (1) **Observability Forget-Leakage (`RT-01`)** — forgotten memory payloads, queries, or exception context leaking into external APM backends via OTel Span Attributes/Baggage/Debug Logs; (2) **privileged silent truncation or rewriting of the audit ledger (`RT-02`)**; (3) **WORM immutability vs. GDPR Art. 17 erasure deadlock (`RT-03`)**; and (4) **plaintext `APR-2026-*.yaml` approval forgery (`RT-04`)**.

## Decision

Standardizes on OpenTelemetry `traceparent`/`tracestate`/`baggage` (MCP SEP-414 `_meta` propagation), Rust `tracing` + `metrics` facades, and Prometheus/OTLP export, reinforced by three mandatory security and tamper-evidence contracts (strictly orthogonal to `CM14-06` fault taxonomy and `#3172` Layer-11 SLOs):
### 4. Tamper-Evident Merkle / Tiled-Log Audit Ledger and GDPR Art. 17 Decoupling Contract
- **RFC 9162 Domain-Separated Merkle Tree & C2SP `tlog-tiles`**: ; The audit ledger MUST use RFC 9162 domain-separated hashing (leaf `0x00 || d_i`, interior node `0x01 || L || R`) to prevent second-preimage and tree-structure confusion; ; Storage MUST follow C2SP `tlog-tiles` (`256` hashes per tile), enabling prefix pruning and archival without breaking root hashes or inclusion proofs. ; **Independent KMS / Witness STH and Restart Consistency Verification**: ; An independent KMS or external Witness outside the primary writer host MUST sign each Signed Tree Head (STH); ; Node restarts and periodic audits MUST verify RFC 9162 `Consistency Proof`s; any silent truncation, historical rewrite, or fork MUST be `100%` detected with fail-closed alerting. ; **On-Ledger Zero-PII Rule (WORM × GDPR Art. 17 Decoupling)**: ; Ledger leaves MUST NEVER store plaintext PII, reversible encrypted PII, or unsalted static hashes; leaves may record only `actor_pseudonym`, `subject_commitment = HMAC(K_subject_epoch, canonical_subject_id)`, and `payload_commitment` (salted with a `256-bit` random salt); ; On Forget, off-ledger plaintext payloads MUST be physically erased and both `K_subject_epoch` and the `256-bit` salt MUST be destroyed per NIST SP 800-88 Rev. 2, while appending a `FORGET_COMMIT` leaf so the Merkle chain remains `100%` continuous with zero reverse-correlation linkage.
### 5. OTel Telemetry Zero Forget-Leakage Dual Boundary and Prohibition Blacklist
- **Defense-in-Depth Dual Boundary**: ; **Primary Boundary (In-Process SDK Source Allowlist Projection)**: Rust `tracing`/OTel SDK emitters MUST default-deny all fields outside an explicit allowlist of structured keys (opaque IDs, epochs, `error_code`, digests, latency buckets), dropping non-allowlisted fields at source; ; **Secondary Boundary (Controlled Internal Collector Hard Gate)**: All outbound OTLP traffic MUST traverse an internal controlled OTel Collector running `redactionprocessor` with `allow_all_keys: false` to strip and alert on any attribute bypassing source projection. ; **Explicit Prohibition Blacklist (Span Name / Attributes / W3C Baggage / Exception & Debug Log)**: ; **Zero Subject/Memory IDs in W3C Baggage**: `baggage` may propagate only sanitized routing/budget/trace metadata and MUST NEVER carry subject IDs, memory IDs, usernames, or business payloads; ; **Prohibited Keys & Content**: Span names, attributes, exceptions, and debug logs MUST NEVER contain `memory.content`, `query.text`, `prompt.*`, raw SQL statements, entity names, free-text user input, or unredacted parser error payloads.
### 6. `APR-2026` v2 Tamper-Evident Approval Envelope and Legacy Cold-Seal Contract
Full schema rules are specified in `09-security-governance/approval-records/SCHEMA-v2.md`: - **Zero-Mutation Legacy Cold Seal**: The 43 existing plaintext records `APR-2026-0001..0043.yaml` MUST NOT be mutated in place; dual-signer governance computes their lexicographic RFC 9162 Merkle root and issues `APR-2026-LEGACY-SEAL.dsse.yaml` as the cold-seal anchor. ; **Mandatory v2 Multi-Signature Envelope (`APR-2026-0044+`)**: Starting from `APR-2026-0044`, every approval MUST use an `aimba.approval.envelope/v2` DSSE PAE envelope enforcing `required_signatures >= 2`, `distinct_roles_required: true`, `prev_apr_digest` chaining, `target_scope_digest` binding, and an external `transparency_anchor`.

## Considered Options

- **Rejected:** Proprietary non-interoperable correlation headers; telemetry containing memory payloads or unredacted sensitive fields (violates the dual-boundary anti-leakage contract above). ; **Rejected:** Relying solely on a writable local database or an unwitnessed hash chain for audit logging (vulnerable to privileged silent truncation and history rewrite). ; **Rejected:** Storing unsalted static hashes or encrypted PII inside WORM audit rows (violates EDPB 02/2025 long-term cryptographic degradation guidance and creates a GDPR Art. 17 erasure deadlock). ; **Rejected:** Mutating historical `APR-2026-0001..0043.yaml` files in place or permitting single-signer / same-role approvals (breaks non-repudiation and separation of duties).

## Consequences

Enables end-to-end latency and fault attribution while establishing verifiable tamper-evident auditing, GDPR erasure decoupling, and unforgeable governance approvals; all telemetry and audit emitters MUST obey anti-leakage redlines (recording only opaque IDs, epochs, error codes, and digests).

## Assumptions & Verification Gates

- OTLP/Prometheus exporters are pluggable deployment components; offline Local-First mode runs with local structured logs and a local RFC 9162 Merkle ledger (with deferred offline STH witness sync). ; **Falsifiable Red-Team Security Acceptance Gates (`GATE-SEC-01..04`)**: ; `GATE-SEC-01` (OTel Zero Forget-Leakage): Inject canary token `CANARY_MEM_<uuid>`, trigger Forget and parser errors, and scan end-to-end OTel Spans/Attributes/W3C Baggage/Exceptions/Debug Logs; assert `0` leakage hits. ; `GATE-SEC-02` (Audit Ledger Tamper Detection): Simulate privileged silent truncation, leaf rewrite, and chain fork; assert `100%` detection via Witness STH + RFC 9162 `Consistency Proof`. ; `GATE-SEC-03` (WORM × GDPR Decoupling): Execute Forget and destroy `K_subject_epoch` and the `256-bit` salt; assert `100%` valid Merkle `Consistency Proof` with zero reverse-correlation linkage from ledger leaves. ; `GATE-SEC-04` (`APR-2026` v2 Tamper Resistance): Inject payload tampering, single-signature submission, same-role dual signatures, and cross-target replay; assert `100%` rejection.
## References
- [RFC 9162: Certificate Transparency Version 2.0](https://www.rfc-editor.org/info/rfc9162/) ; [C2SP Tiled Transparency Logs (`tlog-tiles`)](https://c2sp.org/tlog-tiles) ; [NIST SP 800-92](https://csrc.nist.gov/pubs/sp/800/92/final) & [NIST SP 800-53 Rev. 5 AU-9](https://csf.tools/reference/nist-sp-800-53/r5/au/au-9/) ; [OpenTelemetry Handling Sensitive Data](https://opentelemetry.io/docs/security/handling-sensitive-data/) & [OTel Collector Redaction Processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/processor/redactionprocessor/README.md) ; [EDPB Guidelines 02/2025 (v2)](https://www.edpb.europa.eu/system/files/2026-07/edpb_guidelines_202502_blockchain_v2_en.pdf) & [NIST SP 800-88 Rev. 2](https://csrc.nist.gov/pubs/sp/800/88/r2/final) ; [DSSE](https://github.com/secure-systems-lab/dsse) & [Sigstore Bundle](https://docs.sigstore.dev/about/bundle/)
