---
document_metadata:
  domain: ai-development
  role: work-record
  steward: USER-PRINCIPAL-DELEGATED
  lifecycle:
    approval:
      decision_status: Approved
      approver: OWNER-PROXY
      decision_date: 2026-12-02
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Current-Version
      evidence_reference:
        - "Owner-proxy ruling: B4 Pilot #2, O1–O5"
        - "AIMB delivery base: 5958ff03824ca0424aba6557023164780b7f17c7"
        - "AID-2026-050 frozen prompt SHA-256: bdbcd3d2000aca753dcc9ab8a21bbec11270cc7d6c079b740c2244ff94ada338"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: 2026-12-02
      last_verification_note: "Repository facts and source identities are recorded from the supplied coordinator measurements and source references. This dossier records research and required tests; it does not claim that tests, CI, or cross-repository compatibility runs were executed."
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
      supersession_reason: null
    archival: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: "ai-development/work-item/AID-2026-050/evidence-dossier-v2"
    canonical_scope_keywords:
      - "AID-2026-050"
      - "B4 Pilot #2"
      - "BMCP"
      - "validate_bmcp_message"
      - "evidence dossier"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: "14-ai-development/work-items/AID-2026-050/evidence-dossier-v2.md"
    zh-CN: null
---

# Evidence Dossier v2 — B4 Pilot #2: `validate_bmcp_message`

**AIMB delivery base:** `5958ff03824ca0424aba6557023164780b7f17c7`  
**Work item:** `AID-2026-050`  
**Research status:** Design and source-state assessment; implementation and compatibility execution are not claimed.

## E1 — Scope and non-goals

### Target

Add one MCP tool, `validate_bmcp_message`, to `oahcom/AiMemoryBrainArchitecture`.

The tool accepts an object-valued `message` argument, dispatches on the contained `message_type`, reuses `bmcp_protocol::parse_dispatch`, and reports the validation state actually reached by the selected dispatch arm.

The current protocol dispatch inventory contains 22 message types. The implementation must report one of:

- `semantically_validated`
- `structurally_parsed`
- `root_discriminator_only`

### In scope

- Structural and applicable semantic validation through existing protocol dispatch.
- Required-field, type, enum, version-compatibility and invalid-message rejection where the selected validator implements those checks.
- Deterministic success and failure behavior.
- Regression coverage for all dispatch states and existing MCP tools.
- Exactly one additional catalog entry, subject to the owner authorization recorded in E8.

### Explicit non-goals

- Generic JSON Schema engine or schema migration.
- BMCP schema redesign or general generator refactoring.
- Transport, framing, session, handshake, persistence or lifecycle implementation.
- Modification, removal, folding or deprecation of existing MCP tools.
- New digest support for additional message types.
- C/H `COutcomeRecord` mapping.
- MA or SO-MCP source changes.
- Changes to the frozen prompt or its recorded hash.
- Any catalog change beyond the one authorized fourth tool and its computed integrity pin.

**Evidence pointers**

- `14-ai-development/adr/OWNER-DECISION-BMCP-MCP-DISPATCH-001.md` — original dispatch decision and scope.
- `14-ai-development/work-items/AID-2026-050/manifest.yaml:83-98` — authorization limits.
- `14-ai-development/work-items/AID-2026-050/prompt-v1.md` — frozen implementation scope and constraints.
- Delivery base: `5958ff03824ca0424aba6557023164780b7f17c7`.

## E2 — Current implementation state

### E2.1 BMCP server

At the delivery base, `crates/bmcp-server/src/lib.rs` publishes three tools:

1. `validate_applied_delivery_evidence`, argument `evidence`.
2. `digest_applied_delivery_evidence`, argument `evidence`.
3. `validate_unified_1_2_17_envelope`, argument `envelope`.

`validate_bmcp_message` is absent from the production crate at this base.

The unified tool has its own envelope validation path. It strict-parses the supplied envelope through `bmcp_protocol::strict_json::parse_strict`, then calls `validate_unified_1_2_17_envelope_report`. Its success result includes `conditionals_total` and `conditionals_evaluated`. Malformed JSON produces JSON-RPC `-32602`.

