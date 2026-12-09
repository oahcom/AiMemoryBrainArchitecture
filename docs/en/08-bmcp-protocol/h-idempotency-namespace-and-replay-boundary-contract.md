---
document_metadata:
  steward: "Architecture Governance"
  domain: protocol
  role: design-specification
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference: []
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Candidate only; implementation, production durability, multi-replica linearizability and cross-owner acceptance are not claimed."
    usage_status: Active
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
    canonical_status: Non-Canonical
    canonical_scope: "H BMCP idempotency namespace, request deduplication, durable receipt, linearization and replay boundary"
    canonical_scope_id: "protocol/h-idempotency-replay-boundary"
    canonical_scope_keywords:
      - bmcp
      - idempotency
      - namespace
      - replay
      - durable-receipt
      - linearization
      - unknown
      - attempt-identity
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md"
    zh-CN: "docs/zh-CN/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md"
---

# H Idempotency Namespace and Replay Boundary Contract
- Source: [`08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md`](../../../08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md)
- Source revision: d315d04dff3ba048fe1cc74e310bb3d03c46f786


- Contract ID: H-IDEMPOTENCY-REPLAY-001; version 0.1.0.
- Status: **Informative reference only**; the sole normative namespace and receipt-verification authority is the [Layer-04 Idempotency Namespace and Receipt Verification Closure Contract](../../../04-memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract.md).
- Work item: AID-2026-099 (PROVISIONAL).
- H owns BMCP request identity, transport attempts, protocol receipts and replay disclosure. H does not own C provider outcome truth, G Applied, D ForgetFence, I authorization policy or Storage physical atomicity.

## 1. Reading rules and vocabulary

This is an Informative protocol-side reference, not a normative source or implementation evidence. The Layer-04 contract linked above is the sole authority for namespace, key, digest, validation-order, error, retention, and receipt-verification requirements. DOCUMENTED_ONLY checkpoints test whether this reference points to a rule; EVIDENCE_REQUIRED checkpoints still require exact-version implementation, storage, conformance or Owner evidence; prose alone cannot pass.

The normative namespace and replay requirements are defined exclusively by the Layer-04 SSOT linked above. This Informative mirror does not create, approve, or amend BMCP 1.2.17 wire/schema requirements and does not constitute implementation evidence.

- **Logical operation:** one semantic intent, stable across transport retries.
- **Idempotency key:** caller-generated stable token naming that operation within an explicit authority/tenant/principal/tool/operation namespace.
- **Namespace tuple:** the complete canonical identity tuple used for lookup and isolation.
- **Namespace encoding:** the deterministic, versioned, length-delimited byte representation of the complete tuple.
- **Attempt ID:** one concrete ingress/transport execution. Every retry is a new attempt.
- **Receipt:** immutable evidence of admission or a terminal result; not proof of C provider success or G Applied.
- **Duplicate:** request disposition, not a durable lifecycle state.
- **Replay horizon:** the maximum policy-authorized interval after durable H admission during which the same logical operation may be resolved as a retry of its original identity.

## 2. Authority boundaries and exact source pins

| Concern | Authority | H boundary |
|---|---|---|
| BMCP envelope, request/key binding, transport Attempt, protocol receipt and replay response | H | This candidate defines the proposed H-side boundary |
| Provider handoff outcome and immutable CSubmitOutcome | C | H resolves/authenticates the exact C record; never rewrites C Outcome or SideEffectStatus |
| Applied decision and AppliedAttestation / DeliveryAttempt join | G | H receipt/ACK is never Applied; G alone owns Applied |
| ForgetOperation, Fence generation, target lineage and suppression | D | H rechecks D currentness before replay disclosure; cannot create, advance or clear Fence |
| Current authorization, PermissionEpoch, issuer/key status and replay authorization | I | H calls I-owned current authorization; historical signature is insufficient |
| Business mutation, idempotency atomicity, commit/recovery and physical storage | Storage | H consumes Storage evidence; it does not define backend schema or transaction protocol |

Read from main at **d5107f68a7f1b61f5f2f7352fadf828aae06cf1c**:

