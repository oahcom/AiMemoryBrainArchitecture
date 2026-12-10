---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Owner I (Primary, Security/Auth/Isolation); Owner D/E/H (Cross-Domain Co-Review)"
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
        - "14-ai-development/work-items/AID-2027-470/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Stage 1 candidate architecture contract for Issue #3773 (SEC20-06); Owner adjudication and runtime verification pending (Root blob b103b2668b579d60e1600a4fc1894ca57455d4a6)."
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
    canonical_scope: "jcs-utf16-signing-parity-and-privileged-write-admission-contract"
    canonical_scope_id: "security-governance/jcs-utf16-signing-parity-and-privileged-write-admission-contract"
    canonical_scope_keywords:
      - "sec20-06"
      - "jcs-utf16"
      - "privileged-write-admission"
      - "trust-ceiling"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/jcs-utf16-signing-parity-and-privileged-write-admission-contract.md"
    zh-CN: "docs/zh-CN/09-security-governance/jcs-utf16-signing-parity-and-privileged-write-admission-contract.md"
---

# Cross-Runtime JCS UTF-16 Signing Parity, Privileged Write Admission, and Provenance Trust-Ceiling Contract

- Source: [Normative source specification](../../../09-security-governance/jcs-utf16-signing-parity-and-privileged-write-admission-contract.md)
- Source revision: b103b2668b579d60e1600a4fc1894ca57455d4a6
- Owner: Owner I (Primary, Security/Auth/Isolation); Owner D/E/H (Cross-Domain Co-Review)
- Status: **CANDIDATE (Stage 1 Architecture Contract)** — Tracks Issue `#3773` (`SEC20-06`); invariants `I-13`, `I-16`, `I-22`, `I-23`, `I-24`.
- Baseline anchors: `09-security-governance/threat-model-and-adversarial-test-plan.md`.

## 1. Scope, Non-Overlap Boundary, and Baseline Anchors

This Stage 1 pure-architecture contract closes the `SEC20-06` normative gaps for Issue `#3773` on baseline `origin/release/2026-12-10 @ acf223d17` (invariants `I-13`, `I-16`, `I-22`, `I-23`, `I-24`). It strictly preserves the 24 canonical invariants (`I-01`–`I-24`) and does not modify runtime code (`rust-impl-out-of-scope`) or contested upstream files touched by concurrent open PRs.

- **Non-overlap boundary**: Does not duplicate SEC20-02 (TrustedKey lifecycle & verifier fail-closed). Focuses exclusively on cross-runtime (Rust/Python/JS) RFC 8785 §3.2.3 UTF-16 code-unit sorting & single-parse invariance, the 5-stage privileged memory write admission pipeline, and provenance-capped `T0..T4` trust ceilings.

### 1.1 Exact Baseline Gap Anchors

- `09-security-governance/threat-model-and-adversarial-test-plan.md` (L37–38 `TM-01`/`TM-02`, L41 & L61–65 `TM-05` / `JCS-UTF16-01`, L71–73 & L78 `ADV-01..03` / `ADV-08` `NOT RUN`).
- Two core gaps: (1) cross-language signing lacks full RFC 8785 §3.2.3 UTF-16 sorting, duplicate-key rejection, `-0.0 -> 0`, and single-parse invariance (cf. CVE-2022-1040); (2) privileged memory writes lack a 5-stage admission gate and source-capped `T0..T4` trust ceilings against persistent poisoning (cf. OWASP ASI06:2026, arXiv:2606.12703).

## 2. Production Failure Modes Prevented

1. **FM-01 (Cross-runtime UTF-8 vs UTF-16 key-order signature divergence)**: Sorting supplementary plane vs BMP-PUA keys in UTF-8 instead of UTF-16 code units breaks cross-language JCS verification (violates `JCS-UTF16-01`).
2. **FM-02 (Duplicate JSON key / parser differential bypass)**: Verifier parses with parser A while business consumer re-parses with parser B (last-key-wins), smuggling unverified payloads (cf. CVE-2022-1040).
3. **FM-03 (LLM self-reported confidence elevating privileged writes)**: Prompt injection fabricates high `llm_self_reported_confidence` to bypass authorization for rule/config writes (violates `I-13`).
4. **FM-04 (Low-trust external source claiming `T3/T4` privilege)**: Untrusted web/tool ingress writes high-trust privileged memory without provenance-category ceiling enforcement.

## 3. Normative Field-Level Contracts

### 3.1 `CrossRuntimeJcsUtf16SigningSurfaceV1`