The catalog integrity pin is:

`b38579c88b7f0b95c50ceb0cde491524267a90dde46a22a30ed61d7401c2fbd8`

Three server test expectations contain byte-identical catalog literals. The production catalog digest is checked by `production_catalog_matches_approved_digest`.

Source identity at the delivery base:

- Path: `crates/bmcp-server/src/lib.rs`
- Blob SHA: `6765ddad602e2107642668f8433bdabf142d02b5`

### E2.2 BMCP protocol

`crates/bmcp-protocol/src/lib.rs` contains `parse_dispatch`. It dispatches the eleven `UNIFIED_1_2_17_MESSAGE_TYPES` through unified envelope validation, handles Applied Delivery Evidence, parses the Prepared Participant Receipt structurally, and identifies the remaining legacy types at root-discriminator level.

The dispatch error variants are:

- `InvalidJson`
- `RootNotObject`
- `MissingMessageType`
- `MessageTypeNotString`
- `UnknownMessageType`
- `InvalidEvidence`
- `InvalidStorageReceipt`
- `InvalidUnified1217`

Source identity at the delivery base:

- Path: `crates/bmcp-protocol/src/lib.rs`
- Blob SHA: `e02ebd5626353643d033791d615067de78516082`

### E2.3 Existing tests and inventory parity

The message-type inventory parity test is:

`crates/bmcp-protocol/tests/message_type_inventory_parity.rs`

Blob SHA:

`4446c961ebc8dccb10e13563ea2a9af1c52a3dcf`

It compares schema message types with generated branch specifications and the enumerated legacy uncovered types.

**Evidence pointers**

- `crates/bmcp-server/src/lib.rs` — production catalog, handler dispatch, catalog pin and server tests; blob SHA above.
- `crates/bmcp-protocol/src/lib.rs` — dispatch implementation and error variants; blob SHA above.
- `crates/bmcp-protocol/tests/message_type_inventory_parity.rs` — inventory parity; blob SHA above.

No implementation of the proposed fourth tool is present at the stated base.

## E3 — Schema and artifact inventory

The BMCP protocol inventory comprises:

- 36 JSON schema files.
- 22 message types.
- 11 unified 1.2.17 message types.
- 11 legacy message types.

The two version identifiers describe different layers and must not be conflated:

| Identifier | Meaning |
|---|---|
| BMCP artifact/schema revision `1.2.17` | Unified BMCP protocol artifact revision |
| Wire schema version `1.3.0` | Wire-level schema version |

The unified branch specifications are generated from:

`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json`

Generator:

`crates/bmcp-protocol/tools/gen_branch_specs.py`

Reproduction command:

```bash
python -X utf8 crates/bmcp-protocol/tools/gen_branch_specs.py
```

The generator's instruction is explicit: do not edit the generated Rust file by hand.

The inventory parity test has a hard-coded list of eleven legacy message types not covered by the unified generated branch table. This is an inventory assertion, not proof that those eleven all receive semantic validation. Current dispatch measurements distinguish one structural arm and nine root-only arms among the legacy paths.

**Evidence pointers**

- `08-bmcp-protocol/schemas/` — schema inventory and unified schema source.
- `crates/bmcp-protocol/tools/gen_branch_specs.py` — generator and reproduction command.
- `crates/bmcp-protocol/src/unified_1_2_17_specs.rs` — generated branch specifications.
- `crates/bmcp-protocol/tests/message_type_inventory_parity.rs` — schema/branch/legacy inventory parity.
- `crates/bmcp-protocol/src/lib.rs` — dispatch and version distinction.

## E4 — Validation-strength decision

A successful `validate_bmcp_message` response must include `validation_state`. It must describe the actual work performed by the selected dispatch arm, not a stronger interpretation inferred from the message name.

### E4.1 Current distribution

| State | Count | Required interpretation |
|---|---:|---|
| `semantically_validated` | 12 | Selected arm performs semantic validation |
| `structurally_parsed` | 1 | Selected arm parses the defined structure without claiming semantic validation |
| `root_discriminator_only` | 9 | Selected arm recognizes the discriminator only; body validation is not claimed |
| **Total** | **22** | All recognized message types |

