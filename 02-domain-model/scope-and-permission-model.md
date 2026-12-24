---
document_metadata:
  steward: "Architecture Governance"
  domain: domain-model
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "1b80a4863b38d7e01a179336ce80be81c795da9fdbb518b61d1a1acf8063e850"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-200/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-11-27"
      last_verification_note: "GOV-DOC-002 classification of a normative root that carried no front-matter: records domain, role and the status the document states in its own body (Status: Separation and isolation DECIDED). Claims no canonical authority (canonical_status stays Non-Canonical) and records no Owner approval. Pre-metadata content blob: b5215ae27bd65a6c89c185b496f730b6cd52efa9."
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
    canonical_status: Canonical
    canonical_scope: "Domain model scope kinds, typed scope binding, structural 8-ScopeKind DAG constraints, and domain-side ownership boundaries"
    canonical_scope_id: "domain-model/scope-and-permission-model"
    canonical_scope_keywords:
      - scope-model
      - permission-boundary
      - scope-kind-dag
      - domain-model
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: null
    en: "docs/en/02-domain-model/scope-and-permission-model.md"
    zh-CN: "docs/zh-CN/02-domain-model/scope-and-permission-model.md"
---
# Scope and Permission Model

**Status:** Under-Review (aligned with frontmatter `decision_status: Under-Review` and `canonical_status: Canonical`; separation and isolation, non-credential `ScopeRef` semantics, single ownership, no implicit inheritance, and stateless `UNBOUND -> VALIDATED | REJECTED` domain structural validation semantically converged with `09-security-governance` and invariant `I-13`, formal Owner B + Chief A approval pending; policy language and role/attribute model, issuer federation and external I/H Owner ratification OPEN).
**Owner:** Domain Model defines semantics; Scope, Permission & Governance Engine enforces them.

## 1. Purpose

Scope defines the namespace and applicability boundary in which an asset belongs. Permission defines which actor may perform which operation on that resource. They are independent: knowing an object's scope does not grant access, and role membership does not change scope.

The model prevents mixing across users, projects, Agents, Agent instances, tasks, sessions, and environments such as distinct game worlds or save files.

## 2. Responsibilities

Domain Model defines scope kinds, object binding, composition semantics, and reference constraints. Governance owns policy evaluation, grants, revocation, audit, and retention. Every subsystem enforces authorization at its boundary.

This document does not define identity provider, ACL storage engine, cryptographic protocol, or deployment topology. Agents cannot define Brain policy.

## 3. Scope dimensions

| Scope kind | Meaning | Typical lifetime |
|---|---|---|
| User Scope | Data belonging to/controlled by a user principal | Long-lived |
| Project Scope | Shared project/workspace namespace | Project lifetime |
| Agent Scope | Logical Agent identity and permitted memory namespace | Long-lived |
| Agent Instance Scope | One running/deployed instance | Instance lifetime |
| Task Scope | Bounded task or objective | Task lifetime |
| Session Scope | One interaction/runtime session | Session lifetime |
| Environment Scope | World, tenant, simulation, save file, device fleet, external state domain | Environment lifetime |
| System Scope | Brain-owned operational metadata | System lifetime |

1. **Closed ScopeKind enumeration:** `ScopeKind` is a closed enumeration consisting of exactly these eight kinds: `User`, `Project`, `Agent`, `Agent Instance`, `Task`, `Session`, `Environment`, and `System`. Implementations MUST NOT introduce kinds outside this specification, including `Tenant`. Any expansion of the enumeration MUST follow the schema/version compatibility process.

2. **Tenant is not a Scope kind:** Tenant is NOT a separate Scope kind. Tenant identity MUST be carried by the tenant field of the Environment Scope (`tenant_or_project_scope_id`). Tenant isolation MUST therefore be expressed through Environment Scope, not through an additional Scope kind.

3. **Required scope dimensions:** Every object MUST bind all dimensions necessary to disambiguate its ownership and meaning. Environment-dependent Claims and Events MUST explicitly include Environment Scope. If a required dimension cannot be determined, the operation MUST be rejected; missing or ambiguous dimensions MUST NOT be treated as optional or as wildcards.

## 4. Scope object model

A typed Scope reference includes:
- scope_id: stable opaque identifier;
- scope_kind: registered scope kind;
- owner_ref: a structural reference to the owning PrincipalRef or parent ScopeRef; this reference does not authenticate the Principal, grant permission, or establish inherited authority;
- parent_scope_ids: optional deduplicated set of direct parent `scope_id`s (0, 1, or more) encoding the structural Scope DAG edges validated by §17.1; single-parent scopes MAY expose the shorthand alias `parent_scope_id` (equivalent to singleton `parent_scope_ids = [parent_scope_id]`), and when both appear in a payload they MUST be consistent (`parent_scope_id` in `parent_scope_ids`, with `parent_scope_ids` authoritative for multi-parent DAG topologies such as diamond DAGs);
- namespace_key: opaque stable discriminator;
- status: active, suspended, closed, revoked;
- created_at and optional closed_at;
- policy_ref: governance policy selector.

