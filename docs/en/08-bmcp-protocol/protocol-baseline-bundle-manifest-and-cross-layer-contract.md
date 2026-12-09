---
document_metadata:
  steward: "Architecture Governance"
  domain: protocol
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Architecture Governance"
      decision_date: "2026-12-09"
      approved_version:
        scheme: content-hash
        value: "pending-ratification"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3122"
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3104"
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3100"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-09"
      last_verification_note: "English mirror of BMCP protocol baseline, compatibility bundle manifest, and cross-layer convergence contract (#3122, #3104, #3100)."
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
    source: "08-bmcp-protocol/protocol-baseline-bundle-manifest-and-cross-layer-contract.md"
    en: null
    zh-CN: "docs/zh-CN/08-bmcp-protocol/protocol-baseline-bundle-manifest-and-cross-layer-contract.md"
---

# BMCP Protocol Baseline, Compatibility Bundle Manifest, and Cross-Layer Convergence Contract

- Source: [Normative source specification](../../../08-bmcp-protocol/protocol-baseline-bundle-manifest-and-cross-layer-contract.md)
- Source revision: defe85172ef9e95e6fb525b3d023ea0a6f6c3924
- Chinese counterpart: [BMCP 协议基线、兼容 Bundle Manifest 与跨层收敛契约](../../zh-CN/08-bmcp-protocol/protocol-baseline-bundle-manifest-and-cross-layer-contract.md)

**Authority & Scope:** Pure-architecture normative contract under `08-bmcp-protocol/` converging Issues `#3122` (6×6 version lifecycle alignment under the L48 gate and `bmcp://` SSOT), `#3104` (CF-009 protocol baseline anchor, CF-012 C/H/Storage Compatibility Bundle Manifest, CF-011 cross-owner `AppliedAttestation` closure), and `#3100` (`AppliedAttestation` 1:1 fragment complexity degradation, E/G/C/H four-layer idempotency tuple reconciliation, and MCP `2026-07-28` authentication vs. `-32020 HeaderMismatch` evaluation order). Related umbrella: `#1873`.

## 1. Protocol Baseline Anchor & Phase 1 Non-Claims (CF-009, `#3122`, `#3104`)

1. **Sole Phase 1 Baseline Anchor:** Per `OWNER_RULING_20261202#16` recorded in `08-bmcp-protocol/version-release-policy.yaml`, the sole `DECIDED` Phase 1 BMCP protocol baseline artifact is `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` (`$id`: `https://schemas.aimemorybrainarchitecture.invalid/bmcp.coc-jf10-unified/1.2.17`, wire `schema_version`: `1.3.0`, exact file SHA-256: `61f5f659f98e6e77d8a3335fb57104e0668f1aec9e19d378b0e12171bf018381`). `Canonical Current` remains `NOT_DECLARED`. Implementations MUST NOT promote `Phase 1 Baseline` into an undeclared `Canonical Current` slot.
2. **L48 Gate Preservation:** This contract strictly preserves the L48 gate of `08-bmcp-protocol/version-lifecycle-state-machine.md`: governance MUST NOT add unknown keys to `08-bmcp-protocol/version-release-policy.yaml`, MUST NOT inject 6-state lifecycle labels into `allowed_artifact_statuses` (`CANDIDATE`, `DECIDED`, `SUPERSEDED`, `ARCHIVED`), and MUST NOT alter `08-bmcp-protocol/scripts/check_version_release_policy.py` in this pure-architecture baseline.
3. **`bmcp://` & MCP Transport SSOT Boundary:** `08-bmcp-protocol/` is the sole normative SSOT for logical `bmcp://` URI syntax and the MCP Streamable HTTP transport boundary. Binary wire framing and BMCP `1.3.0` post-baseline extensions are explicitly deferred to Phase 2 and MUST NOT block Phase 1 freeze.
4. **Honest Phase 1 Implementation Red Lines:** `version-release-policy.yaml` currently records `cryptographic_verification: NOT_IMPLEMENTED` and `runtime_implementation_status: NOT_IMPLEMENTED`. Until verified runtime implementations and cryptographic verifier suites pass independent conformance, documents and manifests MUST NOT claim runtime enforcement or cryptographic verification as implemented.

