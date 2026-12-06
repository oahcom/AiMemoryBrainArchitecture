---
document_metadata:
  steward: "B-DOMAIN-MODEL"
  domain: domain-model
  role: reference
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
  authority:
    canonical_status: Candidate
    canonical_conflict_status: Under-Review
    normative_status: Informative
  bilingual_counterpart:
    source: "13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/cross-owner-domain-semantics-matrix.md"
    en: "docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/cross-owner-domain-semantics-matrix.md"
    zh-CN: "docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/cross-owner-domain-semantics-matrix.md"
    mirrors:
      - "docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/cross-owner-domain-semantics-matrix.md"
      - "docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/cross-owner-domain-semantics-matrix.md"
---

# Cross-Owner Domain Semantics Matrix

- Document ID: `B-XOWN-DOMAIN-002`
- Baseline repository: `oahcom/AiMemoryBrainArchitecture`
- Baseline branch: `docs/pure-arch-m07-domain-reality-001b`
- Baseline commit: `27a68094ffd335951c325d8d721563135b0d2c9d`
- Role: B-owned informative cross-owner semantic reconciliation reference.
- Coverage: B, D, E, F, G, H, I, Storage, A.
- Evidence boundary: this matrix summarizes the five named artifacts at the pinned commit. It does not assert that referenced live owner branches, later artifacts, implementations, or approvals were independently re-fetched or accepted.

## 1. Purpose and interpretation

This matrix records how the B domain-model vocabulary relates to the semantic responsibilities of the other owners. It is a cross-owner reference, not a new owner contract, schema, state machine, architecture decision, or approval.

The matrix preserves each owner's authority over its own semantic decisions and execution boundaries. A correspondence statement means that the concepts can be related without collapsing their distinct meanings. It does not transfer ownership or establish acceptance.

Where the pinned sources identify incompatible definitions, unresolved authority boundaries, incomplete consumer mappings, or insufficient evidence, the matrix names the corresponding `B-CONFLICT-0xx` entry. It does not silently select one side. A candidate, delegated review, local test, or synthesis statement does not close a conflict unless the conflict register's closure criteria are met.

**Frozen-archive rule:** This matrix does not rewrite, amend, replace, or otherwise modify any frozen archive. Frozen archive content is authoritative as its original bytes. This matrix is an additional B-owned reference only.

## 2. Fixed owner matrix

