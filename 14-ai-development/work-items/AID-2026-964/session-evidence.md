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

# Session evidence — AID-2026-964

Base: `origin/main` = `b1518d48c8f764a9b9b688a17f40a27777cf6a6c`.
Branch: `lane-revert/bmcp-wire`.
Subject commit: `c43013cf7620737b3e98b38d88218431b265a9f4` (`#2326`).

## 1. Independent re-verification of the four claims

All four hold. Line numbers are read at `c43013cf76`, which is what the regression looked like when
it merged; the same lines are still present on the base commit for every path except the two that the
transport-authentication feature rewrote (see §2).

### Claim 1 — the three tools were demoted from Phase 1 to Phase 2. **HOLDS.**

`crates/bmcp-server/src/tool_catalog.rs:68-100` declared the three descriptors with
`phase: ToolPhase::Phase2`:

```rust
 68: const VALIDATE_EVIDENCE: ToolDescriptor = ToolDescriptor {
 69:     name: "validate_applied_delivery_evidence",
 73:     phase: ToolPhase::Phase2,
 80: const DIGEST_EVIDENCE: ToolDescriptor = ToolDescriptor {
 81:     name: "digest_applied_delivery_evidence",
 84:     phase: ToolPhase::Phase2,
 91: const VALIDATE_ENVELOPE: ToolDescriptor = ToolDescriptor {
 92:     name: "validate_unified_1_2_17_envelope",
 95:     phase: ToolPhase::Phase2,
```

The `tools/list` projection filtered on Phase 1 (`:115-119`) and the production gate turned a call
into `UnavailableInPhase` (`:270-273`):

```rust
270:     // Production dispatch never invokes Phase 2 handlers.
271:     if descriptor.phase != ToolPhase::Phase1 {
272:         return Err(ToolError::UnavailableInPhase);
```

The Phase 1 set was `protocol.diagnostics` (`:38`), `memory.search_candidates` (`:49`) and
`memory.read_verified` (`:61`), and both memory handlers returned `NotWired` unconditionally
(`:309-313`), so `tools/list` advertised three tools of which two could never answer.

### Claim 2 — `dispatch(&name, None)` dropped `arguments`. **HOLDS.**

`crates/bmcp-server/src/lib.rs:409` was the only call site:

```rust
409:     match tool_catalog::dispatch(&name, None) {
```

The callee had no payload parameter and hard-coded `None`
(`crates/bmcp-server/src/tool_catalog.rs:264-277`):

```rust
264: pub(crate) fn dispatch(
265:     name: &str,
266:     caller: Option<&AuthenticatedCaller>,
267: ) -> Result<ToolTextResult, ToolError> {
...
276:     dispatch_descriptor(descriptor, caller, None)
```

`params` was parsed for `name` only (`lib.rs:404-407`); `"arguments"` was never read. The pre-`#2326`
code did read it — `git show c43013cf76^:crates/bmcp-server/src/lib.rs`, line 475:

```rust
475:         object_value(params, "arguments").and_then(|arguments| object_value(arguments, "evidence"));
...
479:         None => return invalid_params(id, "tools/call requires arguments.evidence"),
```

with `arguments.envelope` handled at lines 430-435 and 443.

### Claim 3 — `APPROVED_TOOLS_CATALOG_SHA256` was re-pinned by the commit the pin protects. **HOLDS.**

`crates/bmcp-server/src/lib.rs:391-392` at the regression:

```rust
391: const APPROVED_TOOLS_CATALOG_SHA256: &str =
392:     "0e1ab8fc6ac5a09ddaa0d5148cf13c187051ba64a60d2dc6cd1e9537836e47b6";
```

At `c43013cf76^` the same constant is
`b38579c88b7f0b95c50ceb0cde491524267a90dde46a22a30ed61d7401c2fbd8`, and that value is what
`14-ai-development/work-items/AID-2026-927/manifest.yaml:71` (`approved_tools_catalog_sha256`) and
`AID-2026-927/session-evidence.md:179,186` record as the reviewed digest of the 681-byte
`tools_catalog()` payload. The commit therefore changed the value under test together with the bytes
it protects.