The 12 semantic arms are the eleven `UNIFIED_1_2_17_MESSAGE_TYPES` plus `APPLIED_DELIVERY_EVIDENCE_RECORDED`.

The structural arm is:

- `Storage.PreparedParticipantReceipt`

The nine root-discriminator-only arms are:

1. `COC_PARTICIPANT_MANIFEST`
2. `I_JF10_TERMINAL_DECISION_OBSERVED`
3. `OWNER_ADMISSION_ENTRY`
4. `OWNER_ADMISSION_SNAPSHOT_ATTESTATION`
5. `OWNER_GATE_RELEASE_ATTESTATION`
6. `RECOVERY_CUTOFF_BATCH`
7. `RECOVERY_JOIN_PROOF`
8. `STORAGE_JF10_PARTICIPANT_RESOLVED`
9. `Storage.StorageResolutionProof`

### E4.2 Required success contract

```json
{
  "valid": true,
  "message_type": "<as received>",
  "validation_state": "semantically_validated"
}
```

The `validation_state` value must be exactly one of the three states above and must match the actual dispatch result.

A root-only arm may return a successful discriminator-recognition result, but that result must not be described as body validation or semantic validation.

### E4.3 Error mapping requirements

- Missing or non-string `message_type`: error result, `message_type: null`.
- Unknown string discriminator: error result containing the received discriminator.
- Known type rejected by its applicable validator: error result containing the received discriminator and an explanatory error.
- Unknown message types must not produce `-32601`.
- The new tool's malformed-message envelope must not change any existing tool's error behavior.

**Evidence pointers**

- `crates/bmcp-protocol/src/lib.rs` — `parse_dispatch`, dispatch states and `DispatchError`.
- `crates/bmcp-protocol/src/unified_1_2_17_specs.rs` — unified generated validation branches.
- `14-ai-development/work-items/AID-2026-050/prompt-v1.md` — frozen three-state reporting requirement.
- `14-ai-development/work-items/AID-2026-050/delivery-addendum-v1.md` — approved corrected AC1 and AC4.

## E5 — Compatibility matrix

Coordinator measurements using proxy-cleared HTTPS `git ls-remote` established the following `refs/heads/main` heads:

| Repository | Observed main SHA | Role | Compatibility evidence |
|---|---|---|---|
| `oahcom/AiMemoryBrainArchitecture` | `5958ff03824ca0424aba6557023164780b7f17c7` | AIMB | Delivery base |
| `oahcom/AiMemoryBrain` | `90e79d9f3285334fb1ffe52c2ed7736fde898b87` | MA | `REQUIRES_CROSS_REPO_MEASUREMENT` |
| `oahcom/chatgpt-session-ops` | `ebb5160c594437f34f0fa80eb025630eff4eb5e1` | SO-MCP | `REQUIRES_CROSS_REPO_MEASUREMENT` |

The B2/B3 runbook identifies `oahcom/AiMemoryBrain` as the MA repository of record. `oahcom/ai-memory-adapter` is a separate repository and is not MA for this work.

These SHAs are observed branch heads only. They are not verified Phase-5 acceptance baselines.

### E5.1 Required cross-repository evidence

| Target | Still required |
|---|---|
| MA — `oahcom/AiMemoryBrain` | Phase-5 acceptance baseline, compatibility artifact, dependency pin, accepted/rejected fixtures, exact test command and output |
| SO-MCP — `oahcom/chatgpt-session-ops` | Phase-5 acceptance baseline, compatibility artifact, integration/dependency pin, tool-call fixtures, lifecycle regression evidence and exact test output |

No compatibility pass is claimed for either repository. A repository head alone does not establish compatibility.

**Evidence pointers**

- Coordinator measurement: `git ls-remote` over proxy-cleared HTTPS, `refs/heads/main`, for the three repositories.
- B2/B3 runbook: `chatgpt-session-ops` archive, `scripts/accounts/acct3/replies/reply-6b0f9106-113238.md`, section `## 3. B4 — Pilot #2: AIMB validate_bmcp_message`.
- Runbook archive SHA-256: `5baa5d843ceb3d40d7edc52f279666b62b3af9569d18713f132da1c9b82f0ce6`.

