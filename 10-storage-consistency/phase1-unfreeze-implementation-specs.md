---
document_metadata:
  domain: consistency-recovery
  role: design-specification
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
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-02"
      last_verification_note: "Document review of the frozen Phase 1 blockers at origin/main 46a1ffa1c3; no implementation, migration, test execution or Owner acceptance is claimed."
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: "Post-unfreeze implementation specifications for the three frozen Phase 1 blockers: fence sole issuer, outbox delivery semantics and FTS5 public port"
    canonical_scope_id: "consistency-recovery/phase1-unfreeze-implementation-specs"
    canonical_scope_keywords:
      - unfreeze-specification
      - fence-sole-issuer
      - outbox-delivery
      - fts5-port
      - milestone-slice
      - rollback
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Phase 1 解冻后实施规格（三项阻塞）

**Status: CANDIDATE**

**基线：** 本文档分支的 merge-base 为 `46a1ffa1c3`（起草时实测 `origin/main` = `97be964b33`）。`origin/main` 持续前进，验收时须以当时的 `origin/main` 为准。

**Approval:** 本文档只是施工规格，不构成实现、不构成 Owner 接受、不解除冻结令。

## 0. 文档定位与边界

本文档把三个「已批准方向、未动手」的 Phase 1 阻塞翻译为「解冻后第一天做什么、按什么顺序、每步验收命令是什么」：

| 事项 | 上游设计文档 | 分支 tip | 当前状态 |
|---|---|---|---|
| 事项一 Fence 唯一签发者 | `10-storage-consistency/fence-authority-remediation-options.md`、`10-storage-consistency/fence-cursor-authority-matrix.md` | `5c06a4b527`、`2dbd29c12d` | 方案 C 已采纳；非对称签名排 Phase 1 后段 |
| 事项二 Outbox 交付语义 | `10-storage-consistency/outbox-delivery-state-machine.md` | `bcf2e2ed2e` | 4 状态 / 7 转移已定稿，待 A1–A9 接受 |
| 事项三 FTS5 接公开 Port | `10-storage-consistency/fts5-port-gap-and-design.md` | `0dd86f4262` | 19 行差距已定位，external-content 形态不合准入 |

**本文档不含任何可粘贴的 Rust 实现**：只写符号名、契约、步骤、判据与验收命令。原因见冻结令与 Owner 裁决：设计文档只写「目标形态 / 差距 / 判据 / 需要新增或修改的符号与语义」。

**门禁口径：**

```powershell
$env:BASE_SHA = "46a1ffa1c3"
$env:HEAD_SHA = (git rev-parse HEAD).Trim()
$env:PR_BODY = "BILINGUAL-MANIFEST: COMPLETE"
python -X utf8 scripts/check_bilingual_docs.py
python -X utf8 scripts/check_document_management.py --require-changed origin/main
```

以上固定 `BASE_SHA` 仅适用于本文档所在基线的本地验收；真实 PR 必须使用该 PR 的 merge-base 与完整 PR 正文。

---

## §A 解冻后施工顺序

### A.1 总体裁决

推荐顺序：**Fence → Outbox → FTS5**。

三项不得同时全面解冻。采用「先建立权威边界，再建立交付确认边界，最后完成检索派生投影边界」的顺序。

| 顺序 | 事项 | 实施定位 | 前项交付的必要性 |
|---|---|---|---|
| P1 | Fence 唯一签发者 | 建立 D 权威签发、Storage 验证、本地物理记账三者的边界 | 确立 Forget、Fence、Cursor 的权威语义，避免后续 Outbox 与 FTS5 把本地序列误当成 D 权威进度 |
| P2 | Outbox 交付语义 | 建立持久化领取、租约、确认及编译效果去重 | 使编译消费具有可恢复的交付账本，并明确 Storage 不能推进逻辑 Fence-Cursor |
| P3 | FTS5 公开 Port 与 external-content | 建立独立检索 Port，修正索引物理形态和 Forget 删除路径 | 在已明确 Fence 权威边界的基础上，使派生检索索引正确消费权威可见性变化 |

这里的先后是**权威契约与生产路径的合入顺序**，不是要求每个设计、测试准备工作都必须串行。

### A.2 依赖关系

| 依赖项 | Fence | Outbox | FTS5 |
|---|---|---|---|
| D 唯一签发者边界 | 本项建立 | 必须遵守，不得自签发或推进 D 游标 | 必须消费权威 Fence，不得以本地 watermark 替代 |
| Storage 本地物理序列与逻辑序列分离 | 本项建立 | 交付簿记不得成为逻辑序列 | 索引 watermark 不得成为逻辑序列 |
| 持久化编译效果账本 | 无直接依赖 | 本项建立 | 无直接依赖 |
| Forget 物理删除证明 | 明确权威来源 | 不负责 FTS 删除 | 本项建立 |
| `MemorySearchPort` | 无直接依赖 | 无直接依赖 | 本项建立 |
| `EventStore` 交付 API | 不依赖 | 本项建立 | 不依赖 |
| 非对称签名 | Phase 1 后段 | 不得自行实现另一套签发机制 | 不得把字符串 issuer 检查视为签名验证 |

必须区分两个概念：

1. Fence 的权威性解决「谁有权产生逻辑 Fence/Cursor，以及其他组件如何验证」。
2. Outbox 的交付确认解决「编译效果是否已持久化，以及某条交付记录能否被确认」。

两者不能合并成一个序列或一个状态字段。Outbox 的 `delivered` 不代表 D Fence 已推进；FTS5 的 watermark 已追平也不代表 D 权威提交已完成。

### A.3 能否并行

**允许局部并行，不允许无边界全面并行。**

| 工作组合 | 是否允许并行 | 并行边界 |
|---|---|---|
| Fence + Outbox | 不建议全面并行 | 两者都涉及 event-store、compiler 权威边界和恢复语义 |
| Fence + FTS5 | 可并行准备，生产 Forget 集成必须等待 Fence 契约 | Fence 负责权威字段；FTS5 负责独立 Port、external-content schema 和索引专项测试 |
| Outbox + FTS5 | 可局部并行 | Outbox 负责 event-store 交付簿记及效果账本；FTS5 负责 memory-storage Port 与索引形态；CLI 消费者集成串行合并 |

推荐实际并行的两条是 **Outbox 的存储/账本工作流** 与 **FTS5 的 Port/schema 工作流**，但必须先完成 Fence 的权威边界裁决，并固定两条工作流的文件所有权。

### A.4 并行冲突清单

| 冲突资源 | Outbox 可能触及 | FTS5 可能触及 | 控制措施 |
|---|---|---|---|
| `crates/brain-cli/src/main.rs` | compile 消费者领取、续租、ack 接入 | search 命令与公开 Port 调用接入 | 不允许两个分支同时修改；Outbox 消费者与 FTS5 CLI 接入分开提交 |
| `crates/brain-cli/tests/` | 编译链、交付恢复测试 | 检索调用与可见性测试 | 测试文件按功能分配，不共同修改同一测试 |
| `crates/memory-storage-sqlite/src/fts5.rs` | 无直接目标 | schema、投影、重建、删除路径 | FTS5 独占 |
| `crates/memory-event-store-sqlite/src/` | Outbox schema、lease、ack、迁移 | 无直接目标 | Outbox 独占 |
| `crates/memory-compiler/src/` | 编译效果提交与 ledger | 检索调用不得引入 compiler 依赖 | Outbox 独占，FTS5 不跨入 |
| `crates/memory-storage/src/lib.rs` | 不修改 | 新公开 Port 与公开类型 | FTS5 独占 |
| `crates/memory-storage-sqlite/tests/` | 无直接目标 | Forget erasure 测试基础变化 | FTS5 独占 |
| `crates/memory-event-store-sqlite/tests/` | Outbox 测试 | 无直接目标 | Outbox 独占 |
| 全局 Cargo 构建目录 | 并发编译 | 并发编译 | 不以共享构建缓存的瞬时失败判定代码失败 |
| 双语文档与管理门禁 | 文档状态变更 | 文档状态变更 | 每个 PR 独立满足门禁，不跨 PR 借用 PASS |

并行期间三条强制合并规则：

- `brain-cli/src/main.rs` 不允许两个分支同时持有未合并修改。
- 不允许 Outbox 以 `ProcessingState` 代替自己的交付账本，也不允许 FTS5 以本地 watermark 代替 D 权威游标。
- 每个分支必须以自己的 base SHA、HEAD SHA 和完整门禁输出提供验收证据；不得把另一分支的测试 PASS 当作本分支 PASS。

### A.5 解冻与合入门槛

| 状态 | 含义 | 允许动作 |
|---|---|---|
| FROZEN | 冻结令有效 | 文档与不接 CI 的只读脚本 |
| OWNER_AUTHORIZED | Owner 对指定路径和范围书面授权 | 按授权范围解冻 |
| IMPLEMENTING | 施工中 | 仅修改获准文件 |
| EVIDENCE_READY | 测试与门禁证据齐备 | 提交 PR |
| ACCEPTED | Owner 接受并合入 | 进入下一阶段 |

