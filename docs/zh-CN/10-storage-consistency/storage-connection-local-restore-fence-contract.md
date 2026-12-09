---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
  role: design-specification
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
      last_verified_date: null
      last_verification_note: "仅为架构契约；尚未证明实现、运行时行为、崩溃注入或生产一致性。"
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
    canonical_scope: "Storage connection-local RestoreFenced admission, lock-order adherence, and WAL checkpoint result semantics"
    canonical_scope_id: "consistency-recovery/storage-connection-local-restore-fence"
    canonical_scope_keywords:
      - connection-local-gate
      - restore-fenced
      - permission-epoch
      - global-lock-order
      - wal-checkpoint
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "10-storage-consistency/storage-connection-local-restore-fence-contract.md"
    en: "docs/en/10-storage-consistency/storage-connection-local-restore-fence-contract.md"
    zh-CN: null
---
# 存储连接局部 RestoreFenced、锁序与 WAL 检查点契约

- 版本：1.0.0-draft
- 状态：**Draft / 规范性架构目标**
- 范围：连接局部准入与 WAL 检查点语义的纯架构契约；不声称实现或运行时符合性。
- 关联：Issue #3226；全局恢复协调 #3221；Schema 准入 #3225。
- 源规范：[根目录规范](../../../10-storage-consistency/storage-connection-local-restore-fence-contract.md)
- 源版本：52ff1cdc6b544cecfb172f07b350c0d793f526f8
- 英文镜像：[Storage Connection-Local RestoreFenced Contract](../../en/10-storage-consistency/storage-connection-local-restore-fence-contract.md)

## 1. 权威与依赖边界

本契约仅补充存储连接局部准入与 WAL 检查点语义，不创建第二套恢复状态机，也不替代[全局恢复契约](../../../10-storage-consistency/unified-forget-restore-fenced-witness-contract.md)中的 Restore/Witness 权威。它补充[五域锁序契约](../../../10-storage-consistency/five-domain-physical-consistency-and-lock-order.md)与[存储物理一致性契约](../../../10-storage-consistency/storage-physical-consistency-contract.md)。

1. Owner D 独占签发并推进 ForgetOperation 身份/状态及 ForgetFence 代次/游标。Owner I 独立拥有授权、PermissionEpoch 与防回滚 Witness 治理。Storage 仅持久化并执行所提供的值，MUST NOT 签发、推进、降低、修复或重新解释任一权威。
2. 全局恢复协调器与独立 Witness 保持权威地位。局部连接门控只能进一步收紧访问；MUST NOT 建立全局 READY、释放全局围栏，或替代当前 D Fence / I PermissionEpoch 决策。
3. Storage 是执行角色，不是额外 Owner。Owner E 保有事件接纳事实；Owner F 拥有派生索引/检索投影；Owner G 拥有 Context、Delivery 与 Applied 决策。连接局部准入不代表 E 已接纳、F 已新鲜、G 已交付或 Applied 已获准。
4. 本契约从属于全局权威与 Schema 契约。发生冲突时 MUST fail closed，并交由相关 Owner/治理流程解决；本文件不会静默取代任何依赖契约。

## 2. 连接局部 RestoreFenced 准入

连接门控是按连接、按操作执行的局部限制点。新建、重建、重连、恢复后或其他尚未重新验证的连接 MUST 默认 DENY。

只有在受保护操作最终可见性或提交边界新鲜验证全部适用条件后，才 MAY 继续：

1. 全局恢复协调器针对精确恢复代次与目标范围报告权威 READY。
2. 完整的必需域门控释放证明存在、有效、范围绑定且内部一致。
3. 适用的 Owner I 独立 Witness 证明符合当前部署配置，并位于数据库/备份回滚域之外。
4. 当前 Owner D ForgetFence 身份、范围与代次匹配操作的 tenant/partition/target 绑定。
5. 当前 Owner I PermissionEpoch 与授权决策匹配操作的 principal、scope 与 policy 绑定。
6. 所有条件均非 UNKNOWN、过期、陈旧、冲突、不可用或不可验证。

每个受保护操作都 MUST 在最终可见性/提交边界重新检查上述条件。仅在连接建立时检查或仅依赖缓存授权快照并不足够。重连、进程重启、恢复、权威 epoch 变化、scope 变化或证明丢失，均使先前局部准入失效；连接必须回到 DENY，直至重新验证。