## E6 — Test inventory, coverage gaps and negative test matrix

### E6.1 Existing test inventory

Server test names identified at the current source include:

- `production_catalog_matches_approved_digest`
- `enabled_matching_catalog_preserves_normal_method_responses`
- `disabled_policy_is_exactly_the_original_dispatch_path`
- `catalog_addition_is_rejected`
- `catalog_deletion_is_rejected`
- `catalog_modification_is_rejected`
- `integrity_error_preserves_integer_string_and_null_ids`
- `integrity_check_applies_to_initialize_and_tools_call_too`
- `disabled_policy_matches_all_pre_change_literal_outcomes`

The three catalog fixtures are embedded in `crates/bmcp-server/src/lib.rs` at the supplied source locations 1250, 1338 and 1345.

The protocol inventory parity test is:

`crates/bmcp-protocol/tests/message_type_inventory_parity.rs`

These are identified tests and source locations, not claims that the tests were executed in this research round.

### E6.2 Coverage gaps to close in implementation

1. No `validate_bmcp_message` implementation or direct test coverage exists at the delivery base.
2. Add accepted and rejected fixtures for all 22 message types.
3. Test all three validation states and assert that no arm overstates its validation.
4. Test missing, non-string and unknown discriminators.
5. Test malformed JSON and duplicate-key behavior at the nested-message boundary.
6. Establish outer JSON-RPC duplicate-key behavior from the actual request parser rather than assuming it.
7. Test unsupported schema and wire versions against the actual validators; root-only arms must not be represented as having version validation they do not perform.
8. Preserve byte-for-byte observable behavior of the three existing tools.
9. Verify catalog digest from production `tools_catalog()` bytes, not from a fixture.
10. Test deterministic results and property-order invariance.

### E6.3 Corrected negative test matrix

`N/A` means the request is rejected before a tool result with an `isError` field is produced. `REQUIRES_MEASUREMENT` identifies behavior that must be established against the actual outer request parser before the expected result is fixed.

