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

# AID-2026-734 — Prompt snapshot (v1, not rewritten after execution)

本文件保存本次实际投递给实现会话的提示词原文快照；执行后不回写、不重算 pin，
SHA-256 与 Git blob pin 由协调方在 `manifest.yaml` 与 INDEX 行中记录，provenance
记为 `NOT_VERIFIED`。

## 提示词原文

仓库 `oahcom/AiMemoryBrainArchitecture`。修 `crates/brain-cli` 的默认库名可被冒领问题，CLI 参数不变。

1. 缺陷：`TemporaryDatabase::new` 的默认名只有 `brain-cli-{label}-{pid}.sqlite`。pid 会被复用，上一个进程硬退出时没跑 `Drop`，库文件留在临时目录；后来进程若拿到同一 pid，直接认领别人的库，读到的行不是自己的，`Drop` 还会删掉不属于它的文件。全程静默。
2. 修法：默认库名加纳秒时间戳 + 进程内单调 `AtomicU64` 序号，例如 `brain-cli-{label}-{pid}-{nanos}-{seq}.sqlite`。`--store` 仍是唯一的共享途径；不得新增、删除或改名任何 CLI 参数、子命令与退出码。
3. 测试改成先污染再断言，不要对着空目录断言：
   - 给子进程设私有 `TEMP`/`TMP`，预置 `brain-cli-storage-1.sqlite`、`brain-cli-storage-1.sqlite-wal`、`brain-cli-event-1.sqlite` 三个残留文件，内容 `leftover from an earlier process`。
   - 在该目录连跑两次未命名 `compile`，两次都必须 exit 0（共享库会让第二次在 `create_memory` 失败）。
   - 三个残留文件字节必须不变；目录剩余条目排序后必须恰好等于残留清单（自有库与 sidecar 都已删除）。
   - 构造函数旁加单元用例 `temporary_database_nonce::a_reused_pid_cannot_adopt_a_leftover_default_database`：路径不等于 pid-only 路径、两次默认名互不相同、残留字节不变、drop 后自有库消失、残留文件不被删除。
4. 反向验证（必须做并保留原文）：把命名改回 pid-only，套件必须红，失败原文为 `an unnamed run must never adopt the pid-only path`，`FAILED`；恢复后全绿。
5. 验收：`cargo test -p brain-cli` 全绿（exit 0，0 failed）；`cargo fmt --all -- --check` 与 `cargo clippy -p brain-cli --all-targets -- -D warnings` 均 exit 0。
6. 边界：不改 CLI 参数、不加 `#[allow]` / `#[ignore]`、不改 CI、不提交 `Cargo.lock`；分支 `fix/invoke-store-name-nonce` 已推；不得声称任何 CI、独立 review 或 Owner 验收已完成。
