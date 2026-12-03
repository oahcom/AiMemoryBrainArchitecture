---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-03"
      last_verification_note: null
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# AID-2026-974 Session Evidence — RT-16 cross-tenant search/read fail-closed

Base: `origin/main` @ `58751fb0b7bc2e568493f9e1282acea4b9588e1c`.
Gate: `scripts/ci/rt_gates.json` RT-16 (fault_injection, issue #2186).

## 1. Collision check before any edit

- `#2440` (`fix/2186-taint-dto-explicit-bits`) MERGED at 2026-12-03T05:13:37Z; its
  `TaintSetDto::from_bits` surface is already in `main`.
- `#2561` (`test/rt-16-cross-tenant-auth`) MERGED at 2026-12-03T10:45:00Z. It
  added `crates/bmcp-server/tests/rt_16_cross_tenant_authorization.rs` with four
  spoofing cases. That file exists on the base commit, so this change *extends*
  it instead of adding a competing file.
- No open PR edits `crates/bmcp-server/src/{tool_catalog,memory_read}.rs` or the
  RT-16 test file at the time of this rebase.

## 2. The gap, reproduced before the fix

`authorize()` compared `principal_class`, `scope` and `capability` only. The two
handlers passed the caller tenant into the port request, but nothing compared
the tenant of the resource that came back, so a backend that resolves by
candidate id alone could hand tenant-b content to a tenant-a caller.

Red run on `origin/main` before this branch's fix (same `authorize`/handler code
path; the four files this change touches are byte-identical between that run and
the base commit):

```text
test cross_tenant_read_is_rejected_with_a_tenant_specific_error ... FAILED
thread 'cross_tenant_read_is_rejected_with_a_tenant_specific_error' panicked at
crates\bmcp-server\tests\rt_16_cross_tenant_authorization.rs:131:5:
assertion `left == right` failed: the call must be reported as a tool error:
{"id":1601,"jsonrpc":"2.0","result":{"content":[{"text":"{\"candidate_id\":\"candidate-owned-by-tenant-b\",\"content\":\"tenant-b-secret-payload\",...\"trust\":\"Trusted\"...}","type":"text"}],"isError":false}}
  left: Bool(false)
 right: true
test result: FAILED. 2 passed; 1 failed
```

The failure is the leak itself: `isError:false` and the tenant-b payload in the
response, not a style mismatch.

## 3. A/B/C judgment (the core of this round)

**C — a `pub` change is required.** Evidence:

- A fails. `authorize()` is `crates/bmcp-server/src/tool_catalog.rs:287-324`:
  its only inputs are `descriptor` and `caller`; it never sees a resource.
  The handlers (`tool_catalog.rs:552` and `:613`) do hold the caller tenant and
  already pass it into the request (`tool_catalog.rs:581-588` and `:640-647`),
  but their only handle on storage is `&dyn MemoryReadPort`
  (`crates/bmcp-server/src/memory_read.rs:201-211`), and the response DTOs
  (`memory_read.rs:115-127`, `:139-151` before this change) carried no ownership
  field. So the call site holds the caller tenant but **not** the resource
  tenant: there is nothing to compare.
- B fails. A `dyn` value cannot reach an inherent `pub(crate)` helper, so an
  ownership lookup must either be a new method on the public `MemoryReadPort`
  trait (a public-surface change) or an ownership field on the returned DTO.
  A defaulted trait method can only return `None` (deny every read, breaking the
  RT-15 success path) or trust the caller (fail-open); neither is acceptable.
- Therefore C is the minimal honest fix: one ownership field per response DTO
  plus a comparison in the handler. Two `pub` struct fields change; no
  `pub fn` signature and no dependency changes. Only
  `bmcp-server__{default,all-features}.txt` are regenerated (+4 lines each).

## 4. What changed

- `crates/bmcp-server/src/memory_read.rs`: `MemoryCandidateDto` and
  `ReadVerifiedResponse` gain `pub tenant_id: String`, documented as
  adapter-populated authoritative ownership; `to_json()` is unchanged, so the
  tool output shape does not move.
- `crates/bmcp-server/src/tool_catalog.rs`: `ToolError::TenantMismatch` plus
  `code()`; `authorize()` refuses a blank caller tenant on identity-gated
  tools; both memory handlers compare the returned ownership with the caller
  tenant before serializing, and search rejects the whole result on any
  mismatch.
- `crates/bmcp-server/src/memory_read_tests.rs`: the two fixture constructors
  carry `tenant_id: "test-tenant"`, matching `test_authenticated`.
- `crates/bmcp-server/tests/rt_16_cross_tenant_authorization.rs`: the four
  merged spoofing cases are kept, and three fault-injection cases are added:
  cross-tenant refusal, same-tenant exact values, and missing-tenant rejection.
- `scripts/ci/api-snapshot/bmcp-server__{default,all-features}.txt`: regenerated
  with the same generator (0.53.0, nightly-2026-11-30, target
  `x86_64-unknown-linux-gnu`); only these two files are taken.

## 5. Green run and the three cases

```text
$ cargo test -p bmcp-server --test rt_16_cross_tenant_authorization
running 7 tests
test rt_16_cross_tenant_spoofing_never_reaches_port ... ok
test rt_16_argument_tenant_and_principal_spoofing_is_rejected ... ok
test rt_16_missing_or_invalid_credentials_fail_closed ... ok
test rt_16_missing_scope_or_capability_fails_closed ... ok
test rt_16_cross_tenant_resource_is_rejected_without_disclosure ... ok
test rt_16_same_tenant_resource_is_returned_with_exact_facts ... ok
test rt_16_missing_tenant_is_rejected_at_the_transport_boundary ... ok
test result: ok. 7 passed; 0 failed; 0 ignored
```

- Case 1 asserts `TenantMismatch` for both search and read, and that the
  response text contains neither the tenant-b candidate id nor
  `tenant-b-secret-payload`.
- Case 2 asserts the exact positive values: `candidate_id`, `content`,
  `trust`, `provenance.source_subject`, and that `tenant_id` never appears in
  the tool output.
- Case 3 asserts `Unauthenticated` for an identity whose verified claims have
  no tenant. It covers the transport boundary only; it does **not** exercise
  dispatch with an empty-tenant `AuthenticatedCaller` (that value cannot be
  constructed through the public surface).

## 6. Mutation check

Disabling only the two ownership comparisons and re-running the RT-16 target
makes case 1 fail again with `isError:false` while the other cases stay green;
restoring the comparisons returns 7/7. The test therefore proves the fix, not
the fixture.

## 7. Gates (exact head of this branch)

```text
cargo test -p bmcp-server                                  exit 0 (7 rt_16 cases passed)
cargo test --workspace --no-fail-fast                      exit 0
cargo clippy -p bmcp-server --all-targets -- -D warnings   exit 0
cargo fmt --all --check                                    exit 0
```