| Case ID | Input | Expected `isError` | Expected payload | Criterion / failure defended |
|---|---|---|---|---|
| N01 | Missing `arguments.message` | N/A | JSON-RPC `-32602` | Required argument |
| N02 | `message: null` | true | `valid:false`, `message_type:null`, error | Root validation |
| N03 | `message: []` | true | `valid:false`, `message_type:null`, error | Root must be object |
| N04 | `message: "text"` | true | `valid:false`, `message_type:null`, error | Root must be object |
| N05 | Empty message object | true | `valid:false`, `message_type:null`, error | Missing discriminator |
| N06 | Missing `message_type` | true | `valid:false`, `message_type:null`, error | ADR discriminator contract |
| N07 | Null `message_type` | true | `valid:false`, `message_type:null`, error | ADR discriminator contract |
| N08 | Numeric `message_type` | true | `valid:false`, `message_type:null`, error | Non-string discriminator |
| N09 | Boolean `message_type` | true | `valid:false`, `message_type:null`, error | Non-string discriminator |
| N10 | Array `message_type` | true | `valid:false`, `message_type:null`, error | Non-string discriminator |
| N11 | Unknown string discriminator | true | `valid:false`, original discriminator, error; never `-32601` | ADR unknown-type contract |
| N12 | Invalid unified body | true | `valid:false`, original discriminator, error | Semantic rejection |
| N13 | Missing unified required field | true | `valid:false`, original discriminator, error | Required-field validation |
| N14 | Wrong unified field type | true | `valid:false`, original discriminator, error | Type validation |
| N15 | Wrong unified constant | true | `valid:false`, original discriminator, error | Constant validation |
| N16 | Invalid unified enum | true | `valid:false`, original discriminator, error | Enum validation |
| N17 | Undeclared unified field | true | `valid:false`, original discriminator, error | Closed-object validation |
| N18 | Missing conditionally required field | true | `valid:false`, original discriminator, error | Conditional validation |
| N19 | Present conditionally forbidden field | true | `valid:false`, original discriminator, error | Conditional validation |
| N20 | Invalid Applied Delivery Evidence | true | `valid:false`, original discriminator, error | Existing semantic validator |
| N21 | Invalid Prepared Participant Receipt | true | `valid:false`, original discriminator, error | Existing structural parser |
| N22 | Each of nine root-only types with valid JSON | false | `valid:true`, original discriminator, `root_discriminator_only` | Corrected AC4 count |
| N23 | Root-only type with invalid body but valid JSON | false | `valid:true`, original discriminator, `root_discriminator_only` | No overstatement of validation |
| N24 | Duplicate nested `message_type` key | true | Deterministic strict-JSON error | Strict JSON |
| N25 | Duplicate nested required-field key | true | Deterministic strict-JSON error | Strict JSON |
| N26 | Duplicate nested object key | true | Deterministic strict-JSON error | Strict JSON |
| N27 | Malformed outer JSON-RPC request | N/A | Request-level rejection | Request parsing boundary |
| N28 | Duplicate outer `arguments` key | REQUIRES_MEASUREMENT | Actual request-parser-defined rejection | Outer parser semantics |
| N29 | Duplicate outer `message` key | REQUIRES_MEASUREMENT | Actual request-parser-defined rejection | Outer parser semantics |
| N30 | Unsupported unified schema revision | true | `valid:false`, original discriminator, error | Version compatibility |
| N31 | Unsupported unified wire version | true | `valid:false`, original discriminator, error | Version compatibility |
| N32 | Valid Applied Delivery Evidence | false | `valid:true`, `semantically_validated` | Semantic-state preservation |
| N33 | Valid Prepared Participant Receipt | false | `valid:true`, `structurally_parsed` | Structural-state preservation |
| N34 | Each of eleven valid unified types | false | `valid:true`, `semantically_validated` | Corrected AC4 |
| N35 | Unknown tool name | N/A | JSON-RPC `-32602`, never `-32601` | Tool dispatch |
| N36 | New tool called with `evidence` only | N/A | JSON-RPC `-32602` | Argument isolation |
| N37 | New tool called with `message` and irrelevant `evidence` | Depends on message | Normal message result | Argument isolation |
| N38 | Existing evidence tool, valid fixture | false | Historical response unchanged | Existing-tool regression |
| N39 | Existing evidence tool, invalid fixture | Historical behavior | Historical response unchanged | Existing-tool regression |
| N40 | Existing digest tool, valid fixture | false | Historical digest unchanged | Existing-tool regression |
| N41 | Existing digest tool, invalid fixture | Historical behavior | Historical response unchanged | Existing-tool regression |
| N42 | Existing unified tool, valid fixture | false | Existing conditional-report envelope | Third-tool preservation |
| N43 | Existing unified tool, invalid body | true | Existing `valid:false` envelope | Third-tool preservation |
| N44 | Existing unified tool, malformed JSON | N/A | JSON-RPC `-32602` | Historical error behavior |
| N45 | Repeat each new-tool negative case | Same as original | Identical decoded payload | Determinism |
| N46 | Reorder message object properties | Same as original | Identical validation outcome | Determinism |
| N47 | Request digest for another message type | N/A | No additional digest tool | ADR digest boundary |

The version cases N30–N31 apply only where the selected validator actually checks the corresponding version. They must not be generalized to the nine root-only arms.

The duplicate outer-request cases N28–N29 remain measurement-dependent until the outer parser's behavior is verified. The matrix is a required test plan, not evidence of executed tests.

**Evidence pointers**

- `crates/bmcp-server/src/lib.rs:1250`, `:1338`, `:1345` — catalog literal test locations supplied for the current source.
- `crates/bmcp-server/src/lib.rs` — server test names and production catalog integrity check.
- `crates/bmcp-protocol/tests/message_type_inventory_parity.rs` — type inventory parity.
- `crates/bmcp-protocol/src/lib.rs` — dispatch errors and validation-state implementation.

## E7 — Gate inventory and required commands

The following commands are the identified local validation inventory. They are prescribed for the implementation and delivery stages; this dossier does not claim they have been executed or passed.

### E7.1 Formatting, compilation and tests

```bash
cargo fmt --all -- --check
cargo check --workspace --all-targets
cargo test -p bmcp-protocol
cargo test -p bmcp-server
cargo test --workspace --all-targets --no-fail-fast
```

