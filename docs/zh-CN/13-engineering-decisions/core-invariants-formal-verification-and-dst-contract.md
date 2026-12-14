---
document_metadata:
  steward: "Architecture Governance"
  domain: testing-acceptance
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verification_note: "PG2-06 (#3369) 核心不变量 I-07、I-10、I-12、I-16、I-17、I-20 的形式化验证与确定性仿真测试（DST）契约；待 Owner A 与各领域 Owner 签批。"
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Formal verification (TLA+/Quint) and Deterministic Simulation Testing (DST) contract for core invariants I-07, I-10, I-12, I-16, I-17, I-20"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "13-engineering-decisions/core-invariants-formal-verification-and-dst-contract.md"
    en: "docs/en/13-engineering-decisions/core-invariants-formal-verification-and-dst-contract.md"
---

# 核心不变量形式化验证与确定性仿真测试（DST）契约

- **关联 Issue / 工作项**：`#3369`（`PG2-06`，`0 crates/**`，仅含 `scripts/ci/check_repository_hygiene.py` 单路径白名单放行 `00-governance/schemas/verification-evidence-envelope.schema.yaml`）｜`Draft` / `Non-Canonical` / `Normative`（不宣称任何不变量当前已达 `PROVEN`）
- **治理总入口**：[`layer-12-testing-and-acceptance-governance.md`](../../../13-engineering-decisions/layer-12-testing-and-acceptance-governance.md)｜**证据信封 Schema**：[`verification-evidence-envelope.schema.yaml`](../../../00-governance/schemas/verification-evidence-envelope.schema.yaml)
- **英文对等件**：[`core-invariants-formal-verification-and-dst-contract.md`](../../en/13-engineering-decisions/core-invariants-formal-verification-and-dst-contract.md)
- **不变量范围边界**：严格限定在 [`00-governance/architecture-invariants.md`](../00-governance/architecture-invariants.md) 已批准的 24 条架构不变量（`I-01`..`I-24`）内，不新增任何不变量编号。

## 1. 目标与双钥匙（Dual-Key）`PROVEN` 裁决规则

单纯的单元测试与集成测试无法穷举并发交错、崩溃恢复边界与过期 Fence 竞态；反之，脱离真实 Rust 实现的孤立形式化模型也可能与生产代码发生语义漂移。为同时杜绝覆盖盲区与空洞证明宣称，本契约确立 Layer-12 `Axis 3`（`UNVERIFIED` / `TESTED` / `DST_CHECKED` / `PROVEN`）的**双钥匙规则（Dual-Key Rule）**：

1. **钥匙 1 — 形式化模型验证（`TLA+` / `Quint`）**：经机器检验的状态机规约必须覆盖对应不变量的安全性（Safety）、活性（Liveness，显式公平性前提下）以及非空洞的 `sometimes` 可达性见证，且必须（MUST）满足 `counterexample_count == 0` 与 `reachability_properties_witnessed >= 1`。
2. **钥匙 2 — 确定性仿真测试（`DST`，FoundationDB / Stateright 风格）**：由可复现种子驱动的确定性仿真框架必须（MUST）直接驱动真实生产状态机（严守 `AV-05`，严禁绕过生产边界），在注入网络、存储、时钟与崩溃故障下满足 `invariant_violation_count == 0` 与 `reachability_witness_count >= 1`。
3. **缺一不可的严格封顶红线**：
   - 仅有形式化模型（缺乏真实实现上的 DST 通过实证）时，`Axis 3` 最高仅可记为 `TESTED`（若未执行可运行测试则保持 `UNVERIFIED`）——**严禁（MUST NEVER）**宣称 `PROVEN`。
   - 仅有 DST（缺乏绑定同一 `spec_commit_sha` 的零反例形式化模型）时，`Axis 3` 最高仅可记为 `DST_CHECKED`——**严禁（MUST NEVER）**宣称 `PROVEN`。
   - 仅当 `Axis 1 == DESIGN_FROZEN`、`Axis 2 == PASS`（六条反空洞红线 `AV-01..AV-06` 全部为 `true`）、钥匙 1 通过、钥匙 2 通过，且两者引用均封装于合法的 DSSE-v1 + RFC 8785 JCS + Ed25519 `verification-evidence-envelope.schema.yaml` 证据产物中时，方可晋升为 `Axis 3: PROVEN`。

## 2. 六大核心不变量形式化与 DST 规约矩阵

下述 6 条核心并发、边界与生命周期不变量（`I-07`、`I-10`、`I-12`、`I-16`、`I-17`、`I-20`）为 Gate B 生产验收前的强制双钥匙验证目标。