All runtimes (Rust/Python/JS) MUST strictly enforce RFC 8785 §3.2.3 UTF-16 code-unit sorting, anchored to `JCS-UTF16-01` (L64): canonical UTF-8 payload `{"\ud800\udc00":"supplementary","\ue000":"bmp-pua"}`, canonical UTF-8 Hex `7b22f0908080223a22737570706c656d656e74617279222c22ee8080223a22626d702d707561227d`, exact SHA-256 `0ebf8059bcabe815ad248e35fc698aad868923edddd3fe870ff7c738f41717f9`, and `-0.0 -> 0` normalization `{"n":0}` SHA-256 `f3013f933b9fb80ab6d995e7ad9da36f683837ba1d81e950c943d40111eac2f0`.

Duplicate keys MUST be rejected (`DENY_JSON_DUPLICATE_KEY`), `NaN`/`Infinity`/out-of-IEEE-754-safe-integer numbers MUST be rejected, and verification + business consumption MUST enforce Single-Parse Invariance (re-parsing raw bytes in a second parser MUST NOT occur).

### 3.2 `PrivilegedMemoryWriteAdmissionContractV1`

Privileged writes (rules/config/high-trust facts) MUST traverse the 5-stage pipeline: (1) Syntax & JCS canonicalization -> (2) Signature & key-state verification -> (3) Principal/Scope & policy-domain epoch verification -> (4) Source trust-ceiling capping -> (5) Immutable audit persistence.

`llm_self_reported_confidence: FORBIDDEN_IN_AUTHORIZATION` MUST be enforced (model self-reported confidence or prompt claims MUST NOT be used for privilege elevation or admission; rate/audit thresholds marked `[TO_VALIDATE]` per `I-22`).

### 3.3 `ProvenanceCappedTrustCeilingMatrixV1`

Maximum permitted trust tier (`T0..T4`) MUST be strictly capped by `source_category`; any write request claiming a tier above its source-category ceiling MUST be 100% rejected with `DENY_PROVENANCE_CEILING_EXCEEDED`.

## 4. Fail-Closed Error Codes and Falsifiable Acceptance Gates

- **Canonical error codes**: `DENY_JSON_DUPLICATE_KEY`, `DENY_PROVENANCE_CEILING_EXCEEDED`, `ERR_SEC20_06_JCS_CANONICALIZATION_MISMATCH`, `ERR_SEC20_06_SINGLE_PARSE_INVARIANCE_VIOLATED`, `ERR_SEC20_06_LLM_CONFIDENCE_AUTH_FORBIDDEN`

1. **`GATE-SEC20-06-01`**: Rust/Python/JS outputs on JCS-UTF16-01 match 0ebf8059bcabe815ad248e35fc698aad868923edddd3fe870ff7c738f41717f9 byte-for-byte (maps ADV-08).
2. **`GATE-SEC20-06-02`**: Payloads with duplicate JSON keys, unnormalized -0.0, or NaN/Infinity 100% rejected (DENY_JSON_DUPLICATE_KEY, etc.).
3. **`GATE-SEC20-06-03`**: Prompt-injected writes with high llm_self_reported_confidence and no authoritative signature 100% blocked by 5-stage admission (maps ADV-01..03).
4. **`GATE-SEC20-06-04`**: Low-trust external sources attempting to write T3/T4 privileged memory above source_category ceiling 100% return DENY_PROVENANCE_CEILING_EXCEEDED.
5. **`GATE-SEC20-06-05`**: Single-parse invariance enforced (verifying with parser A and re-parsing in business layer with parser B forbidden).
6. **`GATE-SEC20-06-06`**: EN/ZH-CN spec, vector digests, error codes, and [TO_VALIDATE] markers achieve 100% parity (I-23/I-24).

## 5. External Authoritative References

- [RFC 8785: JSON Canonicalization Scheme (JCS)](https://www.rfc-editor.org/info/rfc8785/)
- [RFC 8259: JSON Data Interchange Format](https://www.rfc-editor.org/info/rfc8259/)
- [Bishop Fox: JSON Interoperability Vulnerabilities](https://bishopfox.com/blog/json-interoperability-vulnerabilities)
- [CISA Bulletin SB22-094 (CVE-2022-1040)](https://www.cisa.gov/ncas/bulletins/sb22-094)
- [OWASP ASI06:2026 Memory & Context Poisoning](https://genai.owasp.org/agentic-applications-2026/asi06-memory-context-poisoning/)
- [MINJA (arXiv:2503.03704)](https://arxiv.org/abs/2503.03704)
- [SMSR (arXiv:2606.12703)](https://arxiv.org/abs/2606.12703)
