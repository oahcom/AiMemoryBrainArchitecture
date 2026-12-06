# BMCP — Protocol Architecture Guide

- Document ID: DOC-BMCP-001
- Version: 1.0
- Owner: H — BMCP Protocol
- Source: H owner branch, protocol overview and Adapter capability/Applied attestation contracts
- Chinese counterpart: [BMCP 协议架构指南](../../zh-CN/08-bmcp-protocol/bmcp-guide.md)
- Status: CANDIDATE architecture; dependent wire/identity elements remain OPEN or ADR-BLOCKED

**Contract precedence and applicability:** This guide is an operational entry point. Where a detailed contract defines a stricter rule, the detailed contract controls. In particular, apply [H Idempotency Namespace and Replay Boundary Contract](h-idempotency-namespace-and-replay-boundary-contract.md), [Owner Snapshot Namespace and Fence Currentness Contract](owner-snapshot-namespace-and-fence-currentness-contract.md), and [Adapter Capability and Applied Attestation Contract](adapter-capability-and-applied-attestation.md). New enforcement rules explicitly marked as proposals in those contracts are candidate design constraints within their stated applicability; they must not be represented as previously approved BMCP 1.2.17 facts or as proof of implementation.

## 1. What BMCP does

Brain Memory Context Protocol (BMCP) is the Brain-defined contract between the Memory Brain and Agent Adapters. It transports structured telemetry, event ingress references, Context snapshots/deltas, delivery lifecycle, acknowledgements, capability negotiation, and Forget/revocation notifications.

BMCP carries domain references and payloads; it does not redefine the meaning of Memory, Claim, Scope, Permission, ContextVersion, or Forget. Those meanings remain owned by B/D/G/I. H owns wire encoding, protocol versioning, transport interaction, Adapter-facing capability vocabulary, and ACK/attestation encoding.

For an implementation decision, first identify the owning authority and the relevant decision boundary. Do not infer identity, currentness, authorization, capability, or successful application from a transport response or from the existence of a record.

## 2. Ownership boundaries

| Owner | Authority |
|---|---|
| B/D | Domain objects, canonical identity, lifecycle, canonical Forget state |
| C | Agent integration semantics, telemetry meaning, Agent-side boundary requirements |
| G | Context membership, ContextVersion, ChangeSet, delivery intent semantics |
| H | BMCP wire envelope, versioning, message families, transport and ACK encoding |
| I | Principal trust, authorization policy, permission epochs, global Forget policy |

BMCP does not make an Agent continue to function when the Brain is unavailable; the Agent remains responsible for its own operation and safety policy. BMCP cannot rewrite hidden provider prompts, provider-retained request copies, model internals, or model attention.

**Decision rule:** Route each check to its owning authority. H may validate protocol identity and transport evidence, but it must not replace D's Fence determination, I's authorization decision, G's Applied decision, or Storage's domain-effect commit evidence.

**Failure manifestation:** If the owning authority cannot provide the required authoritative result, do not substitute another owner's identifier, watermark, cache, or assertion. Reject or suspend the dependent operation using the failure classification defined by the owning contract.

## 3. Message families

| Family | Direction | Purpose |
|---|---|---|
| Telemetry | Adapter → Brain | Structured Agent observations, outcomes, intent, plan summaries, tool/environment events |
| Event Ingress | Producer → Brain | Submit typed source Events with idempotency and provenance references |
| Context Snapshot | Brain → Adapter | Replace the complete managed Context view at a target version |
| Context Delta | Brain → Adapter | Apply an atomic ChangeSet from an exact base to target version |
| Delivery | Brain → Adapter | Bind snapshot/delta to recipient, session, and delivery lifecycle |
| Acknowledgement | Adapter → Brain | Report lifecycle status and evidence |
| Capability Negotiation | Bidirectional | Negotiate protocol versions, message families, limits, and proof tiers |
| Forget / Revocation | Brain/I → Adapter | Invalidate managed content, sessions, queued work, and stale offline state |
| Administrative Governance | I/control plane → Adapter/Gateway | Carry policy epochs, revocation, recipient Scope, and control directives |

**Decision rule:** Before dispatch, identify the message family, its direction, the responsible authority, and any required identity or capability checks. An operation must not proceed merely because its envelope parses.

**Failure manifestation:** Reject an unsupported operation or incompatible message family at the protocol boundary. Preserve the owning contract's rejection reason; do not reinterpret an unknown or unsupported operation as a successful no-op.

## 4. Delivery statuses are not interchangeable

