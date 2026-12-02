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
      last_verified_date: "2026-12-01"
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

## Turn 1 — TAB-G1..G5 proof ownership ruling and implementation deliverables

你是本仓库（oahcom/AiMemoryBrainArchitecture）此项变更的唯一正文作者。下面的材料由执行泳道采集，**不含结论**。你负责：判定口径裁决、契约文档最小 diff、登记表 Rust 改动 diff。执行方只做机械落盘与验证，不回写、不补全、不改写你的任何文字。

## 0. 变更目标（Owner 已裁，不可推翻）

Owner 裁定原文：「TAB-G1..G5 口径改挂文档侧」。

即：`TAB-G1..G5` 当前在 `crates/memory-storage-sqlite/tests/sc_checkpoint_registry.rs` 里被登记为 `Unimplemented`（crates 无法证明），而它们的定义与 Closure 判定实际存在于 `13-engineering-decisions/technology-architecture-blueprint.md` 的 TAB-001 Freeze Gates 段（且该处已给 `Closure: PASS / CLOSED`）。需要把「由谁证明」的归属写进契约文档，并同步登记表，使登记表不再把文档侧冻结门当成 crates 待实现能力，同时**不放绿**任何证据门。

## 1. 环境与硬约束

- 基线：`origin/main` = `1a271c6e1ba8e23e55c02186e3825ae315fde7aa`。
- 平台 Windows / PowerShell，禁止 WSL；Rust 裸 `cargo` 可用。
- 允许改动的文件（白名单，越界即被门禁拦）：
  1. `10-storage-consistency/storage-physical-consistency-contract.md`
  2. `docs/en/10-storage-consistency/storage-physical-consistency-contract.md`
  3. `docs/zh-CN/10-storage-consistency/storage-physical-consistency-contract.md`
  4. `crates/memory-storage-sqlite/tests/sc_checkpoint_registry.rs`
  5. `14-ai-development/work-items/AID-2026-921/manifest.yaml`（新建）
  6. `14-ai-development/work-items/AID-2026-921/prompt-v1.md`（新建）
  7. `14-ai-development/work-items/AID-2026-921/session-evidence.md`（新建）
  8. `14-ai-development/work-items/INDEX.md`（仅新增一行）
- 禁止：`scripts/ci/baselines/**`、`scripts/ci/config/main-required-contexts.json`、`08-bmcp-protocol/schemas/**`、其它 crate 的测试、`Cargo.toml`、任何合并/关闭他人 PR 的动作。
- 提交信息固定：`docs(10-storage-consistency): assign TAB-G1..G5 proof ownership`。

## 2. 事实材料（实测，逐字）

### 2.1 TAB-G1..G5 的定义与 Closure 判定（`13-engineering-decisions/technology-architecture-blueprint.md` L761-783，逐字）

```
## TAB-001 Freeze Gates (TAB-G1..G5) & Vertical Slice E2E-VS-01

**TAB-001 Freeze Rule:** TAB-G1 through TAB-G5 remain mandatory, independently verifiable freeze gates; passing one gate MUST NOT be interpreted as passing any other gate or as authorization to bypass outstanding acceptance requirements.

**TAB-G1 — Contract Freeze:** Required domain boundaries, terminology, ownership, invariants, and cross-module interfaces MUST be explicitly documented and accepted by their accountable owners.

**Closure: PASS / CLOSED.** Evidence: TAB-001; TAB-G1

**TAB-G2 — Data and Persistence Freeze:** Canonical Memory ownership, identity, lifecycle, consistency, retention, and deletion semantics MUST be specified without unresolved ownership conflicts.

**Closure: PASS / CLOSED.** Evidence: TAB-001; TEC-006; TAB-G2

**TAB-G3 — API and Protocol Freeze:** Public interfaces, schemas, versioning, error semantics, idempotency, and compatibility obligations MUST have explicit contracts and validation criteria.

**Closure: PASS / CLOSED.** Evidence: TAB-001; TAB-G3

**TAB-G4 — Security and Governance Freeze:** Authorization, capability boundaries, auditability, privacy, and global Forget obligations MUST have testable acceptance criteria.

**Closure: PASS / CLOSED.** Evidence: TAB-001; TAB-G4

**TAB-G5 — Evidence and Release Freeze:** Required automated tests, integration evidence, operational checks, owner sign-offs, and release criteria MUST be satisfied before declaring the architecture frozen.

**Closure: PASS / CLOSED.** Evidence: TAB-001; TAB-G5
```

