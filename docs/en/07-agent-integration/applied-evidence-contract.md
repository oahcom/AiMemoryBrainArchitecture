---
document_metadata:
  steward: "Architecture Governance"
  domain: agent-integration
  role: design-specification
  lifecycle:
    approval:
      decision_status: Approved
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "9bea5d697c96683ab85ad07247f88a44860b6ef594b2bbee7b21f1247a8ff2df"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Owner-delegated direction decision, 2026-11-26"
        - "Work Item AID-2026-091"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "APPLIED-EVIDENCE-02 refines the historical approved text; its old content-hash pin is historical and the modified version remains Unverified pending exact-version Owner re-approval."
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
    canonical_scope: "agent-integration decision contract"
    canonical_scope_id: "agent-integration/decision-085"
    canonical_scope_keywords:
      - architecture-decision
      - agent-integration
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "07-agent-integration/applied-evidence-contract.md"
    zh-CN: "docs/zh-CN/07-agent-integration/applied-evidence-contract.md"
---
# C/G Applied Evidence Contract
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
- G Delivered: payload handoff/transport receipt exists; this does not imply C/H Accepted or Applied.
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
- AP-08 PASS iff Received and Accepted remain distinct from G Delivered and Applied, with Accepted retained as attempt metadata; else FAIL.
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

1. The input is the complete logical `BrainManagedMemory` region at the final inference boundary, represented by the authoritative Context snapshot and the exact rendered bytes for each entry. System/developer instructions, user input, safety policy, tool schemas, working state, transport envelopes, and bytes outside this managed region are excluded.
2. Construct one byte string in this exact order. Start with the literal ASCII bytes `agent-integration/managed-region/v1` (no NUL terminator). Then append: (a) `context_id` as UTF-8 preceded by its unsigned 64-bit big-endian byte length; (b) `context_version` as an unsigned 64-bit big-endian integer; (c) the literal UTF-8 region identifier `brain-managed-memory`, preceded by its unsigned 64-bit big-endian byte length; (d) `entry_count` as an unsigned 64-bit big-endian integer.
3. Append each entry in the authoritative snapshot's existing `entries` array order; do not sort. For each entry append, in order: `entry_id`, `memory_id`, `memory_version_id`, and `content_hash`, each encoded as exact UTF-8 bytes preceded by an unsigned 64-bit big-endian byte length; then `rendered_bytes` as an unsigned 64-bit big-endian integer; then `rendered_content` as exact UTF-8 bytes preceded by its unsigned 64-bit big-endian byte length.
4. No separator, delimiter, terminator, padding, JSON wrapper, BOM, or additional length prefix is inserted between fields beyond the length prefixes explicitly specified above. Integer fields are exactly 8 bytes, unsigned, big-endian. String lengths count UTF-8 octets, not characters. Reject invalid UTF-8, integer overflow, a rendered-byte count unequal to the UTF-8 byte length of that entry's `rendered_content`, or a snapshot `rendered_bytes` unequal to the checked sum of its entries' rendered-byte counts. Do not trim whitespace, normalize Unicode, rewrite line endings, case-fold identifiers, or normalize content hashes; those bytes are significant.
5. Entry order is significant: reordering entries changes canonical bytes and digest. Empty content is not silently dropped. An empty managed region is valid only when the authoritative snapshot has zero entries and `rendered_bytes = 0`; it still hashes the header (domain, context identity/version, region identifier, and zero entry count). An absent region is not an empty region and MUST fail.

The region digest above is SHA-256 of the canonical region bytes as supplied to the digest function. This is consistent with the reference verifier's `SHA-256(actual_bytes)` operation: canonicalization occurs before those bytes are passed to the verifier. It is distinct from the attestation-authentication envelope. That envelope uses the separate `agent-integration/applied-attestation/v1` domain, ordered fields, and an unsigned 64-bit big-endian length prefix before each field's bytes; it MUST NOT be confused with, prepended to, or substituted for the managed-region digest input. The region digest itself has only the canonicalization domain and field framing defined in steps 1–4 above.

