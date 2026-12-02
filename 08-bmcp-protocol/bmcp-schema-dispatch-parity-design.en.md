---
document_metadata:
  domain: protocol
  role: research
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Read-only audit. The three-way lists and file counts were measured at base 91c1645bfc; cargo test was not run, CI was not wired, and no schema, crate source, or existing check script was modified."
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
    canonical_status: Candidate
    canonical_scope_id: protocol/bmcp-schema-dispatch-parity
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# BMCP schema-to-dispatch parity checker design

- Status: CANDIDATE
- Judged baseline: BMCP `1.2.17` (`bmcp.coc-jf10-unified-1.2.17.schema.json`), the sole Phase 1 `DECIDED` protocol baseline
- Phase position: Phase 1 blocker ③, first half (checker design and manual checklist)
- Authority text (`13-engineering-decisions/decision-register.md`, lines 87 and 88):
  - C-DEC-008: BMCP `1.2.17` is the sole Phase 1 `DECIDED` protocol baseline. Its scope covers only Phase 1 protocol freeze and consistency judgement; it does not mean protocol capabilities beyond that version have been adopted. Evidence anchors: `#2062`, `#1999`, `#2022`.
  - C-DEC-009: BMCP `1.3.0` features beyond `1.2.17` are uniformly Phase 2 evolution items and must not block Phase 1 freeze or merge. This decision only reassigns phase ownership; it pre-approves no final `1.3.0` design. Evidence anchors: `#2062`, `#1999`, `#2022`.
- Non-claims: this document does not claim the checker is implemented, wired into CI, reviewed, or Owner-approved; does not claim any `1.3.0` feature is adopted; and modifies no `08-bmcp-protocol/schemas/*.json`, `crates/**`, `.github/**`, or existing `check_*.py`.

## 1. Scope and judged objects

The checker answers one question: **is the Phase 1 `1.2.17` message_type set mechanically identical across schema, Rust dispatch, and conformance tests.**

Four authoritative inputs, fixed:

| Symbol | Meaning | Location |
|---|---|---|
| `S` | schema top-level branch primary discriminator sequence | `/oneOf` of `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` |
| `D` | unified dispatch routing type sequence | `UNIFIED_1_2_17_MESSAGE_TYPES` in `crates/bmcp-protocol/src/lib.rs` |
| `B` | validator branch table sequence | `BRANCHES` in `crates/bmcp-protocol/src/unified_1_2_17_specs.rs` |
| `T` | conformance tests that iterate schema branches | `crates/bmcp-protocol/tests/unified_1_2_17_conformance.rs` |

`S`, `D`, `B` are type sets; `T` is the coverage proof. The checker does not equate the count of strings in a generated file with parity, and does not treat the union of all 32 schemas as the set that `1.2.17` must implement.

## 2. Three-way comparison

### 2.1 First layer: the 11 `1.2.17` types

Difference labels are limited to `PARITY` / `MISSING_IMPL` / `MISSING_TEST` / `EXTRA_IN_IMPL`.

| message_type | in schema | in Rust impl | in conformance tests | difference |
|---|---|---|---|---|
| `COC_RECOVERY_CUTOFF_BATCH` | yes | yes | yes | PARITY |
| `PARTICIPANT_SET_RECONCILIATION` | yes | yes | yes | PARITY |
| `OWNER_LOCAL_PENDING_GATE` | yes | yes | yes | PARITY |
| `OWNER_LOCAL_GATE_RELEASE` | yes | yes | yes | PARITY |
| `RECOVERY_EPOCH_COMPLETED` | yes | yes | yes | PARITY |
| `JF10_PREPARE_INTENT_REGISTERED` | yes | yes | yes | PARITY |
| `JF10_PREPARED_PARTICIPANT_REGISTERED` | yes | yes | yes | PARITY |
| `JF10_I_TERMINAL_DECISION_OBSERVED` | yes | yes | yes | PARITY |
| `JF10_STORAGE_PARTICIPANT_RESOLVED` | yes | yes | yes | PARITY |
| `JF10_BRIDGE_RECONCILIATION_RECORDED` | yes | yes | yes | PARITY |
| `C_PROVIDER_OUTCOME_RECORDED` | yes | yes | yes | PARITY |
| **total** | **11** | **11** | **11** | **11 × PARITY** |

Class counts:

| difference | count | meaning |
|---|---:|---|
| `PARITY` | 11 | `S`, `D`, `B` same set in same order, covered by `T` |
| `MISSING_IMPL` | 0 | declared by schema, not routed by unified dispatch |
| `MISSING_TEST` | 0 | schema branch not covered by branch-iterating tests |
| `EXTRA_IN_IMPL` | 0 | routed by unified dispatch, not declared by schema |