同文件 L811 另有 Freeze Boundary 段：`E2E-VS-01 demonstrates an integration path, not completion of TAB-G1..G5`。

### 2.2 契约里对 TAB-G1..G5 的全部引用（三份副本一致，仅语言不同）

- 根副本 `10-storage-consistency/storage-physical-consistency-contract.md` L370-376（逐字）：

```
FTS5 is admitted for merge only as an external-content index with concurrent tests. Its status is automatically upgraded from `TO_VALIDATE` to `DECIDED` once all of the following conditions pass:

1. `SC-04..18` pass.
2. `TAB-G1..G5` pass.
3. Forget-erasure consistency passes.

All three promotion conditions are mandatory. Until all three pass, FTS5 retains `TO_VALIDATE` status. Implementation claims or partial evidence do not independently authorize promotion.
```

- `docs/zh-CN/...` L366-370 对应中文：「1. `SC-04..18` 全部通过。 2. `TAB-G1..G5` 全部通过。 3. Forget 擦除一致性通过。」
- **契约正文（§1-§9，含 §8 检查点表）内没有任何一处定义 TAB-G1..G5**：§8 表只有 SC-01..SC-18 行，没有 TAB-G 行。TAB-G1..G5 只在 §10（Owner Ruling 2026-12-01）作为 FTS5 升格条件被点名。

### 2.3 §8 表格与计数行自相矛盾（PR #2117 评论区已记录，本次需你给最小修法）

三份副本的 §8 表行内容一致（SC-01..SC-18 共 18 行），按「Class」列实际分布：
- `DOCUMENTED_ONLY`：SC-01、SC-02、SC-03 → 3 行
- `EVIDENCE_CLOSED`：SC-07、SC-08、SC-09、SC-11、SC-14、SC-15、SC-16 → 7 行
- `EVIDENCE_REQUIRED`：SC-04、SC-05、SC-06、SC-10、SC-12、SC-13、SC-17、SC-18 → 8 行

三份副本的计数行（逐字）：

- 根副本 L263：
`**Count:** 18 checkpoints; 3 \`DOCUMENTED_ONLY\`; 15 \`EVIDENCE_CLOSED\`. All SC-04..18 checkpoints have independently recorded closure evidence. The eight evidence-required rows are deliberately FAIL at this candidate baseline. No row constitutes a Gate A PASS.`
- `docs/en/...` L254：与根副本同文。
- `docs/zh-CN/...` L258：
`**计数：** 18 个检查点；10 个 \`DOCUMENTED_ONLY\`；8 个 \`EVIDENCE_REQUIRED\`。本候选基线有意将 8 个证据必需项标为 FAIL。没有任何一项构成 Gate A PASS。`

即：根/EN 的 `15 EVIDENCE_CLOSED` 与表格的 7 行不符，且与同句「eight evidence-required rows」冲突；ZH 的 `10 DOCUMENTED_ONLY` 与表格的 3 行不符。三份副本互相也不一致。

### 2.4 登记表现状（`crates/memory-storage-sqlite/tests/sc_checkpoint_registry.rs`，435 行，逐字节片段）

模型与 TAB 段（L1-12、L144-175 逐字）：

```rust
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Disposition {
    Executed,
    Unimplemented,
}

struct Entry {
    id: &'static str,
    disposition: Disposition,
    evidence: &'static [&'static str],
    missing: &'static [&'static str],
}

const TAB_GATES: [Entry; 5] = [
    Entry {
        id: "TAB-G1",
        disposition: Disposition::Unimplemented,
        evidence: &[],
        missing: &["documentation freeze and accountable-owner acceptance of domain boundaries, terminology, ownership, and invariants"],
    },
    Entry {
        id: "TAB-G2",
        disposition: Disposition::Unimplemented,
        evidence: &[],
        missing: &["documentation freeze and accountable-owner acceptance of canonical ownership, identity, lifecycle, consistency, retention, and deletion semantics"],
    },
    Entry {
        id: "TAB-G3",
        disposition: Disposition::Unimplemented,
        evidence: &[],
        missing: &["documentation freeze and accountable-owner acceptance of interfaces, schemas, versioning, error semantics, idempotency, and compatibility obligations"],
    },
    Entry {
        id: "TAB-G4",
        disposition: Disposition::Unimplemented,
        evidence: &[],
        missing: &["documentation freeze and accountable-owner acceptance of authorization, capability boundaries, auditability, privacy, and global Forget obligations"],
    },
    Entry {
        id: "TAB-G5",
        disposition: Disposition::Unimplemented,
        evidence: &[],
        missing: &["automated evidence, operational checks, owner sign-offs, and release criteria satisfying the architecture freeze"],
    },
];
```