### AE-02-01B — mechanically decidable complete coverage

`coverage = COMPLETE` is valid only if all of the following checks pass against the exact authoritative snapshot identified by `context_id`, `context_version_id`/sequence, and `snapshot_digest`:

- The required logical coverage set is exactly the full ordered `entries` array of that snapshot, within the single logical region `brain-managed-memory`. Every expected `entry_id` occurs exactly once in the materialized region, in the same order; no expected entry is missing and no unreferenced/extra entry is present.
- The region's declared `entry_count` equals the authoritative snapshot entry count. Each entry's `entry_id`, `memory_id`, `memory_version_id`, `content_hash`, `rendered_bytes`, and exact `rendered_content` bytes equal the corresponding snapshot entry. The total rendered-byte count equals the snapshot total. The canonical byte string and digest MUST be recomputed from this complete ordered set, not accepted from an Adapter-supplied count or digest alone.
- If the Adapter physically splits the one logical region into fragments, the fragments MUST carry an unambiguous zero-based entry index and the verifier MUST reconstruct the exact contiguous sequence `0..entry_count-1` before canonicalization. A gap, duplicate index, overlap, reordered fragment, missing fragment, or entry appearing in more than one fragment is a coverage failure. Fragment boundaries are transport details and are not included in canonical bytes.
- No other inference-request region is part of this coverage set. An unknown region identifier, duplicate logical managed region, overlap with a protected/non-managed region, omitted managed region, or extra entry fails closed. Protected regions are never counted as managed-memory coverage.
- For an empty authoritative snapshot, complete coverage is the explicit empty set in the present `brain-managed-memory` region with zero entries and zero rendered bytes. An omitted region, unknown snapshot, or inability to establish the authoritative expected set is not complete coverage.

Any missing, extra, duplicate, overlapping, reordered, truncated, unverifiable, or mismatched item makes coverage `INCOMPLETE`/Unknown and prohibits Full Applied. A producer MUST NOT convert a partial region, an entry-count match without exact entry equality, or a matching digest without authoritative snapshot/coverage comparison into `COMPLETE`. `COMPLETE` is a predicate over the exact expected and actual ordered entry sequence, not a free-form Adapter assertion.

### AE-02-01C — profile compatibility, legacy rejection, and migration

The profile is the exact pair `algorithm_profile = agent-integration/managed-region/v1+sha-256` and the digest computed by AE-02-01A. A verifier MUST require the profile identifier and digest together in the same AppliedAttestation, validate the identifier by exact byte-for-byte equality, reconstruct the AE-02-01A canonical bytes, recompute SHA-256, and verify that the authenticated attestation binds both the profile identifier and digest to the same delivery attempt and snapshot. A digest without a profile, a profile without a digest, a profile/digest carried outside the authenticated attestation, or any profile mismatch MUST be rejected. `UnknownProfile` is a terminal fail-closed verification result for that evidence; it MUST NOT trigger profile guessing, downgrade, or fallback to a legacy calculation.

An unversioned legacy digest means any digest record/API value that has no explicit `algorithm_profile`, regardless of its hexadecimal length or hash function. This includes the current materialization fingerprint (FNV-1a, 16 lowercase hexadecimal characters) and any unversioned SHA-256 value computed over caller-supplied raw bytes. Neither is v1 evidence, even if a value happens to match a v1 digest. Legacy values MAY remain readable only by an explicitly legacy consumer under its separately declared legacy contract; they MUST NOT be relabeled, upgraded, compared as equivalent, or accepted as `agent-integration/managed-region/v1+sha-256` evidence.

