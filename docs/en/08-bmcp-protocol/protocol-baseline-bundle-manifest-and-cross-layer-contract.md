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
- Source revision: 0ca0bb06854dfcf756292745e18bd590faf1a294
- Chinese counterpart: [BMCP 协议基线、兼容 Bundle Manifest 与跨层收敛契约](../../zh-CN/08-bmcp-protocol/protocol-baseline-bundle-manifest-and-cross-layer-contract.md)

**Authority & Scope:** Pure-architecture normative contract under `08-bmcp-protocol/` converging Issues `#3122` (L48 gate alignment, `Informative` 6→4 projection, `legacy_compat_grant` schema hardening, and `bmcp://` SSOT), `#3104` (CF-009 protocol baseline anchor, CF-012 C/H/Storage Compatibility Bundle Manifest, CF-011 cross-owner `AppliedAttestation` closure), and `#3100` (`AppliedAttestation` 1:1 fragment metadata degradation, E/G/C/H four-layer idempotency projection, and MCP `2026-07-28` authentication vs. `-32020 HeaderMismatch` evaluation order). Related umbrella: `#1873`.

## 1. Protocol Baseline Anchor & Phase 1 Non-Claims (CF-009, `#3122`, `#3104`)

1. **Sole Phase 1 Baseline Anchor:** Per `OWNER_RULING_20261202#16` recorded in `08-bmcp-protocol/version-release-policy.yaml`, the sole `DECIDED` Phase 1 BMCP protocol baseline artifact is `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` (`$id`: `https://schemas.aimemorybrainarchitecture.invalid/bmcp.coc-jf10-unified/1.2.17`, wire `schema_version`: `1.3.0`, exact file SHA-256: `61f5f659f98e6e77d8a3335fb57104e0668f1aec9e19d378b0e12171bf018381`). `Canonical Current` remains `NOT_DECLARED`. Implementations MUST NOT promote `Phase 1 Baseline` into an undeclared `Canonical Current` slot.
2. **L48 Gate & Checker Boundary Preservation:** This contract strictly preserves the L48 gate of `08-bmcp-protocol/version-lifecycle-state-machine.md`: governance MUST NOT add unknown keys to `08-bmcp-protocol/version-release-policy.yaml`, MUST NOT inject 6-state lifecycle labels into `allowed_artifact_statuses` (`CANDIDATE`, `DECIDED`, `SUPERSEDED`, `ARCHIVED`), and MUST NOT alter `08-bmcp-protocol/scripts/check_version_release_policy.py` in this pure-architecture baseline. Furthermore, documents MUST NOT claim that `check_version_release_policy.py` machine-verifies all 6-state lifecycle transition rules.
3. **`bmcp://` & MCP Transport SSOT Boundary:** `08-bmcp-protocol/` is the sole normative SSOT for logical `bmcp://` URI syntax and the MCP Streamable HTTP transport boundary. Binary wire framing and BMCP `1.3.0` post-baseline extensions are explicitly deferred to Phase 2 and MUST NOT block Phase 1 freeze.
4. **Honest Phase 1 Implementation Red Lines:** `version-release-policy.yaml` currently records `cryptographic_verification: NOT_IMPLEMENTED` and `runtime_implementation_status: NOT_IMPLEMENTED`. Until verified runtime implementations and cryptographic verifier suites pass independent conformance, documents and manifests MUST NOT claim runtime enforcement or cryptographic verification as implemented.

## 2. Lifecycle SSOT Delegation, Informative 6→4 Projection & `legacy_compat_grant` (`#3122`)

### 2.1 Sole SSOT for the 6×6 State Transition Matrix

`08-bmcp-protocol/version-lifecycle-state-machine.md` (§2–§5) and `08-bmcp-protocol/version-release-policy.yaml` remain the **sole normative SSOT** for the 6-state BMCP lifecycle (`Candidate`, `Phase 1 Baseline`, `Canonical Current`, `Deprecated`, `Superseded`, `Archived`) and its 36-cell `source_state × target_state` transition matrix. This contract introduces **zero parallel transition matrices** and inherits all 8 permitted transitions and 28 forbidden cells verbatim from `version-lifecycle-state-machine.md` §3:

- Direct shortcuts forbidden by §3—including `Candidate -> Archived`, `Phase 1 Baseline -> Superseded`, `Deprecated -> Archived`, any self-loop, and any rollback out of `Archived`—MUST fail closed with `VERSION_TRANSITION_DENIED`.
- Every permitted transition into `Superseded` MUST satisfy the complete §3 preconditions (active `Admission Close Fence`, proven zero in-flight requests while fenced, compatibility window close proof, and dual-signed `supersession_records`).

### 2.2 Informative 6-State-to-4-State YAML Projection

**Informative only** (does not alter `version-release-policy.yaml` schema or checker):

