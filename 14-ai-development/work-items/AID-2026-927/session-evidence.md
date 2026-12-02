---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-927/prompt-v1.md"
        - "14-ai-development/work-items/AID-2026-927/manifest.yaml"
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-927 — Session Evidence

## Decision

Implement an opt-in integrity check for the BMCP `tools/list` catalog at the `bmcp-server` tool-registration layer.

The enforcement switch is `BMCP_TOOLS_LIST_HASH_ENFORCE`. Enforcement is enabled only when the environment variable is exactly `"1"`. When enabled, the server compares the SHA-256 digest of the runtime catalog against the approved digest:

`b38579c88b7f0b95c50ceb0cde491524267a90dde46a22a30ed61d7401c2fbd8`

A mismatch is rejected with JSON-RPC error code `-32000` and message `Tool list integrity check failed`. The request ID is preserved.

The hash object is defined as the exact UTF-8 byte sequence returned by `tools_catalog()`. It excludes the outer square brackets, any JSON-RPC envelope, and any other framing. No whitespace folding, Unicode normalization, or tool-order reordering is performed.

This is a bounded implementation of the `tools/list` drift portion of R12 §3.5 V4. It is not a claim that the other threat vectors have been mitigated or that the complete V4 attack surface has been closed.

## Repository Baseline

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Branch: `feat/r12-slice-tools-list-hash`
- Base branch: `main`
- Base commit (`origin/main`): `818b700c93204d2b46ff1e95c2aea1269d21cfef`

Reported diffstat:

| File | Change |
|---|---:|
| `crates/bmcp-server/src/lib.rs` | +442 / -10 |
| `crates/bmcp-server/src/main.rs` | +7 / -1 |
| `crates/bmcp-server/Cargo.toml` | +1 / -0 |
| `Cargo.lock` | +1 / -0 |
| Work-item documents | new |

`bmcp-server` now directly depends on `sha2 = "0.10"`. The resolved `sha2 0.10.9` package was already present in `Cargo.lock` and already used as a direct dependency by four other workspace crates. No new package version is introduced; `Cargo.lock` gains one dependency edge on the existing `bmcp-server` package entry.

## Existing Tools Catalog

The production catalog is returned by `tools_catalog()` as three JSON tool objects concatenated without an enclosing JSON array. The returned byte sequence is 681 bytes.

The three registered tools are:

1. `validate_applied_delivery_evidence`
   - Description: `Parse and validate an AppliedDeliveryEvidence record; returns validity and its p0 digest.`
2. `digest_applied_delivery_evidence`
   - Description: `Compute the p0 digest of a valid AppliedDeliveryEvidence record.`
3. `validate_unified_1_2_17_envelope`
   - Description: `Validate a unified 1.2.17 protocol envelope.`

The two evidence tools expose an object input schema with an `evidence` object property and require `evidence`. The envelope tool exposes an object input schema with an `envelope` object property and requires `envelope`.

The approved digest applies to the 681-byte catalog payload, not to a serialized JSON array around that payload.

## Public API Compatibility

The existing public entry point remains available with its original signature:

```rust
impl RunningServer {
    pub fn start(config: ServerConfig) -> Result<Self, StartError>
}
```

It now delegates to the new entry point with enforcement disabled.

The only new public API is:

```rust
impl RunningServer {
    pub fn start_with_tools_list_hash_enforcement(
        config: ServerConfig,
        enforce: bool,
    ) -> Result<Self, StartError>
}
```

No existing `pub fn`, `pub struct`, or `pub enum` signature or field was changed. The additional implementation items are private:

- `APPROVED_TOOLS_CATALOG_SHA256`
- `handle_request_body_with_policy()`
- `handle_request_body_with_catalog()`
- `handle_request_body_with_deadline_and_catalog()`

The public API change is therefore additive: the existing `RunningServer::start(config)` call remains source-compatible.

## Disabled-Mode Equivalence

Two different forms of evidence were collected and must not be conflated.

### Delegation proof

`disabled_policy_is_exactly_the_original_dispatch_path` compares `handle_request_body_with_policy(..., false)` against `handle_request_body_with_deadline(...)` for 13 inputs.

