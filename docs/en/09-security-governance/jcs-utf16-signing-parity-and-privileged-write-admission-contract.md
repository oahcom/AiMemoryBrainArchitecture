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
      last_verification_note: "Candidate architecture contract for Issue #3773 (SEC20-06); Owner adjudication and runtime verification pending (Root blob 7f9f47e33b520e1808d04ef9c9a0a72bd7947d65)."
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
- Source revision: 7f9f47e33b520e1808d04ef9c9a0a72bd7947d65
- Owner: Owner I (Primary, Security/Auth/Isolation); Owner D/E/H (Cross-Domain Co-Review)
- Status: **CANDIDATE (Architecture Contract)** — Closes Issue `#3773` (`SEC20-06`); invariants `I-13`, `I-16`, `I-22`, `I-23`, `I-24`.
- Baseline anchors: `origin/release/2026-12-11 @ 88ec0983d` (Issue `#3773` anchor `origin/release/2026-12-10 @ acf223d17`); [Threat Model and Adversarial Test Plan](./threat-model-and-adversarial-test-plan.md), [Principal, Actor, and Authorization Contract](./principal-actor-and-authorization-contract.md), [Audit and Exception Governance](./audit-and-exception-governance.md), [Candidate Serialization Profile Contract](../04-memory-compiler/candidate-serialization-profile-and-validation-report-contract.md).

## 1. Scope, Non-Overlap Boundary, and Baseline Anchors

This pure-architecture contract closes the `SEC20-06` normative gaps for Issue `#3773` across invariants `I-13` (scope and authorization isolation), `I-16` (retry idempotency), `I-22` (reproducible quantification / `[TO_VALIDATE]`), and `I-23`/`I-24` (bilingual specification parity). It strictly preserves the 24 canonical invariants (`I-01`–`I-24`) without introducing any new invariant ID and does not modify runtime code (`rust-impl-out-of-scope`).

- **Non-overlap boundary**:
  - Does not duplicate `SEC20-02` (`TrustedKey` lifecycle, `algorithm_allowlist`, `revocation_status`, and verifier `UNKNOWN` fail-closed rules in `threat-model-and-adversarial-test-plan.md` §3) or `SEC20-04` (policy-domain `PermissionEpoch` monotonic ledger and exact-match verifier).
  - Harmonizes with `CM15-04` (`04-memory-compiler/candidate-serialization-profile-and-validation-report-contract.md`, `aimba.cm.candidate-ser.v1.jcs`) on BOM-free UTF-8, lone-surrogate rejection, duplicate-key rejection, non-finite number rejection, and IEEE-754 safe integer bounds `[-(2^53 - 1), 2^53 - 1]`, while establishing the security-governance cross-runtime signing surface, Single-Parse Invariance, 5-stage privileged write admission pipeline, and provenance-capped `T0..T4` trust ceilings.
  - Harmonizes with `principal-actor-and-authorization-contract.md` (independent protected-header and payload JCS canonicalization) and `audit-and-exception-governance.md` §1 (hash-chained append-only audit ledger).

### 1.1 Exact Baseline Gap Anchors

- `09-security-governance/threat-model-and-adversarial-test-plan.md`: `TM-01`/`TM-02` (L37–38), `TM-05` and `JCS-UTF16-01` (L41, L61–65), and `ADV-01..03` / `ADV-08` (L71–73, L78, currently `NOT RUN`).
- Two core gaps closed by this contract:
  1. Cross-language signing (Rust / Python / JS) lacked a complete contract for RFC 8785 §3.2.3 UTF-16 code-unit key sorting, strict duplicate-key rejection, `-0.0 -> 0` and numeric-bound canonicalization, and Single-Parse Invariance against parser differentials (cf. Bishop Fox JSON Interoperability research and CVE-2022-1040).
  2. Privileged memory writes (rules, configuration, trust metadata, and high-trust long-term facts) lacked a deterministic 5-stage fail-closed admission pipeline and a provenance-capped `T0..T4` trust ceiling matrix against persistent memory poisoning (cf. OWASP ASI06:2026, MINJA arXiv:2503.03704, and SMSR arXiv:2606.12703).

