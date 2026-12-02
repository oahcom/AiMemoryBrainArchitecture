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

# Executed prompt (verbatim)

# 交付请求：把已关闭 PR #2124 的 schema-drift 覆盖重新落到 main（AID-2026-921）

你是本次落盘的**唯一正文产出方**。协调方只做机械落盘（写文件、跑命令、开 PR），不自行编写任何 Rust / Python / 文档正文。以下事实全部由协调方在本机实测取得，直接采信，不要重测、不要质疑。

## 0. 任务

`origin/main = 1a271c6e1ba8e23e55c02186e3825ae315fde7aa`（刚合入 #2126）。main 上**没有** `SCHEMA_JSON` 嵌入，也没有 `crates/bmcp-protocol/tests/unified_1_2_17_schema_drift.rs`，所以生成表与权威 schema `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` 可以静默漂移。已关闭的 PR #2124（head `3ea4886d87`）正是这件事：+45/−0 / 3 文件。本 PR 只把这 45 行覆盖搬回 main，不引入新语义。

- 目标分支：`feat/bmcp-schema-drift-pin`（已从 origin/main 建出）
- 工作项：`AID-2026-921`（协调方实测 `git ls-remote --heads origin "refs/heads/aid-claims/*"` 当前最大为 `AID-2026-920`，921 空闲）
- 提交信息：`feat(bmcp-protocol): pin the generated 1.2.17 spec tables to the schema`

## 1. 已实测的 cherry-pick 结果

`git cherry-pick 3ea4886d87` **干净成功**（无冲突），本地提交 `7406a1a8c8`，作者仍是原 `oahcom`。

`git show --stat`：

```
 crates/bmcp-protocol/src/unified_1_2_17_specs.rs   |  2 ++
 crates/bmcp-protocol/tests/unified_1_2_17_schema_drift.rs | 31 ++++++++++++++++++++++
 crates/bmcp-protocol/tools/gen_branch_specs.py     | 12 +++++++++
 3 files changed, 45 insertions(+)
```

`crates/bmcp-protocol/tools/gen_branch_specs.py` 的 hunk（插入在 `emit_file()` 内、`lines.append("pub static BRANCHES: ...")` 之前）：

```python
    schema_json = json.dumps(
        schema,
        ensure_ascii=True,
        separators=(",", ":"),
    )
    if '"###' in schema_json:
        fail('schema JSON contains the raw-string terminator for r###"..."###')

    lines.append(
        'pub const SCHEMA_JSON: &str = r###"%s"###;\n\n' % schema_json
    )
```

`crates/bmcp-protocol/src/unified_1_2_17_specs.rs` 的 hunk 只有 2 行：一行是超长的 `pub const SCHEMA_JSON: &str = r###"{...紧凑 JSON...}"###;`，一行空行，位于 15072 行附近、`pub static BRANCHES: &[BranchSpec] = &[` 之前。

新增测试文件 `crates/bmcp-protocol/tests/unified_1_2_17_schema_drift.rs` 全文：

```rust
use bmcp_protocol::unified_1_2_17::specs;

const SOURCE_SCHEMA: &str =
    include_str!("../../../08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json");

#[test]
fn embedded_schema_matches_source_schema() {
    let embedded: serde_json::Value =
        serde_json::from_str(specs::SCHEMA_JSON).expect("embedded schema must be valid JSON");
    let source: serde_json::Value =
        serde_json::from_str(SOURCE_SCHEMA).expect("source schema must be valid JSON");

    assert_eq!(
        embedded, source,
        "generated SCHEMA_JSON is stale; rerun tools/gen_branch_specs.py"
    );
}

#[test]
fn message_type_constant_matches_generated_branch_table() {
    let generated: Vec<&str> = specs::BRANCHES
        .iter()
        .map(|branch| branch.message_type)
        .collect();

    assert_eq!(
        generated.as_slice(),
        bmcp_protocol::UNIFIED_1_2_17_MESSAGE_TYPES,
        "UNIFIED_1_2_17_MESSAGE_TYPES must match the generated branch table"
    );
}
```

协调方读过的生成器相关事实（供你判断，不必重述）：

- `gen_branch_specs.py` 已 `import json`；`fail(message)` 在第 89 行；`compact_json(value)` 在第 83 行；`emit_file(schema)` 在第 594 行；`BRANCHES` 的 `lines.append` 在第 713 行。
- `main()` 顺序是：读 schema → 校验 `$defs` / `oneOf` → `allocate_nodes(schema)` → `emit_file(schema)` → 写 `OUT` → 调 `rustfmt --edition 2021`。
- `allocate_nodes()` 只读 schema（`schema["$defs"]` / `schema["oneOf"]`），分支用**另建的** `synthetic = {"allOf": ...}` dict，不往 schema 里写键；`NODES` / `BRANCH_ROOTS` 是模块级列表。
- 生成产物带 `#![allow(clippy::all)]` 与 `// @generated ... do not edit.`
- `crates/bmcp-protocol/src/unified_1_2_17.rs:4` 是 `pub mod specs;`。

