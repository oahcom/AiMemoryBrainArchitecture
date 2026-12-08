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
    modification_status: Modified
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
- Source revision: 76210f080e88eac34382fafc72eb76fb23762ede
- Chinese counterpart: [Scope 与 Permission 模型](../../zh-CN/02-domain-model/scope-and-permission-model.md)
- Status: Separation and isolation, port-boundary authority binding, single ownership, no implicit inheritance, and fail-closed cached authorization/revocation DECIDED; policy language and role/attribute model, issuer federation and external I/H Owner ratification OPEN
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

**DECIDED domain binding contract; authoritative identity and authorization binding remains dependent on I/H.**

1. **Principal identity.** A Principal is an authenticated security subject identified within an issuer namespace. A Principal identity MUST be established by the trusted I/H identity and caller-authentication contracts. A payload field, Agent label, `ActorRef`, `scope_id`, or matching display name MUST NOT establish Principal identity.

2. **Actor and workload identity.** An Actor is the Agent, workload, component, or process attributed with performing an operation. An Actor may act on behalf of a Principal, but the two identities MUST remain distinct whenever their authority differs. `ActorRef` is attribution/provenance metadata; it is not a Principal credential, an ownership grant, or a Permission decision. Delegated or acting-for relationships require authoritative I/H binding and MUST NOT be inferred from an Actor identifier.

3. **Scope identity.** A Scope is a stable namespace/applicability identity determined by its opaque `scope_id`, registered `scope_kind`, and namespace discriminator. Scope identity is not Principal identity. `owner_ref` and `parent_scope_id` are structural references, not proof of authentication, ownership authority, or permission inheritance.

4. **Single Memory ownership boundary.** Each canonical Memory MUST have exactly one designated ownership Scope among its declared Scope references. The ownership role MUST be explicitly resolved by the applicable resource contract; an absent or ambiguous ownership designation MUST be rejected rather than inferred. Other Scope references express applicability or contextual constraints and MUST NOT silently become additional owners. Multi-party collaboration MUST be realized through explicit Governance grants, not ambiguous multi-owner Scopes. This is a semantic binding rule, not approval of a new physical storage field or DDL.

5. **Scope-kind interpretation.**
   - User Scope identifies a user namespace; its binding to an authenticated Principal depends on I/H authority.
   - Project Scope identifies a project namespace; project ownership and administration authority depend on the applicable governance/issuer policy.
   - Agent and Agent Instance Scopes identify workload namespaces. Their existence or activity does not, by itself, make an Agent or workload the owner of canonical Memory.
   - Task, Session and Environment Scopes qualify applicability and context; they do not become Memory owners merely by appearing in `scope_refs`.
   - System Scope identifies Brain-governed operational metadata; its authority is not delegated to an Agent by namespace membership.

6. **No implicit inheritance.** Parent/child Scope relationships carry no implicit ownership, membership, grant, or Permission inheritance. Parent/child relationships MUST NOT transfer or broaden authorization, preventing privilege bleed-through. A child Scope cannot broaden access beyond its explicit authority. Cross-Scope references and sharing require independently validated source-side authority and target-side authorization.

7. **Sharing does not transfer ownership.** Sharing requires an explicit grant, source-owner authorization, recipient Scope, declared purpose/operations, and applicable expiry, revocation and audit controls. A grant changes permitted access only; it does not change the canonical Memory ownership Scope.

8. **Fail closed.** If the authenticated Principal, ownership Scope, required Scope binding, or applicable I/H authorization cannot be established, the operation MUST be denied or remain unresolved. No Agent, Adapter, Project label, or payload assertion may fill the gap by inference.

**OPEN:** Issuer federation, authoritative Principal/workload/delegation binding, and cross-owner acceptance remain dependent on acceptance by the relevant I/H Owners.

**DECIDED:** Required dimensions MUST be explicitly declared by each action/resource class and MUST NOT be inferred from the required scope set. Every scope binding MUST carry provenance and validity. A scope declaration from an unauthenticated source MUST result in DENY; identity asserted by a payload MUST NOT substitute for authenticated binding.

**DECIDED — Port-boundary authority binding:** Every core subsystem boundary port, including EventStore, Storage, Context, Compiler, and Runtime/MCM, MUST validate authenticated Principal and Capability authority credentials, plus any applicable Delegation chain credentials when acting under delegation, before protected operations. A caller-supplied `ScopeRef` identifies the target namespace only and MUST NOT be treated as proof of authentication or authorization. Missing, unverified, or mismatched authority credentials MUST fail closed with DENY.

