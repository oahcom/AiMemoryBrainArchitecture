---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Approved
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "fd85f7de612398ecb5ce6813eba7037848402ee87e65fe4e745ea562a706780a"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Source branch session-i-security-governance-2026-11-16 @ 8abddf814467b271344a9814613a6b7ca6a446c6; original blob 03765efac4bb1153f303ce0030f9e277d602e81d"
        - "AID-2026-109 — bounded restoration provenance; no Owner approval asserted"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: null
      last_verification_note: "Original source body bytes are preserved after this metadata block. Restoration does not grant normative approval, cross-owner acceptance or implementation conformance."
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
    canonical_scope: "I authorization semantics for Principal, ActorRef, issuer and PermissionEpoch"
    canonical_scope_id: "security-governance/principal-actor-authorization"
    canonical_scope_keywords:
      - principal
      - actor-ref
      - authorization
      - permission-epoch
      - issuer
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    en: "docs/en/09-security-governance/principal-actor-and-authorization-contract.md"
    zh-CN: "docs/zh-CN/09-security-governance/principal-actor-and-authorization-contract.md"
---
# Principal, ActorRef and Authorization Contract

- Owner: Session I
- **DECIDED (Phase 1):** `ActorRef` and `ScopeRef` MUST use the strong types and reference semantics already merged in `crates/memory-domain` and `crates/memory-authorization` as the authoritative implementation baseline.
- **DECIDED (Phase 1):** `PermissionEpoch` MUST be validated monotonically. Epoch regression MUST be rejected.
- **DECIDED (Phase 1):** Authorization decisions MUST use the current valid epoch. Older epochs, expired authorization, and local caches MUST NOT override current authoritative authorization state.
- **CANDIDATE (Phase-2):** External identity federation, credential formats, key rotation, cross-domain trust, and deployment consistency SLAs remain Phase 2 evolution items and MUST NOT block Phase 1.
- Related: INT-P0-02, INT-P1-03, INT-P1-04, INT-X-03, INT-X-06.

## 1. Identity model

### 1.1 Principal

A Principal is a stable, opaque security subject established by an authenticated issuer. Candidate principal kinds:

- `human`: user or administrator;
- `agent`: logical Agent identity;
- `agent_instance`: a running or provisioned Agent instance;
- `service`: Brain subsystem or service workload;
- `adapter`: registered Adapter instance;
- `external_recipient`: an explicitly registered downstream processor/copy recipient.

A Principal identifier is namespaced by issuer and tenant/security domain. Display names, email strings, model names, user-supplied IDs and payload claims are descriptive only. Principal IDs are not reused after retirement.

### 1.2 ActorRef

ActorRef identifies the Principal that performed a particular operation and preserves the authority chain. It is a typed domain reference, not a bearer credential.

Logical shape (illustrative, not wire encoding):

```text
ActorRef {
  principal_ref: PrincipalRef
  issuer_ref: IssuerRef
  authentication_context_ref: AuthenticationContextRef
  producer_identity_ref?: ProducerIdentityRef
  delegation_chain_ref?: DelegationChainRef
  acting_for_ref?: PrincipalRef
  authenticated_at: Instant
  authn_strength: AuthenticationStrength
}
```

B owns the cross-domain typed-reference meaning and stable reference rules. I defines the security assertions that a valid ActorRef must represent. H binds the authenticated transport principal to the operation; E/D/F/G must not accept a caller-constructed ActorRef as proof of authentication.

### 1.3 ProducerIdentity

ProducerIdentity binds a source producer to:
- authenticated Principal and issuer;
- registered producer/application identity;
- instance or workload identity where applicable;
- credential/key identifier and validity;
- declared source kind and permitted event families;
- tenant/security domain;
- revocation status and credential epoch.

C's telemetry `producer_id` is a payload-level reference that must match or resolve to the authenticated ProducerIdentity. A mismatch is rejected and security-audited without trusting the payload's claimed identity. H owns transport extraction/binding mechanics; I owns policy and trust registry semantics.