- 07-agent-integration/applied-evidence-contract.md — Blob **273efdd1b02bd9302fc968f07c6d094da2582a6e**. H receipt/ACK is not Applied; retry keeps logical Delivery ID and uses a distinct Attempt ID; G projects Applied only from verified immutable C/H evidence.
- 06-memory-context/phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md — Blob **833815e37ac8d7505d93a0a115421dafe3eb08ad**. G owns the unique durable per-request Applied decision; H evidence is only one predicate; applicable JF-10 requires Storage same-GID terminal resolution and atomic VisibilityPointer/PublicationReceipt or non-publication proof.
- 01-system-architecture/forget-fence-and-completion-contract.md — Blob **760a1d48011f2a66c23abcf825a3d067e79b8821**. D owns ForgetOperation/Fence and canonical suppression; I owns authorization, retention and global completion; H owns wire, Adapter local state, reconnect and trustworthy application/clear acknowledgement.
- 08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md — Blob **331567bca23756a19e4266102855ff796083b3a2**. Its namespace is D's ProducerWork Registration Ledger namespace, not H idempotency; do not alias or reuse it.
- 02-domain-model/phase-1-storage-trait-contract.md — Blob **22ca7cd3777e0132e25f084084610f1e90b60d21**. Candidate Storage seam: immutable version, current-version CAS, idempotency record and canonical commit sequence form one recoverable boundary; same key/same digest may return original receipt; same key/different digest is IdempotencyConflict. Shape tests do not prove backend atomicity/durability.
- H Phase 3.8.25 — Blob **afa294bc42a8488e4569e6a8bdf5437c7a90e247**; H Phase 3.8.26 — Blob **7b73491c765091728af6f5306b9efd502cf7f30a**. They require independent current I authorization and D Fence checks before replay disclosure, and exact CSubmitOutcome record/sequence/payload-digest/final-boundary joins. Resolver/verifier seams remain unverified.

**Storage / AID-2026-098 dependency:** AID-2026-098 has since been merged into main via PR #1283 (merge commit cdba0b7360b81ba2693c57f0d89ad2e28832272c); see AID-2026-098. The Storage contract is available at 10-storage-consistency/storage-physical-consistency-contract.md, docs/en/10-storage-consistency/storage-physical-consistency-contract.md, and docs/zh-CN/10-storage-consistency/storage-physical-consistency-contract.md. Its 18 checkpoints comprise 10 DOCUMENTED_ONLY and 8 EVIDENCE_REQUIRED; this is candidate documentation, not implementation or conformance evidence. This is a correction of an outdated baseline-availability statement only: it changes no normative conclusion in AID-2026-099, and HIR-06's reference to AID-2026-098 remains valid. This proposal reserves Storage atomicity and persistence details to AID-2026-098 and does not invent or duplicate them. Before cross-owner freeze, pin its exact path/version/blob and verify H/Storage mapping. The Storage Trait above is only a candidate seam, not a substitute. <!-- corrected_by: AID-2026-108 -->

## 3. Idempotency namespace and key ownership

The complete identity is exactly the six-field tuple defined by the Layer-04 Normative SSOT:

`HIdempotencyIdentity = (protocol_domain, authority_ref, tenant_or_scope_ref, operation_kind, key_profile, idempotency_key)`

This 08 document is Informative and does not add identity dimensions. In particular, `Principal`, `ProducerIdentity`, and authenticated typed `tool_ref` are bound as subcomponents of `authority_ref`; they are not independent seventh/eighth tuple fields. Transport `Session` and `Attempt ID` are never namespace fields.

### 3.1 Six-field lookup identity and Layer-04 mapping

| Tuple field | Layer-04 source mapping | Informative interpretation |
|---|---|---|
| `protocol_domain` | Authenticated BMCP protocol discriminator | Fixed protocol-owned domain; not caller-selected free text. |
| `authority_ref` | `authenticated_issuer` + `Principal` + `ProducerIdentity` + typed `tool_ref` + `security_domain` | Exactly `canonical_tuple(authenticated_issuer, Principal, ProducerIdentity, tool_ref, security_domain)`; all tagged subcomponents remain inside this one tuple field. |
| `tenant_or_scope_ref` | Trusted tenant binding + validated `ScopeContext` | Tenant and canonical scope set from authenticated authorization context; never model-extracted prose. |
| `operation_kind` | `operation_family` | Stable operation-family identifier. |
| `key_profile` | Registered key-profile identifier/version | Selects the key encoding and generation profile frozen by Layer-04. |
| `idempotency_key` | Exact `caller_key` bytes | Exact opaque bytes, unchanged across retries. |