### E7.2 Protocol and release-policy checks

```bash
python3 08-bmcp-protocol/scripts/check_protocol_index.py
python3 08-bmcp-protocol/scripts/check_version_release_policy.py
```

### E7.3 Public API and dependency-layering checks

```bash
python3 scripts/ci/public_api_snapshot.py --self-test
python3 scripts/ci/public_api_snapshot.py --mode check

python3 scripts/ci/check_crate_layering.py --self-test
python3 scripts/ci/check_crate_layering.py --mode ratchet --report target/dependency-check.json
```

### E7.4 Traceability

```bash
python3 scripts/check_traceability.py --index-only
```

### E7.5 Additional required evidence

- Run `production_catalog_matches_approved_digest` against the actual production catalog.
- Recompute the new digest from production `tools_catalog()` bytes.
- Update and verify all three byte-identical catalog test expectations.
- Execute the full candidate PR CI and capture all required check results.
- Obtain MA and SO-MCP compatibility artifacts and their exact test outputs.
- Obtain Independent Verifier approval.
- Pass the Convergence gate.
- Obtain L3 `APPROVE`.

The repository requires 19 CI contexts. The exact live context names and outcomes must be taken from the candidate PR check results, not inferred from this dossier.

No local command, CI run, cross-repository compatibility test, Independent Verifier result, Convergence result, or L3 approval is represented here as completed.

**Evidence pointers**

- `crates/bmcp-server/src/lib.rs` — catalog digest test and three catalog literals.
- `scripts/ci/` — public API, layering and governance check scripts.
- `08-bmcp-protocol/scripts/` — protocol index and release-policy scripts.
- `scripts/check_traceability.py` — traceability command target.
- B4 runbook archive, section 3 — required delivery and gate context.

## E8 — Frozen-contract impact and authorization chain

### E8.1 Original ADR

`14-ai-development/adr/OWNER-DECISION-BMCP-MCP-DISPATCH-001.md` froze exactly one additional tool named `validate_bmcp_message`, with argument `message` and dispatch discriminator `message_type`.

It also established the no-per-message-type-tool rule, the no-new-digest rule, and the prohibition on returning `-32601` for unknown message types.

Its historical "third tool" ordinal predates the currently published unified envelope tool.

### E8.2 Frozen AID-2026-050 prompt

- Path: `14-ai-development/work-items/AID-2026-050/prompt-v1.md`
- Prompt ID: `AID-2026-050-PROMPT`
- Version: `v1`
- Recorded SHA-256: `bdbcd3d2000aca753dcc9ab8a21bbec11270cc7d6c079b740c2244ff94ada338`
- Prompt blob SHA: `13058407d9b069bc61fad3d2e1aba0e324192fe8`
- Original base: `6212ec754a4e718595e677f03e41594c478644f6`

The prompt's historical measurements were one semantic arm, one structural arm and twenty root-only arms. Its AC1 calls the new tool the third tool; its AC4 uses the twenty-type count.

The prompt requires the three-state validation envelope and prohibits overclaiming validation strength. It also prohibits a generic schema engine and modifications to existing evidence tools.

The prompt remains frozen and byte-identical. Its recorded SHA-256 must not change.

### E8.3 Delivery addendum

The owner-proxy ruling O2 is `ACCEPT WITH AMENDMENTS`.

The approved addendum supersedes only stale delivery measurements and affected acceptance criteria:

- AC1: third tool becomes fourth tool.
- AC4: twenty root-only types become nine.
- All eleven unified types report `semantically_validated`.
- `APPLIED_DELIVERY_EVIDENCE_RECORDED` remains `semantically_validated`.
- `Storage.PreparedParticipantReceipt` remains `structurally_parsed`.
- The three-state `validation_state` requirement remains.
- Unknown message types must not return `-32601`.
- No new malformed-message envelope may alter the three existing tools' error behavior.
- The original frozen prompt and its recorded SHA-256 remain unchanged.
- The addendum has its own committed authorization record.

Companion document:

`14-ai-development/work-items/AID-2026-050/delivery-addendum-v1.md`