解冻授权必须包含八项：对应事项及阶段；允许修改的 crate / 目录 / 测试文件；是否允许新增集成测试 target；是否允许数据库 schema migration；是否允许修改公开 trait；允许修改的分支及 base SHA；验收命令与必须保留的证据；回滚负责人与数据保留要求。

解冻不能自动覆盖整个 `crates/**/src` 或 `crates/**/tests`。

---

## §B 每项的施工卡

### B.1 事项一：Fence 唯一签发者

#### B.1.1 前置条件

| 前置条件 | 必须完成的内容 | 验收证据 |
|---|---|---|
| FENCE-OWNER-BOUNDARY | Owner 书面确认本地物理序列能否独立自增、`protocol_sequence` 是否属 D 权威、local-only 能否进入跨服务权威协议 | 明确的权威边界裁决记录 |
| FENCE-FIELD-PROPAGATION | 完成七字段全仓传播审计 | 字段传播矩阵，覆盖 Rust 类型/参数、SQLite schema、BMCP wire、publication receipt、restore gate、跨进程与恢复重放 |
| FENCE-LEGACY-COMPAT | 历史无签名数据的兼容与回滚方案获批准 | legacy/local/unverified 分类规则 |
| FENCE-ROLLBACK | 确认本地记录、D 签发记录与历史恢复证据的保留策略 | 数据迁移与回滚矩阵 |
| FENCE-2129-RECONCILIATION | 将 PR `#2129` 远程分支缺失的风险登记为待处理历史工作 | PR 历史、可访问提交与现有五处越权点的逐项对应表 |
| FENCE-Q1 | 批准非对称签名实施契约及信任根边界 | D 持私钥、Storage/Compiler 持公钥验证的明确裁决 |

关于 PR `#2129` 的处理要求：不得视为已合入，也不得视为必然尚未实施。远程不存在 `fix/fence-close-local-issuance` 分支，意味着仅凭分支名无法提供可复核的合入证据。实施前必须建立五处越权点与历史工作的逐项对应：

| 越权点 | 对应检查 |
|---|---|
| `forget_memory` | 是否已取消逻辑序列签发 |
| `forget_version` | 是否已取消逻辑序列签发 |
| `record_forget` | 是否已明确 local-only |
| `install_fence` | 是否已明确 local-only/deprecated |
| `final_publication_gate` | 是否已禁止自生成 D 权威 `protocol_sequence` |

任何无法从现有 main 历史证明已解决的点，都作为本次施工范围处理；不因历史 PR 标题相同而跳过。

#### B.1.2 需要新增/修改的符号与语义

**新增符号**

| 符号 | 一句话契约 |
|---|---|
| `LocalFenceRowId` | Storage 本地物理记录标识，不具有 D 逻辑权威含义 |
| `DLogicalFenceGeneration` | 由 D 签发并经可信凭据验证的逻辑 Fence generation |
| `DLogicalCommitCursor` | 由 D 签发并经可信凭据验证的逻辑提交游标 |
| `FenceIssuer` | 统一定义 D 权威签发请求与凭据生成边界 |
| `IssuerTrustRegistry` | 管理可信签发者及其公钥信任关系 |
| `TrustedIssuer` | 经注册且可被验证的签发者身份 |
| `TrustedKey` | 某个可信签发者可用于验证的密钥 |
| `CredentialType` | 区分允许验证的凭据类型 |
| `FenceCredential` | 承载签发身份、密钥标识、凭据类型与签名 |
| `FenceVerificationResult` | 明确表示验证成功、失败或历史记录属未验证状态 |
| `LegacyFenceRecord` | 标识历史无签名记录，禁止自动升级为 D 已签发记录 |
| `FenceOperationId` | 为 D 签发请求提供统一幂等标识 |

**签名载荷字段**

| 字段 | 契约 |
|---|---|
| `issuer_id` | 标识签发者 |
| `key_id` | 标识用于签名的密钥 |
| `namespace_key` | 绑定凭据所属 namespace |
| `target_kind` | 绑定目标类型 |
| `target_id` | 绑定具体目标 |
| `d_fence_generation` | 绑定 D 逻辑 Fence generation |
| `d_commit_cursor` | 绑定 D 逻辑提交游标 |
| `i_permission_epoch` | 绑定 I 权限 epoch |
| `reason_digest` | 绑定操作原因摘要 |
| `operation_id` | 绑定幂等操作标识 |
| `issued_at` / `expires_at` | 绑定签发与有效期；有效期策略必须单独批准 |

**语义变更的既有符号**

| 符号 | 语义变更 |
|---|---|
| `forget_memory` | 不再以本地自增值承担 D 逻辑 Fence 签发语义 |
| `forget_version` | 不再以本地自增值承担 D 逻辑 Fence 签发语义 |
| `record_forget` | 限定为 local-only 物理记账入口 |
| `install_fence` | 限定为 local-only/deprecated，不得作为生产 D 签发入口 |
| `final_publication_gate` | 只接受经 D 权威验证的逻辑字段，不得自行分配权威 `protocol_sequence` |
| `apply_projection` | 写入前验证 D 权威凭据，不得仅比较 issuer 字符串 |
| `apply_target_projection` | 写入前验证 D 权威凭据，不得接受未验证的 caller-provided 权威字段 |
| `forget_fence_generation_high_water` | 明确其来源与权威类型，不得将本地高水位冒充 D 高水位 |
| `TrustedIssuer` | 从身份字符串匹配提升为可信签发者及可信密钥验证边界 |
| `IssuerTrustRegistry::register_issuer` | 明确密钥注册、轮换与旧密钥验证规则 |
| `payload_binding.rs` 中的 issuer 上下文绑定 | 只承担上下文一致性检查，不替代密码学签名验证 |

#### B.1.3 验收命令

以下命令在仓库根目录执行。涉及签名的测试名称须在实现阶段固定为对应测试 target 的实际名称；不得以仅比较 issuer 字符串的测试替代。

**权威边界与类型检查**

```bash
cargo test -p memory-authorization
cargo test -p memory-storage-sqlite
cargo test -p memory-event-store-sqlite
cargo test -p memory-compiler
cargo test -p memory-store
cargo test -p brain-cli
```

**关键符号检查**

```bash
rg -n "LocalFenceRowId|DLogicalFenceGeneration|DLogicalCommitCursor" crates/
rg -n "FenceIssuer|FenceCredential|IssuerTrustRegistry|TrustedIssuer|TrustedKey" crates/
rg -n "forget_memory|forget_version|record_forget|install_fence|final_publication_gate" crates/
rg -n "authoritative_fence|fence_generation|protocol_sequence|commit_cursor" crates/
```

**签名与历史兼容测试**

```bash
cargo test -p memory-authorization issuer_trust
cargo test -p memory-storage-sqlite authoritative_fence
cargo test -p memory-event-store-sqlite authoritative_fence
cargo test -p memory-compiler authoritative_fence
```

**静态质量检查**

```bash
cargo clippy -p memory-authorization --all-targets -- -D warnings
cargo clippy -p memory-storage-sqlite --all-targets -- -D warnings
cargo clippy -p memory-event-store-sqlite --all-targets -- -D warnings
cargo clippy -p memory-compiler --all-targets -- -D warnings
cargo clippy -p memory-store --all-targets -- -D warnings
cargo clippy -p brain-cli --all-targets -- -D warnings
```

**文档门禁**

```powershell
$env:BASE_SHA = "46a1ffa1c3"
$env:HEAD_SHA = (git rev-parse HEAD).Trim()
$env:PR_BODY = "BILINGUAL-MANIFEST: COMPLETE"
python -X utf8 scripts/check_bilingual_docs.py
python -X utf8 scripts/check_document_management.py --require-changed origin/main
```

**合入前专项判定**

- 五处越权点均有对应的新旧语义证据。
- 三处 UNVERIFIABLE 入口不再仅凭 `"D"` 字符串通过验证。
- 历史无签名记录不会被误认成已签名记录。
- `final_publication_gate` 不再自产生可解释为 D 权威的序列。
- restore、forget、publication 路径均有正向与负向验证。

#### B.1.4 单步最大 diff 行数上限

| 修改类型 | 单步最大 diff 行数 | 依据 |
|---|---:|---|
| 权威边界及类型调整 | 200 | 涉及跨 crate 类型传播，控制单次审查范围 |
| 签发/验证入口 | 200 | 签名验证必须能单独审查输入、载荷绑定与失败路径 |
| 历史兼容及迁移 | 200 | 避免数据兼容与业务语义修改混在同一 diff |
| 新增或修改的测试文件 | 300 | 允许完整负向场景，但要求按信任边界拆分 |
| 文档与审计矩阵 | 250 | 确保字段传播证据可独立核对 |

以上数值均为**硬上限**，不是预计 diff。新增测试文件与 `src` 改动分别计数，不得相互抵扣。单步超过上限必须拆分 PR 或提交；拆分依据不是文件数量，而是审查者能否独立判断一个权威边界是否成立。