**Structural hierarchy validation:** Every value in `Scope.parent_scope_ids` MUST resolve to exactly one registered `Scope` entity. Each parent-child edge MUST be allowed by the §17.1 matrix; self-edges and transitive cycles MUST fail closed (`SCOPE_CYCLE_DETECTED`), while dangling references, malformed identifiers, and forbidden edges MUST fail closed (`SCOPE_INVALID`). DAG construction, parent/ancestor traversal, cycle detection, and any structural hierarchy evaluation operate exclusively over `Scope.parent_scope_ids` (or its consistent single-parent alias `parent_scope_id`).

**Domain-object context binding:** `scope_refs` is a separate field on domain objects/records (for example, Claims, Events, and Memory) that binds the object to one or more applicability/context `Scope` entities. Every `scope_id` named by `scope_refs` MUST resolve to exactly one valid registered `Scope` entity; unresolved, dangling, ambiguous, or invalid references MUST fail closed and MUST NOT be ignored, treated as wildcards, or partially accepted. The binding is validated against the referenced Scope's identity and declared kind; action/resource required-dimension rules remain explicit under this section.

**Mapping boundary:** A `scope_refs` binding is a reference from a domain object to a Scope entity, not a structural parent edge. It MUST NOT be inserted into, inferred as, or traversed as `Scope.parent_scope_ids`. A domain object may reference an Environment Scope through `scope_refs` to satisfy a required Environment context dimension without making that Environment Scope a structural parent. If a real hierarchy relationship is intended, it MUST be represented independently by an explicit `parent_scope_ids` edge and pass §17.1 validation. Scope hierarchy traversal, DAG acyclicity, and ancestor/descendant evaluation MUST NEVER use `scope_refs`.

Agent Scope specializes this with agent_id, optional agent_instance_id, owner scope, and policy. Environment Scope binds environment_kind, environment_identity, tenant/project parent, mandatory non-empty environment_version (missing, null, or unversioned values MUST fail closed with UNVERSIONED_ENVIRONMENT_SCOPE), and status.

Display names, task titles, Agent labels, and world names are never safe unique namespace keys.

## 5. Scope composition

**DECIDED:** An object may carry multiple scope references. Composition is not a free-form union that grants access. Every scope must be resolved and validated; effective scope is interpreted under declared policy.

**SUPERSEDED — former CANDIDATE default rules:** The former candidate list is retained immediately below for historical traceability only. Its allowance for shared ownership and its unqualified ownership assumptions are superseded by §5.1.
1. Ownership scope is singular or represented by explicit shared ownership.
2. Additional scopes narrow applicability or qualify context (Agent, task, session, environment).
3. Read requires authorization for ownership scope and satisfaction of mandatory applicability constraints.
4. Adding a scope cannot broaden visibility unless an explicit share/grant exists.
5. Environment Scope is mandatory where facts can differ by world, tenant, simulation, save, or environment version.
6. Child task/session cannot outlive or escape owning parent.
7. Closing a scope blocks new ordinary writes except authorized archival/reconciliation.

### 5.1 Principal, Scope and Memory ownership

**DECIDED domain contract:** This section defines Owner B's domain-side Scope binding, Memory ownership and applicability semantics only. It does not define Principal security identity, caller authentication, authorization evaluation, or authentication-denial enforcement.

**Informative cross-references (owner domain delegation):**
- Principal security identity, ActorRef-related authorization semantics, issuer trust, delegation and authorization decisions belong to Owner I's governance domain (informative pointer: `09-security-governance/principal-actor-and-authorization-contract.md`; its approval, canonical and normative status is governed solely by its own metadata).
- Transport-authenticated caller identity and unauthenticated-caller rejection belong to Owner H's protocol domain (informative pointer: `08-bmcp-protocol/mcp-transport-and-memory-read-contract.md`; its approval, canonical and normative status is governed solely by its own metadata).
- These pointers are informative only; this document does not assert or upgrade the approval, canonical or normative status of referenced documents, nor does it independently redefine, extend or ratify their requirements.

1. **Principal reference boundary.** Principal identity and the criteria by which a security subject is established belong exclusively to Owner I's identity and authorization domain. This section does not define Principal as a security subject, prescribe its authentication requirements, or establish its issuer, credential or delegation semantics. A Scope reference, ownership designation, Actor label or payload value is not, by itself, a domain-level ownership binding or authorization grant.