FTS5 门（L177-200 逐字）：

```rust
const FTS5_GATE: [Entry; 3] = [
    Entry {
        id: "FTS5-SC-04..18",
        disposition: Disposition::Unimplemented,
        evidence: &[],
        missing: &["SC-06", "SC-07", "SC-10", "SC-16", "SC-17", "SC-18"],
    },
    Entry {
        id: "FTS5-TAB-G1..G5",
        disposition: Disposition::Unimplemented,
        evidence: &[],
        missing: &["TAB-G1", "TAB-G2", "TAB-G3", "TAB-G4", "TAB-G5"],
    },
    Entry {
        id: "FTS5-forget-erasure-consistency",
        disposition: Disposition::Unimplemented,
        evidence: &[],
        missing: &[
            "physical purge of forgotten canonical version rows",
            "physical erasure of forgotten content-bearing FTS5 data",
            "post-rebuild and post-VACUUM physical erasure evidence",
        ],
    },
];
```

全部 6 个测试（L202-435 的语义，逐字保留关键行）：

1. `registry_covers_every_sc_checkpoint_exactly_once`：SC id 序列精确比对；**L242-247 硬断言 TAB 全部 `Unimplemented`**：
```rust
    let expected_tab = ["TAB-G1", "TAB-G2", "TAB-G3", "TAB-G4", "TAB-G5"];

    for (entry, expected) in TAB_GATES.iter().zip(expected_tab.iter()) {
        assert_eq!(entry.id, *expected);
        assert_eq!(entry.disposition, Disposition::Unimplemented);
    }
```
之后断言 id 唯一且 `assert_eq!(ids.len(), 23)`。
2. `every_executed_entry_names_a_test_that_exists`：对每个 `Executed` 条目，`evidence` 非空，且每个名字必须在 5 个 `include_str!` 源里存在字面 `fn {name}(`；源为 `sc_physical_evidence.rs`、`sc_fts5_erasure.rs`、`memory-event-store-sqlite/tests/sc_owner_boundary.rs`、`memory-event-store-sqlite/tests/sc_authority_restore_evidence.rs`、`sc_checkpoint_registry.rs` 自身。
3. `every_unimplemented_entry_names_the_missing_capability`：`Executed` 要求 `evidence` 非空且 `missing` 为空；`Unimplemented` 要求 `missing` 非空且 `evidence` 为空（即 **FAIL-CLOSED：不可能既计证据又标未实现**）。
4. `fts5_promotion_gate_is_not_ready_and_lists_every_blocker`：断言 `!ready`（`SC_CHECKPOINTS` 全绿 ∧ `TAB_GATES` 全绿 ∧ `FTS5_GATE[2]` 绿 才 ready），并断言 blockers 序列精确等于 14 个 id：`SC-06, SC-07, SC-10, SC-16, SC-17, SC-18, TAB-G1..G5, FTS5-SC-04..18, FTS5-TAB-G1..G5, FTS5-forget-erasure-consistency`。
5. `no_unimplemented_checkpoint_is_counted_as_evidence`：任一 `Unimplemented` 条目不得出现在任何 `Executed` 条目的 `evidence` 里；另有 3 条「诊断测试不算关闭」的负向断言。
6. L407-435 五个 `#[ignore]` 占位测试，逐字：
```rust
#[test]
#[ignore = "TAB-G1: documentation and accountable-owner contract freeze cannot be triggered by crates"]
fn tab_g1_contract_freeze_is_not_a_crates_level_gate() {
    panic!("TAB-G1 requires documented and accepted owner decisions");
}
```
G2/G3/G4/G5 同构，`#[ignore]` 理由分别为「canonical data and persistence ownership freeze requires documentation and accountable-owner acceptance」「API and protocol freeze requires documented contracts and accountable-owner acceptance」「security and governance freeze requires documented controls and accountable-owner acceptance」「evidence and release freeze requires operational evidence and accountable-owner sign-offs」。