## 2. 6×6 Version Lifecycle Alignment & `legacy_compat_grant` Contract (`#3122`)

The six authoritative BMCP lifecycle states are: `Candidate` (`S1`), `Phase 1 Baseline` (`S2`), `Canonical Current` (`S3`), `Deprecated` (`S4`), `Superseded` (`S5`), and `Archived` (`S6`).

### 2.1 Complete 6×6 `source_state × target_state` Transition Matrix

Every cell defines whether a direct governance state transition from `source_state` (row) to `target_state` (column) is permitted (`ALLOW`) or prohibited (`DENY`). Any transition not marked `ALLOW` MUST fail closed with `VERSION_TRANSITION_DENIED`.

| `source_state \ target_state` | `Candidate` | `Phase 1 Baseline` | `Canonical Current` | `Deprecated` | `Superseded` | `Archived` |
|---|---|---|---|---|---|---|
| `Candidate` | `DENY` | `ALLOW` (dual-signed O-16 gate) | `ALLOW` (dual-signed promotion) | `DENY` | `DENY` | `ALLOW` (withdrawn) |
| `Phase 1 Baseline` | `DENY` | `DENY` | `ALLOW` (explicit promotion) | `ALLOW` (sunset notice) | `ALLOW` (replacement declared) | `DENY` |
| `Canonical Current` | `DENY` | `DENY` | `DENY` | `ALLOW` (sunset notice) | `ALLOW` (successor active) | `DENY` |
| `Deprecated` | `DENY` | `DENY` | `DENY` | `DENY` | `ALLOW` (replacement active) | `ALLOW` (TTL expired) |
| `Superseded` | `DENY` | `DENY` | `DENY` | `DENY` | `DENY` | `ALLOW` (retention freeze) |
| `Archived` | `DENY` | `DENY` | `DENY` | `DENY` | `DENY` | `DENY` |

### 2.2 Informative 6-State-to-4-State YAML Projection

**Informative only** (does not alter `version-release-policy.yaml` schema or checker):

| 6-State Lifecycle Label | YAML `allowed_artifact_statuses` | Slot Disambiguator in `version-release-policy.yaml` |
|---|---|---|
| `Candidate` | `CANDIDATE` | Registered artifact not in `phase1_baseline_declaration` or `canonical_current_declaration` |
| `Phase 1 Baseline` | `DECIDED` | Referenced by `phase1_baseline_declaration.artifact` |
| `Canonical Current` | `DECIDED` | Referenced by `canonical_current_declaration.artifact` (currently `NOT_DECLARED`) |
| `Deprecated` | `DECIDED` | Marked deprecated via lifecycle governance notice prior to supersession |
| `Superseded` | `SUPERSEDED` | Recorded in `supersession_records` |
| `Archived` | `ARCHIVED` | Retired historical artifact; read-only audit retention |

### 2.3 Request Disposition & `legacy_compat_grant` Fail-Closed Rules

1. **Default-Deny Non-Active States:** Requests targeting `Candidate`, `Superseded`, `Archived`, or `Unknown` protocol versions MUST ignore any supplied compatibility grant and MUST fail closed with `VERSION_DENIED`.
2. **Active States:** Requests targeting `Phase 1 Baseline` or `Canonical Current` proceed to bundle and transport validation without a compatibility grant.
3. **`Deprecated` Grant Contract:** Requests targeting a `Deprecated` version MUST present a signed `legacy_compat_grant` containing all six required fields:
   - `grant_id`: globally unique opaque grant identifier;
   - `target_version`: exact semantic version matching the requested deprecated artifact;
   - `scope_ref`: canonical `ScopeRef` bounding authorized callers/tenants;
   - `expires_at`: UTC RFC 3339 timestamp strictly bounded by policy max TTL;
   - `revocation_epoch`: monotonic revocation epoch verified against the authoritative revocation list;
   - `approver_signature_ref`: cryptographic signature reference bound to an active registered trust root.