This verifies that the disabled policy delegates to the existing request-dispatch path. It is a delegation-equivalence test; by itself, it does not establish that the new path's results are byte-for-byte identical to every pre-change result.

### Pre-change literal-output proof

`disabled_policy_matches_all_pre_change_literal_outcomes` compares 15 cases against literal expected outcomes captured from the pre-change behavior.

The assertions include exact `RequestOutcome` values and exact `reason` strings for `Unknown` and `Rejected` outcomes.

This is the direct evidence of pre-change behavioral equivalence: the new disabled path is compared against the pre-change literal outcomes rather than only against another current function.

The 15-case literal-output test is the evidence for逐字等价 (exact literal equivalence). The delegation test is supplementary evidence and is not a substitute for it.

## Enabled-Mode Negative Tests

The enabled-mode tests verify rejection when the runtime catalog differs from the approved catalog.

| Test | Mutation or condition | Expected result |
|---|---|---|
| `catalog_addition_is_rejected` | Append an additional tool | JSON-RPC error `-32000` |
| `catalog_deletion_is_rejected` | Remove the second tool | JSON-RPC error `-32000` |
| `catalog_modification_is_rejected` | Change a tool description | JSON-RPC error `-32000` |
| `integrity_error_preserves_integer_string_and_null_ids` | Use integer, string, and null request IDs | Each response preserves its request ID |
| `integrity_check_applies_to_initialize_and_tools_call_too` | Send `initialize` and `tools/call` with a mismatched catalog | Both requests are rejected |

The matching-catalog test, `enabled_matching_catalog_preserves_normal_method_responses`, compares the enabled and disabled `RequestOutcome` values for `initialize`, `tools/list`, and `tools/call` when the catalog matches the approved digest.

