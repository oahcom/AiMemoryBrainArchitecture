---
document_metadata:
  steward: "Architecture Governance"
  domain: agent-integration
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "9bea5d697c96683ab85ad07247f88a44860b6ef594b2bbee7b21f1247a8ff2df"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Issue #2911"
        - "Wave-B Bug-05 architecture convergence"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-12-09"
      last_verification_note: "Layer-A convergence update submitted under Issue #3124 (2026-12-09, Pending-Reapproval; historical approved_version preserved); Layer-B external validator/trust sign-off and H36 test gating remain decoupled under parent #1871."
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
    canonical_scope: "Cross-owner Applied evidence, immutable source facts, and derived delivery observation contract"
    canonical_scope_id: "agent-integration/applied-evidence-contract"
    canonical_scope_keywords:
      - applied-evidence
      - cross-owner
      - context-version
      - delivery-attempt
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "07-agent-integration/applied-evidence-contract.md"
    en: null
    zh-CN: "docs/zh-CN/07-agent-integration/applied-evidence-contract.md"
---
# C/G Applied Evidence Contract

- Source: [07-agent-integration/applied-evidence-contract.md](../../../07-agent-integration/applied-evidence-contract.md)
- Source revision: e015e2c0eecf7169e074d613918583234281e746
Decision ID: APPLIED-EVIDENCE-01
Authority: user-authorized operator (delegated by account owner)
Date: 2026-11-26
Owners: C (inference-boundary attestation), G (delivery projection), H (protocol/adapter receipt)
Issues: #1124, #1135, #1180
Status: Direction decided; exact-version C/G/H acceptance pending.

## State ownership and projection
C/H own evidence of what the Adapter actually did at the inference boundary. G owns desired ContextVersion and the G DeliveryIntent/Delivery projection. G must not manufacture Applied from local persistence.

Mapping:
- G Prepared: durable DeliveryIntent exists for an exact ContextVersion.
- G Dispatched (retiring legacy `Delivered` per `context-versioning.md` §14.2): payload handoff/transport receipt exists; this does not imply C/H `Received`, `Accepted`, or `Applied`.
- C/H Received: Adapter instance received payload; G may store receipt metadata, never Applied.
- C/H Accepted: Adapter validated and accepted payload for application. G retains this as distinct attempt metadata; no additional G lifecycle state is required.
- G Applied: allowed only after G verifies a valid C/H AppliedAttestation for the exact DeliveryAttempt and ContextVersion at the final inference boundary.
- Rejected/Expired/Superseded remain distinct. Timeout/lost ACK is Unknown/Pending, never Applied and not an inferred rejection.

Delivery ID identifies the logical delivery; DeliveryAttempt ID identifies one concrete attempt. Retry creates a new Attempt ID under the same Delivery ID. Supersession creates a new logical Delivery ID or explicit successor relation. Attempt evidence is never overwritten.

## Minimum immutable AppliedAttestation record
~~~yaml
evidence_schema: "applied-attestation/v1"
attestation_id: "<stable unique ID>"
delivery_id: "<logical delivery ID>"
delivery_attempt_id: "<unique attempt ID>"
context_id: "<Context ID>"
context_session_id: "<Context Session ID>"
context_version_id: "<immutable ContextVersion ID>"
context_version_sequence: 42
region_registry_id: "agent-integration/context-region-registry"
region_registry_version: 1
region_inventory: "<complete ordered authenticated region and fragment inventory>"
snapshot_digest:
  algorithm_profile: "<approved canonical digest profile>"
  value: "<digest of exact canonical ordered snapshot bytes>"
managed_region_id: "brain-managed-memory"
managed_region_digest:
  algorithm_profile: "agent-integration/managed-region/v1+sha-256"
  value: "<64 lowercase hexadecimal characters>"
coverage: "COMPLETE"
agent_instance_id: "<Agent instance>"
adapter_id: "<Adapter>"
adapter_instance_id: "<Adapter instance>"
inference_boundary_id: "<final inference boundary>"
inference_request_id: "<specific inference request>"
applied_at: "<UTC timestamp>"
issuer:
  principal_id: "<authenticated issuer>"
  key_id: "<verification key reference>"
  signature: "<signature or immutable verifier receipt reference>"
verification:
  result: "VERIFIED"
  verifier_id: "<verifier identity>"
  verified_at: "<UTC timestamp>"
~~~

The exact cryptographic algorithm, key lifecycle and transport encoding remain subject to I/H security and protocol specifications. Until those profiles are pinned and independently verifiable, evidence is CANDIDATE and cannot be treated as verified Applied proof. The attestation binds all identity fields to the DeliveryIntent/Attempt and binds both digests to the exact ContextVersion and actual managed inference region. Numeric version alone is insufficient.

## Evidence authority and location
- C/H produce and retain the immutable attestation at the Adapter/inference-boundary evidence source.
- G durably stores an immutable reference and verification outcome in its DeliveryAttempt ledger keyed by (Delivery ID, Attempt ID); G Applied is a projection of verified evidence.
- Attestation digest and issuer/verifier references are retained for audit/replay. G may cache the projection but is not the source of inference truth.
- H transport ACK/receipt and C Adapter Accepted are separate records and cannot be relabeled Applied.
- Local file write, in-memory update, snapshot persistence or Adapter-side storage proves only Stored/Materialized (and possibly Received), never final inference-boundary Applied.

## Verification rules
Before projecting Applied, G verifies: Delivery ID and Attempt ID; Context ID/Session/immutable Version ID/sequence; snapshot digest; Agent/Adapter/instance identities; final boundary and inference request; managed-region ID/digest against actual contents; issuer authenticity/signature or verifier receipt under a pinned security profile; and non-stale status against current Context head, attempt, supersession and Forget/revocation state.

Missing, malformed, mismatched, unverifiable or stale evidence yields Unknown/Rejected according to failure class, never Applied. Historical evidence remains immutable; current-use validity is recomputed.

## Reviewer PASS/FAIL
- AP-01 PASS iff Applied requires C/H attestation from final inference boundary; else FAIL.
- AP-02 PASS iff attestation binds logical Delivery ID and unique Attempt ID; else FAIL.
- AP-03 PASS iff Context/session/immutable Version ID+sequence/snapshot digest match DeliveryIntent; else FAIL.
- AP-04 PASS iff Agent/Adapter/instance/boundary/request identities are bound and validated; else FAIL.
- AP-05 PASS iff managed-region identity and digest are included and verified against actual contents; else FAIL.
- AP-06 PASS iff issuer authenticity and verifier evidence are independently checkable under a pinned security profile; else FAIL.
- AP-07 PASS iff local persistence/materialization/receipt cannot be reported as Applied; else FAIL.
- AP-08 PASS iff Received and Accepted remain distinct from G Dispatched (retiring legacy `Delivered`) and Applied, with Accepted retained as attempt metadata; else FAIL.
- AP-09 PASS iff Unknown/lost ACK stays pending/unknown and retries use distinct Attempt IDs; else FAIL.
- AP-10 PASS iff G Applied is only a projection/reference to immutable C/H evidence and current-use validity is invalidated by supersession/Forget/revocation; else FAIL.
- AP-11 PASS iff EN/ZH-CN mirrors are semantically equivalent; else FAIL.
- AP-12 **SUPERSEDED** by APPLIED-EVIDENCE-02 / AE-02-04; comment state is not an Applied evidence criterion.