| 6-State Lifecycle Label | YAML `allowed_artifact_statuses` | Slot Disambiguator in `version-release-policy.yaml` |
|---|---|---|
| `Candidate` | `CANDIDATE` | Registered artifact not in `phase1_baseline_declaration` or `canonical_current_declaration` |
| `Phase 1 Baseline` | `DECIDED` | Referenced by `phase1_baseline_declaration.artifact` |
| `Canonical Current` | `DECIDED` | Referenced by `canonical_current_declaration.artifact` (currently `NOT_DECLARED`) |
| `Deprecated` | `DECIDED` | Marked deprecated via Owner H+A sunset notice prior to supersession |
| `Superseded` | `SUPERSEDED` | Recorded in `supersession_records` |
| `Archived` | `ARCHIVED` | Retired historical artifact; read-only audit retention |

### 2.3 Request Disposition & Machine-Decidable `legacy_compat_grant` Contract

1. **Default-Deny Non-Active States:** Requests targeting `Candidate`, `Superseded`, `Archived`, or `Unknown` protocol versions MUST ignore any supplied compatibility grant and MUST fail closed with `VERSION_DENIED`.
2. **Active States:** Requests targeting `Phase 1 Baseline` or `Canonical Current` proceed to bundle and transport validation without a compatibility grant.
3. **Current-Runtime `Deprecated` Gate:** Per `version-lifecycle-state-machine.md` §5.1, until the independent `legacy_compat_grant` schema, validator, and runtime enforcement are formally approved and enabled, ALL new requests targeting a `Deprecated` version MUST fail closed with `VERSION_DENIED` regardless of any supplied grant.
4. **Machine-Decidable `legacy_compat_grant` Schema (Future-Enabled Contract):** Once approved and enabled, every `legacy_compat_grant` MUST be an immutable record aligned with the Issue `#3122` acceptance contract and containing all required typed fields:
   - `grant_id` (`string`, non-empty ASCII UUIDv4, globally unique);
   - `target_version` (`string`, exact numeric SemVer `major.minor.patch` matching the requested deprecated artifact; wildcards prohibited);
   - `scope_ref` (`object`, canonical resolved `ScopeRef` + authorized caller/operation set; exact match only);
   - `issued_at` (`string`, RFC 3339 UTC timestamp with `Z` suffix; issuance/start bound satisfying `issued_at < expires_at`, `expires_at - issued_at <= policy_max_ttl` where `policy_max_ttl <= 2592000` seconds / 30 days, and `issued_at <= now_utc < expires_at`);
   - `expires_at` (`string`, RFC 3339 UTC timestamp with `Z` suffix; with issuance/start bound `issued_at < expires_at`, `expires_at - issued_at <= policy_max_ttl` where `policy_max_ttl <= 2592000` seconds / 30 days, valid iff `issued_at <= now_utc < expires_at`);
   - `revocation_epoch` (`u64`, monotonic integer verified against the authoritative `current_epoch`, requiring exact equality `grant.revocation_epoch == current_epoch` plus explicit non-membership of `grant_id` in the authoritative revocation list; `grant.revocation_epoch < current_epoch` indicates a revoked grant and `grant.revocation_epoch > current_epoch` indicates an invalid/mismatched future epoch);
   - `approver_signature_ref` (`object`, dual-owner approval proof from distinct Owner H and Owner A referencing active registered trust-root key IDs and an allowlisted signature algorithm, no downgrade, covering all grant fields);
   - `audit_warning_code` (`string`, fixed constant `BMCP_DEPRECATED_LEGACY_COMPAT_ADMITTED`).
5. **Fail-Closed Verification:**
   - **Invalid Grant (`GRANT_INVALID`):** Any missing/unknown field, invalid type, future issuance timestamp (`issued_at > now_utc`), expired/out-of-window `expires_at`, violation of any time inequality (`issued_at < expires_at`, `expires_at - issued_at <= policy_max_ttl`, or `issued_at <= now_utc < expires_at`), TTL exceeding `policy_max_ttl`, `target_version` or `scope_ref` mismatch, `revocation_epoch < current_epoch` (revoked), `revocation_epoch > current_epoch` or any invalid/mismatched epoch, revoked `grant_id`, or `approver_signature_ref` verification failure MUST fail closed with `GRANT_INVALID`.
   - **Unavailable Revocation Authority (`GRANT_REVOCATION_UNAVAILABLE`):** Whenever the revocation epoch data source is unreachable or the authoritative revocation view is unavailable/indeterminate (or the signing key trust-root state cannot be resolved), verification MUST fail closed with `GRANT_REVOCATION_UNAVAILABLE`.

## 3. Unified C / H / Storage Compatibility Bundle Manifest (CF-012, `#3104`)

To eliminate drift between C Provider Outcome profiles, H wire schemas, and Storage recovery contracts, every cross-owner release or verification boundary MUST resolve against one immutable `CompatibilityBundleManifest` pinning all three owners by version and SHA-256 digest:

