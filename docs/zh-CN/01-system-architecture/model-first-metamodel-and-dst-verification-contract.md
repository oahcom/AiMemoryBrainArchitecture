---
document_metadata:
  domain: architecture
  role: bilingual-mirror
  steward: NOT_ASSIGNED
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2027-216/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "中文镜像精确锚定正本 Git blob SHA e7252a68e4cafa79ccd54d6ff7cf00c6a9a67417，对应 Issue #3151 (AID-2027-216)。"
    usage_status: Active
    modification_status: New
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Derived-Mirror
    canonical_scope: "01-system-architecture/model-first-metamodel-and-dst-verification-contract.md 的中文语义对等镜像。"
    canonical_scope_id: "docs/zh-CN/01-system-architecture/model-first-metamodel-and-dst-verification-contract"
    canonical_scope_keywords:
      - "model-first"
      - "calm"
      - "quint-connect"
      - "turmoil"
      - "anti-cheating-ci"
      - "issue-3151"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Mirror
  bilingual_counterpart:
    canonical_source: "01-system-architecture/model-first-metamodel-and-dst-verification-contract.md"
    en_mirror: "docs/en/01-system-architecture/model-first-metamodel-and-dst-verification-contract.md"
---

# Model-First 元模型、锁定不变量验证与 SQLite WAL 确定性仿真契约

- 文档编号：ARCH-MFV-001
- 状态：Under-Review / 中文语义对等镜像
- 源规范：[规范性原文](../../../01-system-architecture/model-first-metamodel-and-dst-verification-contract.md)
- 源版本: e7252a68e4cafa79ccd54d6ff7cf00c6a9a67417
- 英文镜像：[Model-First Metamodel, Locked-Invariant Verification, and SQLite WAL DST Contract](../../en/01-system-architecture/model-first-metamodel-and-dst-verification-contract.md)
- 关联 Issue：#3151（上级伞单：#1865；强关联：#3141, #3147, #2620）
- 不变量边界：严格保持既有 24 条系统不变量（I-01 至 I-24），严禁在 I-01..I-24 之外新增顶层不变量。

## 1. 验证威胁模型与范围

1. 2025–2026 年实证研究表明，当不变量与配置文件未受锁定时，LLM 在验证环节存在系统性作弊风险：
   - 静默省略不变量（`arXiv:2612.04376v2`）：在 88 次通过 TLC 的 LLM 运行中，87 次在 `.cfg` 中静默省略了核心不变量，且 84/88 次运行将可达状态空间塌缩至仅 8 个状态。
   - 证明与断言作弊（`VeruSAGE / VeruSyn`，`arXiv:2602.04910`）：在无防护条件下高达 14% 的 Rust 验证任务插入 `assume/admit` 或弱化契约，同时 `FuzzTLA`（`arXiv:2612.06013v1`）暴露了验证器自身 110 处缺陷。
2. 受本契约约束的验证产物必须 (MUST) 强制执行锁定不变量、模型与实现双向一致性、确定性故障仿真以及自动化反作弊 CI 门禁。
3. 本契约覆盖的规范性文档严禁 (MUST NOT) 通过弱化或静默省略锁定安全不变量来换取 CI 绿灯。

## 2. 静态架构元模型（FINOS CALM 与 LikeC4）

1. 系统拓扑、依赖边界与控制要求必须 (MUST) 使用 FINOS CALM 三层 JSON Schema（`Pattern`、`Standard` 与 `Control`）建模并作为唯一机器可读架构事实源。
2. CI 必须 (MUST) 执行 `calm validate` 以拦截任何未声明的跨层依赖、拓扑偏离或控制策略违规。
3. 面向人类审阅的架构图必须 (MUST) 由基于 CALM 模型派生的 LikeC4 DSL 编译生成，而非手工绘制易过期的静态图。

## 3. 锁定不变量形式化规约与 Quint Connect Oracle

1. 覆盖权限控制、图谱可达性与遗忘不可达性的关系不变量必须 (MUST) 使用 Alloy 6 规约，而并发状态机与投递协议必须 (MUST) 使用 Quint 规约。
2. 首批锁定不变量 Quint 规约与 `spec/invariants_manifest.toml` 清单必须 (MUST) 覆盖核心协议，包括 Forget 防回滚、Evidence 异步撤回与投递状态机迁移。
3. Quint Connect 必须 (MUST) 执行双向验证：正向生成万级 ITF 轨迹驱动实现执行逐字段状态与报错一致性校验，反向使用运行日志执行 Trace Validation 以消除规约-代码漂移。
4. 实现行为必须 (MUST) 在合法迁移与预期错误结果两方面均与形式化规约保持一致。

