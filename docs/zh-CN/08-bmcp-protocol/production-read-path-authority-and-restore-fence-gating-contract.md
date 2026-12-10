---
document_metadata:
  domain: protocol
  role: normative-standard
  steward: "Architecture Governance (draft; no Owner approval asserted)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Issue #3223: pure-architecture correction for the BMCP production read path"
        - "Issue #3129: historical origin and freeze-boundary record"
        - "Issue #3101: PermissionEpoch revocation stream"
        - "Issue #3114: concurrent Forget/Read/Replay admission"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Architecture contract only. No implementation, runtime conformance, or production behavior is claimed."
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
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "08-bmcp-protocol/production-read-path-authority-and-restore-fence-gating-contract.md"
    en: "docs/en/08-bmcp-protocol/production-read-path-authority-and-restore-fence-gating-contract.md"
    zh-CN: null
---

- Source: [规范源文档](../../../08-bmcp-protocol/production-read-path-authority-and-restore-fence-gating-contract.md)
- Source revision: 8dc494d53cd73bdf4ca9cdc8fbca52878db90fb2

# 生产读取路径权威与恢复围栏门控契约

- 契约版本：**1.0.1（草案）**
- 状态：**草案 / 未验证 / 纯架构契约**
- 范围：Issue #3223；受保护的 BMCP Canonical Memory 读取链路 H → I → D，随后执行存储准入及 F 运行时读取。
- 权威边界：仅定义规范性架构与验收标准，不声称已实现或已通过运行时验证。

## 1. 目的与边界

在本契约中，H、I、D 和 F 分别是 Owner H、Owner I、Owner D 和 Owner F 的简称，且本契约中的所有责任归属均指向这些 Owner。

受保护读取必须满足第 2 节定义的准入顺序，随后才能进行存储准入。只有这些权威检查通过且存储准入成功后，F 才能以运行时/检索执行层的身份执行读取；F 不是权威准入门。本文消费 H（BMCP 传输身份认证与绑定）、I（PermissionEpoch 及授权/全局 Forget Completion 策略）和 D（规范 ForgetFence 与规范提交状态）的权威，并依据各自契约消费恢复状态权威。F 仅提供运行时/检索执行能力，绝不得签发、拥有或裁决围栏、提交或恢复状态。本文不得重定义这些权威的状态机或签发规则。恢复阶段及全局锁顺序由 `10-storage-consistency/storage-physical-consistency-contract.md` 定义；该文档是子系统契约，而不是 Owner。D 拥有规范 ForgetFence 和提交状态及其派生存储投影；I 拥有授权及全局 Forget Completion 策略。

本阶段仅冻结文档架构。实现债务在另行授权、实现并验证前始终开放。Context 投递及应用决策仍由 G 负责，不属于本 Canonical Memory 读取契约。

## 2. H → I → D 准入

- **H — 身份绑定：**可信传输认证将主体、租户、主体类别、规范化 scopes、capabilities、PermissionEpoch 和原始类型化授权证据绑定到同一请求。H 提供 BMCP 传输身份认证与绑定，不拥有 ForgetFence 或 PermissionEpoch。客户端提供或重建的证据、字段缺失及身份/证据不匹配，必须在访问存储前拒绝。
- **I — PermissionEpoch 当前性：**针对已认证的 policy-domain/issuer 分区，消费 I 的权威持久化高水位及连续性证明。PermissionEpoch 的签发、撤销、分区、签发者语义、授权及全局 Forget Completion 策略仅归 I 所有。PermissionEpoch 检查必须先于任何 ForgetFence 评估。
- **D — 规范状态权威：**H 和 I 成功后，获取由 D 唯一拥有的当前 ForgetFence 证据，并将规范 ForgetOperation 身份/状态、受影响的规范目标引用、围栏代际/游标、规范抑制证明、规范提交状态、操作、主体、租户、scopes 和纪元作为同一绑定证据集验证。D 独占规范 ForgetFence 权威及规范提交状态。权威恢复投影还必须依据 D 与 I 各自的契约消费。只能声明真实操作（`MemoryListChanges`、`MemoryReadVersion` 或 `MemoryReadAggregate`）；所有受保护读取操作均映射为 D 所拥有的 read fence。
- **存储准入与 F 执行：**存储准入必须在上述 H、I 和 D 权威检查成功完成后进行。任何直接路径或 replay 路径均不得绕过上述检查。F 是 Memory Runtime Architect 的运行时/检索/索引/缓存执行边界。F 消费已经通过的权威证据并执行获准读取；F 绝不得充当准入权威、拥有或签发 ForgetFence 状态，或裁决提交及恢复状态。

受保护读取按 H 身份绑定 → I PermissionEpoch 当前性 → D ForgetFence → D 规范提交状态 → D 与 I 共同依据各自契约提供的权威恢复投影 → 存储准入的顺序执行短时共享准入检查。每次检查绑定已认证分区及当前代际，并在耗时暂存或外部 I/O 前释放准入原语。发布时及后续每个流式分块前，均须重新验证同一预期元组；若元组变化，则必须在发布下一字节前中止。只有这些权威检查和存储准入全部成功后，F 才能执行读取。该顺序仅约束读侧；各权威仍独立拥有自身状态转换。读取不得逆序获取、持有后续租约时重新获取前序权威，或通过嵌套调用、回调、重试引入锁序反转。共享准入不是排他的存储写锁。

## 3. 快照、暂存与发布——修正后的两步契约