Order is a criterion: `S`, `D`, `B` are positionally identical (`oneOf` index 0..10 against constant index 0..10 against `BRANCHES` index 0..10). This table is the measured result at base `91c1645bfc`, not a hardcoded expectation; the checker must re-read all four inputs on every run.

### 2.2 Second layer: all 22 unique message_type values in the repository

`08-bmcp-protocol/schemas/*.json` holds 32 files, 31 with a finite `message_type` constraint, 22 unique values after deduplication (matching the 22 rows of `protocol-index.md`). Judgement rules:

1. The repository-wide schema surface and the unified `1.2.17` dispatch surface are different sets and must not constrain each other.
2. Legacy dispatch arms are not part of the unified set.
3. A `message_type` inside a `$defs` substructure is not a top-level envelope discriminator.
4. Declarations in older applied-ack schemas do not by themselves create a unified `1.2.17` dispatch duty.

| message_type | declaring schema file | dispatch owner | Phase 1 blocker | disposition |
|---|---|---|---|---|
| `APPLIED_DELIVERY_EVIDENCE_RECORDED` | `bmcp.applied-delivery-evidence-1.0.0.schema.json` | legacy arm | no | LEGACY_DISPATCH_PRESENT |
| `COC_PARTICIPANT_MANIFEST` | `bmcp.recovery-cutoff-1.0.0..1.0.5.schema.json` | legacy arm | no | LEGACY_DISPATCH_PRESENT |
| `OWNER_ADMISSION_ENTRY` | `bmcp.recovery-cutoff-1.0.0..1.0.5.schema.json` | legacy arm | no | LEGACY_DISPATCH_PRESENT |
| `OWNER_ADMISSION_SNAPSHOT_ATTESTATION` | `bmcp.recovery-cutoff-1.0.0..1.0.5.schema.json` | legacy arm | no | LEGACY_DISPATCH_PRESENT |
| `OWNER_GATE_RELEASE_ATTESTATION` | `bmcp.recovery-cutoff-1.0.0..1.0.5.schema.json` | legacy arm | no | LEGACY_DISPATCH_PRESENT |
| `RECOVERY_CUTOFF_BATCH` | `bmcp.recovery-cutoff-1.0.0..1.0.5.schema.json` | legacy arm | no | LEGACY_DISPATCH_PRESENT |
| `RECOVERY_JOIN_PROOF` | `bmcp.recovery-join-1.0.0..1.0.2.schema.json` | legacy arm | no | LEGACY_DISPATCH_PRESENT |
| `I_JF10_TERMINAL_DECISION_OBSERVED` | `bmcp.applied-ack-1.1.0-jf10-bridge.schema.json`, `bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json` | none | no | ACCEPTED_NO_DISPATCH |
| `STORAGE_JF10_PARTICIPANT_RESOLVED` | same two applied-ack schemas | none | no | ACCEPTED_NO_DISPATCH |
| `Storage.PreparedParticipantReceipt` | `bmcp.storage-prepared-participant-proof-1.0.0.schema.json` | none | no | NON_ENVELOPE_DEFINITION |
| `Storage.StorageResolutionProof` | `bmcp.storage-prepared-participant-proof-1.0.0.schema.json` | none | no | NON_ENVELOPE_DEFINITION |
| remaining 11 (see 2.1) | `bmcp.coc-jf10-unified-1.2.17.schema.json` | unified_1_2_17 | yes (must stay PARITY) | PARITY |

Class counts: `PARITY` 11, `LEGACY_DISPATCH_PRESENT` 7, `ACCEPTED_NO_DISPATCH` 2, `NON_ENVELOPE_DEFINITION` 2, total 22.

First-layer counts over the four labels (`PARITY` / `MISSING_IMPL` / `MISSING_TEST` / `EXTRA_IN_IMPL`) are **11 / 0 / 0 / 0**. The 11 non-unified types of the second layer do not enter those counts; they enter the exception whitelist (3.8), and a whitelist hit is not `MISSING_IMPL`.

## 3. Checker specification

### 3.1 Position and invariants

| Item | Definition |
|---|---|
| File | `crates/bmcp-protocol/tools/check_schema_dispatch_parity.py` |
| Type | read-only audit script, Python 3 standard library, no third-party dependency, no network |
| Default target | the four `1.2.17` inputs `S`, `D`, `B`, `T` |
| Side effects | none; writes no file, changes no schema, is not wired into CI |
| Output | structured counts + difference list + exit code |