- Prepared: Adapter validated and staged a delivery; transport delivery is not confirmed.
- Delivered: transport endpoint accepted it for the addressed Adapter.
- Applied: Adapter attests to defined application coverage at an inference boundary.
- Rejected: recipient explicitly refused with a classified reason.
- Expired: validity deadline passed without valid completion.
- Superseded: a newer Context target or governance epoch made it obsolete.
- Unknown: outcome cannot be established, such as timeout, process loss, or offline state.

No status implies another without an explicit transition and evidence. Delivered MUST NOT be interpreted as Applied. Applied MUST NOT be interpreted as model attention or use.

**Decision point:** Validate the evidence required for the specific transition before recording or consuming that transition. In particular, an ACK receipt is not Applied evidence by itself, and an H admission receipt is not proof of a Storage business commit.

**Failure manifestation:** If the evidence for a transition is missing, contradictory, or unavailable, do not advance the status. Record the applicable Rejected or Unknown outcome, or retain Pending where the relevant contract requires reconciliation. Never convert Unknown into success because a timeout elapsed or a transport connection recovered.

## 5. Adapter capability tiers

### Tier 1 — Final-request observable

The Adapter observes the exact final request after all assembly and transformations, identifies the request submitted to the inference runtime, proves managed-region completeness and exact target ContextVersion, computes a declared digest over that region, correlates request/delivery/session/context/capability identity, and emits integrity-protected evidence.

Only Tier 1 may emit Full Applied, and only when every per-request proof predicate passes. Otherwise it reports Partial, Bypassed, or Unknown.

### Tier 2 — Managed-region observable, final submit not observable

The Adapter can validate its local managed region but cannot prove the exact final request was submitted; later middleware may change or discard it. A local buffer digest is not final-request proof. Tier 2 MUST NOT claim Full Applied.

### Tier 3 — Transport/basic integration

The Adapter validates protocol envelope/version and transports messages, reporting transport delivery, rejection, and unknown outcomes. It does not claim that Context was applied to an inference request and MUST NOT emit Applied=Full.

**Tier decision rule:**

1. Determine the Adapter's authenticated, current capability declaration and its conformance tier before selecting the execution path.
2. For a Full Applied claim, require Tier 1 and all per-request proof predicates. Do not infer Tier 1 from a product name, a successful transport, a local buffer digest, or an Adapter's unsupported assertion.
3. If the Adapter only proves local managed-region assembly, classify it as Tier 2. It may report Partial when partial materialization is known; otherwise report Unknown. Do not claim Full Applied.
4. If the Adapter only proves protocol transport and envelope handling, classify it as Tier 3. Report transport lifecycle outcomes only; do not claim Context application.

**Failure manifestation:** A tier that cannot prove the requested operation is insufficient evidence, not a reason to silently downgrade the proof requirement. Reject the Full Applied claim; report Partial or Unknown only where the observed evidence supports that classification.

For the closed declaration, deny-by-default evaluation, epoch binding, and bidirectional declaration/attestation checks, follow [Adapter Capability and Applied Attestation Contract](adapter-capability-and-applied-attestation.md), especially §§1–3. The rules below are the implementation-facing decision summary.

### 5.1 Capability declaration decision

**Applicability:** The closed semantic field set and deny-by-default checks in the linked Adapter contract are candidate normative design constraints within that contract's stated adoption scope. They do not establish that an existing BMCP wire schema or BMCP 1.2.17 implementation already contains those fields or behaviors.

**Decision point:** Before accepting an operation, selecting an Adapter path, materializing a managed region, emitting a capability-dependent ACK, or accepting capability-dependent attestation evidence:

1. Authenticate the declaration issuer and bind the declaration to the exact Adapter identity, Adapter instance, and capability epoch.
2. Validate the complete closed declaration, including required fields, value domains, normalization, digest, and epoch freshness.
3. Resolve the requested operation and each proof predicate to an explicit declared capability.
4. Confirm that every required capability is present and supports the requested operation at the required tier.
5. Proceed only after all checks pass.

An omitted capability means unsupported. An empty or missing declaration does not mean all capabilities. Do not infer capability from product name, Adapter family, transport reachability, environment variables, local defaults, prior deployment configuration, or an assumed implementation version. Configuration may restrict a declared capability; it must not add an undeclared capability.

**Failure manifestation:**

- Required capability absent or explicitly false: reject as `CAPABILITY_NOT_DECLARED`.
- Declaration malformed, containing unknown/forbidden fields, or violating its closed semantic field set: reject as `CAPABILITY_DECLARATION_INVALID`.
- Operation or evidence bound to another epoch: reject as `CAPABILITY_EPOCH_MISMATCH`.
- Declaration exists but cannot substantiate the specific request: reject or withhold the capability-dependent claim as `CAPABILITY_EVIDENCE_INSUFFICIENT`.