SC 侧现状：`Executed` 9 条（SC-04、05、08、09、11、12、13、14、15）各带 1-2 个测试函数名；`Unimplemented` 6 条（SC-06、07、10、16、17、18）。注意：`SC-07` 在 §8 表里是 `EVIDENCE_CLOSED`，在登记表里是 `Unimplemented`（这份不对称是既有事实，本次不作为改动目标，只供你判断是否要写进口径说明）。

### 2.5 PR #2117 评论区已记录的契约缺陷（本次的输入约束）

1. §8 表格与计数行自相矛盾（见 2.3）。
2. `crates/memory-storage-sqlite/src/fts5.rs` 里名为 `sc_04_…` 的单测与契约 checkpoint 同名不同义（同名不同义，不能作为 SC-04 的关闭证据来源）。
3. `memories_fts` 实为 content-bearing（M6 已在 #2138 改成 external-content）。
4. 登记表把 `TAB-G1..G5` 登记为 crates 待实现能力，但文档侧已给 `Closure: PASS / CLOSED`。

### 2.6 门禁脚本（实测存在，路径为仓库真实路径）

- `python scripts/check_document_management.py`：front matter 元数据机检，当前干净树 exit 0，仅输出 `note: DM-10 …`。该文档 front matter 关键字段：`approval_applicability: Not-Applicable-To-Current-Version`、`modification_status: Pending-Reapproval`、`approved_version.value: a65bd813e87f54196cc3477bfdadc4cf3fb47415f95b0e1a339f8d57bc9a60c8`（content-hash scheme）。
- `python scripts/check_bilingual_docs.py`：按改动路径做三副本配对；PR body 另需 `BILINGUAL-MANIFEST: COMPLETE`。
- `python scripts/ci/check_markdown_link_integrity.py`。
- `python scripts/ci/check_work_item_registry.py --tree HEAD`：要求新工作项目录存在、ID 形如 `AID-[0-9]{4}-[0-9]{3}`、manifest 过 `00-governance/schemas/work-item-registry.schema.json`、`prompt_sha256` pin、以及在 `14-ai-development/work-items/INDEX.md` 有投影行。
- `cargo test -p memory-storage-sqlite --test sc_checkpoint_registry`（只跑这个测试二进制）。

## 3. 你必须产出的内容

严格按下面 5 个块输出，每个块用给定标记行包裹，块外不要写任何额外文字（不要前言、不要总结、不要「希望这对你有帮助」）。所有 EDIT 块必须是**可机械套用的 SEARCH/REPLACE**：SEARCH 段必须逐字来自上文材料或该文件现文，且在该文件中唯一出现；REPLACE 段是替换后的完整文本，缩进/换行与原文风格一致（LF）。

### BLOCK A — 归属裁决表（Markdown 表，5 行）

列：`Gate | 定义载体 | 由谁证明 | 判据 | 为什么`。每行给出 TAB-G1..G5 的最终归属：`文档侧（technology-architecture-blueprint.md TAB-001）` 或 `crates 侧`，并给出可复核判据（谁能重跑什么）。必须明确：归属不是「谁写得多」，而是「该门的判定谓词在哪一层可被证伪」。若某门的谓词确实只能在 crates 侧证伪，就写 crates 侧并说明为什么不能挂文档侧。

### BLOCK B — 不可挂清单

逐条列出「不能挂文档侧」的 gate（若全部可挂，写一行 `NONE`），每条给一句不可挂理由。禁止为了变绿硬挂。

### BLOCK C — 契约文档 EDIT 块（三份副本，最小 diff）

