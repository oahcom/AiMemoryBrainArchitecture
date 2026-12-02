---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-02"
      last_verification_note: "本文件记录会话提供的本地验证快照；平台原始字节、执行环境及 provenance 尚未独立验证。"
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-921 — Session Evidence

## 1. Session identification

| Field | Value |
|---|---|
| Work Item | AID-2026-921 |
| Repository | `oahcom/AiMemoryBrainArchitecture` |
| Base branch | `main` |
| Base commit | `1a271c6e1ba8e23e55c02186e3825ae315fde7aa` |
| Working branch | `feat/sc-gap-interfaces` |
| Date | `2026-12-02` |
| Session role | IMPLEMENTER |
| ChatGPT session ID | `6b0f9029-98cc-83ee-b962-00159b746674` |
| Account | `acct4` |
| Conversation rounds | 5 |

本文件记录实现会话的产出、协调方机械落盘边界、测试验证和未关闭事项。

验证状态为 Unverified：此处的命令结果和会话记录来自协调方提供的实测事实，尚未独立验证平台原始字节及 provenance。

## 2. Session role and round allocation

本会话承担 IMPLEMENTER 角色，负责 storage checkpoint 的架构判断、实现方案、具体代码补丁及登记规则。

五轮分工：

| Round | Work | Session output |
|---|---|---|
| 1 | 实现 SC-07 receipt 状态模型 | `CommitReceiptState`、`CommitReceipt.state`、七处结构体字面量更新及兼容性方案 |
| 2 | 实现 SC-07 真实测试 | 使用真实 SQLite 提交路径和旧 JSON 验证 COMMITTED/UNKNOWN 行为及状态互斥 |
| 3 | 更新 checkpoint registry | 新增 Planned、SC-07 登记 Executed、其余五条登记 Planned、修改 match 分支和 blockers 期望 |
| 4 | 修复 clippy unused import | 将 `CommitReceiptState` 从 `memory-store` 顶层 import 移到 `#[cfg(test)] mod tests` 内的 import |
| 5 | 最终落盘与验证边界确认 | 确认实际变更范围、验证结果、mutation 结果及治理文档所需事实 |

## 3. ChatGPT output versus coordinator actions

### 3.1 ChatGPT session output

本会话负责产出：

- SC-07 的接口状态模型设计。
- `CommitReceiptState` 的 serde/default 兼容策略。
- `CommitReceipt` 增加状态字段的补丁。
- SQLite adapter、内存实现及 trait 测试伪实现的结构体字面量更新。
- SC-07 真实负例测试。
- checkpoint registry 的 Planned/Executed 状态迁移。
- `every_unimplemented_entry_names_the_missing_capability` 的 Planned 分支。
- blockers 期望列表更新。
- clippy import 修复补丁。
- 本 Work Item 的治理文档内容。

### 3.2 Coordinator mechanical actions

协调方负责实际落盘、格式化和本地验证。

协调方实际执行的机械性调整仅包括：

1. rustfmt 重排。
2. 将 `CommitReceiptState` 从 `crates/memory-store/src/lib.rs` 文件顶部 import 移至 `#[cfg(test)] mod tests` 内部 import，以消除 clippy 的 unused-import。

第二项调整对应本会话第五轮中的 clippy 修复 PATCH。

没有把协调方的机械落盘或验证动作描述为额外架构设计，也不将本地测试通过解释为 Owner 接受。

## 4. Implementation facts

实际改动共 6 个文件：

`93 insertions(+), 22 deletions(-)`

### 4.1 `crates/memory-storage/src/lib.rs`

新增：

`pub enum CommitReceiptState { Committed, Aborted, #[default] Unknown }`

枚举具备 serde 和 Default。

`CommitReceipt` 增加：

`#[serde(default)] pub state: CommitReceiptState`

缺失字段的旧 JSON 因此采用 `Unknown`，而不是 `Committed`。

### 4.2 `crates/memory-storage-sqlite/src/lib.rs`

增加 `CommitReceiptState` import。

四处 receipt 字面量显式设置：

`state: CommitReceiptState::Committed`

涉及：

- `commit_version` 成功路径。
- `publish_prepared` 的 Published 重放路径。
- `publish_prepared` 正常发布路径。
- `#[cfg(test)]` 崩溃注入测试。

未修改 legacy fence 铸造路径。

### 4.3 `crates/memory-storage-sqlite/tests/sc_checkpoint_registry.rs`

完成以下登记变化：

- `Disposition` 新增 `Planned`。
- SC-07 变为 `Executed`。
- SC-07 evidence 为 `sc_07_receipt_terminal_state_is_explicit_and_legacy_safe`。
- SC-07 missing 为空。
- SC-06、SC-10、SC-16、SC-17、SC-18 变为 `Planned`。
- 五条 Planned 记录的 missing 原文保留，evidence 为空。
- `every_unimplemented_entry_names_the_missing_capability` 增加 Planned 分支。
- FTS5 blockers 期望列表由 14 项降为 13 项，移除 SC-07。

Planned 不属于 Executed，因此仍计入 blockers。

### 4.4 `crates/memory-storage-sqlite/tests/sc_physical_evidence.rs`

将原有 `#[ignore]` 占位测试：

`sc_07_receipt_terminal_state_is_unimplemented`

替换为真实测试：

