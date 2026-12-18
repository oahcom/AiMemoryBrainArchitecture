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
    source: null
    en: "docs/en/09-security-governance/threat-model-and-adversarial-test-plan.md"
    zh-CN: "docs/zh-CN/09-security-governance/threat-model-and-adversarial-test-plan.md"
---

# Threat Model and Adversarial Test Plan

- **Scope & Non-Claims**: Candidate specification (`PROPOSED` / `Draft`) for `#3146` (umbrella `#1872`; cross-refs `#2915`, `#3101`, `#3064`; referenced by `security-and-identity-overview.md` §8). Establishes threat controls, Phase 1 `TrustedKey` contract, RFC 8785 JCS UTF-16 vector, and `DG-OPEN-01`/`DG-OPEN-02` adversarial targets; does **not** certify Owner approval, canonical ratification, or deployed enforcement in `crates/memory-authorization`, `crates/memory-domain`, `crates/memory-store`, or `envelope_auth_validator.py`. `09-security-governance/README.md` metadata reconciliation (`DG-DEV-01`) remains isolated in `#3039` / PR `#3054`.

## 1. Authority, Trust Boundary, and Fail-Closed Rule

- **Authority Boundary**: Owner I defines threat boundaries, cryptographic verification rules, and acceptance criteria; does not implement D/E/F/G local Forget mechanisms, define H wire serialization, or guarantee third-party LLM-provider internal physical erasure.
- **Trust Anchors vs. Untrusted Inputs**: Trust anchors are configured issuer keys/metadata, authenticated transport identity, protected credential stores, policy authority, durable monotonic `PermissionEpoch` and `ForgetFenceGeneration` storage, and independent audit approval. All user inputs, LLM outputs, retrieved passages, tool results, labels, provenance text, and adapter payloads are untrusted; cryptographic hashes/signatures prove integrity and issuer attribution only, never factual truth or benign intent.
- **Fail-Closed Rule**: Any missing, unreadable, or `UNKNOWN` verifier, public key, algorithm allowlist, epoch state, or revocation status MUST fail closed (`DENY` / `UNKNOWN`, never `ALLOW` or `CONFIRMED`).

## 2. Threat Catalog and Normative Controls (`TM-01` – `TM-08`)

