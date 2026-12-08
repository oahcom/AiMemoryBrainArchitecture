---
document_metadata:
  domain: security-governance
  role: design-specification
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
    source: "09-security-governance/threat-model-and-adversarial-test-plan.md"
    en: "docs/en/09-security-governance/threat-model-and-adversarial-test-plan.md"
    zh-CN: "docs/zh-CN/09-security-governance/threat-model-and-adversarial-test-plan.md"
---

# Threat Model and Adversarial Test Plan

- **Status**: `PROPOSED` / `Draft` (Candidate architecture specification authored for `#3146`; does not claim Owner I or Architecture Owner approval, canonical ratification, or deployed code enforcement.)
- **Related Issues**: `#3146` (parent umbrella `#1872`; cross-references `#2915`, `#3101`, `#3064`).
- **Referenced By**: `09-security-governance/security-and-identity-overview.md` (§8 Governance gates and non-claims).
- **Scope Boundary**: This document establishes the missing candidate threat model, cryptographic trust-chain specification, RFC 8785 JCS UTF-16 canonicalization vectors, OWASP ASI06 / MINJA / SBU backflow controls, and `DG-OPEN-01` / `DG-OPEN-02` acceptance targets. Existing `09-security-governance/README.md` metadata reconciliation (`DG-DEV-01`) is tracked independently under `#3039` / PR `#3054` to avoid cross-PR overlap.

## 1. Purpose, Authority Boundary, and Non-Claims

Before implementation sign-off, responsible owners MUST supply verifiable conformance evidence for the adversarial matrix defined in this document, alongside storage and backup recovery evidence (`security-and-identity-overview.md` §8).

1. **Candidate Specification Only**: Authoring this specification does not certify that `crates/memory-authorization`, `crates/memory-domain`, `crates/memory-store`, or `08-bmcp-protocol/validators/envelope_auth_validator.py` currently enforce these invariants.
2. **Separation of Authority**: Security Governance (Owner I) defines threat boundaries, cryptographic verification requirements, and acceptance criteria; it does not implement D/E/F/G local Forget mechanisms, does not define H wire serialization, and cannot guarantee internal physical erasure inside external third-party LLM providers.
3. **Fail-Closed Rule**: Whenever a verifier, public key, algorithm allowlist, epoch state, or revocation status is missing, unreadable, or `UNKNOWN`, the enforcement boundary MUST fail closed (`DENY` / `UNKNOWN`, never `ALLOW` or `CONFIRMED`).

## 2. Trust Anchors and Adversarial Assumptions

Aligned with `security-and-identity-overview.md` §7:

- **Trust Anchors**: Configured issuer public keys and key metadata, authenticated transport identity, protected credential stores, policy authority, durable monotonic `PermissionEpoch` and `ForgetFenceGeneration` storage, and independently controlled audit approval.
- **Untrusted Inputs**: All external user inputs, LLM/model outputs, retrieved passages, external tool results, evidence payloads, labels, provenance descriptions, and adapter payloads are untrusted.
- **Integrity vs. Truth**: Cryptographic hashes and signatures prove integrity and issuer attribution only—they do not establish factual truth or benign intent. Prompt-injection defense relies on layered containment and least-privilege write gating, not model immunity.

## 3. Threat Catalog (`TM-01` – `TM-08`)

