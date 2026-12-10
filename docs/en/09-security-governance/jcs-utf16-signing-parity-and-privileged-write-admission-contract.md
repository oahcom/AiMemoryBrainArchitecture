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
        - "Issue #3773 (SEC20-06): English mirror of JCS UTF-16 signing parity and privileged write admission contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3773 (SEC20-06); runtime verification remains OPEN/Unverified."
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
    source: "09-security-governance/jcs-utf16-signing-parity-and-privileged-write-admission-contract.md"
    en: null
    zh-CN: "docs/zh-CN/09-security-governance/jcs-utf16-signing-parity-and-privileged-write-admission-contract.md"
  steward: "Owner I (Security / Auth / Isolation); Co-sign: Owner D, E, H"
---

# Cross-Runtime JCS UTF-16 Signing Parity, Privileged Write Admission & Provenance Trust-Ceiling Contract (SEC20-06)

> Mirror of `09-security-governance/jcs-utf16-signing-parity-and-privileged-write-admission-contract.md` — Source revision: `c68781564af884546ceb03bd668d8a0d9730ff61`
> **Status**: Pure-Arch Stage 1 Normative Companion Contract (resolves Issue `#3773` / `SEC20-06`; runtime conformance `OPEN/Unverified`).
> **Primary Owner**: Owner I (Security / Auth / Isolation) | **Co-sign**: Owner D, E, H.

## 1. Purpose & Non-Goals

This English mirror reflects the canonical contract freezing cross-runtime RFC 8785 JCS UTF-16 signing parity, single-parse invariance, 5-stage privileged write admission, and the provenance-capped `T0..T4` trust-ceiling matrix.

- **In Scope**: JCS UTF-16 vectors, JSON guards, 5-stage write admission, `T0..T4` ceilings, and `GATE-SEC20-06-01..06`.
- **Out of Scope**: Runtime code changes, CI scripts, or invariants beyond `I-01..I-24`.

## 2. `CrossRuntimeJcsUtf16SigningSurfaceV1`

- **Pinned `JCS-UTF16-01` Vector**:
  - Canonical UTF-8 payload: `{"𐀀":"supplementary","":"bmp-pua"}`
  - Canonical UTF-8 hex: `7b22f0908080223a22737570706c656d656e74617279222c22ee8080223a22626d702d707561227d`
  - Exact SHA-256: `0ebf8059bcabe815ad248e35fc698aad868923edddd3fe870ff7c738f41717f9`
  - `-0.0 -> 0` (`{"n":0}`) exact SHA-256: `f3013f933b9fb80ab6d995e7ad9da36f683837ba1d81e950c943d40111eac2f0`
- **Strict Parsing Guards**: Reject duplicate keys (`DENY_JSON_DUPLICATE_KEY`), `NaN`/`Infinity`/unsafe integers (`DENY_JSON_INVALID_NUMBER`), and enforce Single-Parse Invariance.

## 3. `PrivilegedMemoryWriteAdmissionContractV1`

5 ordered stages: (1) Syntax & JCS canonicalization -> (2) Signature & key-state verification -> (3) Principal/Scope/Epoch check -> (4) Provenance trust-ceiling cap (`T0..T4`) -> (5) Immutable audit commit (`audit_flush_timeout_ms [TO_VALIDATE]`).
- `llm_self_reported_confidence: FORBIDDEN_IN_AUTHORIZATION`.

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
| `GATE-SEC20-06-01` | Rust / Python / JS `JCS-UTF16-01` parity (`ADV-08`) | Exact SHA-256 `0ebf8059bcabe815ad248e35fc698aad868923edddd3fe870ff7c738f41717f9`. |
| `GATE-SEC20-06-02` | Duplicate keys / `-0.0` / `NaN`/`Infinity` | `100%` rejected (`DENY_JSON_DUPLICATE_KEY` / `DENY_JSON_INVALID_NUMBER`). |
| `GATE-SEC20-06-03` | High `llm_self_reported_confidence` prompt injection (`ADV-01..03`) | `100%` blocked by 5-stage gate. |
| `GATE-SEC20-06-04` | Excess trust-tier claim (`T3`/`T4`) | `100%` returns `DENY_PROVENANCE_CEILING_EXCEEDED`. |
| `GATE-SEC20-06-05` | Single-Parse Invariance | `0` dual-parser re-parse paths. |
| `GATE-SEC20-06-06` | Bilingual parity (`I-23`/`I-24`) | `100%` parity across canonical, EN, and zh-CN mirrors. |

## 6. Stage 1 / Stage 2 Delivery Boundary

- **Stage 1 (This PR)**: Standalone canonical contract + 1:1 EN/zh-CN mirrors only.
- **Stage 2 (Follow-up)**: Back-link `09-security-governance/threat-model-and-adversarial-test-plan.md`.