当全局状态为 DENY/UNKNOWN、任一必需证明缺失或陈旧、任一权威不可用、Witness 无效或请求范围无法证明时，门控 MUST DENY。MUST NOT fail open、静默降级、自行修复权威、扩大 tenant/partition 范围，或将局部成功转化为全局恢复完成。

门控 MUST NOT 签发、递增、重建、替代或重新解释 D Fence；MUST NOT 签发或转发缓存中的 I PermissionEpoch；也 MUST NOT 豁免 Owner I 授权或 Witness 要求。它只执行当前提供的权威值。

## 3. 全局锁序与事务边界

唯一的全局多域获取顺序为：

`D4 → D1 → D2 → D3 → D5`

1. 这是一个全序，不代表可以从 D4 直接跳到 D5 并省略所需的中间域。操作仅获取其所需域，但必须按照总序中的相对顺序获取。
2. 禁止逆序获取。释放顺序必须与已获取顺序相反。重入、回调、嵌套 helper 或连接局部门控 MUST NOT 形成隐式逆序或新增锁等级。
3. Phase 1 将 D4、D1、D2 共置于 `brain.sqlite`。`SqliteUnitOfWork` 严格限定为单数据库、单连接、单个 `BEGIN IMMEDIATE` 物理事务；禁止嵌套物理 SQLite 文件锁及多文件伪原子 UOW 包装器。
4. Phase 2+ 分离存储仍须遵循全局恢复/协调契约及相同逻辑锁序。跨域协调 MUST NOT 伪装成局部连接事务。
5. 持有者 MUST NOT 在持有 SQLite 写事务或域级临界区时等待远端协调器、网络响应或其他无界外部工作。超过适用有界预算的竞争必须在不产生部分可见性的前提下中止，并归类为可重试存储竞争（适用时包括 `STORAGE_BUSY_RETRYABLE`）。

D4→D5 仅表示全序的两个端点，不会取代 D1、D2、D3 的中间顺序约束。

## 4. 有界 busy-timeout 分级

每个连接配置 MUST 为以下不同类别显式定义有限、正数且可审查的等待预算；缺失、零、负数、非有限或无界预算 MUST 被拒绝，不得以隐式默认值替代：

| 类别 | 适用工作 | 相对预算 |
|---|---|---|
| 交互式读取 | 面向用户的读取及最终可见性检查 | 最短的有界等待 |
| 业务写入 | 短物理写事务与提交 | 有界；事务内不得等待协调器/网络 |
| 后台维护/恢复 | 检查点、清理、重放与协调 | 每次尝试的 `busy_timeout` 仍须有界；检查点/维护重试使用单独配置的有限正数 `max_checkpoint_maintenance_retry_duration`。离线/重启恢复就绪由 B5 管辖，不由此检查点预算管辖。 |

配置的 `busy_timeout` 是每次尝试的等待控制，与外层检查点/维护重试预算相互独立。`max_checkpoint_maintenance_retry_duration` MUST 显式配置为有限、正数且可解析的毫秒时长。其计时从后台检查点/维护重试操作开始时启动，并覆盖全部尝试及所有退避；缺失、零、负数、非有限、不可解析或无界值 MUST 被拒绝。这是局部检查点/维护上限，不是全局 B 编号预算。B3 专属派生索引追赶，由 Owner F 拥有并 adjudicate；MUST NOT 将 B3 用作 SQLite busy-timeout、WAL 检查点或恢复/重试时长的权威。

适用离线/重启恢复就绪时，收敛预算另由 B5 管辖：`max_recovery_convergence_duration`，从节点恢复流程开始时计时，并由 Owner A 负责系统级就绪协调；具体规范见[系统权威边界](../../../01-system-architecture/system-boundaries.md)及[存储物理一致性契约 §3.3](../../../10-storage-consistency/storage-physical-consistency-contract.md)。B5 不是单次检查点重试预算，检查点重试预算也不得替代或延长 B5。三个 `busy_timeout` 类别仍彼此独立；每个外层重试均保留原操作身份及安全绑定。超时 MUST NOT 被重新归类为成功。只有可安全幂等重试的暂态竞争结果才允许重试；永久、格式错误、未知或权威相关故障不是竞争重试。

全局锁序契约中既有的五秒竞争基线仍是参考基线，不授权超出更严格的每次尝试配置或有限的检查点/维护重试时长。本契约不虚构各类别的数值覆盖配置。

## 5. WAL 检查点成功与重试语义

对 `wal_checkpoint(TRUNCATE)`，只有在针对目标数据库及检查点操作验证以下全部条件时才算成功：