### E8.4 Owner-proxy rulings O1–O5

The owner-proxy rulings dated 2026-12-02 establish:

| Ruling | Decision | Operative effect |
|---|---|---|
| O1 | ACCEPT WITH AMENDMENTS | Adopt `AID-2026-050`; create no second AID; accept the historical claim-mechanism exception |
| O2 | ACCEPT WITH AMENDMENTS | Approve the corrected delivery addendum, preserving the frozen prompt |
| O3 | ACCEPT | Authorize exactly one fourth tool and the production-derived catalog digest update |
| O4 | ACCEPT | Coexistence; preserve the unified envelope tool and its contract |
| O5 | ACCEPT WITH AMENDMENTS | Commit the B4 continuation/adoption record before implementation begins |

#### O1 historical registration evidence

The work item was originally registered by:

- Commit: `9544ebf0931ee302d7f19a50fc9e26df6eb43e59`
- Date: `2026-11-23`
- PR: `#737`
- Manifest blob: `c675f89c3adf762fbcf043f93752110c586b4eee`
- Prompt blob: `13058407d9b069bc61fad3d2e1aba0e324192fe8`
- Recorded prompt SHA-256: `bdbcd3d2000aca753dcc9ab8a21bbec11270cc7d6c079b740c2244ff94ada338`

The work-item directory is present in the delivery base tree.

The create-only claim mechanism begins at `AID-2026-389`; `AID-2026-050` predates it. The checker does not require a claim ref for an identifier already present in the base tree (`scripts/ci/check_work_item_claims.py:846,864`).

The absence is an accepted historical exception; no `RENEWED` event, replacement claim or manufactured claim is authorized.

#### O3 catalog authorization

Exactly one new tool entry is authorized:

- `validate_bmcp_message`
- Required argument `message`, type object.
- Dispatch on contained `message_type`.
- Reuse `parse_dispatch`.
- Preserve the three existing tools byte-identically.
- Recompute `APPROVED_TOOLS_CATALOG_SHA256` from production `tools_catalog()` bytes, never from a fixture or guessed value.
- Update the three byte-identical catalog test expectations.
- Make no other catalog change.

Old digest:

`b38579c88b7f0b95c50ceb0cde491524267a90dde46a22a30ed61d7401c2fbd8`

New digest:

`COMPUTED AFTER IMPLEMENTATION FROM PRODUCTION tools_catalog() BYTES`

#### O4 coexistence

The new tool is additive. `validate_unified_1_2_17_envelope` remains published with:

- Its `envelope` argument.
- Its `conditionals_*` success fields.
- Its `-32602` invalid-JSON behavior.

The catalog contains four tools after the authorized addition.

#### O5 continuation record

The continuation/adoption record is committed before implementation begins:

`14-ai-development/work-items/AID-2026-050/b4-pilot-2-continuation-adoption-record.md`

It supplements the original registration and does not recreate it.

### E8.5 Companion-document and blob-reference convention

The addendum and continuation record are companion documents in the same delivery as this dossier and the owner-ruling record.

Their paths are:

- `14-ai-development/work-items/AID-2026-050/delivery-addendum-v1.md`
- `14-ai-development/work-items/AID-2026-050/b4-pilot-2-continuation-adoption-record.md`

The owner-ruling record is:

`14-ai-development/work-items/AID-2026-050/b4-pilot-2-owner-ruling-record.md`

All four documents are delivered in the same carrier PR. To avoid circular self-reference, in-document companion citations identify the path and common carrier PR number. The exact blob SHAs are recorded in the PR body and merge commit message after the blobs exist.

### E8.6 Commit and registry boundary

The approved delivery ordering is two commits on one branch and one carrier PR:

1. Commit 1: continuation/adoption record, delivery addendum, this dossier, and owner-ruling record.
2. Commit 2: implementation and tests, only after commit 1 exists.

Separate PRs are not required. The ordered commits preserve the authorization-before-implementation boundary while keeping the documents and implementation under one review and merge record.

At commit 1, do not change the existing `AID-2026-050` INDEX row. Its `DISPATCHED — registration only; no implementation exists yet` status and `NOT_STARTED` review remain accurate before implementation delivery.