| Owner | Semantic commitment | Correspondence to B | Conflict id | Status |
|---|---|---|---|---|
| B | B defines domain vocabulary and semantic distinctions for Memory, Claim, Fact, Entity, Relation, Source, Evidence, Provenance, typed references, identity stability, temporal meaning, and lifecycle terminology. Domain identity is opaque and stable; immutable versions have their own identities. Claim epistemic standing is separate from Memory lifecycle. Evidence is distinct from Source, Claim, and Confidence. B's current preferred Fact/Claim Option A remains a candidate: a Claim proposition thread and an independently addressable Fact attestation object. | B is the semantic vocabulary and type-boundary owner for this matrix. Its concepts provide the domain-side meanings consumed by D/E/F/G and referenced by C/H/I/Storage. B does not allocate or commit canonical identities on behalf of D, authenticate Principals on behalf of I/H, or approve downstream owner contracts. | `B-CONFLICT-001`, `005`, `006`, `007`, `008`, `009`, `010`, `011`, `014` | Candidate semantics; B2 remains IN PROGRESS / NOT PASSED. Fact/Claim ADR and Claim identity remain blocked. Typed-reference mapping does not establish complete scope taxonomy or governance approval. |
| D | D owns canonical Memory lifecycle execution, ForgetOperation and ForgetFence semantics, canonical commit-cursor semantics, Producer Registration and Barrier behavior, canonical persistence/commit mechanics, and dependency lineage. D's Memory lifecycle includes Candidate, Consolidated, Active, Superseded, Archived, and Forgotten. ForgetOperation phases are a separate state dimension; “Forgetting” is not a Memory state. D's canonical cursor is not interchangeable with domain time or other owners' epochs/cursors. | B defines the domain meaning and non-equivalence rules for Memory, MemoryVersion, Claim, lifecycle terms, and temporal dimensions. D owns the canonical Memory lifecycle and commit execution that realizes those meanings. B's candidate ClaimRef/ClaimRevisionRef proposal does not authorize D schema freeze; D's own Claim identity and ConflictSet mechanics remain contingent on the Fact/Claim decision. | `B-CONFLICT-002`, `003`, `004`, `006`, `007`, `009`, `011`, `014` | D semantic ownership is recorded; cross-owner realization and several exact contracts remain open. Forget suppression is not global Forget completion or physical purge. Claim identity and dependent schemas are not frozen. |
| E | E owns Compiler Ingress, compiler work and attempt state, extraction/normalization, derivation, producer-side admission, and output staging. `ExtractionIR` and `CandidateProposition` are pre-canonical representations; E does not mint canonical Fact/Claim identities or adjudicate truth. Derived outputs require source/version lineage and method provenance. E cannot declare an artifact Published solely from local compiler state or staged bytes. | B defines the meaning of canonical domain objects, Evidence, Provenance, and Claim epistemic standing. E produces candidate inputs and derived artifacts that may later be admitted through D-owned canonical boundaries. E must preserve B/D identity and provenance references rather than converting pre-canonical extraction output into canonical truth. | `B-CONFLICT-001`, `006`, `007`, `009`, `010`, `011`, `014` | Pre-canonical boundary is recorded; downstream schemas, final Evidence/Provenance contracts, Storage publication, and exact consumer acceptance remain open or conditional. |
| F | F owns Retrieval, ranking, indexing, cache, Working Set, and runtime retrieval/final suppression behavior. F consumes canonical exact references and preserves revision/currentness constraints; it does not adjudicate disputed Claims, change canonical Memory, or own G's Applied state. F's Working Set is a runtime retrieval construct, not a canonical Memory or G ContextVersion. | B defines the identities and meanings of Memory, MemoryVersion, Claim, Entity, Relation, Evidence, and typed references. F consumes these domain objects through exact references and applies retrieval policy without changing their canonical identity or epistemic status. F Working Set must remain distinct from G ContextVersion and E compiler input bundles. | `B-CONFLICT-002`, `004`, `008`, `011`, `014` | Consumer boundary is described, but exact revision/currentness and Context mappings require owner-pinned acceptance. Retrieval/index/cache state cannot be promoted to canonical domain state. |
| G | G owns desired Context, ContextVersion, ChangeSet, ContextEntry semantics, Applied records, delivery reconciliation, and current-use projections. ContextVersion and ChangeSet are G-owned identities. ContextEntry pins an exact MemoryVersion. Historical Applied and current-use eligibility are distinct. The complete Applied predicate belongs to G and requires the owner-defined evidence chain; an Adapter or transport ACK alone is insufficient. | B defines shared domain identity and non-equivalence constraints. G binds its Context structures to exact B/D MemoryVersion references without making ContextVersion a MemoryVersion or creating canonical Claim/Fact identity. G's Applied record is a separate operational fact, not a new epistemic status or a claim that the model comprehended delivered content. | `B-CONFLICT-002`, `005`, `008`, `011`, `015` | Context ownership is established at the semantic boundary; exact schema, durable Applied persistence/restore, consumer acceptance, and complete execution evidence remain open or unverified. |
| H | H owns BMCP wire representation, transport and authenticated-transport integration, ACK classes, capability and reconnect behavior, and wire/session binding. An ACK proves only the bounded postcondition declared by its ACK class; it does not independently prove Applied, provider submission, authorization, or Storage publication. H wire identity and verification are distinct from C origin-signing semantics and I trust registration. | B defines typed reference distinctions, including RuntimeSessionRef, ActorRef, PrincipalRef, and ScopeRef. H transports and binds references under its protocol boundary; it does not redefine their domain meaning, mint canonical domain identities, or replace I's Principal/trust decisions. H ACK evidence is one input to, not a substitute for, G's Applied predicate. | `B-CONFLICT-002`, `008`, `013`, `015` | Wire/reference candidates and bounded local validation exist, but production issuer/signature verification, I trust registration, durable replay, and full Applied proof remain open or unverified. |
| I | I owns issuer trust, Principal registration and resolution, delegation, authorization, revocation, PermissionEpoch, retention policy, and global Forget policy/completion criteria. Authentication, reference resolution, and authorization are separate decisions. I's COMMIT_WON is an authorization-order decision, not proof of Storage publication. I controls global Forget criteria but does not itself provide Storage physical-erasure evidence. | B defines the semantic types and distinctions that I policy consumes, including PrincipalRef, ActorRef, ScopeRef, EnvironmentRef, and PermissionEpoch's non-equivalence to D fences or Storage revisions. I supplies security and governance decisions; B cannot infer I approval from a type proposal, schema review, or delegated acceptance. | `B-CONFLICT-003`, `004`, `005`, `013`, `015` | Trust and authorization ownership is defined; complete taxonomy, production trust registration, exact profile/key lifecycle, global Forget inventory/approval, and cross-owner evidence remain open or conditional. |
| Storage | Storage owns durable physical transactions, transaction recovery, visibility pointers, publication receipts, physical storage capability, and target-scoped persistence/erasure evidence. `COMMIT_WON` is not Published. Published requires the Storage-owned visibility transaction and authoritative receipt/pointer readback. Staged bytes, an outbox notification, or a local owner state do not establish reader visibility. The per-authority serialization anchor is an implementation/serialization primitive, not a canonical B domain entity or universal counter. | B defines domain identity and temporal meaning; Storage supplies physical persistence and transaction-time evidence without redefining B's domain timestamps or identity. Storage serialization identifiers, transaction IDs, revisions, and anchors must not alias BrainAuthorityRef, D fence generations, I PermissionEpoch, C sequence, or COC position. Storage's manifest consistency finding is bounded and does not imply L4 implementation or global acceptance. | `B-CONFLICT-003`, `004`, `007`, `009`, `013`, `014`, `017` | Storage topology/manifest evidence is a candidate with enumerated blockers. `B-CONFLICT-017` is MITIGATED only at manifest-consistency level. Durable production ingress, same-GID recovery, physical purge proof, and L4 implementation remain unverified/open. |
| A | A owns cross-module integration, contract registration, system-level dependency coordination, and integration review. A cannot approve another owner's semantic decision merely by synthesizing it. A's integration packages and reviews must bind exact versions and preserve owner-local authority. A's coordination role includes identifying implementation/conformance ownership and requiring independent evidence. | B supplies domain semantics for integration; A maps those semantics into cross-owner contracts and gates. A review can confirm consistency of an exact candidate package within its declared scope, but cannot replace B/D/E/F/G/H/I/Storage approval, Architecture Governance approval, independent QA, or production evidence. | `B-CONFLICT-001`, `002`, `003`, `004`, `005`, `006`, `008`, `012`, `013`, `015`, `016`, `017` | Integration synthesis is not global acceptance. Implementation/conformance authority and bilingual semantic parity remain unresolved; delegated exact-version reviews do not become independent human Owner approvals. |