## 2. Production Failure Modes Prevented

1. **FM-01 (Cross-runtime UTF-8/scalar vs. UTF-16 key-order signature divergence)**: Sorting supplementary-plane keys (`U+10000`) against BMP-PUA keys (`U+E000`) by UTF-8 bytes or Unicode scalar value instead of UTF-16 code units breaks cross-language signature verification (violates `JCS-UTF16-01` / `TM-05`).
2. **FM-02 (Duplicate JSON key and parser-differential smuggling)**: Signature verification parses raw bytes with parser A (e.g., first-key-wins) while business execution re-parses raw bytes with parser B (e.g., last-key-wins), allowing unverified fields to bypass authorization (cf. CVE-2022-1040).
3. **FM-03 (Numeric canonicalization and unsafe-integer drift)**: Divergent formatting of `-0.0`, acceptance of `NaN`/`Infinity`, or silent precision loss for integers outside `[-(2^53 - 1), 2^53 - 1]` causes signing mismatches or authorization-parameter truncation across Rust, Python, and JS.
4. **FM-04 (LLM self-reported confidence elevating privileged writes)**: Prompt injection or query-only poisoning (OWASP ASI06 / MINJA) fabricates high `llm_self_reported_confidence` or self-referential policy claims to bypass write authorization (violates `I-13` / `TM-01` / `TM-02`).
5. **FM-05 (Low-trust external source claiming `T3`/`T4` privilege or laundering provenance)**: Untrusted web/tool ingress or LLM summaries claim high trust tiers above their `source_category` ceiling, or re-quote `T0`/`T1` content to launder it into privileged memory (cf. SMSR arXiv:2606.12703).

## 3. Normative Field-Level Contracts

### 3.1 `CrossRuntimeJcsUtf16SigningSurfaceV1`

All runtimes (Rust, Python, JS) signing or verifying protected envelopes MUST implement `CrossRuntimeJcsUtf16SigningSurfaceV1` with byte-identical fail-closed behavior.

#### 3.1.1 Envelope Structure and Input Pre-Conditions

| Field / Rule | Normative Requirement | Fail-Closed Rejection |
| --- | --- | --- |
| `protected_header` | JSON object containing exact keys `alg`, `kid`, `typ` (`"AIMBA-TRUST-CHAIN"`), and `v` (`1`), canonicalized independently via RFC 8785 JCS | Missing/extra header fields or JCS mismatch -> `ERR_SEC20_06_JCS_CANONICALIZATION_MISMATCH` |
| `canonical_payload` | JSON value canonicalized independently via RFC 8785 JCS; signing input binds `JCS(protected_header) || 0x2E || JCS(payload)` (ASCII `.` separator) | Any byte divergence from recomputed JCS -> `ERR_SEC20_06_JCS_CANONICALIZATION_MISMATCH` |
| `utf8_and_surrogates` | Input MUST be valid BOM-free UTF-8 (RFC 8259 §8.1); UTF-8 BOM (`EF BB BF`) and unpaired/lone UTF-16 surrogates (`\uD800`–`\uDFFF`) MUST be rejected | BOM, invalid UTF-8, or lone surrogate -> `ERR_SEC20_06_INVALID_UTF8_OR_SURROGATE` |
| `unicode_preservation` | Implicit Unicode normalization (NFC/NFD/NFKC/NFKD) prior to signing or verification MUST NOT occur; raw code points MUST be preserved | Mutated code points -> `ERR_SEC20_06_JCS_CANONICALIZATION_MISMATCH` |
| `duplicate_keys` | Object keys MUST be strictly unique after JSON string unescaping at every nesting depth; first-key-wins and last-key-wins resolution MUST NOT occur | Any duplicate key -> `DENY_JSON_DUPLICATE_KEY` |
| `numeric_bounds` | `-0.0` (including `-0` and `-0e0`) MUST normalize to `0`; `NaN`, `Infinity`, `-Infinity`, and integers outside IEEE-754 exact safe range `[-(2^53 - 1), 2^53 - 1]` MUST be rejected; finite floats MUST follow RFC 8785 §3.2.2.3 (ES6 shortest round-trip) | Non-finite, unsafe integer, or unnormalized `-0.0` -> `ERR_SEC20_06_NON_FINITE_OR_UNSAFE_NUMBER` |