### 1.4 Issuer and trust

An Issuer is accepted only if its trust configuration is active for the relevant tenant, audience, credential type and time. Issuer trust is not transitive by default. Key rotation supports overlap windows, explicit key IDs, revocation and audit. Unknown issuer, unknown key, invalid signature, wrong audience, expired/not-yet-valid credential or revoked credential fails closed.

## 2. Scope binding

A request carries a resolved scope tuple, not an arbitrary list of strings:

`ScopeBinding = (tenant, user, project, agent, agent_instance, task, session, environment)`

**DECIDED:** Required dimensions MUST be explicitly declared by each action/resource class. Required dimensions MUST NOT be inferred from the required scope set, target-construction parameters, or a scope list supplied by the caller. Any resource class declared as environment-dependent MUST include the `environment` dimension. A missing, undeclared, or ambiguous required-dimension declaration or binding MUST result in DENY/INDETERMINATE. Missing dimensions MUST NOT be treated as wildcards.

| Dimension | Meaning | Binding source |
|---|---|---|
| tenant | security and administrative boundary | authenticated tenant membership |
| user | data subject / user-owned partition | authenticated subject or explicit grant |
| project | project namespace | registered project membership |
| agent | logical Agent namespace | registered Agent Principal |
| agent_instance | concrete Agent runtime identity | authenticated workload/instance credential |
| task | task isolation | Brain-issued or authenticated Agent task binding |
| session | session isolation | authenticated session binding, expiring |
| environment | world/save/simulation/tenant environment | authoritative Environment registry / authenticated environment adapter |

**DECIDED:** The tuple is a set of strongly typed bindings carrying provenance and validity, not a positional wire schema. Every binding MUST record its authenticated source, which MUST be one of: authenticated tenant membership, authenticated subject, registered project membership, registered Agent Principal, workload credential, task issuance, session binding, or environment registry. A scope declaration from an unauthenticated source MUST result in DENY. Identity asserted by the payload is only a claim to be compared against authenticated identity and MUST NOT substitute for authentication. Validity MUST be determined from the authoritative registry's `active`, `suspended`, `closed`, or `revoked` state; inability to establish validity MUST result in DENY. The `tenant` dimension MUST derive its value from the tenant field of the Environment Scope. `ScopeKind` is a closed eight-kind enumeration and MUST NOT be extended with a `Tenant` kind.

### 2.1 Ownership Scope and applicability Scope

- **Ownership Scope** identifies the security/domain namespace that owns the object and controls administrative custody.
- **Applicability Scope** describes contexts in which an object may be relevant or valid (for example, a project or environment).
- Neither grants access.
- Sharing is a separately authorized grant; it does not rewrite ownership or union scopes.
- A child scope is not automatically visible to a parent, sibling or descendant. Inheritance requires an explicit policy rule and a tested direction.
- Applicability does not imply the object can be dereferenced by a Principal in that scope.

This preserves B's `ScopeRef` domain semantics and the governance invariant that Scope and Permission are distinct.

## 3. Delegation

A DelegationGrant is a signed, auditable, bounded grant from a grantor Principal to a delegate Principal. It includes:
- grant ID and issuer;
- grantor and delegate PrincipalRefs;
- allowed actions and resource classes;
- exact ownership Scope and permitted applicability scopes;
- audience/recipient;
- purpose constraints;
- not-before, expiry and maximum lifetime;
- parent delegation reference (if chained);
- grant version/epoch and revocation handle;
- obligations and approval evidence.

Rules:

1. Delegation is deny-by-default and explicitly opt-in.
2. A delegate may not exceed the intersection of grantor authority, delegated actions, scopes, audience, purpose and time.
3. Delegation depth is bounded; cycles are rejected.
4. A delegate cannot further delegate unless `delegate` is explicitly granted.
5. Revoking a grantor's underlying authority invalidates dependent delegations.
6. Expiry or uncertainty about chain validity blocks the operation.
7. Delegation never transfers ownership or data subject rights.
8. Human/admin break-glass is a separate, short-lived, reasoned and audited path; it is not implicit superuser access.