These are proposed candidate error semantics, not claims that those names are already registered wire error codes. Preserve the distinctions internally and fail closed at the protocol boundary. Do not retry the same operation through an undeclared capability path.

### 5.2 Declaration and attestation must correspond in both directions

**Decision point:** Before accepting Applied-related evidence or allowing the corresponding managed-region state transition, compare the attestation against the declaration bound to the exact Adapter instance and capability epoch. Check the complete relevant binding, not a matching subset.

**Failure manifestation:**

- **Declared but not attested:** A declaration alone does not prove a specific request exercised the capability. If required per-request evidence is missing, reject the capability-dependent success claim or retain Partial/Unknown.
- **Attested but not declared:** Reject an attestation that claims a capability, coverage, proof feature, or tier absent, false, or unsupported in the bound declaration.
- **Epoch mismatch:** Reject the attestation for current acceptance. It may be retained as historical evidence, but must not be reinterpreted under another epoch.
- **Tier mismatch:** Reject a tier claim above the declared and independently verified tier. A lower observed coverage may be reported; a higher tier must not be inferred.
- **Binding mismatch:** Reject rather than repair or rebind an attestation whose request, delivery, context, digest, Adapter, runtime, or authority binding differs.

H verifies protocol and capability bindings. G remains the sole authority that accepts Applied.

## 6. Capability epochs and attestation

Capabilities are explicit, versioned declarations—not inferred from product name or transport reachability. They may include supported protocol/schema versions, message families, Snapshot/Delta operations, payload limits, durable queue behavior, idempotency, managed-region isolation, final-request visibility, runtime handoff observation, request correlation, digest/evidence capability, Forget clearing/reconnect behavior, ACK coverage, and context-size limits.

A capability-changing binary/configuration/runtime change creates a new Adapter capability epoch and requires renegotiation. An attestation is evaluated against the epoch that produced it, not whichever capability set is current later.

**Decision point:** Resolve the latest authoritative epoch for the exact Adapter identity and instance. Verify issuer authentication, integrity, instance binding, declaration validity, and epoch freshness before using the declaration. Bind each per-request attestation to the exact epoch and proof profile used for that request.

**Failure manifestation:** Reject an older epoch than the latest authoritative epoch. If epoch ordering cannot be authoritatively established, capability status is Unknown and capability-dependent operations are rejected. A higher epoch is not automatically trusted. Never project a new declaration backward onto historical evidence or reinterpret an old attestation under a newer epoch.

## 7. Applied evidence

An Applied attestation must bind the delivery attempt to the target Context and version, actual applied version, coverage, Adapter identity and capability epoch, authenticated transport principal, inference request/final-request identity or digest, relevant Scope/PermissionEpoch, and current Forget Fence generation as required by the approved contract.

A receipt ACK or local buffer hash alone is insufficient. Applied proves only the Adapter's declared boundary operation, not model comprehension or behavioral compliance.

**Decision point:** Before accepting Applied-related evidence, verify every required binding against its authoritative source and the declaration for the exact Adapter instance and epoch. Evaluate all applicable authorization and Forget Fence conditions. Then submit the evidence to G for the Applied decision; do not let H or an Adapter ACK make the G decision.

**Failure manifestation:** A missing, stale, incomparable, unverifiable, or mismatched required binding prevents Full acceptance. Reject the attestation rather than filling in missing values from a newer declaration, display name, cached identity, or payload assertion. If the specific request did not exercise the declared capability, report its actual lower coverage or Unknown; do not inherit the declaration's maximum capability as proof.

See [Adapter Capability and Applied Attestation Contract](adapter-capability-and-applied-attestation.md), §§2–4, for tier boundaries, the candidate attestation model, bidirectional matching, and the Full Applied proof predicate.

## 8. Forget, revocation, and reconnect

Forget/revocation notifications must invalidate the managed region and stale queued deliveries. Offline Adapters must reconcile current Context target, authorization epoch, and Forget Fence before reusing local content after reconnect. Unsupported or unreachable targets remain UNKNOWN/UNSUPPORTED unless I approves a documented residual exception; they are not silently counted as success.

### 8.1 Owner Snapshot and Fence currentness decision

**Applicability:** The Owner Snapshot atomic capture/publication and fail-closed consumer requirements in the linked Owner Snapshot contract are explicitly scoped candidate design proposals, not claims about previously approved BMCP 1.2.17 behavior. Apply the existing D-owned namespace and Fence rules in that contract without treating the new Owner Snapshot proposal as an already deployed mechanism.