### Claim 4 — conflict with `OWNER-DECISION-BMCP-MCP-DISPATCH-001`. **HOLDS, with a wording correction.**

The operative clause is §6 item 5, `14-ai-development/adr/OWNER-DECISION-BMCP-MCP-DISPATCH-001.md:137`:

```
137: 5. `validate_applied_delivery_evidence` and `digest_applied_delivery_evidence` behave byte-identically to `0527ecf6` — this decision may not change them.
```

Demoting those two tools to Phase 2 changed their observable answer from
`{"valid":false,"error":"UnknownField(...)"}` to `{"error":"UnavailableInPhase"}`, which is not
byte-identical, so §6.5 is violated.

Correction to the claim as stated: the ADR does **not** require the *catalog* to be byte-identical to
`0527ecf6`. Line 110 says "This decision freezes no bytes on the wire"; line 64 measures the binding as
"exactly two tools"; line 81 records `MCP server tools | 2`. The byte-identity obligation attaches to
the two evidence tools' behaviour. The conclusion is unchanged, but the reason is §6.5, and this
record does not invent a catalog-hash clause.

## 2. Decision: FIX_FORWARD, not REVERT

On base `2f793f4758` the revert applied cleanly. `main` then moved to `b1518d48c8` and the
transport-authentication feature (`crates/bmcp-server/src/transport_auth.rs`, plus rewrites of
`lib.rs` and `tool_catalog.rs`) landed on top of the regression. Re-attempted on the new base:

```
$ git revert --no-commit c43013cf76
Auto-merging crates/bmcp-server/src/lib.rs
CONFLICT (content): Merge conflict in crates/bmcp-server/src/lib.rs
CONFLICT (modify/delete): crates/bmcp-server/src/tool_catalog.rs deleted in parent of
c43013cf76 and modified in HEAD. Version HEAD of crates/bmcp-server/src/tool_catalog.rs left in tree.
```

So the decision rule in the task selects `FIX_FORWARD`: the revert no longer applies cleanly. The fix
restores the four behaviours without dropping the transport-authentication contract:

1. `crates/bmcp-server/src/tool_catalog.rs`: the `ToolPhase` machinery is deleted rather than
   inverted. It existed only to hide the three evidence tools, and with them listed again no Phase 2
   descriptor is left to carry it. `ToolError::UnavailableInPhase` goes with it.
2. `ToolDescriptor` gains `listed: bool`. The three evidence descriptors are `listed: true`; the
   identity-gated `protocol.diagnostics`, `memory.search_candidates` and `memory.read_verified` are
   `listed: false` but remain dispatchable, which is what keeps the transport-authentication contract
   and its tests intact.
3. `tools_catalog_json()` replaces `phase1_tools_json()` and emits the listed descriptors **without**
   the outer array brackets — the shape the approved digest was computed over. `lib.rs` adds the
   brackets at the response boundary, exactly as the pre-`#2326` code did.
4. `dispatch(name, caller, payload)` forwards the caller's bytes; `lib.rs` extracts
   `arguments.evidence` / `arguments.envelope` and passes them through unchanged, so duplicate keys and
   key order are not normalised by a re-serialisation.
5. `APPROVED_TOOLS_CATALOG_SHA256` returns to `b38579c8…`, and
   `production_catalog_matches_catalog_generated_digest` now also asserts the constant equals the
   generated payload, so a future change cannot move the bytes and the pin in one commit unnoticed.

`crates/bmcp-server/src/protocol_parity_tests.rs` is deleted: its two tests
(`phase1_catalog_contains_only_the_three_frozen_tools`, `phase2_tools_are_not_callable_in_phase1`)
asserted the regression itself. The pre-`#2326` integration tests that assert the approved surface
(`tests/protocol_parity.rs`, `tests/tool_dispatch.rs`, `tests/unified_1_2_17_dispatch.rs`,
`tests/unified_1_2_17_tool.rs`, `crates/brain-cli/tests/e2e_vs_01_bmcp_ingress.rs`) are restored.