| Field | Owner | Normative Constraint |
|---|---|---|
| `bundle_id` | H / Arch | Unique immutable identifier for the compatibility bundle |
| `bundle_version` | H / Arch | Numeric SemVer tuple (`major.minor.patch`); lexicographic ordering prohibited |
| `c_provider_outcome_profile_id` | C | Exact C Provider Outcome profile identifier bound to `SideEffectStatus` proof rules |
| `c_provider_outcome_profile_version` | C | Exact immutable SemVer revision of the C Provider Outcome profile |
| `c_provider_outcome_profile_sha256` | C | Lowercase 64-hex SHA-256 over canonical C profile specification/schema bytes |
| `h_wire_schema_id` | H | Exact registered `$id` from `version-release-policy.yaml` |
| `h_artifact_revision` | H | Exact artifact revision (`1.2.17`) paired with wire `h_wire_schema_version` (`1.3.0`) |
| `h_artifact_sha256` | H | Lowercase 64-hex SHA-256 over exact schema artifact bytes (`61f5f659f98e6e77d8a3335fb57104e0668f1aec9e19d378b0e12171bf018381`) |
| `storage_recovery_contract_ref` | Storage | Exact path and work-item anchor `10-storage-consistency/storage-physical-consistency-contract.md` (`AID-2026-098`) |
| `storage_recovery_contract_version` | Storage | Exact immutable SemVer 2.0.0 version string declared by the Storage recovery contract (currently `0.1.0-draft`, including its prerelease identifier); exact equality required, wildcards and lexicographic comparison prohibited |
| `storage_recovery_contract_sha256` | Storage | Lowercase 64-hex SHA-256 over exact Storage contract bytes (`1afdff9baab01a29b5f36e4c670ad0e765e42d41d728c6d950c11f7333dba5f0`) |
| `effective_lifecycle_state` | H | One of the 6 states in `version-lifecycle-state-machine.md`; Phase 1 baseline binds `Phase 1 Baseline` |
| `signature_verification_gate` | I / H | Records trust-root verification state; `NOT_IMPLEMENTED` fails closed for production promotion |

1. **Three-Owner Atomic Binding:** Consumers MUST verify that ALL THREE owners' immutable identifiers, versions, and SHA-256 digests (`c_provider_outcome_profile_*`, `h_wire_schema_id`/`h_artifact_revision`/`h_artifact_sha256`, and `storage_recovery_contract_ref`/`storage_recovery_contract_version`/`storage_recovery_contract_sha256`) match the pinned artifacts before accepting any cross-owner handoff; all three Storage fields MUST be present, correctly typed, and bind the same immutable contract revision. The version MUST be an exact SemVer 2.0.0 string (including any prerelease identifier), and the digest MUST be lowercase 64-hex SHA-256 of the corresponding exact bytes. Any omission, unknown field, malformed value, version/digest mismatch, or cross-owner conflict MUST fail closed with `BUNDLE_MANIFEST_INVALID`.
2. **Signature Gate:** Production admission MUST fail closed with `BUNDLE_SIGNATURE_UNVERIFIED` whenever `signature_verification_gate` is `NOT_IMPLEMENTED`, unverified, expired, or indeterminate.

## 4. Cross-Owner `AppliedAttestation` Closure & Range-Index Degradation (CF-011, `#3104`, `#3100`)

### 4.1 Six-Owner `AppliedAttestation` Field & Authority Separation

G-side delivery confirmation (`DeliveryId` / `AttemptId` / `ACK`) proves only transport/delivery receipt; it MUST NOT be conflated with Adapter inference-boundary `Applied` proof. Furthermore, **C produces candidate coverage evidence, whereas G is the sole verifier and authority that projects final `Applied` state**.