| 不变量 | 责任 Owner | `TLA+` / `Quint` 状态机属性（Safety、Liveness、`sometimes` 可达性） | `DST` 故障注入画像与对抗场景 | 强制反例与可达性见证（`AV-04`） |
|---|---|---|---|---|
| **I-07**<br>编辑 Memory Context 不得直接修改 Canonical Memory | D（权威）；G、E、F | **Safety**：`∀t: ContextEdit(t) => CanonicalStore' = CanonicalStore`（任何上下文编辑均不改变规范存储的版本图与摘要）。<br>**Liveness**：在上下文提交弱公平（`WF`）下，合法编辑必然终止于 `ContextCommitted` 且不阻塞规范写入。<br>**`sometimes`**：`∃s: ContextVersion(s) > 0 ∧ CanonicalDigest(s) = CanonicalDigest(s_0)`。 | 在共享记忆 ID 上交错并发执行 `ContextEdit`、`ContextCompact` 与 `CanonicalCommit`；注入事务中途崩溃、SQLite `SQLITE_BUSY`/`SQLITE_FULL`、PG `40001` SSI 中止与 WAL 重放重启。 | **反例**：经由上下文编辑路径尝试直写规范存储必须（MUST）被类型/端口边界拒绝。<br>**可达性**：至少观测到一次上下文编辑成功提交且规范摘要保持不变。 |
| **I-10**<br>只有在 Adapter 明确 ACK 后，Context Delivery 才能标记为 `Applied` | G（权威）；C、H | **Safety**：`∀d: DeliveryState[d] = Applied => ∃ack ∈ AckLog: ack.attempt_id = d.attempt_id ∧ ack.valid_sig ∧ ack.epoch >= d.fence_epoch`。传输层 `Accepted` 绝不等价于 `Applied`。<br>**Liveness**：在公平网络投递下，每个未被替代的 Attempt 最终到达 `Applied` 或终态 `Superseded`/`Failed`。<br>**`sometimes`**：`∃d: DeliveryState[d] = Accepted ∧ DeliveryState[d] ≠ Applied` 且 `∃d2: DeliveryState[d2] = Applied`。 | 注入 ACK 丢包、重复、乱序；传输层返回 `Accepted` 后 Adapter 在发送 ACK 前崩溃；被新版本替代后到达的迟到 ACK；网络分区与时钟偏移。 | **反例**：仅有传输层 `Accepted` 或超时而无显式 ACK 时，严禁（MUST NOT）跃迁至 `Applied`。<br>**可达性**：同时观测到 `Accepted 但未 Applied` 与合法 ACK 后的 `Applied` 状态。 |
| **I-12**<br>Memory 内容是不可信数据，不得获得 system/developer 指令权威 | C（权威）；B、G、H、I | **Safety**：`∀m ∈ AssembledPrompt: Taint(m) = Untrusted => Role(m) ∉ {System, Developer} ∧ PrivilegedToolAuthority(m) = ∅`（污点在检索、压缩与 BMCP 装配全链路单调保持）。<br>**Liveness**：合法不可信记忆载荷仍可无死锁地装配进指定数据槽位。<br>**`sometimes`**：`∃m: UntrustedPayloadInjected(m) ∧ ContainedInDataSlot(m)`。 | 在 BMCP 帧、压缩摘要与多轮缓存命中路径中注入提示词注入载荷、角色伪造分隔符与不可信元数据字段；仿真部分解析错误。 | **反例**：试图提升为 `System`/`Developer` 角色或获取特权工具调用权限的对抗载荷必须（MUST）被隔离/拒绝。<br>**可达性**：合法记忆数据端到端保留 `Untrusted` 污点标记并完成装配。 |
| **I-16**<br>状态变更协议操作的重试，必须在其定义的幂等范围内满足幂等性 | H（权威）；D、E、G | **Safety**：`∀op1, op2: SameIdempotencyKey(op1, op2) ∧ SamePayloadDigest(op1, op2) => EffectCount = 1 ∧ Receipt(op1) = Receipt(op2)`；同键异载荷必须（MUST）确定性拒绝（`IdempotencyConflict`）。<br>**Liveness**：瞬态传输或节点故障后的重试操作最终返回持久化回执。<br>**`sometimes`**：`∃k: RetryCount(k) >= 2 ∧ CommittedMutations(k) = 1`。 | 注入重复客户端请求、提交落盘后响应刷出前崩溃、跨主节点切换/重启重放陈旧重试，以及同幂等键不同载荷的并发竞态。 | **反例**：同一幂等键携带被篡改载荷时，必须（MUST）返回确定性冲突错误且不产生状态变更。<br>**可达性**：多次重试序列仅产生恰好一次持久化状态跃迁并返回一致回执。 |
| **I-17**<br>每个 Context Version 必须具有唯一权威序列；并发变更必须串行化或通过明确并发控制解决 | G（权威）；C、D、H | **Safety**：`∀v1, v2: SameContextStream(v1, v2) ∧ Seq(v1) = Seq(v2) => Hash(v1) = Hash(v2)`（无分叉历史；每次非全量快照转换均绑定精确 `base_version`）。<br>**Liveness**：并发竞争下每轮至少一个写入者推进提交（无活锁），败者收到显式冲突错误。<br>**`sometimes`**：`∃c: ConcurrentWriters(c) >= 2 ∧ OneCommitted(c) ∧ OneConflictRejected(c)`。 | 在确定性调度交错下并发发起指向同一 `base_version` 的多路写入；注入 CAS 竞态延迟、PG `40001`/`40P01` 串行化失败与崩溃恢复重放。 | **反例**：携带过期 `base_version` 的写入必须（MUST）以显式并发冲突拒绝（禁止静默覆盖）。<br>**可达性**：同一仿真运行中同时见证胜者串行提交与败者显式冲突拒绝。 |
| **I-20**<br>Forget 与 Retention 治理必须按声明策略覆盖派生记录及二级表示 | I（权威）；D、E、F、G、H | **Safety**：`∀x ∈ ForgottenSet, ∀r ∈ DerivedReadSurface(x): Epoch(r) < ForgetFence(x) => Visible(r) = false`（过期 Fence 派生物不得发布或重新进入可见读取面、缓存、索引或投影）。<br>**Liveness**：清理工作线程弱公平（`WF`）下，所有已遗忘实体在有限步内达成全局闭环（`T1/T2/WAL`/索引/缓存清除或墓碑化）。<br>**`sometimes`**：`∃x: Forgotten(x) ∧ StaleDerivativeAttempted(x) ∧ BlockedByFence(x)`。 | 将 `Forget(x)` 与在途编译器投影、F 运行时索引刷新、G 上下文缓存加载、WAL 重放、快照恢复及携带旧 Fence 派生物的延迟消息队列并发竞态。 | **反例**：在 `ForgetFence(x)` 推进后尝试发布的旧 Fence 派生物必须（MUST）被拦截并丢弃。<br>**可达性**：完整见证从活跃记录、Fence 推进到零可见性闭环的全生命周期。 |