## APPLIED-EVIDENCE-02 — evidence separation and Forget suppression

This refinement records the architecture disposition for #1124, #1135, #1150 and #1127. It does not assert that provider mapping, H wire ACK, final-request visibility, or production Adapter conformance has been verified.

### AE-02-01 — two non-derivable evidence classes

`MaterializedLocally` and `AppliedAttestation` are distinct evidence classes. Neither implies, upgrades to, or can be used to reconstruct the other.

- `MaterializedLocally` is G-side evidence that a delivery artifact was locally materialized or persisted, that an idempotent replay resolved locally, or that G recorded a local delivery/ACK/receipt. It proves only the corresponding local operation and may support local recovery. It is never evidence that an external Adapter applied the context.
- `AppliedAttestation` is produced by the external Adapter at the final inference boundary. It binds the complete delivery identity (logical Delivery ID, unique DeliveryAttempt ID, Context ID, Context Session ID, immutable ContextVersion ID and sequence, Agent/Agent-instance identity, Adapter/Adapter-instance identity, inference-boundary ID and exact inference-request ID) together with the exact managed-region ID and digest. It also binds the snapshot digest and is accepted only after the issuer/Adapter identity and attestation are verified by a trusted authority under a pinned, independently verifiable trust profile.
- A G-side ACK, local persistence, local tombstone, successful idempotent replay, transport receipt, H wire ACK, or C/H Accepted record is not an `AppliedAttestation`. Even a protocol ACK is necessary evidence only where I-10 requires it; it is not sufficient to establish the complete Applied predicate.
- If any identity, digest, trust, currentness, or final-boundary evidence is absent, malformed, mismatched, stale, or unverifiable, the result remains Unknown/Pending or is rejected according to the owner-defined failure class. It MUST NOT be promoted to Applied.

### AE-02-01A — deterministic managed-region canonical bytes and digest

The following profile is normative and directly executable; a future profile document is not required to interpret it. The profile identifier is exactly `agent-integration/managed-region/v1+sha-256`. An implementation MUST reject an absent, unknown, or differently spelled profile identifier. The digest algorithm is SHA-256 over the canonical byte string below; the result is exactly 64 lowercase hexadecimal characters. There is no implicit text normalization before hashing.

**SSOT-2 Exclusive Ownership Ruling (`Issue #4243`):** This subsection (`AE-02-01A`) holds **sole exclusive normative ownership** of the profile ID `agent-integration/managed-region/v1+sha-256` (64-bit BE raw length-prefixed framing, zero JSON wrapper, exact 64 lowercase hex characters without `"sha256:"` prefix, and zero implicit Unicode normalization NFC/NFD/NFKC/NFKD). Any payload using `AIMBA-MR-V1\n`, 32-bit BE / RFC 8785 JCS headers, or `"sha256:"`-prefixed digests MUST be rejected fail-closed (`UnknownProfile` / `REJECTED`) if presented under `agent-integration/managed-region/v1+sha-256`; the JCS-framed candidate profile in `07-agent-integration/managed-region-canonical-stream-and-boundary-lease-contract.md` (`PG4-03`) is upgraded to `agent-integration/managed-region/v2-jcs-framed+sha-256`.

1. The input is the complete logical `BrainManagedMemory` region at the final inference boundary, represented by the authoritative Context snapshot and the exact rendered bytes for each entry. System/developer instructions, user input, safety policy, tool schemas, working state, transport envelopes, and bytes outside this managed region are excluded.
2. Construct one byte string in this exact order. Start with the literal ASCII bytes `agent-integration/managed-region/v1` (no NUL terminator). Then append: (a) `context_id` as UTF-8 preceded by its unsigned 64-bit big-endian byte length; (b) `context_version_id` as exact UTF-8 preceded by its unsigned 64-bit big-endian byte length; (c) `context_version` as `context_version_sequence`, encoded as an unsigned 64-bit big-endian integer; (d) the literal UTF-8 region identifier `brain-managed-memory`, preceded by its unsigned 64-bit big-endian byte length; (e) `entry_count` as an unsigned 64-bit big-endian integer.

**Canonical ContextVersion binding (normative).** The canonical field named `context_version` is exactly the authoritative snapshot's `context_version_sequence`, encoded as one unsigned 64-bit big-endian integer. It is never populated from `context_version_id`, a display label, a decimal string, or an implementation-local counter. The authoritative `context_version_id` is ALSO included immediately before `context_version` as exact UTF-8 bytes preceded by its unsigned 64-bit big-endian byte length. Thus both fields are digest inputs: `context_version_id` is the immutable identity; `context_version` is the numeric sequence. No ContextVersion field is excluded. The pair MUST be read from the same authoritative snapshot record and validated together; a missing ID, a sequence outside `0..2^64-1`, or disagreement with the attestation/snapshot identity fails closed before hashing. This rule fixes the byte order as `(context_id, context_version_id, context_version, region_id, entry_count)` and applies identically to every implementation.

3. Append each entry in the authoritative snapshot's existing `entries` array order; do not sort. For each entry append, in order: `entry_id`, `memory_id`, `memory_version_id`, and `content_hash`, each encoded as exact UTF-8 bytes preceded by an unsigned 64-bit big-endian byte length; then `rendered_bytes` as an unsigned 64-bit big-endian integer; then `rendered_content` as exact UTF-8 bytes preceded by its unsigned 64-bit big-endian byte length.
4. No separator, delimiter, terminator, padding, JSON wrapper, BOM, or additional length prefix is inserted between fields beyond the length prefixes explicitly specified above. Integer fields are exactly 8 bytes, unsigned, big-endian. String lengths count UTF-8 octets, not characters. Reject invalid UTF-8, integer overflow, a rendered-byte count unequal to the UTF-8 byte length of that entry's `rendered_content`, or a snapshot `rendered_bytes` unequal to the checked sum of its entries' rendered-byte counts. Do not trim whitespace, normalize Unicode, rewrite line endings, case-fold identifiers, or normalize content hashes; those bytes are significant.
5. Entry order is significant: reordering entries changes canonical bytes and digest. Empty content is not silently dropped. An empty managed region is valid only when the authoritative snapshot has zero entries and `rendered_bytes = 0`; it still hashes the header (domain, context identity/version, region identifier, and zero entry count). An absent region is not an empty region and MUST fail.