| Owner | Authoritative Fields Bound in `AppliedAttestation` | Boundary & Persistence Rule |
|---|---|---|
| **G (`06-memory-context`)** | `context_id`, `context_session_id`, `context_version_id`, `context_version_sequence` (`u64` sequence, alias `context_version`), `snapshot_digest` (`algorithm_profile`, `value`), `verification` (`result`, `verifier_id`, `verified_at`) | Owns committed snapshot identity and is the **sole authority** that validates C/H/I/D/Storage evidence to project final `Applied` state; `ACK` alone never advances `Applied` |
| **C (`07-agent-integration`)** | `agent_instance_id`, `adapter_id`, `adapter_instance_id`, `inference_boundary_id`, `inference_request_id`, `applied_at`, `region_registry_id`, `region_registry_version`, `region_inventory` (or `v2+range-index` `RegionSpanManifest` + `EntryOffsetTable`), `managed_region_id`, `managed_region_digest` (`algorithm_profile`, `value`), `final_request_digest`, `c_submit_outcome_ref`, `side_effect_status`, `candidate_coverage_claim` (`coverage`) | Produces inference-request assembly evidence, `CSubmitOutcome` join evidence, and candidate `coverage` claim; MUST NOT unilaterally project or advance G `Applied` |
| **H (`08-bmcp-protocol`)** | `evidence_schema`, `attestation_id` (alias `applied_attestation_id`), `delivery_id`, `delivery_attempt_id` (alias `attempt_id`), `adapter_capability_epoch`, `algorithm_profile` | Owns wire envelope, replay ledger receipt, and capability epoch correlation |
| **I (`09-security-governance`)** | `authenticated_principal_ref`, `permission_epoch`, `issuer` (`principal_id`, `key_id`, `signature`; aliases `issuer_ref`, `attestation_signature_ref`) | Owns identity binding, authorization epoch, and signature trust chain |
| **D (`03-memory-brain`)** | `canonical_commit_sequence`, `forget_fence_currentness_proof_ref`, `forget_fence_currentness_proof_digest`, `forget_fence_namespace_ref`, `forget_fence_generation_high_water` | Owns canonical commit sequencing and ForgetFence currentness; stale or missing proof MUST fail closed |
| **Storage (`10-storage-consistency`)** | `durable_receipt_ref`, `recovery_cutoff_ref` | Owns only physical persistence and recovery anchors per `AID-2026-098`; MUST NOT mint or reassign `canonical_commit_sequence`, which is authoritative to D |

1. **Persistence & Crash-Recovery Linearization:** D is the sole authority that mints and assigns `canonical_commit_sequence`; Storage persists the resulting domain mutation and supplies only the physical durability/recovery anchors (`durable_receipt_ref`, `recovery_cutoff_ref`) under `AID-2026-098`, and MUST NOT mint or reassign that sequence. H protocol receipt/replay metadata resides in the H durable ledger; crash recovery resides in Storage. An H admission receipt MUST NOT be interpreted as a Storage business commit or G `Applied` state. After a crash, any attestation lacking either a durable Storage recovery anchor or a verified `CSubmitOutcome` join MUST remain `UNKNOWN` and MUST NOT be promoted to `Applied` / `COMPLETE`.
2. **Mandatory Field Closure (`APPLIED-EVIDENCE-01`):** Every `AppliedAttestation` MUST bind all mandatory fields across G, C, H, I, D, and Storage above (including `context_session_id`, `agent_instance_id`, `adapter_id`, `adapter_instance_id`, `inference_boundary_id`, `inference_request_id`, `applied_at`, `managed_region_id`, `managed_region_digest`, and `region_inventory` / `v2+range-index` manifest); omitting or mismatching any required field MUST fail closed as `INCOMPLETE` / `UNKNOWN` and MUST NOT advance G `Applied`.

### 4.2 Contiguous Byte-Range / Block-Index Profile (`#3100` Constant-Factor Metadata Degradation)

To eliminate redundant per-entry physical fragment envelopes in `AE-02-01B/D` without mutating frozen `v1` (`agent-integration/managed-region/v1+sha-256`), this contract defines the explicitly versioned candidate profile `agent-integration/managed-region/v2+range-index`. Per-entry offset indexing remains linear $O(N)$ in entry count so exact byte slices stay mechanically verifiable, while eliminating $N$ repeated physical fragment wrappers (`fragment_id`, repeated `region_registry_id`, `region_registry_version`, and `region_instance_id`):

**Profile status and current-verifier boundary (normative):** `agent-integration/managed-region/v2+range-index` is a prospective v2 wire/index profile, not an amendment to the currently normative v1 evidence contract. The current `07-agent-integration/applied-evidence-contract.md` (`AE-02-01A`–`AE-02-01D`) is v1-only: its profile checks accept exactly `agent-integration/managed-region/v1+sha-256`, and its coverage contract requires one physical fragment wrapper per entry with per-fragment `fragment_id` and repeated registry identity fields. Therefore `v2+range-index` is **NOT eligible to produce `COMPLETE`** under the current v1-only contract. Any v1-only verifier encountering `v2+range-index` MUST fail closed under `AE-02-01C` as `UnknownProfile`; until an explicit v2 profile amendment is ratified in `07-agent-integration/applied-evidence-contract.md`, every `COMPLETE` attestation MUST use the v1 profile and satisfy the existing v1 `AE-02-01A`–`AE-02-01D` contract, including its physical-fragment requirements.

**Proposed v2-specific `APPLIED-EVIDENCE-01` activation and verification contract (must be ratified before enablement):** The following `AE-02-01A-v2` through `AE-02-01D-v2` requirements define the complete profile-specific amendment that MUST be explicitly ratified in `07-agent-integration/applied-evidence-contract.md`; this document alone does not activate v2:

- **`AE-02-01A-v2` — canonical profile and digest:** A verifier declaring v2 support MUST explicitly recognize the exact profile identifier `agent-integration/managed-region/v2+range-index` and its v2 canonical digest framing. Recognition is profile-specific and MUST NOT alter the v1 identifier, digest framing, or acceptance rules. A verifier that has not declared and implemented v2 support MUST reject this identifier as `UnknownProfile`.
- **`AE-02-01B-v2` — contiguous protected-region representation:** Replace the v1 per-entry physical-fragment-wrapper representation only for v2-capable verifiers with one contiguous authorized protected-region byte span, one authoritative `RegionSpanManifest`, and one ordered `EntryOffsetTable`. The v2 verifier MUST establish exact full-region coverage, contiguous non-overlapping byte ranges, exact rendered-byte equality, and exclusion of all protected/out-of-scope regions; v1 physical-fragment requirements remain unchanged.
- **`AE-02-01C-v2` — explicit profile compatibility:** The authenticated attestation MUST bind the exact v2 profile identifier and its digest to the same delivery attempt and authoritative snapshot. Only a verifier explicitly declaring v2 support and implementing `AE-02-01A-v2`–`AE-02-01D-v2` may accept this profile. Unknown, absent, mismatched, unauthenticated, or unsupported profile/digest pairs MUST fail closed; no profile guessing, downgrade, or v1 fallback is permitted.

**Deterministic v2 canonical digest serialization (normative):** All digest fields MUST be exactly 64 lowercase hexadecimal characters representing SHA-256; when a digest is incorporated into another digest frame, `raw_32bytes(digest)` means decoding those 64 hex characters to exactly 32 raw bytes. All length/count/offset integers use unsigned big-endian encoding (`uint32_be` or `uint64_be`) with no alternate widths. Every domain prefix below is the exact UTF-8 byte sequence shown, including its terminal NUL byte (`\0`); `||` denotes byte concatenation, and `sha256(...)` returns the lowercase 64-character hexadecimal digest. `protected_region_bytes` is the exact contiguous authorized region byte span. `utf8(entry_id_i)` is the exact UTF-8 encoding of the entry ID without normalization; its length is the number of encoded bytes. The shared registry identity is serialized in this fixed field order: `region_registry_id`, `region_registry_version`, `region_id`, `region_instance_id`; each value is encoded as UTF-8 and framed as `uint32_be(len(utf8(value))) || utf8(value)`. `region_registry_version` MUST use its canonical base-10 integer string (no sign or leading zeroes, except `0`). The three digest fields are defined exactly as follows:

1. `RegionSpanManifest.protected_region_digest`: `sha256("aimba.applied_evidence.v2.region\0" || uint64_be(len(protected_region_bytes)) || protected_region_bytes)`.
2. `RegionSpanManifest.entry_offset_table_digest`: `sha256("aimba.applied_evidence.v2.offsets\0" || uint32_be(N) || concat_{i=0..N-1}(uint32_be(len(entry_id_i)) || utf8(entry_id_i) || uint64_be(byte_start_i) || uint64_be(byte_end_i)))`, covering all `N` ordered entries in `EntryOffsetTable`.
3. `RegionSpanManifest.canonical_v2_digest`: `sha256("aimba.applied_evidence.v2.envelope\0" || uint32_be(len("v2+range-index")) || utf8("v2+range-index") || canonical_registry_identity_bytes || raw_32bytes(protected_region_digest) || raw_32bytes(entry_offset_table_digest))`.

`AE-02-01D-v2` MUST recompute and verify all three digests deterministically against the observed `RegionSpanManifest`, the complete ordered `EntryOffsetTable`, and the exact contiguous protected-region bytes; any missing, malformed, non-canonical, or mismatched value MUST fail closed. These v2 framing rules MUST NOT alter the frozen v1 contract or its digest framing.

- **`AE-02-01D-v2` — evidence equivalence and closure:** `RegionSpanManifest` MUST carry the shared registry identity fields (`region_registry_id`, `region_registry_version`, `region_id`, `region_instance_id`), the region digest, and the protected-region-isolation proof once for the complete region. `EntryOffsetTable` MUST contain exactly one ordered row per authoritative snapshot entry; for every index `i`, `EntryOffsetTable[i].entry_id == authoritative_snapshot.entries[i].entry_id`, entry IDs MUST be unique, and byte spans MUST be in-bounds, contiguous, and non-overlapping while exactly covering the authorized region. This single-manifest plus offset-table proof is the v2 equivalent of the v1 repeated per-fragment registry identity and fragment-coverage checks; it MUST NOT be treated as satisfying v1 `AE-02-01D` as-is.