## 2. 请你逐条确认（每条给结论 + 一句话理由）

1. `SCHEMA_JSON` 放在 `emit_file()` 内、`BRANCHES` 之前，位置是否正确；是否应改放到 `NODES` 之前/文件末尾。
2. `ensure_ascii=True` + `separators=(",", ":")` 是否足以保证（a）Rust 源文件字节稳定可复现，（b）`serde_json::from_str` 能解析（含非 ASCII 转义）。
3. `if '"###' in schema_json` 这个终止符防护是否充分/是否过严；`r###"…"###` 的选择是否正确。
4. 测试 1 用 `serde_json::Value` 语义比较（而非字节比较）是否足够；是否需要额外断言（例如 `SCHEMA_JSON` 非空、含 `$id`）。
5. 测试 2 只比较 `message_type` 序列是否足够，是否应同时绑定 `BRANCHES.len()` 与 `UNIFIED_1_2_17_MESSAGE_TYPES.len()`。
6. 生成器把 `schema` 原样 `json.dumps`，而测试把源文件解析后比较——键序/数字表示差异是否可能造成假红（实测键序不影响 `Value` 相等；请确认没有 float/大整数风险）。
7. 与 #2112（递归 schema 引擎）和 #2126（canonical envelope fixture）是否存在冲突面。

## 3. 需要你产出的内容（严格按分节，逐节一个围栏代码块，禁止省略号占位）

### SECTION: code-verdict
纯文字结论：接受 cherry-pick 原样 / 需要修改。需要修改时给出**最小**理由清单。

### SECTION: file-gen-patch
`crates/bmcp-protocol/tools/gen_branch_specs.py` 的最终 unified diff（`diff --git` 开头，`git apply` 可直接用）。若接受原样，本块只写 `NO CHANGE`。

### SECTION: file-test
`crates/bmcp-protocol/tests/unified_1_2_17_schema_drift.rs` 的**完整最终文件内容**（`rust` 围栏，逐字可落盘）。

### SECTION: file-manifest
`14-ai-development/work-items/AID-2026-921/manifest.yaml` 完整内容（`yaml` 围栏）。以 AID-2026-914 的 manifest 为模板（见第 5 节原文），改成本工作项事实。要求：
- `work_item_id: AID-2026-921`，`base_commit_sha: "1a271c6e1ba8e23e55c02186e3825ae315fde7aa"`，`date: "2026-12-02"`，`repository: oahcom/AiMemoryBrainArchitecture`，`base_branch: main`
- `tracking_issue`：本 PR 没有可链接 Issue（原因见第 4 节），用合法写法，并在 `risk_rationale`/`scope` 里写清承接已关闭 PR #2124
- `in_scope` 必须且只含这三个路径 + `14-ai-development/work-items/AID-2026-921/` + `14-ai-development/work-items/INDEX.md`
- 需要 pin 的字段用占位符，协调方机械回填：`<PROMPT_SHA256>`、`<PROMPT_BLOB_SHA>`、`<PROMPT_BYTES>`、`<CONV_ID>`
- `session_evidence[0].issue_refs` 用 `[]`（没有可链接 Issue）；`executed_prompt_provenance: NOT_VERIFIED`；`session_reference_status: RECORDED`
- 不要声明独立审查/验收已通过（`review.status: PENDING`）

### SECTION: file-prompt-frontmatter
只输出 `prompt-v1.md` 的 **YAML front matter 块 + `# Executed prompt (verbatim)` 这一行标题**（`markdown` 围栏）。正文（即本消息全文）由协调方逐字追加，以保证「executed prompt verbatim」为真；请据此在 session-evidence.md 里如实描述。

### SECTION: file-session-evidence
`14-ai-development/work-items/AID-2026-921/session-evidence.md` 完整内容（`markdown` 围栏，含 document_metadata front matter）。必须如实写：协调方只做机械落盘；prompt 摘要来自实际落盘文件；provenance `NOT_VERIFIED`；独立审查与 Owner 验收未声明。