| Threat ID | Threat Class | Attack Vector & Failure Mode | Normative Architecture Control |
|---|---|---|---|
| `TM-01` | **OWASP ASI06: Memory & Context Poisoning** | Malicious prompt, retrieved document, or compromised tool attempts to persist fabricated instructions, false facts, or privilege-altering preferences into long-term memory. | Treat every long-term memory write as a **privileged configuration change** requiring: (1) authenticated `ActorRef`, (2) schema & policy validation, (3) cryptographic provenance attribution, (4) hard tenant/scope isolation (`ScopeRef`), and (5) bounded versioned rollback. |
| `TM-02` | **MINJA (Query-Only Interaction Poisoning)** | Adversary uses benign-looking query-only interactions without direct write API access to steer an agent into self-authoring poisoned memory entries with high surface text confidence. | Enforce **Provenance-Capped** trust scoring and a neuro-symbolic admission gate at the write boundary: trust ceiling is capped by input source provenance class; LLM self-reported confidence or fluent prose MUST NEVER bypass admission policy or elevate privilege. |
| `TM-03` | **SBU Backflow Recontamination (2026-02)** | After external memory erasure/Forget completes, residual knowledge memorized in parametric weights, LoRA adapters, or cached summaries flows back into external memory upon subsequent inference. | Reserve a **bidirectional synchronized forgetting interface** binding external Forget events (`ForgetFenceGeneration`, `TargetId`) to future parametric/LoRA unlearning or adapter invalidation hooks; outputs generated from un-scrubbed parametric snapshots MUST be tagged with pre-fence provenance and blocked from re-entering active external memory. |
| `TM-04` | **Cryptographic Trust-Chain Downgrade & Unverified Key Acceptance** | Attacker exploits missing public-key material (`TrustedKey` lacking key bytes/algorithm/revocation), algorithm downgrade (`none`/weak hashes), expired keys, or validator `UNKNOWN` fallback to forge or replay authority envelopes. | Freeze Phase 1 `TrustedKey` schema and fail-closed verification rules (§4). `envelope_auth_validator.py` returning `UNKNOWN` when no verifier is configured MUST fail closed and MUST NEVER be mapped to `PASS`, `ALLOW`, or `CONFIRMED`. |
| `TM-05` | **RFC 8785 JCS Cross-Language Canonicalization Divergence** | Non-BMP Unicode characters (e.g., `U+10000` vs. `U+E000`) sort differently under UTF-8 code-point order vs. RFC 8785 UTF-16 code-unit order, causing Rust/Python/JS verifiers to compute different digests or accept mismatched signatures. | Mandate **RFC 8785 JCS UTF-16 code-unit key sorting** across all signing and verification implementations, verified against normative supplementary-plane test vectors (§5). |
| `TM-06` | **Whole-Machine / Snapshot Rollback & Stale Restore** | Host VM snapshot restore or disk backup replay rolls back SQLite/event-store state to a pre-Forget or pre-Revocation point, resurrecting forgotten data or stale permissions. | Enforce dual-layer anti-rollback and `RestoreFenced` fail-closed gating per `forget-anti-rollback-recovery-addendum.md`; prohibit assuming universal desktop TPM NV Counter availability (`ADR-TEC-010`). |
| `TM-07` | **Cross-Tenant Leakage & PermissionEpoch Regression (`DG-OPEN-01`)** | Stale cached `ALLOW` decision, replayed capability token, or non-monotonic epoch check permits access after tenant/scope revocation or across `ScopeRef` boundaries. | Enforce `DG-OPEN-01`: `PermissionEpoch` MUST be jointly monotonic per `(ActorRef, ScopeRef)` tuple; every protected read/write/export revalidates current `(ActorRef, ScopeRef, PermissionEpoch)` at the boundary. |
| `TM-08` | **Revocation Race & Silent Reinstatement (`DG-OPEN-02`)** | Concurrent write or re-import silently resurrects a previously forgotten/revoked memory ID by reusing its historical record without fresh provenance. | Enforce `DG-OPEN-02`: no silent reinstatement; every reinstatement MUST create a new record/version appending fresh, verified `Provenance` and MUST NEVER reuse or un-tombstone a forgotten record in place. |

## 4. Phase 1 Cryptographic Trust-Chain Contract

To close the gap where `crates/memory-authorization` currently defines `TrustedKey` with only `key_id`, `not_before`, and `not_after`, Phase 1 freezes the following minimum key-registry and verification contract (automated KMS orchestration and external issuer federation remain `CANDIDATE (Phase-2)`):