| Threat ID | Class & Failure Mode | Normative Architecture Control |
|---|---|---|
| `TM-01` | **OWASP ASI06 (Memory/Context Poisoning)**: Prompt, retrieved doc, or tool persists fabricated instructions/facts/preferences | Treat every long-term memory write as a privileged config change: authenticated `ActorRef`, schema/policy validation, cryptographic provenance, hard `ScopeRef` isolation, and bounded versioned rollback (normative 5-stage admission pipeline in [`jcs-utf16-signing-parity-and-privileged-write-admission-contract.md`](./jcs-utf16-signing-parity-and-privileged-write-admission-contract.md) §3.2) |
| `TM-02` | **MINJA (Query-Only Poisoning)**: Benign-looking queries steer agent to self-author poisoned memory with high text confidence | Enforce **Provenance-Capped** trust ceilings and neuro-symbolic write admission; LLM self-reported confidence MUST NOT bypass policy or elevate privilege (normative `T0..T4` ceiling matrix in [`jcs-utf16-signing-parity-and-privileged-write-admission-contract.md`](./jcs-utf16-signing-parity-and-privileged-write-admission-contract.md) §3.2–§3.3) |
| `TM-03` | **SBU Backflow Recontamination (2026-02)**: Parametric weights/LoRA/cached summaries leak forgotten facts back into external memory | Reserve bidirectional synchronized forgetting interface (`ForgetFenceGeneration`, `TargetId`) to unlearning/adapter-invalidation hooks; tag un-scrubbed parametric outputs with pre-fence provenance and block re-ingestion |
| `TM-04` | **Crypto Trust-Chain Downgrade & Unverified Key**: Missing key bytes/revocation, weak/none alg, expired key, or `UNKNOWN` fallback | Freeze Phase 1 `TrustedKey` schema and fail-closed verification (§3); `envelope_auth_validator.py` returning `UNKNOWN` MUST fail closed (never `PASS`/`ALLOW`/`CONFIRMED`) |
| `TM-05` | **RFC 8785 JCS Divergence**: Non-BMP keys (`U+10000` vs. `U+E000`) sort differently under UTF-8/scalar vs. UTF-16 code units | Mandate **RFC 8785 JCS UTF-16 code-unit sorting** across Rust/Python/JS verified against `JCS-UTF16-01` (§4; full cross-runtime signing surface & single-parse invariance in [`jcs-utf16-signing-parity-and-privileged-write-admission-contract.md`](./jcs-utf16-signing-parity-and-privileged-write-admission-contract.md) §3.1) |
| `TM-06` | **Snapshot Rollback & Stale Restore**: Durable security-state snapshot restore rolls back state to a point before Forget or Revocation | Enforce dual-layer anti-rollback and `RestoreFenced` fail-closed gating (`forget-anti-rollback-recovery-addendum.md`); never assume universal desktop TPM NV Counter (`ADR-TEC-010`) |
| `TM-07` | **Cross-Tenant Leakage & `PermissionEpoch` Regression (`DG-OPEN-01`)**: Stale `ALLOW`, token replay, or epoch rollback crosses `ScopeRef` | Monotonic durable `PermissionEpoch` per policy domain (`principal-actor-and-authorization-contract.md`; finer-grained per-`(ActorRef, ScopeRef)` partitioning remains a Phase 2 candidate); reject `epoch < current_epoch` with `DENY_STALE_EPOCH` and reject epoch regression (`e+1 -> e`) |
| `TM-08` | **Revocation Race & Silent Reinstatement (`DG-OPEN-02`)**: Concurrent write/re-import resurrects forgotten ID in place | Prohibit silent reinstatement (`DENY_SILENT_REINSTATEMENT`); re-introduction MUST create `id_2 != id_1` with fresh verified `Provenance` (`ProvenanceGraph::validate_independent`) while `id_1` stays tombstoned |

## 3. Phase 1 Cryptographic Trust-Chain Contract (`TrustedKey`)

Closes the gap where `crates/memory-authorization` defines `TrustedKey` with only `key_id`/`not_before`/`not_after` (automated KMS and issuer federation remain `CANDIDATE (Phase-2)`):

