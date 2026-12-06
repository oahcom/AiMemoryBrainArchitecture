---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "The previous Approved metadata stamp has no matching approval-record entry. This document is maintained as a non-canonical informative mirror and is not asserted to be approved."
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
    canonical_scope: "security-governance/principal-actor-authorization bilingual mirror"
    canonical_scope_id: "security-governance/principal-actor-authorization"
    canonical_scope_keywords:
      - security-governance
      - bilingual-mirror
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/principal-actor-and-authorization-contract.md"
---
# Principal, ActorRef and Authorization Contract

- Owner: Session I
- Document role: informative bilingual architecture mirror.
- Canonical authority: [Root Principal, ActorRef and Authorization Contract](../../../09-security-governance/principal-actor-and-authorization-contract.md).

## 1. Authority and decision status

This document describes the security semantics of Principal, ActorRef, issuer trust, ProducerIdentity, delegation, Scope binding and authorization decisions.

The root-level contract is the sole Canonical source. This mirror explains the same architecture in English and is not an independent source of normative authority.

The following Phase 1 decisions remain controlling:

- **DECIDED (Phase 1):** ActorRef and ScopeRef use stable, strongly typed domain references and their established reference semantics.
- **DECIDED (Phase 1):** PermissionEpoch is validated monotonically. Epoch regression is rejected.
- **DECIDED (Phase 1):** Authorization decisions use the current valid epoch. Older epochs, expired authorization and local caches cannot override authoritative current authorization state.
- **CANDIDATE (Phase 2):** External identity federation, credential formats, key rotation, cross-domain trust and deployment consistency SLAs remain future evolution items. They do not block the Phase 1 baseline.

Related dependencies: INT-P0-02, INT-P1-03, INT-P1-04, INT-X-03 and INT-X-06.

## 2. Identity model

### 2.1 Principal

A Principal is a stable, opaque security subject established by an authenticated issuer.

Supported conceptual principal classes include:

- `human`: a user or administrator;
- `agent`: a logical Agent identity;
- `agent_instance`: a running or provisioned Agent instance;
- `service`: a subsystem or service workload;
- `adapter`: a registered Adapter instance;
- `external_recipient`: an explicitly registered downstream processor or copy recipient.

A Principal identifier is namespaced by issuer and tenant/security domain.

Display names, email addresses, model names, user-supplied identifiers and payload claims are descriptive data, not proof of identity.

A retired Principal identifier MUST NOT be reassigned.

### 2.2 ActorRef

ActorRef identifies the Principal responsible for a particular operation and preserves the authority chain.

It is a strongly typed domain reference, not a bearer credential, authentication token or substitute for transport authentication.

Its logical information may include:

- Principal reference;
- issuer reference;
- authentication-context reference;
- optional ProducerIdentity reference;
- optional delegation-chain reference;
- optional acting-for Principal reference;
- authentication time;
- authentication strength.

These are semantic fields, not a prescribed wire encoding.

Authority is separated as follows:

- B owns the cross-domain typed-reference meaning and stable reference rules.
- I defines the security assertions a valid ActorRef must satisfy.
- H binds the authenticated transport principal to the operation.
- E, D, F and G MUST NOT accept a caller-constructed ActorRef as proof of authentication.

### 2.3 ProducerIdentity

ProducerIdentity binds a source producer to:

- an authenticated Principal and issuer;
- a registered producer/application identity;
- an instance or workload identity where applicable;
- a credential/key identifier and validity period;
- a declared source kind and permitted event families;
- a tenant/security domain;
- revocation status and credential epoch.

A telemetry `producer_id` is a payload-level reference. It MUST match or resolve to the authenticated ProducerIdentity.

A mismatch MUST be rejected and security-audited without trusting the payload's claimed identity.

H owns transport extraction and binding mechanics. I owns policy and trust-registry semantics.

### 2.4 Issuer and trust

An Issuer is accepted only when its trust configuration is active for the relevant tenant, audience, credential type and time.

Issuer trust is explicit and non-transitive by default.

Key rotation, when supported by an approved trust configuration, requires explicit key identifiers, applicable overlap windows, revocation and auditability.

The following conditions MUST fail closed:

- unknown issuer;
- unknown key;
- invalid signature;
- incorrect audience;
- expired or not-yet-valid credential;
- revoked credential.

## 3. Scope binding

A request carries a resolved scope tuple, not an arbitrary list of caller-provided strings.

The logical dimensions are:

`ScopeBinding = (tenant, user, project, agent, agent_instance, task, session, environment)`

**DECIDED (Phase 1):**

Required dimensions MUST be explicitly declared by each action/resource class.

Required dimensions MUST NOT be inferred from the required scope set, target-construction parameters or a scope list supplied by the caller.

An environment-dependent resource class MUST include the `environment` dimension.

A missing, undeclared or ambiguous required-dimension declaration or binding MUST result in DENY or INDETERMINATE. Missing dimensions MUST NOT be treated as wildcards.

| Dimension | Meaning | Binding source |
|---|---|---|
| tenant | Security and administrative boundary | Authenticated tenant membership |
| user | Data subject or user-owned partition | Authenticated subject or explicit grant |
| project | Project namespace | Registered project membership |
| agent | Logical Agent namespace | Registered Agent Principal |
| agent_instance | Concrete Agent runtime identity | Authenticated workload/instance credential |
| task | Task isolation | Brain-issued or authenticated Agent task binding |
| session | Session isolation | Authenticated, expiring session binding |
| environment | World, save, simulation or tenant environment | Authoritative Environment registry or authenticated environment adapter |

**DECIDED (Phase 1):**

The tuple is a set of strongly typed bindings carrying provenance and validity, not a positional wire schema.

Every binding MUST record its authenticated source. Accepted source classes are:

- authenticated tenant membership;
- authenticated subject;
- registered project membership;
- registered Agent Principal;
- workload credential;
- task issuance;
- session binding;
- environment registry.

A scope declaration from an unauthenticated source MUST result in DENY.

Identity asserted by a payload is only a claim to be compared with authenticated identity. It MUST NOT substitute for authentication.

Validity MUST be determined from the authoritative registry state: `active`, `suspended`, `closed` or `revoked`. If validity cannot be established, the decision MUST be DENY.

The `tenant` dimension MUST derive its value from the tenant field of the Environment Scope.

`ScopeKind` is a closed eight-kind enumeration and MUST NOT be extended with a `Tenant` kind.

### 3.1 Ownership Scope and applicability Scope

- **Ownership Scope** identifies the security/domain namespace that owns an object and controls administrative custody.
- **Applicability Scope** describes contexts in which an object may be relevant or valid, such as a project or environment.
- Neither Scope grants access.
- Sharing is a separately authorized grant. It does not rewrite ownership or union scopes.
- A child Scope is not automatically visible to its parent, sibling or descendant.
- Inheritance requires an explicit policy rule and a tested direction.
- Applicability does not imply that a Principal in that Scope can dereference the object.

This preserves B's ScopeRef domain semantics and the governance invariant that Scope and Permission are distinct.

## 4. Delegation

A DelegationGrant is a signed, auditable and bounded grant from a grantor Principal to a delegate Principal.

It includes:

- grant identifier and issuer;
- grantor and delegate Principal references;
- allowed actions and resource classes;
- exact ownership Scope and permitted applicability Scopes;
- audience or recipient;
- purpose constraints;
- not-before time, expiry and maximum lifetime;
- parent delegation reference, when chained;
- grant version/epoch and revocation handle;
- obligations and approval evidence.

Rules:

1. Delegation is deny-by-default and explicitly opt-in.
2. A delegate MUST NOT exceed the intersection of the grantor's authority, delegated actions, Scopes, audience, purpose and validity period.
3. Delegation depth is bounded. Cycles MUST be rejected.
4. A delegate MUST NOT further delegate unless `delegate` is explicitly granted.
5. Revocation of a grantor's underlying authority invalidates dependent delegations.
6. Expiry or uncertainty about chain validity blocks the operation.
7. Delegation never transfers ownership or data-subject rights.
8. Human/administrator break-glass is a separate, short-lived, reasoned and audited path. It is not implicit superuser access.

## 5. Authorization decision contract

An authorization request logically contains:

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

A policy response logically contains:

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