No raw key, payload digest, session ID, attempt ID, principal display name, tool display name, or tenant display string is a complete identity. A same raw key under a different complete tuple is a different logical namespace and MUST NOT disclose or mutate another tuple's receipt.

`tool_ref` is the authenticated registry-issued typed ToolRef carried inside `authority_ref`; it MUST already be canonical NFC UTF-8, 1–256 bytes, case-sensitive, non-empty, free of control characters and leading/trailing whitespace, and valid/resolvable under the versioned ToolRef registry grammar. Reject empty, malformed, non-NFC, unknown, unregistered, ambiguous, or unauthenticated references; never trim, case-fold, alias, or replace them with display names. The signed envelope binds the exact `tool_ref` bytes, and current registry/Principal binding is checked before ledger access. This is the explicit Tool Identity required by HIR-01 and HIR-03, not a seventh outer tuple field.


### 3.2 Canonical tuple encoding

Namespace equality is computed from the six typed canonical values in the exact tuple order above. Each field has a fixed tag and an unsigned length prefix followed by its exact canonical bytes; `authority_ref` is encoded as one tuple component whose internal typed fields are themselves unambiguously encoded. The encoding is versioned and deterministic. Delimiter concatenation, field omission/reordering, display-name comparison, and session/attempt substitution are prohibited. `authority_ref` MUST encode the ordered typed components (authenticated_issuer, Principal, ProducerIdentity, tool_ref, security_domain) using distinct fixed tags and unsigned length prefixes; the exact canonical `tool_ref` bytes participate in namespace equality.

The Layer-04 SSOT defines the precise validation, byte constraints, and failure behavior. This Informative document does not create an alternate Unicode normalization rule, key profile, or namespace encoding.

### 3.3 Retry and collision isolation

1. The initiating Producer/Client creates one caller key before the first send and retains the exact bytes across retry/reconnect.
2. H MUST NOT mint a new key merely because of timeout, lost ACK, reconnect, Session rotation, or a new transport Attempt.
3. Each transport execution receives a fresh H Attempt ID; Attempt ID is evidence of one attempt, never part of the six-field identity.
4. A retry MUST reconstruct all six fields from authenticated and authoritative request context. If any tuple field differs, it is not a retry of the original logical operation.
5. Same complete tuple + same semantic digest resolves to the original receipt; same complete tuple + different digest is Conflict. Matching raw keys under different authority or tenant/scope bindings are separate namespaces, not cross-namespace Duplicate or Conflict.
6. The caller key MUST meet the byte alphabet, length, and CSPRNG entropy requirements defined by the Layer-04 Normative SSOT. This 08 reference does not define a second key profile.
7. Same authenticated `Principal` + same exact `idempotency_key` + different registered `tool_ref` values are separate namespaces; they MUST NOT conflict, replay, disclose, or mutate one another's receipts.

### 3.4 Request digest binding

The first accepted request binds the complete six-field tuple to one immutable semantic request digest and exact final request boundary. The Layer-04 Normative SSOT defines digest coverage, canonical byte binding, excluded attempt-local fields, and error behavior. A retry must reproduce the same semantic digest; changed semantic payload requires a new logical operation and new caller key. This Informative document defines no competing digest profile.

## 4. Deduplication window and persistence

The replay horizon is measured from the first successful H admission of the complete identity, not from request creation, first network transmission, last retry, receipt retrieval or terminal completion.

- **Window start:** the instant at which the authoritative H replay ledger durably commits the unique reservation for the complete namespace tuple and binds the request digest and first Attempt ID. This is the H admission linearization point in §5. The durable `admitted_at` timestamp records that instant.
- **Window key:** the complete canonical `HIdempotencyIdentity` encoding defined in §3.1–§3.2, together with its immutable request digest. The raw `idempotency_key` alone is never a replay-window key.
- **Window duration:** the maximum retry, recovery and replay interval explicitly declared by the owning policy for that complete identity/profile. The policy must define a finite, enforceable duration and its time basis before admission. H MUST NOT invent a default duration or derive one from cache TTL, transport timeout, receipt-body retention or an implementation's incidental storage lifecycle.
- **In-window boundary:** a retry is within the replay horizon only when its authoritative admission-relative time is strictly earlier than `admitted_at + replay_horizon`. At or after that instant it is outside the replay horizon. The comparison uses the authoritative ledger's time basis, not a caller-provided timestamp.
- **Within-window semantics:** an exact full-tuple and same-digest request resolves to the existing logical operation and receipt. It MUST NOT create a second logical operation or repeat a business side effect.
- **Beyond-window semantics:** a request carrying the same complete tuple and raw key at or after the horizon MUST be rejected as an expired idempotency identity. It MUST NOT be treated as a new event, a fresh reservation, a Duplicate eligible for result disclosure, or an authorization to repeat the side effect. A new logical operation requires a new idempotency key and a new logical operation identity. An expired identity cannot be revived by changing the digest.
- **Undefined or unavailable horizon:** if the owning policy does not define a finite safe horizon before admission, if its value cannot be verified, or if the authoritative time basis cannot be established, H MUST fail closed and reject admission. If the horizon or its enforcement becomes unavailable after admission, H MUST NOT assume expiry or admit a new event under the same tuple/key; it retains the reservation/tombstone and returns a non-disclosing Unknown/Pending or policy-unavailable result until authoritative resolution is possible.