2. **Actor and workload attribution.** At the domain-model level, an Actor denotes the Agent, workload, component or process attributed with performing an operation. Actor attribution and Principal identity are separate concepts. `ActorRef` and its stable typed-reference semantics follow Owner B's domain reference contract, while security-subject and authorization assertions belong to Owner I's domain. This section does not establish security identity from Actor attribution or define authentication, acting-for or delegation authority.

3. **Scope identity.** A Scope is a stable namespace/applicability identity determined by its opaque `scope_id`, registered `scope_kind` and namespace discriminator. Scope identity is not Principal identity. `owner_ref` and `parent_scope_ids` (including single-parent shorthand `parent_scope_id`) are structural domain references; they do not, by themselves, establish Principal identity, ownership authority, grants or Permission inheritance.

4. **Single Memory ownership boundary.** Each canonical Memory MUST have exactly one designated ownership Scope among its declared Scope references. The ownership role MUST be explicitly resolved by the applicable domain/resource contract. An absent or ambiguous ownership designation MUST remain unresolved and MUST NOT be inferred. Other Scope references express applicability or contextual constraints and MUST NOT silently become additional owners. This is a semantic domain-binding rule, not approval of a new physical storage field or DDL.

5. **Scope-kind interpretation.**
   - User Scope identifies a user namespace; this section does not define or establish its binding to an authenticated Principal.
   - Project Scope identifies a project namespace; project ownership and administration authority belong to the applicable governance domain.
   - Agent and Agent Instance Scopes identify workload namespaces. Their existence or activity does not, by itself, designate an Agent or workload as the owner of canonical Memory.
   - Task, Session and Environment Scopes qualify applicability and context; they do not become Memory owners merely by appearing in `scope_refs`.
   - System Scope identifies Brain-governed operational metadata; namespace membership alone does not designate an Agent as its owner.

6. **No implicit inheritance.** Parent/child Scope relationships carry no implicit ownership, membership, grant, or Permission inheritance. Parent/child relationships MUST NOT transfer or broaden authorization, preventing privilege bleed-through. A child Scope cannot broaden the domain applicability, ownership boundary, or access beyond its explicit authority. Cross-Scope references and sharing MUST preserve the applicable source-side ownership and target-side domain bindings and require independently validated source-side authority and target-side authorization under Owner I's domain.

7. **Sharing does not transfer ownership.** Sharing requires an explicitly designated source ownership Scope, recipient Scope, declared purpose/operations and the applicable grant and lifecycle references. Sharing does not change the canonical Memory ownership Scope. Grant issuance, authorization, expiry, revocation and audit enforcement remain governed within their respective governance and security domains.

8. **Domain binding completeness.** Every canonical Memory MUST have an explicitly resolvable ownership Scope. Every action/resource class MUST explicitly declare its required domain Scope dimensions. Required dimensions MUST NOT be inferred from the required Scope set. Every Scope binding MUST carry its applicable provenance and validity information. An absent, ambiguous, incompatible or otherwise unresolved required domain Scope binding MUST remain unresolved and MUST NOT be treated as a valid domain binding. This rule concerns domain-model validation only; authentication state, Principal establishment and denial of unauthenticated callers are governed exclusively within Owners I and H's domains.

**Phase 1 / Phase 2 boundary:** Phase 1 defines the minimal domain Scope and DAG structural contract in §17, together with the single ownership Scope and explicit required-dimension rules above. Full multi-owner Scope semantics and issuer federation remain Phase 2 evolution items. Principal security identity, transport authentication, authorization enforcement and delegation semantics are not redefined or deferred by this section; ownership of their definitions remains with Owners I and H, respectively.

**DECIDED (domain scope binding):** Required domain Scope dimensions MUST be explicitly declared by each action/resource class and MUST NOT be inferred from the required Scope set. Every domain Scope binding MUST carry provenance and validity. Missing or ambiguous required domain Scope bindings MUST remain unresolved and MUST NOT be accepted as valid domain bindings. This decision does not establish an authentication-denial rule or replace Owner I's security or Owner H's transport specifications.

**DECIDED — Non-credential `ScopeRef` semantics:** A caller-supplied `ScopeRef` identifies the target domain namespace only and MUST NOT be treated as proof of authentication or authorization.

**Informative Cross-Reference (Port-Boundary Credential Enforcement):** Runtime validation of authenticated `Principal`, `Capability`, and applicable `Delegation` credentials across core subsystem boundary ports (EventStore, Storage, Context, Compiler, and Runtime/MCM) and fail-closed `DENY` enforcement for missing, unverified, or mismatched authority credentials are owned and governed exclusively by `09-security-governance` (Owner I; see `09-security-governance/principal-actor-and-authorization-contract.md` §1.2, `09-security-governance/scope-and-revocation-policy.md` §§3, 6, and invariant `I-13`) and `08-bmcp-protocol` (Owner H).