## 3. Cross-owner invariants

The following distinctions are required when interpreting the matrix. They summarize the pinned B identity, state, and temporal/evidence semantics together with the owner boundaries recorded in the cross-owner matrix and conflict register.

1. **Identity is not authentication or permission.** Domain Identity, Typed Reference, Identity Claim, Authentication Credential, Authenticated Principal, ActorRef, and Permission are different concepts. A serialized identifier does not prove the presenter's identity, registration, or permission.
2. **Owner authority is non-substitutable.** B defines domain reference types; I resolves trust and authorization; H binds authenticated transport; C owns provider submission truth; D owns canonical lifecycle/fence/cursor semantics; E owns compiler work; F owns retrieval; G owns Context and Applied; Storage owns durable publication; A integrates.
3. **No universal status field exists.** Status belongs to a typed subject and named state machine. Claim epistemic status, Memory lifecycle, Evidence availability, ForgetOperation phase, compiler work state, Context state, protocol ACK, authorization decision, Storage outcome, and governance decision remain separate.
4. **Recorded, Applied, Committed, Visible, Published, and Acknowledged are not synonyms.** Their ordering is operation- and authority-specific. A transport ACK cannot be promoted to Applied; an authorization decision cannot be promoted to Storage publication.
5. **Domain time and operational time remain distinct.** Occurred At, Observed At, Recorded At, Valid Time, Transaction Time, Created At, Updated At, Superseded At, Expired At, Forgotten At, Deleted At, and Purged At answer different questions. Unknown or approximate time must not be normalized into false precision.
6. **Source, Evidence, and Provenance remain distinct.** A Source is an origin; Evidence is addressable material or observation used to support/refute/qualify a proposition; Provenance records derivation lineage. A mutable URL alone is not durable Evidence, and derivation metadata does not prove correctness.
7. **Forget is not physical purge.** D owns canonical suppression/lifecycle execution; I owns policy, inventory, exceptions, and global completion criteria; Storage/backup operators provide physical-erasure evidence. Audit metadata retention is governed separately.
8. **Version namespaces cannot be collapsed.** MemoryVersion, ContextVersion, F Working Set, E compiler input bundle, D commit cursor, I PermissionEpoch, C sequence, Storage SerializationRevision, and transaction identifiers are not interchangeable.
9. **Candidate evidence is not approval.** Local validators, deterministic callback doubles, delegated reviews, candidate manifests, and architecture synthesis have bounded evidential scope. They do not prove production authentication, durable replay, global acceptance, or physical erasure.