1. **Single Region Envelope + Packed Offset Table:** The authoritative request assembler emits one `RegionSpanManifest` (`region_registry_id: "agent-integration/context-region-registry"`, `region_registry_version: 1`, `region_id: "brain-managed-memory"`, `region_instance_id`, `region_start_byte`, `region_end_byte`, `entry_count`) and one ordered `EntryOffsetTable` of packed 4-tuples `(entry_index, entry_id, entry_start_byte, entry_end_byte)`.
2. **Strict Zero-Gap Byte-Coverage & Empty-Region Invariants:**
   - For an empty snapshot (`entry_count == 0`), the manifest MUST satisfy `region_start_byte == region_end_byte <= len(R)` and `len(EntryOffsetTable) == 0`; the authoritative snapshot MUST also have zero entries.
   - For a non-empty snapshot (`entry_count > 0`), the table MUST satisfy `len(EntryOffsetTable) == entry_count == len(authoritative_snapshot.entries)`, `entry_start_byte[0] == region_start_byte`, `entry_end_byte[entry_count - 1] == region_end_byte`, and for every `i` in `0..entry_count - 1`: `entry_index == i`, `EntryOffsetTable[i].entry_id == authoritative_snapshot.entries[i].entry_id`, `region_start_byte <= entry_start_byte[i] <= entry_end_byte[i] <= region_end_byte <= len(R)`, `entry_end_byte[i] - entry_start_byte[i] == rendered_bytes[i]`, exact byte equality `R[entry_start_byte[i]:entry_end_byte[i]] == UTF8(rendered_content[i])`, and for `i > 0`, `entry_start_byte[i] == entry_end_byte[i - 1]`. `EntryOffsetTable` and `authoritative_snapshot.entries` MUST form a unique, ordered, 1:1 bijection: every entry ID MUST be unique in each collection and the equality above MUST hold at every index; unverified gaps, overlaps, duplicate IDs, reordered/missing/extra entries, or omitted boundary bytes fail closed as `INCOMPLETE`.
3. **Manifest Identity & Protected-Region Isolation:** Verifiers MUST validate the complete `RegionSpanManifest` identity (`region_registry_id`, `region_registry_version`, `region_id`, `region_instance_id`) against the authoritative registry and snapshot, and MUST prove that the declared byte span is wholly contained in the authorized `brain-managed-memory` region and does not overlap, cross, or disclose any protected/out-of-scope region. Any identity mismatch, ambiguous registry binding, or protected-region intersection MUST fail closed as `INCOMPLETE` / `UNKNOWN`; no inferred identity or widened region boundary is permitted.
4. **Digest Preservation, Evidence Closure & Zero Silent Downgrade:** Under the currently ratified v1-only `07-agent-integration/applied-evidence-contract.md`, `COMPLETE` MUST be based only on the v1 profile and all existing v1 `AE-02-01A`–`AE-02-01D` checks, including the one-physical-fragment-per-entry and repeated per-fragment identity requirements. `v2+range-index` MUST NOT be declared `COMPLETE` under those v1 checks. It MAY be declared `COMPLETE` only after the explicit v2 amendment in `07-agent-integration/applied-evidence-contract.md` is ratified and active, the verifier explicitly declares v2 support, and ALL `AE-02-01A-v2` through `AE-02-01D-v2` checks above pass; otherwise it MUST fail closed as `INCOMPLETE` / `UNKNOWN` (or `UnknownProfile` for a v1-only/unsupported verifier). Verifiers MUST match the selected profile identifier and digest by exact byte equality; unknown, missing, mismatched, or unsupported profiles MUST fail closed, with no silent fallback or downgrade.

## 5. Four-Layer `E / G / C / H` Idempotency Namespace Tuple Projection (`#3100`)

To resolve the four-layer idempotency tuple split across `04`, `06`, `07`, and `08`, every cross-layer hop MUST preserve exact deterministic dimension projection without lossy truncation:

| Canonical Dimension | Layer E (`04`, 7-tuple) | Layer G (`06`, 4-tuple) | Layer C/G-Delivery (`07`, 5-tuple) | Layer H (`08`, 8-tuple durable / 6-tuple wire) |
|---|---|---|---|---|
| Protocol Domain | Implicit (`compiler`) | Implicit (`context-mvcc`) | Implicit (`delivery`) | `protocol_domain` |
| Authority / Issuer | `issuer_ref` + `producer_identity_ref` | Authenticated caller authority | `authority` | `authority_ref` |
| Principal | `authenticated_principal_ref` | `principal` | Bound request auth attribute | `authenticated_principal_ref` (`principal_ref`, mandatory durable H dimension) |
| Isolation / Scope | `security_domain_ref` + `validated_scope_binding` | `context_id` (authorized under scope) | `tenant/scope` | `tenant_or_scope_ref` (`tenant_ref`) |
| Tool / Target | Bound operation context | Bound operation context | Bound target context | `tool_ref` (mandatory durable H dimension) |
| Operation Discriminator | `operation_family` | `operation_family` | `operation_kind` | `operation_kind` |
| Key Encoding Profile | Versioned canonical profile | Versioned canonical profile | `key_profile` | `key_profile` |
| Caller Opaque Key | `caller_idempotency_key` | `caller_key` | `key` | `idempotency_key` |