The record and replay-protection tombstone MUST remain available for at least the full declared horizon. The tombstone MUST preserve enough information to reject reuse of the same complete tuple/key after expiry. Expiry of response body, telemetry, payload material or other non-identity data does not permit key reuse. Deletion or compaction of the full receipt MUST NOT remove the protection against treating an expired identity as a new event.

**Permanent non-reuse index:** the authoritative H ledger MUST maintain a durable, linearizable, non-evictable identity-occupancy entry for every admitted complete `HIdempotencyIdentity`. The entry MUST preserve the exact canonical tuple encoding (or a collision-resistant index value with mandatory full-tuple verification on every match), together with the immutable admission identity and `replay_expires_at`. A digest-only index that cannot verify the complete tuple is insufficient. This entry is not an expiring cache and has no TTL.

The full receipt and its replay-protection tombstone MUST remain available for at least the entire declared replay horizon. After that horizon, H MAY compact the full receipt/tombstone into the permanent non-reuse index, but MUST NOT delete the identity-occupancy entry. Compaction MUST be ordered so that the permanent index entry is durably committed before the full tombstone or receipt is deleted. If the storage system cannot atomically perform the migration, the safe order is: durably write and verify the permanent index entry first, then delete the larger record. If either step has an unknown outcome, retain the larger record and fail closed; never infer successful migration from absence.

Every admission and recovery lookup MUST consult the authoritative index before creating a reservation. An exact tuple match whose `replay_expires_at` has been reached or passed MUST be rejected as an expired identity, regardless of request digest or whether the full receipt still exists. An exact match before expiry resolves only to the original reservation/receipt; it cannot create a second operation. A non-matching tuple is a separate identity under §3 and MUST NOT disclose another entry.

Permanent index entries MUST survive restart, replica replacement, backup/restore, ledger migration and policy changes. They MUST NOT be evicted, expired, reset, partition-pruned or deleted as a storage optimization. The index grows in proportion to the number of distinct identities ever admitted; this proposal does not claim a finite global storage bound. Implementations MAY use a more compact representation, but MUST preserve exact identity matching and permanent non-reuse. If quota, capacity, corruption, replication lag or index unavailability prevents a reliable lookup or durable insertion, H MUST fail closed and reject new admission or return non-disclosing Unknown/Pending; it MUST NOT evict an older entry or treat an unindexed identity as new.

**Candidate capacity and continuous-operation policy (proposed; not an implementation claim):** The H operator MUST continuously expose and retain, at minimum, the permanent-index entry count, the entry growth rate over a defined measurement interval, available index capacity, and projected time to capacity exhaustion. These values MUST be monitored as operational metrics, with an alert when projected time to exhaustion is no greater than the measured capacity-provisioning lead time plus the operator-defined safety margin. Capacity MUST be expanded before exhaustion; eviction, expiry, partition pruning or deletion of older identity entries MUST NOT be used as a capacity-management or expansion mechanism. If capacity is exhausted, H MUST fail closed for new admissions and emit a distinct, actionable capacity-exhausted health/alert signal, while preserving existing entries and non-disclosing Unknown/Pending behavior where applicable. Admission may resume only after capacity has been expanded, or after migration to a more compact equivalent representation that preserves durable exact-identity matching and permanent non-reuse; the migrated index MUST be verified complete, durable and available for authoritative lookups before admission resumes. These are proposed operational constraints only; they do not assert that metrics, alerts, automated expansion or recovery procedures are currently implemented.