4. **Fail-Closed Verification:** Any missing field, expired `expires_at`, version/scope mismatch, or signature verification failure MUST fail closed with `GRANT_INVALID`. Any unreachable, stale, or indeterminate revocation list or unknown signing key MUST fail closed with `GRANT_REVOCATION_UNAVAILABLE`.

## 3. Unified C / H / Storage Compatibility Bundle Manifest (CF-012, `#3104`)

To eliminate drift between C Provider Outcome profiles, H wire schemas, and Storage recovery contracts, every cross-owner release or verification boundary MUST resolve against one immutable `CompatibilityBundleManifest`:

| Field | Owner | Normative Constraint |
|---|---|---|
| `bundle_id` | H / Arch | Unique immutable identifier for the compatibility bundle |
| `bundle_version` | H / Arch | Numeric SemVer tuple (`major.minor.patch`); lexicographic ordering prohibited |
| `c_provider_outcome_profile` | C | Exact C Provider Outcome profile ID bound to `SideEffectStatus` proof rules |
| `h_wire_schema_id` | H | Exact registered `$id` from `version-release-policy.yaml` |
| `h_artifact_revision` | H | Exact artifact revision (Phase 1 baseline: `1.2.17`) and wire `schema_version` (`1.3.0`) |
| `h_artifact_sha256` | H | Lowercase 64-hex SHA-256 over exact schema artifact bytes |
| `storage_recovery_contract_ref` | Storage | Exact path and revision anchor to `10-storage-consistency/storage-physical-consistency-contract.md` (AID-2026-098) |
| `effective_lifecycle_state` | H | One of the 6 states in §2; Phase 1 baseline binds `Phase 1 Baseline` |
| `signature_verification_gate` | I / H | Must record trust-root verification state; `NOT_IMPLEMENTED` fails closed for production promotion |

1. **Atomic Binding:** Consumers MUST verify that `h_wire_schema_id`, `h_artifact_revision`, and `h_artifact_sha256` match the pinned artifact bytes before accepting any C Provider Outcome or Storage recovery handoff. Mismatches or missing fields MUST fail closed with `BUNDLE_MANIFEST_INVALID`.
2. **Signature Gate:** Production admission MUST fail closed with `BUNDLE_SIGNATURE_UNVERIFIED` whenever `signature_verification_gate` is `NOT_IMPLEMENTED`, unverified, expired, or indeterminate.

## 4. Cross-Owner `AppliedAttestation` Closure & Range-Index Degradation (CF-011, `#3104`, `#3100`)

### 4.1 Six-Owner `AppliedAttestation` Field & Responsibility Mapping

G-side delivery confirmation (`DeliveryId` / `AttemptId` / `ACK`) proves only transport/delivery receipt; it MUST NOT be conflated with Adapter inference-boundary `Applied` proof.

| Owner | Authoritative Fields Bound in `AppliedAttestation` | Boundary & Persistence Rule |
|---|---|---|
| **G (`06-memory-context`)** | `context_id`, `context_version_id`, `context_version` (u64 sequence), `snapshot_digest` | Owns committed snapshot identity; `ACK` alone never advances `Applied` |
| **C (`07-agent-integration`)** | `final_request_digest`, `c_submit_outcome_ref`, `side_effect_status`, `coverage` | Owns inference-request assembly, `CSubmitOutcome` join, and `COMPLETE` predicate |
| **H (`08-bmcp-protocol`)** | `applied_attestation_id`, `delivery_id`, `attempt_id`, `adapter_capability_epoch`, `algorithm_profile` | Owns wire envelope, replay ledger receipt, and capability epoch correlation |
| **I (`09-security-governance`)** | `authenticated_principal_ref`, `permission_epoch`, `issuer_ref`, `attestation_signature_ref` | Owns identity binding, authorization epoch, and signature trust chain |
| **D (`03-memory-brain`)** | `forget_fence_currentness_proof_ref`, `forget_fence_currentness_proof_digest`, `forget_fence_namespace_ref`, `forget_fence_generation_high_water` | Owns ForgetFence currentness; stale/missing proof MUST fail closed |
| **Storage (`10-storage-consistency`)** | `canonical_commit_sequence`, `durable_receipt_ref`, `recovery_cutoff_ref` | Owns atomic durable commit and crash recovery per AID-2026-098 |