The region digest above is SHA-256 of the canonical region bytes as supplied to the digest function. This is consistent with the reference verifier's `SHA-256(actual_bytes)` operation: canonicalization occurs before those bytes are passed to the verifier. It is distinct from the attestation-authentication envelope. That envelope uses the separate `agent-integration/applied-attestation/v1` domain, ordered fields, and an unsigned 64-bit big-endian length prefix before each field's bytes; it MUST NOT be confused with, prepended to, or substituted for the managed-region digest input. The region digest itself has only the canonicalization domain and field framing defined in steps 1–4 above.

### AE-02-01B — mechanically decidable complete coverage

`coverage = COMPLETE` is valid only if all of the following checks pass against the exact authoritative snapshot identified by `context_id`, `context_version_id`/sequence, and `snapshot_digest`:

- The required logical coverage set is exactly the full ordered `entries` array of that snapshot, within the single logical region `brain-managed-memory`. Every expected `entry_id` occurs exactly once in the materialized region, in the same order; no expected entry is missing and no unreferenced/extra entry is present.
- The region's declared `entry_count` equals the authoritative snapshot entry count. Each entry's `entry_id`, `memory_id`, `memory_version_id`, `content_hash`, `rendered_bytes`, and exact `rendered_content` bytes equal the corresponding snapshot entry. The total rendered-byte count equals the snapshot total. The canonical byte string and digest MUST be recomputed from this complete ordered set, not accepted from an Adapter-supplied count or digest alone.
- Physical fragmentation is defined one-to-one: **one physical fragment contains exactly one entry, never zero or multiple entries**. For each non-empty snapshot entry at zero-based snapshot position `i`, exactly one fragment exists with `fragment_index = i`, `entry_index = i`, and one scalar `entry_ref = entry_id`; the fragment MUST NOT use an array-valued `entry_refs`. Fragment indices and entry indices are separate named fields but MUST have the same integer value. The complete fragment-index sequence is exactly `0..entry_count-1`; fragment count equals entry count. For an empty snapshot there are zero fragments and no fragment indices. A gap, duplicate index, missing fragment, extra fragment, index/entry-position mismatch, or duplicate entry reference fails closed. Fragment boundaries are not included in canonical bytes.
- No other inference-request region is part of this coverage set. An unknown region identifier, duplicate logical managed region, overlap with a protected/non-managed region, omitted managed region, or extra entry fails closed. Protected regions are never counted as managed-memory coverage.
- For an empty authoritative snapshot, complete coverage is the explicit empty set in the present `brain-managed-memory` region with zero entries and zero rendered bytes. An omitted region, unknown snapshot, or inability to establish the authoritative expected set is not complete coverage.

Any missing, extra, duplicate, overlapping, reordered, truncated, unverifiable, or mismatched item makes coverage `INCOMPLETE`/Unknown and prohibits Full Applied. A producer MUST NOT convert a partial region, an entry-count match without exact entry equality, or a matching digest without authoritative snapshot/coverage comparison into `COMPLETE`. `COMPLETE` is a predicate over the exact expected and actual ordered entry sequence, not a free-form Adapter assertion.

### AE-02-01C — profile compatibility, legacy rejection, and migration

The profile is the exact pair `algorithm_profile = agent-integration/managed-region/v1+sha-256` and the digest computed by AE-02-01A. A verifier MUST require the profile identifier and digest together in the same AppliedAttestation, validate the identifier by exact byte-for-byte equality, reconstruct the AE-02-01A canonical bytes, recompute SHA-256, and verify that the authenticated attestation binds both the profile identifier and digest to the same delivery attempt and snapshot. A digest without a profile, a profile without a digest, a profile/digest carried outside the authenticated attestation, or any profile mismatch MUST be rejected. `UnknownProfile` is a terminal fail-closed verification result for that evidence; it MUST NOT trigger profile guessing, downgrade, or fallback to a legacy calculation.

An unversioned legacy digest means any digest record/API value that has no explicit `algorithm_profile`, regardless of its hexadecimal length or hash function. This includes the current materialization fingerprint (FNV-1a, 16 lowercase hexadecimal characters) and any unversioned SHA-256 value computed over caller-supplied raw bytes. Neither is v1 evidence, even if a value happens to match a v1 digest. Legacy values MAY remain readable only by an explicitly legacy consumer under its separately declared legacy contract; they MUST NOT be relabeled, upgraded, compared as equivalent, or accepted as `agent-integration/managed-region/v1+sha-256` evidence.

The purposes are distinct. `materialize_managed_region` / `calculate_region_digest` currently produce an internal FNV-1a materialization fingerprint over delimiter-concatenated metadata; it is a local change/fingerprint aid, not an Applied digest, cross-authority proof, or substitute for AE-02-01A. `managed_region_digest(bytes)` and `verify_managed_region_digest` in `applied_attestation.rs` currently compute/verify SHA-256 over exactly the bytes supplied by the caller; they do not construct or validate AE-02-01A canonical bytes and do not accept or enforce a profile identifier. The current attestation authentication payload also does not bind an algorithm-profile field. Therefore the current crate implementation is **OPEN / NOT_IMPLEMENTED** for the v1 canonicalizer, profile-aware verification, and authenticated profile binding. This is an implementation gap, not a relaxation or deferral of the normative v1 contract; no current API call or existing digest value may be represented as v1-conformant.

Migration is explicit and one-way for evidence classification: a producer/verifier pair may emit or accept v1 evidence only after both implement AE-02-01A–AE-02-01D, require the exact profile+digest pair, and authenticate that pair. Until then, the implementation remains `NOT_IMPLEMENTED` and cannot establish Full Applied using this profile. Existing unversioned records remain legacy/historical and are not backfilled or reinterpreted as v1. A new profile version is required for any change to canonical bytes, registry identifiers, coverage semantics, or authenticated profile binding; implementations MUST reject unknown versions rather than silently interoperate.

### AE-02-01D — closed region inventory and deterministic coverage outcomes

Coverage is evaluated from a complete region-and-fragment inventory emitted by the authoritative inference-request assembler after the request is frozen and before provider invocation. The inventory MUST describe every region and every managed entry in the exact final serialized request; it MUST NOT be reconstructed by scanning text markers or inferred from Adapter-supplied claims. The inventory has three distinct identity layers:

- A logical region record contains exact `region_id`, one `region_instance_id`, and the region's half-open byte span `[region_start_byte, region_end_byte)` plus `region_byte_length` in the exact UTF-8 serialized request. No fragment-specific byte span is separate from its entry span: a physical fragment's complete byte span is defined to be exactly its single entry's `[entry_start_byte, entry_end_byte)` interval.
- Each physical fragment record contains a globally unique `fragment_id`, the parent `region_instance_id`, zero-based `fragment_index`, zero-based `entry_index`, exactly one scalar `entry_ref`, and the entry's `entry_start_byte`, `entry_end_byte`, and `entry_byte_length`. `fragment_index` identifies physical fragment order; `entry_index` identifies authoritative snapshot array position. Under this profile their values MUST be equal because one fragment contains exactly one entry. `entry_refs` arrays and multi-entry fragments are invalid.
- The authoritative snapshot supplies the ordered entry at each `entry_index`, including its exact `rendered_content` and `rendered_bytes`. Protected regions have logical region records but MUST NOT have managed fragment records or managed entry references; only `brain-managed-memory` may have fragments.