A response is bound to the exact action, resource, Scope tuple, audience and epoch.

It is not transferable to another resource, purpose, Scope or recipient.

Decision-cache entries MUST use all bound dimensions and MUST expire no later than the validity of the decision, credential, delegation or policy.

### 5.1 Decision evaluation order

1. Verify transport/session authentication and issuer trust.
2. Resolve the authenticated Principal and registered ProducerIdentity.
3. Compare payload actor/producer claims with the authenticated binding.
4. Resolve ownership and applicability ScopeRefs from authoritative registries.
5. Validate required tenant/user/project/Agent/task/session/environment dimensions.
6. Validate delegation chain, purpose, audience, time and revocation.
7. Check resource lifecycle, retention, legal hold and Forget fence.
8. Evaluate action/resource policy and obligations.
9. Return ALLOW only when all mandatory facts are established.
10. Recheck epoch/fence at the operation's commit or disclosure linearization point.

### 5.2 Fail-closed rules

- Missing or conflicting identity, unknown issuer, or revoked/expired credential: DENY.
- Unavailable policy service or INDETERMINATE response: deny protected read, write, export and delivery.
- Unverifiable or stale PermissionEpoch: do not use cached ALLOW; refresh or deny.
- Missing or ambiguous required Scope dimension: DENY.
- Unavailable, expired, revoked or over-depth delegation chain: DENY.
- Unverifiable resource ownership or lifecycle: DENY or return a disclosure-safe unavailable result.
- Independently unverifiable Evidence/Provenance target authorization: do not dereference.
- A previous ALLOW is not a perpetual capability. Leases must be short-lived and revocable.
- Non-sensitive public metadata may use a separately declared availability policy. That policy MUST NOT weaken protected-content checks.

## 6. Permission epochs and linearization

PermissionEpoch is a monotonic generation scoped to a policy domain.

Its minimum logical scope is the affected tenant plus subject/grant domain. Exact partitioning remains an implementation decision.

A decision records the epoch it evaluated.

On grant, revocation or policy change, the authority advances the affected epoch and publishes an invalidation event.

Every consumer maintains a high-water mark.

A request may proceed only when its decision epoch is current under the declared consistency profile.

A delayed invalidation, missing sequence, partition gap or disconnected subscriber means the consumer cannot prove currency. It MUST synchronously revalidate or fail closed.

For sensitive disclosure and irreversible mutation, reauthorization MUST occur at the final linearization point, not only at request admission.

In-flight operations carry a cancellation/revocation token and MUST be checked immediately before commit or disclosure.

If an operation has already crossed the defined disclosure/commit point, disclosed bytes cannot be retroactively withdrawn. Subsequent work MUST stop and the race MUST be recorded.

## 7. Ingress, Accepted and idempotency

E's Accepted receipt means durable custody. It does not mean permanent authorization or permission to compile later.

At ingress, E validates current `event.ingest`, producer binding, source Scope, payload classification and retention obligation before durable acceptance.

Every retry and replay revalidates current authorization and the current Forget fence.

The idempotency identity is scoped by:

`authenticated producer + tenant/security domain + operation family + caller idempotency key`

- Same key and same canonical payload digest: return the original receipt.
- Same key and different canonical payload digest: return conflict.
- A receipt MUST NOT be exposed across Principals or Scopes.

Idempotency metadata retention must cover the declared retry/replay horizon. Its content must be minimized and remains subject to Forget policy.

## 8. Error and observability contract

Suggested logical error codes:

`UNAUTHENTICATED`, `IDENTITY_MISMATCH`, `ISSUER_UNTRUSTED`, `DELEGATION_INVALID`, `SCOPE_REQUIRED`, `SCOPE_MISMATCH`, `PERMISSION_DENIED`, `POLICY_UNAVAILABLE`, `PERMISSION_EPOCH_STALE`, `FORGET_FENCE_ACTIVE`, `RETENTION_BLOCKED`, `AUDIENCE_MISMATCH`, `AUTHORIZATION_INDETERMINATE`.

Audit records include:

- decision ID;
- policy version;
- PermissionEpoch;
- actor and issuer references;
- action and resource class;
- Scope-binding fingerprint;
- decision result;
- reason code.