Expiry of response body, telemetry, payload material or other non-identity data does not permit key reuse. Deletion or compaction of the full receipt MUST NOT remove the protection against treating an expired identity as a new event. Absence of a full receipt or tombstone is never evidence that an identity is available for reuse; the permanent index is the required positive evidence for both an existing unexpired reservation and an expired identity.

This section provides only an Informative summary of the admission-relative horizon, boundary comparison, expired-key rejection, permanent non-reuse index, and fail-closed behavior for an undefined horizon. Their sole normative definitions reside in the Layer-04 Idempotency Namespace and Receipt Verification Closure Contract. This section creates, amends, or owns no normative constraint and does not claim that BMCP 1.2.17 previously fixed a replay duration or encoded an expiry status.

- H protocol receipt/replay metadata resides in the H-owned durable ledger. Business mutation, immutable domain version, CAS, idempotency record and canonical commit sequence are Storage-owned and must follow AID-2026-098.
- H admission receipt does not prove Storage business commit. Storage prepared receipt alone is not G Applied.
- If H and Storage ledgers cannot be atomically updated under the applicable Storage/COC contract, the operation stays Pending/Unknown until reconciliation proves its terminal result.

## 5. Linearization points

There are two distinct points:

1. **H admission linearization:** the authoritative H replay ledger commits a unique reservation for the full tuple, request digest, logical operation reference and first Attempt ID, with a durable admission receipt. Concurrent contenders must serialize to one winner. Before this point the request is not durably accepted; after it, retries resolve to the same logical operation.
2. **Domain-effect linearization:** the Storage AID-2026-098 commit point for the business mutation and its idempotency receipt/canonical commit sequence as one recoverable boundary. H does not define that transaction and H admission does not imply it occurred.

C final request boundary, CSubmitOutcome and G Applied linearization remain independently governed by C and G. H linearization does not imply provider handoff, Adapter application or G Applied.

## 6. Durable receipt and immutability

Candidate minimum receipt fields (vocabulary only; not a frozen schema):

~~~yaml
receipt_schema: h-idempotency-receipt/0.1
receipt_id: <stable opaque ID>
protocol_domain: <H/BMCP domain>
namespace:
  authority_ref: {authenticated_issuer: <issuer>, principal: <Principal>, producer_identity: <ProducerIdentity>, tool_ref: <ToolRef>, security_domain: <security domain>}
  tenant_or_scope_ref: <validated tenant and canonical ScopeContext>
  operation_kind: <operation>
  key_profile: <profile version>
  idempotency_key: <opaque key>
logical_operation_id: <stable logical operation ID>
request_digest: {profile: <pinned profile>, value: <digest>}
final_request_boundary_ref: <immutable boundary ref>
first_attempt_id: <H attempt ID>
observed_attempt_id: <current/retry attempt ID>
receipt_state: <PENDING | SUCCEEDED | FAILED>
disposition: <NEW | DUPLICATE | CONFLICT>
admitted_at: <authoritative UTC timestamp>
replay_horizon_ref: <owning policy and immutable policy version>
replay_expires_at: <authoritative admission-relative expiry instant>
terminal_at: <UTC timestamp or null>
domain_commit_ref: <Storage-owned ref or null>
c_outcome_ref: <C-owned immutable ref or null>
applied_attestation_ref: <evidence ref consumed by G or null>
issuer: {authority_ref: <H authority>, key_ref: <verification key ref>}
integrity: {profile: <pinned profile>, digest: <receipt digest>, proof_ref: <signature or immutable proof>}
~~~

The receipt also binds the authenticated issuer, Principal, ProducerIdentity, tool_ref, security_domain, and I authorization-decision evidence inside the single `authority_ref` tuple component, without treating historical evidence as current replay authorization. Sensitive payload plaintext is not copied into the receipt.