## 3. Verification

All commands run in `D:\code\_aimb_2326` with
`PATH=C:\Users\Administrator\AppData\Local\Microsoft\WinGet\Packages\BrechtSanders.WinLibs.POSIX.UCRT_Microsoft.Winget.Source_8wekyb3d8bbwe\mingw64\bin;…`
and `CARGO_TARGET_DIR=D:\code\_aimb_2326\target`. No WSL is used anywhere.

| command | exit | result |
|---|---:|---|
| `git revert --no-commit c43013cf76` on `b1518d48c8` | 1 | conflict on `lib.rs` and `tool_catalog.rs` → FIX_FORWARD |
| `cargo fmt --all -- --check` | 0 | no output |
| `cargo clippy -p bmcp-server -p bmcp-protocol --all-targets -- -D warnings` | 0 | no warnings |
| `cargo test -p bmcp-protocol -p bmcp-server --no-fail-fast` | 0 | every binary `ok`, `0 failed` |
| `python -X utf8 scripts\ci\check_crate_layering.py` | 0 | `RESULT: PASS` |
| live `tools/list` + `tools/call` under `BMCP_TOOLS_LIST_HASH_ENFORCE=1` | 0 | see below |

### Tool-surface snapshot (`tools/list` actual response)

`target\debug\bmcp-server.exe --bind 127.0.0.1:45744` with `BMCP_TOOLS_LIST_HASH_ENFORCE=1`. The
integrity gate compares `tools_catalog()` against `APPROVED_TOOLS_CATALOG_SHA256`; a mismatch answers
`-32000 "Tool list integrity check failed"`.

```
REQ {"jsonrpc":"2.0","id":2,"method":"tools/list"}
RESP {"jsonrpc":"2.0","id":2,"result":{"tools":[{"name":"validate_applied_delivery_evidence",…},{"name":"digest_applied_delivery_evidence",…},{"name":"validate_unified_1_2_17_envelope",…}]}}

REQ tools/call validate_applied_delivery_evidence {"evidence":{"a":1}}
RESP {"jsonrpc":"2.0","id":3,"result":{"content":[{"type":"text","text":"{\"valid\":false,\"error\":\"UnknownField(\\\"a\\\")\"}"}],"isError":false}}

REQ tools/call digest_applied_delivery_evidence {"evidence":{"a":1}}
RESP {"jsonrpc":"2.0","id":4,"result":{"content":[{"type":"text","text":"{\"valid\":false,\"error\":\"UnknownField(\\\"a\\\")\"}"}],"isError":true}}

REQ tools/call validate_unified_1_2_17_envelope {"envelope":{"message_type":"X"}}
RESP {"jsonrpc":"2.0","id":5,"result":{"content":[{"type":"text","text":"{\"valid\":false,\"error\":\"unknown message_type: X\"}"}],"isError":true}}

REQ tools/call memory.search_candidates {"query":"x"}   (no transport credential)
RESP {"jsonrpc":"2.0","id":6,"result":{"content":[{"type":"text","text":"{\"error\":\"Unauthenticated\"}"}],"isError":true}}
```

Four independent facts in that capture: the three tools are listed again; `arguments` reaches the
parser again (`UnknownField("a")` can only be produced from the supplied object — a dropped-arguments
dispatch answers `NotWired`, a Phase 2 dispatch answers `UnavailableInPhase`); the approved digest
matches, because otherwise the first request would have been `-32000`; and the transport-authentication
gate still fails closed for an anonymous caller.

## 4. Boundaries

Not asserted here: Exact-Head CI, independent review, Owner acceptance, and any claim about
`validate_bmcp_message`, which neither `#2326` nor this change implements. The change restores the
surface the ADR measures; it does not advance the ADR's §6 acceptance criteria.
