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
- Source revision: 0246c2f4fbfca7a7322c09a063f0124a33aa9197


- Contract ID: H-IDEMPOTENCY-REPLAY-001; version 0.1.0.
- Status: **Informative reference only**; the existing normative SSOT remains [`04-memory-compiler/accepted-receipt-and-idempotency-contract.md`]; the linked Layer-04 Idempotency Namespace and Receipt Verification Closure Contract is only a Draft / Candidate companion until Owner E approval with Owner B/H/I co-sign and consolidation/ratification; see the [Draft / Candidate closure companion](../../../04-memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract.md).
- Work item: AID-2026-099 (PROVISIONAL).
- H owns BMCP request identity, transport attempts, protocol receipts and replay disclosure. H does not own C provider outcome truth, G Applied, D ForgetFence, I authorization policy or Storage physical atomicity.

## 1. Reading rules and vocabulary

This is an Informative protocol-side reference, not a normative source or implementation evidence. The existing `accepted-receipt-and-idempotency-contract.md` remains the current normative SSOT for effective namespace, key, digest, validation-order, error, retention, and receipt-verification requirements. The linked Layer-04 Draft / Candidate companion proposes additional closure provisions but has no current normative effect pending formal Owner E approval with Owner B/H/I co-sign and consolidation/ratification. DOCUMENTED_ONLY checkpoints test whether this reference points to a rule; EVIDENCE_REQUIRED checkpoints still require exact-version implementation, storage, conformance or Owner evidence; prose alone cannot pass.

Effective namespace and replay requirements remain governed by the existing accepted-receipt SSOT; the linked Layer-04 document is a Draft / Candidate proposal and does not become normative before the approval, co-sign, consolidation, and ratification conditions stated above. This Informative mirror does not create, approve, or amend BMCP 1.2.17 wire/schema requirements and does not constitute implementation evidence.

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

The six-field identity shown below is the proposed Draft / Candidate identity specified by the companion `04-memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract.md` (Draft / Candidate; `approver: null`); it is not an already-effective Layer-04 Normative SSOT. Until formal Owner E + Owner B/H/I co-sign, consolidation into the accepted-receipt contract, and ratification, the existing authoritative normative SSOT remains `04-memory-compiler/accepted-receipt-and-idempotency-contract.md`:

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

**Informative H-to-Event-Store projection (no new identity field):** The Phase-1 Event Store hash input has six existing string positions and no dedicated slots for `protocol_domain`, `tool_ref`, or `key_profile`. To make its `(producer_actor_ref, idempotency_key)` key preserve the full H six-field namespace without changing that six-element contract, the authenticated gateway maps the canonical `protocol_domain`, exact canonical `ToolRef`, stable operation-family identifier, and approved `key_profile` to `event_store_operation_family = "h2e-op:v2:" + BASE64URL_NOPAD(UTF8(canonical_protocol_domain)) + ":" + BASE64URL_NOPAD(UTF8(canonical_tool_ref)) + ":" + BASE64URL_NOPAD(UTF8(canonical_operation_family)) + ":" + BASE64URL_NOPAD(UTF8(canonical_key_profile))`. Unpadded Base64url is injective over bytes; the fixed version tag and `:` separator make the four-part composite unambiguous. This value occupies the existing Phase-1 `operation_family` slot in `[issuer_ref, authenticated_principal_ref, producer_identity_ref, security_domain_ref, validated_scope_binding, operation_family]`; the gateway MUST also bind that exact value into the submission attestation. Consequently, requests differing in `protocol_domain`, authenticated `tool_ref`, `operation_family`, or `key_profile` cannot share the same actor-hash preimage for an otherwise identical principal/producer/scope/key tuple; distinct 32-byte SHA-256 outputs follow under the hash collision-resistance assumption. This is a projection rule only: it adds no outer H tuple field, changes no Event Store schema/key shape, and does not make this Informative document a second normative SSOT.



### 3.2 Canonical tuple encoding