1. **Deterministic Cross-Layer Projection Rules:**
   - **Principal-Scoped H Duplicate Identity & Pre-Lookup I Authorization:** Before any H idempotency ledger lookup, `DUPLICATE` / `IDEMPOTENCY_CONFLICT` disposition, or forwarding to E (7-tuple) or G (4-tuple), H MUST obtain and verify the caller's `authenticated_principal_ref` and current authorization from I for the request; any missing, unauthenticated, or unauthorized principal MUST fail closed with `IDEMPOTENCY_IDENTITY_INVALID`. Reconciled normatively with `h-idempotency-namespace-and-replay-boundary-contract.md` §3.1 (which supersedes the legacy 6-component wire tuple), H's durable duplicate identity MUST be the 8-component principal-and-tool-scoped tuple `(protocol_domain, authority_ref, tenant_or_scope_ref, authenticated_principal_ref, tool_ref, operation_kind, key_profile, idempotency_key)`. H MUST NOT silently fall back to the legacy 6-tuple. Consequently, two distinct principals—even when both are authorized by I for the same `(authority_ref, tenant_or_scope_ref, tool_ref, operation_kind)`—MUST resolve to disjoint H duplicate identities; H MUST NOT return one principal's `DUPLICATE` receipt to another principal, MUST NOT trigger cross-principal `IDEMPOTENCY_CONFLICT` or disclose the existence of another principal's key/receipt, and MUST NOT replay or forward an operation across principals.
   - `H -> C/G-Delivery`: `authority = authority_ref`, `tenant/scope = tenant_or_scope_ref`, `operation_kind = operation_kind`, `key_profile = key_profile`, `key = idempotency_key`, with `protocol_domain` and `authenticated_principal_ref` carried as bound request context.
   - `C/G-Delivery -> G`: `principal = authenticated_principal_ref`, `context_id = resolved_context_id(tenant/scope)`, `operation_family = map_op_family(operation_kind)`, `caller_key = length_prefixed(key_profile, key)`.
   - `H -> E`: `issuer_ref` is resolved only from the issuer of an I-trust-chain-verified credential/attestation; `authenticated_principal_ref` is resolved only from I's authenticated result for the trusted transport context; `producer_identity_ref` is resolved only by I's ProducerIdentity registry from the authenticated workload/producer identity. Resolve and compare these three independently against the bound H request context; MUST NOT derive or substitute one from `authority_ref`, from one another, or from payload claims. Any missing, unauthenticated/unverified, malformed, or cross-layer-conflicting value MUST reject with `IDEMPOTENCY_IDENTITY_INVALID`; no silent downgrade or default fallback is permitted.
   - `security_domain_ref` is resolved only from I's current authorization decision; `validated_scope_binding` is produced only by I after authorizing the B-typed `tenant_or_scope_ref` and applying its bound canonicalization profile. `resolved_context_id(tenant, scope)` accepts only the authenticated tenant and a B-typed, validated, normalized ScopeRef, then performs an exact lookup by composite key `(tenant, canonical_scope_ref)` in G's authoritative Context registry. Missing registration, non-unique resolution, unbound canonicalization profile, or out-of-domain input MUST reject with `CONTEXT_MAPPING_INVALID`; tenant-only, default-Context, and string-prefix fallback are prohibited.
   - `map_op_family(operation_kind)` accepts only a normalized non-empty `operation_kind` and performs exact-key lookup in the version-pinned G operation-family mapping registry bound to the request; the result MUST be exactly one member of that registry's closed finite `operation_family` enum. Unknown/unregistered keys, duplicate or ambiguous mappings, unregistered enum values, missing/mismatched registry version, or out-of-domain input MUST reject with `OPERATION_FAMILY_INVALID`; guessed mappings, wildcard matching, and default families are prohibited.
   - `operation_family = map_op_family(operation_kind)`; `caller_idempotency_key = length_prefixed(key_profile, idempotency_key)`.
