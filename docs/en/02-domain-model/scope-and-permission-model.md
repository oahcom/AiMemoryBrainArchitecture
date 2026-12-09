---
document_metadata:
  steward: "Architecture Governance"
  domain: domain-model
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "493f72a9315e3cd605e3f849f039750b85f2fcd8e1fe6a836541671ff50da390"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-200/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-11-27"
      last_verification_note: "GOV-DOC-002 classification of a mirror that carried no front-matter: records domain, role, status and the canonical source path only (basis, the document's own statement: Status: Separation and isolation DECIDED). Claims no canonical authority and does not verify semantic parity with the source. Pre-metadata content blob: 4ae2b40d11aba5db1ce7009ebe8198f75bfc9741."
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
    source: "02-domain-model/scope-and-permission-model.md"
    en: null
    zh-CN: "docs/zh-CN/02-domain-model/scope-and-permission-model.md"
---
# Scope and Permission Model

- Document ID: DOMAIN-SCOPE-PERMISSION-001
- Version: 1.0
- Source: [Normative source specification](../../../02-domain-model/scope-and-permission-model.md)
- Source revision: 4d3d8d9fded101e4458e859a8280a1e5ab12bef5
- Chinese counterpart: [Scope 与 Permission 模型](../../zh-CN/02-domain-model/scope-and-permission-model.md)
- Owner: Domain Model defines semantics; Scope, Permission & Governance Engine enforces them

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
- parent_scope_id: optional parent;
- namespace_key: opaque stable discriminator;
- status: active, suspended, closed, revoked;
- created_at and optional closed_at;
- policy_ref: governance policy selector.

Agent Scope specializes this with agent_id, optional agent_instance_id, owner scope, and policy. Environment Scope binds environment_kind, environment_identity, tenant/project parent, optional environment version, and status.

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

3. **Scope identity.** A Scope is a stable namespace/applicability identity determined by its opaque `scope_id`, registered `scope_kind` and namespace discriminator. Scope identity is not Principal identity. `owner_ref` and `parent_scope_id` are structural domain references; they do not, by themselves, establish Principal identity, ownership authority, grants or Permission inheritance.

4. **Single Memory ownership boundary.** Each canonical Memory MUST have exactly one designated ownership Scope among its declared Scope references. The ownership role MUST be explicitly resolved by the applicable domain/resource contract. An absent or ambiguous ownership designation MUST remain unresolved and MUST NOT be inferred. Other Scope references express applicability or contextual constraints and MUST NOT silently become additional owners. This is a semantic domain-binding rule, not approval of a new physical storage field or DDL.

5. **Scope-kind interpretation.**
   - User Scope identifies a user namespace; this section does not define or establish its binding to an authenticated Principal.
   - Project Scope identifies a project namespace; project ownership and administration authority belong to the applicable governance domain.
   - Agent and Agent Instance Scopes identify workload namespaces. Their existence or activity does not, by itself, designate an Agent or workload as the owner of canonical Memory.
   - Task, Session and Environment Scopes qualify applicability and context; they do not become Memory owners merely by appearing in `scope_refs`.
   - System Scope identifies Brain-governed operational metadata; namespace membership alone does not designate an Agent as its owner.

6. **No implicit inheritance.** Parent/child Scope references do not automatically transfer ownership, membership, grants or Permission. A child Scope cannot broaden the domain applicability or ownership boundary established by its parent. Cross-Scope references and sharing MUST preserve the applicable source-side ownership and target-side domain bindings. Authorization of such operations is governed within Owner I's domain.

7. **Sharing does not transfer ownership.** Sharing requires an explicitly designated source ownership Scope, recipient Scope, declared purpose/operations and the applicable grant and lifecycle references. Sharing does not change the canonical Memory ownership Scope. Grant issuance, authorization, expiry, revocation and audit enforcement remain governed within their respective governance and security domains.

8. **Domain binding completeness.** Every canonical Memory MUST have an explicitly resolvable ownership Scope. Every action/resource class MUST explicitly declare its required domain Scope dimensions. Required dimensions MUST NOT be inferred from the required Scope set. Every Scope binding MUST carry its applicable provenance and validity information. An absent, ambiguous, incompatible or otherwise unresolved required domain Scope binding MUST remain unresolved and MUST NOT be treated as a valid domain binding. This rule concerns domain-model validation only; authentication state, Principal establishment and denial of unauthenticated callers are governed exclusively within Owners I and H's domains.