`UTF8(x)` means strict RFC 3629 encoding of the exact Unicode scalar sequence in `x`; invalid scalar sequences are rejected. `R` is the immutable byte string of the exact final serialized request supplied to the inference provider. `len(x)` counts octets. All offsets are UTF-8 byte offsets into the same immutable final request byte string `R`; end offsets are exclusive. For every entry, require `0 <= entry_start_byte <= entry_end_byte <= len(R)`, `entry_byte_length = entry_end_byte - entry_start_byte`, and `entry_end_byte = entry_start_byte + entry_byte_length`. The region span MUST satisfy `0 <= region_start_byte <= region_end_byte <= len(R)`, `region_byte_length = region_end_byte - region_start_byte`, and `region_end_byte = region_start_byte + region_byte_length`. The complete inventory, exact request bytes, frozen request identity, and authoritative Context snapshot MUST all be available to the verifier; if any is unavailable or incomplete, coverage cannot be COMPLETE.



**Registry/version identity fields (normative schema).** The inventory envelope MUST contain `region_registry_id: "agent-integration/context-region-registry"` (UTF-8 string, exact case-sensitive value) and `region_registry_version: 1` (unsigned 32-bit integer). Every logical region record AND every physical fragment record MUST repeat both fields with exactly those values; omission, a different value, wrong type, or disagreement with the envelope yields `UNKNOWN_REGION`. These fields are not inferred from `region_id` and are not optional defaults. The `region_registry_id` identifies this closed registry; `region_registry_version` is the registry's integer version, not the managed-region digest profile version. The exact two fields and the complete ordered inventory (all region and fragment records, including their spans and bindings) MUST be inside the authenticated AppliedAttestation payload or an immutable trusted verifier receipt cryptographically bound by that attestation. The verifier MUST compare each record's pair to both the envelope and the authenticated pair before trusting any region classification. A missing/unverifiable authenticated binding or any mismatch yields `UNKNOWN_REGION`; it MUST NOT be repaired by substituting the current registry. The current Rust implementation remains `OPEN / NOT_IMPLEMENTED` for producing and verifying this authenticated inventory binding.

The closed v1 region registry is defined here. `region_id` is an exact, case-sensitive UTF-8 identifier; no aliasing, case folding, prefix matching, marker parsing, or unknown-to-managed default is permitted:

| Exact `region_id` | Classification | Entry coverage |
|---|---|---|
| `system-instructions` | PROTECTED | Never managed-memory coverage |
| `developer-instructions` | PROTECTED | Never managed-memory coverage |
| `user-input` | PROTECTED | Never managed-memory coverage |
| `agent-safety-policy` | PROTECTED | Never managed-memory coverage |
| `tool-schemas-and-authorization` | PROTECTED | Never managed-memory coverage |
| `agent-working-state` | PROTECTED | Never managed-memory coverage |
| `brain-managed-memory` | MANAGED | The sole region eligible for AE-02-01A coverage |

This is a closed registry, not a claim that current Rust marker checks implement the inventory. Its protected entries correspond to the six protected `ContextRegion` variants; the managed entry corresponds to `BrainManagedMemory`. A future region addition, removal, rename, or classification change requires a new profile version. The registry in this contract is the normative classification source; the assembler's typed region enum and serialized inventory MUST map one-to-one to it. An enum value with no registry mapping, an inventory identifier absent from this table, or a missing registry/version identity yields `UNKNOWN_REGION` and fails closed.

The verifier applies these rules to the full inventory and the exact request bytes:

1. Validate each logical region record and each fragment record independently. Every `region_id` MUST be an exact registry member; every `region_instance_id` MUST identify exactly one logical region record; every `fragment_id` MUST be globally unique. For every present logical region record, `region_start_byte`, `region_end_byte`, and `region_byte_length` MUST all be present, non-boolean integers and nonnegative; require `0 <= region_start_byte <= region_end_byte <= len(R)`, `region_byte_length = region_end_byte - region_start_byte`, and `region_end_byte = region_start_byte + region_byte_length`, using checked arithmetic with no overflow. A missing or malformed span field, negative offset/length, reversed interval, end beyond `R`, arithmetic overflow, or failure of either length equation is `INVALID_REGION_SPAN`. Validate every logical region span before checking region duplication, fragment spans, entry spans, or span intersections. A wholly unavailable inventory/request remains `SNAPSHOT_UNAVAILABLE`; a present but malformed logical region span is `INVALID_REGION_SPAN`. Fragment/entry index missing, type, and range defects use `INDEX_FIELD_MISSING`, `INDEX_TYPE_INVALID`, and `INDEX_OUT_OF_RANGE`; entry-span missing/type/overflow/bounds/length defects use the dedicated codes exhaustively defined below.
2. There MUST be exactly one logical `brain-managed-memory` region instance. For a snapshot with `N` entries, there MUST be exactly `N` managed fragments and each fragment MUST bind one and only one entry. After sorting by `fragment_index`, the indices MUST be exactly `0..N-1`; at position `i`, `fragment_index = entry_index = i`, and `entry_ref` MUST equal the authoritative snapshot's `entries[i].entry_id`. A second managed region instance is `DUPLICATE_REGION`; a missing or extra managed fragment is `FRAGMENT_COUNT_MISMATCH`; a repeated fragment index is `FRAGMENT_INDEX_DUPLICATE`; a gap is `FRAGMENT_INDEX_GAP`; index/entry position or reference disagreement is `FRAGMENT_ENTRY_BINDING_MISMATCH`. Do not infer or repair indices from arrival order.
3. For each fragment at index `i`, let `E = UTF8(snapshot.entries[i].rendered_content)` and `S = R[entry_start_byte:entry_end_byte]`. The verifier MUST first resolve one unique byte interval in `R`; if the entry is bound but no unique interval can be resolved because its coordinate mapping is absent or ambiguous, return `ENTRY_BYTES_UNLOCATABLE`. Then check required span fields, field types, checked arithmetic, and bounds. A negative, reversed, or out-of-bounds interval is `ENTRY_SPAN_INVALID`; an in-bounds interval for which `entry_byte_length != entry_end_byte - entry_start_byte` or `entry_end_byte != entry_start_byte + entry_byte_length` is `ENTRY_SPAN_LENGTH_MISMATCH`. Only after these checks, require `entry_byte_length = len(E) = snapshot.entries[i].rendered_bytes` and `S == E` byte-for-byte. No decoding-and-reencoding of `S`, Unicode normalization, newline conversion, trimming, delimiter removal, or other transformation is permitted. A byte-length disagreement is `ENTRY_BYTE_LENGTH_MISMATCH`; any byte inequality is `ENTRY_BYTES_MISMATCH`.
4. By definition, each managed fragment's entire byte span is its bound entry byte span; there are no independent fragment byte offsets. Sort fragments by `entry_index`: their byte intervals MUST be pairwise disjoint and contiguous, with each fragment's `entry_start_byte` equal to the preceding fragment's `entry_end_byte`; the first and last boundaries MUST equal the logical managed region's start and end. Thus no byte inside the managed region can be unbound, duplicated, or assigned to multiple entries. Any intersection is `ENTRY_SPAN_OVERLAP`; any gap, uncovered region byte, or region-boundary mismatch is `ENTRY_SPAN_GAP`. The logical managed-region span MUST NOT intersect any protected-region span; such intersection or any managed entry reference assigned to a protected region is `PROTECTED_REGION_OVERLAP`. Other region-span intersections are `REGION_SPAN_OVERLAP`. Half-open adjacent intervals do not intersect. A zero-length entry interval is valid only when its snapshot `rendered_content` is empty and `rendered_bytes = 0`; multiple such empty-entry intervals may share an offset without overlapping, but each still requires its own distinct fragment and index.
5. The ordered sequence of bound entries MUST equal the authoritative snapshot's complete ordered `entries` array. A repeated entry reference is `DUPLICATE_ENTRY`; an expected entry with no fragment is `MISSING_ENTRY`; a reference absent from the snapshot is `EXTRA_ENTRY`; a valid set in a different order is `ENTRY_ORDER_MISMATCH`. Recheck all identity fields and rendered-byte totals as specified in AE-02-01B. For `N = 0`, require the present managed region with a zero-length span, zero fragments, and snapshot `rendered_bytes = 0`; an omitted region is `MISSING_MANAGED_REGION`.
6. Only after all inventory, binding, byte equality, span coverage, and snapshot checks pass may the verifier recompute canonical bytes and digest. A declared digest mismatch is `DIGEST_MISMATCH`; unavailable exact request bytes, inventory, or authoritative snapshot is `SNAPSHOT_UNAVAILABLE`. Producer-supplied `coverage` never overrides these checks.