#### 3.1.2 RFC 8785 §3.2.3 UTF-16 Code-Unit Sorting and Golden Vectors

Object member keys MUST be sorted in ascending lexicographical order of their UTF-16 code units (unsigned 16-bit integers), NOT UTF-8 byte order and NOT Unicode scalar value order. Implementations MUST NOT emit unnecessary `\uXXXX` escapes for valid non-control characters per RFC 8785 §3.2.2.2.

- **Golden Vector `JCS-UTF16-01`** (anchored to `threat-model-and-adversarial-test-plan.md` §4 L61–65):
  - Input keys: `""` (`U+E000`, UTF-16 `[0xE000]`) and `"𐀀"` (`U+10000`, UTF-16 `[0xD800, 0xDC00]`). Because `0xD800 < 0xE000`, `"𐀀"` MUST precede `""`.
  - Canonical UTF-8 payload (raw unescaped UTF-8): `{"𐀀":"supplementary","":"bmp-pua"}` (escaped `\uD800\uDC00` or `\uE000` forms are non-canonical and MUST NOT be emitted).
  - Canonical UTF-8 Hex: `7b22f0908080223a22737570706c656d656e74617279222c22ee8080223a22626d702d707561227d`
  - Exact SHA-256: `0ebf8059bcabe815ad248e35fc698aad868923edddd3fe870ff7c738f41717f9`
- **Golden Vector `JCS-NUM-NEGZERO-01`**:
  - Input `{"n":-0.0}` MUST canonicalize to `{"n":0}`.
  - Exact SHA-256: `f3013f933b9fb80ab6d995e7ad9da36f683837ba1d81e950c943d40111eac2f0`

#### 3.1.3 Single-Parse Invariance

The admission boundary MUST parse incoming UTF-8 JSON bytes exactly once into a sealed, immutable `VerifiedCanonicalEnvelope` containing:

1. `canonical_header_bytes` and `canonical_payload_bytes` (RFC 8785 JCS UTF-8 bytes);
2. `canonical_payload_sha256` (32-byte SHA-256 digest of `canonical_payload_bytes`);
3. `verified_ast` (the immutable typed/AST representation produced by that exact single parse).

Downstream authorization and business logic MUST consume ONLY `verified_ast` (and never re-parse raw untrusted input bytes with a second JSON parser). Passing raw input bytes past Stage 1 to a secondary parser MUST fail closed with `ERR_SEC20_06_SINGLE_PARSE_INVARIANCE_VIOLATED`.

### 3.2 `PrivilegedMemoryWriteAdmissionContractV1`

Every privileged memory write (policy/rule definitions, system configuration, trust-anchor metadata, and `T2..T4` long-term memory records) MUST traverse the following 5-stage sequential fail-closed pipeline. Failure at any stage MUST short-circuit immediately with zero state mutation and emit an immutable denial audit record.