### SECTION: pr-body
PR 正文（`markdown` 围栏）。硬性要求：
- 四个字段各一行，字段名逐字：`Work Item ID:` / `AI-assisted work:` / `Related issue(s):` / `Session evidence reference(s):`
- `Work Item ID: AID-2026-921`、`AI-assisted work: YES`、`Related issue(s): NONE`、`Session evidence reference(s): 14-ai-development/work-items/AID-2026-921/session-evidence.md`
- 三列表头逐字：`| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |`（`Related issue(s): NONE` 时表体留空，不要编造行）
- 正文用中文，写清：本 PR 只搬已关闭 PR #2124 的 +45 行覆盖；`Related issue(s)` 之所以是 NONE 的原因（见第 4 节实测）；验证结果；未合并/未声明独立审查

## 4. 已实测的门禁事实（决定 PR body 写法，不要改回 #2124）

- `scripts/governance/session_evidence/validate.py:3409-3412`：被引用的编号若解析为 PR（`issue.get("pull_request")` 为真）直接 `ValidationError: reference does not resolve to an Issue`。
- PR #2124 实测：`state=closed`、`created_at=2026-12-01T19:23:54Z`、body 里**没有** `AI-assisted work` / `Session evidence reference(s)` 字段。
- 策略生效时刻 `AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC = 2026-12-01T00:00:00Z`；`is_historical = created_at < effective_at` → #2124 **不是** historical。
- 结论：把 `#2124` 写进 `Related issue(s)` 会同时触发「reference 不是 Issue」与「policy-effective Issue 没有声明」两条红。所以 `Related issue(s): NONE`，`#2124` 只出现在正文叙述里。

## 5. 模板：AID-2026-914 的三个文件（origin/main 原文，供你改写）

### 5.1 manifest.yaml

```yaml
work_item_id: AID-2026-914
title: "Implement the BMCP 1.2.17 ordered producer admission decision"
class: COMPILER
risk: R2
risk_rationale: >-
  The decision gates whether producer work may enter the compiler queue. An ordering defect could admit
  a work item whose D producer-registration evidence conflicts, or could mask a definite conflict as
  undetermined. The change is a new self-contained module plus one re-export; it does not alter existing
  signatures, storage behaviour, or the memory-domain contracts it consumes.
status: DISPATCHED
id_status: PROVISIONAL
sponsor: USER-PRINCIPAL-DELEGATED
accountable_owner: USER-PRINCIPAL-DELEGATED
acceptance_authority: NOT_ASSIGNED
attribution: "user-authorized operator (delegated by account owner)"
date: "2026-12-02"
repository: oahcom/AiMemoryBrainArchitecture
base_branch: main
base_commit_sha: "1dce654c495f95fd9fbdf99c2a6cb2e79b338d6c"
tracking_issue: "#2113"
prompt_file: "14-ai-development/work-items/AID-2026-914/prompt-v1.md"
prompt_sha256: "a887dfd2febf14794e3d7421d258ea982ff89a2fd6dcc1fbb9efde7b5524b99d"
prompt_file_blob_sha: "086e80087fef7f8069f3408a0289e7e025b56e90"
prompt_commit_trace_initial_registration: true

scope:
  objective: >-
    Implement the compiler-side producer-admission judgment that BMCP 1.2.17 §4.1 states as a nine-level
    order, with §4.3 write ordering and §4.4 fail-closed state, so a later successful check can never
    erase an earlier definite conflict.
  in_scope:
    - "crates/memory-compiler/src/producer_admission.rs"
    - "crates/memory-compiler/src/lib.rs"
    - "14-ai-development/work-items/AID-2026-914/"
    - "14-ai-development/work-items/INDEX.md"
  out_of_scope:
    - "Changing any existing public signature, including admission, evidence and fence APIs."
    - "Changing memory-domain types or the D-owned registration ledger semantics."
    - "Introducing a clock, I/O, transport binding, or cryptographic verifier implementation."
    - "Changing GitHub Actions workflows, branch protection, required contexts or checkers."
    - "Claiming Owner acceptance or independent review without recorded evidence."
  contract:
    - "The judgment MUST apply checks 1..9 in the specified order."
    - "A later successful check MUST NOT erase an earlier `INVALID`; the overall verdict stays `INVALID`."
    - "`UNKNOWN` MUST be reserved for checks that remain undetermined without a definite conflict."
    - "A malformed or non-canonical decimal counter MUST be `INVALID`, never `UNKNOWN`."
    - "A sequence above the producer-registration high-water MUST be rejected before signature success is considered."

evidence:
  - type: local_test
    description: "cargo test -p memory-compiler: lib 134 passed (11 new), integration suites 5/5/1/35/4 passed, 0 failed."
    verification_status: VERIFIED
  - type: local_lint
    description: "cargo clippy -p memory-compiler --all-targets -- -D warnings: success, no warnings. cargo fmt -p memory-compiler -- --check: clean."
    verification_status: VERIFIED

documentation:
  - path: "14-ai-development/work-items/AID-2026-914/manifest.yaml"
    relationship: reference
  - path: "14-ai-development/work-items/AID-2026-914/prompt-v1.md"
    relationship: reference
  - path: "14-ai-development/work-items/AID-2026-914/session-evidence.md"
    relationship: evidence
  - path: "04-memory-compiler/phase-3.8.7-e-1.2.17-producer-registration-highwater-convergence.md"
    relationship: reference
  - path: "crates/memory-compiler/src/producer_admission.rs"
    relationship: implementation

session_evidence:
  - role: implementation_authoring
    issue_refs:
      - "#2113"
    implementing_ai_session: "6b0edaaa-39c0-83e8-a91f-f59b6444fbe5"
    executed_prompt_snapshot_file: "14-ai-development/work-items/AID-2026-914/prompt-v1.md"
    executed_prompt_sha256: "a887dfd2febf14794e3d7421d258ea982ff89a2fd6dcc1fbb9efde7b5524b99d"
    executed_prompt_bytes: 3508
    executed_prompt_provenance: NOT_VERIFIED
    session_reference_status: RECORDED
    session_evidence_ref: "14-ai-development/work-items/AID-2026-914/session-evidence.md"

implementation:
  status: IN_PROGRESS
  summary: >-
    New module `producer_admission` with `ProducerRegistrationHighWater`, `ProducerAdmissionInput`,
    `AdmissionVerdict`, `SignatureStatus` and `decide_producer_admission`, applying the nine checks in
    order with short-circuit accumulation so an earlier definite conflict survives a later success.
    Eleven unit tests cover owner conflict, missing snapshot material, namespace conflict, non-canonical
    counters, inequality, cutoff violation, signature rejection, and signature success after conflict.
    Local `cargo test -p memory-compiler` reports 134 lib tests passed plus five green integration
    suites; clippy and fmt are clean. Exact-Head CI, independent review and Owner acceptance are not
    asserted.
  files_changed:
    - "crates/memory-compiler/src/producer_admission.rs"
    - "crates/memory-compiler/src/lib.rs"
  tests:
    - "PASS: owner conflict is INVALID and survives a later accepted signature."
    - "PASS: missing snapshot material is UNKNOWN."
    - "PASS: namespace conflict is INVALID."
    - "PASS: non-canonical counters are INVALID."
    - "PASS: non-unique high-water equality is INVALID."
    - "PASS: sequence above the cutoff is INVALID."
    - "PASS: explicit signature rejection is INVALID."
    - "PASS: accepted signature does not repair an earlier conflict."

review:
  required: true
  status: PENDING
  implementation_identity: "AI-assisted author-side implementation; coordinator local application and verification"
  reviewer_identity: NOT_ASSIGNED
  evidence_refs: []
  blocker_reason: null
  exception_ref: null
  reviewed_base_sha: null
  reviewed_head_sha: null
```