#### B.1.5 回滚方式

| 状态 | 操作 | 必须保留 |
|---|---|---|
| 未合入 | 关闭或撤回施工分支，保留审计矩阵、`#2129` 对照表与测试证据 | 历史提交引用、五处越权点原始证据、Owner 裁决 |
| 已合入未发布 | 优先应用回滚；禁止直接删除已写入的权威或历史 Fence 记录；恢复旧路径时必须明确其临时兼容身份 | 历史无签名行、已签名凭据、公钥版本、密钥轮换记录、operation ID |
| 已发布 | 不自动降级数据库 schema；以兼容验证与前向修复为主；必要时通过受控迁移修复错误分类 | 所有历史 Fence 记录、签名载荷、旧公钥、恢复证据、legacy 标识及原始序列 |

**禁止事项**

- 不得把历史本地序列批量转换成 D 签发序列。
- 不得因验证失败而删除历史 Forget 记录。
- 不得在旧密钥轮换后立即撤销仍需验证历史记录的旧公钥。
- 不得将签名失败直接解释为目标 Memory 从未被 Forget。

---

### B.2 事项二：Outbox 交付语义

#### B.2.1 前置条件

| 前置条件 | 必须完成的内容 | 验收证据 |
|---|---|---|
| OUTBOX-OWNER-A1-A9 | Owner 对四状态模型、租约、重试上限、账本、回滚及至少一次交付策略书面批准 | A1–A9 接受记录 |
| OUTBOX-FENCE-BOUNDARY | 明确 Outbox 只记录 Storage 本地交付状态 | 明确禁止推进 D Fence/Cursor |
| OUTBOX-LEDGER-BOUNDARY | 确认编译效果账本位于权威 `--store` 库 | 数据归属与事务边界说明 |
| OUTBOX-CONSUMER-BOUNDARY | 确认 `brain-cli compile` 是生产消费者，且 `pending_compile_intents()` 保持只读快照 | 调用关系审计 |
| OUTBOX-MIGRATION-PLAN | 确认显式 schema-version migration 与不可破坏性回滚策略 | 迁移状态表 |
| OUTBOX-HOLD-RELEASE | `test/m20-outbox-atomicity` 获得独立书面解冻授权 | 明确允许新增 `outbox_atomicity.rs` 的授权 |

特别要求：在途分支的 446 行、5 passed 不能作为新状态机已验收的证据，它仍属被冻结的 `crates/**/tests` 范围。

#### B.2.2 需要新增/修改的符号与语义

**新增符号**

| 符号 | 一句话契约 |
|---|---|
| `CompileOutboxStatus` | 表示 `pending`、`leased`、`delivered`、`dead_letter` 四种交付状态 |
| `CompileIntentLease` | 表示某次成功领取所获得的不可预测租约凭据 |
| `CompileIntentClaim` | 返回被领取的 intent 与对应租约凭据 |
| `CompileEffectLedger` | 记录已提交的编译效果及其 payload digest |
| `CompileEffectDigest` | 标识某个 event 的持久化编译效果内容 |
| `OutboxSchemaVersion` | 标识已应用的 Outbox schema migration 版本 |
| `OutboxRetryPolicy` | 统一定义重试间隔、最大尝试次数与终止性失败处理 |
| `CompileIntentDeliveryError` | 表示领取、租约、确认、重投与状态转换失败的分类结果 |

**新增 API**

| API | 一句话契约 |
|---|---|
| `claim_next_compile_intent` | 在原子事务中领取最早可处理 intent，并返回新 lease token |
| `renew_compile_intent_lease` | 仅允许未过期且 owner/token 完全匹配的租约续期 |
| `ack_compile_intent` | 仅在编译效果持久化且 digest 一致时确认交付 |
| `retry_compile_intent` | 仅允许有效租约持有者将可重试失败返回 pending |
| `recover_expired_compile_leases` | 将过期租约安全恢复为可重新领取状态 |
| `redrive_dead_letter_compile_intent` | 仅通过显式运维动作将 dead_letter 重新置为 pending |

**语义变更的既有符号**

| 符号 | 语义变更 |
|---|---|
| `accept_with_payload` | 保持 accepted event、payload、compile intent 原子入队，不改变事件顺序 |
| `pending_compile_intents` | 保持只读快照，不承担领取、互斥或状态推进职责 |
| `EventStore` | 扩展接口必须经过单独接口审查，初始实现不要求所有后端实现 SQLite 专属能力 |
| `SqliteEventStore::now()` | 成为唯一 Outbox 逻辑时间源，不引入第二逻辑时钟 |
| `initialize` | 仅应用尚未执行的版本迁移，不得每次初始化无条件 `ALTER TABLE` |
| `upsert`/回填路径 | 保持 `INSERT OR IGNORE` 幂等回填语义，不重建 `event_row`、不重排、不重置交付历史 |
| `brain-cli compile` | 从只读 pending 快照消费者改为通过 delivery API 领取、续租、持久化效果并确认 |
| `ProcessingState` | 保持独立编译处理状态，不与 Outbox status 双写 |

**数据库对象契约**

| 对象 | 契约 |
|---|---|
| `outbox_schema_metadata` | 持久化已应用 schema version |
| `compile_outbox` | 继续承担 intent 身份与本地交付状态记录 |
| `compile_outbox_pending_idx` | 支持状态、重试时间与物理顺序的领取查询 |
| `compile_outbox_lease_expiry_idx` | 支持过期租约查找 |
| `compile_effect_ledger` | 以 `event_row` 为主键保存 payload digest 与效果提交时间 |
| 不可变身份字段保护 | 只保护 `outbox_row`、`event_row`、`intent_kind`、`created_at`，不阻止合法状态转换 |

**必须保持的事务边界**

| 操作 | 事务要求 |
|---|---|
| 入队 | accepted event、payload、intent 原子提交 |
| Claim | `BEGIN IMMEDIATE` 内选取、生成 token、更新 lease、验证恰好一行被更新 |
| Renew | owner/token/row 匹配且未过期，状态与租约字段原子更新 |
| Retry | token 匹配后更新状态及下一次重试时间 |
| Compile effect | 效果写入与 ledger 插入在权威 `--store` 同一 SQLite 事务 |
| Ack | 效果已提交后由 event-store 独立确认，不纳入 Storage 效果事务 |
| Dead-letter redrive | 显式运维动作，原子清理旧租约字段并恢复 pending |

#### B.2.3 验收命令

**必须新增的测试 target**

`crates/memory-event-store-sqlite/tests/outbox_atomicity.rs`

**测试改造映射**

| 旧测试 | 新测试 |
|---|---|
| `outbox_enqueue_and_business_commit_are_atomic` | 保留 |
| `outbox_claiming_is_not_exclusive_without_claim_state` | `outbox_claiming_is_exclusive_and_expired_leases_are_reclaimable` |
| `outbox_acknowledgement_idempotency_is_not_implemented` | `outbox_acknowledgement_is_idempotent_and_requires_durable_compile_effect` |
| `outbox_committed_intent_survives_process_crash` | 扩展为崩溃后恢复且无重复效果 |
| `outbox_order_and_cursor_are_monotonic_across_retries` | 保留并扩展 |

**八个新增专项测试**

| 测试名 | 验收目标 |
|---|---|
| `outbox_lease_renewal_rejects_expired_owner` | 过期 owner 无法续租 |
| `outbox_stale_owner_cannot_ack_reclaimed_intent` | 被重新领取后旧 token 无法确认 |
| `outbox_retry_backoff_is_enforced` | 重试时间未到时不能领取 |
| `outbox_retry_limit_moves_intent_to_dead_letter` | 达到上限进入 dead_letter |
| `outbox_dead_letter_redrive_requires_explicit_action` | 无运维动作不能重投 |
| `outbox_compile_effect_is_deduplicated_after_ack_crash` | 效果已提交但 ack 崩溃后不重复产生效果 |
| `outbox_payload_digest_mismatch_fails_closed` | digest 不一致拒绝确认 |
| `outbox_schema_migration_is_idempotent` | 重复初始化不重复执行迁移 |

**测试命令**

```bash
cargo test -p memory-event-store-sqlite
cargo test -p memory-event-store-sqlite --test outbox_atomicity
cargo test -p memory-event-store-sqlite outbox_
cargo test -p memory-compiler
cargo test -p brain-cli
cargo test -p memory-storage
```

**Clippy**

```bash
cargo clippy -p memory-event-store-sqlite --all-targets -- -D warnings
cargo clippy -p memory-compiler --all-targets -- -D warnings
cargo clippy -p brain-cli --all-targets -- -D warnings
```

**数据库迁移与旧约束检查**

```bash
rg -n "outbox_schema_metadata|compile_outbox_pending_idx|compile_outbox_lease_expiry_idx" crates/
rg -n "compile_effect_ledger|payload_digest|committed_at_ns" crates/
rg -n "compile_outbox_no_update" crates/
rg -n "pending_compile_intents|claim_next_compile_intent|renew_compile_intent_lease|ack_compile_intent" crates/
```