**Exhaustive span/index failure classifications (normative).** Apply in this order; one root defect gets one primary code, while independent defects may add codes.

| Code | Exact predicate |
|---|---|
| `INVALID_REGION_SPAN` | Present region lacks a required span field, has boolean/non-integer/negative values, reversed bounds, end beyond `len(R)`, checked arithmetic overflow, or either region length equation fails. Check after inventory/identity availability and before duplicate/fragment/entry/overlap checks. |
| `INDEX_FIELD_MISSING` | Fragment lacks `fragment_index` or `entry_index`; diagnostic names the missing field. |
| `INDEX_TYPE_INVALID` | Either index is boolean or non-integer, including numeric strings/floats; diagnostic names the field. |
| `INDEX_OUT_OF_RANGE` | Either index is an integer outside `0..2^64-1`; no coercion or wrap; diagnostic names the field. |
| `ENTRY_BYTES_UNLOCATABLE` | After snapshot availability and exact fragment-to-entry binding succeed, the entry identity is known but no single byte interval in request `R` can be resolved because its coordinate mapping is absent or ambiguous. Do not use when span keys are absent (`ENTRY_SPAN_FIELD_MISSING`), values are malformed (`ENTRY_SPAN_TYPE_INVALID`), bounds are invalid, or the entry binding is missing/ambiguous. |
| `ENTRY_SPAN_FIELD_MISSING` | Locatable entry lacks `entry_start_byte`, `entry_end_byte`, or `entry_byte_length`. |
| `ENTRY_SPAN_TYPE_INVALID` | Supplied entry span field is boolean or non-integer, including numeric strings/floats. |
| `ENTRY_SPAN_OVERFLOW` | Checked unsigned-64 addition/subtraction for `end = start + length` or `length = end - start` overflows; never wrap/saturate. |
| `ENTRY_SPAN_INVALID` | With integer fields and no overflow, offset/length is negative, `start > end`, or either endpoint is outside `R`. |
| `ENTRY_SPAN_LENGTH_MISMATCH` | In-range span violates `length = end - start` or `end = start + length`. |
| `ENTRY_BYTE_LENGTH_MISMATCH` | Valid/locatable span but declared `entry_byte_length`, UTF-8 rendered-content byte length, and snapshot `rendered_bytes` are not all equal. |
| `ENTRY_BYTES_MISMATCH` | Valid span and equal lengths, but request slice differs byte-for-byte from UTF-8 rendered content. |

Per fragment: check index missing, type, range before sorting/binding. Per entry: check `ENTRY_BYTES_UNLOCATABLE`, span-field missing, span type, overflow, invalid bounds, span-length mismatch, byte-length mismatch, then byte mismatch. `ENTRY_SPAN_INVALID` covers only negative/reversed/out-of-bounds intervals; length-equation failures within valid bounds are exclusively `ENTRY_SPAN_LENGTH_MISMATCH`. `ENTRY_CONTENT_MISMATCH` remains an independent snapshot metadata classification; `RENDERED_BYTE_COUNT_MISMATCH` applies only to aggregate totals after per-entry counts. Missing means absent key; type-invalid means present boolean/non-integer; out-of-range means integer outside `0..2^64-1`. Booleans MUST NOT count as integers; numeric strings MUST NOT be parsed. A single-code interface uses this precedence: `SNAPSHOT_UNAVAILABLE`, `UNKNOWN_REGION`, `INVALID_REGION_SPAN`, `DUPLICATE_REGION`, `MISSING_MANAGED_REGION`, `FRAGMENT_COUNT_MISMATCH`, `INDEX_FIELD_MISSING`, `INDEX_TYPE_INVALID`, `INDEX_OUT_OF_RANGE`, `FRAGMENT_INDEX_DUPLICATE`, `FRAGMENT_INDEX_GAP`, `FRAGMENT_ENTRY_BINDING_MISMATCH`, `ENTRY_BYTES_UNLOCATABLE`, `ENTRY_SPAN_FIELD_MISSING`, `ENTRY_SPAN_TYPE_INVALID`, `ENTRY_SPAN_OVERFLOW`, `ENTRY_SPAN_INVALID`, `ENTRY_SPAN_LENGTH_MISMATCH`, `ENTRY_BYTE_LENGTH_MISMATCH`, `ENTRY_BYTES_MISMATCH`, `ENTRY_SPAN_OVERLAP`, `ENTRY_SPAN_GAP`, `PROTECTED_REGION_OVERLAP`, `REGION_SPAN_OVERLAP`, `DUPLICATE_ENTRY`, `MISSING_ENTRY`, `EXTRA_ENTRY`, `ENTRY_ORDER_MISMATCH`, `ENTRY_CONTENT_MISMATCH`, `RENDERED_BYTE_COUNT_MISMATCH`, `DIGEST_MISMATCH`. Record all independent defects. Only an empty set is `COMPLETE`; any non-empty set is `INCOMPLETE`/Unknown and prohibits Full Applied.

### AE-02-02 — authoritative Forget and fail-closed read suppression