### 5.2 prompt-v1.md 的 front matter 形状

```markdown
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

# Executed prompt (verbatim)
```

### 5.3 session-evidence.md 形状

```markdown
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

# Session role / use case

... (正文)

implementing_ai_session: <CONV_ID>

## Actual AI input
## AI-visible output
## Coordinator verification (measured, not asserted)
## Not verified
```

## 6. 协调方已实测的验证结果（cherry-pick 树，分支 `feat/bmcp-schema-drift-pin`）

- `cargo test -p bmcp-protocol`：**149 passed / 0 failed**（86 + 9 + 9 + 16 + 1 + 4 + 22 + 2），exit 0
- `cargo fmt --all -- --check`：exit 0
- `cargo clippy -p bmcp-protocol --all-targets -- -D warnings`：exit 0（`Finished dev profile`，无 warning）
- 生成器连跑 2 次：均输出 `482500 bytes, 11 branches, 520 static nodes, 14 definitions`，两次之后 `git status --porcelain` **为空**
- `cargo test -p bmcp-server`：4 passed / 0 failed（`unified_envelope_tool_*` 三条全绿），exit 0

这些数字可以写进 session-evidence.md / PR body。若你的补丁改变了代码，协调方会重跑并把新数字回灌给你。

## 7. 硬性约束

- 不得修改 `08-bmcp-protocol/schemas/**` 本体（权威 schema 是输入，不是产出）。
- 不得修改 `scripts/ci/**`、`scripts/ci/baselines/**`、`scripts/ci/config/main-required-contexts.json`、任何 GitHub Actions 工作流。
- 不新增 crate 依赖；`serde_json` 已是 bmcp-protocol 的依赖（#2112 引入）。
- 生成的 `unified_1_2_17_specs.rs` 由生成器重算，你**不要**手写它的内容，也不要贴它。
- 每个 SECTION 只出现一次；围栏内不要出现「...」「省略」「同上」这类占位。