Credentials, bearer tokens, raw sensitive payloads and hidden prompts MUST NOT be logged.

H owns wire-level error encoding.

## 9. Open decisions and dependencies

The following status distinctions are controlling:

- **DECIDED INT-P0-02 (Phase 1):** Typed ActorRef/ScopeRef, authenticated Principal binding and their authorization semantics are decided. Their established strong-type implementation baseline remains authoritative.
- **OPEN INT-P1-03:** C's producer/event identity and environment semantics require H/I binding and E ingestion conformance.
- **OPEN INT-P1-04:** E/H/I/Storage must finalize durable Accepted receipt semantics and the applicable retention horizon.
- **CANDIDATE (Phase 2):** External issuer federation, credential formats, key rotation and KMS, epoch partitioning, cross-domain trust and consistency SLAs require security engineering and deployment threat assessment. They MUST NOT block the Phase 1 baseline.
- **OPEN:** B's typed ActorRef/ScopeRef details require reconciliation before public schema freeze.

## 10. Phase 3 authenticated identity and permission binding

**Status:** DECIDED (Phase 1) for authenticated identity binding, Scope-binding provenance and PermissionEpoch invalidation; CANDIDATE (Phase 2) for external issuer federation and key rotation.

Phase 1 uses the established strong types and reference semantics, authenticated Scope-binding provenance and monotonic PermissionEpoch validation.

Phase 1 type semantics and authenticated binding MUST NOT be treated as pending coordination or alignment items.

### 10.1 Cross-module identity binding

The authorization subject is resolved from a trusted authentication context, never from a payload field.

The logical trust chain is:

`Issuer → authenticated credential/session → Principal → ActorRef → optional Delegation chain → ProducerIdentity / AdapterIdentity → action + resource + ScopeRef → PolicyDecision`

- **Principal:** Stable security subject, namespaced by trusted Issuer and tenant/security domain. Retired IDs are never reassigned.
- **Issuer:** Trusted credential/delegation authority with active audience, key, tenant and validity configuration. Trust is explicit and non-transitive by default.
- **ActorRef:** B-owned typed domain reference identifying the actor for one operation. I requires it to resolve to the authenticated Principal and preserve issuer/authentication provenance. It is not a credential or bearer token.
- **ProducerIdentity:** Registered producer/application/workload instance bound to authenticated Principal, issuer, credential, allowed event families, Scope and revocation state.
- **AdapterIdentity:** Registered Adapter Principal plus stable instance identity, issuer, capability registration/version and managed-region/Scope coverage. A payload Adapter ID is only a claim to compare.
- **ScopeRef:** B-owned typed domain reference. I defines its security use. Ownership Scope and applicability Scope are independent of Permission and neither grants access by itself.
- **Delegation:** Signed, bounded grant chain. Every link is checked for signature/trust, audience, action/resource, Scope, purpose, time, depth, parent authority and revocation. Effective authority is the intersection of all links and the grantor's current authority.
- **PermissionEpoch:** I-owned monotonic authorization generation scoped to a declared policy domain, at minimum the affected tenant plus subject/grant domain. Finer partitioning is allowed only when the authority publishes an unambiguous mapping. It invalidates decisions, leases and caches. It is not a Forget fence.
- **RevocationState:** Authoritative active/revoked/expired/unknown state for credentials, delegations, Principals, producers, adapters and grants. Unknown is not active.

### 10.2 Payload claims versus authentication

Payload ActorRef, `producer_id`, `adapter_id`, tenant, project, environment and issuer strings are untrusted claims.

The receiving boundary MUST compare each claim with the authenticated transport/session/workload identity and authoritative registries.

A match does not replace signature/session verification.

A mismatch MUST be rejected and security-audited.

A caller-constructed ActorRef MUST never be accepted as proof of identity.

### 10.3 Delegation and revocation

Delegation validation is online or backed by a verifiably current revocation snapshot.

If any parent grantor loses underlying authority, all dependent grants become invalid.

Cycles, excessive depth, missing parent, unknown issuer, invalid signature, audience mismatch, expired/not-yet-valid grant or unresolved revocation state fail closed.

Revocation is a PermissionEpoch-changing policy event.