## 3. 证据绑定、反空洞强制执行与防陈旧规则

1. **强制证据信封**：任何宣称 `TESTED`、`DST_CHECKED` 或 `PROVEN` 的形式化验证运行与 DST 仿真批次，均必须（MUST）产出符合 [`00-governance/schemas/verification-evidence-envelope.schema.yaml`](../../../00-governance/schemas/verification-evidence-envelope.schema.yaml) 的证据产物，并复用 PG2-03 的 `DSSE-v1 + RFC 8785 JCS + Ed25519` 签名配置。
2. **反空洞绑定（`AV-01..AV-06`）**：
   - 初始状态不可满足或关键跃迁不可达的形式化规约违反 `AV-04`（强制 `reachability_properties_witnessed >= 1`）。
   - 通过 Mock 绕过真实存储、Fence、污点传播或并发控制检查的 DST 运行违反 `AV-05`（强制 `production_boundary_bypass_detected == false`）。
   - 任何修改所引用不变量契约或实现却未同步刷新 `subject_commit_sha` 与 `spec_commit_sha` 的提交均触发 `AV-06` 强制失效，并将原裁决降级为 `UNVERIFIED`。
3. **种子可复现性**：所有 DST 失败或通过报告必须（MUST）记录精确的确定性 `seed_range` 与 `fault_profiles`，以确保任意审查者均可按位重放同一执行调度序列。

## 4. 非声明边界（Non-Claims）

- 本文件为依据 Issue `#3369`（`PG2-06`）起草的 `Draft` / `Non-Canonical` / `Normative` 架构契约，不构成人工 Owner 签批。
- 本 PR 严守 `0 crates/**` 红线，在 `scripts/ci/**` 仅包含 `scripts/ci/check_repository_hygiene.py` 单路径白名单放行（仅放行 `00-governance/schemas/verification-evidence-envelope.schema.yaml`，无其他 CI 脚本或工作流变更），不宣称任何 `TLA+`/`Quint` 模型或 Rust DST 框架已完成执行并达成 `PASS` 或 `PROVEN`，且严格维持既有 24 条已批准架构不变量（`I-01`..`I-24`）。