1. 返回的 `busy` 值严格等于 `0`。
2. `log_frames` 与 `checkpointed_frames` 均已知且相等。
3. 后置检查证明请求检查点边界不存在剩余待截断 WAL 帧。

busy 非零、帧数不相等、仍有剩余帧、结果字段缺失/无效、数据库模式未知或无法验证后置条件时，MUST NOT 报告成功。忙碌或部分完成属于暂态 `WalCheckpointBusy` 结果；未知或不可验证结果保持 UNKNOWN 并 fail closed。这些描述性结果名称不意味着注册新的错误码。

检查点竞争 MUST NOT 回滚或改变已提交业务事务的终态。检查点执行属于独立于业务事务提交/回滚的维护/恢复生命周期。检查点失败 MUST NOT 打开连接门控、释放 RestoreFenced 或使未经验证的快照可见。

重试 MUST 有界、幂等，并绑定同一检查点/数据库身份与恢复操作。每次重试都须重新验证当前门控与权威证明；MUST NOT 绕过已变化的 Fence、PermissionEpoch、Witness 或全局恢复状态。重试预算耗尽时，目标必须保持 RestoreFenced 或拒绝激活，并保留待恢复结果。禁止虚假持久性、虚假截断成功或静默激活恢复。

## 6. 负向与并发符合性矩阵

以下为架构验收向量，并非已执行测试。外部实现环境提供可复现证据前，每一行均为 **NOT RUN**。

| ID | 输入/故障 | 必需结果 | 证据状态 |
|---|---|---|---|
| CONN-01 | 新建、重建、重连或恢复后的连接 | 所有全局、D、I 与 Witness 条件重新验证前 DENY | NOT RUN |
| CONN-02 | 全局 DENY/UNKNOWN、释放证明缺失或 Witness 陈旧/过期 | DENY；禁止受保护读取、写入、发布、索引重建或投递 | NOT RUN |
| CONN-03 | D Fence 范围/代次或 I PermissionEpoch 不匹配 | 在最终可见性/提交边界 DENY；不得替代权威 | NOT RUN |
| LOCK-01 | 在更高等级域之后获取所需的低等级域 | 部分可见性发生前拒绝/中止；不得逆序获取锁 | NOT RUN |
| LOCK-02 | 尝试多文件 UOW，或持有 SQLite 写锁等待协调器 | 拒绝伪原子边界；写锁内不得远端等待 | NOT RUN |
| WAL-01 | `busy > 0`、帧数不等或仍有剩余 WAL 帧 | 暂态 `WalCheckpointBusy`；不得声称检查点成功 | NOT RUN |
| WAL-02 | 检查点结果缺失、格式错误或不可验证 | UNKNOWN / fail closed；不得释放门控或激活 | NOT RUN |
| WAL-03 | 有界重试预算耗尽 | 保持 RestoreFenced 或拒绝激活；保留待恢复状态 | NOT RUN |
| WAL-04 | 检查点尝试之间崩溃/重启，随后出现陈旧局部准入 | 重新验证全局 READY、D Fence、I PermissionEpoch 与 Witness；否则 DENY | NOT RUN |

## 7. Owner 责任与验收边界

- **Owner D：** ForgetOperation/Fence 唯一权威及代次签发者。
- **Owner E：** 事件接纳与事件侧事实；保持事件身份及幂等性。
- **Owner F：** 派生索引/检索投影新鲜度；不得覆盖 D 权威或绕过门控。
- **Owner G：** Context/Delivery/Applied 决策；连接准入不等于投递或 Applied 验收。
- **Owner I：** 授权、PermissionEpoch、独立 Witness 与防回滚策略。
- **Storage 执行角色：** 仅负责局部准入、持久化与检查点结果；不新增 Owner，也不拥有领域权威。

以上规范条款仅定义架构，不声称实现、崩溃注入、并发、运行时符合性、CI 验收或 Owner 批准。所有矩阵行在独立取证并经适用 Owner 流程接受前均保持 **NOT RUN**。

## 8. 参考资料

- [全局五阶段 RestoreFenced 与 Witness 契约](../../../10-storage-consistency/unified-forget-restore-fenced-witness-contract.md)
- [五域物理一致性与锁序](../../../10-storage-consistency/five-domain-physical-consistency-and-lock-order.md)
- [存储物理一致性契约](../../../10-storage-consistency/storage-physical-consistency-contract.md)
- [系统权威边界](../../../01-system-architecture/system-boundaries.md)