The checker separates three concepts: `SCHEMA_DECLARED` (what the schema declares), `RUST_DISPATCHED` (what the dispatch entry actually routes into the unified validator), and `CONFORMANCE_COVERED` (whether tests execute constraint validation for every branch).

### 3.2 Schema-side reading rules

Sole Phase 1 schema input: `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json`.

| Item | JSON Pointer |
|---|---|
| top-level branch array | `/oneOf` |
| primary discriminator of branch `n` | `/oneOf/{n}/allOf/1/properties/message_type/const` |
| conditional guard (not a branch) | `/oneOf/10/allOf/9/if/properties/message_type/const` |

Algorithm: read top-level `oneOf` → require array → require branch count equals `len(S)` → per branch read `allOf[1].properties.message_type.const` → keep original order → verify primary discriminators are unique non-empty strings → record extra conditional-guard `const` values separately, never merged into the discriminator set.

Handling the 12th `const`: `C_PROVIDER_OUTCOME_RECORDED` appears at both `/oneOf/10/allOf/1/...` (primary) and `/oneOf/10/allOf/9/if/...` (conditional guard). Counting rules must distinguish:

| Counting rule | Count |
|---|---:|
| all `message_type.const` occurrences (32 files repository-wide) | 255 |
| all `message_type.enum` occurrences repository-wide | 0 |
| unified schema `oneOf` branch count | 11 |
| primary discriminator count | 11 |
| deduplicated unified type count | 11 |
| extra conditional-guard `const` | 1 |

Forbidden: counting `"const"` in the raw JSON text; counting every `message_type.const`; treating the guard `const` as a 12th branch; substituting the repository-wide 22 types for the unified 11. The guard discriminator must equal the primary discriminator of its branch; an unexplained third value → exit code 2, never silently ignored.

### 3.3 Rust-side three-layer reading

| Layer | File | Symbol | Purpose |
|---|---|---|---|
| A: dispatch authority | `crates/bmcp-protocol/src/lib.rs` | `pub const UNIFIED_1_2_17_MESSAGE_TYPES: &[&str]` | decides `D` |
| B: validator authority | `crates/bmcp-protocol/src/unified_1_2_17_specs.rs` | `pub static BRANCHES: &[BranchSpec]` | decides `B` |
| C: generated-artifact consistency | same file, `message_type: "..."` literals | — | generated table order against `B` |

`D` rather than `B` is the dispatch criterion because `lib.rs` routes with `if UNIFIED_1_2_17_MESSAGE_TYPES.contains(&message_type)` into the unified validator, then falls back to `match message_type` over 7 legacy arms, then errors. If someone edits only `BRANCHES`, the validator's internal definitions change while the dispatch boundary does not follow; comparing only `B` misses that drift. Symmetrically, parsing only the generated file is insufficient: it can be stale and it does not decide routing.

Extraction: for `lib.rs`, anchored regex `pub const UNIFIED_1_2_17_MESSAGE_TYPES\s*:\s*&\[&str\]\s*=\s*&\[(.*?)\];` (multiline, `re.S`), then string literals from the captured body; for the generated file, `message_type\s*:\s*"([^"]+)"`. Both must first assert the signature exists; a missing signature → exit code 2 (structure changed, undecidable), not 1.

### 3.4 Test-side coverage decision

Grepping type names is forbidden: `unified_1_2_17_conformance.rs` contains no string literals for the 11 types; it reads `branch["allOf"][1]["properties"]["message_type"]["const"]` back from the schema. The decision rule is "tests exist that iterate schema `oneOf` and can fail", specifically these 5 must all exist:

| Test function | Coverage duty |
|---|---|
| `generated_table_matches_schema_for_all_branches` | `S` vs `B` both-direction set difference + per-branch field comparison (`envelope_required` order, `branch_required`, `declared`, `envelope_consts`, `enums`, `conditionals`) |
| `minimum_schema_fixtures_validate_and_report_all_conditionals` | minimal fixture and conditional count per branch |
| `discriminator_only_payload_fails_on_first_envelope_requirement` | first required envelope field per branch |
| `deleting_payload_digest_fails_for_every_branch` | `payload_digest` requirement per branch |
| `deleting_each_required_field_fails_for_every_branch` | per-field requirement per branch |

Coverage: `|T| = 5`, and each test uses schema `oneOf` as its iteration source, hardcodes no 11 type names, iterates real branches, asserts per branch, and can fail. A name alone is not coverage; an emptied function still matches grep. Static recognition of function bodies is limited: when the iteration structure cannot be confirmed, return 2 rather than assume validity.