After carrier merge, refresh the existing row's Status and Review cells using repository-defined status vocabulary and only facts that have actually become true. Do not mark review complete before the required review has completed.

Do not edit `manifest.yaml`. It is schema-gated; the new continuation record and addendum supplement the original registration without changing it.

**Evidence pointers**

- ADR: `14-ai-development/adr/OWNER-DECISION-BMCP-MCP-DISPATCH-001.md`.
- Frozen prompt: `14-ai-development/work-items/AID-2026-050/prompt-v1.md`.
- Manifest authorization: `14-ai-development/work-items/AID-2026-050/manifest.yaml:83-98`.
- Claim checker: `scripts/ci/check_work_item_claims.py:846,864`.
- Addendum: `14-ai-development/work-items/AID-2026-050/delivery-addendum-v1.md`.
- Continuation record: `14-ai-development/work-items/AID-2026-050/b4-pilot-2-continuation-adoption-record.md`.
- B4 runbook: `chatgpt-session-ops` archive, `scripts/accounts/acct3/replies/reply-6b0f9106-113238.md`, section `## 3. B4 — Pilot #2: AIMB validate_bmcp_message`; SHA-256 `5baa5d843ceb3d40d7edc52f279666b62b3af9569d18713f132da1c9b82f0ce6`; not Git-tracked.

## E9 — Open questions and NO-GO conditions

### E9.1 Open evidence items

| ID | Open item | Required closure evidence |
|---|---|---|
| E9-01 | Implementation correctness | Candidate implementation and complete accepted/rejected regression output |
| E9-02 | Outer duplicate-key behavior | Actual outer parser behavior and tests for N28–N29 |
| E9-03 | Version rejection coverage | Version-specific fixtures proving only applicable validators claim version checks |
| E9-04 | Catalog integrity | Production `tools_catalog()` digest, updated pin and all three updated catalog expectations |
| E9-05 | MA compatibility | Phase-5 baseline, compatibility artifact, dependency pin, fixtures and test output from `oahcom/AiMemoryBrain` |
| E9-06 | SO-MCP compatibility | Phase-5 baseline, compatibility artifact, integration pin, fixtures and test output from `oahcom/chatgpt-session-ops` |
| E9-07 | Full CI | Live candidate PR results for all 19 required contexts |
| E9-08 | Independent verification | Independent Verifier report and PASS |
| E9-09 | Convergence | Convergence gate PASS |
| E9-10 | L3 decision | Explicit L3 `APPROVE` |

### E9.2 NO-GO conditions

Do not begin implementation before the four-document authorization commit exists.

Do not proceed if:
- The adopted identity is changed or a second AID is created.
- The frozen prompt or recorded prompt SHA-256 is modified.
- The approved addendum is not committed as a distinct authorization artifact.
- The continuation record is absent or does not preserve the historical-exception ruling.
- The implementation changes any of the three existing tools.
- The unified envelope tool is folded, removed or deprecated.
- More than one catalog entry is added or the digest is not computed from production catalog bytes.
- A root-only type is reported as semantically validated.
- One of the eleven unified types is not reported as `semantically_validated`.
- Unknown message types return `-32601`.
- The implementation introduces a prohibited schema engine, migration, transport or persistence change.
- Any required test or gate fails.
- MA or SO-MCP compatibility is claimed without its Phase-5 compatibility artifacts and test evidence.

Do not merge unless:
- All 19 required AIMB CI contexts pass.
- Protocol validation and regression tests pass.
- BMCP 1.2.17 compatibility passes.
- MA compatibility passes with measured artifacts.
- SO-MCP compatibility passes with measured artifacts.
- Independent Verifier approves.
- Convergence gate passes.
- L3 records `APPROVE`.

### E9.3 Research disposition

The current AIMB source state, dispatch inventory, validation-strength distribution, frozen-contract conflict, and bounded catalog change are sufficiently identified for the authorized delivery design.

This dossier does not assert that implementation has begun, that any test or CI command has passed, or that MA or SO-MCP compatibility has been established.

The remaining execution gates are evidence-producing work. Until those results exist, compatibility and merge readiness remain unproven.
