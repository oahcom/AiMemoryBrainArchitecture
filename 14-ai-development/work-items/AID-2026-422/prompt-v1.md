---
document_metadata:
  domain: ai-development
  role: reference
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
      last_verification_note: "This task input and its supplied repository measurements and probe results are operator-supplied; independent reproduction and review are not claimed."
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
    canonical_scope: "Design-decision task input for AID-2026-422: authorization at durable Event ingress, addressing issue #1134."
    canonical_scope_id: "ai-development/aid-2026-422-design-decision-prompt"
    canonical_scope_keywords:
      - "AID-2026-422"
      - "EventStore::accept"
      - "event ingress authorization"
      - "issue 1134"
      - "design decision task input"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# Task input — AID-2026-422

## Repository and work-item context

Repository: `oahcom/AiMemoryBrainArchitecture`

Work item: `AID-2026-422`

Class: `DOC/GOVERNANCE`

Risk: `R1`

Base branch: `main`

Base commit: `430cd6f730f2c92f1afc5ccfa794f13992f27a54`

Related issue: #1134 only.

Issue #1134 predates the policy effective date `2026-12-01T00:00:00Z`.
Its pull-request mapping classification is therefore
`LEGACY_UNDECLARED`, with evidence reference `N/A`.

The claim ledger already records AID-2026-422 against pull request
#1712. The claim reference
`refs/heads/aid-claims/AID-2026-422` already exists. Do not create,
propose, or modify a claim.

## Decision question

Determine the smallest architectural change that makes authorization
before durable Event acceptance meaningful as a general
acceptance-boundary invariant, and assess its migration cost.

Evaluate four candidate designs:

(a) Inject an authorization authority into acceptance.

(b) Guard only the existing brain-cli production ingress while leaving
the EventStore trait unchanged.

(c) Introduce a separate authorized acceptance method alongside the
existing unauthenticated accept method, deprecating the old method.

(d) Change the EventStore trait acceptance signature so authenticated
principal and authorization context are explicit parts of the
acceptance contract.

Evaluate each candidate against this invariant:

An Event must not become durably accepted unless the acceptance
operation has established that an authenticated principal is
authorized to emit into the relevant scope.

Structural validity, scope intersection, producer identity fields,
and idempotency are not substitutes for that authorization decision.

## Supplied current-behavior evidence

The supplied repository inspection identifies:

- `EventStore::accept` implementation in
  `crates/memory-event-store-sqlite/src/lib.rs:174-211` and
  `:326-399`.
- Production ingress in `crates/brain-cli/src/main.rs:543-576`.
- One measured EventStore implementation: `SqliteEventStore`.
- One measured non-test production ingress:
  `brain-cli`'s `accept_with_payload`.

The supplied implementation findings state that acceptance enforces:

1. A nonempty caller-supplied scope.
2. Valid `namespace_key` values for supplied scopes.
3. Nonempty required envelope string fields.
4. Nonempty `envelope.scope_refs` with valid namespace keys.
5. At least one exact equality match between an envelope scope and
   a caller-supplied scope.

This fifth condition is scope intersection, not authorization.

The acceptance implementation subsequently uses an immediate SQLite
transaction, checks idempotency using
`(producer_actor_ref, idempotency_key)`, and persists a new event,
pending processing state, and compile outbox entry before commit.

The supplied inspection reports that:

- `EventStore::accept` has no principal, role, capability,
  authorization decision, or authenticated caller identity in its
  signature.
- `EventEnvelope` contains no authorization proof.
- The SQLite implementation does not call `AuthorizationAuthority`,
  `validate_capability`, or another authorization mechanism.
- `PermissionDenied` is declared in two locations:
  `crates/memory-event-store/src/lib.rs:57` and
  `crates/memory-storage/src/lib.rs:13`; the supplied workspace-wide
  search found no construction or use of either declaration.
- `memory-authorization` is a workspace member without a dependent
  workspace crate; its `validate_capability` function is exercised
  only by its own tests.
- `brain-cli` constructs the envelope using
  `input.event.scope_refs` and passes that same value as caller-supplied
  scope.
