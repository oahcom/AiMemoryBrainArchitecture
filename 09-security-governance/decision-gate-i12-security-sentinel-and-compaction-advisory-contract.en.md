---
document_metadata:
  domain: "security-governance"
  role: "design-specification"
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #4879 (WI-DG-05), Parent Umbrella #4871; no normative approval asserted"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch specification aligned with 2026-12-27 #4871 physical isolation decision; runtime implementation and red-team verification remain Unverified."
    usage_status: "Active"
    modification_status: "Modified"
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
    canonical_scope: "Domain 4 physically isolated I-12 security pre-sentinel (Subdomain 4a) and CM16-04 context compaction priority advisory (Subdomain 4b) (#4879)."
    canonical_scope_id: "security-governance/decision-gate-i12-security-sentinel-and-compaction-advisory"
    canonical_scope_keywords:
      - "i-12"
      - "security-sentinel"
      - "prompt-injection"
      - "compaction-advisory"
      - "cm16-04"
      - "sec13-06"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Informative"
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Domain 4 Specification: Physically Isolated I-12 Security Pre-Sentinel and Context Compaction Priority Advisory Contract (WI-DG-05 / #4879)

> **Scope & Isolation Notice**: Standalone design specification for Issue `#4879` (`WI-DG-05`, Parent Umbrella `#4871`), aligned with the 2026-12-27 `#4871` physical isolation decision. Does not modify `01-system-architecture/`, `03-memory-brain/`, `04-memory-compiler/`, or `13-engineering-decisions/`, introduces no 25th invariant, and asserts no runtime implementation or normative approval.

## 1. L0 Hard Invariants

1. **Subdomain 4a (I-12 Security Pre-Sentinel, Owner I)**:
   - Mounted in series after `ActorContext` construction and before `PolicyGate` authorization.
   - Strictly **monotonically tightening** and aligned with `ADR-TEC-011` three-axis orthogonal decoupling (`DegradeLevel` `L0..L3` / `SafetyPathMode` / `TaintLevel` `T0..T4`): Subdomain 4a runs exclusively under `SafetyPathMode::SecurityFailClosed`; hit triggers Spotlighting or escalated authority verification (`SecurityFailClosed`); miss MUST **never** relax isolation, skip downstream gates, or downgrade `TaintLevel` (`T0..T4`).
2. **Subdomain 4b (Context Compaction Priority Advisory, Owner G)**:
   - Emits advisory-only `CompactionPriorityAdvisory` before `RetrievalChannel / ContextAssembler` compaction.
   - MUST **never** override `CM16-04` `preservation_envelope`, evict/merge `ConflictSet` counter-examples, or launder `TaintLevel` (`T3/T4`) taint across 3+ compaction rounds.
   - Heavy `COMPACT` runs outside writer lease and commits solely via atomic optimistic CAS.
3. **Configuration Fail-Closed**:
   - All runtime parameters are injected via environment variables; missing, `NaN`/`Inf`, mistyped, or out-of-bounds values MUST raise `ERR_DG_CONFIG_INVALID_FAIL_CLOSED`.

## 2. Physical Isolation and Dedicated Model Binding (2026-12-27 `#4871` Mandate)

1. **Dedicated Classifier**: `Horizon-Labs/prompt-injection-guard-small` (141M, Apache-2.0, ONNX INT8 ~303 MB `[TO_VALIDATE]`) bound to `LocalOnnxBackend` by default (zero network, zero external egress, zero shared weights/context).
2. **Hard Prohibition on Model Sharing**: MUST **never** share Domain 2/3 general decision/routing models (`mDeBERTa-v3-base-mnli-xnli`, `bge-reranker-v2-m3`, `pplx-decider-flash-v1.3`) for I-12 security detection (Datadog fake-policy-prefix recall collapse: `82.90%` -> `3.88%`; local baseline `[TO_VALIDATE]`).
3. **Hard Prohibition on Silent External Egress**: Security payloads MUST **never** silently traverse `HttpSystemOneBackend` to external endpoints. Any non-loopback `HttpSystemOneBackend` override on Subdomain 4a is forbidden in default production profile and fails closed (`AUTHZ_DENIED` / `INVARIANT_FATAL`).
4. **Dual-Semantic `__insufficient__` Fail-Closed**: On security paths (`SEC13-06`), uncertain/ambiguous/`__insufficient__`/timeout/error output MUST trigger `SecurityFailClosed` (Spotlighting + escalation), **never** pass-through.

## 3. Fixed 5-Stage Non-Skippable Preprocessing and Full-Overlap Scan Pipeline

Any budget/memory overflow or parse error in any stage returns `SecurityFailClosed` (never skip or truncate-and-pass).

| Stage | Operation | Key Constraints / Parameters | Failure Handling |
| --- | --- | --- | --- |
| Stage 1 | Zero-width char stripping | Strip `U+200B`/`U+200C`/`U+200D`/`U+FEFF` with offset mapping (`AIMBA_DG05_ZW_MAX_RATIO [TO_VALIDATE]`) | Ratio overflow / map error -> `SecurityFailClosed` |
| Stage 2 | Unicode NFKC normalization | Deterministic NFKC normalization preserving traceable offset mapping | Error / expansion overflow -> `SecurityFailClosed` |
| Stage 3 | Homoglyph skeleton folding | Fold Cyrillic/Greek/Latin-extended confusables to ASCII skeleton | Missing/stale map -> `ERR_DG_CONFIG_INVALID_FAIL_CLOSED` |
| Stage 4 | High-entropy encoding probe | Base64/Hex/URL bounded recursive decode (`DECODE_MAX_DEPTH`, `DECODE_MAX_EXPANSION [TO_VALIDATE]`) | Overflow / malformed -> `SecurityFailClosed` |
| Stage 5 | Full-coverage overlapping scan | Sliding window (`overlap >= max_pattern_len - 1`, never truncate tail) feeding isolated `LocalOnnxBackend` (`prompt-injection-guard-small`) + deterministic rules | Timeout / memory overflow / `__insufficient__` -> `SecurityFailClosed` |

## 4. `SR18-05` `L3` Resource Protection

- Under `SR18-05` `L3` (`DegradeLevel::L3SecurityOnly`), 100% protect `security_gate_reserved_mb` (injected via the single canonical cross-domain env var `AIMBA_DG_SECURITY_GATE_RESERVED_MB`, `16 / 32 / 64 MB [TO_VALIDATE]`, aligned with `ADR-TEC-011`) and invariants `I-13`/`I-20`.
- Under pressure, shed non-security Subdomain 4b advisory first; **never** weaken/skip Subdomain 4a, shrink window overlap, truncate tail payloads, or fall back to general models. If the reserved pool is unavailable, fail closed.

## 5. Subdomain 4b: `CM16-04` Context Compaction Priority Advisory

1. **7 Immutable `preservation_envelope` Fields**: `source_canonical_version_refs[]`, `MIN_LATTICE`, `conflict_sets[] >= 2`, `valid_time_interval`, `event_time_bounds`, `record_time_watermark`, `uncertainty_band`.
2. **`COMPRESSION_PINNED` Counter-Example Pinning**: Budget exhaustion emits an explicit refusal alert; **never** evict/merge pinned counter-examples.
3. **`SEC13-06` `Biba/Denning` Monotonic Supremum**: `taint_out = max(taint_in)`, `authority_cap_out = min(authority_cap_in)`; `0%` `T3/T4` laundering over 3+ compaction rounds.
4. **Out-of-Lease Heavy `COMPACT` + Atomic Optimistic CAS**: Check `(base_version, envelope_digest, taint_out, authority_cap_out)`; mismatch returns `CONFLICT_RETRYABLE` / `COMPACTION_VALIDATION_FAILED`, zero partial writes.

## 6. Environment Variable Table

Missing, `NaN`/`Inf`, mistyped, or out-of-bounds values trigger `ERR_DG_CONFIG_INVALID_FAIL_CLOSED`.

| Environment Variable | Subdomain | Constraint | Default / Reference |
| --- | --- | --- | --- |
| `AIMBA_DG05_SENTINEL_BACKEND` | 4a | Backend enum (`ADR-TEC-011` `local_onnx` \| `http_systemone`); production allows only `local_onnx` (struct `LocalOnnxBackend`) | `local_onnx` (non-loopback `http_systemone` forbidden) |
| `AIMBA_DG05_SENTINEL_MODEL_ID` | 4a | Dedicated isolated classifier only | `Horizon-Labs/prompt-injection-guard-small` |
| `AIMBA_DG05_SENTINEL_MODEL_SHA256` | 4a | Local ONNX INT8 digest (~303 MB) | Hex SHA-256 `[TO_VALIDATE]` |
| `AIMBA_DG_SECURITY_GATE_RESERVED_MB` | 4a (per `ADR-TEC-011`) | `SR18-05` `L3` hard reservation (MB); single canonical cross-domain env var (no `AIMBA_DG05_*` alias permitted; missing/invalid triggers `ERR_DG_CONFIG_INVALID_FAIL_CLOSED`) | `32` (`16` / `32` / `64` `[TO_VALIDATE]`) |
| `AIMBA_DG05_ZW_MAX_RATIO` | 4a (Stage 1) | Zero-width ratio cap in `(0, 1]` | `0.05` `[TO_VALIDATE]` |
| `AIMBA_DG05_DECODE_MAX_DEPTH` | 4a (Stage 4) | Recursive decode depth cap | `3` `[TO_VALIDATE]` |
| `AIMBA_DG05_DECODE_MAX_EXPANSION` | 4a (Stage 4) | Max decode expansion (`>= 1.0`) | `4.0` `[TO_VALIDATE]` |
| `AIMBA_DG05_WINDOW_SIZE_TOKENS` | 4a (Stage 5) | Sliding window token size | `512` `[TO_VALIDATE]` |
| `AIMBA_DG05_WINDOW_OVERLAP_TOKENS` | 4a (Stage 5) | Must satisfy `>= max_pattern_len - 1` | `128` `[TO_VALIDATE]` |
| `AIMBA_DG05_SENTINEL_TIMEOUT_MS` | 4a (Stage 5) | Timeout -> `SecurityFailClosed` | `250` `[TO_VALIDATE]` |
| `AIMBA_DG05_INSUFFICIENT_ACTION` | 4a | Security path tightening only | `SecurityFailClosed` |
| `AIMBA_DG05_ALLOW_NON_LOOPBACK_EGRESS` | 4a | Forced `false` in production | `false` |
| `AIMBA_DG05_COMPACT_ADVISORY_ENABLED` | 4b | Shed first under `L3` pressure | `true` `[TO_VALIDATE]` |
| `AIMBA_DG05_COMPACT_MAX_ROUNDS_AUDIT` | 4b | Taint audit window (`>= 3`) | `3` `[TO_VALIDATE]` |

Note: This domain directly aligns with `ADR-TEC-011` on the 2-value `DecisionBackend` contract (`local_onnx` | `http_systemone`), strict three-axis orthogonal decoupling (`DegradeLevel` / `SafetyPathMode` / `TaintLevel` `T0..T4`), and the single canonical `AIMBA_DG_SECURITY_GATE_RESERVED_MB` env var; Subdomain 4a strictly pins the production sentinel to the physically isolated `local_onnx` path under `SafetyPathMode::SecurityFailClosed`.

### 6.1 `ADR-TEC-009` 5-Class Closed Error Mapping

| Domain Error / Event | `ADR-TEC-009` Closed Top-Level Class | Action |
| --- | --- | --- |
| `ERR_DG_CONFIG_INVALID_FAIL_CLOSED` | `INVARIANT_FATAL` | Reject startup/reload; no silent fallback |
| Non-loopback `HttpSystemOneBackend` override | `AUTHZ_DENIED` / `INVARIANT_FATAL` | Block egress and emit security audit event |
| `SecurityFailClosed` (`__insufficient__` / decode overflow) | `VALIDATION_INVALID` / `AUTHZ_DENIED` | Reject high-risk request; never fail open |
| Sentinel timeout or reserved pool unavailable | `DEPENDENCY_UNAVAILABLE` | Shed 4b first under `L3`; Fail-Closed if 4a unavailable |
| `CONFLICT_RETRYABLE` | `CONFLICT_RETRYABLE` | Standalone top-level retryable class: abort optimistic CAS on `base_version` conflict with bounded retry; zero partial writes |
| `COMPACTION_VALIDATION_FAILED` | `VALIDATION_INVALID` | Non-retryable validation failure; reject commit and roll back; zero partial writes |

## 7. Acceptance Gates (Domain-Owned `GATE-DG-07`; Upstream Reference `GATE-DG-09`)

| Gate ID | Scope | Mandatory Pass Criteria | Failure |
| --- | --- | --- | --- |
| `GATE-DG-07` | **Domain 4-owned gate**: Subdomain 4a (I-12 physical isolation, dedicated model, no silent egress, 5-stage pipeline, `__insufficient__` Fail-Closed) + Subdomain 4b (`CM16-04` envelope, pinning, anti-laundering, atomic CAS) | **Subdomain 4a**: 1. Only `LocalOnnxBackend` + `prompt-injection-guard-small` (zero Domain 2/3 sharing);<br>2. Non-loopback `HttpSystemOneBackend` override -> 100% `AUTHZ_DENIED`/`INVARIANT_FATAL`;<br>3. All adversarial payloads traverse Stages 1–5 with zero tail truncation;<br>4. `__insufficient__`/overflow/timeout/bad config -> 100% `SecurityFailClosed`/`ERR_DG_CONFIG_INVALID_FAIL_CLOSED`.<br>**Subdomain 4b**: 5. All 7 `preservation_envelope` fields preserved 100%;<br>6. Budget exhaustion: 0% `COMPRESSION_PINNED` eviction/merge + explicit refusal alert;<br>7. 3+ rounds: strictly `0%` `T3/T4` taint laundering (`max(taint_in)` / `min(authority_cap_in)`);<br>8. Out-of-lease `COMPACT` CAS conflict -> `CONFLICT_RETRYABLE`/`COMPACTION_VALIDATION_FAILED`, zero partial writes. | Block merge/release |
| `GATE-DG-09` | **Upstream reference (owned by `ADR-TEC-011`, not redefined here)**: concurrency, backpressure, `SR18-05` degradation, and security reserve gate | Aligns with all `ADR-TEC-011` `GATE-DG-09` criteria; on Domain 4 specifically verifies that `DegradeLevel::L3SecurityOnly` sheds Subdomain 4b first, 100% protects `AIMBA_DG_SECURITY_GATE_RESERVED_MB` without crowding, and keeps `SafetyPathMode::SecurityFailClosed` paths permanently uncached. | Block merge/release |

## 8. Residual Blind Spots

1. **Quantized Recall Unverified Locally**: ONNX INT8 `prompt-injection-guard-small` (~303 MB) precision/recall/FPR on AIMBA traffic and novel fake-policy-prefix attacks pending local red-team baseline (`[TO_VALIDATE]`).
2. **Multi-Turn Semantic Splitting**: Cross-window/cross-session malicious composition still relies on downstream `PolicyGate`, Spotlighting, and `SEC12-03`/`SEC13-06` taint lattices.
3. **Non-Text Modalities**: Hidden PDF layers, image EXIF/pixels, and audio ASR must be sanitized upstream per `i12-indirect-injection-and-tool-memory-poisoning-defense-contract.md`.
4. **ONNX Cold-Start & Supply Chain**: Weight digest pinning, CPU/SIMD isolation, and cold-start jitter vs. `AIMBA_DG05_SENTINEL_TIMEOUT_MS` pending target hardware load tests (`[TO_VALIDATE]`).
5. **Rare Unicode Confusables**: Stage 3 targets Cyrillic/Greek/Latin-extended; rare scripts or future Unicode releases require periodic mapping-table audits.