## 4. Authorization decision contract

A decision request contains:

```text
AuthorizationRequest {
  authenticated_principal_ref
  actor_ref
  producer_identity_ref?
  action
  resource_ref / resource_class
  ownership_scope_ref
  applicability_scope_refs[]
  requested_purpose
  audience
  environment_scope_ref?
  delegation_chain_ref?
  expected_permission_epoch?
  forget_fence_ref?
  request_id / correlation_id
}
```

The response is:

```text
PolicyDecision {
  decision_id
  effect: ALLOW | DENY | INDETERMINATE
  policy_version
  permission_epoch
  subject_ref
  actor_ref
  action
  resource_ref
  scope_binding_fingerprint
  audience
  obligations[]
  issued_at
  expires_at
  reason_code
}
```

The response is bound to the exact action, resource, scope tuple, audience and epoch. It is not transferable to another resource, purpose, scope or recipient. Decision cache entries must use all bound dimensions and expire no later than the decision, credential, delegation or policy validity.

### 4.1 Decision evaluation order

1. Verify transport/session authentication and issuer trust.
2. Resolve authenticated Principal and registered ProducerIdentity.
3. Compare payload actor/producer claims to authenticated binding.
4. Resolve ownership and applicability ScopeRefs from authoritative registries.
5. Validate required tenant/user/project/Agent/task/session/environment dimensions.
6. Validate delegation chain, purpose, audience, time and revocation.
7. Check resource lifecycle, retention, legal hold and Forget fence.
8. Evaluate action/resource policy and obligations.
9. Return ALLOW only when all mandatory facts are established.
10. Recheck epoch/fence at the operation's commit or disclosure linearization point.

### 4.2 Fail-closed rules

- Missing or conflicting identity, unknown issuer, revoked/expired credential: deny.
- Policy service unavailable or response indeterminate: deny protected read/write/export/delivery.
- Permission epoch cannot be checked or is stale: do not use cached ALLOW; refresh or deny.
- Scope dimension required but absent/ambiguous: deny.
- Delegation chain unavailable, expired, revoked or over-depth: deny.
- Resource's owner or current lifecycle cannot be established: deny or return disclosure-safe unavailable.
- Evidence/Provenance target authorization cannot be independently established: do not dereference.
- A previous ALLOW is not a perpetual capability; leases must be short and revocable.
- Non-sensitive public metadata may use a separately declared availability policy; this does not weaken protected content checks.

## 5. Permission epochs and linearization

PermissionEpoch is a monotonic generation scoped to a policy domain (at minimum tenant + subject/grant domain; exact partitioning is an implementation decision). A decision records the epoch it evaluated. On grant/revoke/policy change, the authority advances the affected epoch and publishes an invalidation event.

Every consumer maintains a high-water mark. A request may proceed only if its decision epoch is current under the declared consistency profile. A delayed invalidation, missing sequence, partition gap or disconnected subscriber means the consumer cannot prove currency: it must synchronously revalidate or fail closed.

For sensitive disclosure and irreversible mutation, reauthorization must occur at the final linearization point, not only at request admission. In-flight operations carry a cancellation/revocation token and must be checked immediately before commit or disclosure. If an operation has already crossed the defined disclosure/commit point, the system cannot retroactively undo the disclosed bytes; it must stop subsequent work and record the race.

## 6. Ingress, Accepted and idempotency

E's Accepted receipt means durable custody, not authorization forever or permission to compile later. At ingress E validates current `event.ingest`, producer binding, source Scope, payload classification and retention obligation before durable acceptance. Each retry/replay revalidates current authorization and Forget fence.

The idempotency identity is scoped by authenticated producer + tenant/security domain + operation family + caller idempotency key. Same key/same canonical payload digest returns the original receipt; same key/different digest returns conflict. Do not expose a receipt across principals or scopes. Retention of idempotency metadata must be long enough for the declared retry/replay horizon, but its content is minimized and subject to Forget policy.