2. **Anti-Collision Canonical Framing:** Every layer MUST serialize its tuple using an explicit domain prefix (`idempotency/v1/E`, `idempotency/v1/G`, `idempotency/v1/C`, or `idempotency/v1/H`) followed by `u32_be(len(dim_k)) || utf8(dim_k)` for each ordered dimension (with Layer H's `idempotency/v1/H` canonical ledger key serializing all 8 components of `HIdempotencyIdentity`, including I-verified `authenticated_principal_ref` and `tool_ref`, in fixed canonical order); raw delimiter concatenation is prohibited.
3. **Excluded Volatile Attributes:** `attempt_id`, `correlation_id`, mutable `session_id`, and retry timestamps MUST NOT be injected into any layer's idempotency uniqueness tuple.
4. **Deterministic Disposition:** Within the same principal-scoped canonical tuple, equal canonical tuple + equal canonical semantic request digest MUST return `DUPLICATE` (original receipt, zero duplicate side effect), and equal canonical tuple + unequal canonical semantic request digest MUST fail closed with `IDEMPOTENCY_CONFLICT` while preserving evidence of both declarations.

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
| `V-BMCP-02` | Forbidden transition `Phase 1 Baseline -> Superseded`, `Candidate -> Archived`, or `Archived -> Candidate` | Reject with `VERSION_TRANSITION_DENIED` |
| `V-BMCP-03` | `Deprecated` request with missing field, invalid `approver_signature_ref`, future `issued_at > now_utc` (or any violation of `issued_at <= now_utc < expires_at`), expired `expires_at`, TTL > `policy_max_ttl`, or `target_version`/`scope_ref` mismatch | Reject with `GRANT_INVALID` |
| `V-BMCP-04` | `Deprecated` request while revocation epoch data source is unreachable, authoritative revocation view is unavailable, or signing key trust-root state is unresolvable | Reject with `GRANT_REVOCATION_UNAVAILABLE` |
| `V-BMCP-05` | `CompatibilityBundleManifest` with mismatched `c_provider_outcome_profile_sha256`, `h_artifact_sha256`, or `storage_recovery_contract_version` or `storage_recovery_contract_sha256` | Reject with `BUNDLE_MANIFEST_INVALID` |
| `V-BMCP-06` | Production bundle promotion while `signature_verification_gate` is `NOT_IMPLEMENTED` | Reject with `BUNDLE_SIGNATURE_UNVERIFIED` |
| `V-BMCP-07` | `AppliedAttestation` using `v2+range-index` with overlapping `entry_start_byte[i] < entry_end_byte[i-1]` | Reject as `INCOMPLETE` (G `Applied` prohibited) |
| `V-BMCP-08` | `AppliedAttestation` with missing or unrecognized `algorithm_profile` | Reject with `UNKNOWN_PROFILE` |
| `V-BMCP-09` | Cross-layer replay with identical idempotency tuple and altered semantic payload digest | Reject with `IDEMPOTENCY_CONFLICT` |
| `V-BMCP-10` | Unauthenticated MCP `2026-07-28` `tools/call` carrying a mismatched `Mcp-Name` header | Stage 1 fails closed with `UNAUTHENTICATED` (never `-32020`) |
| `V-BMCP-11` | `AppliedAttestation` using `v2+range-index` with gap `entry_start_byte[i] > entry_end_byte[i-1]` or omitted tail `entry_end_byte[n-1] < region_end_byte` | Reject as `INCOMPLETE` (G `Applied` prohibited) |
| `V-BMCP-12` | H-to-E `issuer_ref`, `authenticated_principal_ref`, or `producer_identity_ref` is missing, unverified, malformed, or conflicting | Reject with `IDEMPOTENCY_IDENTITY_INVALID` |
| `V-BMCP-13` | `(tenant, canonical_scope_ref)` is unregistered, non-unique, or lacks a bound canonicalization profile | Reject with `CONTEXT_MAPPING_INVALID` |
| `V-BMCP-14` | `operation_kind` is unregistered, mapping is ambiguous, or result is outside the closed enum | Reject with `OPERATION_FAMILY_INVALID` |
| `V-BMCP-15` | `Deprecated` request with `grant.revocation_epoch < current_epoch` (revoked), `grant.revocation_epoch > current_epoch` (invalid/mismatched future epoch), or revoked `grant_id` | Reject with `GRANT_INVALID` (distinct from `GRANT_REVOCATION_UNAVAILABLE`, which applies when the revocation epoch data source is unreachable or the authoritative view is unavailable) |
| `V-BMCP-16` | `AppliedAttestation` omitting or mismatching any mandatory `APPLIED-EVIDENCE-01` identity/region field (`context_session_id`, `agent_instance_id`, `adapter_id`, `adapter_instance_id`, `inference_boundary_id`, `inference_request_id`, `applied_at`, `managed_region_id`, `managed_region_digest`, or region inventory) | Reject as `INCOMPLETE` / `UNKNOWN` (G `Applied` prohibited) |
| `V-BMCP-17` | Two distinct I-authorized principals submit the same wire tuple (`authority_ref`, `tenant_or_scope_ref`, `tool_ref`, `operation_kind`, `key_profile`, `idempotency_key`), or an unauthenticated/unauthorized principal submits a matching request | Distinct authorized principals MUST resolve to disjoint 8-component principal-scoped H duplicate identities (never cross-principal `DUPLICATE` disclosure or `IDEMPOTENCY_CONFLICT`, and never falling back to the legacy 6-tuple); unauthenticated/unauthorized callers MUST fail closed with `IDEMPOTENCY_IDENTITY_INVALID` before any ledger lookup |