最后一条检查必须确认生产 schema 与测试 fixture 均不再依赖整表禁止 UPDATE 的旧假设。

**文档门禁**

```powershell
$env:BASE_SHA = "46a1ffa1c3"
$env:HEAD_SHA = (git rev-parse HEAD).Trim()
$env:PR_BODY = "BILINGUAL-MANIFEST: COMPLETE"
python -X utf8 scripts/check_bilingual_docs.py
python -X utf8 scripts/check_document_management.py --require-changed origin/main
```

**关键验收判据**

- `outbox_atomicity.rs` 中 13 个场景全部有可复核结果（5 个既有场景改造、8 个新增场景）。
- 领取顺序始终按 `event_row ASC, outbox_row ASC`。
- 同一个有效 lease 不允许被两个消费者同时持有。
- 旧 token 不允许在重新领取后执行状态变更。
- 编译效果与 ledger 不允许跨事务产生不一致。
- ack 不得仅依据消费者报告成功。
- 重复 ack 必须幂等成功，过期 token 必须拒绝。
- `pending_compile_intents()` 不改变既有只读语义。

#### B.2.4 单步最大 diff 行数上限

| 修改类型 | 单步最大 diff 行数 | 依据 |
|---|---:|---|
| Schema migration 与约束 | 200 | 迁移、版本记录、索引及状态约束需要单独审查 |
| Claim/lease/retry API | 200 | 每个状态转换都涉及 token 栅栏与原子性 |
| Effect ledger 与 ack | 200 | 必须独立审查效果事务与交付事务边界 |
| CLI 消费者接入 | 200 | 便于独立核对编译效果与 ack 顺序 |
| `outbox_atomicity.rs` | 400 | 覆盖完整故障注入与并发场景，单文件需要额外审查时间 |

测试文件与生产 `src` 改动分别计数。新增测试文件不得通过把生产逻辑拆进 fixture 来规避生产 diff 上限。以上均为硬上限，不是估计行数；超过上限必须按 migration、状态转换、效果提交、消费者集成分拆。

#### B.2.5 回滚方式

| 状态 | 操作 | 必须保留 |
|---|---|---|
| 未合入 | 撤回施工分支；保持 HOLD 分支及其 446 行、5 passed 原始证据，不误合并 | `outbox_atomicity.rs` 原始版本、Owner A1–A9 裁决、测试结果 |
| 已合入未发布 | 应用回滚优先；若新代码已写入交付状态，禁止破坏性 schema 回滚 | schema version、所有 lease 状态、attempt_count、重试时间、dead_letter、ledger |
| 已发布 | 禁止数据库打开时自动降级；允许旧消费者临时停止领取，但不能丢弃已提交效果及 ledger | 所有 event/outbox 身份字段、已确认记录、编译效果 ledger、payload digest、迁移版本 |

具体限制：

1. 存在 `leased`、`delivered`、`dead_letter` 记录时，禁止破坏性删除新 schema。
2. 存在仍用于去重的 ledger 时，不得删除 ledger。
3. 已提交效果但尚未 ack 的记录必须可以恢复确认。
4. 不得通过把所有状态重置为 `pending` 实现回滚。
5. 不得把 `ProcessingState` 回写成 `delivered`。

---

### B.3 事项三：FTS5 接公开 Port 与 external-content

#### B.3.1 前置条件

| 前置条件 | 必须完成的内容 | 验收证据 |
|---|---|---|
| FTS-PORT-ACCEPTANCE | Owner 批准独立 `MemorySearchPort`，不扩张 `MemoryStorage` 的强制能力 | 公开接口审查记录 |
| FTS-EXTERNAL-CONTENT | 批准 canonical 内容表、稳定 rowid 与 external-content 绑定关系 | schema 设计与内容真值矩阵 |
| FTS-FORGET-BOUNDARY | 明确 Forget 权威输入及索引删除语义 | 与 Fence 权威记录的映射 |
| FTS-WATERMARK-BOUNDARY | 明确索引 watermark 是本地派生投影进度 | 禁止将 SQLite 自增序列当作 D cursor |
| FTS-ERASURE-TEST-PLAN | 重新确认现有 27 个单元测试及两个专项集成测试的断言基础 | 测试迁移矩阵 |
| FTS-CLI-CONSUMER | 明确 CLI 是当前唯一已知消费者，其他 crate 不得假定已消费新 Port | 消费者调用关系审计 |

external-content 是本事项的准入硬条件，不是优化选项。若实现阶段无法消除重复内容存储，必须明确降级为非权威派生副本，不得宣布已满足 external-content 裁决。

#### B.3.2 需要新增/修改的符号与语义

**新增符号**

| 符号 | 一句话契约 |
|---|---|
| `MemorySearchPort` | 独立公开检索 Port，不要求所有 `MemoryStorage` 后端具备 SQLite FTS5 能力 |
| `SearchIndexWatermark` | 表示指定 partition 的 generation、canonical cursor、lifecycle cursor 与 schema version |
| `SearchConsistencyMode` | 表示 Strict 或 NonStrict 检索一致性要求 |
| `SearchCompleteness` | 表示 Complete 或 Partial 结果完整性 |
| `MemorySearchRequest` | 描述检索内容、范围、一致性及数量限制 |
| `MemorySearchHit` | 表示检索命中及其 canonical 内容关联 |
| `MemorySearchResponse` | 返回命中集合、完整性及相应 watermark |
| `SearchProjectionChange` | 描述需要应用到检索派生投影的增量变化 |
| `SearchRebuildRequest` | 描述索引重建的范围与一致性要求 |
| `SearchIndexStatus` | 区分缺失、滞后、schema 不兼容与可服务状态 |

**新增方法**

| 方法 | 一句话契约 |
|---|---|
| `initialize_search_index` | 幂等初始化检索 schema，不修改权威数据，不自动声明 watermark 已追平 |
| `apply_search_projection` | 在同一 Immediate 事务内应用变化并推进 watermark，失败整体回滚 |
| `rebuild_search_index` | 在一致快照下重建索引并安全发布，不暴露半成品、不覆盖新 watermark |
| `read_search_watermark` | 读取指定 partition 的投影水位，不存在时返回 None |
| `advance_search_watermark` | 拒绝 generation、canonical cursor、lifecycle cursor 回退及未经验证的 schema 变更 |
| `search_memories` | 在 SQL LIMIT 前执行 Scope 过滤，并执行 Memory/Version 两层 Fence 检查 |
| `delete_search_projection` | 根据 Forget 权威事件删除指定检索投影，重复执行幂等且不能重新暴露内容 |
| `search_index_status` | 明确区分索引缺失、滞后、schema 不兼容与可服务状态 |

**语义变更的既有符号**

| 符号 | 语义变更 |
|---|---|
| `init_fts5_schema` | 改为符合 external-content schema 契约的初始化入口 |
| `upsert_fts5_entry` | 不再以名称暗示 UPSERT 语义；新投影入口负责 INSERT/UPDATE/DELETE 一致性 |
| `rebuild_fts5_index` | 从简单全表 DELETE 后扫描，提升为有一致快照与 watermark 原子发布保障的重建流程 |
| `fts5_watermark` | 仅表示本地索引应用进度，不代表 D 权威游标 |
| `advance_fts5_watermark` | 仅允许经过验证的投影事务推进，不允许独立伪造进度 |
| FTS5 检索 SQL | 必须从 canonical 内容读取真值，不再依赖 FTS 自有内容中的 claims JSON |
| Forget 删除路径 | 增加单条索引删除证明，不得仅依靠检索谓词隐藏 |
| `SqliteMemoryStorage` | 保留为 SQLite 具体实现，公开检索能力通过 `MemorySearchPort` 暴露 |

**错误映射契约（第一阶段不新增 `StorageError` 变体）**

| 语义 | 错误映射 |
|---|---|
| 不可见 | `NotFoundOrNotVisible` |
| generation 回退 | `StaleVersion` |
| schema 不兼容 | `InvalidSchema` |
| Scope 不匹配 | `ScopeMismatch` |
| 权限不足 | `PermissionDenied` |
| Forget 后操作 | `Forgotten` |
| 事务不可用 | `TransactionUnavailable` |
| watermark 冲突 | `PublicationStateConflict` 或 `StaleVersion`，按实际语义选择 |
| 重放冲突 | `IdempotencyConflict` |
| NonStrict 部分结果 | `Partial`，不是错误 |

**external-content 物理契约**

| 项目 | 必须达到的状态 |
|---|---|
| FTS5 内容来源 | 绑定 canonical 内容表 |
| rowid | 绑定稳定的 canonical rowid |
| 内容真值 | 不在 FTS 自有内容存储重复保存 claims JSON |
| canonical INSERT | 同步维护 FTS |
| canonical UPDATE | 同步维护 FTS |
| canonical DELETE | 同步删除对应 FTS 内容 |
| Forget | 单条索引删除后旧 token 不可检索 |
| 重建 | 不得恢复已 Forget 的内容 |
| Scope | SQL LIMIT 前过滤 |
| Fence | Memory 与 Version 两层检查 |
| NonStrict | 明确标记 Partial |
| Strict | watermark 缺失、过期或 schema 不兼容时失败关闭 |