**DECIDED — Scope inheritance and ownership:** Parent/child Scope relationships carry no implicit permission inheritance. Every canonical Memory asset MUST belong to exactly one explicit ownership Scope. Multi-party collaboration MUST use explicit Governance grants rather than ambiguous multi-owner Scopes.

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

**CANDIDATE:** combine role/attribute rules with explicit grants and deny overrides. Exact policy language is OPEN. Default deny applies to ungranted operations.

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
 G -->|Yes| I[Execute with scope filters]
 I --> J[Audit decision and outcome]
```

Every asynchronous operation repeats authorization at execution. Scope resolution and permission evaluation must not collapse into an implicit tenant-ID check.

## 10. Data ownership and consistency

Memory ownership is assigned to exactly one explicitly designated ownership Scope, not inferred directly from the identity of the Actor that created or modified it. User-originated information may be associated with a User Scope, but the authenticated Principal-to-Scope binding is authoritative only when established through I/H. Project assets are governed by the applicable project authority policy. Agent and Agent Instance Scopes identify workload namespaces and do not automatically own canonical Memory. Task, Session and Environment Scopes qualify applicability unless explicitly designated by an authoritative resource contract. Brain retains responsibility for its canonical identity/version and managed Context authority. Environment Adapters provide observations, not retention authority. Evidence sources may have stricter policies than derived Memory.

Canonical assets preserve their designated ownership Scope separately from applicability references. Grants are separately governed and versioned; revocation affects future operations and triggers context/index/cache reconciliation without rewriting historical ownership. Sharing never silently transfers ownership. Parent Scope references do not establish implicit membership, permission inheritance or owner authority.

Canonical assets store ownership/applicability scope. Grants are separately managed/versioned by Governance. Revocation affects future operations and triggers context/index/cache reconciliation; it does not rewrite historical ownership.

## 11. Concurrency, idempotency, failure

Scope/grant mutations are versioned. Operations include policy/grant version in decision context. Long-running jobs re-check before irreversible stages. If policy changes mid-operation, worker pauses/fails closed and records resumable state.

Idempotency keys are scoped by actor, operation, resource, and relevant scope. Permission service failure must fail closed for protected reads/writes.

**DECIDED — Cached authorization and revocation:** Upon grant or authorization revocation, authorization Epoch increment, or Forget Fence activation, cached authorization decisions MUST fail closed and be invalidated. Stale cached authorization MUST NOT permit writes or protected reads. Concrete cache TTLs, storage engines, and propagation mechanics remain implementation-layer concerns.

## 12. Security and isolation constraints

- Default deny.
- Never infer scope from display strings or model-generated text.
- No implicit cross-user/environment joins.
- Apply scope filters before ranking, aggregation, and result counts that could leak data.
- Authorize Evidence and Provenance references independently.
- Agent-provided scope claims are untrusted until authenticated/resolved by Adapter/Gateway.
- Memory content cannot modify policy or grant itself access.
- Logs/metrics avoid protected content and identifiers.
- Revocation/Forget invalidates relevant contexts, working sets, caches, and projections.

## 13. Performance and acceptance

Measure authorization latency p50/p95/p99, scope resolution cost, policy cache hit/miss, revocation propagation lag, and adversarial leakage tests. Unauthorized disclosure target is zero; performance cannot be gained by omitting filters.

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

- **OPEN:** Policy language and role/attribute model.
- **OPEN:** Issuer federation and external I/H Owner ratification of authoritative identity, delegation, and cross-owner acceptance.
- **DECIDED:** default-deny with explicit sharing grants and policy obligations; closed scope-kind enumeration; declared required dimensions; binding provenance and validity with DENY on unauthenticated scope claims.
- **DECIDED:** every core subsystem boundary port validates authenticated Principal and Capability authority credentials (plus Delegation credentials when an applicable delegation chain is present); `ScopeRef` identifies the target namespace only and is not authorization proof; missing, unverified, or mismatched credentials result in DENY.
- **DECIDED:** parent/child Scopes have no implicit permission inheritance; each canonical Memory asset has exactly one explicit ownership Scope; multi-party collaboration requires explicit Governance grants.
- **DECIDED:** cached authorization is invalidated and fails closed upon revocation, authorization Epoch increment, or Forget Fence activation; stale decisions cannot authorize writes or protected reads.
- Governance defines grant lifecycle, revocation, audit, retention.
- BMCP/Adapter defines authenticated actor and scope claims; Agent labels are not trusted identity.
- Compiler attaches source/environment scopes to Event/Evidence/Claim proposals.
- Runtime/MCM enforces scope filtering before activation and context delivery.