- receipt_id, namespace tuple, logical operation ID, request digest, final boundary and first Attempt ID are immutable after admission.
- The receipt records the replay policy reference and admission-relative expiry used for the identity. These fields are immutable; a policy change does not silently rewrite an existing admission's replay horizon.
- Retry creates a new Attempt ID and append-only observation; it never overwrites the receipt or earlier attempt evidence.
- State changes are append-only transition/evidence records. A mutable latest-status projection may be cached but is not the audit source.
- A terminal receipt cannot be rewritten from SUCCEEDED to FAILED or vice versa. Correction uses a new linked record with issuer/reason; original remains.
- Receipt digest/signature authenticates exact immutable fields and evidence refs. Verification MUST consume Layer-09 `crypto_profile_id` through the Layer-09 resolver contract under Issue #2915, including mandatory `kid` binding, canonical byte serialization, and lifecycle-state resolution. Layer-04 defines only the ordered consumer gate: an undefined, unregistered, unresolvable, unavailable, unknown-state, or revoked profile/key MUST be rejected Fail-Closed; Layer-04 does not define or own cryptographic policy. Formal upstream registration and definition of `crypto_profile_id` remains an external prerequisite pending closure of Issue #2915. This 08 document remains Informative.

## 7. Failure and duplicate semantics

| State/disposition | Meaning | Rule |
|---|---|---|
| Unknown | No authoritative durable reservation/terminal record can be established, or lookup/recovery authority is unavailable. Epistemic state; not proof of no side effect. | Retry same tuple/key/digest with new Attempt ID only when the replay horizon is known to remain open; query/reconcile authoritative ledger. Never claim success or safe-to-create-new-key. |
| Pending | Durable H reservation exists; no authoritative terminal domain outcome yet. | Same-key/same-digest retry within the horizon returns Pending/existing receipt; reconcile Storage/C evidence; do not execute another logical operation. |
| Failed | Authoritative durable terminal failure recorded. | Same key within the horizon returns the same terminal failure. A new semantic attempt after terminal failure is a new logical operation with a new key and explicit successor link. |
| Duplicate | Current request matches existing complete tuple/key/digest within the replay horizon. Response disposition, not stored lifecycle state. | Return existing receipt/state; no repeated side effect. Recheck I authorization and D Fence before protected disclosure. |
| Conflict | Same complete tuple/key, different request digest. | Reject IdempotencyConflict; do not mutate old receipt or create another operation. |
| Expired identity | The complete tuple/key has reached or passed its replay-horizon boundary. | Reject reuse; do not create a new event under that identity and do not disclose the old result merely because the request matches. A new logical operation requires a new key. |

Timeout, connection loss, crash, missing ACK, unavailable ledger, unverifiable signature or incomplete recovery are Unknown/Pending, not Failed. Failed requires authoritative terminal failure evidence. A validation/authorization rejection before H admission is non-accepted and must not be misreported as durable operation failure. If the replay horizon cannot be established, H MUST NOT classify the request as a new event or permit key reuse.

The Conflict decision is made at the authoritative H ledger after canonical namespace construction and exact full-tuple equality have been established, but before any mutation of the existing receipt or creation of a new operation. The decision predicate is:

- Same complete canonical tuple and same request digest: Duplicate, subject to the replay-horizon and current-disclosure checks.
- Same complete canonical tuple and different request digest: Conflict (`IdempotencyConflict`).
- Different authority, tenant/scope, principal, tool or operation component: a different namespace. It MUST NOT be looked up as a Duplicate or Conflict against the other namespace, and no receipt or operation information from that other namespace may be disclosed.
- Same complete tuple at or beyond its expiry boundary: Expired identity; reject reuse regardless of digest.

## 8. Replay and crash recovery

1. Retry of the same logical operation reuses the complete tuple, key, logical operation ID and request digest.
2. Every transport execution gets a fresh Attempt ID. Attempt evidence is append-only under logical operation + Attempt ID.
3. Recovery resolves existing H receipt, then Storage AID-2026-098 transaction/receipt. Absence in a stale replica or timeout does not prove “not committed”.
4. If Storage reports committed, H may return the immutable result reference only after current replay authorization and Fence checks and confirmation that the replay horizon has not expired. Durable terminal abort/failure is returned as terminal only within the applicable replay disclosure boundary. Unresolved Storage means Pending/Unknown and reconciliation, not repeated business side effect.
5. Crash after H reservation but before domain commit leaves Pending reservation for reconciliation. Crash after domain commit but before H terminal projection requires reading Storage commit receipt and appending H terminal observation; never repeat the mutation.
6. New logical operation, changed semantic payload or explicit successor after terminal result uses a new key and logical operation ID. It may link to predecessor but never reuse receipt identity.
7. At or beyond the replay-horizon boundary, recovery MUST NOT turn the old tuple/key into a fresh reservation. It preserves the expired-identity rejection semantics in §4 and §7.