只新增/修订口径段，不重写全文。要求：
- 在 §10 的 FTS5 升格条件附近或 §8 之后新增一个**最小口径小节**，把 TAB-G1..G5 的证明归属写清（谁证明、证据在哪、crates 只登记不判绿）。
- 修正 §8 计数行使其与表格实际分布一致（三份副本各自一致）。
- 不要改动 front matter 的 `modification_status` / `approval_applicability` / `approved_version` 值；不要新增 `DECIDED`/`CLOSED` 之外的裁决词；不要把任何 `EVIDENCE_REQUIRED` 行改成 PASS。
- 三份副本必须语义一致（EN 英文、ZH 中文、根副本英文，风格与各自现文一致）。
格式：
```
=== EDIT file=<repo-relative-path> (#1)
--- SEARCH
<逐字原文，唯一>
--- REPLACE
<替换文本>
=== END
```

### BLOCK D — 登记表 Rust EDIT 块

目标语义（择一或组合，由你判）：把 TAB-G1..G5 从「crates 待实现能力」改为「文档侧已冻结、crates 不判定」的表示。硬要求：
- 保持 `Disposition` 二元语义可解析、保持 FAIL-CLOSED（即任何 gate 都不得因本次改动被算作「已执行/已关闭」而让 `fts5_promotion_gate_is_not_ready_and_lists_every_blocker` 的 `!ready` 断言失效）。
- `registry_covers_every_sc_checkpoint_exactly_once` 里对 TAB 全 `Unimplemented` 的硬断言必须相应调整（或保留但换表示），不得留下与新表示冲突的断言。
- blockers 列表断言若字段值变化需同步，保持 14 个 blocker 精确可复现。
- 允许：新增字段（如同 `Disposition` 之外的 `ProofOwner`/`Owner` 枚举）、改 `missing` 文案、改 `#[ignore]` 理由文字、新增一个断言「TAB 归属为文档侧」。不允许：删除测试、`#[ignore]` 掉任何当前非 ignore 的测试、放宽任何 `assert`、让 `cargo test` 需要网络。
- 必须给出完整可套用的 SEARCH/REPLACE（含 TEST 数量、`ids.len()` 之类常量若受影响）。

### BLOCK E — CRATES 侧不可证伪声明（若 BLOCK B 非 NONE）

给出一段可放进契约文档正文的短句，说明为何这些门在本候选范围内不被 crates 证明。若 BLOCK B 为 NONE，此块输出 `NONE`。

## 4. 判定纪律

- 你看到的事实若与某条结论冲突，以事实为准，并把冲突点写进 BLOCK A 的「为什么」列。
- 不许出现「待补充」「TBD」「由后续 PR 决定」这类把判定推给未来的措辞；本次就要给出归属。
- 不许把 `SC-04..18` 的任何行改绿；`FTS5` 仍必须 `TO_VALIDATE`。
- 输出语言：BLOCK A/B/E 用简体中文（技术标识符保持原文）；BLOCK C 按各副本语言；BLOCK D 为 Rust 代码。

## Turn 2 — Byte-exact BLOCK C contract edit redelivery

你上一轮的 BLOCK C 无法机械落盘：SEARCH/REPLACE 段被包在行内反引号里，还把 `### TAB-G1..G5 proof ownership` 标题当成正文混进了 REPLACE 段。执行方需要**字节级原文**，不能靠猜格式与位置。

请重发 BLOCK C，规则：

1. 每个 EDIT 用三行结构，段内容一律放在 ```` ```text ```` 围栏内（围栏本身不带反引号内容），围栏内就是你希望文件里出现/被替换掉的**精确字节**，不要包反引号、不要加解释行、不要加缩进。
2. SEARCH 必须是文件里现在的连续原文（唯一匹配）；REPLACE 是替换后的连续原文。若 REPLACE 跨越多段并包含新标题，就把它作为**一整块连续文本**给出，明确首尾。
3. 位置裁决：新增小节放在 §8 计数段落之后、`## 9.` 之前。请用 `### 8.1 TAB-G1..G5 proof ownership`（EN/根副本）与 `### 8.1 TAB-G1..G5 证明归属`（ZH）作为标题，保持现有文档的标题层级风格（该文档已有 §2.1/§3.1/§6.1 这类三级小节）。
4. 计数行修正也要一并包含在同一块的 SEARCH 里（即 SEARCH = 现计数段一行，REPLACE = 新计数段 + 空行 + 新小节两段）。这样一次编辑落地，避免两次编辑冲突。
5. 三份副本各出 1 个 EDIT：根副本与 EN 用英文正文（可用同一英文措辞），ZH 用中文正文。三份语义必须一致。
6. 禁止再出现「本块为示意」「按你判断调整」之类文字；只要最终字节。