Additional checks: `embedded_schema_matches_source_schema` and `message_type_constant_matches_generated_branch_table` in `unified_1_2_17_schema_drift.rs` must both exist. `unified_1_2_17_wire_fixtures.rs` currently has 2 tests covering 5 type literals; it is not a substitute for 11-type coverage.

### 3.5 Criteria

| Criterion | Mandatory | Failure condition |
|---|---|---|
| `set(S) == set(D)` | yes | any difference → `MISSING_IMPL` / `EXTRA_IN_IMPL` |
| `set(S) == set(B)` | yes | any difference → validator drift |
| `set(D) == set(B)` | yes | any difference → generated table vs dispatch drift |
| `S == D == B` (order included) | yes | any position differs |
| no duplicates on any side | yes | any set repeats a discriminator |
| guard deduplication | yes | extra `const` counted as an independent branch |
| schema JSON parseable | yes | parse failure or unexpected structure → exit code 2 |

Order is a criterion because `S`, `D`, `B` are currently positionally identical; `BRANCHES` is generated and its order carries the mapping to the schema; a set-only comparison would miss branch reordering, which misaligns the generated table's `SchemaNode` references.

### 3.6 Generated-artifact consistency

Two consistencies, kept separate:

- Embedded schema vs source schema: `unified_1_2_17.rs` compares `include_str!` (`SOURCE_SCHEMA` in `unified_1_2_17_schema_drift.rs`) against the generated `specs::SCHEMA_JSON`; the criterion is **structural equality after JSON parsing** (array order preserved, object key order and whitespace ignored). Byte hashes cannot substitute: a regenerated file with different comments or formatting is a legitimate byte difference.
- Generated table vs source schema: the `BRANCHES` `message_type` sequence must match `S` in order; field-level agreement is carried by `generated_table_matches_schema_for_all_branches`, and the checker only confirms statically (generation marker present, `pub static BRANCHES` present, 11 literals in order).

### 3.7 Exit code semantics

| Code | Name | Meaning |
|---:|---|---|
| 0 | PASS | All Phase 1 criteria hold: 11 on each side, equal sets, equal order, no duplicates, the 5 branch-iterating tests and 2 drift tests present and structurally recognizable, embedded schema JSON equal, whitelist boundary checks pass |
| 1 | FAIL | Inputs parsed successfully but a deterministic inconsistency exists: added/missing type, `BRANCHES` missing a branch, order drift, duplicate discriminator, missing coverage test, unequal embedded schema, guard discriminator differing from primary |
| 2 | INDETERMINATE | Cannot decide reliably: schema missing or unreadable, JSON unparseable, `oneOf`/`allOf[1]` path structure changed, constant signature unrecognizable, `BRANCHES` structure unrecognizable, test body iteration not statically confirmable, whitelist entry's schema ownership unconfirmable, unsupported structure version |

Never collapse "undecidable" into 1, and never into 0. Confirmed missing branch → 1; schema unreadable → 2; confirmed constant missing one entry → 1; constant unparseable → 2.

### 3.8 Exception whitelist

The whitelist must be explicit, closed, authorized per entry, each with auditable grounds:

| Type | Why it is not in unified dispatch | Grounds |
|---|---|---|
| `I_JF10_TERMINAL_DECISION_OBSERVED` | belongs only to applied-ack 1.1.0 / 1.1.1 schemas, not to the 11 top-level branches of unified `1.2.17` | `bmcp.applied-ack-1.1.0-jf10-bridge.schema.json`, `bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json` |
| `STORAGE_JF10_PARTICIPANT_RESOLVED` | same | same |
| `Storage.PreparedParticipantReceipt` | `message_type` of a `$defs` substructure, not a top-level envelope discriminator | `bmcp.storage-prepared-participant-proof-1.0.0.schema.json` |
| `Storage.StorageResolutionProof` | same | same |

Whitelist constraints: must not enlarge the `1.2.17` type set; must not offset a missing unified branch; no wildcards; not by name alone but by declaring file and JSON structural position; unconfirmable ownership → exit code 2; a new exception must cite a protocol decision and cannot be self-approved by the checker author. `C-DEC-008` / `C-DEC-009` only define the phase boundary; they are not a blanket exemption for arbitrary missing types.

## 4. Executable checklist (manual, command level)

### 4.1 Environment constraints

Working directory is the repository root. Allowed: `python`, `python -X utf8`, `Select-String`, `git`. Forbidden: WSL, `bash.exe`, Linux paths. Everything is read-only except the temporary-copy red-team steps of 4.3.

### 4.2 Read-only checks