**Phase 1 / Phase 2 boundary:** Phase 1 defines the minimal domain Scope and DAG inheritance contract in §17, together with the single ownership Scope and explicit required-dimension rules above. Full multi-owner Scope semantics and issuer federation remain Phase 2 evolution items. Principal security identity, transport authentication, authorization enforcement and delegation semantics are not redefined or deferred by this section; ownership of their definitions remains with Owners I and H, respectively.

**DECIDED (domain scope binding):** Required domain Scope dimensions MUST be explicitly declared by each action/resource class and MUST NOT be inferred from the required Scope set. Every domain Scope binding MUST carry provenance and validity. Missing or ambiguous required domain Scope bindings MUST remain unresolved and MUST NOT be accepted as valid domain bindings. This decision does not establish an authentication-denial rule or replace Owner I's security or Owner H's transport specifications.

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

**Phase 1 Rule:** Combine explicit grants with ancestor deny ceilings (§17.2); default deny (`SCOPE_DENIED`) applies to ungranted operations. Full policy DSL syntax is deferred to Phase 2.

Check permission:
1. At ingress before accepting scoped data.
2. At canonical read before returning content.
3. At each Evidence/source dereference.
4. Before mutation and lifecycle transitions.
5. Before activation/context delivery.
6. During export, sharing, Forget, and audit.
7. On async worker execution, re-checking current authorization.

Prior authorization of a queued item does not guarantee permission when it executes.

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

Domain validation separately returns unresolved scope, incompatible parent, missing environment scope, forbidden cross-scope reference, or invalid scope status. Authorization may deny a semantically valid object.

## 9. Scope resolution workflow

```mermaid
flowchart TD
 A[Ingress, read, mutation] --> B[Authenticate actor]
 B --> C[Resolve typed Scope references]
 C --> D{Scopes valid and compatible?}
 D -->|No| E[Reject scope error]
 D -->|Yes| F[Load current Permission policy]
 F --> G{Action allowed?}
 G -->|No| H[Reject without protected disclosure]
 G -->|Yes| I[Pre-execution authorization decision audit MUST succeed]
 I -->|Audit write failed| H2[Reject AUDIT_UNAVAILABLE; zero downstream execution]
 I -->|Audit write succeeded| J[Enter VALIDATED; execute with scope filters]
 J --> K[Post-execution outcome audit]
```

The pre-execution authorization decision audit MUST be durably written before the request enters `VALIDATED` or any downstream execution begins. If that audit write fails, the request MUST fail closed as `AUDIT_UNAVAILABLE`; no protected operation, scope-filtered execution, or downstream side effect may occur. Only after the audit succeeds may the request enter `VALIDATED` and execute with scope filters. A separate post-execution outcome audit records the result. Every asynchronous operation repeats authorization at execution. Scope resolution and permission evaluation must not collapse into an implicit tenant-ID check.

## 10. Data ownership and consistency

Memory ownership is assigned to exactly one explicitly designated ownership Scope, not inferred directly from the identity of the Actor that created or modified it. User-originated information may be associated with a User Scope, but the authenticated Principal-to-Scope binding is authoritative only when established through I/H. Project assets are governed by the applicable project authority policy. Agent and Agent Instance Scopes identify workload namespaces and do not automatically own canonical Memory. Task, Session and Environment Scopes qualify applicability unless explicitly designated by an authoritative resource contract. Brain retains responsibility for its canonical identity/version and managed Context authority. Environment Adapters provide observations, not retention authority. Evidence sources may have stricter policies than derived Memory.

Canonical assets preserve their designated ownership Scope separately from applicability references. Grants are separately governed and versioned; revocation affects future operations and triggers reconciliation of non-authorization data/context/index caches without rewriting historical ownership. These caches MUST NOT be interpreted as permitting cross-request authorization-decision caching in Phase 1. Sharing never silently transfers ownership. Parent Scope references do not establish implicit membership, permission inheritance or owner authority.

## 11. Concurrency, idempotency, failure

Scope/grant mutations are versioned. Operations include policy/grant version in decision context. Long-running jobs re-check before irreversible stages. If policy changes mid-operation, worker pauses/fails closed and records resumable state.

Idempotency keys are scoped by actor, operation, resource, and relevant scope. Permission service failure MUST fail closed for protected reads/writes. **Phase 1 Cache Rule:** Phase 1 MUST NOT enable any cross-request authorization cache, with or without explicit revocation binding. All authorization-cache semantics, including explicit revocation binding and revocation SLAs, are deferred uniformly to Phase 2; no implicit caching, fallback, or silent downgrade is permitted (§16).

