---
document_metadata:
  domain: domain-model
  role: design-specification
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-200/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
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
- Source revision: e3724e0c0308ed9d8489fc686f67a31176af3cac
- Chinese counterpart: [Scope 与 Permission 模型](../../zh-CN/02-domain-model/scope-and-permission-model.md)
- Status: Separation and isolation DECIDED; policy language and inheritance edge cases OPEN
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

The resolved request binding is `ScopeBinding = (tenant, user, project, agent, agent_instance, task, session, environment)`. It is a set of strongly typed bindings with provenance and validity, not an arbitrary list of strings or a positional wire schema. Each action/resource class declares its required dimensions.

| Dimension | Meaning | Binding source | Missing or ambiguous determination |
|---|---|---|---|
| tenant | Security and administrative boundary | Authenticated tenant membership | DENY/INDETERMINATE |
| user | Data subject / user-owned partition | Authenticated subject or explicit grant | DENY/INDETERMINATE |
| project | Project namespace | Registered project membership | DENY/INDETERMINATE |
| agent | Logical Agent namespace | Registered Agent Principal | DENY/INDETERMINATE |
| agent_instance | Concrete Agent runtime identity | Authenticated workload/instance credential | DENY/INDETERMINATE |
| task | Task isolation | Brain-issued or authenticated Agent task binding | DENY/INDETERMINATE |
| session | Session isolation | Authenticated, expiring session binding | DENY/INDETERMINATE |
| environment | World/save/simulation/tenant environment | Authoritative Environment registry or authenticated environment adapter | DENY/INDETERMINATE |

A missing required dimension is never a wildcard or default allow. Environment must be bound for environment-dependent Memory, Event, action, and query operations; a free-text environment label alone is insufficient.

Not every object needs every dimension. It must bind all dimensions necessary to disambiguate ownership and meaning. Environment-specific claims/events explicitly include Environment Scope.

## 4. Scope object model

A typed Scope reference includes:
- scope_id: stable opaque identifier;
- scope_kind: registered scope kind;
- owner_ref: principal or parent scope;
- parent_scope_id: optional parent;
- namespace_key: opaque stable discriminator;
- status: active, suspended, closed, revoked;
- created_at and optional closed_at;
- policy_ref: governance policy selector.

Agent Scope specializes this with agent_id, optional agent_instance_id, owner scope, and policy. Environment Scope binds environment_kind, environment_identity, tenant/project parent, optional environment version, and status.

Display names, task titles, Agent labels, and world names are never safe unique namespace keys.

## 5. Scope composition

**DECIDED:** An object may carry multiple scope references. Composition is not a free-form union that grants access. Every scope must be resolved and validated; effective scope is interpreted under declared policy.

**CANDIDATE default rules:**
1. Ownership scope is singular or represented by explicit shared ownership.
2. Additional scopes qualify applicability and context (Agent, task, session, environment); they do not automatically narrow authorization or establish inheritance.
3. Read requires authorization for ownership scope and satisfaction of mandatory applicability constraints explicitly declared by policy.
4. Adding a scope cannot broaden visibility or create a scope union that grants access; sharing requires a separately authorized explicit grant.
5. Environment Scope is mandatory where facts can differ by world, tenant, simulation, save, or environment version.
6. Child task/session lifecycle constraints do not establish access inheritance. A child scope is not automatically visible to its parent, siblings, or descendants.
7. Closing a scope blocks new ordinary writes except authorized archival/reconciliation.

### Ownership Scope and Applicability Scope

Ownership Scope identifies the security/domain namespace that owns an object and controls its administrative custody. Applicability Scope describes contexts in which an object may be relevant or valid. Neither grants access. Sharing is a separately authorized grant; it does not rewrite ownership or union scopes. Inheritance requires an explicit policy rule and a tested direction. Applicability does not imply that a Principal in that scope may dereference the object.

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

Every decision must be evaluated against authenticated identity and issuer trust, resolved required ScopeBinding dimensions, delegation, purpose, audience, time, revocation, lifecycle, and Forget fence. Missing or conflicting identity, untrusted issuer, invalid credentials, missing required dimensions, or unavailable/indeterminate authorization facts must fail closed. Recheck permission epoch and Forget fence at the operation's commit or disclosure linearization point.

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

Authorization input is a structured request containing authenticated_principal_ref, actor_ref, optional producer_identity_ref, action, resource_ref/resource_class, ownership_scope_ref, applicability_scope_refs, requested_purpose, audience, optional environment_scope_ref, optional delegation_chain_ref, optional expected_permission_epoch, optional forget_fence_ref, and request_id/correlation_id.