其它块（A/B/D/E）已可用，不要重发；不要复述裁决表。

## Turn 3 — Clippy correction and work-item registration artifacts

继续本项变更的剩余交付物。第一轮裁决与契约/登记表改动已按你的 SEARCH/REPLACE 字节级落盘，实测：

- `cargo test -p memory-storage-sqlite --test sc_checkpoint_registry` → `test result: ok. 5 passed; 0 failed; 5 ignored`
- `git diff --stat`：三份契约副本各 `+8/-1`，登记表 `+31/-5`
- 编译警告 1 条：`warning: variant `Crates` is never constructed`
- CI 的 `clippy` 是**必需上下文**且为 `cargo clippy --workspace --all-targets -- -D warnings` → 该警告会让必需检查变红。

当前登记表顶部（已落盘）实际字节：

```rust
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Disposition {
    Executed,
    Unimplemented,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum ProofOwner {
    Crates,
    Document,
}

const TAB_GATE_PROOF_OWNERS: [ProofOwner; 5] = [
    ProofOwner::Document,
    ProofOwner::Document,
    ProofOwner::Document,
    ProofOwner::Document,
    ProofOwner::Document,
];
```

登记测试已落盘的实际字节（`registry_covers_every_sc_checkpoint_exactly_once` 内）：

```rust
    let expected_tab = ["TAB-G1", "TAB-G2", "TAB-G3", "TAB-G4", "TAB-G5"];

    for (index, (entry, expected)) in TAB_GATES.iter().zip(expected_tab.iter()).enumerate() {
        assert_eq!(entry.id, *expected);
        assert_eq!(entry.disposition, Disposition::Unimplemented);
        assert_eq!(TAB_GATE_PROOF_OWNERS[index], ProofOwner::Document);
    }

    assert!(TAB_GATE_PROOF_OWNERS
        .iter()
        .all(|owner| *owner == ProofOwner::Document));
```

`TAB_GATES` 五条的 `missing` 已改为 `"document-side proof ownership: …"` 措辞，`FTS5_GATE`、`SC_CHECKPOINTS`、其余四个测试与五个 `#[ignore]` 占位测试未改动。

## 本轮要产出 5 个块（仍用 BLOCK 标题，块外不要任何文字）

### BLOCK F — clippy 修复 EDIT（Rust）

给出可机械套用的 SEARCH/REPLACE，使 `cargo clippy --workspace --all-targets -D warnings` 在只改这一个测试文件的前提下不再报 `never constructed`。禁止用删除 `ProofOwner` 枚举来消警告（归属语义必须保留），禁止 `#[ignore]`，禁止改变任何断言。SEARCH 段必须是上面给出的已落盘字节之一，唯一匹配。

### BLOCK G — `14-ai-development/work-items/AID-2026-921/manifest.yaml` 全文

字段必须过 `00-governance/schemas/work-item-registry.schema.json`，形制对齐下面这份同仓先例（AID-2026-906），但内容按本次变更重写：