Check 1: Python and standard library.

```powershell
python --version
python -X utf8 -c "import json,re,pathlib,sys; print('stdlib=OK'); print('python='+sys.version.split()[0])"
```

Expected: `Python 3.x`, `stdlib=OK`.

Check 2: key files exist.

```powershell
$files = @(
  "08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json",
  "crates/bmcp-protocol/src/lib.rs",
  "crates/bmcp-protocol/src/unified_1_2_17.rs",
  "crates/bmcp-protocol/src/unified_1_2_17_specs.rs",
  "crates/bmcp-protocol/tests/unified_1_2_17_conformance.rs",
  "crates/bmcp-protocol/tests/unified_1_2_17_schema_drift.rs",
  "crates/bmcp-protocol/tests/unified_1_2_17_wire_fixtures.rs"
)
foreach ($f in $files) { "{0} : {1}" -f $f,(Test-Path $f) }
```

Expected: 7 lines, all `True`. Any `False` → exit code 2.

Check 3: schema primary discriminators and counts.

```powershell
@'
import json
from pathlib import Path
p = Path("08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json")
d = json.loads(p.read_text(encoding="utf-8"))
types = [b["allOf"][1]["properties"]["message_type"]["const"] for b in d["oneOf"]]
for i, v in enumerate(types): print(i, v)
print("BRANCH_COUNT =", len(d["oneOf"]))
print("PRIMARY_CONST_COUNT =", len(types))
print("UNIQUE_TYPE_COUNT =", len(set(types)))
print("DUPLICATES =", sorted({x for x in types if types.count(x) > 1}))
print("EXPECTED =", len(types) == len(set(types)) == len(d["oneOf"]) == 11)
'@ | python -X utf8 -
```

Expected: `BRANCH_COUNT = 11`, `PRIMARY_CONST_COUNT = 11`, `UNIQUE_TYPE_COUNT = 11`, `DUPLICATES = []`, `EXPECTED = True`.

Check 4: `message_type` distribution across all 32 schemas (discovery only, not a substitute for check 3).

```powershell
@'
import json
from pathlib import Path
files = sorted(Path("08-bmcp-protocol/schemas").glob("*.json"))
values, finite, errors, consts, enums = set(), 0, [], 0, 0
def walk(n):
    global consts, enums
    out = []
    if isinstance(n, dict):
        m = n.get("message_type")
        if isinstance(m, dict):
            if "const" in m: consts += 1
            if isinstance(m.get("enum"), list): enums += 1; out.extend(m["enum"])
            if isinstance(m.get("const"), str): out.append(m["const"])
        for v in n.values(): out.extend(walk(v))
    elif isinstance(n, list):
        for v in n: out.extend(walk(v))
    return out
for p in files:
    try:
        v = [x for x in walk(json.loads(p.read_text(encoding="utf-8"))) if isinstance(x, str)]
        if v: finite += 1; values.update(v)
    except Exception as e:
        errors.append((str(p), str(e)))
print("FILES =", len(files))
print("FILES_WITH_FINITE_MESSAGE_TYPE =", finite)
print("UNIQUE_MESSAGE_TYPES =", len(values))
print("CONST_OCCURRENCES =", consts)
print("ENUM_OCCURRENCES =", enums)
print("PARSE_ERRORS =", len(errors))
'@ | python -X utf8 -
```

Expected: `FILES = 32`, `FILES_WITH_FINITE_MESSAGE_TYPE = 31`, `UNIQUE_MESSAGE_TYPES = 22`, `CONST_OCCURRENCES = 255`, `ENUM_OCCURRENCES = 0`, `PARSE_ERRORS = 0`.

Check 5: dispatch constant and wire-version constant exist.

```powershell
Select-String -Path "crates/bmcp-protocol/src/lib.rs" -Pattern "UNIFIED_1_2_17_MESSAGE_TYPES|BMCP_WIRE_SCHEMA_VERSION"
```

Expected: at least one hit per symbol; `BMCP_WIRE_SCHEMA_VERSION` currently `"1.3.0"` (not a failure of this checker, see 5.2).

Check 6: extract and count `D`.

```powershell
@'
import re
from pathlib import Path
s = Path("crates/bmcp-protocol/src/lib.rs").read_text(encoding="utf-8")
m = re.search(r"pub const UNIFIED_1_2_17_MESSAGE_TYPES\s*:\s*&\[&str\]\s*=\s*&\[(.*?)\];", s, re.S)
assert m, "constant signature not found"
values = re.findall(r'"([^"]+)"', m.group(1))
for i, x in enumerate(values): print(i, x)
print("DISPATCH_COUNT =", len(values))
print("UNIQUE_DISPATCH_COUNT =", len(set(values)))
print("DUPLICATES =", sorted({x for x in values if values.count(x) > 1}))
'@ | python -X utf8 -
```

