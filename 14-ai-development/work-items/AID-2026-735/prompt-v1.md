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

# AID-2026-735 — Prompt snapshot (v1, not rewritten after execution)

本文件保存本次实际投递给实现会话的提示词原文快照；执行后不回写、不重算 pin，
SHA-256 与 Git blob pin 由协调方在 `manifest.yaml` 与 INDEX 行中记录，provenance
记为 `NOT_VERIFIED`。

## 提示词原文

仓库 `oahcom/AiMemoryBrainArchitecture`。修 `crates/brain-cli` 的 usage 与派发表不一致。

1. 实测差集（双向都要）：
   - 正向：`forget-authoritative`、`restore-authoritative` 能跑，usage 里没有。
   - 反向：usage 里没有任何一个不可派发的名字（反向差集为空）。
2. 不变量：`run()` 改成单表分派 `COMMANDS: &[(&str, CommandHandler)]`，表是唯一入口——名字只可能加在表里，所以表也是 usage 的唯一真源，测试不得再维护第二份名单。
3. 新增 `brain --commands`：逐行打印 `COMMANDS` 里的名字后 exit 0。它是 flag 不是 verb，故意不进 usage，也不进 parity 循环；正文须写明这个取舍，不要被当成漏写。
4. 用例 `usage_documents_every_dispatched_command`（放在 `crates/brain-cli/tests/compiler_skip_is_visible.rs`）：
   - `~ CARGO_BIN_EXE_brain --commands` 必须 exit 0；
   - 打印出的名字里必须含 `restore-authoritative`（防空表导致循环空转）；
   - 直接跑 `brain` 拿 usage（exit 1）；
   - 对每个名字断言 usage 含 `brain <name> `——**带尾空格**，否则 `brain forget ` 会被 `brain forget-authoritative ` 误满足。
5. usage 补上两条：`forget-authoritative` 与 `restore-authoritative`，参数按各自 handler 实际解析的 flag 写。
6. 反向验证（必须做并保留原文）：删掉 `restore-authoritative` 的两行 usage，套件必须红，原文 `1 failed / 0 passed`、`EXIT=101`；恢复后全绿。
7. 验收：`cargo test -p brain-cli` 38 passed / 0 failed；`cargo fmt --all -- --check` 与 `cargo clippy -p brain-cli --all-targets -- -D warnings` 均 exit 0。
8. 边界：不改 CLI 参数语义、不加 `#[allow]` / `#[ignore]`、不改 CI、不提交 `Cargo.lock`；分支 `fix/brain-cli-usage-parity` 已推；不得声称任何 CI、独立 review 或 Owner 验收已完成。