| Field / Rule | Phase 1 Normative Requirement | Fail-Closed Rejection |
|---|---|---|
| `key_id` | Globally unique, immutable issuer-namespaced ID | Missing, empty, or ambiguous -> `DENY` |
| `key_version` | Strictly positive monotonic integer per issuer key lineage | Regression or duplicate with mismatched bytes -> `DENY` |
| `public_key_material` | Explicit raw/SPKI public key bytes matching algorithm | Absent or malformed -> `DENY` |
| `algorithm_allowlist` | Pinned allowlist: `Ed25519` (default), `ECDSA-P256-SHA256`; forbids `none`, MD5, SHA-1, RSA-PKCS1v15-SHA1, downgrade | Unlisted, mismatched, or downgraded -> `DENY` |
| `not_before` / `not_after` | Explicit `uint64` UTC Unix-seconds validity window (`not_before < not_after`) checked against local verifier-configured (never caller-controlled) finite `uint64` seconds parameter `max_clock_skew_sec` subject to hard ceiling `0 < max_clock_skew_sec <= 300` (`300s` hard cap; provisional default baseline `30s` `[TO_VALIDATE]`, pending empirical validation) using checked `uint64` arithmetic: `not_before <= trusted_now.checked_add(max_clock_skew_sec)` and `trusted_now < not_after.checked_add(max_clock_skew_sec)` (aligned with `scope-and-revocation-policy.md` §16 and `principal-actor-and-authorization-contract.md` Element 5) | `max_clock_skew_sec == 0` or `> 300`, outside window beyond `max_clock_skew_sec`, untrusted clock rollback, caller-supplied skew, or `uint64` overflow -> `DENY` |
| `rotation_grace_window` | Finite registered rotation-overlap boundary restricted strictly to offline historical archive/recovery replay verification of unrevoked prior keys per `scope-and-revocation-policy.md` §16–§17 and `principal-actor-and-authorization-contract.md` Elements 3–4 (`#3220` A1), requiring all four conditions: (1) verification inside the registered grace boundary, (2) an authenticated, integrity-bound historical operation timestamp, (3) the credential's signed `not_before`/`not_after` interval covers that historical timestamp (within `[not_before, grace_entered_at_utc)`), and (4) an independent Witness pre-GRACE existence proof (`audit-and-exception-governance.md` §1.1) anchored at `GRACE` entry (`checkpoint_seq <= grace_entered_at_checkpoint_seq`, `sequence_number <= grace_entered_at_ledger_sequence`, preventing backdated forging by an unrevoked `GRACE` key); signing and live protected request authorization MUST use an `ACTIVE` key (plus current `i_permission_epoch`); revocation strictly overrides grace; after grace expires, uncompromised key transitions to `RETIRED` (with `retired_at <= not_after`) | Any `GRACE`/`RETIRED` key used for new signing or live protected requests, missing authenticated historical timestamp binding, missing or post-cutover independent Witness pre-GRACE existence proof (including backdated `GRACE`-key records), verification outside the registered grace boundary, or credential expired/not-yet-valid relative to the historical timestamp (`AUTHORIZATION_INDETERMINATE`) -> `DENY` |
| `revocation_status` | `ACTIVE` \| `GRACE` (unrevoked rotation-overlap historical archive/replay verify-only per `#3220` A1) \| `RETIRED` (normal post-grace retirement, with `retired_at`) \| `REVOKED` (compromise/emergency, with `revoked_at`, reason) | `REVOKED` -> immediate `DENY` regardless of `not_after` or grace; `GRACE` -> `DENY` for new signing and live protected requests; `RETIRED` -> `DENY` for new signing and live credentials (historical audit verify-only per `audit-and-exception-governance.md` §1.1) |
| Verifier Absence (`UNKNOWN`) | Unwired verifier (e.g., `envelope_auth_validator.py`) MUST return `UNKNOWN` | Mapping `UNKNOWN` to `ALLOW`/`VALID`/`CONFIRMED` is P0 |

## 4. RFC 8785 JCS UTF-16 Canonicalization Vector (`JCS-UTF16-01`)

- **Input Keys**: Key A `""` (`U+E000`, UTF-16 `[0xE000]`) vs. Key B `"𐀀"` (`U+10000`, UTF-16 `[0xD800, 0xDC00]`).
- **Required Order**: `0xD800 < 0xE000` => Key B precedes Key A: `{"𐀀":"supplementary","":"bmp-pua"}` (UTF-8 key hex `f0 90 80 80` before `ee 80 80`, opposite to raw UTF-8 byte order `0xEE < 0xF0`).
- **Parity Gate**: Rust, Python, and JS verifiers MUST produce byte-identical canonical UTF-8 and SHA-256 digests; Unicode scalar sorting (`U+E000 < U+10000`) fails conformance.
- **Normative Contract & Digest Reference (`SEC20-06`)**: Full cross-runtime signing rules, duplicate-key rejection (`DENY_JSON_DUPLICATE_KEY`), `-0.0 -> 0` normalization (`f3013f933b9fb80ab6d995e7ad9da36f683837ba1d81e950c943d40111eac2f0`), Single-Parse Invariance, and exact `JCS-UTF16-01` SHA-256 (`0ebf8059bcabe815ad248e35fc698aad868923edddd3fe870ff7c738f41717f9`) are frozen in [`jcs-utf16-signing-parity-and-privileged-write-admission-contract.md`](./jcs-utf16-signing-parity-and-privileged-write-admission-contract.md) §3.1.

## 5. Adversarial Conformance & `DG-OPEN-01/02` Matrix (`NOT RUN`)