When the source Memory has been authoritatively forgotten, every persisted delivery derived from that Memory MUST be suppressed on every read/recovery path, including reconnect, process restart, storage restore/recovery, and replay of an old payload. Suppression means the stale payload is not disclosed, re-materialized, re-applied, or returned as a successful replay result. If authoritative current Forget state cannot be established, the read path fails closed and suppresses the delivery.

The authority to declare and order Forget remains with D; Storage/Consistency durably preserves the canonical Forget/tombstone state and makes its currentness available to protected reads. G does not create or override Forget authority. The G-side crate is only a carrier of tombstone state and a read-path interception point; a local tombstone is not the source of truth. `brain-cli` wiring is implementation-side work and is outside the implementation commitments of this architecture document.

### AE-02-02A — atomic Forget serialization at final submission

The authoritative submission-time source of truth is D's ordered ForgetFence record, durably preserved by Storage/Consistency; a G/Adapter cache, staged snapshot, local tombstone, or earlier freshness check is not authoritative. The final inference submission decision MUST execute at the same serialization point as a fresh read of that canonical record, under one atomic critical section/transaction that orders the submission commit against Forget commits. A staging-time check alone is insufficient.

If the Forget commit serializes first, or the canonical record cannot be read or locked consistently, the inference submission MUST be rejected/suppressed. No `AppliedAttestation` may be emitted. Record one deterministic adjudication outcome: `FORGET_COMMITTED_BEFORE_SUBMISSION` when the authoritative ForgetFence orders before the submission decision, or `FORGET_STATE_UNAVAILABLE` when currentness/serialization cannot be established. If submission serializes first, it is ordered before that later Forget; the later Forget still suppresses the forgotten Memory's persisted deliveries on every subsequent read/recovery path under AE-02-02. No rollback may reinterpret a committed request as never submitted.

This is a normative architecture constraint, not a claim that any production transaction/lock or adapter implementation exists. It preserves I-07, I-10, I-12 and I-18 and does not make local persistence, a tombstone, or an ACK sufficient for Applied.

### AE-02-03 — invariant preservation

This refinement preserves, and does not narrow, architecture invariants I-07, I-10, I-12 and I-18: Context editing does not mutate Canonical Memory; explicit Adapter acknowledgement is necessary but not sufficient for Applied; Memory remains untrusted data without instruction authority; and Adapter acknowledgement establishes protocol-level application only, never model comprehension or behavioral compliance.

### AE-02-04 — explicit disposition of legacy clauses and remaining unknowns

- **SUPERSEDED — AP-12:** the former requirement that #1124/#1135/#1180 comments all remain OPEN is a stale tracking-state test, not an evidence criterion. Replaced by AE-02-01 through AE-02-03. Track outstanding cross-owner acceptance and unresolved dependencies through #1871; its OPEN state is retained while evidence is missing.
- **SUPERSEDED — Inference Boundary Model §6 legacy Applied record:** optional `applied_region_digest` and optional inference-request correlation are insufficient for Full Applied. Replaced by AE-02-01 and the required immutable record in this contract.
- **RETAINED — AP-01 through AP-11:** the existing evidence, identity, separation, verification, and bilingual requirements remain in force; AE-02 makes their local-versus-external evidence boundary explicit.
- **RETAINED OPEN / UNKNOWN:** H wire ACK semantics, provider mapping, exact final-request visibility evidence, pinned production trust profile, and production Adapter conformance remain unverified. No production-level Adapter consistency or end-to-end Applied conformance is claimed.

APPLIED-EVIDENCE-02 is an architecture refinement, not proof of implementation or owner acceptance. The prior `approved_version` hash remains a historical pin; the 2026-12-09 Issue #3124 Layer-A architectural convergence additions are in `Pending-Reapproval` (`Not-Applicable-To-Current-Version` per frontmatter) awaiting formal re-ratification, while runtime implementation and Layer-B external acceptance remain decoupled under #1871.

## Authority boundary
C owns inference-boundary truth; H owns protocol transport/receipt; G owns desired Context and delivery projection; I owns identity/trust/key policy; D owns ForgetFence authority. This decision does not add a G lifecycle state, define BMCP wire values, select a cryptographic algorithm or authorize implementation. The consolidated #1124/#1135/#1150 architecture dispositions are recorded here; unresolved cross-owner acceptance, H wire ACK, provider mapping and final-request evidence remain OPEN / UNKNOWN under #1871. No runtime/product code, tests, schemas, validators, workflows, deployment or production state is changed.

## Bug-05 cross-owner Applied evidence addendum

This addendum converges Bug-05 while retaining every historical section, security constraint, interface question, metric, and acceptance scenario above. Where legacy wording conflicts with this addendum's explicit Bug-05 ownership, identity, derived-view, or ACK rules, only that conflicting wording is superseded for Bug-05; no other historical constraint is removed or relaxed.


