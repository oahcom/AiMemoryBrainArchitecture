---
document_metadata:
  steward: "Architecture Governance"
  domain: protocol
  role: design-specification
  lifecycle:
    approval:
      decision_status: Approved
      approver: "Architecture Governance"
      decision_date: "2026-12-09"
      approved_version:
        scheme: content-hash
        value: "52ee0dd46f79870bc8ec2c066eba1ee3f7004f89d7da506ce40b0a23c722c7fb"
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference: []
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-12-09"
      last_verification_note: "Converged on 2026-12-09 under Issue #3119 as an Approved / Non-Canonical / Informative pointer document; sole normative authority belongs to 04-memory-compiler/accepted-receipt-and-idempotency-contract.md."
    usage_status: Active
    modification_status: Unchanged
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

- Contract ID: H-IDEMPOTENCY-REPLAY-001; version 0.1.0.
- Status: Approved / Non-Canonical / Informative (pointer to 04-memory-compiler SSOT); not normative, not a wire/schema freeze.
- Work item: AID-2026-099 (PROVISIONAL).
- H owns BMCP request identity, transport attempts, protocol receipts and replay disclosure. H does not own C provider outcome truth, G Applied, D ForgetFence, I authorization policy or Storage physical atomicity.

## 1. Reading rules and vocabulary

This is a candidate proposal, not evidence of implementation. MUST/MUST NOT below are proposed contract requirements, not currently approved normative rules. DOCUMENTED_ONLY checkpoints test whether this text defines a rule. EVIDENCE_REQUIRED checkpoints require exact-version implementation, storage, conformance or Owner evidence; prose alone cannot pass.

The additional namespace and replay requirements introduced in this revision are **informative design notes recorded by this document (sole normative authority belongs to `04-memory-compiler/accepted-receipt-and-idempotency-contract.md` per `#3119`)**. They are not represented as previously approved BMCP 1.2.17 requirements, are not evidence of a 1.2.17 schema or wire-format change, and do not acquire approval merely by appearing in this candidate. They require the applicable H/I and cross-Owner review and approval before being treated as an accepted implementation contract.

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

### 3.1 Proposed lookup identity

The complete tuple is the lookup identity, never the raw key alone.

The namespace defined by this document is:

**HIdempotencyIdentity = (protocol_domain, authority_ref, tenant_ref, principal_ref, tool_ref, operation_kind, key_profile, idempotency_key)**

Each component has the following meaning:

- `protocol_domain`: fixed H/BMCP domain discriminator and contract family. It is a protocol-owned constant, not a caller-selected tenant or tool value.
- `authority_ref`: stable canonical identity of the authority that owns and resolves the operation namespace. It is not a display name or an unverified caller assertion.
- `tenant_ref`: stable canonical tenant identity resolved by the responsible authority. If the operation is scoped rather than tenant-owned, the authority must provide its canonical scope identity through this component. A missing, unresolved or ambiguous tenant/scope identity is rejected.
- `principal_ref`: stable canonical identity of the authenticated principal initiating the logical operation, resolved in the authority's identity domain. It is not a display name, session identifier or caller-supplied unverified string.
- `tool_ref`: stable canonical identity of the registered BMCP tool or operation provider being invoked. It is not a display label, adapter instance name or transport endpoint that can change across retries.
- `operation_kind`: stable canonical identifier for the semantic operation. Different operation semantics must use different values even when they invoke the same tool.
- `key_profile`: agreed opaque-key encoding/profile identifier and version. It is part of identity so that keys governed by different profiles cannot alias.
- `idempotency_key`: opaque caller-generated value, unchanged across retries of the same logical operation.

All eight components are required. A missing, empty, unresolved, malformed or unauthorized component MUST cause fail-closed rejection before H admission. H MUST NOT substitute a default tenant, principal, tool, operation or authority; MUST NOT infer a missing component from a mutable session; and MUST NOT silently fall back to the earlier six-component tuple.

**Principal and tool are namespace dimensions, not merely descriptive request attributes.** Principal identifies whose logical operation is being deduplicated; tool identifies which registered operation target owns the semantic invocation. Consequently, two principals invoking the same tool with the same raw key are different identities, and one principal invoking two different tools with the same raw key is also two different identities.