- The payload extension repeats the intersection validation logic.

The supplied repository inspection reports 105 `read_*` call sites.

The exact number of additional test-only acceptance callers is
UNMEASURED.

## Supplied probe evidence

The operator supplied the command:

`cargo test -p memory-event-store-sqlite -- --nocapture`

Reported exit code: 0.

Reported test results:

- Library unit-test count increased from 27 to 28.
- All 28 library unit tests passed.
- Integration binaries reported 5, 2, and 6 passing tests.
- Doc-tests reported 0 tests.

Reported probe output:

```text
INTERSECTION_ONLY: accepted caller scope matching one of two declared scopes
DISJOINT_SCOPE: rejected with ScopeMismatch
PRODUCER_IDENTITY: two distinct producer_actor_ref values accepted into the same scope
PRODUCTION_SHAPE: accepted identical envelope.scope_refs and scope
```

Interpret these observations accurately:

- One matching scope can satisfy the current intersection check
  despite additional declared scopes.
- Disjoint scopes are rejected with `ScopeMismatch`.
- Different caller-supplied producer identities do not establish
  authenticated identity.
- Identical declared and caller-supplied scope sets satisfy the
  structural intersection check.

Do not claim that arbitrary disjoint scopes are accepted.

These probe results are operator-supplied. Independent reproduction
is not claimed.

## Required decision analysis

For each candidate, document:

- Its design and required inputs.
- What it guarantees.
- What it does not guarantee.
- Its migration and compatibility implications.
- Whether it establishes the invariant at the durable acceptance
  boundary.

The decision must distinguish the authorization mechanism from
the public acceptance contract.

It must assess whether authority injection alone provides a
trustworthy per-call principal identity.

It must assess why a guard at only one caller is not equivalent
to a trait-wide invariant.

It must assess why deprecating an unauthenticated method does not
eliminate a persistence bypass.

It must explain the distinction between changing an acceptance
contract and changing shared read contracts.

Report compilation cost separately from semantic migration cost.

Do not treat the 105 measured `read_*` call sites as automatically
affected by an acceptance-only trait change.

If a shared MemoryStorage contract exposes durable acceptance,
the contract exposing that operation must also require authorization
context. No alternate trait-level entry point may preserve the
unauthenticated path.

## Required deliverable

Produce a design decision record for AID-2026-422 that:

1. States the decision question and invariant.
2. Records the measured current behavior and supplied probe evidence.
3. Documents the authorization integration gap.
4. Evaluates all four candidate designs.
5. Selects the smallest general-purpose acceptance-boundary design.
6. Explains the signature-level consequence and migration cost.
7. Separates acceptance authorization from read authorization.
8. Lists unresolved protocol and implementation decisions.
9. Defines independently checkable acceptance criteria for a future
   implementation PR.
10. Explicitly states the issue status and implementation boundary.

The final decision must select candidate (d), implemented using
the authorization mechanism in candidate (a), if supported by the
supplied findings and invariant.

## Explicitly out of scope

This is a documentation-only design decision.

Do not:

- Implement the selected design.
- Change production source code.
- Change tests or test expectations.
- Change CI workflows.
- Claim that authorization is now enforced.
- Claim that the issue is resolved or closed.
- Claim that issue #1138 is resolved.
- Claim that read authorization is decided.
- Claim that the exact Rust types, authentication mechanism,
  capability format, or compatibility schedule have been selected.
- Invent measurements for unmeasured implementation effort,
  runtime cost, or additional test-only callers.
- Claim independent reproduction of operator-supplied results.
- Claim independent review or Owner acceptance.

Issue #1134 must remain OPEN.

## Existing decision record

The final design decision record already exists at:

`14-ai-development/work-items/AID-2026-422/design-decision-record.md`

It is the source of truth for the selected decision and all associated
claims. Do not rewrite, summarize differently, amend, or contradict it.

The record selects an authorization-aware `EventStore::accept`
contract backed by an injected authorization authority and trusted
per-call principal context.

The record does not implement the design and does not close issue
#1134.

This prompt snapshot records the task input. It is not a substitute
for the existing decision record.