**步骤 1 — 一致性读取快照与私有暂存。**每次受保护读取使用只读一致性快照，并绑定不可变的 `SnapshotId`、恢复状态投影、PermissionEpoch、FenceGeneration 和 Canonical Commit。同一结果所需的全部读取必须使用同一快照。候选页或负载先在私有内存中组装，随后关闭快照并释放共享准入，再执行耗时传输、分块校验或其他暂存工作。暂存内容始终私有且不可见；最终准入成功前不得对外暴露任何字节、游标、来源、信任信息或部分元数据。普通读取者必须保持并发可读。不得仅为防止并发写入而将读路径升级为排他/写事务。

**步骤 2 — 短时发布栅栏，而非流式锁。**耗时传输、分块接收、解码、哈希、校验和响应构建必须在私有暂存区内完成，不得持有准入锁或处于提交事务中。暂存分块不可变且不可见。对于受保护读取，最终步骤是将绑定的 (`SnapshotId, 恢复状态投影, PermissionEpoch, FenceGeneration, Canonical Commit`) 与权威当前值进行短时读侧复核；该步骤必须保持只读，不得开启存储写事务或修改元数据。对于确实改变持久状态的操作，只有暂存成功后，才可执行短时、有界的版本/元数据原子切换，比较预期元组、确认必需参与方已准备，并记录唯一持久化提交决策。该写侧决策不适用于读取。无论哪种情况，所有锁和事务都必须在网络或传输 I/O 前关闭。不得在流传输、协调等待或其他外部 I/O 期间持有准入锁、排他锁或存储事务。

对于分块读取交付，每个后续分块前执行短时共享围栏检查，释放准入原语后才发送该分块。若状态转换先于边界获胜，则阻止该分块；已交付字节无法撤回。不得在持锁期间执行逐块网络传输或校验。

**冲突与重试语义。**对于改变持久状态的操作，稳定的事务/幂等键与负载摘要共同标识暂存操作。相同键和摘要的重复请求返回原提交结果；相同键搭配不同摘要属于冲突。这些返回原提交结果的幂等规则不适用于读取。读取 replay 必须视为一次新的受保护读取：必须依据当前权威重新执行完整的第 2 节准入顺序，绑定新的预期元组，并在发布前及后续每个流式分块前重新验证该元组。若预期版本、纪元、围栏代际、恢复投影或参与方集合已变化，则拒绝旧尝试、丢弃尚未发布的暂存内容，并要求基于新的权威快照重新尝试。权威未知、超时、租约丢失或状态不确定时必须 fail-closed。重试不得复用陈旧证据，也不得静默覆盖并发提交。

## 4. 恢复投影与读取原子性

`10-storage-consistency` 模块定义恢复阶段及转换规则；它是子系统路径，而不是 Owner。Storage/Consistency 子系统保留物理存储持久性、备份/恢复、恢复执行、复制及物理执行权威。D 拥有规范提交/ForgetFence 状态及其派生、可重建的存储投影；I 拥有授权及全局 Forget Completion 策略。BMCP 只消费只读投影：仅当权威状态已完整激活且具备所需见证和参与方收据时，才允许受保护读取；其他情况均投影为 `RESTORE_FENCED` 或 `UNKNOWN` 并拒绝。仅恢复本地资源或使用缓存状态，均不能清除跨权威恢复围栏。

原子性仅适用于尚未发布的暂存内容及每个获准响应单元，不适用于外部观察到的整个流。证据陈旧或不匹配、ForgetFence 活跃/未知、恢复状态非激活或无法证明、权威不可用、scope 失败或快照不一致，都必须丢弃全部尚未发布的暂存内容并拒绝受影响的响应单元。如果较早分块已经交付后才有新的围栏转换获胜，则必须阻止后续分块；已经交付的字节无法撤回。拒绝时不得泄漏尚未发布的内容、候选标识、游标、来源、信任/污染信息或部分页面。只读快照及共享准入允许并发读取；写入和围栏转换由各自权威串行化，不得通过把读取者改成写入者来实现。

## 5. 失败、审计与时限

内部决策必须区分纪元陈旧/过期、纪元权威不可用、ForgetFence 阻断/未知、恢复围栏/未知、证据缺失/不匹配、Canonical Commit 陈旧、快照冲突、准入租约失败及审计失败。对外响应必须通用，不得泄漏资源是否存在、受保护元数据、游标位置、凭据、令牌、Cookie 或原始证据。

每次拒绝及租约生命周期转换都必须生成有序、防篡改的审计证据，且不含秘密或内容。共享准入获取/维持失败、最终发布栅栏验证失败或必要审计失败时，必须中止发布并丢弃暂存输出。消费侧纪元同步必须有界：单次尝试不超过 100 ms，最多三次，总计不超过 250 ms；某分区连续失败五次后，其本地断路器开启 30 秒。准入/转换等待必须有界；超时必须 fail-closed，不得回退到缓存或无限重试。

## 6. 冻结的实现债务与验收

本文不代表任何实现已完成。另行授权的实现必须证明：(1) 认证证据绑定及纪元优先顺序；(2) 读取路径无绕过；(3) 并发只读快照；(4) 私有分块暂存且 I/O 期间不持锁；(5) 单一短时幂等发布栅栏及陈旧版本拒绝；(6) 正确的重试/冲突语义；(7) 恢复与 ForgetFence 竞态；(8) 尚未发布的暂存内容及获准响应单元的原子性，以及非披露错误；(9) 租约清理、无死锁及防篡改审计。

本契约不修改任何可执行实现，也不规定物理存储引擎细节或源码行号。双语镜像必须保持相同的规范要求与元数据。