The purposes are distinct. `materialize_managed_region` / `calculate_region_digest` currently produce an internal FNV-1a materialization fingerprint over delimiter-concatenated metadata; it is a local change/fingerprint aid, not an Applied digest, cross-authority proof, or substitute for AE-02-01A. `managed_region_digest(bytes)` and `verify_managed_region_digest` in `applied_attestation.rs` currently compute/verify SHA-256 over exactly the bytes supplied by the caller; they do not construct or validate AE-02-01A canonical bytes and do not accept or enforce a profile identifier. The current attestation authentication payload also does not bind an algorithm-profile field. Therefore the current crate implementation is **OPEN / NOT_IMPLEMENTED** for the v1 canonicalizer, profile-aware verification, and authenticated profile binding. This is an implementation gap, not a relaxation or deferral of the normative v1 contract; no current API call or existing digest value may be represented as v1-conformant.

Migration is explicit and one-way for evidence classification: a producer/verifier pair may emit or accept v1 evidence only after both implement AE-02-01A–AE-02-01D, require the exact profile+digest pair, and authenticate that pair. Until then, the implementation remains `NOT_IMPLEMENTED` and cannot establish Full Applied using this profile. Existing unversioned records remain legacy/historical and are not backfilled or reinterpreted as v1. A new profile version is required for any change to canonical bytes, registry identifiers, coverage semantics, or authenticated profile binding; implementations MUST reject unknown versions rather than silently interoperate.

### AE-02-01D — closed region inventory and deterministic coverage outcomes

Coverage is evaluated from a complete region inventory emitted by the authoritative inference-request assembler after the request is frozen and before provider invocation. The inventory MUST describe every region in the assembled request; it MUST NOT be reconstructed by scanning text markers or inferred from Adapter-supplied managed-region claims. Each inventory record contains `region_id`, a unique `region_instance_id`, a half-open byte span `[start_byte, end_byte)` in the exact UTF-8 serialized request, and its ordered `entry_refs` (empty for protected regions); a physical managed fragment additionally contains its zero-based `fragment_index`. Offsets are UTF-8 byte offsets, `0 <= start_byte <= end_byte <= request_byte_length`. The inventory, frozen request identity, and authoritative Context snapshot must be available to the verifier; if any is unavailable or incomplete, coverage cannot be COMPLETE.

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

The verifier applies these rules to the full inventory:

1. Every record must have a registered exact `region_id`, a unique `region_instance_id`, and a valid in-bounds span. Invalid or unregistered records fail; silently dropping them is forbidden.
2. There MUST be exactly one logical `brain-managed-memory` region. Physical fragments are allowed only when they share that logical region instance and have unique zero-based `fragment_index` values; their concatenated index sequence MUST be exactly `0..entry_count-1`. A second logical managed-region instance is `DUPLICATE_REGION`; a gap, repeated index, index/arrival-order disagreement, or missing fragment is a fragment failure. Fragment spans MUST NOT overlap.
3. No managed-region byte span may intersect any protected-region byte span (half-open interval intersection), and no managed `entry_ref` may occur in a protected region. Any such intersection or cross-membership is `PROTECTED_REGION_OVERLAP`. Any other overlapping region spans are `REGION_SPAN_OVERLAP`. Adjacent spans and zero-length spans do not intersect; zero-length managed coverage is valid only for the explicit empty-snapshot case in AE-02-01B.
4. Concatenate the managed fragments in verified index order. The resulting ordered `entry_refs` MUST equal the authoritative snapshot's ordered entry IDs exactly. A repeated reference is `DUPLICATE_ENTRY`; an unreferenced expected ID is `MISSING_ENTRY`; an ID absent from the snapshot is `EXTRA_ENTRY`; the right IDs in a different order are `ENTRY_ORDER_MISMATCH`. Each entry's identity/content equality and byte totals are then checked as specified in AE-02-01B.
5. Recompute canonical bytes and digest only after the inventory and ordered entry set pass. A declared digest mismatch is `DIGEST_MISMATCH`; a missing or unavailable authoritative snapshot/inventory is `SNAPSHOT_UNAVAILABLE`. No producer-supplied `coverage` value overrides these checks.