1. **Persistence & Crash-Recovery Linearization:** H protocol receipt/replay metadata resides in the H durable ledger; domain mutation and crash recovery reside in Storage (`AID-2026-098`). An H admission receipt MUST NOT be interpreted as a Storage business commit or G `Applied` state. After a crash, any attestation lacking both a durable Storage recovery anchor and verified `CSubmitOutcome` join MUST remain `UNKNOWN` and MUST NOT be promoted to `COMPLETE`.

### 4.2 Contiguous Byte-Range / Block-Index Profile (`#3100` Complexity Degradation)

To eliminate $O(N)$ per-entry physical fragment metadata bloat in `AE-02-01B/D` without mutating frozen `v1` (`agent-integration/managed-region/v1+sha-256`), this contract defines the explicitly versioned candidate profile `agent-integration/managed-region/v2+range-index`:

1. **Single Region Envelope + Compact Offset Table:** Instead of emitting one full physical fragment record per entry, the authoritative request assembler emits one `RegionSpanManifest` (`region_registry_id: "agent-integration/context-region-registry"`, `region_registry_version: 1`, `region_id: "brain-managed-memory"`, `region_instance_id`, `region_start_byte`, `region_end_byte`, `entry_count`) and one ordered `EntryOffsetTable` of compact tuples `(entry_index, entry_id, entry_start_byte, entry_end_byte)`.
2. **Monotonic Contiguity Invariants:** Every row `i` in `0..entry_count-1` MUST satisfy `entry_index == i`, `region_start_byte <= entry_start_byte <= entry_end_byte <= region_end_byte <= len(R)`, and for `i > 0`, `entry_start_byte[i] >= entry_end_byte[i-1]` (non-overlapping monotonic order inside the single contiguous managed region; protected regions remain excluded).
3. **Digest Preservation & Zero Silent Downgrade:** The managed-region SHA-256 digest MUST still be computed over the exact `AE-02-01A` canonical byte framing (`context_id`, `context_version_id`, `context_version`, `region_id`, `entry_count`, ordered entries). Verifiers MUST match `algorithm_profile` by exact byte equality and MUST fail closed with `UNKNOWN_PROFILE` on unknown, missing, or mismatched profiles; silent fallback between `v1` and `v2+range-index` is prohibited.

## 5. Four-Layer `E / G / C / H` Idempotency Namespace Tuple Mapping (`#3100`)

To resolve the four-layer idempotency tuple split across `04`, `06`, `07`, and `08`, every cross-layer hop MUST preserve canonical dimension mapping without lossy truncation:

| Canonical Dimension | Layer E (`04`, 7-tuple) | Layer G (`06`, 4-tuple) | Layer C/G-Delivery (`07`, 5-tuple) | Layer H (`08`, 6-tuple) |
|---|---|---|---|---|
| Protocol Domain | Implicit (`compiler`) | Implicit (`context-mvcc`) | Implicit (`delivery`) | `protocol_domain` |
| Authority / Issuer | `issuer_ref` + `producer_identity_ref` | Authenticated caller authority | `authority` | `authority_ref` |
| Principal | `authenticated_principal_ref` | `principal` | Bound request auth attribute | Bound request auth attribute |
| Isolation / Scope | `security_domain_ref` + `validated_scope_binding` | `context_id` (authorized under scope) | `tenant/scope` | `tenant_or_scope_ref` |
| Operation Discriminator | `operation_family` | `operation_family` | `operation_kind` | `operation_kind` |
| Key Encoding Profile | Versioned canonical profile | Versioned canonical profile | `key_profile` | `key_profile` |
| Caller Opaque Key | `caller_idempotency_key` | `caller_key` | `key` | `idempotency_key` |