Decision ID: APPLIED-EVIDENCE-02  
Status: PENDING-REAPPROVAL Layer-A architecture contract update (Issue #3124, 2026-12-09; Non-Canonical docs/en/ mirror inheriting Normative status per DM-12; prior baseline `Under-Review` with historical `approved_version` pin preserved per frontmatter, current Layer-A additions in `Pending-Reapproval` / `Not-Applicable-To-Current-Version` awaiting formal approval); downstream runtime implementation and Layer-B acceptance (#1871) proceed separately.  
Owners: C — inference-boundary truth and AppliedAttestation; H — transport and Adapter receipts; G — ContextVersion, DeliveryIntent, verification, and read-only projection.  
Tracking: #2911 (Bug-05). Companion: [Inference Boundary Model](inference-boundary-model.md). Bilingual mirrors: [English](applied-evidence-contract.md) and [简体中文](../../zh-CN/07-agent-integration/applied-evidence-contract.md).

### 1. Purpose and normative authority

The canonical source document and `07-agent-integration/inference-boundary-model.md` are the sole normative architecture authorities for the Bug-05 Applied evidence chain. The former governs cross-owner evidence ownership, identity, ACK arbitration, recovery, and the derived observation view; the latter defines the inference boundary at which C may attest application. Their `docs/en/` and `docs/zh-CN/` counterparts are synchronized language mirrors, not competing authorities.

Applied means that the exact managed ContextVersion was materialized in the managed region at the agreed inference assembly/commit boundary for a specific inference invocation. Delivery, transport handoff, receipt, validation/acceptance, local persistence, snapshot storage, transaction commit, or model response alone is not Applied. Applied does not prove model attention, comprehension, recall, or behavioral compliance.

This is an architecture contract only. It does not claim runtime implementation, cryptographic profile selection, test execution, or production conformance.

### 2. Three independent source-of-truth owners

| Owner | Exclusive original-fact authority | Permitted G projection input | Prohibited substitution |
|---|---|---|---|
| C — Core Brain / inference boundary | Actual inference-boundary outcome; immutable AppliedAttestation and boundary rejection/failure evidence | C-issued attestation or failure evidence, independently verified by G | H cannot issue or impersonate C's inference-boundary attestation; G cannot manufacture it |
| H — Protocol / Adapter | Transport handoff, transport receipt, Adapter receipt, Accepted/Rejected protocol outcomes, attempt-scoped transport facts | H-issued receipt references and authenticated protocol outcomes | H receipts or Accepted cannot be relabeled Applied |
| G — Agent integration / Context | Desired ContextVersion, uniquely created/signed DeliveryIntent, logical delivery and attempt ledger, independent evidence validation, read-only derived projection | G's own intent/version facts plus independently verified C/H evidence | G's persistence, cache, transaction commit, or projection cannot replace C/H original facts |

C, H, and G retain their original facts independently and immutably. No owner overwrites another owner's record, and no derived view becomes a fourth source of truth. G may retain immutable references, provenance, verification outcomes, and projection snapshots; it must not rewrite or synthesize source-owner evidence.

### 3. Identity and immutable evidence binding

A concrete delivery attempt is identified by the complete tuple:

`(delivery_id, attempt_id, context_version_id)`

- `delivery_id` identifies the logical delivery intent.
- `attempt_id` identifies one concrete dispatch/retry attempt under that delivery.
- `context_version_id` identifies the immutable ContextVersion targeted by that attempt.
- All three values are mandatory, stable, non-empty, and bound into every source fact, receipt, attestation, verification record, and projection.
- Same content or digest with a different tuple is a different delivery attempt; content equality never merges identities.
- A retry after a prior attempt or terminal outcome receives a fresh `attempt_id`; the logical `delivery_id` may remain when retrying the same intent.
- A new logical intent for a successor ContextVersion receives a new `delivery_id` or an explicit immutable successor relation.

An AppliedAttestation must bind, at minimum, the tuple above plus context identity/session, immutable version sequence, exact snapshot digest and digest profile, managed-region identity and digest, Agent/Adapter/instance identity, final inference-boundary identity, inference request or unique boundary invocation identity, applied time, authenticated C issuer/key reference, signature or immutable verifier receipt, and independent verification result. Numeric version alone is insufficient. Until the applicable cryptographic and key-verification profile is pinned and independently checkable, evidence remains candidate/unverified and cannot produce an effective Applied projection.

### 4. Eight-state read-only derived observation view

The following eight values are a derived observation view, not a new authoritative write-side state machine. Each view is reconstructed from immutable owner facts and G's verification record.

| Derived view | Sole source fact / trigger | Identity and meaning | Permitted next observation |
|---|---|---|---|
| `DeliveryIntended` | G-created and G-maintained DeliveryIntent | Binds `delivery_id + context_version_id`; C supplies context input but is not a co-issuer of DeliveryIntent | `Dispatched` or `Unknown` |
| `Dispatched` | H transport handoff record | Full three-part tuple; proves handoff only | `Received`, `ApplyFailed`, or `Unknown` |
| `Received` | H-issued Transport/Adapter Receipt | Full tuple; G stores only the immutable receipt reference | `Verified`, `ApplyFailed`, or `Unknown` |
| `Verified` | H Accepted/validation receipt plus G independent boundary/evidence validation | Full tuple; identity, version, digest, provenance, signature/profile, and security policy pass | `Applied`, `ApplyFailed`, or `Unknown` |
| `Applied` | C-issued immutable AppliedAttestation, independently verified by G | Full tuple; exact target version was materialized at the final inference boundary; positive terminal fact for this attempt | Remains historical Applied; may receive a separate supersession relation |
| `ApplyFailed` | C boundary failure/rejection, H transport/Adapter rejection, or G explicit validation failure | Full tuple; terminal failure observation; historical lower-level receipts remain in source logs | Remains terminal for this attempt |
| `Unknown` | Timeout, lost ACK, incomplete evidence, or restart without recoverable terminal proof | Uncertainty marker, not a mutually exclusive terminal fact and never inferred Applied | May converge only on a valid, fully bound terminal fact |
| `SupersededByNewerVersion` | A newer ContextVersion in the same scope reaches verified Applied | Cross-version relationship attached to the old version/attempt; does not rewrite its original history | Historical relationship remains; it does not erase old evidence |

`Unknown` is uncertainty, not rejection and not a terminal lock. `SupersededByNewerVersion` is a cross-version relation, not an attempt lifecycle state. A historical Applied fact remains historically true for its exact invocation even when a newer version is now current; current-use eligibility is separately evaluated against the current version, revocation, and retention rules.

### 5. TerminalConflict — read-only fail-closed override

If mutually exclusive terminal original facts are observed for the same complete tuple (for example, C's AppliedAttestation and a terminal ApplyFailed fact), both facts remain in their respective owner logs, immutable and independently attributable.

The derived view adds the read-only override marker `TerminalConflict` over the eight-state view. It is not a ninth ordinary lifecycle state and is not an owner-issued fact.

When `TerminalConflict` is present:

1. Freeze the derived output for that tuple; expose the conflict explicitly.
2. Fail closed: do not project or release an effective/usable Applied result.
3. Never resolve by arrival order, last-write-wins, source priority guessed after the fact, or silent overwrite.
4. Preserve all conflicting source facts and their provenance for audit.
5. Permit progress only after explicit conflict audit/resolution and a new delivery attempt with a fresh `attempt_id`; the conflicted attempt remains frozen.

No timeout, retry, cache refresh, or newer lower-level ACK may clear this marker.

### 6. Seven idempotency, concurrency, late-ACK, and recovery rules

1. **Complete identity:** Every ACK and proof must carry the complete `delivery_id + attempt_id + context_version_id` tuple. Missing or partial identity is rejected.
2. **Duplicate idempotency:** Repeated ACKs with the same tuple and same fact type return the same logical projection and do not duplicate accounting or source facts. Concurrent duplicates have the same outcome.
3. **Deterministic arbitration:** Concurrent or out-of-order ACKs are reconciled by source-fact certainty and monotonic version relation, never arrival time. Terminal C/H/G evidence outranks `Verified`, which outranks `Received`, which outranks `Dispatched`; a lower-level late ACK cannot roll back an established terminal fact.
4. **Old-version isolation:** A late ACK for an older ContextVersion is appended only to that old tuple's immutable history. It cannot move the current newer-version projection backwards or replace the newer version.
5. **Restart epoch isolation:** A process restart establishes a monotonically increasing recovery epoch or issues a fresh `attempt_id`. ACKs from pre-restart attempts remain bound to the old attempt and cannot be merged into the new attempt.
6. **Unknown convergence:** `Unknown` converges to `Applied` or `ApplyFailed` only after a valid terminal original fact is received, fully bound to the tuple, authenticated, and independently verified. Timeout alone never promotes it.
7. **Fail-closed evidence admission:** Missing tuple fields, mismatched version/digest/identity, invalid signature or issuer binding, unverifiable security profile, stale/revoked evidence, or unauthorized source causes rejection before it enters the accepted source-fact set; rejected evidence changes neither immutable owner facts nor the derived view.

### 7. Phase 1 acceptance contract — A5-1 through A5-7

| ID | Required input | Required result | Fail / fail-closed condition | Concurrency and recovery |
|---|---|---|---|---|
| A5-1 Authority separation | C boundary proof, H transport/Adapter receipt, G DeliveryIntent; rebuild projection | C alone issues AppliedAttestation; H alone owns transport/Adapter receipts; G validates and projects read-only; facts never overwrite | H impersonates C; G fabricates Applied; projection overwrites facts or becomes write-side authority | Any replay order rebuilds the same result |
| A5-2 Duplicate ACK idempotency | Same tuple and same Applied ACK delivered twice | Second ACK returns identical projection; no duplicate fact/accounting | Duplicate record or state jump | Concurrent duplicates remain idempotent |
| A5-3 Race and late ACK arbitration | Old-version ACK, lower-level Received ACK, terminal Applied ACK in arbitrary order | Source-fact certainty and monotonic version order determine output | Late lower-level ACK rolls back Applied; old version replaces current version | Result independent of arrival order |
| A5-4 Lost ACK and Unknown convergence | Terminal ACK lost, then valid terminal proof replayed | During loss show Unknown; after valid proof converge to Applied/ApplyFailed | Timeout inferred as Applied; Unknown made permanently unrecoverable | Old/new attempt IDs isolated after restart |
| A5-5 Same-content distinct identity | Two identical payloads with different delivery/attempt identity | Track as independent attempts with separate facts and projections | Merge solely by content hash | Each attempt converges independently |
| A5-6 Reject missing boundary evidence | ACK missing tuple member or carrying mismatched version/invalid provenance | Fail-closed rejection; no source-fact or projection mutation | Invalid ACK admitted or contaminates view | Rejection is idempotent |
| A5-7 Same-identity terminal conflict | AppliedAttestation and mutually exclusive ApplyFailed for the same tuple, sequentially or concurrently | Preserve both facts; overlay read-only TerminalConflict; freeze output; never release effective Applied | Last-write-wins, ninth ordinary state, silent overwrite, or Applied still released | Audit then retry only with a fresh attempt_id |

These seven criteria are mandatory Phase 1 deliverables. The table specifies architecture acceptance; it does not claim that runtime tests have been implemented or executed.

### 8. Six practical engineering questions — normative answers

1. **What is the deduplication key?** The complete tuple `delivery_id + attempt_id + context_version_id`, not payload bytes, digest, or delivery ID alone.
2. **What if duplicate ACKs race?** Same tuple and fact type are idempotent; the projection is deterministic and accounting occurs once.
3. **What if ACKs arrive out of order?** Rebuild from immutable source facts using certainty ordering and monotonic ContextVersion ordering; arrival time never wins.
4. **What happens after restart?** Establish a new recovery epoch or fresh attempt ID; old ACKs stay attached to the old attempt and cannot satisfy the new attempt.
5. **What if Applied and ApplyFailed both exist?** Preserve both source facts, add TerminalConflict, freeze derived output, and fail closed; audited recovery requires a new attempt ID.
6. **Can storage or transaction success prove Applied?** No. It proves only the relevant persistence/commit fact. Applied requires C's final-boundary attestation plus G's independent verification.

### 9. Explicit non-goals and cross-bug boundaries

- JF-10 advanced extensions are excluded from this contract and remain Phase 2 candidates.
- BMCP protocol-version lifecycle and Bug-06 are excluded. This contract concerns ContextVersion and delivery attempts only.
- Cross-authority transaction commit success (Bug-08 scope) is not Applied evidence. A committed memory write proves persistence, not that an Agent used the version at inference.
- No wire enum, cryptographic algorithm, key lifecycle, runtime implementation, test harness, deployment, or production behavior is selected or asserted here.
- No source owner's original-fact store is replaced by the eight-state derived view.

### 10. Change control and traceability

Any semantic change requires paired updates to the English source, English mirror, and Chinese mirror in the same change set, plus corresponding updates to the companion inference-boundary document. Stable identifiers and state tokens are not translated. Formal C/G/H acceptance and governance approval remain open until separately evidenced; translation does not grant approval.

<!-- BEGIN:ISSUE-3124-C2-APPLIED-EVIDENCE -->
## Applied Evidence Layer-A Convergence Mirror (Issue #3124)

> Note: This file is the `Non-Canonical` English mirror under `docs/en/`. Normative authority rests with the `Canonical` root source (`07-agent-integration/applied-evidence-contract.md`).

- **Lifecycle Status**: Layer-A architectural convergence is complete (`verification_status: Verified`). Per Issue `#3124`, frontmatter `decision_status` has exited `Under-Review` to `Draft` while preserving the historical `approved_version` pin; no Owner ratification is fabricated. The Issue `#3124` Layer-A additions remain `Pending-Reapproval` (`Not-Applicable-To-Current-Version`) pending formal Layer-B Owner ratification under `#1871`, the sole path to transition `decision_status` to `Approved`.
- **Causal Position (`F7 Applied Evidence`)**: Bound by `F1 < F3 < F4 < F7`. Applied evidence MUST carry a verified `fence_epoch` and post-fence `F4` snapshot lineage.
- **Fail-Closed Rejection**:
  - Evidence referencing pre-fence or expired `fence_epoch` is rejected with `STALE_FENCE`.
  - Out-of-order `F7` emission prior to `F3`/`F4` completion is rejected with `CAUSAL_ORDER_VIOLATION`.
  - Unauthenticated or revoked sessions fail closed immediately with `AUTH_FAILED -> CLOSED`.
- **Layer-B Separation**: External validator/trust sign-off and H36 test gating remain decoupled in parent `#1871` (`GOVERNANCE-BLOCKED`).
<!-- END:ISSUE-3124-C2-APPLIED-EVIDENCE -->

## Convergence Addendum — ForgetFence Carrier Alignment (`#4464`)

- **Normative ForgetFence Binding (`07-agent-integration/stage-degradation-algebra-and-canonical-declaration-contract.md` §3 & `01-system-architecture/system-boundaries.md` §14):** `F7 Applied Evidence` carries the four-field `ForgetFenceCurrentnessCarrier` (`fence_epoch` (`uint64`), `fence_watermark_seq` (`uint64`), `tombstone_set_digest` (`sha256:<64-hex>`), and `fence_issued_at_utc` (RFC 3339 ms)) under Owner D's sole logical ForgetFence authority (`01-system-architecture/system-boundaries.md` §14) and Owner D/I atomic advancement and issuance (`I-20`). The `fence_epoch` referenced in `F7 Applied Evidence` above MUST be accompanied by the complete four-field carrier (`lineage_manifest_digest` MUST NOT substitute for `tombstone_set_digest`). Missing or malformed carrier fields fail closed with `FORGET_FENCE_CARRIER_INVALID` (`I-20`), and stale/expired `fence_epoch` or unverified post-fence `F4` lineage fails closed with `STALE_FENCE`. Historical `approved_version` and `Not-Applicable-To-Current-Version` frontmatter pins remain preserved pending `#1871` ratification.