Namespace equality is computed from the six typed canonical values in the exact tuple order above. Each field has a fixed tag and an unsigned length prefix followed by its exact canonical bytes; `authority_ref` is encoded as one tuple component whose internal typed fields are themselves unambiguously encoded. The encoding is versioned and deterministic. Delimiter concatenation, field omission/reordering, display-name comparison, and session/attempt substitution are prohibited. `authority_ref` MUST encode the ordered typed components (authenticated_issuer, Principal, ProducerIdentity, tool_ref, security_domain) using distinct fixed tags and unsigned length prefixes; the exact canonical `tool_ref` bytes participate in namespace equality.

Precise validation, key-byte constraints, and failure behavior remain governed by the currently effective `04-memory-compiler/accepted-receipt-and-idempotency-contract.md`; the linked closure companion remains Draft / Candidate. This Informative document does not create an alternate Unicode normalization rule, key profile, or namespace encoding.

### 3.3 Retry and collision isolation

1. The initiating Producer/Client creates one caller key before the first send and retains the exact bytes across retry/reconnect.
2. H MUST NOT mint a new key merely because of timeout, lost ACK, reconnect, Session rotation, or a new transport Attempt.
3. Each transport execution receives a fresh H Attempt ID; Attempt ID is evidence of one attempt, never part of the six-field identity.
4. A retry MUST reconstruct all six fields from authenticated and authoritative request context. If any tuple field differs, it is not a retry of the original logical operation.
5. Same complete tuple + same semantic digest resolves to the original receipt; same complete tuple + different digest is Conflict. Matching raw keys under different authority or tenant/scope bindings are separate namespaces, not cross-namespace Duplicate or Conflict.
6. The caller key MUST meet the byte alphabet, length, and CSPRNG entropy requirements defined by the existing authoritative normative SSOT `04-memory-compiler/accepted-receipt-and-idempotency-contract.md`; any additional closure-companion profile remains Draft / Candidate pending formal Owner E + Owner B/H/I co-sign, consolidation and ratification. This 08 reference does not define a second key profile.
7. Same authenticated `Principal` + same exact `idempotency_key` + different registered `tool_ref` values are separate namespaces; they MUST NOT conflict, replay, disclose, or mutate one another's receipts.

### 3.4 Request digest binding

The first accepted request binds the complete six-field tuple to one immutable semantic request digest and exact final request boundary. The existing accepted-receipt SSOT remains authoritative for currently effective requirements; the linked Draft / Candidate companion proposes additional digest coverage, canonical byte binding, excluded attempt-local fields, and error behavior, pending formal approval and ratification. A retry must reproduce the same semantic digest; changed semantic payload requires a new logical operation and new caller key. This Informative document defines no competing digest profile.

## 4. Deduplication window and persistence

This section provides only an Informative summary of unratified candidate concepts for the replay horizon, boundary comparison, expired-key rejection, permanent non-reuse index, ordered compaction, fail-closed undefined-horizon handling, and proposed capacity/continuous-operation policy. The linked Draft / Candidate closure companion outlines Stage-4 pruned-key tombstone and retention lower-bound precedence in §4 (while the remaining replay-horizon, permanent non-reuse index, compaction, and capacity provisions remain unratified proposals pending formal Layer-04 consolidation); none of these candidate provisions are effective normative definitions until Owner E approval with Owner B/H/I co-sign and consolidation/ratification. Until then, the currently effective `04-memory-compiler/accepted-receipt-and-idempotency-contract.md` remains the sole normative SSOT (and leaves detailed retention horizons OPEN). See the [Draft / Candidate closure companion](../../../04-memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract.md) §4. This section creates, amends, or owns no normative constraint and does not claim that BMCP 1.2.17 or the currently effective Layer-04 SSOT has already ratified a fixed replay duration, expiry status, or permanent-index policy.

Informative summary of unratified candidate provisions (NOT yet ratified by the currently effective `04-memory-compiler/accepted-receipt-and-idempotency-contract.md`):