1. **Anti-Collision Encoding:** All tuple dimensions MUST be encoded with unambiguous, versioned, length-delimited framing; raw delimiter concatenation is prohibited.
2. **Excluded Volatile Attributes:** `attempt_id`, `correlation_id`, mutable `session_id`, and retry timestamps MUST NOT be injected into any layer's idempotency uniqueness tuple.
3. **Deterministic Disposition:** Equal canonical tuple + equal canonical semantic request digest MUST return `DUPLICATE` (original receipt, zero duplicate side effect). Equal canonical tuple + unequal canonical semantic request digest MUST fail closed with `IDEMPOTENCY_CONFLICT` while preserving evidence of both declarations.

## 6. MCP `2026-07-28` Transport Auth vs. `-32020 HeaderMismatch` Evaluation Order (`#3100`)

To prevent unauthenticated callers from probing protected tool or resource names through error-layer oracle differences (`Unauthenticated` vs. `-32020 HeaderMismatch`), every MCP `2026-07-28` Streamable HTTP `POST` handler MUST execute validation in the following strict fail-closed sequence:

1. **Stage 1 — Transport Authentication Boundary:** Establish authenticated `principal` and `tenant` exclusively from the trusted transport security context before inspecting JSON-RPC parameters or `Mcp-Name`. Any unauthenticated request MUST fail closed immediately with `UNAUTHENTICATED` (`isError: true` / transport auth rejection) and MUST NOT emit `-32020 HeaderMismatch` or `NOT_FOUND`.
2. **Stage 2 — HTTP Framing & Content Negotiation:** Validate `Content-Type: application/json` and `Accept` listing both `application/json` and `text/event-stream`.
3. **Stage 3 — JSON-RPC Envelope Parse:** Parse the JSON-RPC object and classify Request Object vs. Notification Object. Notification Objects MUST NOT be rejected with `-32020 HeaderMismatch`.
4. **Stage 4 — MCP `2026-07-28` Header/Body Consistency (`-32020 HeaderMismatch`):** For authenticated Request Objects only, verify `MCP-Protocol-Version`, `Mcp-Method`, and applicable `Mcp-Name` (decoding Base64 sentinel first) against the corresponding body fields. Any missing, malformed, or mismatched required header MUST fail closed with HTTP `400 Bad Request` and JSON-RPC `-32020 HeaderMismatch`.
5. **Stage 5 — Authorization & Method Dispatch:** Enforce scope/resource authorization for the authenticated `principal` and dispatch to `MemoryReadPort` or target tool.

## 7. Falsifiable Fail-Closed Negative Test Vectors

| Vector ID | Trigger Scenario | Required Fail-Closed Outcome |
|---|---|---|
| `V-BMCP-01` | Request targets `Candidate`, `Superseded`, `Archived`, or `Unknown` version (with or without grant) | Reject with `VERSION_DENIED` |
| `V-BMCP-02` | Direct transition `Archived -> Candidate` or `Superseded -> Canonical Current` | Reject with `VERSION_TRANSITION_DENIED` |
| `V-BMCP-03` | `Deprecated` version request with expired `expires_at` or mismatched `scope_ref` | Reject with `GRANT_INVALID` |
| `V-BMCP-04` | `Deprecated` version request while revocation list is unreachable or stale | Reject with `GRANT_REVOCATION_UNAVAILABLE` |
| `V-BMCP-05` | `CompatibilityBundleManifest` with mismatched `h_artifact_sha256` | Reject with `BUNDLE_MANIFEST_INVALID` |
| `V-BMCP-06` | Production bundle promotion while `signature_verification_gate` is `NOT_IMPLEMENTED` | Reject with `BUNDLE_SIGNATURE_UNVERIFIED` |
| `V-BMCP-07` | `AppliedAttestation` using `v2+range-index` with overlapping `entry_start_byte < prev_end` | Reject as `INCOMPLETE` (Full Applied prohibited) |
| `V-BMCP-08` | `AppliedAttestation` with missing or unrecognized `algorithm_profile` | Reject with `UNKNOWN_PROFILE` |
| `V-BMCP-09` | Cross-layer replay with identical idempotency tuple and altered semantic payload digest | Reject with `IDEMPOTENCY_CONFLICT` |
| `V-BMCP-10` | Unauthenticated MCP `2026-07-28` `tools/call` carrying a mismatched `Mcp-Name` header | Stage 1 fails closed with `UNAUTHENTICATED` (never `-32020`) |