**Decision point — snapshot publication:** A candidate Owner Snapshot becomes usable only after one successful durable atomic commit publishes the complete immutable snapshot record and its associated installed high-water advancement together. The participant set, manifest, digest, signature, capture boundary, and installed high-water must all belong to that same capture/publication window. A consumer must not accept an in-memory candidate, a partially published combination, or a snapshot whose installed high-water cannot be tied to the snapshot being evaluated.

**Failure manifestation — publication:** If participants or authoritative manifest inputs change before commit, abort and retry the entire capture; do not patch one stage or publish a half-new/half-old snapshot. If the atomic commit outcome cannot be established, classify the candidate as Unknown and do not expose it as usable. If authoritative evidence proves that the candidate's manifest, digest, signature, capture boundary, or installed high-water do not belong to one atomic publication, classify it as Invalid and reject it.

**Decision point — consumer use:** At each use, resolve the Owner/Authority identity and Owner Snapshot Namespace authoritatively; verify the complete publication binding and the authoritative installed high-water. Separately evaluate D's Forget Fence proof against one authoritative state-version read, including revocation/replacement and issuer authorization. Do not reuse a cached Valid verdict across distinct operations.

**Failure manifestation — currentness states:**

| Determination | Meaning | Required handling |
|---|---|---|
| `VALID` | Required proof is complete, correctly bound, successfully installed, current, and not revoked | Continue only after all other constraints pass |
| `STALE` | Authoritative evidence establishes that a formerly valid identity, proof, or generation is no longer current | Reject the dependent operation; obtain a new current proof/snapshot where applicable |
| `INVALID` | Evidence establishes malformed identity, missing mandatory fields, explicit binding conflict, invalid high-water, explicit revocation, or another defined invalid condition | Reject; do not repair through permissive parsing or field substitution |
| `UNKNOWN` | Required authoritative state or evidence is unavailable, incomplete, contradictory, or insufficient to determine validity | Reject or suspend the dependent operation; do not treat Unknown as Valid |

For Fence currentness, a state-version mismatch is `STALE`; explicit Fence revocation is `INVALID`; replacement by a newer Fence without explicit revocation of the old Fence is `STALE`; inability to obtain the authoritative state version is `UNKNOWN`. The comparison and revocation/replacement check must use a single authoritative state-version read. Local clocks, cache timestamps, and proof-file timestamps cannot substitute for it.

The Owner Snapshot Namespace, H Idempotency Namespace, and D ProducerWork Registration Ledger Namespace are independent. In particular, the D ProducerWork Registration Ledger Namespace is not an Owner Snapshot Namespace or a Forget Fence namespace. Never substitute one namespace for another or infer one from another's identifier, digest, key, generation, or lookup result. The Owner Snapshot contract defines the D namespace's four-segment structure; that structure must not be repurposed as a definition of the Owner Snapshot Namespace.

See [Owner Snapshot Namespace and Fence Currentness Contract](owner-snapshot-namespace-and-fence-currentness-contract.md), especially §§2.1, 3.1, 6, 6.1, and 8.

## 9. Compatibility and failure handling

- Version negotiation must be explicit; incompatible major versions fail closed.
- Unknown required fields or unsupported operations must be rejected or handled under declared forward-compatibility rules.
- Duplicate state-changing messages must be idempotent within their defined key scope.
- Partial transport or local application must be reported accurately.
- Timeouts and process loss produce Unknown unless stronger evidence exists.
- Capability downgrade must not preserve a Full Applied claim.

### 9.1 Idempotency namespace decision

**Applicability:** The complete namespace and replay-horizon requirements below summarize the candidate rules in [H Idempotency Namespace and Replay Boundary Contract](h-idempotency-namespace-and-replay-boundary-contract.md). They are not a claim that BMCP 1.2.17 previously fixed this tuple, its encoding, or a replay duration.

**Decision point — identity construction:** Before H admission, resolve and validate the complete identity tuple:

`HIdempotencyIdentity = (protocol_domain, authority_ref, tenant_ref, principal_ref, tool_ref, operation_kind, key_profile, idempotency_key)`

All eight components are required. Resolve authority, tenant/scope, principal, and tool from their authoritative identity sources; use registered identifiers for operation kind and key profile. The raw idempotency key alone is never the lookup identity.