Expected: `DISPATCH_COUNT = 11`, `UNIQUE_DISPATCH_COUNT = 11`, `DUPLICATES = []`, and printed order 0..10 identical to check 3.

Check 7: generation marker and `BRANCHES`.

```powershell
Select-String -Path "crates/bmcp-protocol/src/unified_1_2_17_specs.rs" -Pattern "@generated by|pub static BRANCHES|message_type:"
```

Expected: all three hit; `message_type:` appears 11 times.

Check 8: extract and count `B`.

```powershell
@'
import re
from pathlib import Path
s = Path("crates/bmcp-protocol/src/unified_1_2_17_specs.rs").read_text(encoding="utf-8")
assert "@generated by" in s and "pub static BRANCHES" in s
values = re.findall(r'message_type\s*:\s*"([^"]+)"', s)
print("BRANCH_MESSAGE_TYPE_COUNT =", len(values))
print("UNIQUE_BRANCH_TYPE_COUNT =", len(set(values)))
print("DUPLICATES =", sorted({x for x in values if values.count(x) > 1}))
'@ | python -X utf8 -
```

Expected: `BRANCH_MESSAGE_TYPE_COUNT = 11`, `UNIQUE_BRANCH_TYPE_COUNT = 11`, `DUPLICATES = []`.

Check 9: the 5 branch-iterating tests exist.

```powershell
$tests = @(
  "generated_table_matches_schema_for_all_branches",
  "minimum_schema_fixtures_validate_and_report_all_conditionals",
  "discriminator_only_payload_fails_on_first_envelope_requirement",
  "deleting_payload_digest_fails_for_every_branch",
  "deleting_each_required_field_fails_for_every_branch"
)
foreach ($t in $tests) {
  $r = Select-String -Path "crates/bmcp-protocol/tests/unified_1_2_17_conformance.rs" -Pattern "fn $t"
  "{0} : {1}" -f $t,(($null -ne $r) -and ($r.Count -eq 1))
}
```

Expected: 5 lines, all `True`. Note: this proves the name and its uniqueness only, not that the body still asserts; body confirmation is CAL-16 in 6.2.

Check 10: drift tests exist.

```powershell
$tests = @("embedded_schema_matches_source_schema","message_type_constant_matches_generated_branch_table")
foreach ($t in $tests) {
  $r = Select-String -Path "crates/bmcp-protocol/tests/unified_1_2_17_schema_drift.rs" -Pattern "fn $t"
  "{0} : {1}" -f $t,($null -ne $r)
}
```

Expected: 2 lines, all `True`.

Check 11: directed test names (not counted in `T`).

```powershell
Select-String -Path "crates/bmcp-protocol/tests/unified_1_2_17_conformance.rs" -Pattern "one_of_three_release_type_enum_is_enforced|one_of_ten_owner_authority_const_is_enforced|one_of_ten_origin_received_at_is_required|one_of_ten_not_invoked_forbids_provider_receipt|branch_eight_committed_requires_publication_receipt|branch_eight_committed_forbids_non_publication_proof|branch_seven_commit_won_requires_receipt_consumption_proof"
```

Expected: all 7 names hit.

Check 12: test counts.

```powershell
@'
import re
from pathlib import Path
for name in ["crates/bmcp-protocol/tests/unified_1_2_17_conformance.rs",
             "crates/bmcp-protocol/tests/unified_1_2_17_schema_drift.rs",
             "crates/bmcp-protocol/tests/unified_1_2_17_wire_fixtures.rs"]:
    s = Path(name).read_text(encoding="utf-8")
    print(name, "TEST_COUNT =", len(re.findall(r"#\s*\[\s*test\s*\]", s)))
'@ | python -X utf8 -
```

Expected: `conformance.rs = 24`, `schema_drift.rs = 2`, `wire_fixtures.rs = 2`.

Check 13: runtime verification (optional, needs a Rust toolchain).

```powershell
cargo test -p bmcp-protocol --test unified_1_2_17_conformance
cargo test -p bmcp-protocol --test unified_1_2_17_schema_drift
```

Expected: `24 passed; 0 failed` and `2 passed; 0 failed`. Runtime evidence does not replace the static decisions of 4.2.

Check 14: generator behavior (read-only inspection, do not execute).

```powershell
Select-String -Path "crates/bmcp-protocol/tools/gen_branch_specs.py" -Pattern "SCHEMA =|OUT =|rustfmt|wrote %s|def main"
```