## 12. Security and isolation constraints

- Default deny.
- Never infer scope from display strings or model-generated text.
- No implicit cross-user/environment joins.
- Apply scope filters before ranking, aggregation, and result counts that could leak data.
- Authorize Evidence and Provenance references independently.
- Agent-provided scope claims are untrusted until authenticated/resolved by Adapter/Gateway.
- Memory content cannot modify policy or grant itself access.
- Logs/metrics avoid protected content and identifiers.
- Revocation/Forget invalidates relevant contexts, working sets, non-authorization data/context/index caches, and projections. These caches MUST NOT be interpreted as permitting cross-request authorization-decision caching in Phase 1.

## 13. Performance and acceptance

Measure authorization latency p50/p95/p99, scope resolution cost, and adversarial leakage tests in Phase 1. Policy Cache hit/miss and revocation propagation lag metrics apply only to Phase 2 and later; Phase 1 has no cross-request authorization-decision cache and establishes neither an authorization-cache hit-rate target nor a revocation-propagation SLA contract. Unauthorized disclosure target is zero; performance cannot be gained by omitting filters.

Acceptance:
- Same Agent across two Environment Scopes cannot cross-read environment claims.
- Permission denial blocks otherwise valid in-scope operation.
- Permission in one scope does not authorize another.
- Evidence access is checked independently from Memory access.
- Revoked grants block future reads and trigger context reconciliation.
- Async workers re-check permission.
- Ambiguous scope is rejected, not guessed.
- Scope composition cannot broaden access implicitly.
- Scope closure blocks ordinary writes.
- Policy service failure follows fail-closed behavior.

## 14. Open decisions and interfaces

- **Phase 2 Deferred:** multi-owner scope algebra beyond the Phase 1 8-ScopeKind DAG minimum inheritance contract (§17).
- **Phase 2 Deferred:** full permission policy DSL and role/attribute language.
- **Phase 2 Deferred:** bounded cached authorization semantics and revocation SLA.
- **DECIDED:** default-deny with explicit sharing grants and policy obligations; closed scope-kind enumeration; declared required dimensions; binding provenance and validity with unresolved-state semantics for missing or ambiguous required domain Scope bindings (unauthenticated-caller rejection is delegated to Owners I and H).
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

## 16. Single-Request Stateless Port Validation

Every inbound port request MUST pass a single-request, strictly stateless 3-state validation machine before entering `03-memory-brain` or any downstream domain component:

`UNBOUND -> VALIDATED | REJECTED`

| State | Entry Condition | Permitted Transition | Mandatory Invariant |
|---|---|---|---|
| `UNBOUND` | Inbound request arrives at port boundary before scope resolution | `VALIDATED` or `REJECTED` | No domain mutation or memory read may execute while `UNBOUND`. |
| `VALIDATED` | Authenticated Principal, valid closed `ScopeKind` binding, acyclic DAG path, explicit Allow with zero ancestor Deny, and mandatory audit write succeeded | Terminal for request validation (proceeds to execution) | Strictly stateless per request; any cross-request authorization cache MUST NOT be enabled in Phase 1, regardless of explicit revocation binding. |
| `REJECTED` | Missing/ambiguous `ScopeContext`, unknown `ScopeKind`, invalid edge, cycle, missing grant, ancestor Deny, or `VALIDATED`-path audit write failure | Terminal (request aborted fail-closed) | `03-memory-brain` MUST NOT infer, default, or fabricate missing `ScopeContext`. |

## 17. 8-ScopeKind DAG Minimum Inheritance Axioms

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

*Same-kind `Task -> Task` edges are permitted strictly between **distinct `scope_id` instances** (`parent_scope_id != child_scope_id`). Any same-instance self-reference (`scope_id == parent_scope_id`) or transitive cycle (`A -> ... -> A`) is strictly forbidden across all kinds and MUST fail closed with `SCOPE_CYCLE_DETECTED`.*

### 17.2 Minimum Inheritance Axioms and Structural Rejections

1. **Axiom 1 (Deny-by-Default):** Absence of an explicit Allow grant along any valid ancestor path MUST return `SCOPE_DENIED`.
2. **Axiom 2 (Explicit Deny Ceiling):** Any explicit Deny on any ancestor unconditionally overrides any Allow on a descendant or sibling path and MUST return `SCOPE_DENIED`.
3. **Axiom 3 (Multi-Parent Diamond):** In a multi-parent DAG diamond, access is permitted if and only if at least one valid ancestor path carries an explicit Allow AND zero ancestor paths carry an explicit Deny.
4. **Structural Rejections:** Any cycle in parent-child resolution MUST return `SCOPE_CYCLE_DETECTED`. Any `Forbidden` parent-child edge, missing required dimension, or unregistered `ScopeKind` (including a raw `Tenant` kind) MUST return `SCOPE_INVALID`.