Consumers track the highest contiguous epoch in their declared policy domain.

On a gap, offline state or uncertain ordering, consumers stop protected operations, synchronously revalidate, invalidate decisions/caches/leases and resume only after authoritative reconciliation.

An old cached ALLOW is never valid merely because its TTL has not elapsed.

### 10.4 Epoch separation and final authorization

The following are separate typed namespaces with separate owners and ordering semantics:

- PermissionEpoch;
- ForgetFenceGeneration;
- D producer-registration barrier;
- I ProducerDomainInventoryEpoch;
- F IndexWatermark;
- G ContextVersion;
- H capability epoch.

They MUST NOT be combined into a scalar, numerically compared or used as substitutes.

PermissionEpoch advances for authorization-policy changes.

ForgetFenceGeneration advances under D's canonical Forget authority for suppression.

A Forget request must be separately authorized under the current PermissionEpoch.

Revocation may deny the actor's ability to initiate or continue administrative work, but it does not erase an already committed suppression obligation.

A valid service/continuity Principal may continue cleanup only under explicitly delegated and auditable authority.

Every protected boundary reauthorizes:

- ingress;
- compile and every source dereference;
- derivative publication;
- canonical commit;
- retrieval candidate generation and finalization;
- cache/Working Set read and write;
- Evidence/Provenance dereference;
- Context mutation and reconciliation;
- delivery;
- Adapter apply and reconnect;
- final inference submission;
- export;
- backup and restore.

Sensitive disclosure and irreversible mutation recheck at their final linearization point.

Unknown identity, untrusted issuer, expired credential/delegation, stale PermissionEpoch, unresolved revocation, missing ScopeRef or unavailable policy service fails closed.

### 10.5 B compatibility guard

I does not define or freeze ActorRef/ScopeRef wire or domain types.

B owns their stable typed-reference semantics.

The logical fields in this document are semantic assertions only.

The Fact/Claim ADR remains **ADR-BLOCKED**. This document does not approve Fact, Claim, ClaimRevision, ConflictSet or any canonical schema.

H owns transport/wire binding and must consume B/I decisions without treating payload claims as credentials.

## 11. Phase 3.5 explicit boundary requirements

The Principal/Permission Mapping and Producer/Recipient inventory reconciliation were historically specified in `phase-3.5-global-identity-forget-governance.md` §§2–3. That historical document is unsubmitted and not restored; see the repository documentation-gaps record.

Every protected operation is independently authorized at its own boundary using the current I policy decision and current PermissionEpoch.

A previously authenticated Context, old cached ALLOW, queued-work admission decision, lease, session or Accepted receipt is not a reusable grant.

Revalidation is required before:

- protected dereference;
- sensitive stage commit;
- protected dependency registration;
- canonical commit;
- final publication;
- retrieval finalization;
- Context delivery;
- Adapter apply/reconnect;
- final inference submission;
- export;
- backup and restore.

If current policy, epoch or revocation state cannot be established, the protected action stops.

B remains the authority for ActorRef/ScopeRef type semantics. H remains the transport-binding authority.

## 12. Phase 3.6 trust-chain and revocation closure addendum

The end-to-end trust-chain sequence, Issuer Trust Registry requirements, Producer/Agent/Adapter/Runtime Session binding rules, complete authorization tuple, PermissionEpoch contract, revocation race matrix, Governance Decision Register and I36-T01..T20 test specifications were historically specified in `phase-3.6-principal-trust-chain-authorization-revocation.md`.

That historical document is unsubmitted and not restored.

This addendum does not redefine B's ActorRef/ScopeRef types or H's transport/wire schema.

It consumes the available B/C/D/E/H branch artifacts as provisional evidence.

A's Phase 3.5 closure review historically recorded INT-P0-02 as OPEN in the context of cross-owner closure and approval. That historical coordination status does not reverse the Phase 1 semantic decision stated in Section 9. No formal cross-owner approval is claimed.

Separate Phase 3.6 B/H/C owner artifacts were not present in the inspected branch trees.

Therefore, the Phase 3.6 mapping remains **CANDIDATE / GOVERNANCE-BLOCKED**. No Contract Freeze or implementation conformance is claimed.