Expected: `SCHEMA` points to `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json`; `OUT` points to `crates/bmcp-protocol/src/unified_1_2_17_specs.rs`; `rustfmt --edition 2021` with `check=True` present; success prints `wrote ... bytes, N branches ...`; no `--check` / dry-run argument. **Do not run it inside the repository** (it rewrites the generated file).

### 4.3 Red-team verification (temporary copy only)

Check 15: create the temporary copy.

```powershell
$tmp = Join-Path $env:TEMP "bmcp-parity-redteam"
if (Test-Path $tmp) { Remove-Item $tmp -Recurse -Force }
New-Item -ItemType Directory -Path $tmp | Out-Null
Copy-Item "08-bmcp-protocol" "$tmp/08-bmcp-protocol" -Recurse
Copy-Item "crates/bmcp-protocol" "$tmp/crates/bmcp-protocol" -Recurse
Write-Output "TEMP_ROOT=$tmp"
```

Expected: copy created; repository `git status --short` unchanged.

Check 16: break the schema (temporary copy). Change `/oneOf/0/allOf/1/properties/message_type/const` to `REDTEAM_SCHEMA_ONLY`, leaving Rust untouched.

```powershell
python -X utf8 crates/bmcp-protocol/tools/check_schema_dispatch_parity.py --root $tmp
```

Expected: exit code 1; the report shows schema-side `REDTEAM_SCHEMA_ONLY` as `MISSING_IMPL` and the original `COC_RECOVERY_CUTOFF_BATCH` as `EXTRA_IN_IMPL`. Returning 0 means the checker is broken.

Check 17: delete one `BRANCHES` entry (temporary copy, 10 left). Expected exit code 1, report `Schema=11 / Dispatch=11 / BRANCHES=10` and one `set(S) - set(B)` item.

Check 18: create a duplicate (temporary copy, replace one entry with an existing type; total still 11, unique 10). Expected `DISPATCH_COUNT = 11`, `UNIQUE_DISPATCH_COUNT = 10`, `DUPLICATES = 1`, exit code 1. This proves the checker does not pass on equal counts.

Check 19: break JSON (temporary copy, delete one structural token). Expected `SCHEMA_PARSE = ERROR`, exit code 2; a 1 here means misplaced criteria.

Check 20: clean up.

```powershell
Remove-Item $tmp -Recurse -Force
git status --short
```

Expected: temporary directory removed; `git status --short` identical to before; no schema, crate source, or test file modified.

## 5. `1.3.0` isolation

### 5.1 Contract

Fixed version input + explicit forward declarations + forward validation off by default. Forbidden: "scan every schema in the repository → union every message_type → force all of them into unified dispatch"; that necessarily mixes protocol versions, schema families, and nested structures.

### 5.2 Three traps

Trap one: `crates/bmcp-protocol/src/lib.rs` already declares `pub const BMCP_WIRE_SCHEMA_VERSION: &str = "1.3.0";`, yet `08-bmcp-protocol/schemas/` contains no `1.3.0` schema file. That constant must not select the Phase 1 schema; the checker must report separately `phase1_protocol_baseline = 1.2.17`, `rust_wire_schema_version = 1.3.0`, `phase1_schema_file = bmcp.coc-jf10-unified-1.2.17.schema.json`, `phase2_schema_present = false`, and the difference neither fails the run nor disappears silently.

Trap two: `version = "0.1.0"` in `crates/bmcp-protocol/Cargo.toml` is the crate release version, unrelated to the protocol version. Forbidden: selecting a schema, deriving the branch set, or deriving phase ownership from the Cargo version.

Trap three: when `bmcp.coc-jf10-unified-1.3.0.schema.json` appears later, Phase 1 behavior is unchanged: 1.3.0 additions, deletions, and branch reordering change neither the `1.2.17` verdict nor the exit code.

### 5.3 Forward declarations and switch

Forward declarations live in their own file, outside the Phase 1 input set: `crates/bmcp-protocol/tools/schema-parity-forward-declarations.json`. Fields: Phase 2 schema version, Phase 2 type list, declaring schema file, supporting `DECIDED` reference, declaration status.

Switch `--allow-forward`, default `false`:

| Argument | Default | Meaning |
|---|---|---|
| `--allow-forward` | false | whether to additionally validate the forward-declaration list |