This is an explicit change from the earlier candidate wording that treated Agent and Session as request-binding/authorization attributes and used `(protocol_domain, authority_ref, tenant_or_scope_ref, operation_kind, key_profile, idempotency_key)` as the complete lookup tuple. That earlier wording did not make principal or tool independent deduplication dimensions. It is not silently reinterpreted: this revision explicitly supersedes that candidate lookup-identity definition for the scope of this document. The reason for the change is to prevent unrelated principals or tools within a shared tenant/authority/operation space from colliding or receiving one another's receipts, while preserving the rule that transport/session changes do not create a new logical operation. This is a new design constraint requiring H/I and cross-Owner review; it is not asserted to be an already-approved BMCP 1.2.17 rule.

### 3.2 Canonicalization and deterministic tuple encoding

Namespace equality MUST be computed from canonical component values, never from display strings or ad hoc concatenation.

For each textual component:

1. Resolve the value from its authoritative source before constructing the tuple. `authority_ref`, `tenant_ref`, `principal_ref` and `tool_ref` must be authority-resolved identities; `operation_kind` and `key_profile` must be registered identifiers.
2. Require valid Unicode input and encode the canonical value as UTF-8.
3. Normalize Unicode to NFC before validation and encoding. Canonically equivalent Unicode sequences therefore produce the same component bytes.
4. Do not case-fold or lowercase identity values. Comparison is case-sensitive after NFC normalization. Protocol-owned fixed identifiers must use their registered spelling.
5. Do not silently trim whitespace. Leading or trailing Unicode whitespace is invalid and MUST be rejected. Identity components must not contain whitespace or control characters unless a future, separately reviewed profile explicitly permits them. Internal whitespace is not collapsed or rewritten.
6. Reject empty values, invalid UTF-8, unpaired surrogate input, embedded NUL, control characters and values that cannot be resolved to one authoritative identity.
7. The opaque `idempotency_key` is validated under its declared `key_profile`; it is not Unicode-normalized, case-folded or otherwise rewritten by H. The profile must define its byte representation and reject malformed values.

The canonical tuple encoding MUST be unambiguous and versioned. The encoding defined by this proposal is a sequence of tagged, length-delimited fields in the exact tuple order:

1. A fixed namespace-encoding discriminator identifying the H idempotency tuple encoding.
2. The encoding version identifier.
3. Each tuple component in the order listed in §3.1, represented by its fixed field tag, an unsigned 32-bit big-endian byte length, and the exact canonical component bytes.

The length is the number of bytes after UTF-8 encoding, not the number of Unicode code points or characters. Empty components are prohibited, so every required component has a positive encoded length. A component that cannot be represented within the unsigned 32-bit length field is rejected. Tags are fixed by the encoding definition and cannot be supplied or reordered by callers.

No delimiter escaping is needed or permitted as a substitute for length delimitation. Delimiter characters occurring in otherwise valid component bytes remain ordinary data and cannot change tuple boundaries. Implementations MUST NOT build identity by joining values with `:`, `/`, `|`, NUL, whitespace or another delimiter, even if a particular deployment believes those characters cannot occur.

The lookup key is the exact encoded tuple, or a collision-resistant digest of those exact bytes where the storage index requires a fixed-width key. If a digest is used, the implementation MUST retain or verify the full canonical tuple on lookup so that a digest collision cannot merge identities. The encoding version and all component tags are part of the identity. A future encoding change requires a separately identified profile and MUST NOT silently reinterpret existing records.

### 3.3 Generation and collision isolation