Canonicalize the tuple using the H contract. For textual identity components, require valid Unicode, normalize to NFC, compare case-sensitively, and reject empty values, whitespace/control characters, invalid UTF-8, embedded NUL, unpaired surrogates, and unresolved or ambiguous identities. Do not silently trim or case-fold. Validate the opaque idempotency key under its declared key profile; do not rewrite it. Encode the complete tuple with the contract's versioned, tagged, length-delimited representation. Do not concatenate components with a delimiter.

**Failure manifestation — identity:** If any component is missing, empty, malformed, unresolved, ambiguous, or unauthorized, reject before H admission. Do not substitute a default tenant, principal, tool, operation, or authority; do not infer a missing component from a mutable Session; and do not fall back to a shorter tuple. If the same raw key appears under another authority, tenant/scope, principal, tool, or operation kind, it is a different identity and must not disclose or mutate the first operation's receipt.

**Decision point — replay lookup:** Measure the replay horizon from the first successful H admission of the complete identity: the durable reservation commit that binds the tuple, request digest, and first Attempt ID. The owning policy must define a finite, enforceable horizon and authoritative time basis before admission. Compare the authoritative admission-relative time with `admitted_at + replay_horizon`.

- Before the horizon boundary, an exact full-tuple and same-digest retry resolves to the existing logical operation and receipt. It must not create a second logical operation or repeat the business side effect. Each transport retry receives a new Attempt ID.
- At or after the horizon boundary, the same complete tuple and key are outside the replay horizon.
- If the horizon is undefined, unverifiable, or has no authoritative time basis before admission, reject admission.

**Failure manifestation — replay horizon:**

- At or after expiry, reject the request as an expired idempotency identity. Do not treat it as a new event, fresh reservation, Duplicate eligible for result disclosure, or permission to repeat the side effect. A new logical operation requires a new idempotency key and a new logical operation identity.
- Changing the request digest does not revive an expired identity. For an existing identity within the horizon, a same-key/different-digest request is a conflict, not a second operation.
- If horizon enforcement or authoritative time becomes unavailable after admission, retain the reservation/tombstone and return a non-disclosing Unknown/Pending or policy-unavailable result until authoritative resolution is possible. Do not assume expiry, admit a new event under the same tuple/key, or infer that a missing receipt means the key is reusable.
- Retain replay-protection tombstone information for at least the full declared horizon. Expiry or deletion of response-body or payload data does not authorize reuse of the identity.

### 9.2 Failure classification and authority boundaries

| Condition | Decision point | Failure manifestation |
|---|---|---|
| Missing or invalid idempotency identity component | Before H admission | Fail-closed rejection; no reservation |
| Same complete identity and digest within horizon | H authoritative replay lookup | Resolve existing operation/receipt; no repeated side effect |
| Same complete identity but different digest | H replay lookup | Conflict; do not create a second operation |
| Same identity at or after replay horizon | H replay lookup | Reject expired identity; require a new key for a new logical operation |
| Horizon or authoritative time unavailable after admission | H replay resolution | Retain tombstone; return non-disclosing Unknown/Pending or policy-unavailable |
| Owner Snapshot is incomplete or its atomic publication cannot be proven | Snapshot publication or consumer verification | Reject; Unknown if outcome/evidence cannot be established |
| Fence proof is stale, invalid, or unknown | Per-use authoritative Fence verification | Reject dependent operation; never map to Valid |
| Capability absent or attestation does not match declaration | Before capability-dependent operation or Applied evidence acceptance | Reject with the applicable capability disposition |
| Timeout or process loss without stronger evidence | Relevant lifecycle/reconciliation boundary | Unknown; do not claim success or safe-to-repeat |

H protocol admission and replay resolution do not establish provider success, Storage domain-effect commit, or G Applied. Before protected replay disclosure, re-evaluate current I authorization and D Fence conditions as required by the H idempotency contract. Storage owns business mutation atomicity and commit evidence; G alone owns the Applied decision.

## 10. Open dependencies and validation

- Final-request Applied proof requires joint C/G/H/I agreement.
- Principal/ActorRef/ScopeRef and authenticated transport binding remain dependent on B/I/H decisions.
- Forget ACK classes must map to I's per-target completion vector.
- Cross-language schema and signature canonicalization require conformance vectors.
- Reconnect, replay, duplicate delivery, capability downgrade, and final-request mutation require fault tests.

The operational checks in this guide do not establish implementation or conformance by themselves. For each proposed rule, distinguish a documented decision from implementation evidence. In particular, do not claim that a candidate namespace, Owner Snapshot publication mechanism, capability declaration, replay horizon, or Applied proof has been implemented merely because this guide describes how to evaluate it.
