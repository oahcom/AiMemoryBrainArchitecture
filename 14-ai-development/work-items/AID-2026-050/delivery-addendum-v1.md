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
        - "Owner-proxy ruling: B4 Pilot #2, O2 — ACCEPT WITH AMENDMENTS"
        - "AID-2026-050 frozen prompt SHA-256: bdbcd3d2000aca753dcc9ab8a21bbec11270cc7d6c079b740c2244ff94ada338"
        - "AIMB delivery base: 5958ff03824ca0424aba6557023164780b7f17c7"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: 2026-12-02
      last_verification_note: "Measurements and operative requirements are supplied by the coordinator and owner-proxy ruling. The new catalog digest remains intentionally uncomputed until implementation."
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
      supersession_reason: null
    archival: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: "ai-development/work-item/AID-2026-050/delivery-addendum-v1"
    canonical_scope_keywords:
      - "AID-2026-050"
      - "B4 Pilot #2"
      - "BMCP"
      - "validate_bmcp_message"
      - "delivery addendum"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: null
    en: "14-ai-development/work-items/AID-2026-050/delivery-addendum-v1.md"
    zh-CN: null
---

# B4 Delivery Addendum v1 — AID-2026-050

## 1. Purpose and authority

This addendum supplies the corrected delivery measurements and acceptance criteria for B4 Pilot #2, adopting the existing work item `AID-2026-050`.

It supplements the frozen prompt. It does not edit, replace, rename, or rehash:

- Prompt: `14-ai-development/work-items/AID-2026-050/prompt-v1.md`
- Prompt ID: `AID-2026-050-PROMPT`
- Prompt version: `v1`
- Recorded SHA-256: `bdbcd3d2000aca753dcc9ab8a21bbec11270cc7d6c079b740c2244ff94ada338`

Original prompt base:

`6212ec754a4e718595e677f03e41594c478644f6`

B4 delivery base:

`5958ff03824ca0424aba6557023164780b7f17c7`

This addendum is effective only as an independently committed authorization artifact approved by the owner-proxy ruling. It does not authorize merge.

## 2. Corrected measurements

At the B4 delivery base, the BMCP protocol dispatch inventory contains 22 recognized message types with the following validation-state distribution:

| Validation state | Count | Meaning |
|---|---:|---|
| `semantically_validated` | 12 | The selected dispatch arm performs semantic validation |
| `structurally_parsed` | 1 | The selected dispatch arm performs structural parsing without claiming semantic validation |
| `root_discriminator_only` | 9 | The selected dispatch arm recognizes the root discriminator only; it does not validate the message body |

The 12 semantically validated arms comprise the eleven `UNIFIED_1_2_17_MESSAGE_TYPES` and `APPLIED_DELIVERY_EVIDENCE_RECORDED`.

The single structurally parsed arm is `Storage.PreparedParticipantReceipt`.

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

These measurements supersede the frozen prompt's historical count of one semantic arm, one structural arm, and twenty root-only arms. They do not supersede any other frozen prompt requirement.

### 2.1 Generated-spec reproduction

The unified 1.2.17 generated Rust specification tables are generated from:

`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json`

The generator is:

`crates/bmcp-protocol/tools/gen_branch_specs.py`

The reproduction command is:

```bash
python -X utf8 crates/bmcp-protocol/tools/gen_branch_specs.py
```

The generated Rust file must not be edited by hand.

### 2.2 Repository identity and compatibility evidence

Coordinator-measured `refs/heads/main` heads:

| Repository | Observed main SHA |
|---|---|
| `oahcom/AiMemoryBrainArchitecture` (AIMB) | `5958ff03824ca0424aba6557023164780b7f17c7` |
| `oahcom/AiMemoryBrain` (MA) | `90e79d9f3285334fb1ffe52c2ed7736fde898b87` |
| `oahcom/chatgpt-session-ops` (SO-MCP) | `ebb5160c594437f34f0fa80eb025630eff4eb5e1` |

These are observed branch heads, not verified Phase-5 acceptance baselines.

The MA repository of record is `oahcom/AiMemoryBrain`. The separate `oahcom/ai-memory-adapter` repository is not the MA of record.

The MA and SO-MCP compatibility artifacts, dependency pins, fixtures, and test outputs remain:

`REQUIRES_CROSS_REPO_MEASUREMENT`

Observed repository heads must not be represented as proof of Phase-5 compatibility.

## 3. Corrected acceptance criteria

### AC1 — Fourth tool registration

The MCP `tools/list` catalog must expose exactly one additional tool named:

`validate_bmcp_message`

The tool is the fourth catalog entry, in addition to the three tools already present at the B4 delivery base.

Its required argument is:

`{"message": <object>}`

The tool dispatches using the contained `message_type` and reuses the existing `bmcp_protocol::parse_dispatch` path.

### AC2 — Complete recognized-message coverage

The new tool must account for all 22 message types recognized by the existing protocol dispatch inventory.

It must not introduce per-message-type MCP tools or a second dispatch inventory that can drift from the protocol implementation.

### AC3 — Invalid-message rejection

Malformed messages, invalid root structures, missing or non-string discriminators, unknown message types, and validator-rejected messages must be rejected deterministically.

Unknown message types must not produce JSON-RPC `-32601`.

For a known message type that fails its applicable validator, the tool must return an error result with `valid: false`, the received message type where available, and an explanatory error.

For a missing or non-string discriminator, the error result must identify `message_type` as null.