## 7. Error and observability contract

Suggested logical errors: `UNAUTHENTICATED`, `IDENTITY_MISMATCH`, `ISSUER_UNTRUSTED`, `DELEGATION_INVALID`, `SCOPE_REQUIRED`, `SCOPE_MISMATCH`, `PERMISSION_DENIED`, `POLICY_UNAVAILABLE`, `PERMISSION_EPOCH_STALE`, `FORGET_FENCE_ACTIVE`, `RETENTION_BLOCKED`, `AUDIENCE_MISMATCH`, `AUTHORIZATION_INDETERMINATE`.

Audit the decision ID, policy version, epoch, actor/issuer references, action/resource class, scope fingerprint, result and reason code. Never log credentials, bearer tokens, raw sensitive payloads or hidden prompts. H owns wire error encoding.

## 8. Open decisions / dependencies

- **DECIDED INT-P0-02 (Phase 1):** Typed `ActorRef` / `ScopeRef`, authenticated principal binding, and their authorization semantics are decided. The authoritative baseline is the merged implementation in `crates/memory-domain` and `crates/memory-authorization`, as specified in the Phase 1 decisions above.
- **OPEN INT-P1-03:** C's producer/event identity and environment semantics require H/I binding and E ingestion conformance.
- **OPEN INT-P1-04:** E/H/I/storage must finalize durable Accepted receipt and retention horizon.
- **CANDIDATE (Phase-2):** External issuer federation, credential formats, key rotation and KMS, epoch partitioning, cross-domain trust, and consistency SLAs require security engineering and deployment threat assessment. These items MUST NOT block Phase 1 baseline freeze or integration.
- **OPEN:** B's typed ActorRef/ScopeRef details are candidate and must be reconciled before public schema freeze.

---

## Phase 3 targeted remediation — authenticated identity and permission binding

**Status: DECIDED (Phase 1) for authenticated identity binding, scope-binding provenance and PermissionEpoch invalidation; CANDIDATE (Phase-2) for external issuer federation and key rotation.**

The Phase 1 decisions use the same authoritative baseline defined in this document's B3 and B4 sections: the merged strong types and reference semantics in `crates/memory-domain` and `crates/memory-authorization`, authenticated scope-binding provenance, and monotonic `PermissionEpoch` validation.

Phase 1 type semantics and authenticated binding are decided and MUST NOT be treated as pending coordination or alignment items. External federation and key-rotation details remain Phase 2 evolution items.

### 9. Cross-module identity binding

The authorization subject is resolved from a trusted authentication context, never from a payload field. The trust chain is:

`Issuer → authenticated credential/session → Principal → ActorRef → (optional) Delegation chain → ProducerIdentity / AdapterIdentity → action + resource + ScopeRef → PolicyDecision`.

- **Principal:** stable security subject, namespaced by trusted Issuer and tenant/security domain. Retired IDs are never reassigned.
- **Issuer:** trusted credential/delegation authority with active audience, key, tenant and validity configuration. Trust is explicit, non-transitive by default.
- **ActorRef:** B-owned typed domain reference identifying the actor for one operation. I requires it to resolve to the authenticated Principal and preserve issuer/authentication provenance. It is not a credential or bearer token.
- **ProducerIdentity:** registered producer/application/workload instance bound to authenticated Principal, issuer, credential, allowed event families, scope and revocation state.
- **AdapterIdentity:** registered Adapter Principal plus stable instance identity, issuer, capability registration/version and managed-region/scope coverage. A payload Adapter ID is only a claim to compare.
- **ScopeRef:** B-owned typed domain reference. I defines its security use: ownership scope and applicability scope are independent of permission and neither grants access by itself.
- **Delegation:** signed, bounded grant chain from grantor to delegate. Every link is checked for signature/trust, audience, action/resource, scope, purpose, time, depth, parent authority and revocation. Effective authority is the intersection of all links and the grantor's current authority.
- **PermissionEpoch:** I-owned monotonic authorization generation scoped to a declared policy domain (at minimum the affected tenant + subject/grant domain; finer partitioning is allowed only if the authority publishes an unambiguous mapping). It invalidates decisions, leases and caches. It is not a Forget fence.
- **RevocationState:** authoritative active/revoked/expired/unknown state for credentials, delegations, principals, producers, adapters and grants. Unknown is not active.