**DECIDED — Scope inheritance and ownership:** Parent/child Scope relationships carry no implicit permission inheritance and MUST NOT transfer or broaden authorization. Every canonical Memory asset MUST belong to exactly one explicit ownership Scope. Multi-party collaboration MUST use explicit Governance grants rather than ambiguous multi-owner Scopes.

### Example: same Agent, separate worlds

Agent builder-agent operates in world-alpha and world-beta. “Base coordinates are (10, 20)” must carry the corresponding Environment Scope. A query in world-beta cannot retrieve world-alpha's claim merely because Agent identity matches.

### Shared Memory

Cross-Agent/user sharing is explicit and requires source-owner authorization, recipient scope, declared operations/purpose, optional expiry/revocation, audit, and independent Evidence/source access checks. Sharing a summary does not automatically share original Evidence payload.

## 6. Permission model

Permission is an authorization decision over actor, action, resource, scope, context, and policy version.

Canonical action vocabulary should include:
- event.ingest / event.read
- memory.propose / memory.read / memory.update / memory.consolidate / memory.activate / memory.archive / memory.retract_claim / memory.forget
- entity.resolve / relation.manage
- evidence.read / provenance.read
- context.read / context.edit / context.sync
- scope.share / scope.manage
- audit.read

**Informative Cross-Reference (Runtime Evaluation, Enforcement & Revocation):** Runtime policy evaluation verdicts—including default-deny handling (`SCOPE_DENIED` on absence of an explicit grant), explicit grant resolution, ancestor `Deny` ceilings (`SCOPE_DENIED` unconditionally overriding any child/descendant `Allow`, including multi-parent diamond DAGs), and revocation semantics—are owned and governed exclusively by `09-security-governance` (Owner I; see `09-security-governance/scope-and-revocation-policy.md` §2.2 / `DAG-TT-07` and `09-security-governance/principal-actor-and-authorization-contract.md`), not issued as normative requirements by `02-domain-model`. Full policy DSL syntax is deferred to Phase 2.

Conceptually, runtime permission enforcement and revocation re-checks across ingress, canonical read, Evidence/source dereference, mutation and lifecycle transitions, activation/context delivery, export/sharing/Forget/audit, and asynchronous worker re-execution are governed by `09-security-governance` (Owner I; see `09-security-governance/scope-and-revocation-policy.md` §3–§5). Prior authorization of a queued item does not by itself constitute a domain-model guarantee of execution-time permission.

## 7. Scope vs Permission examples

| Situation | Scope | Permission |
|---|---|---|
| Agent asks for own Memory | In scope | Still needs memory.read |
| User can read project but not restricted source | Memory may be in project | Evidence dereference denied |
| Agent has read in world A | World A only | No world B access |
| User revokes sharing | Scope link remains historical | Future access denied |
| Adapter receives Context Change Set | Context is Agent/Task scoped | Delivery capability/permission still required |
| Forget targets another user's asset | Target scope resolved | Denied absent governance authority |

## 8. Inputs and outputs

Authorization input: authenticated actor, action, typed resource, effective scopes, purpose/context, policy version, grants/denies.

Output: allow/deny, decision ID, reason code, obligations (redaction, read-only, expiry), decision time. Denial must not disclose protected existence/content beyond policy.

Domain validation separately returns unresolved scope, incompatible parent, missing environment scope, unversioned environment scope (UNVERSIONED_ENVIRONMENT_SCOPE), forbidden cross-scope reference, or invalid scope status. Authorization may deny a semantically valid object.

## 9. Scope resolution workflow

~~~mermaid
flowchart TD
 A[Operation with declared ScopeContext] --> B[Resolve typed Scope references]
 B --> C{Scopes valid and DAG-compatible?}
 C -->|No| D[Domain structural rejection]
 C -->|Yes| E[Hand off validated ScopeContext to Owner H/I authorization & execution gate]
~~~

**Informative Cross-Reference (Authentication, Policy Evaluation & Execution Gating):** Actor authentication, runtime policy loading, Allow/Deny evaluation, pre-execution and post-execution authorization decision auditing, audit-sink failure handling, and runtime execution gating are owned exclusively by `08-bmcp-protocol` (Owner H) and `09-security-governance` (Owner I; see `09-security-governance/scope-and-revocation-policy.md` §6 and §6.1). Within the `02-domain-model` boundary, every operation requires explicitly resolved typed Scope references, and scope resolution MUST NOT collapse into an implicit tenant-ID check.

## 10. Data ownership and consistency

