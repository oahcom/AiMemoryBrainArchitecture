---
document_metadata:
  domain: ai-development
  role: work-record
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
        - "14-ai-development/work-items/AID-2026-422/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "The probe results cited here are operator-supplied execution results; independent reproduction and review are not claimed."
    usage_status: Active
    modification_status: Active-Modified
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
    canonical_scope: "Design decision record for AID-2026-422: authorization at durable Event ingress."
    canonical_scope_id: "ai-development/aid-2026-422-design-decision"
    canonical_scope_keywords:
      - "AID-2026-422"
      - "EventStore::accept"
      - "event ingress authorization"
      - "issue 1134"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# AID-2026-422 — design decision record: authorization at event ingress

## 1. Decision question

What is the smallest change that makes durable Event ingress authorization meaningful, and what does it cost?

This record evaluates four candidate designs against one invariant:

**An Event must not become durably accepted unless the acceptance operation has established that an authenticated principal is authorized to emit into the relevant scope.**

Structural validity, scope intersection, producer identity fields, and idempotency are not substitutes for this authorization decision.

This is a documentation-only design decision. It does not implement the selected design, change production behavior, or close issue #1134.

## 2. Measured current behaviour

### 2.1 What `EventStore::accept` enforces

The measured implementation in `crates/memory-event-store-sqlite/src/lib.rs:174-211` and `:326-399` establishes the following:

1. The caller-supplied scope is nonempty.
2. Every supplied scope has a valid `namespace_key`.
3. Required envelope string fields are nonempty.
4. `envelope.scope_refs` is nonempty and its entries have valid `namespace_key` values.
5. At least one declared envelope scope exactly equals one caller-supplied scope.

The fifth condition is an equality-based intersection check. It does not require the complete declared scope set to be supplied.

After validation, acceptance uses an immediate SQLite transaction, checks idempotency using `(producer_actor_ref, idempotency_key)`, and persists a new event, pending processing state, and compile outbox entry before committing.

The distinction is:

- Scope intersection is enforced.
- Authorization of the caller to emit into the intersecting scope is not established.

### 2.2 Measured probe evidence

The probe `accept_authorizes_nothing_beyond_caller_declared_scope` was added only inside the existing SQLite implementation test module.

The command was:

`cargo test -p memory-event-store-sqlite -- --nocapture`

It exited with code 0. The library unit-test count increased from 27 to 28, and all 28 passed. The integration binaries reported 5, 2, and 6 passing tests respectively; doc-tests reported 0 tests.

The four observed probe lines were:

```text
INTERSECTION_ONLY: accepted caller scope matching one of two declared scopes
DISJOINT_SCOPE: rejected with ScopeMismatch
PRODUCER_IDENTITY: two distinct producer_actor_ref values accepted into the same scope
PRODUCTION_SHAPE: accepted identical envelope.scope_refs and scope
```

These observations establish:

| Probe | Measured result | Meaning |
|---|---|---|
| `INTERSECTION_ONLY` | Accepted | One matching caller scope is sufficient even when the envelope declares two scopes. |
| `DISJOINT_SCOPE` | Rejected with `ScopeMismatch` | Disjoint scopes are not accepted. |
| `PRODUCER_IDENTITY` | Accepted | Two different caller-supplied producer identities can both obtain acceptance in the same scope. |
| `PRODUCTION_SHAPE` | Accepted | Identical declared and caller-supplied scope sets satisfy the intersection check. |

The negative result is part of the finding: this probe does not demonstrate that arbitrary disjoint scopes are accepted.

### 2.3 Measured authorization integration gap

The following repository facts were established by the supplied probe report:

- `EventStore::accept` has no principal, role, capability, authorization decision, or authenticated caller identity in its signature.
- `EventEnvelope` contains no authorization proof.
- The SQLite implementation does not call `AuthorizationAuthority`, `validate_capability`, or another authorization mechanism.
- `PermissionDenied` is declared in two locations: `crates/memory-event-store/src/lib.rs:57` and `crates/memory-storage/src/lib.rs:13`. The workspace-wide search found no construction or use of either declaration.
- `memory-authorization` is a workspace member but has no dependent workspace crate. Its `validate_capability` function is exercised only by its own tests.
- The production ingress in `crates/brain-cli/src/main.rs:543-576` constructs the envelope using `input.event.scope_refs` and passes that same value as the caller-supplied `scope`.
- The payload extension repeats the same intersection validation logic.

Consequently, the production path compares the event's declared scope set with itself. This satisfies the structural intersection condition but does not establish an authenticated principal's entitlement.

`producer_actor_ref` is caller-supplied envelope data and is used in the idempotency identity. It is not an authenticated principal.

The measured repository shape is therefore one `EventStore` implementation (`SqliteEventStore`) and one non-test ingress (`brain-cli`'s `accept_with_payload`).

### 2.4 Relationship to tracked issues

Issue #1134 is explicitly titled around authorization before durable Event acceptance. The measured missing guarantee is the same defect: durable acceptance can occur without an authorization decision.

Issue #1138 concerns the broader missing Principal/I authorization proof on EventStore status and payload reads. It is related but outside the acceptance defect demonstrated by this probe.

**Issue #1134 remains OPEN.** This decision record neither resolves the implementation defect nor claims that the issue is closed.

## 3. Candidate designs

### (a) Inject an authority into acceptance

**Design**

Provide an `AuthorizationAuthority` to the acceptance implementation and derive the effective authorization scope from a trusted principal rather than treating the caller's declared scope as proof of entitlement.

Before beginning durable acceptance, the implementation must obtain and validate the authorization decision. The decision must bind the authenticated principal to the requested emission scope.

The authority must receive a trusted principal identity or authenticated context. Passing `producer_actor_ref` directly as the principal would not satisfy this requirement because that field is currently caller-controlled.

**What it guarantees**

If the trusted principal context is authenticated, the authority is consulted, and acceptance fails closed when authorization cannot be established, the implementation can enforce authorization before persistence.

Injecting the authority through store-instance state can preserve the existing method signature in a narrowly controlled deployment where the store instance is bound to a single trusted principal or authenticated security context.

**What it does not guarantee by itself**

An injected authority alone does not identify which principal is making an individual call when the store serves multiple principals.

A caller-supplied scope remains untrusted unless it is checked against the authority's decision.

A store-wide authority without a trustworthy per-call principal binding does not establish per-call authorization.

**Assessment**

This is the necessary authorization mechanism, but dependency injection alone is not a complete general-purpose acceptance contract. Its validity depends on how the principal reaches the authority and how that identity is authenticated.

### (b) Guard only `brain-cli`, leaving the trait unchanged

**Design**

Add authorization to the existing `brain-cli` ingress before it calls `accept_with_payload`.

The CLI obtains an authenticated principal context, validates the requested emission scope, and refuses the operation before invoking durable acceptance when authorization fails.

**What it guarantees**

It can protect the measured production ingress if every production invocation through that caller is subject to the guard.

It requires limited call-site changes because the measured repository has only one non-test production ingress.

**What it does not guarantee**

It protects one caller and leaves the `EventStore` trait boundary unguarded.

Any other caller able to invoke `accept` directly can bypass the CLI guard.

The SQLite implementation continues to accept calls without independently establishing authorization. The existing trait contract therefore remains insufficient to express the intended invariant.

**Assessment**

Rejected as the final design.

It is a possible transitional mitigation, but it does not make authorization an invariant of durable Event acceptance. It moves the security guarantee outside the acceptance boundary and depends on every caller maintaining the same discipline.

### (c) Add a new authorized method alongside `accept`, deprecating the old method

**Design**

Introduce a separate authorized acceptance method that requires authenticated principal and authorization context, while retaining the existing `accept` method for compatibility.

The production caller migrates to the new method. The old method is deprecated.

**What it guarantees**

The new method can establish authorization before persistence if it requires a trusted principal context and performs fail-closed validation.

It allows incremental migration without immediately removing the existing method.

**What it does not guarantee**

Deprecation does not prevent invocation.

As long as the old `accept` remains callable and continues to persist events without authorization, an unauthorized caller can bypass the new method.

The existence of an authorized method alongside an independently usable unauthorized method does not establish a trait-wide authorization invariant.

**Assessment**

Rejected as a final design unless the old method is also made to fail closed or is removed.

A new method can be useful as a migration stage, but it cannot be the final security boundary while the old unauthenticated path remains operational.

### (d) Change the `EventStore` trait signature

**Design**

Make authenticated principal and authorization context explicit parts of the acceptance contract.

The acceptance operation must receive sufficient trusted context to establish:

1. Which authenticated principal is requesting acceptance.
2. Which scope or scopes the principal is authorized to use.
3. Whether the requested emission is authorized.
4. Whether authorization succeeded before durable persistence begins.

The implementation uses an injected authorization authority to validate the supplied trusted context. Caller-controlled `producer_actor_ref` and `scope_refs` remain event data, not authorization evidence.

Signature sketch:

`accept(envelope, authorization_context) -> Result<Receipt, EventStoreError>`

The exact Rust types, authority interface, and ownership model remain implementation decisions.

**What it guarantees**

The trait contract itself requires authorization context for acceptance.

Every implementation and caller must satisfy the same acceptance contract rather than relying on a guard that exists only in `brain-cli`.

The SQLite implementation can reject unauthorized requests before opening the durable acceptance transaction.

The contract can be implemented fail-closed: missing, invalid, or denied authorization must prevent durable acceptance.

**What it does not guarantee automatically**

Changing a signature does not authenticate a principal by itself.

The principal source, authentication mechanism, authorization proof, and authority implementation must still be specified and implemented.

A caller that can fabricate an authorization context must not be treated as authenticated merely because the new parameter exists.

**Assessment**

<badge color="success">SELECTED</badge>

Select (d), implemented using the authority mechanism described in (a).

The reason is that the required invariant belongs at the durable acceptance boundary. The method contract must make it impossible to request acceptance through the ordinary trait API without supplying the context required for authorization.

Candidate (a) supplies the authorization mechanism; candidate (d) makes its use part of the public acceptance contract.

This combination provides a general per-call guarantee without relying on a single production caller or an implicit store-instance identity assumption.

## 4. Signature-level consequence and migration cost

### 4.1 Acceptance contract versus read contract

The measured defect concerns durable Event acceptance.

Changing `EventStore::accept` is sufficient to express an acceptance-specific authorization requirement if that method is declared directly by `EventStore`.

The supplied evidence does not establish that changing `MemoryStorage` is necessary for this ingress-only invariant. The two `PermissionDenied` declarations demonstrate that error variants exist; they do not establish that the acceptance method is inherited from `MemoryStorage`.

Accordingly, this decision does not expand the change to every `MemoryStorage` read operation merely because read authorization is also an architectural concern.

If implementation inspection establishes that the acceptance method is actually exposed through a shared `MemoryStorage` contract, the contract that exposes durable acceptance must also require authorization context. The authorization requirement cannot be bypassed through an alternate trait-level entry point.

The migration must preserve a single enforceable acceptance boundary. A separate authorized API that leaves an operational unauthenticated acceptance API is not an acceptable final state.

### 4.2 Cost of changing shared traits

The measured repository count for `read_*` call sites is **105**.

That number must not be confused with the acceptance migration cost.

An ingress-only change to `EventStore::accept` does not inherently require changing the signatures of 105 read call sites.

If the implementation instead changes a shared `MemoryStorage` trait in a way that requires authorization parameters on its read methods, the 105 `read_*` call sites become part of the migration scope. That is a materially larger change and is not justified by the #1134 acceptance finding alone.

Two costs must be reported separately:

- **Compilation cost:** updating declarations, implementations, mocks, adapters, and callers until the workspace builds against the new contract.
- **Semantic migration cost:** establishing the correct principal and authorization context at each affected operation, and verifying that the new context represents the actual caller rather than a fabricated or reused identity.

A mechanical signature update can make a workspace compile without making authorization meaningful.

### 4.3 Cheapest migration ordering

The cheapest safe ordering is:

1. Introduce the new authorization-aware acceptance contract.
2. Implement authority validation and fail-closed behavior in the SQLite acceptance implementation.
3. Migrate the single measured production ingress in `brain-cli` to supply authenticated authorization context.
4. Update tests and any additional implementations or callers identified by compilation and repository-wide search.
5. Remove the old unauthenticated acceptance method, or make it fail closed before it can persist anything.
6. Verify that no production or test-supported public entry point can still perform durable acceptance without authorization.

A new method may be introduced first as a migration aid, but it must not become the permanent design while the old method remains an effective bypass.

The measured single production ingress makes this migration practical. It does not eliminate the obligation to inspect and close all other direct acceptance paths.

The exact number of additional test-only callers requiring updates is **UNMEASURED**.

The exact implementation effort, number of changed files, and runtime cost are **UNMEASURED**.

## 5. Decisions deliberately left open

This record selects the acceptance-boundary contract, not the detailed authorization protocol.

The following questions remain undecided and must be addressed by the implementation design or a subsequent decision record.

1. **Principal identity source and authentication**

   Which component establishes the principal identity? How is the identity authenticated, and how is the authenticated context protected from caller substitution?

2. **Capability/token format**

   What capability or token format represents permission to emit? What fields bind the authorization proof to the principal, operation, scope, and relevant validity period?

3. **Read authorization and issue #1138**

   This decision covers durable Event acceptance only. It does not decide whether status, replay, or payload reads require Principal/I authorization, nor does it close issue #1138.

4. **Replay and backfill of previously accepted events**

   The decision does not determine whether already-accepted events lacking an authorization proof must be replayed, reauthorized, annotated, quarantined, or otherwise handled. Existing durable records must not be assumed to possess authorization evidence retrospectively.

5. **Multi-scope envelopes**

   The existing implementation accepts an envelope with multiple declared scopes when only one matching caller scope is supplied. This decision does not determine whether authorization must cover every declared scope, whether partial acceptance is allowed, or whether multi-scope envelopes must be rejected when the principal lacks entitlement to any declared scope.

   The implementation must explicitly define this behavior. Scope intersection alone must not be interpreted as authorization for the entire envelope.

6. **Backends other than SQLite**

   SQLite is the only measured `EventStore` implementation. The behavior and migration requirements of hypothetical or future backends are not measured. Any implementation of the revised contract must provide equivalent fail-closed authorization semantics.

7. **Performance of per-accept authority calls**

   The performance cost of invoking an authorization authority for every acceptance is **UNMEASURED**. This record does not authorize bypassing authorization for performance reasons. Caching, batching, or other optimization must preserve the same authorization invariant and be evaluated separately.

8. **Authentication and authorization failure semantics**

   The exact error mapping, audit events, retry behavior, and authority-unavailability behavior are not decided. The required security property is that inability to establish authorization cannot result in durable acceptance.

9. **Compatibility and deprecation policy**

   The exact release, compatibility, and removal schedule for the old acceptance API is not decided. Compatibility must not preserve a callable path that permits unauthorized durable acceptance.

## 6. Acceptance criteria for a future implementation PR

The following criteria are mandatory and independently checkable.

### AC-01 — Authorization is part of the acceptance contract

- The public acceptance contract requires authenticated authorization context.
- A repository search and API inspection show no remaining public durable acceptance entry point that silently treats caller-supplied scope or producer identity as authorization.
- A compile-time test or equivalent API-level check demonstrates that the old unauthenticated acceptance call cannot be used as an effective persistence path.

### AC-02 — Authorization precedes durable acceptance

- An authorized request can be accepted.
- A denied request returns an authorization failure.
- A test verifies that a denied request creates no durable event, pending processing state, or compile outbox entry.
- The test verifies the result after reopening the SQLite store, not only against in-memory state.

### AC-03 — Missing authorization fails closed

- A request without authenticated principal context is rejected.
- A request with missing, invalid, or unverifiable authorization evidence is rejected.
- A test verifies that none of these cases creates durable acceptance records.

### AC-04 — Caller-controlled producer identity is not authentication

- A test supplies different `producer_actor_ref` values without authenticated authorization context.
- Both requests are rejected, regardless of whether their scopes intersect.
- A valid authenticated context cannot be replaced by changing only `producer_actor_ref`.

### AC-05 — Scope intersection is not treated as authorization

- The existing disjoint-scope test continues to reject disjoint scopes with `ScopeMismatch`, or an explicitly documented authorization error where authorization evaluation precedes that check.
- A test demonstrates that matching one scope does not independently authorize an envelope containing additional unauthorized scopes.
- The selected multi-scope policy is documented and tested.
- Existing structural scope validation remains enforced.

### AC-06 — Production ingress uses the authorized contract

- `brain-cli` supplies authenticated authorization context through the new acceptance contract.
- The implementation does not derive principal identity from `input.event.scope_refs` or treat the envelope's `producer_actor_ref` as proof of authentication.
- An integration test demonstrates that an unauthorized CLI request cannot reach durable acceptance.

### AC-07 — Authority failure cannot result in persistence

- A test simulates an unavailable or failing authorization authority.
- Acceptance fails closed.
- No event, pending state, or compile outbox entry is committed.
- The test verifies the durable state after reopening the store.

### AC-08 — Idempotency remains consistent with authorization

- A test demonstrates that an unauthorized retry cannot obtain an acceptance receipt merely by reusing an existing producer identity and idempotency key.
- An authorized retry preserves the documented idempotency behavior.
- Authorization is checked before any new durable acceptance effect.

### AC-09 — No legacy bypass remains

- Repository-wide search identifies all acceptance call sites.
- No production caller can invoke an unauthenticated method that persists events.
- If a compatibility method remains, a test proves that it fails closed and cannot persist an event.
- Deprecation alone does not satisfy this criterion.

### AC-10 — Repository migration is complete

- All affected trait implementations, adapters, mocks, and callers compile.
- The full relevant workspace test suite passes.
- The PR reports the number of migrated acceptance call sites.
- If `MemoryStorage` signatures are changed, the PR separately reports the impact on the measured 105 `read_*` call sites and provides tests for the resulting semantics.
- A compilation-only migration is not accepted as evidence that authorization semantics are correct.

### AC-11 — Issue scope remains explicit

- The PR identifies issue #1134 as the tracked authorization-before-durable-acceptance defect.
- The implementation report distinguishes acceptance authorization from the separate read-path concerns associated with #1138.
- No claim is made that this acceptance change independently resolves #1138.
- Issue #1134 remains open until its actual implementation and governance acceptance requirements have been independently satisfied.

## 7. Final decision

The smallest change that makes event ingress authorization meaningful as a general acceptance-boundary invariant is an authorization-aware `EventStore::accept` contract, backed by an injected authorization authority and trusted per-call principal context.

The authority performs the authorization decision. The trait signature makes that decision a required part of durable acceptance.

A CLI-only guard is insufficient because it protects one caller rather than the trait boundary. An additional authorized method is insufficient while the old method remains callable and capable of persistence. Authority injection without a trusted per-call principal is insufficient for a general multi-principal store.

The measured production migration starts with one non-test ingress and one SQLite implementation. An acceptance-only trait change avoids unnecessarily expanding the #1134 fix into the 105 measured `read_*` call sites. If implementation inspection shows that the shared `MemoryStorage` contract exposes the acceptance operation, that exposure must also be changed; no shared entry point may preserve the unauthenticated path.

The implementation must establish authorization before durable acceptance, preserve fail-closed behavior, and eliminate the legacy bypass.

**Status: DESIGN DECISION RECORDED — IMPLEMENTATION NOT PERFORMED.**

**Issue #1134: OPEN.**