### 8.1 C/G Applied join

- H receipt/delivery ACK proves H protocol/transport facts only.
- H evidence joins exact immutable CSubmitOutcome by record ref, sequence, payload digest and final request boundary; if C supplies ActualInferenceRequestId it must equal H inference request ID.
- C alone owns Outcome and SideEffectStatus. H cannot infer provider success from transport ACK or rewrite C outcome.
- G alone owns durable Applied. G consumes authenticated H evidence, C outcome, COC/Storage same-GID terminal proof, I authorization, D Fence lineage and G predicates.
- Under AID-2026-091 AP-02/AP-09, logical Delivery ID stays stable across retries while each retry uses a distinct DeliveryAttempt ID. H Attempt ID must map explicitly to that identity. Retry receipt never overwrites prior AppliedAttestation. Lost ACK remains Unknown/Pending, never Applied.

## 9. Fence and replay disclosure

A historically valid receipt is not perpetual permission to disclose its result. Before returning an existing result or protected receipt fields, H independently rechecks:

- I current authorization, PermissionEpoch, issuer/key status, principal/delegation, audience and scope;
- D current ForgetOperation/Fence/lineage applicability and currentness;
- the authoritative replay-horizon boundary for the exact complete namespace tuple.

All checks fail closed: either False/denied means no protected disclosure; either Unknown/unavailable/exception means no disclosure and a non-disclosing Unknown/authorization-pending response; an expired or unverifiable replay horizon means no disclosure and expired-identity rejection. Only when all applicable checks are current and valid may H disclose the allowed receipt/result reference. D owns Fence generation/lineage/suppression. I owns authorization/revocation and global Forget policy. H cannot clear Fence or treat replay as permission to re-materialize forgotten content. Historical receipt remains immutable even when current-use/disclosure eligibility is revoked.

## 10. Non-goals and unresolved decisions

This Informative document does not define Storage schema, database transaction, WAL/fsync profile, COC same-GID protocol, VisibilityPointer or PublicationReceipt; these remain Storage-owned. It does not define CSubmitOutcome or G Applied semantics, D Forget Fence generation, I authorization/retention policy, or Layer-09 cryptographic algorithms/trust roots. Namespace, key encoding/entropy, payload digest coverage, validation ordering, replay errors and retention lower-bound behavior are defined only by the linked Layer-04 Normative SSOT. The document does not claim production multi-replica linearizability, durable replay, crash recovery or runtime conformance.

## 11. Reviewer checkpoints

PASS/FAIL must be recorded against exact document version and evidence. DOCUMENTED_ONLY may pass by text inspection. EVIDENCE_REQUIRED cannot pass from prose or a local shape test.

