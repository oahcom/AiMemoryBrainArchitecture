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

Base: `origin/main` @ `e556db4f9416b88e580931d102a886b7f9047ddf`.
Gate: `scripts/ci/rt_gates.json` RT-16 (fault_injection, issue #2186).

## 1. Collision check before any edit

GraphQL `pullRequests(states: OPEN)` over the repository: no open pull request
touched `crates/bmcp-server/src/tool_catalog.rs` or `crates/bmcp-server/tests/rt_16_*`.
`#2440` (`fix/2186-taint-dto-explicit-bits`) was the one PR editing
`crates/bmcp-server/src/memory_read.rs`; it has since MERGED (its
`TaintSetDto::from_bits` surface is already in `main`), so the two files this
change touches carry no competing hunk.

## 2. The gap, reproduced before the fix

`authorize()` compared `principal_class`, `scope` and `capability` only. The
two handlers passed the caller tenant into the port request, but nothing
compared the tenant of the resource that came back, so a backend that resolves
by candidate id alone could hand tenant-b content to a tenant-a caller.

Red run on `main` @ `ccf78a534f` (same code path as the final base):

```text
$ cargo test -p bmcp-server --test rt_16_cross_tenant_authorization
running 3 tests
test missing_tenant_claim_is_rejected ... ok
test same_tenant_read_returns_the_resource ... ok
test cross_tenant_read_is_rejected_with_a_tenant_specific_error ... FAILED
thread 'cross_tenant_read_is_rejected_with_a_tenant_specific_error' panicked at
crates\bmcp-server\tests\rt_16_cross_tenant_authorization.rs:134:5:
assertion `left == right` failed: the call must be reported as a tool error:
{"id":1601,"jsonrpc":"2.0","result":{"content":[{"text":"{\"candidate_id\":\"candidate-owned-by-tenant-b\",\"content\":\"tenant-b-secret-payload\",...\"trust\":\"Trusted\"...}","type":"text"}],"isError":false}}
  left: Bool(false)
 right: true
test result: FAILED. 2 passed; 1 failed
```

The failure is the leak itself: `isError:false` and the tenant-b payload in the
response, not a style mismatch.

## 3. Why the zero-public-surface alternative does not exist

Owner required excluding "ask the storage/authorization port for the resource's
owning tenant" before changing `pub`. Checked against the code:

- `crates/bmcp-server/src/tool_catalog.rs:568` and `:616` build the port
  request from `caller.tenant_id()`; the tenant travels *into* the port.
- The handler's only handle on storage is `&dyn MemoryReadPort`
  (`crates/bmcp-server/src/memory_read.rs:180-190`). A `dyn` value cannot reach
  an inherent `pub(crate)` helper, so an ownership lookup must be a new method
  on the public trait — a public-surface change.
- A defaulted trait method can only return `None` (deny every read, breaking
  the existing RT-15 success path) or trust the caller (fail-open). Neither is
  acceptable.
- `ReadVerifiedResponse` and `MemoryCandidateDto` carried no ownership field,
  so after the port call the server still had no evidence to compare.

Conclusion: the minimal honest fix is one ownership field per response DTO plus
a comparison in the handler. Two `pub` struct fields change; no `pub fn`
signature and no dependency changes.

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
- `crates/bmcp-server/tests/rt_16_cross_tenant_authorization.rs`: the RT-16
  acceptance test.
- `scripts/ci/api-snapshot/bmcp-server__{default,all-features}.txt`: regenerated
  with `python -X utf8 scripts/ci/public_api_snapshot.py --mode update`; only
  the two bmcp-server files are taken (4 added lines each, 2 structs x 2 alias
  paths). The other crates' goldens were already stale on `main` for unrelated
  lanes and are left untouched.
- `scripts/ci/rt_gates.json`: the RT-16 `registered_pending` reason now says
  the test is implemented but has no recorded CI run; the gate stays `Pending`
  and is not claimed PASSED.

## 5. Green run and the three cases

```text
$ cargo test -p bmcp-server --test rt_16_cross_tenant_authorization
running 3 tests
test missing_tenant_claim_is_rejected_at_the_transport_boundary ... ok
test cross_tenant_search_and_read_fail_closed_with_tenant_mismatch ... ok
test same_tenant_search_and_read_succeed ... ok
test result: ok. 3 passed; 0 failed; 0 ignored
```

- Case 1 asserts `TenantMismatch` for both search and read, and that the
  response text contains neither the tenant-b candidate id nor the tenant-b
  content.
- Case 2 asserts the exact positive values: `candidate_id`, `content`,
  `trust`, `provenance.source_subject`, `provenance.signature_status`, both
  taint bits, and that `tenant_id` never appears in the tool output.
- Case 3 asserts `Unauthenticated` for an identity whose verified claims have
  no tenant. It covers the transport boundary only; it does not exercise
  dispatch with an empty-tenant `AuthenticatedCaller` (that value cannot be
  constructed through the public surface).

## 6. Mutation check

Disabling only the two ownership comparisons (`if false && ...`) and re-running
the RT-16 target makes case 1 fail again with `isError:false` while cases 2 and
3 stay green; restoring the comparisons returns 3/3. The test therefore proves
the fix, not the fixture.

## 7. Gates (exact head of this branch)

```text
cargo test -p bmcp-server                                  exit 0 (rt_16: 3 passed)
cargo test --workspace --no-fail-fast                      exit 0 (144 ok, 0 failed)
cargo clippy -p bmcp-server --all-targets -- -D warnings   exit 0
cargo fmt --all --check                                    exit 0
python -X utf8 scripts/ci/public_api_snapshot.py --mode check   PASS (26 snapshots)
```