1. The initiating Producer/Client generates one opaque key before first send and retains it across retry/reconnect.
2. H MUST NOT mint a new key merely because of timeout, lost ACK or reconnect.
3. Each transport execution receives a fresh H Attempt ID.
4. The key profile must provide collision-resistant uniqueness appropriate to deployment. Entropy/encoding rules are normatively defined in `04-memory-compiler/accepted-receipt-and-idempotency-contract.md` (#3119).
5. Namespace components must use the canonical, unambiguous, versioned, length-delimited tuple encoding defined in §3.2. Ambiguous delimiter concatenation is prohibited.
6. The same raw key under another authority, tenant/scope, principal, tool or operation kind is a different identity and MUST NOT resolve to, disclose or mutate the first identity's receipt or operation. Same full tuple with a different request digest is Conflict, not a second operation.
7. A key must not be derived solely from mutable Session ID, Agent display name, timestamp, payload digest or Attempt ID.
8. A retry MUST resolve all namespace dimensions again from authenticated and authoritative request context. If any dimension differs from the original tuple, the request is not a retry of that operation. H MUST NOT rewrite the original tuple to match the new request.
9. A caller that cannot establish the original principal or tool identity MUST fail closed; it must not search for a matching raw key across principals, tools, tenants or authorities.

**Cross-tenant/scope and cross-authority isolation are hard invariants.** A matching raw key, request digest, operation kind, principal or tool does not establish identity across different `tenant_ref` or `authority_ref` values. The isolation decision is made at tuple construction and again at authoritative ledger lookup, before duplicate classification, receipt retrieval, replay disclosure or any operation-side effect. A mismatch in either `tenant_ref` or `authority_ref` is a different namespace and MUST NOT be treated as Duplicate, Conflict against the other namespace, or permission to inspect the other namespace's receipt. Scope aliases must first resolve to the same canonical tenant/scope identity under the responsible authority; unproven aliases are not equivalent.

### 3.4 Request digest binding

The first accepted request binds the full namespace tuple to one immutable request digest and exact final request boundary. Digest algorithm, canonical serialization, volatile transport-field treatment and profile negotiation remain owned by the applicable C/H contract and must be pinned consistently; this proposal does not define a competing digest profile. A retry must reproduce the same semantic digest. Changed semantic payload requires a new logical operation and new key.

The authoritative H ledger MUST compare the request digest only after confirming exact full-tuple equality. A digest mismatch under the same complete tuple is a Conflict as defined in §7. A matching digest under a different tuple is not a Duplicate and MUST NOT cause cross-namespace receipt disclosure.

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

This section's explicit admission-relative horizon, boundary comparison, expired-key rejection, permanent non-reuse index and fail-closed undefined-horizon behavior are informative design notes documented here for reference only (sole normative authority belongs to `04-memory-compiler/accepted-receipt-and-idempotency-contract.md` per `#3119`). They do not claim that BMCP 1.2.17 previously fixed a replay duration or encoded an expiry status.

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
  authority_ref: <authority>
  tenant_ref: <resolved tenant or canonical scope>
  principal_ref: <authenticated canonical principal>
  tool_ref: <registered canonical tool>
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

The receipt also binds the authenticated caller/principal and I authorization-decision reference, without treating either as current replay authorization. The `principal_ref` in the namespace is the canonical initiating principal identity; the caller/authentication evidence in the receipt records the authenticated evidence used to establish it. Sensitive payload plaintext is not copied into the receipt.

- receipt_id, namespace tuple, logical operation ID, request digest, final boundary and first Attempt ID are immutable after admission.
- The receipt records the replay policy reference and admission-relative expiry used for the identity. These fields are immutable; a policy change does not silently rewrite an existing admission's replay horizon.
- Retry creates a new Attempt ID and append-only observation; it never overwrites the receipt or earlier attempt evidence.
- State changes are append-only transition/evidence records. A mutable latest-status projection may be cached but is not the audit source.
- A terminal receipt cannot be rewritten from SUCCEEDED to FAILED or vice versa. Correction uses a new linked record with issuer/reason; original remains.
- Receipt digest/signature authenticates exact immutable fields and evidence refs. Cryptographic profile and key rotation (`ACTIVE`/`RETIRING`/`REVOKED`) are consumed via `#2915` per `04-memory-compiler/accepted-receipt-and-idempotency-contract.md` (#3119).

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

This proposal does not define Storage schema, database transaction, WAL/fsync profile, COC same-GID protocol, VisibilityPointer or PublicationReceipt; these belong to Storage/AID-2026-098. It does not define CSubmitOutcome or G Applied semantics, D namespace canonicalization/Fence generation, I policy, crypto/key/hash/canonical JSON/entropy profiles, or a fixed dedupe TTL. It does not claim production multi-replica linearizability, durable replay, crash recovery or runtime conformance.

The namespace encoding, principal/tool namespace dimensions, admission-relative replay horizon, permanent non-reuse index and expired-key rejection defined in this revision are new design constraints of this candidate document. They do not modify or claim approval of the BMCP 1.2.17 wire/schema baseline. Adoption requires the applicable H/I and cross-Owner review and approval.

Open decisions: H/I acceptance of key/receipt profiles; exact AID-2026-098 Storage pin and retention mapping; H Attempt ID ↔ C/G DeliveryAttempt mapping; C/G/H acceptance of digest/final-boundary join; D/I replay callback evidence; Owner acceptance of H admission linearization; permanent-index schema, exact-match lookup, atomic compaction, non-eviction, capacity/backpressure and backup/restore behavior; evidence that the permanent non-reuse invariant is enforced across replicas and recovery; acceptance of the new namespace encoding and replay-horizon constraints.

## 11. Reviewer checkpoints

PASS/FAIL must be recorded against exact document version and evidence. DOCUMENTED_ONLY may pass by text inspection. EVIDENCE_REQUIRED cannot pass from prose or a local shape test.

| ID | PASS iff | FAIL iff | Evidence |
|---|---|---|---|
| HIR-01 | Complete tuple contains protocol domain, authority, tenant/scope, principal, tool, operation kind, key profile and opaque key; all required components are present and authoritative | Bare key, missing dimension, ambiguous identity or unverified component | DOCUMENTED_ONLY |
| HIR-02 | Producer generates one key per logical operation and retains it across retries | Timeout/reconnect rotates key | DOCUMENTED_ONLY |
| HIR-03 | Principal and tool are explicit namespace dimensions; Session and Attempt remain outside the namespace; Attempt is independent per transport execution | Principal/tool omitted, or Session/Attempt splits one logical operation | DOCUMENTED_ONLY |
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

**Documented candidate only.** This proposal separates H idempotency, C outcome, G Applied, D Fence, I authorization and Storage atomicity boundaries; it does not prove cross-Owner acceptance, AID-2026-098 availability/pinning or implementation conformance. All EVIDENCE_REQUIRED checkpoints remain OPEN. The permanent non-reuse index and its retention, lookup, compaction, capacity and recovery behavior are also EVIDENCE_REQUIRED and remain OPEN. This document does not modify runtime, validator, schema, workflow, deployment or Issue status.

The namespace composition and canonical encoding, principal/tool identity dimensions, admission-relative replay horizon, permanent non-reuse index, expired-identity rejection and fail-closed undefined-horizon behavior are informative design notes documented here for reference only; sole normative authority belongs to `04-memory-compiler/accepted-receipt-and-idempotency-contract.md` under `#3119`. They are not represented as previously approved BMCP 1.2.17 facts or as an approved wire/schema change.

<!-- BEGIN #3119 INFORMATIVE SYNC -->
## #3119 Informative Sync: B/E/H/I Idempotency Namespace & Receipt Verification Pointer

> **Informative Notice (`#3080` Aligned):** This document is strictly **Informative** (`normative_status: Informative`, `canonical_status: Non-Canonical`). It does not define independent normative rules for idempotency keys, entropy, key rotation, or error codes, and does not alter `#3122` (`bmcp://` URI syntax and MCP Streamable HTTP transport).

- **Sole Normative SSOT:** All normative requirements for the 4-step Pre-Ledger execution order (`1. Auth & #2915 Signature Verify -> 2. Key Encoding & Entropy Pre-Check -> 3. Tenant/ScopeContext Namespace Binding -> 4. Idempotency Ledger Read/Write`), `16..128` byte / `>= 128 bits` `[A-Za-z0-9._-]` key rules, `payload_hash` coverage, `IDEMPOTENCY_CONFLICT` / `IDEMPOTENCY_WINDOW_EXPIRED` / `FORGOTTEN_TOMBSTONE`, and the 3-level error masking order (`AUTH_FAILED -> NOT_FOUND_OR_DENIED -> Business Code`) are governed exclusively by `04-memory-compiler/accepted-receipt-and-idempotency-contract.md`.
- **Cryptographic Profile Pointer (Closes `08:178`):** `crypto_profile_id`, `kid`, and `ACTIVE`/`RETIRING`/`REVOKED` key rotation semantics are consumed exclusively via `#2915` as referenced by `04-memory-compiler/accepted-receipt-and-idempotency-contract.md`.
- **Entropy & Encoding Pointer (Closes `08:115`):** All entropy and wire-encoding constraints are governed by `04-memory-compiler/accepted-receipt-and-idempotency-contract.md` (zero silent truncation or normalization).
<!-- END #3119 INFORMATIVE SYNC -->