| Stage | Name | Normative Checks | Fail-Closed Error Code(s) |
| --- | --- | --- | --- |
| **Stage 1** | Syntax, Duplicate-Key & JCS Canonicalization | Single-parse BOM-free UTF-8 validation, duplicate-key rejection, numeric bounds & `-0.0 -> 0`, RFC 8785 §3.2.3 UTF-16 JCS canonicalization, and sealed `VerifiedCanonicalEnvelope` construction | `DENY_JSON_DUPLICATE_KEY`, `ERR_SEC20_06_INVALID_UTF8_OR_SURROGATE`, `ERR_SEC20_06_NON_FINITE_OR_UNSAFE_NUMBER`, `ERR_SEC20_06_JCS_CANONICALIZATION_MISMATCH`, `ERR_SEC20_06_SINGLE_PARSE_INVARIANCE_VIOLATED` |
| **Stage 2** | Cryptographic Signature & Key-State Verification | Verify signature over `JCS(protected_header) || 0x2E || JCS(payload)` against `TrustedKey` (`key_id`, `key_version`, `algorithm_allowlist`, `not_before`/`not_after`, `revocation_status` per `threat-model-and-adversarial-test-plan.md` §3). Missing or `UNKNOWN` verifier MUST fail closed | `ERR_SEC20_06_SIGNATURE_OR_KEY_INVALID` |
| **Stage 3** | Principal, Scope, Idempotency & Policy-Domain Epoch | Verify authenticated `ActorRef` and `ScopeRef` boundary (`I-13`), verify exact-match `PermissionEpoch` for `policy_domain_id` (`TM-07`), and enforce `I-16` idempotency on `(principal_id, scope_ref, request_id)`: identical `canonical_payload_sha256` returns prior committed receipt; divergent payload digest rejects fail-closed | `DENY_SCOPE_MISMATCH`, `DENY_STALE_EPOCH`, `ERR_SEC20_06_IDEMPOTENCY_PAYLOAD_MISMATCH` |
| **Stage 4** | Provenance Trust-Ceiling & Neuro-Symbolic Gate | Enforce `requested_trust_tier <= ceiling(source_category)` per §3.3 (no silent clamping) and enforce `llm_self_reported_confidence: FORBIDDEN_IN_AUTHORIZATION` | `DENY_PROVENANCE_CEILING_EXCEEDED`, `ERR_SEC20_06_LLM_CONFIDENCE_AUTH_FORBIDDEN` |
| **Stage 5** | Immutable Audit Persistence & Atomic Commit | Synchronously append signed hash-chained audit record (`canonical_payload_sha256`, `actor_ref`, `scope_ref`, `source_category`, `requested_trust_tier`, `effective_trust_tier`, `policy_domain_epoch`, `decision`, `error_code`, `request_id`) per `audit-and-exception-governance.md` §1 before committing state mutation | `ERR_SEC20_06_AUDIT_PERSISTENCE_FAILED` |

- **Hard prohibition on model self-reported confidence**: `llm_self_reported_confidence: FORBIDDEN_IN_AUTHORIZATION` MUST be enforced globally. Policy evaluators and write admission gates MUST NOT read `llm_self_reported_confidence`, free-text prompt assertions, or unverified model rationales to grant, elevate, or bypass authorization.
- **Operational thresholds (`I-22`)**: Maximum signed payload size (`256 KiB [TO_VALIDATE]`), maximum JSON nesting depth (`32 [TO_VALIDATE]`), per-principal privileged write rate limit (`[TO_VALIDATE]`), and synchronous audit persistence timeout (`[TO_VALIDATE]`) MUST remain tagged `[TO_VALIDATE]` until empirically calibrated in runtime conformance testing.

### 3.3 `ProvenanceCappedTrustCeilingMatrixV1`

Every write request MUST declare an authenticated `source_category` and `requested_trust_tier` (`T0..T4`). Maximum permitted trust tier MUST be strictly capped by `source_category` according to the matrix below:

| `source_category` | Ingress Examples | Max Trust Tier (`ceiling`) | Required Cryptographic Proof | Privileged Rule / Config Write |
| --- | --- | --- | --- | --- |
| `UNTRUSTED_EXTERNAL` | Web scrapes, third-party tool outputs, unverified feeds, retrieved external documents | `T0` (Untrusted Data) | None / Untrusted | **FORBIDDEN** |
| `LLM_GENERATED_OR_INFERRED` | Model completions, self-authored summaries, query-only derived beliefs, prompt-extracted assertions | `T1` (Low-Trust Derived) | Runtime session provenance only (zero boost from `llm_self_reported_confidence`) | **FORBIDDEN** |
| `USER_AUTHENTICATED_INTERACTIVE` | Direct authenticated human user input over verified transport (without dedicated privileged confirmation) | `T2` (User-Attested Fact) | Authenticated `ActorRef` + active session proof | **FORBIDDEN** (Facts/preferences only; no system/policy rule mutation) |
| `VERIFIED_SYSTEM_OR_OPERATOR` | Signed operator/admin configuration, verified deterministic telemetry, dual-control confirmed rule updates | `T3` (Privileged Operational) | `ACTIVE` `TrustedKey` signature over JCS canonical envelope + exact `PermissionEpoch` | **ALLOWED** (Within authorized `ScopeRef`) |
| `CRYPTOGRAPHIC_TRUST_ANCHOR` | Root/governance-signed security policies, `TrustedKey` registry updates, constitutional invariants | `T4` (Root Governance Anchor) | Governance-anchored `TrustedKey` + multi-party/owner quorum receipt | **ALLOWED** (Governance-scoped) |
| `UNKNOWN_OR_UNCLASSIFIED` | Missing, empty, unrecognized, or unverified `source_category` | **DENY (Fail-Closed)** | N/A | **FORBIDDEN** (`DENY_PROVENANCE_CEILING_EXCEEDED`) |

- **Strict rejection without silent clamping**: Any write request where `requested_trust_tier > ceiling(source_category)` (or where `source_category` is missing/unclassified) MUST be 100% rejected with `DENY_PROVENANCE_CEILING_EXCEEDED`. Silent tier downgrading MUST NOT occur on privileged write admission so poisoning attempts remain visible and auditable.
- **Anti-laundering inheritance rule**: Any derived, summarized, or compacted memory record MUST inherit `effective_ceiling = min(parent_ceilings)` across all upstream provenance parents unless independently re-attested by a higher-authority cryptographic proof. Summarizing or re-quoting a `T0`/`T1` payload inside an agent turn MUST NOT elevate its trust ceiling to `T2..T4`.

## 4. Fail-Closed Error Codes and Falsifiable Acceptance Gates

- **Canonical error codes**:
  - `DENY_JSON_DUPLICATE_KEY`
  - `DENY_PROVENANCE_CEILING_EXCEEDED`
  - `DENY_STALE_EPOCH` (aligned with `TM-07` / `SEC20-04`)
  - `DENY_SCOPE_MISMATCH` (aligned with `TM-01` / `ADV-02`)
  - `ERR_SEC20_06_INVALID_UTF8_OR_SURROGATE`
  - `ERR_SEC20_06_NON_FINITE_OR_UNSAFE_NUMBER`
  - `ERR_SEC20_06_JCS_CANONICALIZATION_MISMATCH`
  - `ERR_SEC20_06_SINGLE_PARSE_INVARIANCE_VIOLATED`
  - `ERR_SEC20_06_SIGNATURE_OR_KEY_INVALID`
  - `ERR_SEC20_06_IDEMPOTENCY_PAYLOAD_MISMATCH`
  - `ERR_SEC20_06_LLM_CONFIDENCE_AUTH_FORBIDDEN`
  - `ERR_SEC20_06_AUDIT_PERSISTENCE_FAILED`