The verifier returns `COMPLETE` only when the failure-code set is empty. Otherwise it returns `INCOMPLETE` with the complete set of applicable codes; if an interface can return only one primary code, choose the first applicable code in this fixed precedence order: `SNAPSHOT_UNAVAILABLE`, `UNKNOWN_REGION`, `INVALID_REGION_SPAN`, `DUPLICATE_REGION`, `MISSING_MANAGED_REGION`, `PROTECTED_REGION_OVERLAP`, `REGION_SPAN_OVERLAP`, `FRAGMENT_INDEX_GAP`, `FRAGMENT_INDEX_DUPLICATE`, `FRAGMENT_ORDER_MISMATCH`, `DUPLICATE_ENTRY`, `MISSING_ENTRY`, `EXTRA_ENTRY`, `ENTRY_ORDER_MISMATCH`, `ENTRY_CONTENT_MISMATCH`, `RENDERED_BYTE_COUNT_MISMATCH`, `DIGEST_MISMATCH`. The primary code does not suppress recording other detected failures. Every non-empty failure set maps to `INCOMPLETE`/Unknown and prohibits Full Applied.

### AE-02-02 — authoritative Forget and fail-closed read suppression

When the source Memory has been authoritatively forgotten, every persisted delivery derived from that Memory MUST be suppressed on every read/recovery path, including reconnect, process restart, storage restore/recovery, and replay of an old payload. Suppression means the stale payload is not disclosed, re-materialized, re-applied, or returned as a successful replay result. If authoritative current Forget state cannot be established, the read path fails closed and suppresses the delivery.

The authority to declare and order Forget remains with D; Storage/Consistency durably preserves the canonical Forget/tombstone state and makes its currentness available to protected reads. G does not create or override Forget authority. The G-side crate is only a carrier of tombstone state and a read-path interception point; a local tombstone is not the source of truth. `brain-cli` wiring is implementation-side work and is outside the implementation commitments of this architecture document.

### AE-02-03 — invariant preservation

This refinement preserves, and does not narrow, architecture invariants I-07, I-10, I-12 and I-18: Context editing does not mutate Canonical Memory; explicit Adapter acknowledgement is necessary but not sufficient for Applied; Memory remains untrusted data without instruction authority; and Adapter acknowledgement establishes protocol-level application only, never model comprehension or behavioral compliance.

### AE-02-04 — explicit disposition of legacy clauses and remaining unknowns

- **SUPERSEDED — AP-12:** the former requirement that #1124/#1135/#1180 comments all remain OPEN is a stale tracking-state test, not an evidence criterion. Replaced by AE-02-01 through AE-02-03. Track outstanding cross-owner acceptance and unresolved dependencies through #1871; its OPEN state is retained while evidence is missing.
- **SUPERSEDED — Inference Boundary Model §6 legacy Applied record:** optional `applied_region_digest` and optional inference-request correlation are insufficient for Full Applied. Replaced by AE-02-01 and the required immutable record in this contract.
- **RETAINED — AP-01 through AP-11:** the existing evidence, identity, separation, verification, and bilingual requirements remain in force; AE-02 makes their local-versus-external evidence boundary explicit.
- **RETAINED OPEN / UNKNOWN:** H wire ACK semantics, provider mapping, exact final-request visibility evidence, pinned production trust profile, and production Adapter conformance remain unverified. No production-level Adapter consistency or end-to-end Applied conformance is claimed.

APPLIED-EVIDENCE-02 is an architecture refinement, not proof of implementation or owner acceptance. The prior `approved_version` hash remains a historical pin; this modified text has not received exact-version re-approval.

## Authority boundary
C owns inference-boundary truth; H owns protocol transport/receipt; G owns desired Context and delivery projection; I owns identity/trust/key policy; D owns ForgetFence authority. This decision does not add a G lifecycle state, define BMCP wire values, select a cryptographic algorithm or authorize implementation. The consolidated #1124/#1135/#1150 architecture dispositions are recorded here; unresolved cross-owner acceptance, H wire ACK, provider mapping and final-request evidence remain OPEN / UNKNOWN under #1871. No runtime/product code, tests, schemas, validators, workflows, deployment or production state is changed.