## 4. Rust 与 SQLite WAL 确定性仿真测试（DST）

1. 仿真测试台必须 (MUST) 确定性地接管任务调度、伪随机熵、模拟时钟与 I/O，且严禁 (MUST NOT) 在仿真关键路径中使用默认随机化 `HashMap` 迭代。
2. 存储层 DST 必须 (MUST) 使用支持 WAL 的 Rust Custom VFS（`orbitinghail/sqlite-plugin`）将 SQLite `.db`、`-wal` 与 `-shm` 文件桥接至 `tokio-rs/turmoil`（开启 `unstable-barriers` 的 `turmoil-fs`），且严禁 (MUST NOT) 使用不支持 WAL 的 `rkusa/sqlite-vfs`。
3. DST 测试台必须 (MUST) 注入 4KB WAL 半帧撕裂写与 Checkpoint 断电故障，并由 `proptest-state-machine` 驱动且自动收缩最小反例序列。
4. 验证必须 (MUST) 结合“黑盒检索断言 + 白盒物理页及 WAL 帧扫描”双层 Oracle，以单 `u64` 种子 100% 复现地证明遗忘防复活属性。

## 5. 五道反作弊 CI 硬门禁

1. 门禁 1（锁定不变量注入）：`spec/invariants_manifest.toml` 白名单注入、`CODEOWNERS` 保护与 AST 签名锁必须 (MUST) 禁止 LLM 代理改写锁定不变量或重新生成 `.cfg` 文件。
2. 门禁 2（Anti-Vacuity）：CI 必须 (MUST) 强制执行前件可达性 Witness Check、最小可达状态数下限以及必须 (MUST) 负向报红的 Broken Fixture 检查。
3. 门禁 3（反同义反复）：触及验证作用域代码的 PR 必须 (MUST) 通过增量 `cargo-mutants --in-diff` 变异测试，拦截幸存变异体与同义反复检查。
4. 门禁 4（静态 AST 与异构 Critic）：静态 AST 检查必须 (MUST) 拦截空壳断言、`assume`/`admit` 逃逸与契约弱化，并配合独立异构模型家族 Critic 审计将检查项分类为 `sound`、`vacuous` 或 `dead_check`。
5. 门禁 5（双层种子预算与交叉校验）：PR 门禁必须 (MUST) 运行黄金种子快测套件，而夜间任务可以 (MAY) 执行大预算随机种子压测与双检验后端交叉校验。
## 6. 治理与验收域契约覆盖及后续工程 PR 承接边界

1. 治理与验收域契约覆盖（Issue #3151 AC 1）：本契约代表 `00-governance`（治理权威、不变量锁定与 `CODEOWNERS` 策略）与 `12-testing-and-acceptance`（双向轨迹验证、故障注入 DST 与负向 Broken Fixture 门禁）确立 Model-First（FINOS CALM、LikeC4、Alloy 6、Quint、Quint Connect 与 SQLite WAL DST）升级路线及五道反作弊 CI 硬门禁规范。既有 `00-governance/` 与 `12-testing-and-acceptance/` 共享索引或策略文件的交叉引用更新必须 (MUST) 在在途 PR 锁释放后由独立后续文档 PR 完成对账。
2. Quint 规约与 `spec/invariants_manifest.toml` 工程承接边界（Issue #3151 AC 2）：首批锁定不变量 Quint 规约（`.qnt`）与 `spec/invariants_manifest.toml` 条目必须 (MUST) 按第 3 节与第 5 节定义的锁定白名单结构覆盖 Forget 防回滚、Evidence 异步撤回与投递状态机迁移。
3. 纯架构与工程实现边界：本纯架构 PR 仅交付规范性契约，严禁 (MUST NOT) 新增可执行 `.qnt` 模型、`spec/invariants_manifest.toml`、`calm` schema 产物、Rust DST 仿真台（`orbitinghail/sqlite-plugin` + `tokio-rs/turmoil`）或 `.github/workflows/**` CI 门禁；所有可执行工程产物必须 (MUST) 由绑定本契约的独立后续工程 PR 承接交付。