## 4. Conflict reference map

The following identifiers refer to the frozen conflict register at the baseline commit. Their dispositions are not changed by this matrix.

| Conflict id | Subject | Matrix interpretation |
|---|---|---|
| `B-CONFLICT-001` | Fact / Claim conceptual identity | The root overview and governance sources remain inconsistent; the preferred B Option A is still ADR-BLOCKED and not approved. |
| `B-CONFLICT-002` | Applied authority and evidence | G owns Applied; C final-submit evidence, H transport/ACK, I authorization, D fencing, and Storage persistence are separate requirements. |
| `B-CONFLICT-003` | Authorization commit versus Storage publication | I `COMMIT_WON` does not establish Storage `Published`; Storage visibility and receipt readback are required. |
| `B-CONFLICT-004` | Canonical suppression versus global Forget | D suppression does not establish I global completion or Storage/backup physical purge. |
| `B-CONFLICT-005` | Typed identity and scope hierarchy | Nominal reference distinctions do not establish the complete scope taxonomy, registry ownership, or I governance approval. |
| `B-CONFLICT-006` | Claim identity across MemoryVersions | Stable Claim identity and immutable revision semantics remain candidate and dependent on B governance and D persistence decisions. |
| `B-CONFLICT-007` | Domain time versus transaction time | Domain temporal dimensions, D commit cursor, Storage transaction time, and fuzzy-time representation remain incompletely bound. |
| `B-CONFLICT-008` | Session and Conversation identity | RuntimeSessionRef, Session ScopeRef, Conversation, Agent, and Adapter/Runtime Instance remain distinct; exact mappings are incomplete. |
| `B-CONFLICT-009` | Provenance lineage and retention | Derivation-edge identity, graph-cycle policy, compaction, and post-Forget metadata retention remain open. |
| `B-CONFLICT-010` | MemorySource entity versus association | A typed association/value object is a candidate default; a universal canonical Source entity is not established. |
| `B-CONFLICT-011` | ContextVersion, Working Set and compiler input | G ContextVersion, F Working Set, E compiler input, and MemoryVersion are distinct; exact ContextEntry/ChangeSet mapping remains open. |
| `B-CONFLICT-012` | Runtime implementation and conformance authority | The implementation repository, accountable Engineering Owner, and testing authority require governance designation. |
| `B-CONFLICT-013` | Authenticated ingress and replay | C origin signing, H wire verification, I trust registration, and Storage durable ingress/replay require a complete exact-version boundary. |
| `B-CONFLICT-014` | Physical serialization anchor | B's nominal type boundary review does not prove Storage physical implementation, L4 completion, or joint acceptance. |
| `B-CONFLICT-015` | Applied predicate versus Adapter ACK | ACK may be necessary but is insufficient; G's complete Applied predicate remains authoritative, and A's clarification is required. |
| `B-CONFLICT-016` | Bilingual semantic parity | Semantic parity across the affected English/Chinese documents and exact-version validation remain required. |
| `B-CONFLICT-017` | Storage manifest consistency | MITIGATED only for the recorded manifest-consistency correction; not global architecture acceptance, joint Storage acceptance, L4 completion, or production authorization. |

## 5. Status and coverage

This matrix covers **9 owners**: B, D, E, F, G, H, I, Storage, and A.

The conflict identifiers referenced by the nine owner blocks are:

`B-CONFLICT-001`, `B-CONFLICT-002`, `B-CONFLICT-003`, `B-CONFLICT-004`, `B-CONFLICT-005`, `B-CONFLICT-006`, `B-CONFLICT-007`, `B-CONFLICT-008`, `B-CONFLICT-009`, `B-CONFLICT-010`, `B-CONFLICT-011`, `B-CONFLICT-012`, `B-CONFLICT-013`, `B-CONFLICT-014`, `B-CONFLICT-015`, `B-CONFLICT-016`, and `B-CONFLICT-017`.

The frozen register contains 17 conflict entries. The matrix introduces no new conflict identifier and changes no existing disposition. In particular, `B-CONFLICT-017` remains MITIGATED only at manifest-consistency level; the other 16 entries remain PENDING.

The matrix is informative, Draft, Unverified, and Candidate. It does not pass B2/B3, freeze a schema or cross-owner contract, approve the Fact/Claim ADR, establish production readiness, or authorize changes to any other owner's normative artifact.