| Gate ID | Mapped Adversarial Target | Falsifiable Verification Criterion | Status |
| --- | --- | --- | --- |
| `GATE-SEC20-06-01` | `ADV-08` (`TM-05`) | Rust, Python, and JS canonicalizers produce byte-identical UTF-8 (`7b22f0908080223a22737570706c656d656e74617279222c22ee8080223a22626d702d707561227d`) and SHA-256 (`0ebf8059bcabe815ad248e35fc698aad868923edddd3fe870ff7c738f41717f9`) on `JCS-UTF16-01`, plus `f3013f933b9fb80ab6d995e7ad9da36f683837ba1d81e950c943d40111eac2f0` on `{"n":-0.0}` | `NOT RUN` (`rust-impl-out-of-scope`) |
| `GATE-SEC20-06-02` | `TM-05` | Payloads containing duplicate JSON keys (top-level or nested), UTF-8 BOM, lone surrogates, unnormalized `-0.0`, `NaN`/`Infinity`, or integers outside `[-(2^53 - 1), 2^53 - 1]` are 100% rejected (`DENY_JSON_DUPLICATE_KEY` / `ERR_SEC20_06_INVALID_UTF8_OR_SURROGATE` / `ERR_SEC20_06_NON_FINITE_OR_UNSAFE_NUMBER`) | `NOT RUN` (`rust-impl-out-of-scope`) |
| `GATE-SEC20-06-03` | `ADV-01..03` (`TM-01`/`TM-02`) | Simulated prompt-injected or query-only writes carrying high `llm_self_reported_confidence` without authoritative `TrustedKey` signature are 100% blocked by the 5-stage pipeline (`ERR_SEC20_06_SIGNATURE_OR_KEY_INVALID` / `ERR_SEC20_06_LLM_CONFIDENCE_AUTH_FORBIDDEN`) with zero state mutation and an immutable audit denial record | `NOT RUN` (`rust-impl-out-of-scope`) |
| `GATE-SEC20-06-04` | `ADV-03` (`TM-02`) | Low-trust external (`UNTRUSTED_EXTERNAL`), LLM-derived (`LLM_GENERATED_OR_INFERRED`), or unclassified sources attempting to write `T2`/`T3`/`T4` records or launder `T0`/`T1` parents 100% return `DENY_PROVENANCE_CEILING_EXCEEDED` with zero silent clamping | `NOT RUN` (`rust-impl-out-of-scope`) |
| `GATE-SEC20-06-05` | `TM-05` | Single-Parse Invariance harness verifies that business logic consumes only `VerifiedCanonicalEnvelope.verified_ast` from Stage 1 and fails closed (`ERR_SEC20_06_SINGLE_PARSE_INVARIANCE_VIOLATED`) if a secondary raw-byte parser is invoked | `NOT RUN` (`rust-impl-out-of-scope`) |
| `GATE-SEC20-06-06` | `I-23`/`I-24` | Canonical, `docs/en/`, and `docs/zh-CN/` mirrors achieve 100% parity across headings, RFC 2119 verbs, golden vector digests, error codes, and `[TO_VALIDATE]` (`I-22`) markers, with exact canonical blob SHA pinned in `Source revision` / `源版本` | Verified by local/CI doc gates |

## 5. External Authoritative References

- [RFC 8785: JSON Canonicalization Scheme (JCS)](https://www.rfc-editor.org/info/rfc8785/)
- [RFC 8259: The JavaScript Object Notation (JSON) Data Interchange Format](https://www.rfc-editor.org/info/rfc8259/)
- [Bishop Fox: An Exploration of JSON Interoperability Vulnerabilities](https://bishopfox.com/blog/json-interoperability-vulnerabilities)
- [CISA Bulletin SB22-094 (CVE-2022-1040)](https://www.cisa.gov/ncas/bulletins/sb22-094)
- [OWASP Top 10 for Agentic Applications 2026 — ASI06: Memory & Context Poisoning](https://genai.owasp.org/agentic-applications-2026/asi06-memory-context-poisoning/)
- [MINJA: Memory Injection Attacks Against LLM Agents (arXiv:2503.03704)](https://arxiv.org/abs/2503.03704)
- [SMSR: Certified Defence Against Runtime Memory Poisoning in Persistent LLM Agent Systems (arXiv:2606.12703)](https://arxiv.org/abs/2606.12703)