`sc_07_receipt_terminal_state_is_explicit_and_legacy_safe`

测试覆盖：

1. 真正的 SQLite `commit_version` 成功路径返回 `Committed`。
2. 缺少 `state` 字段的旧 JSON 反序列化后为 `Unknown`。
3. 旧 receipt 的状态不等于 `Committed`。
4. 旧 receipt 再序列化并再次反序列化后仍为 `Unknown`。
5. `Aborted`、`Committed`、`Unknown` 三种状态互不相等。

测试使用已有测试夹具及真实 SQLite 提交路径，没有新增 crate 依赖。

### 4.5 `crates/memory-store/src/lib.rs`

调整测试模块 import，并更新两处 `CommitReceipt` 字面量。

`CommitReceiptState` 只在 `#[cfg(test)] mod tests` 中导入，避免生产模块顶部产生 unused-import。

### 4.6 `crates/memory-storage/tests/trait_guarantees.rs`

增加 `CommitReceiptState` import，更新测试伪实现中的一处 `CommitReceipt` 字面量。

## 5. Local verification results

以下命令及结果均为协调方提供的本地实测事实，全部 exit 0。

### 5.1 memory-storage

命令：

`cargo test -p memory-storage --all-targets`

结果：

- 3 passed
- 12 passed

### 5.2 memory-store

命令：

`cargo test -p memory-store --all-targets`

结果：

- 15 passed
- 6 passed
- 3 passed
- 2 passed
- 2 passed

### 5.3 memory-storage-sqlite

命令：

`cargo test -p memory-storage-sqlite --all-targets`

结果：

- lib：89 passed
- 集成套件：4/6/5/4/5/5/4 passed
- `sc_physical_evidence`：15 passed + 2 ignored

### 5.4 checkpoint registry

命令：

`cargo test -p memory-storage-sqlite --test sc_checkpoint_registry`

结果：

- 5 passed
- 0 failed
- 5 ignored

### 5.5 Formatting

命令：

`cargo fmt --all -- --check`

结果：

- exit 0

### 5.6 Clippy

命令：

`cargo clippy --workspace --all-targets -- -D warnings`

结果：

- exit 0

## 6. Mutation proof

执行了真实 mutation 验证。

Mutation 操作：

将 `CommitReceiptState` 中 `#[default]` 从 `Unknown` 移到 `Committed`。

目标测试：

`sc_07_receipt_terminal_state_is_explicit_and_legacy_safe`

实际失败结果：

`left: Committed`

`right: Unknown`

该结果证明旧 JSON 缺少 `state` 字段时，测试能够检测到错误地将其解释为 COMMITTED 的实现。

Mutation 完成后，已恢复正确实现：

`Unknown` 保持 `#[default]`。

因此，该负例不仅检查 happy path，而且能实际检测默认状态错误造成的静默 overclaim。

## 7. 未解决项 / 不主张

### 7.1 五条 PLANNED

本 PR 之后：

| Checkpoint | State |
|---|---|
| SC-06 | PLANNED |
| SC-10 | PLANNED |
| SC-16 | PLANNED |
| SC-17 | PLANNED |
| SC-18 | PLANNED |

它们均保留原 missing 文案，evidence 为空。

### 7.2 Missing 文案存在部分过时

SC-10、SC-17、SC-18 的登记 missing 文案对当前代码已部分过时：

- SC-10 的 `replica apply-position API` 等能力，对应 API 已在 `replica_visibility.rs` 落地。
- SC-17 的 `GID/COC coordinator` 等能力，对应 API 已在 `gid_ledger.rs` 落地。
- SC-18 的 `backup API` 等能力，对应 API 已在 `crash_recovery_profile.rs` 落地。

相关测试文件不在 registry 的 `test_sources()` 内，因此不能作为 computed evidence。

本 PR 不修改这些 missing 文案，不将已有 API 的存在直接解释为 checkpoint PASS。

### 7.3 不主张事项

本 PR 明确不主张：

1. SC-06、SC-10、SC-16、SC-17、SC-18 已实现或达到契约 PASS。
2. 任何 checkpoint 已因本地单测、源码审阅或接口实现而自动达到契约 PASS。
3. Owner 已接受本 PR 的架构实现或证据。
4. 契约 §8 要求的外部证据包已经闭合。
5. FTS5 已获得启用资格。

FTS5 继续保持：

`TO_VALIDATE`

SC-07 的 EXECUTED 仅代表本仓库接口表达能力及对应测试证据已经登记，不代表外部证据要求自动闭合。

## 8. Protected scope verification

根据协调方提供的实测事实，本次未触碰：

- `crates/memory-storage-sqlite/src/lib.rs` 的 legacy fence 铸造路径，包括 `canonical_forget_fences` 和本地 sequence 铸造。
- issue `#2018`。
- `scripts/ci/baselines/**`。
- `main-required-contexts.json`。
- `08-bmcp-protocol/schemas/**`。
- 契约文档本体。
- FTS5 实现或启用状态。

## 9. Evidence limitations

本文件记录的是本次实现会话及协调方提供的本地验证快照。

以下内容仍未独立验证：

- 平台原始会话字节。
- prompt 原始字节。
- session 与仓库提交之间的独立 provenance。
- 本地测试环境与独立 CI 环境的一致性。

因此本文件保持：

`verification_status: Unverified`