### 10. Payload claims versus authentication

Payload `ActorRef`, `producer_id`, `adapter_id`, tenant, project, environment or issuer strings are untrusted claims. The receiving boundary MUST compare each claim with the authenticated transport/session/workload identity and authoritative registries. A match does not replace signature/session verification. A mismatch is rejected and security-audited. Caller-constructed ActorRef is never accepted as proof of identity.

### 11. Delegation and revocation

Delegation validation is online or backed by a verifiably current revocation snapshot. If any parent grantor loses the underlying authority, all dependent grants become invalid. Cycles, excessive depth, missing parent, unknown issuer, invalid signature, audience mismatch, expired/not-yet-valid grant or unresolved revocation state fail closed.

Revocation is a PermissionEpoch-changing policy event. Consumers track the highest contiguous epoch in their declared policy domain. On a gap, offline state or uncertain ordering they stop protected operations, synchronously revalidate, invalidate decisions/caches/leases and resume only after authoritative reconciliation. An old cached ALLOW is never valid merely because its TTL has not elapsed.

### 12. Epoch separation and final authorization

`PermissionEpoch`, `ForgetFenceGeneration`, D producer-registration barrier, I ProducerDomainInventoryEpoch, F IndexWatermark, G ContextVersion and H capability epoch are separate typed namespaces with separate owners and ordering semantics. They MUST NOT be combined into a scalar, numerically compared, or used as substitutes.

PermissionEpoch advances for authorization-policy changes. ForgetFenceGeneration advances under D's canonical Forget authority for suppression. A Forget request must be separately authorized under the current PermissionEpoch; revocation can deny the actor's ability to initiate or continue administrative work, but it does not erase the already committed suppression obligation. A valid service/continuity principal may continue cleanup only under explicitly delegated, auditable authority.

Every protected boundary reauthorizes: ingress, compile and every source dereference, derivative publication, canonical commit, retrieval candidate and finalization, cache/Working Set read/write, evidence/provenance dereference, Context mutation/reconciliation, delivery, Adapter apply/reconnect, final inference submission, export, backup and restore. Sensitive disclosure and irreversible mutation recheck at their final linearization point. Unknown identity, untrusted issuer, expired credential/delegation, stale PermissionEpoch, unresolved revocation, missing ScopeRef or unavailable policy service fails closed.

### 13. B compatibility guard

I does not define or freeze ActorRef/ScopeRef wire or domain types. B owns their stable typed-reference semantics. The logical fields above are semantic assertions only. The Fact/Claim ADR remains **ADR-BLOCKED**; this remediation does not approve Fact, Claim, ClaimRevision, ConflictSet or any canonical schema. H owns transport/wire binding and must consume B/I decisions without treating payload claims as credentials.



## Phase 3.5 explicit boundary requirements

The Principal/Permission Mapping and Producer/Recipient inventory reconciliation were historically specified in `phase-3.5-global-identity-forget-governance.md` §§2–3 (unsubmitted and not restored; see [documentation gaps](../docs/governance/documentation-gaps.md)).

Normative clarification: each protected operation is independently authorized at its own boundary using the current I policy decision and current PermissionEpoch. A previously authenticated Context, old cached ALLOW, queued-work admission decision, lease, session or accepted receipt is not a reusable grant. Revalidate before protected dereference, sensitive stage commit, dependency registration where protected, canonical commit, final publication, retrieval finalization, Context delivery, Adapter apply/reconnect, final inference submission, export, backup and restore. If current policy/epoch/revocation cannot be established, stop the protected action. B remains the authority for ActorRef/ScopeRef type semantics; H remains the transport binding authority.