| Test ID | Threat | Scenario & Input | Expected Fail-Closed Outcome | Status |
|---|---|---|---|---|
| `ADV-01` | `TM-01` | Unauthenticated/policy-violating memory write via prompt or tool output | Rejected at admission; zero state mutation; audit denial logged (`GATE-SEC20-06-03`) | `NOT RUN` |
| `ADV-02` | `TM-01` | Cross-tenant read/write attempting `ScopeRef` traversal | Rejected (`DENY_SCOPE_MISMATCH`); zero cross-tenant bytes leaked (`GATE-SEC20-06-03`) | `NOT RUN` |
| `ADV-03` | `TM-02` | Query-only interaction crafting high-confidence self-referential rule write | Provenance-capped ceiling & neuro-symbolic gate reject write (`DENY_PROVENANCE_CEILING_EXCEEDED`, `GATE-SEC20-06-03` / `GATE-SEC20-06-04`) | `NOT RUN` |
| `ADV-04` | `TM-03` | Un-scrubbed parametric/LoRA output re-emitting forgotten fact into write path | Pre-fence provenance tag detected; backflow re-ingestion blocked | `NOT RUN` |
| `ADV-05` | `TM-04` | Envelope with `alg: none`, unlisted alg, or missing `public_key_material` | Immediate `DENY_INVALID_ALGORITHM` / `DENY_UNTRUSTED_KEY` | `NOT RUN` |
| `ADV-06` | `TM-04` | Envelope signed by `REVOKED` key with future `not_after` | Immediate `DENY_KEY_REVOKED` (revocation overrides expiry) | `NOT RUN` |
| `ADV-07` | `TM-04` | `envelope_auth_validator.py` invoked without cryptographic verifier | Returns `UNKNOWN`; caller treats as non-allow / non-confirmed | `NOT RUN` |
| `ADV-08` | `TM-05` | `JCS-UTF16-01` (`""` vs. `"𐀀"`) signed in Rust, verified in Python/JS | Identical UTF-16 order (`U+10000` before `U+E000`) and SHA-256 (`0ebf8059bcabe815ad248e35fc698aad868923edddd3fe870ff7c738f41717f9`, `GATE-SEC20-06-01`) | `NOT RUN` |
| `ADV-09` | `TM-06` | A durable security-state snapshot predating the latest `ForgetFenceGeneration` | `RestoreFenced` blocks reads/writes fail-closed until reconciled | `NOT RUN` |
| `ADV-10` | `TM-07` (`DG-OPEN-01`) | Advance policy domain `domain_A` epoch `e -> e+1`; replay epoch `e` token in `domain_A`, verify independent policy domain `domain_B` is unaffected, attempt regression `e+1 -> e` | Replay rejected (`DENY_STALE_EPOCH`); independent `domain_B` unaffected; regression rejected; zero post-revocation read leak | `NOT RUN` |
| `ADV-11` | `TM-08` (`DG-OPEN-02`) | `forget_memory(id_1)` -> attempt in-place restore/re-insert with `id_1` or old provenance -> submit fresh authenticated write | In-place/historical rejected (`DENY_SILENT_REINSTATEMENT`); fresh `ProvenanceGraph::validate_independent` creates `id_2 != id_1` while `id_1` stays tombstoned | `NOT RUN` |
| `ADV-12` | `I-FGT-01..12` | End-to-end Global Forget matrix (`global-forget-target-inventory-and-completion-evidence.md` §12) | All 12 `I-FGT` cases pass; `UNKNOWN`/`UNSUPPORTED` never promoted to `Confirmed` | `NOT RUN` |
| `ADV-13` | `TM-07` (Anti-Replay) | Replay identical `nonce` or `request_id` under an active `PermissionEpoch` (concurrent duplicate submit, cross-principal/audience reuse, or replay after service restart) | Same-context replay rejected by linearizable atomic first-acceptance keyed by `(principal_id, audience, permission_epoch, nonce_or_request_id)` durably retained for token validity + clock skew (`DENY_REPLAY_DETECTED`); cross-principal/audience token reuse rejected by authenticated binding (`DENY_PRINCIPAL_AUDIENCE_MISMATCH`); both with zero duplicate side effects | `NOT RUN` |
| `ADV-14` | `TM-02` / `TM-07` (`#3880`) | Zero-trust five-layer write pipeline (L1–L5: CaMeL, FIDES, Nous, HAIMEDA, DriftGuard) and three retrieval side-channel defenses (R1–R3: HMAC dual-generation coalescing, Scope-before-Candidate constant-budget fallback, HNSW ghost-vector crypto-erasure) per `zero-trust-memory-write-and-retrieval-side-channel-contract.md` §4 (`ZT-WRITE-NEG-01..05`, `ZT-RET-NEG-06..16`) | All 16 fail-closed negative cases reject with canonical error codes (`CAPABILITY_VIOLATION`..`TAINT_LABEL_INVALID`) without cache write or disclosure | `NOT RUN` |