The authenticated Principal is a stable opaque security subject established by an authenticated issuer. Its identifier is namespaced by issuer and tenant/security domain; display names, email strings, model names, user-supplied IDs, and payload claims are descriptive only. Principal IDs are not reused after retirement. Issuer trust must be active for the relevant tenant, audience, credential type, and time. Unknown issuer/key, invalid signature, wrong audience, invalid time, or revoked credential fails closed.

The response contains decision_id, effect (ALLOW/DENY/INDETERMINATE), policy_version, permission_epoch, subject_ref, actor_ref, action, resource_ref, scope_binding_fingerprint, audience, obligations, issued_at, expires_at, and reason_code.

A decision is bound to the exact action, resource, ScopeBinding tuple, audience, and epoch. It is not transferable to another resource, purpose, scope, or recipient. Cache keys must include all bound dimensions; cache entries expire no later than the decision, credential, delegation, or policy validity. Missing or indeterminate mandatory facts cannot produce ALLOW.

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

User owns user-originated information under applicable policy. Project owner/admin governs shared project assets. Agent supplies telemetry and may have scoped access but does not own Brain semantics. Brain owns canonical identity, version history, lifecycle metadata, and managed Context authority. Environment Adapter supplies observations but not retention policy. Evidence source may have stricter policy than derived Memory.

Canonical assets store ownership/applicability scope. Grants are separately managed/versioned by Governance. Revocation affects future operations and triggers context/index/cache reconciliation; it does not rewrite historical ownership.

## 11. Concurrency, idempotency, failure

Scope/grant mutations are versioned. Operations include policy/grant version in decision context. Long-running jobs re-check before irreversible stages. If policy changes mid-operation, worker pauses/fails closed and records resumable state.

Idempotency keys are scoped by actor, operation, resource, and relevant scope. Permission service failure must fail closed for protected reads/writes. An unavailable or indeterminate policy response, uncheckable/stale epoch, unavailable/expired/revoked/over-depth delegation, or unestablished owner/current lifecycle must deny or return disclosure-safe unavailable. A cached ALLOW cannot be used when its epoch cannot be checked or is stale. **OPEN:** bounded caching is permitted only subject to these mandatory binding and validity constraints and the required revocation guarantees.

## 12. Security and isolation constraints

- Default deny.
- Never infer scope from display strings or model-generated text.
- No implicit cross-user/environment joins.
- Apply scope filters before ranking, aggregation, and result counts that could leak data.
- Authorize Evidence and Provenance references independently; do not dereference without independently established target authorization.
- Agent-provided scope claims are untrusted until authenticated/resolved by Adapter/Gateway.
- Memory content cannot modify policy or grant itself access.
- Logs/metrics avoid protected content and identifiers.
- Revocation/Forget invalidates relevant contexts, working sets, caches, and projections.
- Unknown issuer/key, invalid signature, wrong audience, expired/not-yet-valid/revoked credential, missing or ambiguous required scope dimension, and invalid delegation chain fail closed.
- Policy unavailability, indeterminate decisions, stale/uncheckable epochs, and uncertain owner or resource lifecycle deny protected operations or return disclosure-safe unavailable.
- A previous ALLOW is not a perpetual capability; decisions are non-transferable, short-lived, and revocable.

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
- A missing or ambiguous required ScopeBinding dimension is DENY/INDETERMINATE, never a wildcard or default allow.
- An environment-dependent Memory/Event/action/query without authenticated or authoritative Environment binding is rejected; a free-text label is insufficient.
- A decision cannot be reused for another resource, purpose, scope, audience, recipient, or epoch; cache keys include every bound dimension and TTL respects every applicable validity limit.
- Unknown/untrusted issuer, invalid or revoked/expired credential, unavailable/indeterminate policy, stale/uncheckable epoch, invalid delegation, or unestablished owner/lifecycle denies protected operations.

## 14. Open decisions and interfaces

- **OPEN:** Formal scope algebra for parent/child and multi-owner scopes.
- **OPEN:** Policy language and role/attribute model.
- **OPEN:** Cached authorization semantics and revocation SLA.
- **CANDIDATE:** Default-deny with explicit sharing grants and policy obligations.
- Governance defines grant lifecycle, revocation, audit, retention.
- BMCP/Adapter defines authenticated actor and scope claims; Agent labels are not trusted identity.
- Compiler attaches source/environment scopes to Event/Evidence/Claim proposals.
- Runtime/MCM enforces scope filtering before activation and context delivery.