The new tool's malformed-message response contract must not alter the error behavior of any of the three existing tools.

### AC4 — Accurate validation-state reporting

Every successful response must include `validation_state` and must report the state actually reached by the selected dispatch arm.

The required mapping is:

| Message category | Required `validation_state` |
|---|---|
| Each of the eleven `UNIFIED_1_2_17_MESSAGE_TYPES` | `semantically_validated` |
| `APPLIED_DELIVERY_EVIDENCE_RECORDED` | `semantically_validated` |
| `Storage.PreparedParticipantReceipt` | `structurally_parsed` |
| Each of the nine enumerated root-only message types | `root_discriminator_only` |

A root-discriminator-only result is not a claim that the message body has been validated. The implementation must not upgrade or mislabel the validation state.

### AC5 — Compatibility, preservation, and bounded scope

The implementation must:

1. Preserve all three existing MCP tools and their contracts byte-for-byte in observable behavior.
2. Preserve the existing unified envelope tool's `envelope` argument, conditional-report success fields, and JSON-RPC `-32602` behavior for invalid JSON.
3. Preserve the existing evidence validation and digest behavior.
4. Reuse existing protocol dispatch and validation machinery.
5. Preserve deterministic behavior and add regression tests for accepted and rejected inputs.
6. Introduce no generic JSON Schema engine.
7. Introduce no `#[ignore]`, `todo!()`, or `unimplemented!()` implementation placeholders.
8. Make no schema migration, transport, persistence, or lifecycle changes.
9. Make no MA or SO-MCP source changes.
10. Make no catalog change beyond the one authorized tool addition and its corresponding integrity-pin and test-fixture updates.
11. Leave `prompt-v1.md` and its recorded SHA-256 byte-identical.

## 4. Required successful response contract

A successful response must include all three fields:

```json
{
  "valid": true,
  "message_type": "<as received>",
  "validation_state": "semantically_validated"
}
```

The `validation_state` value must be exactly one of:

- `semantically_validated`
- `structurally_parsed`
- `root_discriminator_only`

The value must be determined by the actual dispatch result, not inferred from the message type name or copied from a static claim that is not enforced by the dispatch implementation.

## 5. Preserved contracts

The following tools are present at the B4 delivery base and must remain present and unchanged:

| Existing tool | Argument | Preservation requirement |
|---|---|---|
| `validate_applied_delivery_evidence` | `evidence` | Existing dispatch, validation, response, and error behavior unchanged |
| `digest_applied_delivery_evidence` | `evidence` | Existing digest and response behavior unchanged |
| `validate_unified_1_2_17_envelope` | `envelope` | Existing validation, conditional-report fields, response, and error behavior unchanged |

In particular, `validate_unified_1_2_17_envelope` retains its existing `conditionals_total` and `conditionals_evaluated` success fields and its JSON-RPC `-32602` malformed-JSON behavior.

The new `validate_bmcp_message` tool is additive. It does not replace, rename, fold, or deprecate an existing tool.

Unknown message types must not return `-32601`.

No new malformed-message envelope may change the error behavior of the three existing tools.

## 6. Catalog authorization record

The owner-proxy ruling O3 authorizes exactly one catalog addition:

- Tool name: `validate_bmcp_message`
- Required argument: `message`
- Argument type: object
- Dispatch discriminator: contained `message_type`
- Dispatch implementation: existing `parse_dispatch`

The existing catalog integrity pin is:

`b38579c88b7f0b95c50ceb0cde491524267a90dde46a22a30ed61d7401c2fbd8`

The new digest is:

`NEW DIGEST COMPUTED AFTER IMPLEMENTATION`

The new digest must be computed from the production `tools_catalog()` bytes. It must never be guessed, copied from a test fixture, or calculated from a hand-authored approximation of the catalog.

The three byte-identical catalog test expectations in `crates/bmcp-server/src/lib.rs` must be updated to represent the authorized four-tool catalog.

The three existing tool entries must remain byte-identical. Their argument names, descriptions, and contracts must not change.

No other catalog change is authorized.

## 7. Explicit non-goals and prohibitions

This addendum does not authorize:

- Editing `prompt-v1.md` or changing its recorded SHA-256.
- Creating a second AID or replacing the identity `AID-2026-050`.
- Modifying or removing an existing MCP tool.
- Folding `validate_unified_1_2_17_envelope` into the new tool.
- Adding a generic JSON Schema engine.
- Changing BMCP schemas or schema versions.
- Performing schema migrations.
- Refactoring the general schema generator.
- Editing generated Rust specifications by hand.
- Changing protocol transport, framing, session, or handshake behavior.
- Implementing persistence or lifecycle behavior.
- Extending digest functionality to new message types.
- Implementing C/H COutcomeRecord mapping.
- Changing MA or SO-MCP repositories.
- Claiming MA or SO-MCP compatibility without their compatibility artifacts and test evidence.
- Changing catalog entries other than the single authorized addition.
- Treating catalog-pin authorization as merge authorization.
- Merging without Independent Verifier approval, Convergence gate PASS, and L3 `APPROVE`.

## 8. Effect and execution boundary

This addendum supersedes only the stale historical measurements and acceptance statements identified above.

All other compatible requirements of the frozen AID-2026-050 prompt remain in force.

The implementation session may proceed only after this addendum and the B4 continuation/adoption record have been committed and the owner-proxy rulings have been incorporated.

This addendum authorizes the bounded implementation and catalog work described above. It does not authorize merge or self-approval.