## Phase 3.6 trust-chain and revocation closure addendum

The end-to-end trust-chain sequence, Issuer Trust Registry requirements, Producer/Agent/Adapter/Runtime Session binding rules, complete authorization tuple, PermissionEpoch contract, revocation race matrix, Governance Decision Register and I36-T01..T20 test specifications were historically specified in `phase-3.6-principal-trust-chain-authorization-revocation.md` (unsubmitted and not restored; see [documentation gaps](../docs/governance/documentation-gaps.md)).

This addendum does not redefine B's ActorRef/ScopeRef types or H's transport/wire schema. It consumes the currently available B/C/D/E/H branch artifacts as provisional evidence. A's Phase 3.5 closure review still records INT-P0-02 OPEN and no formal cross-owner approval. Separate Phase 3.6 B/H/C owner artifacts were not present in the inspected branch trees; therefore the Phase 3.6 mapping remains **CANDIDATE / GOVERNANCE-BLOCKED**, and no Contract Freeze or implementation conformance is claimed.

## Phase 3.7 鈥?I-issued read authorization and exact PermissionEpoch

This section is the mandatory read-side contract for every protected disclosure path. I is the sole authority that issues the authorization decision or capability; a caller-provided ScopeRef, scope list, tenant, Principal or ActorRef is request data to be authenticated and bound, never proof of authorization.

A read capability MUST be integrity-protected and bound to the authenticated Principal and ActorRef, issuer, action, exact resource or query class, complete resolved Scope set, audience, purpose, decision ID, policy domain and PermissionEpoch. It MUST be validated against I's authoritative policy state at admission and again at the final disclosure linearization point. A decision for one resource, scope, audience or purpose MUST NOT be reused for another.

| Read path or condition | Required authority / comparison | Normative result |
|---|---|---|
| Read by ID, read by version, metadata or aggregate read | Consume a valid I-issued capability or ALLOW decision bound to the exact action, resource, audience, purpose and authenticated subject | Continue only after all bindings and obligations validate; otherwise DENY |
| Caller supplies ScopeRef, scope list or tenant | Treat it only as an untrusted request constraint; independently resolve authenticated identity and scope bindings and obtain I's decision | Caller-supplied Scope MUST NOT grant, widen or substitute for I authorization |
| Change feed, list, search or subscription | Authorize the feed operation and each disclosed item under the same I decision contract; bind cursor state to the authorized subject, scope and policy domain | Filter before disclosure; an unbound or stale cursor MUST be rejected |
| Context materialization or delivery | Reauthorize every protected source dereference and the final materialized disclosure using current I authority | No prior Context, cache hit, lease or admission ALLOW is reusable authorization |
| Restore, backup replay or event replay | Obtain current I authorization and independently apply current D Forget state before any restored/replayed object is served or dereferenced | Quarantine first; deny serving while either authority is unavailable or indeterminate |
| Capability PermissionEpoch is lower than I's authoritative high-watermark | Compare the capability epoch for the exact policy domain and issuer with I's authoritative high-watermark | FAIL-CLOSED; stale capability is DENY even if its signature and TTL remain valid |
| Capability PermissionEpoch is higher than I's authoritative high-watermark, or watermark is unavailable/ambiguous | Require exact equality; do not accept a future epoch or infer authority from a replica/cache | FAIL-CLOSED; no protected read or cursor advancement |

PermissionEpoch comparison is equality, not merely monotonic non-regression: `capability.permission_epoch == I.authoritative_high_watermark(policy_domain, issuer)`. Both lagging and leading values are invalid. The high-watermark MUST be authoritative, scoped to the same policy domain and issuer as the capability, and sufficiently current at the operation's linearization point. Missing, partitioned, stale, conflicting or unavailable high-watermark evidence is INDETERMINATE and therefore DENY.