- Replay horizons are admission-relative (`admitted_at + replay_horizon` on the authoritative ledger's time basis), bound to the complete canonical `HIdempotencyIdentity` and immutable payload digest, and fail closed when undefined or unavailable.
- Full receipts and replay-protection tombstones are retained for at least the published horizon, backed by a durable, non-evictable permanent non-reuse index with ordered compaction and fail-closed capacity-exhaustion behavior; expired identities are rejected rather than admitted as new operations.
- H protocol receipt/replay metadata resides in the H-owned durable ledger, whereas business mutation, immutable domain version, CAS, idempotency record, and canonical commit sequence are Storage-owned under AID-2026-098. An H admission receipt does not prove Storage business commit, and a Storage prepared receipt alone is not G Applied; when H and Storage ledgers cannot be atomically updated under the applicable Storage/COC contract, the operation remains Pending/Unknown until reconciliation proves its terminal result.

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

This Informative document does not define physical storage layouts, persistence transaction mechanics, or durability profiles, COC same-GID protocol, VisibilityPointer or PublicationReceipt; these remain Storage-owned. It does not define CSubmitOutcome or G Applied semantics, D Forget Fence generation, I authorization/retention policy, or Layer-09 cryptographic algorithms/trust roots. The existing `04-memory-compiler/accepted-receipt-and-idempotency-contract.md` remains the authoritative normative SSOT for currently effective namespace, key, digest, validation-order, replay-error and retention requirements. The linked `04-memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract.md` is only a Draft / Candidate proposal, not the Layer-04 Normative SSOT, and has no effective normative force pending formal Owner E + Owner B/H/I co-sign, consolidation into the accepted-receipt contract and ratification. The document does not claim production multi-replica linearizability, durable replay, crash recovery or runtime conformance.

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

### Informative Reference to Layer-04 Precedence

**Informative pointer only:** `H-IDEMPOTENCY-SSOT-001` is a Draft / Candidate closure proposal and does not supersede or override the existing normative SSOT `04-memory-compiler/accepted-receipt-and-idempotency-contract.md`. It has no effective precedence unless and until Owner E formally approves it with Owner B/H/I co-sign and it is consolidated and ratified. The existing SSOT remains authoritative in the interim. The proposal is described in §1 of the [Layer-04 Idempotency Namespace and Receipt Verification Closure Contract](../../../04-memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract.md). This Layer-08 document is strictly Informative, asserts no normative supersession authority of its own, and defers to the existing normative `accepted-receipt-and-idempotency-contract.md`; `H-IDEMPOTENCY-SSOT-001` remains only a Draft / Candidate proposal until formally approved and ratified.

**Informative reference only.** The six-field namespace, Layer-04 field mapping, key encoding/entropy profile, canonical digest coverage, serial validation order, error mapping, retention lower bound, permanent non-reuse marker, and Forget-tombstone precedence are proposed by the Draft / Candidate companion linked in §13. They are not effective normative definitions until formal Owner E approval with Owner B/H/I co-sign and consolidation/ratification; the existing accepted-receipt contract remains the normative SSOT in the interim. The three previously OPEN design questions are addressed by this proposal but remain subject to formal approval and ratification; this does not assert implementation conformance.

Implementation evidence remains EVIDENCE_REQUIRED: cross-Owner acceptance, exact AID-2026-098 Storage pin, atomic reservation, durable non-evictable identity index, compaction, capacity/backpressure, replication, backup/restore, and crash recovery. This file does not modify runtime, validator, schema, workflow, deployment, or Issue status.

## 13. Layer-04 Draft closure proposal reference (Informative)

This file is an Informative protocol-side navigation document only. The linked Layer-04 Draft / Candidate companion proposes definitions for the six-field `HIdempotencyIdentity`, Layer-04 field mapping, four serial validation stages, zero Ledger writes in stages 1–3, six error codes, payload-digest coverage, retention lower bound, and Forget tombstone behavior. These proposals are not effective normative definitions until formal Owner E approval with Owner B/H/I co-sign and consolidation/ratification; the existing `accepted-receipt-and-idempotency-contract.md` remains the normative SSOT in the interim. See the [Draft / Candidate closure companion](../../../04-memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract.md). Layer-09 cryptographic profiles remain governed by [Issue #2915](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/2915). This document creates no second namespace, key profile, digest profile, or cryptographic authority.