The integrity error is:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "error": {
    "code": -32000,
    "message": "Tool list integrity check failed"
  }
}
```

The example illustrates the error shape; the implementation preserves the actual request ID, including integer, string, and null IDs.

## SHA-256 Verification

Production hashing uses the repository's existing `sha2 = "0.10"` dependency, specifically `Sha256::digest(catalog_bytes)`. The `bmcp-server` crate now uses the same SHA-256 implementation family already used directly by `bmcp-protocol`, `brain-cli`, `memory-compiler`, and `memory-event-store-sqlite`. This removes the repository-local handwritten implementation and avoids maintaining two SHA-256 implementations in this codebase.

The four FIPS-vector tests remain:

| Test | Input | Expected digest prefix / suffix |
|---|---|---|
| `sha256_empty_string_vector` | Empty string | `e3b0c442…b855` |
| `sha256_abc_vector` | `abc` | `ba7816bf…15ad` |
| `sha256_448_bit_vector` | FIPS 448-bit message | `248d6a61…06c1` |
| `sha256_million_a_vector` | 1,000,000 `a` bytes | `cdc76e5c…2cd0` |

These tests now verify the digest output and lowercase hexadecimal formatting produced by `sha2 0.10` for the four standard inputs. They do not test a repository-local SHA-256 algorithm, because that implementation has been removed.

The production catalog test, `production_catalog_matches_approved_digest`, verifies that `Sha256::digest(tools_catalog().as_bytes())`, encoded as lowercase hexadecimal, equals the approved constant.

The approved digest is:

```text
b38579c88b7f0b95c50ceb0cde491524267a90dde46a22a30ed61d7401c2fbd8
```

The hash input remains the exact 681-byte UTF-8 payload returned by `tools_catalog()`, without outer array brackets. The 683-byte representation that includes `[` and `]` has a different digest:

| Hash input | Length | SHA-256 |
|---|---:|---|
| `tools_catalog()` return value, without outer array brackets | 681 bytes | `b38579c88b7f0b95c50ceb0cde491524267a90dde46a22a30ed61d7401c2fbd8` |
| Same payload with outer `[` and `]` | 683 bytes | `74c02482b018733bef342523f601e826c7617fb0d79473de274287b096b193d1` |

The 683-byte digest is not the hash object selected for this slice.

The previous temporary-crate recomputation is historical evidence only. It is not presented as an independent implementation check of the current production path, because production now uses the same `sha2` crate.

## Rollback Drill

The executable used for the drill was:

```text
target/debug/bmcp-server.exe --bind 127.0.0.1:0
```

For each environment-variable setting, the server received four requests:

1. `initialize`
2. `tools/list`
3. `tools/call` without `params`
4. An unknown method

The complete response bytes were compared against the run with `BMCP_TOOLS_LIST_HASH_ENFORCE` unset.

Observed comparisons:

```text
BMCP_TOOLS_LIST_HASH_ENFORCE=1    == 未设置   → True
BMCP_TOOLS_LIST_HASH_ENFORCE=0    == 未设置   → True
BMCP_TOOLS_LIST_HASH_ENFORCE=true == 未设置   → True
```

The unset-variable run returned the following four responses:

```json
{"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"2024-11-05","capabilities":{"tools":{"listChanged":false}},"serverInfo":{"name":"bmcp-server","version":"0.1.0"}}}
{"jsonrpc":"2.0","id":2,"result":{"tools":[{"name":"validate_applied_delivery_evidence","description":"Parse and validate an AppliedDeliveryEvidence record; returns validity and its p0 digest.","inputSchema":{"type":"object","properties":{"evidence":{"type":"object"}},"required":["evidence"]}},{"name":"digest_applied_delivery_evidence","description":"Compute the p0 digest of a valid AppliedDeliveryEvidence record.","inputSchema":{"type":"object","properties":{"evidence":{"type":"object"}},"required":["evidence"]}}]}}
{"jsonrpc":"2.0","id":7,"error":{"code":-32602,"message":"tools/call requires params"}}
{"jsonrpc":"2.0","id":10,"error":{"code":-32601,"message":"Method not found"}}
```

All three tested environment-variable values produced the same complete response bytes as the unset-variable run for those four requests.

This drill verifies the observed disabled behavior for the tested requests and values. It does not establish that an external actor cannot change the environment before process startup or otherwise influence process configuration.

## Threat Coverage

R12 §3.5 defines six threat vectors. This slice addresses only the catalog-drift aspect of V4.

| Vector | Threat | Coverage in this slice |
|---|---|---|
| V1 | Unauthenticated `tools/call` | Not covered. This slice does not authenticate callers or bind calls to a trusted principal. |
| V2 | Forged provenance | Not covered. This slice does not validate provenance authenticity or enforce provenance-required admission. |
| V3 | Tool/document/URL memory refeed | Not covered. This slice does not isolate untrusted content or control memory refeed. |
| V4 | `tools/list` drift | **Partially covered.** A mismatch between the runtime catalog bytes and the approved digest is rejected. Tool implementation code is not bound to the catalog; the approval side is not independently bound to the digest; and no principal is established. |
| V5 | Cross-namespace aggregation | Not covered. This slice does not introduce tenant/namespace-bound capabilities or namespace filtering. |
| V6 | Replay/idempotency-key forgery | Not covered. This slice does not introduce message nonce uniqueness or replay protection. |

The V4 coverage is specifically the comparison of the catalog byte sequence against a fixed approved SHA-256 digest. It does not prove that a tool implementation still corresponds to its advertised description, that the approval process is trustworthy, or that an authenticated principal authorized the catalog.

### Unselected mitigation slices

The following five slices were not selected for this implementation:

1. **Principal binding (`BMCP_BIND_PRINCIPAL`)**  
   The current integration does not provide a trusted identity source that can establish the caller principal. Adding a principal field without a trustworthy source would not provide meaningful principal binding.

2. **Audit logging (`BMCP_AUDIT_LOG`)**  
   The current path lacks both principal association and an established audit-logging layer. Logging without a trustworthy principal association would not provide the required attribution.

3. **Read-only mode (`--bmcp-readonly`)**  
   The current server exposes only three read-only tools. With no write tool in this tool set, a read-only switch cannot demonstrate the intended property of rejecting writes while preserving valid reads; it would not exercise the required write-admission distinction.

4. **Provenance-required writes (`BMCP_REQUIRE_PROVENANCE`)**  
   The current implementation cannot demonstrate that all write entry points share one admission path. A provenance check at a single path would not establish uniform enforcement across every write entry point.

5. **Strict namespace filtering (`BMCP_STRICT_NAMESPACE_FILTER`)**  
   There is no production tenant/namespace data model to support this slice. `memory-context/src/lib.rs:118-132` does not establish such a production model, and the production-code search for `namespace` returned zero matches.

These exclusions are scope decisions, not claims that the corresponding threats are absent.

## Commands and Results

The following commands were executed:

| Command | Result |
|---|---|
| `cargo test -p bmcp-server` | Exit 0; 57 passed, 0 failed |
| `cargo fmt --all -- --check` | Exit 0 |
| `cargo clippy -p bmcp-server --all-targets -- -D warnings` | Exit 0 |

Test breakdown for `cargo test -p bmcp-server`:

| Test target | Passed |
|---|---:|
| `unittests src/lib.rs` | 16 |
| `unittests src/main.rs` | 0 |
| `tests/protocol_parity.rs` | 4 |
| `tests/rt_scenarios.rs` | 14 |
| `tests/tool_dispatch.rs` | 13 |
| `tests/unified_1_2_17_dispatch.rs` | 6 |
| `tests/unified_1_2_17_tool.rs` | 4 |
| **Total** | **57** |

The 13 new unit tests are contained in `crates/bmcp-server/src/lib.rs`, in `#[cfg(test)] mod tools_list_hash_tests`.

The reported diffstat contains only:

- `crates/bmcp-server/src/lib.rs`: +442/-10
- `crates/bmcp-server/src/main.rs`: +7/-1
- `crates/bmcp-server/Cargo.toml`: +1/-0
- `Cargo.lock`: +1/-0

`sha2 = "0.10"` was added as a direct dependency of `bmcp-server`. The resolved `sha2 0.10.9` package was already present in `Cargo.lock`, so the lock file gains only the dependency edge on the existing `bmcp-server` package entry.

## Residual Risks

- **Hashing dependency and supply-chain risk:** The server delegates SHA-256 computation to `sha2 = "0.10"` rather than maintaining a repository-local implementation. This removes the maintenance burden of a second handwritten SHA-256 implementation; it does not eliminate dependency or supply-chain risk. The dependency version is already present in `Cargo.lock` and already used directly by four other workspace crates. The four FIPS-vector tests verify the crate output for the selected inputs, but they are not an independent audit of the crate implementation.

- **Environment-variable control:** Enforcement is selected through `BMCP_TOOLS_LIST_HASH_ENFORCE`. The environment is external to the server process and can be changed outside the process, including before process startup. The application-level check does not make this configuration source immutable.

- **Matching-catalog indistinguishability:** When the catalog matches the approved digest, enabled and disabled operation is intentionally indistinguishable for normal method responses. This is a design requirement: enforcement should reject a mismatch, not alter normal behavior when the approved catalog is present.

- **Catalog-to-implementation binding:** The digest covers the catalog bytes only. It does not bind the implementation behind each tool name to the advertised tool definition.

- **Approval-side integrity:** This slice does not establish an independent trusted approval mechanism for the expected digest. The approval-side value is not bound to a principal or signed approval record by this change.

- **No principal identity:** The request path does not gain a trusted principal identity through this slice. Consequently, this change does not provide principal-based authorization or attribution.

- **Other R12 vectors:** V1, V2, V3, V5, and V6 remain outside this slice, as do the uncovered aspects of V4.

## Final Disposition

**IMPLEMENTED, TESTED, NOT MERGED**

The catalog-integrity implementation, with hashing delegated to `sha2 = "0.10"` (`Sha256::digest`), was rebased onto `origin/main` at `818b700c93204d2b46ff1e95c2aea1269d21cfef`. On that rebased head, `cargo test -p bmcp-server` reported 57 passed and 0 failed, `cargo fmt --all -- --check` exited 0, and `cargo clippy -p bmcp-server --all-targets -- -D warnings` exited 0. The four FIPS-vector tests were retained and now assert the `sha2` crate output; no test was deleted when the repository-local SHA-256 implementation was removed.

This disposition records the state of this slice only. It does not claim comprehensive R12 threat coverage or imply that the change has been merged.