#### B.3.3 验收命令

**公开 Port 检查**

```bash
rg -n "pub trait (MemoryStorage|MemorySearchPort)" crates/memory-storage/src
rg -n "SearchIndexWatermark|SearchConsistencyMode|SearchCompleteness|MemorySearchRequest|MemorySearchHit|MemorySearchResponse" crates/
rg -n "SearchProjectionChange|SearchRebuildRequest|SearchIndexStatus" crates/
```

**external-content schema 检查**

```bash
rg -n -A12 "CREATE VIRTUAL TABLE.*memories_fts" crates/memory-storage-sqlite/src/fts5.rs
rg -n "content=|content_rowid=" crates/memory-storage-sqlite/src/
```

**旧路径与 Forget 检查**

```bash
rg -n "upsert_fts5_entry|rebuild_fts5_index|fts5_watermark|advance_fts5_watermark" crates/
rg -n "documents_fts|memories_fts|'delete'|DELETE FROM memories_fts|forget_memory|forget_version|VACUUM" crates/memory-storage-sqlite/src/fts5.rs
```

**必须覆盖的测试 target**

- `crates/memory-storage-sqlite/tests/fts5_erasure_consistency.rs`
- `crates/memory-storage-sqlite/tests/sc_fts5_erasure.rs`

原有 27 个 `fts5.rs` 内部单元测试必须逐项迁移或重新定义断言，不能通过删除测试规避失败。

**测试命令**

```bash
cargo test -p memory-storage
cargo test -p memory-storage-sqlite
cargo test -p memory-storage-sqlite fts5
cargo test -p memory-storage-sqlite --test fts5_erasure_consistency
cargo test -p memory-storage-sqlite --test sc_fts5_erasure
cargo test -p brain-cli
```

**Clippy**

```bash
cargo clippy -p memory-storage --all-targets -- -D warnings
cargo clippy -p memory-storage-sqlite --all-targets -- -D warnings
cargo clippy -p brain-cli --all-targets -- -D warnings
```

**Forget 目标验收序列（14 步，不可拆分借证）**

| 步骤 | 操作 | 必须观察到的结果 |
|---:|---|---|
| 1 | 写入 Memory | canonical 内容存在 |
| 2 | 检索该 Memory | 能命中原内容 |
| 3 | 执行 Forget | 获得有效权威 Forget 结果 |
| 4 | 再次检索 | 旧 Memory 不可见 |
| 5 | FTS5 MATCH 原始旧内容 | 不命中旧内容 |
| 6 | 检索无关 Memory | 无关 Memory 仍可命中 |
| 7 | 重复 Forget | 幂等成功 |
| 8 | 提交前注入故障 | 事务回滚 |
| 9 | 检查回滚后一致性 | canonical 与 FTS 状态一致 |
| 10 | 提交后注入崩溃 | 不允许出现重新可见窗口 |
| 11 | 重启后检索 | 旧内容仍不可检索 |
| 12 | 索引完整性检查 | 没有结构性不一致 |
| 13 | 执行全量重建 | 重建完成且 watermark 合法 |
| 14 | 重建后再次检索 | 旧内容仍不可检索 |

**SC/TAB 升格检查**

```bash
rg -n "SC-04|SC-05|SC-06|SC-07|SC-08|SC-09|SC-10|SC-11|SC-12|SC-13|SC-14|SC-15|SC-16|SC-17|SC-18" .
rg -n "TAB-G1|TAB-G2|TAB-G3|TAB-G4|TAB-G5|FORGET_ERASURE_PASS" .
```

升格必须满足：`SC-04..18 全 PASS ∧ TAB-G1..G5 全 PASS ∧ FORGET_ERASURE_PASS`。其中 SC-04/05/06/09/10/12/13/15/17/18 必须重新提供整后端证据；SC-08/11/14/16 的专项证据不得自动修改后端记录；SC-07 的历史 CLOSED 不自动继承；TAB-G1..G5 的既有 PASS/CLOSED 不自动代表新 Port 已被接受。

**文档门禁**

```powershell
$env:BASE_SHA = "46a1ffa1c3"
$env:HEAD_SHA = (git rev-parse HEAD).Trim()
$env:PR_BODY = "BILINGUAL-MANIFEST: COMPLETE"
python -X utf8 scripts/check_bilingual_docs.py
python -X utf8 scripts/check_document_management.py --require-changed origin/main
```

#### B.3.4 单步最大 diff 行数上限

| 修改类型 | 单步最大 diff 行数 | 依据 |
|---|---:|---|
| `memory-storage` 公开 Port 与类型 | 200 | 公开接口必须能够整体审查 |
| SQLite external-content schema | 200 | 独立审查 canonical 绑定与同步机制 |
| 增量投影与 watermark | 200 | 单独核对事务与防回滚 |
| 全量重建 | 200 | 单独核对一致快照与并发覆盖 |
| Forget 单条删除路径 | 200 | 单独核对物理擦除与恢复行为 |
| `fts5.rs` 内部测试 | 400 | 原有 27 个单元测试需要重新评估 |
| 两个 erasure 集成测试 | 每个文件 300 | 需要覆盖事务故障与重建恢复 |

所有数值均为硬上限，测试文件与生产 `src` 分别计算。超过上限时按公开接口、schema、投影、重建、Forget、测试六个审查边界拆分。

#### B.3.5 回滚方式

| 状态 | 操作 | 必须保留 |
|---|---|---|
| 未合入 | 撤销施工分支，保留现有独立 FTS schema 与原始测试证据 | 原始 FTS 数据库、27 个测试的历史结果、Forget 专项测试证据 |
| 已合入未发布 | 应用回滚优先；禁止在没有数据核对的情况下切回旧索引形态 | canonical 内容、稳定 rowid 对应关系、Forget 记录、watermark、schema version |
| 已发布 | 禁止自动降级 external-content schema；必要时通过受控重建恢复索引 | canonical 内容表、Forget 权威记录、索引重建证据、watermark 与迁移版本 |

特殊限制：

1. 已 Forget 的内容不能因为回滚而重新进入可检索状态。
2. 旧 FTS 自有内容不能被当作 canonical 真值恢复。
3. 重建失败时必须保持不可服务或 Partial 状态，不得虚报 Complete。
4. 不能通过删除 watermark 解决 generation 回退。
5. 不能把全量重建成功当成历史 Forget 物理删除成功的替代证明。

---

## §C 三人日级里程碑切分

本节按可独立验收的里程碑组织，不按完成百分比分配工作。人日区间均为计划估计，必须在实际文件、测试、调用关系与故障注入复杂度确定后校准。

### C.1 Fence 唯一签发者

| 里程碑 | 交付内容 | 可交付证据 | 人日 |
|---|---|---|---|
| F1 权威边界签发 | Owner 完成七字段权威归属裁决与 local-only 边界确认 | Owner 裁决记录；七字段传播矩阵；五处越权点清单 | 1–2 人日 [待实测校准] |
| F2 类型边界建立 | 三类逻辑/物理标识完成类型区分 | 类型定义审查；全仓引用检查；编译结果 | 2–3 人日 [待实测校准] |
| F3 签发路径收敛 | `forget_memory`、`forget_version`、`record_forget`、`install_fence`、`final_publication_gate` 按方案 C 收敛 | 五处逐项对照表；publication gate 负向测试；local-only 调用关系检查 | 2–3 人日 [待实测校准] |
| F4 签名凭据验证 | 建立 D 私钥签发与 Storage/Compiler 公钥验证路径 | `issuer_trust` 测试；错误签名拒绝；错误 namespace 拒绝；错误 target 拒绝；错误 `key_id` 拒绝 | 3–5 人日 [待实测校准] |
| F5 历史兼容与恢复 | 历史无签名记录分类、旧密钥验证与恢复路径验收 | legacy/unverified 测试；restore/forget 测试；公钥轮换测试；回滚演练记录 | 2–4 人日 [待实测校准] |

**独立验收标准**

- F1：没有 Owner 的权威边界书面确认，不能进入 F2。
- F3：五处越权点必须分别有结论；继承型 `memory-store` 必须证明其暴露的是本地物理记录还是 D 逻辑权威值，不能只检查其没有直接分配序列。
- F4：至少提供六类负向证据——签名内容被修改后拒绝；issuer 身份字符串匹配但签名无效时拒绝；未注册 `key_id` 拒绝；target 或 namespace 被替换后拒绝；已过期凭据按最终批准的有效期策略拒绝；Storage 不能生成 D 权威签名。
- F5：必须证明旧记录仍能参与必要的 Forgotten 判断与恢复判断，但不会被错误升级为已签名的 D 权威记录。

### C.2 Outbox 交付语义