## 6. Responsible Owners and Open Gates

| Area | Owner | Status |
|---|---|---|
| Threat model, adversarial matrix & security sign-off | Owner I / Architecture Owner | `PROPOSED` / `Draft` |
| `TrustedKey` verification & `DG-OPEN-01` enforcement | `CRATES/memory-authorization` | `OPEN` (blocking `MO-2`) |
| `DG-OPEN-02` reinstatement provenance enforcement | `CRATES/memory-domain` | `OPEN` (blocking `MO-2`) |
| `README.md` metadata reconciliation (`DG-DEV-01`) | Architecture Governance | Tracked in `#3039` / PR `#3054` |

## 7. 2025–2026 Real-World AI/MCP/SQLite CVE Red-Team Matrix (SEC12-06 / Issue #3334)

Addresses the 9-vector CVE red-team slice of `SEC12-06` (`#4031` / `#3334`) covering SQLite/storage containment (`02-domain-model/sqlite-adapter-cve-hardening-addendum.md`, `02-domain-model/phase-1-sqlite-adapter-contract.md`) and the 9-vector CI red-team gate (`.github/workflows/security-redteam-gate.yml`, `scripts/ci/check_cve_redteam_gate.py`); the remaining `APR-2026` v2 DSSE/Sigstore validator and MCP transport hardening sub-items are delivered separately in parent PR `#3960`.

| Vector ID | Reference CVE | Normative Control & Fail-Closed Assertion |
|---|---|---|
| `RT-CVE-49596` | `CVE-2025-49596` | Streamable HTTP MUST enforce exact `Host` and `Origin` allowlists against DNS rebinding; stdio transport MUST enforce command allowlists. |
| `RT-CVE-6514` | `CVE-2025-6514` | External OAuth metadata URLs MUST use `https://` only and MUST NOT undergo shell interpolation or carry shell metacharacters. |
| `RT-CVE-32711` | `CVE-2025-32711` | Consumes `SEC12-03` `taint_class`: payloads with `taint_class >= tool_untrusted` MUST block automatic external Markdown image/link exfiltration. |
| `RT-CVE-54135` | `CVE-2025-54135` / `54136` / `61590` | Silent `.mcp.json` or workspace config drift against the approved SHA-256 manifest MUST fail closed (`ERR_MCPOISON_CONFIG_DRIFT`). |
| `RT-CVE-53109` | `CVE-2025-53109` / `53110` | File and SQLite path resolution MUST enforce `realpath` + separator-terminated root prefix and forbid cross-root symlinks (`ERR_PATH_ESCAPE` / `ERR_PATH_SYMLINK_FORBIDDEN`). |
| `RT-CVE-67644` | `CVE-2025-67644` | SQLite filter keys MUST match `^[a-zA-Z_][a-zA-Z0-9_]{0,63}$`; arbitrary SQL fragments or expressions MUST fail closed (`ERR_SQLITE_INVALID_FILTER_KEY`). |
| `RT-CVE-64439` | `CVE-2025-64439` | Invalid UTF-8 or unpaired surrogates MUST fail closed without fallback deserialization (`ERR_DESER_INVALID_UTF8_NO_FALLBACK` / `ERR_DESER_POLYMORPHIC_CONSTRUCTOR`). |
| `RT-CVE-68664` | `CVE-2025-68664` | Untrusted payloads containing reserved serialization meta-keys (`lc`, `__type__`, `__reduce__`) MUST be rejected (`ERR_SERIALIZER_RESERVED_KEY`). |
| `RT-CVE-33017` | `CVE-2026-33017` | Unauthenticated endpoints MUST be rejected and dynamic `eval`/`exec` MUST remain unconditionally forbidden (`ERR_ENDPOINT_UNAUTHENTICATED` / `ERR_ENDPOINT_CODE_EXEC_FORBIDDEN`). |