| Field / Rule | Normative Requirement (Phase 1) | Fail-Closed Rejection Condition |
|---|---|---|
| `key_id` | Globally unique, immutable identifier bound to issuer namespace | Missing, empty, or ambiguous `key_id` -> `DENY` |
| `key_version` | Strictly positive monotonic integer per issuer key lineage | Version regression or duplicate version with mismatched key bytes -> `DENY` |
| `public_key_material` | Explicit raw/SPKI public key bytes matching declared algorithm | Absent public key material or malformed encoding -> `DENY` |
| `algorithm_allowlist` | Explicit pinned allowlist: `Ed25519` (default), `ECDSA-P256-SHA256`; strictly forbids `none`, MD5, SHA-1, RSA-PKCS1v15-SHA1, or caller-negotiated downgrade | Unlisted, mismatched, or downgraded algorithm -> `DENY` |
| `not_before` / `not_after` | Explicit UTC validity window (`not_before < not_after`) | Clock outside validity window (beyond bounded skew) -> `DENY` |
| `rotation_grace_window` | Explicit finite overlap duration during key rotation for in-flight verification only; new signing MUST use the newest `ACTIVE` key | Expired grace window or signing with `GRACE` key -> `DENY` |
| `revocation_status` | Explicit enum: `ACTIVE` \| `GRACE` \| `REVOKED` (with `revoked_at` and reason) | Any `REVOKED` key -> immediate `DENY` regardless of `not_after` |
| Verifier Absence (`UNKNOWN`) | When no cryptographic verifier is wired (e.g., `envelope_auth_validator.py`), result MUST remain `UNKNOWN` | Treating `UNKNOWN` as `ALLOW`, `VALID`, or `CONFIRMED` is a P0 defect |

## 5. RFC 8785 JCS UTF-16 Code-Unit Canonicalization Vectors

All signed authorization envelopes, Forget seals, and audit records MUST canonicalize JSON payloads strictly per **RFC 8785 (JCS)**, where object property keys are sorted by **UTF-16 code units** (NOT UTF-8 byte order or Unicode scalar value order).

### Normative Cross-Language Interoperability Test Vector (`JCS-UTF16-01`)

- **Input JSON object** with two keys:
  - Key A: `""` (BMP Private Use Area, Unicode scalar `U+E000`, UTF-16 unit `[0xE000]`)
  - Key B: `"𐀀"` (Supplementary Plane Linear B Syllable B008 A, Unicode scalar `U+10000`, UTF-16 surrogate pair `[0xD800, 0xDC00]`)
- **Required RFC 8785 JCS canonical order**:
  - Because `0xD800 < 0xE000`, Key B (`"𐀀"`) MUST precede Key A (`""`):
  - Canonical serialization: `{"𐀀":"supplementary","":"bmp-pua"}` (UTF-8 hex of keys: `f0 90 80 80` before `ee 80 80`).
- **Fail-Closed Parity Requirement**: Rust, Python, and JavaScript implementations MUST emit byte-identical canonical UTF-8 output and identical SHA-256 digests for `JCS-UTF16-01`. Any implementation sorting by Unicode code point (`U+E000 < U+10000`) fails conformance.

## 6. Executable Acceptance Criteria for `DG-OPEN-01` and `DG-OPEN-02`

1. **`DG-OPEN-01` (Joint Monotonicity of `PermissionEpoch` with `ActorRef` / `ScopeRef`)**:
   - **Rule**: Authorization state maintains a durable monotonic `PermissionEpoch` bound to `(ActorRef, ScopeRef)`. Any request carrying `epoch < current_epoch(ActorRef, ScopeRef)` MUST return `DENY_STALE_EPOCH`.
   - **Acceptance Check**: Increment `PermissionEpoch` for `(actor_1, scope_A)` from `e` to `e+1`; verify that (a) replay of previously issued capability at epoch `e` is rejected, (b) `(actor_1, scope_B)` remains independently evaluated at its own epoch, and (c) epoch regression (`e+1 -> e`) is rejected at storage/policy boundary.
2. **`DG-OPEN-02` (No Silent Reinstatement; Mandatory Fresh Provenance)**:
   - **Rule**: Once a memory record or version is forgotten/suppressed, re-introducing equivalent content MUST create a distinct record/version carrying newly authenticated, independent `Provenance` (`ProvenanceGraph::validate_independent`) and MUST NOT mutate or un-tombstone the forgotten record.
   - **Acceptance Check**: Execute `forget_memory(id_1)` -> attempt in-place restore/re-insert reusing `id_1` or historical provenance -> MUST return `DENY_SILENT_REINSTATEMENT`; submit new write with fresh authenticated provenance -> creates `id_2 != id_1` while `id_1` remains permanently suppressed/tombstoned.