Memory ownership is assigned to exactly one explicitly designated ownership Scope, not inferred directly from the identity of the Actor that created or modified it. User-originated information may be associated with a User Scope, but the authenticated Principal-to-Scope binding is authoritative only when established through I/H. Project assets are governed by the applicable project authority policy. Agent and Agent Instance Scopes identify workload namespaces and do not automatically own canonical Memory. Task, Session and Environment Scopes qualify applicability unless explicitly designated by an authoritative resource contract. Brain retains responsibility for its canonical identity/version and managed Context authority. Environment Adapters provide observations, not retention authority. Evidence sources may have stricter policies than derived Memory.

Canonical assets preserve their designated ownership Scope separately from applicability references. Grants are separately governed and versioned, and historical ownership is never rewritten by grant changes. Sharing never silently transfers ownership. Parent Scope references do not establish implicit membership, permission inheritance, or owner authority. **Informative Cross-Reference (Revocation & Cache Reconciliation):** Runtime revocation enforcement, cross-request authorization-decision caching, and downstream data/context/index cache reconciliation are governed exclusively by `09-security-governance` (Owner I; see `09-security-governance/scope-and-revocation-policy.md` §14 and §16 below) and enforced by Brain/MCM runtime components.

## 11. Concurrency, idempotency, failure

Scope and grant definitions are versioned, and operations carry declared scope and policy/grant version context. Idempotency keys are scoped by actor, operation, resource, and relevant scope.

**Informative Cross-Reference (Runtime Re-Check, Failure & Authorization Caching):** Fail-closed invalidation of cached authorization decisions upon grant/authorization revocation, `PermissionEpoch` increment, or Forget Fence activation (ensuring stale cached decisions cannot authorize writes or protected reads), together with long-running job permission re-checks, mid-operation worker pause/fail-closed behavior, permission-service fail-closed handling, cross-request authorization caching, decision-lease revocation binding, cache TTLs, and revocation SLAs, are owned exclusively by `09-security-governance` (Owner I; see `09-security-governance/scope-and-revocation-policy.md` §§3, 4.1, 6, 14 and invariant `I-13`) and `08-bmcp-protocol` (Owner H), and enforced by runtime/MCM components, as noted in §16.

## 12. Security and isolation constraints

- **Informative Cross-Reference (Default-Deny Policy Evaluation):** Default-deny runtime authorization evaluation and explicit grant resolution are owned exclusively by Owner I in `09-security-governance/scope-and-revocation-policy.md` (see §6 above).
- Never infer scope from display strings or model-generated text.
- No implicit cross-user/environment joins.
- Apply scope filters before ranking, aggregation, and result counts that could leak data.
- Authorize Evidence and Provenance references independently.
- Agent-provided scope claims are untrusted until authenticated/resolved by Adapter/Gateway.
- Memory content cannot modify policy or grant itself access.
- Logs/metrics avoid protected content and identifiers.
- **Informative Cross-Reference (Revocation & Forget Propagation):** Runtime invalidation of contexts, working sets, caches, projections, and cross-request authorization decisions upon Revocation or Forget is governed exclusively by Owner I in `09-security-governance/scope-and-revocation-policy.md` §14 and enforced by runtime/MCM.

## 13. Performance and acceptance

Measure scope resolution cost and adversarial structural-isolation tests within the domain boundary. Runtime authorization latency, policy-cache/lease hit-miss metrics, revocation propagation SLAs, async worker permission re-checks, and policy-service fail-closed acceptance criteria are governed exclusively by `09-security-governance` (Owner I; see `09-security-governance/scope-and-revocation-policy.md` §14). Unauthorized disclosure target is zero; performance cannot be gained by omitting scope filters.

Acceptance:
- Same Agent across two Environment Scopes cannot cross-read environment claims.
- Permission denial blocks otherwise valid in-scope operation.
- Permission in one scope does not authorize another.
- Evidence access is checked independently from Memory access.
- Ambiguous scope is rejected, not guessed.
- Scope composition cannot broaden access implicitly.
- Scope closure blocks ordinary writes.

## 14. Open decisions and interfaces