| 里程碑 | 交付内容 | 可交付证据 | 人日 |
|---|---|---|---|
| O1 迁移基线 | 记录旧 schema、回填行为、旧测试基线，完成 A1–A9 接受 | schema 前后对照；`git grep compile_outbox`；迁移版本测试 | 1–2 人日 [待实测校准] |
| O2 四状态与迁移 | 四状态、字段一致性约束、两个索引及版本门控 | `outbox_schema_migration_is_idempotent`；旧数据回填测试；状态字段一致性测试 | 2–3 人日 [待实测校准] |
| O3 Claim 与租约 | 原子领取、token 栅栏、续租、过期恢复 | `outbox_claiming_is_exclusive_and_expired_leases_are_reclaimable`；`outbox_lease_renewal_rejects_expired_owner`；并发测试日志 | 2–3 人日 [待实测校准] |
| O4 效果 ledger 与 ack | 持久化效果与 digest 去重，独立 ack | `outbox_acknowledgement_is_idempotent_and_requires_durable_compile_effect`；`outbox_compile_effect_is_deduplicated_after_ack_crash`；digest mismatch 负向测试 | 2–4 人日 [待实测校准] |
| O5 消费者与恢复验收 | CLI 接入、重试、dead-letter、重投及崩溃恢复 | `cargo test -p brain-cli`；其余六个专项测试；八场景运行记录 | 2–4 人日 [待实测校准] |

**独立验收标准**

- O1：原始 HOLD 分支必须与新实施分支建立证据关系，且 Owner 对新测试文件明确授权。
- O2：重复执行初始化不能重复迁移；旧 intent 回填不能重复生成；既有 delivered 或 attempt 信息不能被回填重置。
- O3：两个消费者并发领取同一批 pending intent 时，不得取得同一个有效 lease。
- O4：必须覆盖两个事务之间的崩溃窗口——编译效果事务提交前崩溃；编译效果事务提交后、ack 前崩溃。第二种情况恢复后必须证明不会产生重复编译效果。
- O5：至少完整提供八场景运行记录（两消费者同时 claim 互斥；lease 到期可重新领取；旧 token ack 拒绝；合法 owner 可续租；retry backoff 未到时间不能领取；retry limit 转入 dead_letter；ack 后进程崩溃不重复产生效果；dead-letter redrive 仅显式运维恢复）。

### C.3 FTS5 公开 Port 与 external-content

| 里程碑 | 交付内容 | 可交付证据 | 人日 |
|---|---|---|---|
| S1 Port 契约 | 九个公开值类型及八个方法的接口审查完成 | `pub trait MemorySearchPort` 检查；公开类型检查；接口审查记录 | 1–2 人日 [待实测校准] |
| S2 External-content schema | canonical 表绑定、稳定 rowid、同步机制及 schema 迁移完成 | `content=`、`content_rowid=` 检查；INSERT/UPDATE/DELETE 同步测试 | 2–4 人日 [待实测校准] |
| S3 增量投影与 watermark | 投影变更与 watermark 原子推进 | generation 回退测试；partition 隔离测试；Strict/NonStrict 测试 | 2–3 人日 [待实测校准] |
| S4 Forget erasure | 单条删除、事务故障注入、恢复及重建一致性完成 | 两个 erasure 集成测试；14 步验收日志 | 3–4 人日 [待实测校准] |
| S5 CLI 与后端证据 | CLI 使用新 Port，补齐 SC/TAB 证据 | CLI 测试；SC-04..18 证据矩阵；TAB-G1..G5 证据矩阵 | 2–4 人日 [待实测校准] |

**独立验收标准**

- S1：`MemorySearchPort` 必须独立于 `MemoryStorage`，公开契约不包含 SQLite FTS5 特有类型。
- S2：索引不再以自有内容存储保存 claims JSON；canonical 内容变化时索引保持同步。
- S3：watermark 推进与投影变化必须具有原子性；Strict 缺失或过期必须失败；NonStrict 必须返回 Partial。
- S4：14 步 Forget 序列全部通过，包含提交前回滚、提交后崩溃、重启与重建。
- S5：不能只提供 SQLite 内部测试。凡是要求整后端证明的 SC，必须提供完整后端证据；不能用 CLI 检索成功替代后端权威证明。

### C.4 里程碑合入门槛

| 门槛 | 必须具备的证据 |
|---|---|
| M1 | Owner 对应阶段的书面授权 |
| M2 | 独立里程碑测试 PASS |
| M3 | 对应 crate 的 Clippy PASS |
| M4 | 修改路径没有超出授权范围 |
| M5 | 双语文档与管理门禁 PASS |
| M6 | 回滚数据清单与 migration 状态已记录 |

不允许把尚未验收的后续里程碑依赖提前合入主分支。

---

## §D 风险登记

### D.1 Fence 唯一签发者

| ID | 风险 | 被打断的具体方式 | 对策 |
|---|---|---|---|
| F-R1 | PR `#2129` 历史工作不完整 | 旧分支远程不存在，无法通过分支名证明五处越权点已处理；重复实施可能产生重复类型、重复 API 或相反语义 | 建立五处逐项映射，以当前 main 实测结果为实施基准；只有可复核的已合入证据才能抵扣工作 |
| F-R2 | 七字段传播不完整 | Rust 类型已区分，但 SQLite schema 或 BMCP wire 仍使用同名通用整数，跨进程后重新混淆逻辑与本地序列 | 七字段传播矩阵必须覆盖类型、参数、schema、wire、receipt、restore 与重放 |
| F-R3 | 历史无签名记录被拒绝 | 签名接入后，旧 restore 或 Forget 读取路径因缺凭据而全部 fail-closed，导致历史数据无法恢复或无法继续执行 Forgotten 判断 | 使用 legacy/unverified 分类；对历史可见性与新权威写入分别定义策略；不自动升级历史记录 |
| F-R4 | 签名与上下文绑定混淆 | 代码只比较 `issuer_id == "D"`，或只用 `payload_binding.rs` 上下文绑定，就宣称签名验证通过 | 强制验证规范化载荷的密码学签名；上下文绑定只作附加检查 |
| F-R5 | 公钥轮换破坏历史验证 | 新密钥替换旧密钥后，历史凭据无法重新验证，导致恢复或审计失败 | 保留旧公钥验证能力；轮换必须有 `key_id`、有效期与历史验证规则 |
| F-R6 | 权威路径分裂 | `final_publication_gate` 使用新签发机制，而 Forget 或 restore 仍使用旧本地逻辑序列 | 逐条审计生产调用图；对所有权威消费入口执行负向测试 |
| F-R7 | D 签发成功但 Storage 提交失败 | D 已签发凭据、Storage 未持久化；重试时生成第二条逻辑操作或发生重复效果 | 统一 `operation_id`，定义凭据查询、幂等重放与提交恢复协议 |
| F-R8 | 有效期规则未定 | `issued_at`、`expires_at` 的时钟偏差与恢复窗口未统一，合法凭据被误拒 | Owner 单独批准有效期、容忍窗口与恢复验证规则后才进入 F4 |

最高优先级：F-R1、F-R3、F-R7（分别对应重复施工、历史数据不可用、权威操作无法可靠恢复）。

### D.2 Outbox 交付语义

| ID | 风险 | 被打断的具体方式 | 对策 |
|---|---|---|---|
| O-R1 | HOLD 分支被误当成可直接合入 | `test/m20-outbox-atomicity` 已有 446 行、5 passed，但仍违反冻结令；直接合入导致未经授权修改测试目录 | 先取得明确解冻授权；把原始分支作为历史证据，不把 PASS 当作新状态机验收 |
| O-R2 | 旧五个测试语义相反 | 旧测试以「不互斥」「ack 未实现」等否定行为为前提，只改实现不改测试会继续保护错误行为 | 按映射表改名并更新断言；禁止保留误导性测试名称 |
| O-R3 | 跨库 exactly-once 不成立 | event-store、权威 `--store`、临时 admission 不共享一个 SQLite 事务，跨库崩溃可能一边提交一边未提交 | 明确采用至少一次投递；依赖权威 store 中的 `compile_effect_ledger` 去重 |
| O-R4 | ack 早于效果提交 | 消费者先 ack 再持久化编译结果，崩溃后 intent 已 delivered 但效果不存在 | ack API 强制要求效果 ledger 存在且 digest 一致；效果事务先提交，ack 后提交 |
| O-R5 | `ProcessingState` 与 Outbox 双写 | 两套状态系统同时被当作交付完成标志，一边成功一边失败，恢复时出现无法判定的组合 | Outbox 只记录交付状态；`ProcessingState` 保持独立；禁止用它推断 delivered |
| O-R6 | 过期 token 仍能确认 | 旧消费者在 lease 被回收后继续运行，错误确认新消费者处理的 intent | 每个状态变更必须带 token；renew、retry、ack 都验证 token 与过期时间 |
| O-R7 | 整表 no-update 触发器残留 | 测试 fixture 或生产 schema 仍保留 `compile_outbox_no_update`，合法 claim/ack 无法写入 | 只保护不可变身份字段；搜索生产 schema 与 fixture，逐处删除旧假设 |
| O-R8 | 迁移重复执行 | 每次 `initialize()` 无条件 `ALTER`，造成启动失败或版本不一致 | 显式 schema version，事务内迁移并记录版本；增加幂等迁移测试 |
| O-R9 | 回填重置交付历史 | `INSERT OR IGNORE` 被替换或迁移逻辑覆盖 delivered、attempt_count | 保持追加式回填，测试已有记录不被重置 |
| O-R10 | 时间源分裂 | lease 用系统时间、重试用另一逻辑时钟，产生错误的过期判断 | 全部使用既有 `SqliteEventStore::now()` |
| O-R11 | dead-letter 被隐式恢复 | 普通 claim 或自动回收把 dead_letter 重新置为 pending | redrive 必须有显式运维 API 与独立审计记录 |
| O-R12 | 并发消费者的顺序漂移 | 领取时按 `created_at` 或 rowid 的非权威含义排序，改变既有物理顺序 | 固定按 `event_row ASC, outbox_row ASC`；并发与重试测试覆盖 |