Off: reads only `1.2.17`, requires no forward-declaration file, scans no Phase 2 type, and counts no Phase 2 difference toward the Phase 1 exit code. On: additionally verifies that declared schema files exist, declared types really come from that schema, the declaration has phase-ownership grounds, and the declaration neither overrides nor modifies Phase 1 results. Missing list with the switch on → 2; declaration inconsistent with the on-disk schema → 1; unparseable list → 2.

### 5.4 Invariants

`S(1.2.17) = D(1.2.17) = B(1.2.17)` is always the Phase 1 pass condition; Phase 2 declarations never enter that equation. Forbidden: merging 1.3.0 types into the 1.2.17 allowed set; silently removing 1.3.0 types from the missing report; comparing a merged two-version set; switching the Phase 1 schema file by `BMCP_WIRE_SCHEMA_VERSION`; changing the Phase 1 exit-code criteria through `--allow-forward`.

## 6. `[to be measured]` list

### 6.1 Measured in this audit (base `91c1645bfc`)

| ID | Item | Measured result |
|---|---|---|
| CAL-04 | unified schema `oneOf` branch count / primary discriminator count / deduplicated type count | 11 / 11 / 11 |
| CAL-05 | repository schema file count / files with a finite message_type / unique types | 32 / 31 / 22 |
| CAL-06 | repository-wide `message_type.const` occurrences, `message_type.enum` occurrences | 255 / 0 |
| CAL-07 | `UNIFIED_1_2_17_MESSAGE_TYPES` count and order | 11, positionally identical to `oneOf` |
| CAL-08 | `BRANCHES` count and order | 11, positionally identical to `oneOf` |
| CAL-09 | `#[test]` counts of conformance / drift / wire-fixtures | 24 / 2 / 2 |
| CAL-10 | declaring schema files of the 7 legacy types | applied-delivery-evidence-1.0.0; recovery-cutoff-1.0.0..1.0.5; recovery-join-1.0.0..1.0.2 |
| CAL-11 | declaring positions of the 4 non-dispatched types | applied-ack 1.1.0 / 1.1.1 (2); `$defs` of storage-prepared-participant-proof-1.0.0 (2) |
| CAL-12 | generator command line, output path, rustfmt dependency, check mode | runs with no arguments; output `src/unified_1_2_17_specs.rs`; `subprocess.run(["rustfmt","--edition","2021",OUT], check=True)`; no check/dry-run mode |
| CAL-13 | `protocol-index.md` message_type row count | 22, matching the repository-wide unique set |
| CAL-14 | current `BMCP_WIRE_SCHEMA_VERSION` and whether a 1.3.0 schema file exists | `"1.3.0"` / does not exist |
| CAL-15 | package version of `crates/bmcp-protocol/Cargo.toml` | `0.1.0` |

### 6.2 Still to be measured

| ID | Item | To confirm |
|---|---|---|
| CAL-16 | whether the 5 branch-iterating test bodies still contain real iteration and failable assertions | confirm per function, not by name |
| CAL-17 | whether `generated_table_matches_schema_for_all_branches` still asserts both directions | one-direction containment is a regression |
| CAL-18 | whether the per-branch field comparison still covers 7 field classes | a missing class is a regression |
| CAL-19 | whether `BRANCHES` contains other `message_type` fields (e.g. nested structures) | prevents over-counting |
| CAL-20 | whether the dispatch entry has another path into the unified validator | constant comparison alone does not prove the routing boundary |
| CAL-21 | whether regenerating the same input is byte-deterministic (including rustfmt version effects) | decides whether byte comparison can detect drift; JSON equality remains the default |
| CAL-22 | overlap between existing `check_*.py` / `check_protocol_index.py` and these criteria | read-only review to avoid duplicate implementation; existing scripts are not modified |
| CAL-23 | whether the three test files are affected by feature flags or conditional compilation | confirms the actual executed surface |
| CAL-24 | `cargo test` exit codes and duration on the current toolchain | baseline numbers for check 13 |
| CAL-25 | whether the checker's own structure-change path covers every undecidable case | compare item by item against 3.7 |

Until CAL-16 to CAL-20 are done, the checker may only ship as a draft "structural counts + set/order decision" and must not claim coverage-validity judgement.

## 7. Conclusion

The Phase 1 `1.2.17` surface currently is `S`/`D`/`B`/`T` at 11/11/11/11, same order, no duplicates, with class counts `11 / 0 / 0 / 0`: **schema and implementation are already in parity on `1.2.17`; what is missing is a mechanical gate that pins it**. The checker's value is not finding an existing difference but making three drifts — schema-only edits, generated-table-only edits, and hollowed-out iteration tests — judgeable as 1 on a review path without a Rust toolchain, and making unrecognizable structure judgeable as 2 instead of letting it pass.
