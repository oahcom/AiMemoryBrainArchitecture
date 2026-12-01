---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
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

# AID-2026-570 executed prompt (v1)

You are the sole author of the BMCP server JSON-RPC envelope behaviour for `crates/bmcp-server`.

Objective: make the server's wire behaviour match JSON-RPC 2.0 and MCP 2024-11-05/2025-06-18 for four envelope cases, with executable proof, and change nothing else.

Required behaviour:

1. A request without an `id` is a notification and MUST NOT be answered — not with a result, not with an error. MCP's `notifications/initialized` is the common case; a notification for an unknown method is the adversarial case.
2. A body that is not valid JSON is a parse error: answer `{"jsonrpc":"2.0","id":null,"error":{"code":-32700,...}}` instead of closing the connection silently.
3. A request with an `id` but no string `method` is an invalid request: answer `-32600` with the id echoed back.
4. `ping` answers with an empty result object, and `initialize` echoes the client's `protocolVersion` only when the server implements it; otherwise it answers `2024-11-05` so the downgrade is visible rather than implied.

Constraints:

- Only `crates/bmcp-server` may change. No new workflow, no gate or branch-protection edit, no change to `bmcp-protocol`.
- Keep every existing behaviour that a current test pins: unknown method stays `-32601`, malformed `tools/call` params stay `-32602`, deadline probe behaviour stays `Unknown`.
- Delete no test. Extend `rt_scenarios.rs` only to keep its exhaustive match compiling.
- Every new rule needs a test that fails when the rule is removed.

Deliverable: `crates/bmcp-server/src/lib.rs` plus `crates/bmcp-server/tests/jsonrpc_conformance.rs`, green under `cargo fmt --all -- --check`, `cargo test --workspace --no-fail-fast`, and `cargo clippy --all-targets -- -D warnings`.