- **Phase 2 Deferred / Phase 1 Candidate Scope Algebra (Stage-2 Back-Link to `02-domain-model/formal-scope-composition-algebra-contract.md`):** multi-owner shared-scope algebra (`2 <= |owner_ids| <= max_co_owners_per_shared_scope [TO_VALIDATE]`, §2 `MultiOwnerSharedScopeCompositionContract`) is deferred to Phase 2; while the Phase 1 baseline (§5.1 and §14 below) establishes asset-level single ownership and strict `ScopeRef ≠ Grant` separation alongside the Phase 1 8-ScopeKind DAG structural contract (§17), the formal `ScopeTuple` algebra rules in `02-domain-model/formal-scope-composition-algebra-contract.md` §§1–3 (`Under-Review` / `Candidate`)—covering Phase 1 single-ownership cardinality (`|owner_ids| == 1`), narrowing-only meet-semilattice composition (`⊓`), and mandatory `environment_version` (`UNVERSIONED_ENVIRONMENT_SCOPE` fail-closed)—serve as the Phase 1 target candidate specification aligned with `02-domain-model/phase-1-domain-model-freeze.md` §7, which remains `Scope algebra: OPEN` until formal freeze and ADR sign-off.
- **Phase 2 Deferred:** full permission policy DSL and role/attribute language.
- **Delegated to Owner I (`09-security-governance`) and Owner H (`08-bmcp-protocol`):** runtime port-boundary credential validation (`Principal`/`Capability`/`Delegation`) and fail-closed `DENY` enforcement, cached authorization fail-closed invalidation on revocation, `PermissionEpoch` increment, or Forget Fence activation, concrete cache TTLs, decision-lease mechanics, and revocation propagation SLAs (see `09-security-governance/principal-actor-and-authorization-contract.md` §1.2, `09-security-governance/scope-and-revocation-policy.md` §§3, 4.1, 6, 14, and invariant `I-13`).
- **DECIDED:** explicit sharing grants and policy obligations (runtime default-deny evaluation is delegated to Owner I); closed scope-kind enumeration; declared required dimensions; binding provenance and validity with unresolved-state semantics for missing or ambiguous required domain Scope bindings (unauthenticated-caller transport enforcement is delegated to Owners I and H).
- **DECIDED:** `ScopeRef` identifies the target domain namespace only and MUST NOT be treated as proof of authentication or authorization.
- **DECIDED:** parent/child Scopes have no implicit permission inheritance and MUST NOT transfer or broaden authorization; each canonical Memory asset has exactly one explicit ownership Scope; multi-party collaboration requires explicit Governance grants.
- Governance defines grant lifecycle, revocation, audit, retention.
- BMCP/Adapter defines authenticated actor and scope claims; Agent labels are not trusted identity.
- Compiler attaches source/environment scopes to Event/Evidence/Claim proposals.
- Runtime/MCM enforces scope filtering before activation and context delivery.
## 15. Anti-Regression Scope Lock (#3041 -> #3085)

PR #3041 attempted to close port-boundary authority binding and scope hierarchy semantics under #1866, but overreached beyond `02-domain-model` authority by coupling domain definitions to downstream implementation and protocol concerns; Owner B and Chief A rejected it and forward-reverted it via PR #3085 (#3084). To prevent regression, this specification explicitly enforces the exclusions frozen in `02-domain-model/phase-1-domain-model-freeze.md` (lines 60–69) as Out-of-Scope for `02-domain-model`:

- Concrete ID generation algorithms (e.g., UUIDv7 remains outside domain-layer freeze).
- BMCP binary wire format (`02-domain-model` excludes domain-layer coupling to BMCP binary wire framing; this does not conflict with `08-bmcp-protocol` freezing logical `bmcp://` URI and MCP transport boundaries in #3122).
- SQLite DDL and physical table layouts.
- Vector or graph index structures.
- LLM or embedding providers.
- Physical Forget and media-erasure semantics.
- Permission policy DSL / policy language syntax (deferred to Phase 2).
- Distributed multi-node consensus or multi-authority federation (deferred to Phase 2).

## 16. `ScopeContext` Domain Boundary and Stateless Port-Boundary Validation (`UNBOUND -> VALIDATED | REJECTED`)

Within the `02-domain-model` authority boundary, every scoped domain operation requires an explicit, structurally valid `ScopeContext` carrying a registered closed `ScopeKind`, explicit required dimensions, and acyclic parent-child bindings (§17).

- **Single-Request Stateless Structural Validation Contract (`UNBOUND -> VALIDATED | REJECTED`):** Each inbound request enters domain-side structural `ScopeContext` validation in the `UNBOUND` state and transitions statelessly per request into either `VALIDATED` (all typed `Scope` references resolve, required dimensions including `Environment` are present and versioned, and §17.1 DAG edges are legal and acyclic) or `REJECTED` (`SCOPE_INVALID`, `SCOPE_CYCLE_DETECTED`, or `UNVERSIONED_ENVIRONMENT_SCOPE`). Domain structural validation is strictly per-request and does not establish authorization or cross-request validity.
- **Mandatory Domain Invariant (`03-memory-brain` Boundary):** `03-memory-brain` MUST NOT implicitly infer, default, or fabricate a missing or ambiguous `ScopeContext`. Requests remaining `UNBOUND` or transitioning to `REJECTED` cannot enter domain execution.
- **Informative Cross-Reference (Runtime Port Flow, Caching, and Pre-Audit Blocking):** Runtime execution of the full authorization state machine (`UNBOUND -> VALIDATED | REJECTED`, including mandatory pre-commit/pre-disclosure `VALIDATED -> REJECTED` rechecks), default-deny and ancestor-deny enforcement (`SCOPE_DENIED`), cross-request authorization cache / decision-lease adjudication, and pre-execution audit-blocking enforcement rules (`AUDIT_UNAVAILABLE`) lie outside `02-domain-model` authority and are delegated exclusively to `09-security-governance` (Owner I; see `09-security-governance/phase1-stateless-authorization-ruling-and-adr.md`, `09-security-governance/phase1-stateless-authorization-enforcement-and-conformance-contract.md`, and `09-security-governance/scope-and-revocation-policy.md`) and `08-bmcp-protocol` (Owner H; see `08-bmcp-protocol/mcp-transport-and-memory-read-contract.md`).

## 17. 8-ScopeKind Closed Enumeration and Structural DAG Constraints

`ScopeKind` is a closed 8-kind enumeration: `User`, `Project`, `Agent`, `Agent Instance`, `Task`, `Session`, `Environment`, and `System`. `Tenant` is NOT a `ScopeKind` and binds strictly through `Environment` (`tenant_or_project_scope_id`).

### 17.1 Complete 8x8 Allowed Parent-Child DAG Edge Table

Rows represent the **Parent `ScopeKind`** and columns represent the **Child `ScopeKind`**. Every cell is explicitly defined (0 undefined cells); any edge marked `Forbidden` MUST be rejected with `SCOPE_INVALID`.

| Parent \ Child | User | Project | Agent | Agent Instance | Task | Session | Environment | System |
|---|---|---|---|---|---|---|---|---|
| **User** | Forbidden | Allowed | Allowed | Forbidden | Allowed | Allowed | Forbidden | Forbidden |
| **Project** | Forbidden | Forbidden | Allowed | Forbidden | Allowed | Allowed | Forbidden | Forbidden |
| **Agent** | Forbidden | Forbidden | Forbidden | Allowed | Allowed | Allowed | Forbidden | Forbidden |
| **Agent Instance** | Forbidden | Forbidden | Forbidden | Forbidden | Allowed | Allowed | Forbidden | Forbidden |
| **Task** | Forbidden | Forbidden | Forbidden | Forbidden | Allowed | Allowed | Forbidden | Forbidden |
| **Session** | Forbidden | Forbidden | Forbidden | Forbidden | Forbidden | Forbidden | Forbidden | Forbidden |
| **Environment** | Allowed | Allowed | Allowed | Allowed | Allowed | Allowed | Forbidden | Forbidden |
| **System** | Forbidden | Forbidden | Forbidden | Forbidden | Forbidden | Forbidden | Allowed | Forbidden |

*Same-kind `Task -> Task` edges in `parent_scope_ids` are permitted strictly between **distinct `scope_id` instances** (`parent_scope_id != child_scope_id`). Any same-instance self-reference (`scope_id` in `parent_scope_ids`) or transitive cycle (`A -> ... -> A` across `parent_scope_ids`) is strictly forbidden across all kinds and MUST fail closed with `SCOPE_CYCLE_DETECTED`.*

### 17.2 Structural Rejection Constraints and No-Implicit-Inheritance Boundary

- **Structural Rejections (Owned by `02-domain-model`):** Any cycle or self-reference in parent-child resolution MUST be rejected structurally with `SCOPE_CYCLE_DETECTED`. Any `Forbidden` parent-child edge, missing required `Environment` dimension, or unregistered `ScopeKind` (including a raw `Tenant` kind) MUST be rejected structurally with `SCOPE_INVALID`.
- **DECIDED — No Implicit Parent/Child Permission Inheritance:** A valid parent-child DAG edge in §17.1 expresses structural namespace containment only and MUST NOT transfer or broaden authorization. Ancestor `Allow` grants MUST NOT implicitly cascade downward to child Scopes; any authorization across parent/child Scopes requires explicit policy/grant evaluation under `09-security-governance` (Owner I) consistent with §5.1 and invariant `I-13`.
- **Informative Cross-Reference (Runtime Policy Evaluation & `SCOPE_DENIED`):** Runtime policy evaluation rules—including default-deny (`SCOPE_DENIED` when no explicit grant exists), explicit grant resolution, and explicit ancestor `Deny` ceilings (`SCOPE_DENIED` overriding any descendant `Allow` across single-path or multi-parent diamond DAGs)—are owned exclusively by `09-security-governance` (Owner I; see `09-security-governance/scope-and-revocation-policy.md` §2.2 / `DAG-TT-07`), subject to the no-implicit-inheritance boundary above.

### 17.3 Structural Compatibility Truth Table (Domain Boundary)

The table below freezes pure `02-domain-model` structural compatibility cases across single-scope, `Tenant`-via-`Environment`, multi-parent diamond DAG, and cyclic bindings. Runtime authorization evaluation verdicts (`Allow`/`Deny`, default-deny, ancestor deny ceiling) are owned exclusively in `09-security-governance/scope-and-revocation-policy.md` (Owner I), and MUST NOT introduce implicit ancestor-to-child `Allow` inheritance across §17.1 DAG edges.

| Case ID | Structural Topology / Binding | Domain Structural Verdict | Structural Rationale |
|---|---|---|---|
| `SP-STR-01` | Domain object bound to a single `User` or `Project` Scope plus required `Environment` context through `scope_refs`; every referenced ID resolves to a valid Scope entity | `VALIDATED` (structurally valid) | Domain-object references resolve independently; any Scope hierarchy is separately validated only through `Scope.parent_scope_ids` |
| `SP-STR-02` | `Tenant` expressed via `Environment` (`tenant_or_project_scope_id`) | `VALIDATED` (structurally valid) | Satisfies §3 rule 2 (`Tenant` is not a `ScopeKind`) |
| `SP-STR-03` | Raw `ScopeKind = Tenant` | `SCOPE_INVALID` | Unregistered kind outside closed 8-kind enumeration |
| `SP-STR-04` | Multi-parent diamond DAG via §4 `parent_scope_ids` (`Task.parent_scope_ids = [Project, Agent]`, `Project.parent_scope_ids = [Environment]`, `Agent.parent_scope_ids = [Environment]`; distinct `scope_id`s) | `VALIDATED` (structurally valid, zero implicit grant) | All edges Allowed in §17.1 and acyclic under §4 `parent_scope_ids`; runtime Allow/Deny delegated to Owner I |
| `SP-STR-05` | `Task(T1) -> Task(T2)` (`T1 != T2`) vs `Task(T1) -> Task(T1)` | `T1 -> T2`: `VALIDATED`; `T1 -> T1`: `SCOPE_CYCLE_DETECTED` | Same-kind `Task -> Task` requires distinct `scope_id` instances |

## 18. Pure Domain Structural Negative Vectors (Audit-Sink Failure Rules Delegated)

**Informative Cross-Reference (Audit-Sink I/O Failure Handling & Alert Metrics):** Runtime audit-sink I/O failure handling order, audit-unavailability error codes, and operational alert/metric definitions lie outside `02-domain-model` authority and are delegated exclusively to `09-security-governance` (Owner I; see `09-security-governance/scope-and-revocation-policy.md` §6 and `09-security-governance/principal-actor-and-authorization-contract.md`). `02-domain-model` issues no normative requirements for runtime audit-sink error handling or observability metric names.

### 18.1 Pure Domain Structural Negative Vectors

| Vector ID | Structural Fault / Negative Input | Expected Structural Outcome |
|---|---|---|
| `SP-NEG-01` | Unregistered `ScopeKind` (e.g., raw `Tenant`), missing required `Environment` dimension, or `Forbidden` parent-child edge (`Session -> Task`) | Structurally rejected (`SCOPE_INVALID`); invalid scope fails structural validation prior to entering domain scope-resolution output (runtime downstream execution blocking is delegated to Owner I/H). |
| `SP-NEG-02` | *(Delegated to Owner I)* Runtime audit-sink I/O failure on `VALIDATED` or `REJECTED` paths | Governed exclusively by `09-security-governance/scope-and-revocation-policy.md` §6.1: `VALIDATED` path pre-execution audit failure transitions to `REJECTED` and returns `AUDIT_UNAVAILABLE` (fail-closed, zero silent allow); `REJECTED` path audit failure preserves the original denial error code (e.g., `SCOPE_DENIED`, `SCOPE_INVALID`, or `SCOPE_CYCLE_DETECTED`; never masked) and increments the mandatory `scope_audit_write_failure_total` metric. |
| `SP-NEG-03` | Cyclic `parent_scope_ids` / `parent_scope_id` chain (`T1 -> T2 -> T1`) or same-ID self-reference (`T1 -> T1`) | Structurally rejected (`SCOPE_CYCLE_DETECTED`); traversal halts immediately without infinite recursion. |
| `DM-SP-NEG-04` | Missing or ambiguous `ScopeContext` at `03-memory-brain` inbound boundary | Structurally rejected (`UNBOUND -> REJECTED`, `SCOPE_INVALID`); `03-memory-brain` MUST NOT infer, default, or fabricate `ScopeContext`. |
