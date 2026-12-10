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
        - "Issue #3773 (SEC20-06): Cross-Runtime JCS UTF-16 Signing Parity, Privileged Write Admission & Provenance Trust-Ceiling Contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3773 (SEC20-06); runtime conformance remains OPEN/Unverified."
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
    canonical_status: "Canonical"
    canonical_scope: "Cross-runtime JCS UTF-16 signing parity, 5-stage privileged write admission, and provenance trust-ceiling matrix"
    canonical_scope_id: "security-governance/jcs-utf16-signing-parity-privileged-write-admission"
    canonical_scope_keywords:
      - "jcs-utf16-signing-parity"
      - "single-parse-invariance"
      - "privileged-write-admission"
      - "provenance-trust-ceiling"
      - "sec20-06"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: "docs/en/09-security-governance/jcs-utf16-signing-parity-and-privileged-write-admission-contract.md"
    zh-CN: "docs/zh-CN/09-security-governance/jcs-utf16-signing-parity-and-privileged-write-admission-contract.md"
  steward: "Owner I (Security / Auth / Isolation); Co-sign: Owner D, E, H"
---

# Cross-Runtime JCS UTF-16 Signing Parity, Privileged Write Admission & Provenance Trust-Ceiling Contract (SEC20-06)

> **Status**: Pure-Arch Stage 1 Normative Companion Contract (resolves Issue `#3773` / `SEC20-06`; runtime conformance `OPEN/Unverified`).
> **Primary Owner**: Owner I (Security / Auth / Isolation) | **Co-sign**: Owner D, E, H.
> **Upstream Anchor**: `09-security-governance/threat-model-and-adversarial-test-plan.md` (`TM-01`, `TM-02`, `TM-05`, `JCS-UTF16-01`, `ADV-01..03`, `ADV-08`).

## 1. Purpose & Non-Goals

This contract freezes cross-runtime (Rust / Python / JS) RFC 8785 JCS UTF-16 canonical signing parity, single-parse invariance, the 5-stage privileged memory write admission pipeline, and the provenance-capped `T0..T4` trust-ceiling matrix.

- **In Scope**: JCS UTF-16 test vectors, JSON interoperability guards, 5-stage write admission, `T0..T4` source-category ceilings, and `GATE-SEC20-06-01..06`.
- **Out of Scope**: Runtime parser/verifier code, CI scripts, or invariants beyond `I-01..I-24`.

## 2. `CrossRuntimeJcsUtf16SigningSurfaceV1`

- **RFC 8785 §3.2.3 UTF-16 Code-Unit Ordering**: All runtimes MUST match the pinned `JCS-UTF16-01` vector byte-for-byte:
  - Canonical UTF-8 payload: `{"𐀀":"supplementary","":"bmp-pua"}`
  - Canonical UTF-8 hex: `7b22f0908080223a22737570706c656d656e74617279222c22ee8080223a22626d702d707561227d`
  - Exact SHA-256: `0ebf8059bcabe815ad248e35fc698aad868923edddd3fe870ff7c738f41717f9`
  - Negative-zero normalization `{"n":0}` (from `-0.0`) exact SHA-256: `f3013f933b9fb80ab6d995e7ad9da36f683837ba1d81e950c943d40111eac2f0`
- **Strict Parsing Guards**: Duplicate JSON object keys MUST fail closed with `DENY_JSON_DUPLICATE_KEY`; `NaN`, `Infinity`, and integers outside IEEE-754 safe bounds (`±(2^53 - 1)`) MUST fail closed with `DENY_JSON_INVALID_NUMBER`.
- **Single-Parse Invariance**: Signature verification and downstream business consumption MUST operate on the exact same parsed AST/canonical representation; re-parsing raw bytes with a second parser is strictly forbidden.

## 3. `PrivilegedMemoryWriteAdmissionContractV1`

Every privileged memory write (rules, policy/config records, or high-trust facts) MUST pass all 5 ordered stages:

1. Syntax & JCS canonicalization check (single-parse AST freeze)
2. Signature & `TrustedKey` lifecycle verification
3. Principal, Scope DAG, and `policy_domain_id` exact `permission_epoch` check
4. Provenance trust-ceiling enforcement (`T0..T4`)
5. Immutable audit-evidence commit (`audit_flush_timeout_ms [TO_VALIDATE]`)

- **LLM Confidence Prohibition**: `llm_self_reported_confidence: FORBIDDEN_IN_AUTHORIZATION`. Model self-reported confidence scores or prompt claims MUST NEVER elevate trust tier or authorize privileged writes.

## 4. `ProvenanceCappedTrustCeilingMatrixV1`

| `source_category` | Max Allowed Trust Tier | Excess-Claim Disposition |
| :--- | :--- | :--- |
| `EXTERNAL_UNTRUSTED_CONTENT` | `T0` | `DENY_PROVENANCE_CEILING_EXCEEDED` |
| `USER_PROMPT_UNVERIFIED` | `T1` | `DENY_PROVENANCE_CEILING_EXCEEDED` |
| `TOOL_OUTPUT_AUTHENTICATED` | `T2` | `DENY_PROVENANCE_CEILING_EXCEEDED` |
| `VERIFIED_SYSTEM_RECORD` | `T3` | `DENY_PROVENANCE_CEILING_EXCEEDED` |
| `CRYPTO_SIGNED_AUTHORITY_POLICY` | `T4` | `DENY_PROVENANCE_CEILING_EXCEEDED` |

## 5. Invariants & Falsifiable Conformance Gates (`GATE-SEC20-06-01..06`)

Anchored strictly to `I-13`, `I-16`, `I-22` (`[TO_VALIDATE]`), and `I-23`/`I-24`. Zero `I-25`.

| Gate ID | Verification Target | Pass Criterion |
| :--- | :--- | :--- |
| `GATE-SEC20-06-01` | Rust / Python / JS `JCS-UTF16-01` hash parity (`ADV-08`) | `100%` byte-exact match to `0ebf8059bcabe815ad248e35fc698aad868923edddd3fe870ff7c738f41717f9`. |
| `GATE-SEC20-06-02` | Duplicate keys, unnormalized `-0.0`, `NaN`/`Infinity` | `100%` rejected (`DENY_JSON_DUPLICATE_KEY` / `DENY_JSON_INVALID_NUMBER`). |
| `GATE-SEC20-06-03` | Prompt-injection write with high `llm_self_reported_confidence` (`ADV-01..03`) | `100%` blocked by 5-stage admission gate. |
| `GATE-SEC20-06-04` | Low-provenance source claiming `T3`/`T4` | `100%` rejected with `DENY_PROVENANCE_CEILING_EXCEEDED`. |
| `GATE-SEC20-06-05` | Single-Parse Invariance audit | `0` dual-parser re-parse paths between verifier and consumer. |
| `GATE-SEC20-06-06` | Bilingual structural & normative parity (`I-23`/`I-24`) | `100%` parity across canonical, EN, and zh-CN mirrors. |

## 6. Stage 1 / Stage 2 Delivery Boundary

- **Stage 1 (This PR)**: Standalone canonical contract + 1:1 EN/zh-CN mirrors only.
- **Stage 2 (Follow-up)**: Back-link `09-security-governance/threat-model-and-adversarial-test-plan.md` (`TM-01`/`TM-02`/`TM-05`, `JCS-UTF16-01`, `ADV-01..03`/`ADV-08`).