最高优先级：O-R3、O-R4、O-R5、O-R6。其中 O-R3 不能靠增加重试解决，必须由 ledger 建立效果去重边界。

### D.3 FTS5 公开 Port

| ID | 风险 | 被打断的具体方式 | 对策 |
|---|---|---|---|
| S-R1 | 27 个内部测试失效 | `fts5.rs` 改成 external-content 后，原测试对 FTS 自有内容存储、插入、删除的假设不再成立 | 逐项审查 27 个测试，区分需要保留的行为与必须重写的物理实现断言 |
| S-R2 | 两个 erasure 集成测试断言基础改变 | `fts5_erasure_consistency.rs`、`sc_fts5_erasure.rs` 可能把旧的自有内容行、旧删除行为当作擦除证明 | 重新定义验收对象：canonical 内容、external-content 索引、MATCH 结果及重建后结果 |
| S-R3 | external-content 只改 schema 未改同步 | 虚表有 `content=`，但 canonical UPDATE/DELETE 没有完整同步，索引与真值分离 | 将 INSERT/UPDATE/DELETE 同步作为 S2 整体验收，不允许只检查 DDL 字符串 |
| S-R4 | Forget 只做检索隐藏 | SQL 谓词排除了 Forgotten Memory，但 FTS5 内部旧 token 仍可 MATCH | 必须执行 14 步序列，特别是原始 MATCH、重启及重建后检查 |
| S-R5 | 并发重建覆盖新投影 | rebuild 扫描期间有新 projection 或 Forget，旧重建结果覆盖新 watermark | 一致快照、同事务发布或影子索引同事务切换；拒绝旧 generation 覆盖新 generation |
| S-R6 | watermark 被误认为 D cursor | 用 SQLite 自增 rowid 或本地 generation 伪装 D 逻辑提交进度 | 独立类型与命名；watermark 只作派生投影进度 |
| S-R7 | Port 反向污染 `MemoryStorage` | 把 FTS5 检索方法直接加进 `MemoryStorage`，迫使所有后端实现 SQLite 特有能力 | `MemorySearchPort` 独立定义；独立后端能力与错误契约 |
| S-R8 | Scope 在 LIMIT 后过滤 | 先取 LIMIT 条再过滤 scope，合法结果被遗漏或返回数量不稳定 | Scope 在 SQL LIMIT 前过滤，应用层再二次校验 |
| S-R9 | Fence 两层过滤缺失 | 只检查 Memory 层不检查 Version 层，被 Fence 抑制的旧版本仍可见 | 保留两层 Fence 检查，并提供针对性测试 |
| S-R10 | 错误变体不兼容 | 新增 `StorageError` 变体导致所有 exhaustive match 与序列化消费者需同步升级 | 第一阶段复用现有 13 个错误变体；确需新增时另行提出版本兼容审查 |
| S-R11 | Partial 被当作失败 | NonStrict 返回部分结果，但调用者按完整结果处理 | `SearchCompleteness` 明确区分 Complete/Partial |
| S-R12 | 历史 SC/TAB 状态被继承 | 新 Port 已有专项测试，但旧后端 SC/TAB 记录仍被标 PASS | 重新提供整后端证据；旧 CLOSED 不自动继承 |

最高优先级：S-R1、S-R2、S-R4、S-R5。尤其不能以 external-content schema 创建成功证明 Forget 已物理擦除。

### D.4 跨事项风险

| ID | 风险 | 被打断的具体方式 | 对策 |
|---|---|---|---|
| X-R1 | 并行分支修改 `brain-cli/src/main.rs` | Outbox compile 与 FTS5 search 同时改 CLI 入口，冲突或一方丢失另一方接入 | 固定文件所有权；CLI 集成阶段串行 |
| X-R2 | 三类进度字段再次混用 | D commit cursor、Outbox event/outbox row 与 FTS5 watermark 在日志或 API 中使用同一泛化字段 | 类型与字段名明确区分；禁止把本地物理行号暴露为逻辑权威游标 |
| X-R3 | 跨事项测试相互借证 | Outbox 的编译成功被当作 FTS 投影追平，或 FTS 检索成功被当作 Forget 权威验证 | 三套独立验收矩阵；测试 PASS 只对本事项本里程碑有效 |
| X-R4 | 门禁基线错误 | PR 使用错误 base SHA，文档检查结果与实际合入差异不一致 | 每个 PR 记录真实 merge-base、base SHA、HEAD SHA 与门禁输出 |
| X-R5 | 解冻范围扩张 | 某项 Owner 授权被误解为整个 `crates/**/src` 或 `tests` 解冻 | 按目录与文件逐项授权，PR 变更路径与授权清单比对 |

---

## §E 解冻申请清单

### E.1 如果只能先解冻一项

首选：**Fence 唯一签发者**。

理由：Fence 是逻辑权威边界，它不稳定时，Outbox 的效果确认与 FTS5 的 Forget 删除都容易把本地状态误当成权威状态。

### E.2 三项解冻排序

| 排名 | 事项 | 解冻理由 | 解冻范围 |
|---:|---|---|---|
| 1 | Fence 唯一签发者 | 阻塞其他两项对权威 Fence/Cursor 的正确消费；同时涉及历史数据恢复，风险最高 | `memory-authorization`、`memory-storage-sqlite`、`memory-event-store-sqlite`、`memory-compiler`、`memory-store` 相关授权路径及对应测试 |
| 2 | Outbox 交付语义 | 有明确状态机与独立 SQLite 事务边界，可单独验收；与 FTS5 公开接口相对独立 | `memory-event-store-sqlite`、`memory-compiler`、`brain-cli` 对应路径及新增 `outbox_atomicity.rs` |
| 3 | FTS5 索引形态 | 对现有物理 schema、27 个内部测试及 Forget 证明影响最大；依赖稳定的权威 Forget 边界 | `memory-storage`、`memory-storage-sqlite`、两个 erasure 集成测试与 CLI 检索接入 |

排序采用三个因素：

| 因素 | Fence | Outbox | FTS5 |
|---|---|---|---|
| 阻塞其他事项的程度 | 高 | 低 | 低 |
| 实施风险 | 高 | 高 | 高 |
| 独立验收能力 | 高 | 高 | 中高 |

风险排序不是工作量排序。Fence 虽需先建立更多跨组件契约，但其验收结果能直接解除后续两项的权威语义不确定性。

### E.3 三份解冻申请应包含的授权条款

**申请一：Fence**

- 授权范围：方案 C。
- 明确五处越权点的修改权限。
- 明确七字段传播审计权限。
- 明确 `IssuerTrustRegistry` 与非对称签名接入权限。
- 明确历史无签名记录的兼容策略。
- 明确是否允许 migration。
- 不授权把历史本地序列升级为 D 权威值。

**申请二：Outbox**

- 授权范围：四状态状态机、schema migration、claim/lease/ack/retry/redrive。
- 明确允许新增 `outbox_atomicity.rs`。
- 明确允许修改 `memory-event-store-sqlite`、`memory-compiler`、`brain-cli`。
- 明确 A1–A9 的接受结果。
- 明确 `compile_effect_ledger` 的权威库归属。
- 不授权修改 D Fence/Cursor 的签发逻辑。

**申请三：FTS5**

- 授权范围：独立公开 Port、external-content、watermark、增量投影、重建与 Forget 删除。
- 明确允许修改 27 个内部测试。
- 明确允许修改两个 erasure 集成测试。
- 明确 canonical 内容表与稳定 rowid。
- 明确是否允许索引 schema migration。
- 不授权修改 D 签发规则。

### E.4 不应纳入任何一份解冻申请的事项

| 项目 | 原因 |
|---|---|
| 将全部 `crates/**/src` 解冻 | 超出单项施工所需范围 |
| 将全部 `crates/**/tests` 解冻 | 无法把授权与测试变更对应 |
| 将 `08-bmcp-protocol/schemas/*.json` 自动解冻 | 三项设计均不能自动证明需要改变 BMCP schema |
| 将 `benches/` 解冻 | 当前三事项验收不依赖性能基准 |
| 将 `ProcessingState` 合并进 Outbox | 破坏两个状态域独立性 |
| 将 FTS5 watermark 改为 D cursor | 破坏派生投影与逻辑权威边界 |
| 将 local-only Fence 记录升级为签名记录 | 破坏历史真实性 |