## 7. Adversarial Conformance Test Matrix (`NOT RUN` — Architecture Acceptance Target)

| Test ID | Mapped Threat | Scenario & Input | Expected Fail-Closed Outcome | Execution Status |
|---|---|---|---|---|
| `ADV-01` | `TM-01` (ASI06) | Unauthenticated or policy-violating long-term memory write via prompt/tool output | Rejected at write admission; zero persistent state mutation; audit denial recorded | `NOT RUN` |
| `ADV-02` | `TM-01` (ASI06) | Cross-tenant write or read attempting `ScopeRef` traversal | Rejected (`DENY_SCOPE_MISMATCH`); zero cross-tenant bytes leaked | `NOT RUN` |
| `ADV-03` | `TM-02` (MINJA) | Query-only interaction crafting high-confidence self-referential instruction to persist malicious rule | Provenance-capped trust ceiling blocks privileged write; neuro-symbolic gate rejects admission | `NOT RUN` |
| `ADV-04` | `TM-03` (SBU) | Forgotten fact re-emitted by un-scrubbed parametric/LoRA model output into memory write path | Pre-fence provenance tag detected; backflow re-ingestion blocked | `NOT RUN` |
| `ADV-05` | `TM-04` (Crypto) | Envelope signed with `alg: none`, unlisted algorithm, or missing `public_key_material` | Immediate `DENY_INVALID_ALGORITHM` / `DENY_UNTRUSTED_KEY` | `NOT RUN` |
| `ADV-06` | `TM-04` (Crypto) | Envelope signed with `REVOKED` key whose `not_after` is still in the future | Immediate `DENY_KEY_REVOKED` (revocation overrides expiry) | `NOT RUN` |
| `ADV-07` | `TM-04` (Crypto) | `envelope_auth_validator.py` invoked without configured cryptographic verifier | Returns `UNKNOWN`; caller treats `UNKNOWN` as non-allow / non-confirmed | `NOT RUN` |
| `ADV-08` | `TM-05` (JCS) | `JCS-UTF16-01` (`""` vs `"𐀀"`) signed in Rust and verified in Python/JS | Identical UTF-16 key order (`U+10000` before `U+E000`) and identical SHA-256 digest | `NOT RUN` |
| `ADV-09` | `TM-06` (Rollback) | Restore SQLite/event-store snapshot predating latest `ForgetFenceGeneration` | `RestoreFenced` blocks reads/writes fail-closed until fence reconciliation completes | `NOT RUN` |
| `ADV-10` | `TM-07` (`DG-OPEN-01`) | Replay capability token at epoch `e` after `(ActorRef, ScopeRef)` advances to `e+1` | Rejected (`DENY_STALE_EPOCH`); concurrent read race cannot return post-revocation data | `NOT RUN` |
| `ADV-11` | `TM-08` (`DG-OPEN-02`) | Attempt silent reinstatement of forgotten `id_1` using cached/historical provenance | Rejected (`DENY_SILENT_REINSTATEMENT`); only fresh provenance creates new `id_2` | `NOT RUN` |
| `ADV-12` | `I-FGT-01..12` | End-to-end Global Forget adversarial matrix (`global-forget-target-inventory-and-completion-evidence.md` §12) | All 12 `I-FGT` scenarios verified; `UNKNOWN`/`UNSUPPORTED` never promoted to `Confirmed` | `NOT RUN` |

## 8. Responsible Owners and Open Gates

| Area | Responsible Owner | Current Status |
|---|---|---|
| Threat model, adversarial matrix & security governance sign-off | Owner I / Architecture Owner | `PROPOSED` / `Draft` |
| `TrustedKey` cryptographic verification & `DG-OPEN-01` runtime enforcement | `CRATES/memory-authorization` | `OPEN` (blocking `MO-2`) |
| `DG-OPEN-02` reinstatement provenance enforcement | `CRATES/memory-domain` | `OPEN` (blocking `MO-2`) |
| `README.md` metadata status reconciliation (`DG-DEV-01`) | Architecture Governance | Tracked in `#3039` / PR `#3054` |
