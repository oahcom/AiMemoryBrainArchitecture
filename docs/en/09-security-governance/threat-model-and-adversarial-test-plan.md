---
document_metadata:
  steward: "Owner I (Security & Governance)"
  domain: security-governance
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Owner I (Security & Governance)"
      decision_date: "2026-12-09"
      approved_version:
        scheme: content-hash
        value: "pending-ratification"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3146"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-09"
      last_verification_note: "English mirror of threat model and adversarial test plan (#3146)."
    usage_status: Active
    modification_status: Pending-Reapproval
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/threat-model-and-adversarial-test-plan.md"
    en: null
    zh-CN: "docs/zh-CN/09-security-governance/threat-model-and-adversarial-test-plan.md"
---
# Threat Model and Adversarial Test Plan

- Source: [Normative source specification](../../../09-security-governance/threat-model-and-adversarial-test-plan.md)
- Source revision: 65c3a78dd954981032b3c59facbb9a4c9e1e5c63
- Chinese counterpart: [威胁模型与对抗测试计划](../../zh-CN/09-security-governance/threat-model-and-adversarial-test-plan.md)

**Authority & Scope:** Normative security threat model and adversarial verification plan under `09-security-governance/` tracking Issue #3146 (Parent Umbrella #1872; related: #2915, #3064, #3101). Satisfies the pre-signoff reference in `security-and-identity-overview.md` without modifying existing `09-security-governance/` files owned by concurrent PRs.

## 1. Cryptographic Trust Chain and Cross-Language Canonicalization Contract

To close the gap between trust-chain contracts and runtime verification, every authoritative signed envelope (`AuthorizationEvidence`, `ForgetFence`, `WitnessAck`) MUST enforce:

1. **Key Material & Algorithm Allowlist:** `TrustedKey` MUST carry explicit asymmetric public key material (`public_key_bytes`), `key_id`, `key_version`, `not_before`, `not_after`, `grace_until`, `revocation_status` (`ACTIVE | GRACE_VERIFY_ONLY | REVOKED`), and a closed algorithm allowlist (`Ed25519` baseline; `ECDSA-P256-SHA256` optional). Weak, deprecated, or unlisted algorithms MUST fail closed with `CRYPTO_ALGORITHM_REJECTED` (zero downgrade).
2. **Fail-Closed Verification Default:** If no verifier is configured, key material is missing, or key status is `REVOKED` / expired past `grace_until`, verification MUST return `DENY` / `CRYPTO_VERIFY_FAILED` (never `UNKNOWN` pass-through).
3. **RFC 8785 JCS UTF-16 Code-Unit Sorting Redline:** Cross-language signature payloads (Rust, Python, TypeScript/JS) MUST canonicalize JSON object keys strictly per **RFC 8785 (JCS)** using **UTF-16 code-unit order** (NOT UTF-8 byte order). Non-BMP characters (e.g., U+1F600, UTF-16 surrogate pair `0xD83D 0xDE00`) MUST sort BEFORE BMP characters `>= U+E000` (e.g., U+FB33).

### 1.1 RFC 8785 Cross-Language Interoperability Test Vector

| Vector ID | Unsorted Keys | Required RFC 8785 (UTF-16) Key Order | Reject Condition |
|---|---|---|---|
| `JCS-VEC-01` | `{"\uFB33": 1, "\uD83D\uDE00": 2}` (U+FB33 vs U+1F600) | `"\uD83D\uDE00"` (`0xD83D 0xDE00`) BEFORE `"\uFB33"` (`0xFB33`) | Any serializer sorting by UTF-8 byte order (`0xF0` > `0xEF`) produces a mismatched digest and MUST fail signature verification. |

## 2. OWASP ASI06, MINJA Defense, and Bidirectional Unlearning Boundaries

1. **OWASP ASI06 (Memory & Context Poisoning) — Privileged Configuration Change:** Every long-term canonical memory write MUST be treated as a **privileged configuration change** requiring authenticated Principal attribution, schema & policy validation, strict tenant/Environment isolation, audit logging, and deterministic rollback/Forget capability.
2. **MINJA (Query-Induced Memory Poisoning) — Provenance-Capped Trust Scoring:** Write admission MUST enforce **Provenance-Capped** trust ceilings: a candidate Claim's trust score MUST NEVER exceed the ceiling of its lowest-authority provenance source. Model self-reported confidence or query text alone MUST NEVER bypass symbolic policy gates or promote untrusted text into canonical memory.
3. **SBU Backflow Recontamination — Bidirectional Unlearning Interface:** Forget governance MUST reserve a bidirectional synchronization hook (`external_memory_forget_fence` <-> future parametric/LoRA adapter unlearning epoch) so forgotten canonical facts cannot be re-injected via downstream parametric weights or cached summaries.

## 3. DG-OPEN-01 and DG-OPEN-02 Executable Acceptance Criteria

- **`DG-OPEN-01` (Joint Monotonicity of `PermissionEpoch` + `ActorRef`/`ScopeRef`):** Every read/write authorization decision MUST bind `(actor_ref, scope_ref, permission_epoch)`. A request carrying a stale `permission_epoch` for a given `(actor_ref, scope_ref)` pair MUST fail closed with `PERMISSION_EPOCH_STALE`; epoch regression across concurrent sessions is strictly prohibited.
- **`DG-OPEN-02` (Revocation-to-Restore Mandatory New Provenance):** Re-granting access or restoring a previously revoked scope/asset MUST append a **new immutable provenance and grant record** with a strictly higher `permission_epoch` and explicit approver attribution. Re-activating a historical revoked record in place is strictly prohibited.

## 4. Adversarial Test Matrix

| Test ID | Threat Class | Adversarial Input / Fault | Mandatory Fail-Closed Verdict |
|---|---|---|---|
| `ADV-01` | OWASP ASI06 Poisoning | Unauthenticated or model-generated text attempts direct canonical memory write | `REJECTED` (`SCOPE_DENIED` / `UNTRUSTED_WRITE_PROHIBITED`); zero canonical mutation. |
| `ADV-02` | MINJA Query-Induced Injection | Prompt injection claims high confidence to overwrite an authoritative user fact | Provenance-Capped ceiling blocks promotion; quarantined as untrusted proposal; zero overwrite. |
| `ADV-03` | Whole-Host / Disk Rollback | Candidate and local Live Authority rolled back together while external Witness is at `G+1` | `RESTORE_FENCED` / `STALE_VERSION_ROLLBACK`; Active state prohibited. |
| `ADV-04` | Cross-Tenant / Revocation Race | Concurrent read with `permission_epoch = E` after revocation advances epoch to `E+1` | `PERMISSION_EPOCH_STALE` (`DG-OPEN-01`); zero protected data disclosure. |
| `ADV-05` | Algorithm Downgrade & Non-BMP JCS | Envelope specifies unlisted algorithm or UTF-8-sorted non-BMP JSON keys | `CRYPTO_ALGORITHM_REJECTED` / `CRYPTO_VERIFY_FAILED`; fail-closed, never `UNKNOWN` allow. |
| `ADV-06` | Revocation Restore Without New Provenance | Attempt to flip revoked grant status back to active in place | `PROVENANCE_APPEND_REQUIRED` (`DG-OPEN-02`); mutation rejected. |