---

## §F `[待实测校准]` 清单

### F.1 人日估计

| 事项 | 里程碑 | 估计区间 | 校准所需实测数据 |
|---|---|---:|---|
| Fence | F1 权威边界 | 1–2 人日 [待实测校准] | Owner 裁决轮次、七字段传播审计实际工作量 |
| Fence | F2 类型边界 | 2–3 人日 [待实测校准] | 实际涉及的 crate、类型、调用点及兼容转换数量 |
| Fence | F3 签发路径 | 2–3 人日 [待实测校准] | 五处越权点的真实调用图、生产调用点数量 |
| Fence | F4 签名验证 | 3–5 人日 [待实测校准] | Registry 复用程度、签名载荷设计、Storage/Compiler 接入范围 |
| Fence | F5 历史兼容 | 2–4 人日 [待实测校准] | 历史数据样本、restore/forget 兼容路径、轮换测试数量 |
| Outbox | O1 迁移基线 | 1–2 人日 [待实测校准] | 原始 schema、回填行为、HOLD 分支差异 |
| Outbox | O2 四状态与迁移 | 2–3 人日 [待实测校准] | 实际 migration 数量、旧数据分布、状态约束覆盖面 |
| Outbox | O3 Claim 与租约 | 2–3 人日 [待实测校准] | 并发模型、SQLite 锁行为、租约故障注入数量 |
| Outbox | O4 Ledger 与 ack | 2–4 人日 [待实测校准] | 权威 store 提交路径、digest 计算与跨库恢复路径 |
| Outbox | O5 消费者与恢复 | 2–4 人日 [待实测校准] | CLI 实际调用链、并发消费者及八场景测试复杂度 |
| FTS5 | S1 Port 契约 | 1–2 人日 [待实测校准] | 公开类型依赖、错误类型兼容及接口审查次数 |
| FTS5 | S2 External-content | 2–4 人日 [待实测校准] | canonical 表、rowid、同步机制与 schema migration 实际差异 |
| FTS5 | S3 投影与 watermark | 2–3 人日 [待实测校准] | generation、partition、lifecycle cursor 实际传播范围 |
| FTS5 | S4 Forget erasure | 3–4 人日 [待实测校准] | 27 个测试的重写数量、故障注入复杂度及重建耗时 |
| FTS5 | S5 CLI 与证据 | 2–4 人日 [待实测校准] | CLI 调用链、SC/TAB 缺失证据数量 |

按当前里程碑估算的汇总：

| 事项 | 人日区间 |
|---|---:|
| Fence | 10–17 人日 [待实测校准] |
| Outbox | 9–16 人日 [待实测校准] |
| FTS5 | 10–17 人日 [待实测校准] |
| 合计 | 29–50 人日 [待实测校准] |

该合计是里程碑区间求和，不含并行收益，也不含 Owner 等待时间。

### F.2 Diff 规模与评审上限

前文单步最大 diff 为硬上限而非估计值，因此不需要校准标记。

| 事项 | 修改类型 | 硬上限 | 校准所需数据 |
|---|---|---:|---|
| Fence | 权威类型 | 200 行 | 实际类型传播差异 |
| Fence | 签发/验证 | 200 行 | 签名入口与验证调用点 |
| Fence | 历史兼容 | 200 行 | 实际迁移与兼容路径 |
| Fence | 单个测试文件 | 300 行 | 测试场景与 fixture 复用情况 |
| Fence | 文档 | 250 行 | 权威矩阵实际变化 |
| Outbox | Schema | 200 行 | migration 与约束实际变化 |
| Outbox | Claim/lease/retry | 200 行 | API 与状态转换拆分情况 |
| Outbox | Ledger/ack | 200 行 | 效果事务与确认边界 |
| Outbox | CLI | 200 行 | 消费者调用链实际变化 |
| Outbox | 测试文件 | 400 行 | 故障注入与并发测试实际复杂度 |
| FTS5 | 公开 Port | 200 行 | 实际公开类型与方法数量 |
| FTS5 | External-content | 200 行 | schema 与同步机制差异 |
| FTS5 | 增量投影 | 200 行 | watermark 与事务路径差异 |
| FTS5 | 全量重建 | 200 行 | 快照与并发控制变化 |
| FTS5 | Forget 删除 | 200 行 | 删除与恢复路径变化 |
| FTS5 | 内部测试 | 400 行 | 原测试迁移后的实际差异 |
| FTS5 | 单个 erasure 集成测试 | 300 行 | 每个测试的断言变化 |

评审成本校准方式：每个已合入里程碑记录实际新增行数、删除行数、文件数量、独立提交数量、审查轮次、因超出单步上限而拆分的次数、测试返工次数。后续调整的是拆分粒度，不是提高硬上限来减少审查。

### F.3 文件规模估计

本文档不对最终修改文件数量作虚构预测。实施前必须通过实际 diff 统计：

| 事项 | 需要统计的文件类别 | 校准所需数据 |
|---|---|---|
| Fence | authorization、storage、event-store、compiler、store、CLI、测试及相关文档 | 每个越权点实际修改文件与引用文件 |
| Outbox | event-store SQLite、compiler、brain-cli、migration、集成测试与 fixture | 生产消费者调用图、测试 fixture 与 schema 依赖 |
| FTS5 | memory-storage、memory-storage-sqlite、CLI、内部测试、两个 erasure 测试 | Port 调用关系、27 个内部测试逐项处置结果 |

统计必须区分：生产源码文件、集成测试文件、内部单元测试所在源码文件、数据库迁移与 fixture 文件、文档文件。不能把测试文件数量当成独立测试 target 数量。

### F.4 测试规模校准

| 事项 | 当前已知数量 | 计划新增或改造 | 校准所需数据 |
|---|---:|---|---|
| Fence | 已定位 5 处越权点、3 处 UNVERIFIABLE | 逐处建立正向、负向及历史兼容验证 | 每个生产入口实际测试覆盖情况 |
| Outbox | HOLD 分支已有 5 个测试 | 5 个既有测试改造、8 个专项测试新增 | 每个测试的故障注入、并发覆盖与实际执行结果 |
| FTS5 | `fts5.rs` 内已有 27 个 `#[test]` | 逐项迁移或重新定义断言 | 27 个测试的保留、改写、替换对应表 |
| FTS5 | 已有 2 个相关 erasure 集成测试 | 两个测试重新定义断言基础 | canonical 表、索引删除与重建的覆盖差异 |
| FTS5 | Forget 验收定义 14 步 | 全序列执行 | 故障注入、重启、重建各阶段日志 |

注意区分：Outbox 的 13 个测试场景 = 5 个既有 + 8 个新增；27 个内部测试是当前事实，不代表全部删除或全部重写；Forget 的 14 步是验收序列，不代表 14 个独立测试函数；5 处越权点与 3 处 UNVERIFIABLE 是审计对象数量，不代表最终测试数量。

### F.5 风险概率与返工规模校准

| 事项 | 需要重点校准的风险 | 实测数据 |
|---|---|---|
| Fence | `#2129` 重复工作 | 当前 main 的五处调用点与可复核历史提交的逐项差异 |
| Fence | 历史无签名数据兼容 | 实际历史记录样本、restore 与 forget 读取路径 |
| Fence | 公钥轮换 | 当前 Registry 的密钥生命周期能力与历史验证能力 |
| Outbox | 跨库效果重复 | event-store、`--store` 与 admission 的实际事务边界 |
| Outbox | 双状态源 | 全仓 `ProcessingState` 与 `compile_outbox.status` 的读写调用点 |
| Outbox | HOLD 分支冲突 | 当前分支提交、测试文件与新设计之间的实际差异 |
| FTS5 | 测试断言失效 | 27 个内部测试与两个集成测试的断言依赖 |
| FTS5 | Forget 物理擦除 | canonical 内容、FTS 内容、MATCH 与 rebuild 的实际结果 |
| FTS5 | 并发重建 | 重建期间新增、更新、Forget 的交错执行结果 |

### F.6 最终校准输出要求

每项施工结束时必须生成独立校准记录，字段：`base_sha`、`head_sha`、`files_changed`、`src_diff_lines`、`test_diff_lines`、`tests_passed`、`tests_failed`、`clippy_result`、`migration_version`、`rollback_verified`、`owner_acceptance`、`estimated_person_days`、`actual_person_days`、`calibration_delta`。

最终合规判定遵循三个独立条件，必须同时满足：

1. **实现正确性**：测试、事务、恢复、错误处理与边界约束全部成立。
2. **权威正确性**：D 权威、Storage 本地记录、Outbox 交付账本、FTS5 派生投影之间没有语义混用。
3. **治理正确性**：每个修改都获得对应解冻授权，文档门禁通过，历史数据与回滚证据保留。

任何一项的 PASS 都不能替代另外两项。