| ID | PASS iff | FAIL iff | Evidence |
|---|---|---|---|
| HIR-01 | Complete tuple contains protocol domain, authority, tenant/scope, Principal, authenticated typed `tool_ref`, operation kind, key profile and opaque key; all are present, authoritative and bound | Bare key, missing/unverified `tool_ref`, missing dimension, ambiguous identity or unverified component | DOCUMENTED_ONLY |
| HIR-02 | Producer generates one key per logical operation and retains it across retries | Timeout/reconnect rotates key | DOCUMENTED_ONLY |
| HIR-03 | Principal and typed `tool_ref` are explicit namespace dimensions inside the six-field identity (`tool_ref` is within `authority_ref`); Session and Attempt remain outside; Attempt is independent per transport execution | Principal/tool omitted, unauthenticated or aliased `tool_ref`, or Session/Attempt splits one logical operation | DOCUMENTED_ONLY |
| HIR-04 | Canonical NFC, case-sensitive component rules and versioned tagged length-delimited encoding prevent ambiguous concatenation; tenant and authority isolation is enforced | Ambiguous concatenation, silent normalization, cross-scope alias or cross-authority lookup | DOCUMENTED_ONLY |
| HIR-05 | Deduplication begins at H durable reservation; replay horizon is admission-relative; the full tombstone remains for the entire horizon; after compaction, a permanent, exact-match, non-evictable identity-occupancy index rejects every expired identity and survives recovery | Memory-only deduplication, undefined horizon treated as finite, tombstone removed before horizon, index entry evicted/lost/unverifiable, or expired identity admitted as a new event | EVIDENCE_REQUIRED |
| HIR-06 | Storage mutation, version/CAS, idempotency receipt and commit sequence follow AID-2026-098 atomic boundary | H invents Storage atomicity or partial write is treated as commit | EVIDENCE_REQUIRED |
| HIR-07 | H admission LP is the durable unique reservation; domain-effect LP belongs to Storage | Admission and business commit are conflated | DOCUMENTED_ONLY |
| HIR-08 | Concurrent same-identity contenders produce one logical operation and durable receipt | Double winner or no recoverable winner | EVIDENCE_REQUIRED |
| HIR-09 | Receipt binds complete namespace, digest, logical operation, first/current Attempt, boundary, issuer and proof refs | Identity/source missing or mutable | DOCUMENTED_ONLY |
| HIR-10 | Receipt identity is immutable; transitions are append-only | Retry overwrites receipt or terminal result | DOCUMENTED_ONLY |
| HIR-11 | Timeout/crash/resolver unavailable/unverifiable evidence remains Unknown/Pending | Uncertainty is inferred as success or terminal failure | DOCUMENTED_ONLY |
| HIR-12 | Pending duplicate returns existing receipt without executing a second logical operation | Pending duplicate starts another side effect | EVIDENCE_REQUIRED |
| HIR-13 | Failed requires durable authoritative terminal failure | Temporary/ambiguous error becomes terminal Failed | DOCUMENTED_ONLY |
| HIR-14 | Same complete tuple/key and same digest is Duplicate within horizon; different digest is Conflict; cross-namespace requests never interoperate | Mismatch returns old success, mutates old receipt or crosses namespace boundary | EVIDENCE_REQUIRED |
| HIR-15 | Same logical retry reuses key/logical ID; every transport retry uses a new Attempt ID | Attempt reused or ordinary retry changes key | DOCUMENTED_ONLY |
| HIR-16 | Crashes before/after Storage commit reconcile without repeated side effects | Recovery loses committed result or repeats mutation | EVIDENCE_REQUIRED |
| HIR-17 | H Attempt maps to distinct C/G DeliveryAttempt; G Applied requires its own complete evidence | H ACK/receipt upgrades Applied or overwrites evidence | EVIDENCE_REQUIRED |
| HIR-18 | Replay disclosure independently rechecks I authorization and D Fence and fails closed | Historical receipt/signature bypasses current I/D | EVIDENCE_REQUIRED |

## 12. Current disposition

### Normative Supersession & Precedence Clause

The controlling Layer-04 authority is `H-IDEMPOTENCY-SSOT-001`, which formally supersedes and closes the pending/OPEN idempotency provisions at `04-memory-compiler/accepted-receipt-and-idempotency-contract.md:196,292,301`. That Layer-04 contract is the sole effective Normative SSOT; this Layer-08 document remains Informative and may not establish competing authority. The legacy file is intentionally unchanged because in-flight provenance PRs #3047 and #3246 occupy that path under the zero-overlap rule. Any conflict with the legacy historical pending/OPEN wording is resolved absolutely in favor of `H-IDEMPOTENCY-SSOT-001`.

**Informative reference only.** The design-level six-field namespace, Layer-04 field mapping, key encoding/entropy profile, canonical digest coverage, serial validation order, error mapping, retention lower bound, permanent non-reuse marker, and Forget-tombstone precedence are now defined exclusively by the Layer-04 Normative SSOT linked in §13. The three previously OPEN design questions summarized in this document are closed at the specification level; this does not assert implementation conformance.

Implementation evidence remains EVIDENCE_REQUIRED: cross-Owner acceptance, exact AID-2026-098 Storage pin, atomic reservation, durable non-evictable identity index, compaction, capacity/backpressure, replication, backup/restore, and crash recovery. This file does not modify runtime, validator, schema, workflow, deployment, or Issue status.

## 13. Layer-04 normative closure reference

This file is an Informative protocol-side navigation document only. The complete normative definitions of the six-field `HIdempotencyIdentity`, Layer-04 field mapping, four serial validation stages, zero Ledger writes in stages 1–3, six error codes, payload-digest coverage, retention lower bound, and Forget tombstone behavior have one source: the [Layer-04 Idempotency Namespace and Receipt Verification Closure Contract](../../../04-memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract.md). Layer-09 cryptographic profiles remain governed by [Issue #2915](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/2915). This document creates no second namespace, key profile, digest profile, or cryptographic authority.