```yaml
work_item_id: AID-2026-906
title: "Apply OWNER rulings 1 and 4 (2026-12-01): crate topology map and storage single authority / FTS5 admission"
class: DOC/GOVERNANCE
risk: R1
risk_rationale: >-
  Documentation-only application of two existing OWNER decisions. ...
status: IN_REVIEW
id_status: PROVISIONAL
sponsor: USER-PRINCIPAL-DELEGATED
accountable_owner: USER-PRINCIPAL-DELEGATED
acceptance_authority: "Owner acceptance not recorded"
attribution: "user-authorized operator (delegated by account owner)"
date: "2026-12-01"
repository: oahcom/AiMemoryBrainArchitecture
base_branch: main
base_commit_sha: "c75df57270457d43e52361069dc7738efcf572b9"

scope:
  objective: >-
    ...
  included:
    - "..."
  excluded:
    - "..."

evidence: 14-ai-development/work-items/AID-2026-906/session-evidence.md

documentation:
  - {path: "14-ai-development/work-items/AID-2026-906/prompt-v1.md", relationship: reference}
  - {path: "14-ai-development/work-items/AID-2026-906/session-evidence.md", relationship: evidence}
  - {path: "ARCHITECTURE_ROADMAP.md", relationship: normative}

session_evidence:
  - role: DOCUMENTATION_AUTHOR
    issue_refs: ["NONE"]
    implementing_ai_session: 6b0edaf3-9f00-83ec-953b-bdf4934ded5d
    session_evidence_ref: 14-ai-development/work-items/AID-2026-906/session-evidence.md
    executed_prompt_snapshot_file: 14-ai-development/work-items/AID-2026-906/prompt-v1.md
    executed_prompt_sha256: "88ab6de3476e3298a182b661ed24cfce3cc9a36b1d1bbf25b645fc5579b4d5d3"
    executed_prompt_bytes: 10860
    executed_prompt_provenance: NOT_VERIFIED
    session_reference_status: RECORDED

implementation:
  status: IMPLEMENTED
  summary: >-
    ...
  files_changed: ["ARCHITECTURE_ROADMAP.md", "14-ai-development/work-items/AID-2026-906/manifest.yaml"]

review:
  required: true
  status: PENDING
  implementation_identity: NOT_AVAILABLE
  reviewer_identity: NOT_ASSIGNED
  evidence_refs: []
  blocker_reason: "No independent review recorded; the authoring session is not an independent reviewer of its own documents."
  exception_ref: null
  reviewed_base_sha: null
  reviewed_head_sha: null

acceptance:
  status: NOT_ASSIGNED
  record_ref: ""
  acceptance_authority: "USER-PRINCIPAL-DELEGATED (no Owner acceptance decision is asserted)"

prompt_file: "14-ai-development/work-items/AID-2026-906/prompt-v1.md"
prompt_sha256: "88ab6de3476e3298a182b661ed24cfce3cc9a36b1d1bbf25b645fc5579b4d5d3"
prompt_file_blob_sha: "026a836f077f00efef99dc67f5a162053e2bc07f"
prompt_commit_trace_initial_registration: true
```

本次事实（供你写 objective/included/excluded/summary）：
- 变更文件共 8 个：三份契约副本、`crates/memory-storage-sqlite/tests/sc_checkpoint_registry.rs`、`14-ai-development/work-items/AID-2026-921/{manifest.yaml,prompt-v1.md,session-evidence.md}`、`14-ai-development/work-items/INDEX.md`。
- 契约侧改动：§8 计数行与表格实际分布对齐（3 `DOCUMENTED_ONLY` / 7 `EVIDENCE_CLOSED` / 8 `EVIDENCE_REQUIRED`），并新增 §8.1 小节写 TAB-G1..G5 的文档侧证明归属。
- 登记表侧改动：新增 `ProofOwner` 与 `TAB_GATE_PROOF_OWNERS`（五门全 `Document`），TAB 五条 `missing` 改为文档侧归属措辞，登记测试增加归属断言；`Disposition` 仍为 `Unimplemented`，`FTS5_GATE` 不变，14 个 blocker 顺序不变，`ids.len() == 23` 不变。
- 会话：`chatgpt-session-ops` P0 API，账号 `acct6`，会话 `6b0f9116-98c0-83ee-ab39-f638975fe631`，两轮投递。
- 基线 `origin/main` = `1a271c6e1ba8e23e55c02186e3825ae315fde7aa`。

占位符纪律：以下字面量原样写进 YAML，由执行方机械替换后提交（不要自行编造数值）：`__BASE_SHA__`（基线 sha）、`__PROMPT_SHA256__`、`__PROMPT_BLOB_SHA__`、`__PROMPT_BYTES__`、`__PR_NUMBER__`、`__HEAD_SHA__`。`executed_prompt_provenance: NOT_VERIFIED` 必须保留（prompt 快照的 front matter 是投递后加上的）。

### BLOCK H — `14-ai-development/work-items/AID-2026-921/prompt-v1.md` 的 front matter 与轮次标题