### 17.3 Inheritance Evaluation Truth Table

| Case ID | Scenario | Ancestor / Structural Input | Expected Outcome | Error Code |
|---|---|---|---|---|
| `DAG-TT-01` | Single-scope with explicit Allow | Valid `User` scope, explicit Allow, 0 Denies | `VALIDATED` | None |
| `DAG-TT-02` | Single-scope without grant | Valid `User` scope, 0 Allows, 0 Denies | `REJECTED` | `SCOPE_DENIED` |
| `DAG-TT-03` | Tenant-via-Environment valid binding | `Environment(tenant_or_project_scope_id=T1) -> Project -> Task`, explicit Allow on `Project`, 0 Denies | `VALIDATED` | None |
| `DAG-TT-04` | Raw `Tenant` as `ScopeKind` | `scope_kind="Tenant"` supplied directly | `REJECTED` | `SCOPE_INVALID` |
| `DAG-TT-05` | Multi-parent diamond Allow-only | `Env -> Project(Allow) -> Task` and `Env -> Agent(NoGrant) -> Task`, 0 Denies | `VALIDATED` | None |
| `DAG-TT-06` | Multi-parent diamond Allow + Deny | `Env -> Project(Allow) -> Task` and `Env -> Agent(Deny) -> Task` | `REJECTED` | `SCOPE_DENIED` |
| `DAG-TT-07` | Ancestor Deny ceiling | `Environment(Deny) -> Project(Allow) -> Task(Allow)` | `REJECTED` | `SCOPE_DENIED` |
| `DAG-TT-08` | Cycle in parent chain | `Task(T1) -> Task(T2) -> Task(T1)` | `REJECTED` | `SCOPE_CYCLE_DETECTED` |
| `DAG-TT-09` | Same-ID self-reference | `Task(T1) -> Task(T1)` (`parent_scope_id == scope_id`) | `REJECTED` | `SCOPE_CYCLE_DETECTED` |

## 18. Static Phase 1 Audit-Failure Rule and Negative Fail-Closed Vectors

Phase 1 enforces a static audit-failure rule with zero policy-language dependency:

1. **`REJECTED` Path Audit Rule:** Deterministic rejection (`SCOPE_DENIED`, `SCOPE_INVALID`, or `SCOPE_CYCLE_DETECTED`) occurs strictly BEFORE audit write. If the subsequent audit write fails, the port MUST preserve and return the original rejection error code and MUST increment the mandatory `scope_audit_write_failure_total` alert/metric (never silently swallowed).
2. **`VALIDATED` Path Audit Rule:** Before returning `VALIDATED` to the caller/executor, the port MUST complete the mandatory audit write. If the audit write fails, the port MUST transition to `REJECTED` and fail closed with `AUDIT_UNAVAILABLE` (zero silent allow).

### 18.1 Negative Fail-Closed Test Vectors

| Vector ID | Fault / Negative Input | Expected Port State | Required Error Code & Observable Effect |
|---|---|---|---|
| `SP-NEG-01` | Unregistered `ScopeKind` (e.g., `Tenant`), missing required `Environment` dimension, or `Forbidden` edge (`Session -> Task`) | `REJECTED` | `SCOPE_INVALID`; zero downstream call to `03-memory-brain`. |
| `SP-NEG-02` | Valid scope with no grant, or diamond/ancestor explicit Deny | `REJECTED` | `SCOPE_DENIED`; zero protected existence/content disclosure. |
| `SP-NEG-03` | Cyclic `parent_scope_id` chain (`T1 -> T2 -> T1`) | `REJECTED` | `SCOPE_CYCLE_DETECTED`; traversal halts immediately without infinite recursion. |
| `SP-NEG-04` | Request passes scope/permission checks (`VALIDATED` path) but mandatory audit sink returns I/O error | `REJECTED` | `AUDIT_UNAVAILABLE`; fail-closed, zero silent allow, zero downstream execution. |
| `SP-NEG-05` | Request fails with `SCOPE_DENIED` (`REJECTED` path) and subsequent audit sink returns I/O error | `REJECTED` | Preserves original `SCOPE_DENIED` code (not masked) AND increments mandatory `scope_audit_write_failure_total` alert/metric. |