`prompt-v1.md` 的结构裁决为：YAML front matter（你写）+ 轮次标题（你写）+ 两轮提示词正文的**逐字字节**（由执行方从投递文件 `.p1.md`、`.p2.md` 原样追加，你不得复述或改写）。因此本块只给：
1. 完整 `document_metadata` front matter（须过 `scripts/check_document_management.py`；同款先例见 AID-2026-906/session-evidence.md 的 front matter，`role` 按其语义取 `work-record` 或等价合法值，域为 `ai-development`）；
2. 两个轮次分隔标题的精确字节（形如 `## Turn 1 — <你的定语>` / `## Turn 2 — <你的定语>`），放在 front matter 之后、正文之前。
不要输出提示词正文，不要输出 `# 标题` 以外的解释。

### BLOCK I — `14-ai-development/work-items/AID-2026-921/session-evidence.md` 全文

结构对齐 AID-2026-906/session-evidence.md（`# Session role / use case`、`# Actual AI input`、`# AI-visible output`、Limits 段），内容按本轮回事实重写。必须如实写清：
- 两轮投递，账号 `acct6`，会话 `6b0f9116-98c0-83ee-ab39-f638975fe631`；
- 第一轮产出 BLOCK A/B/C/D/E（裁决表、不可挂清单、三副本 diff、登记表 diff、不可证伪声明）；
- 第二轮产出 BLOCK C 的字节级重发（首版含行内反引号与混排标题，不可机械落盘，故要求重发）、clippy 修复、工作项制品；
- 所有正文由该会话产出，执行泳道只做投递、解析、落盘、跑门禁、开 PR；
- 五门的最终归属与「为什么」；
- 未主张任何 Owner 接受、未把任何 `SC-04..18` 行或 FTS5 状态改绿。
占位符同上（`__PROMPT_SHA256__` 等仅在你确实引用数值时使用）。

### BLOCK J — INDEX.md 新增行 + PR body

1. INDEX 行：`14-ai-development/work-items/INDEX.md` 表尾新增一行，列结构逐字对齐下面这份同仓先例（8 列，`|` 分隔，标题用短横线 `-` 而不是破折号）：

```
| [AID-2026-906](AID-2026-906/manifest.yaml) | Apply OWNER rulings 1 and 4 (2026-12-01): crate topology map and storage single authority / FTS5 admission | USER-PRINCIPAL-DELEGATED | DOC/GOVERNANCE / R1 | IN_REVIEW - roadmap gains the 4-to-13 crate map with crates/brain-cli as the E2E-VS-01 entry; storage section 10 records D as sole logical Fence/Cursor issuer (DECIDED) and FTS5 TO_VALIDATE with promotion conditions; PR #2081 | `prompt-v1.md` - SHA-256 `88ab6de3476e3298a182b661ed24cfce3cc9a36b1d1bbf25b645fc5579b4d5d3`; `10860` bytes; blob pin `026a836f077f00efef99dc67f5a162053e2bc07f`; provenance NOT_VERIFIED | ARCHITECTURE_ROADMAP.md (+71/-7) and the three storage contract copies (+19 each, front matter set to Pending-Reapproval); no crate, gate or workflow change | NOT_ASSIGNED - independent exact-Head review pending | PENDING - no Owner acceptance asserted |
```

给出「插入位置」的精确 SEARCH 锚（当前文件最后一行数据行的尾部片段）与 REPLACE（锚 + 换行 + 新行），SEARCH 必须唯一。

2. PR body 全文（Markdown），必须包含以下四行与表格（Session Evidence Gate 按字段解析），并附 `BILINGUAL-MANIFEST: COMPLETE`：

```
Work Item ID: __WORK_ITEM_ID__
AI-assisted work: YES
Related issue(s): NONE
Session evidence reference(s): 14-ai-development/work-items/AID-2026-921/session-evidence.md

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
| --- | --- | --- |
```
正文要说明：五门归属裁决结论、契约 §8 计数矛盾修正、登记表归属字段、明确未改绿的项、门禁实测结果（`cargo test` 5 passed / 5 ignored；`scripts/check_document_management.py` exit 0；登记表测试只跑该二进制）。

## 输出纪律

- 所有 EDIT 沿用 `=== EDIT file=<path> (#n)` + `--- SEARCH` + `--- REPLACE` + ```text 围栏 + `=== END`，围栏内为精确字节，不得含行内反引号包裹的整段。
- 全文类交付（BLOCK G/H/I/J2）用 `===== FILE: <path> =====` / `===== END FILE =====` 包裹，围栏内为文件最终字节。
- 不要复述已落盘内容，不要总结，不要提问。
