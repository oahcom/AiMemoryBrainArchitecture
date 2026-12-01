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
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-603/manifest.yaml"
        - "14-ai-development/work-items/AID-2026-603/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Candidate evidence-package shape only; no package has been produced, reviewed or accepted against it."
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
    canonical_scope: "Evidence-package shape for the eight EVIDENCE_REQUIRED Storage/Consistency checkpoints"
    canonical_scope_id: "consistency-recovery/storage-consistency-evidence-packages"
    canonical_scope_keywords:
      - storage-evidence
      - crash-consistency
      - anti-rollback
      - checkpoint-closure
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "10-storage-consistency/storage-consistency-evidence-packages.md"
    en: "docs/en/10-storage-consistency/storage-consistency-evidence-packages.md"
    zh-CN: null
---

# Storage 一致性证据包——候选规范

- Work Item：AID-2026-603（PROVISIONAL）
- 版本：0.1.0-draft
- 日期：2026-12-01
- 状态：**Draft / Candidate / Informative**
- 规范源：[10-storage-consistency/storage-consistency-evidence-packages.md](../../../10-storage-consistency/storage-consistency-evidence-packages.md)
- 镜像：[EN](../../en/10-storage-consistency/storage-consistency-evidence-packages.md) · [ZH-CN](storage-consistency-evidence-packages.md)
- 配套契约：`10-storage-consistency/storage-physical-consistency-contract.md`
- 权威说明：本文只提出证据包的**形态**。它不是证据，不是接受，也不主张任何检查点已经通过。

## 1. 本文的必要性

配套契约把八项检查点归类为 `EVIDENCE_REQUIRED`（SC-04、SC-05、SC-06、SC-10、SC-12、SC-13、SC-17、SC-18），并用一段话要求关闭包"钉住确切的代码/配置/后端与测试环境""提供可复现的崩溃切点""记录 D/E/F/G/I 与 Storage 的接受"。那一段是要求，不是规范：它没有说明切点在哪里、需要哪些工件、观测结果应当长什么样。缺少这些，两位审查者可以对"是否存在一个证据包"给出不同结论，实现方也无法在动手之前判断某个测试是否足够。

本文固定这一形态，使证据包可以因为"缺少某个具名工件"而被拒绝，而不是因为"不满足某条未写下的期待"。本文不规定 Storage 如何实现。

## 2. 适用于所有检查点的包规则

1. 证据包是一个不可变提交加一个目录：提交以完整 SHA 钉住，目录以路径钉住。其后的提交不回溯改变已记录的证据包。
2. 每个工件都由包内逐字记录的具名命令生成，并记录执行时的工具与后端版本。没有命令的数字不构成证据。
3. 保留原始工件，不做摘要替代：后端日志或 WAL 文件、`sqlite3` 查询输出、退出码、进程与 KILL 记录。
4. 证据包必须声明环境：操作系统、文件系统、后端构建、持久性配置（例如 `PRAGMA synchronous`），以及存储是本地、虚拟化还是网络。
5. 每份证据包由它打算关闭的检查点行引用。未被引用的证据包不关闭任何检查点。
6. 复现出不利结果的证据包仍是有效报告。它不关闭检查点，且不得被删除。
7. 记录为缺失（`NOT_RECORDED`）永远不等于通过。工件无法取得时，证据包须如实说明，检查点保持 `FAIL`。

## 3. 各检查点证据包

### EP-04——日志成帧、先日志后数据与持久化屏障（关闭 SC-04）

- **切点。** (a) 写集合已验证、提交记录尚未写入；(b) 提交记录已写入、持久化屏障尚未返回；(c) 屏障已返回、成功回执尚未构造。
- **流程。** 针对每个切点执行一次代表性 Owner 写入；在切点处杀死进程且不做栈展开；在新进程中重新打开数据库；通过普通读取路径读取受影响记录。
- **必需工件。** 恢复前捕获的段文件或 WAL 文件；包含信号与 PID 的进程终止记录；恢复后的读取结果；恢复后的回执表内容；后端与持久性配置的版本字符串。
- **通过条件。** (a)(b)：不存在回执，且没有任何部分写入的记录可读；(c)：回执存在且记录可读。三种情况下重新打开的数据库都必须通过完整性检查。
- **不计入。** 使用 mock 或 stub 刷盘的单元测试；WAL 文件名；从源码读到的配置值；"SQLite 默认就是持久的"这类断言。

### EP-05——检查点身份、原子性与连续重放（关闭 SC-05）

- **切点。** 检查点写入过程中；检查点写完但其日志位置尚未持久化；两个连续日志段之间。
- **流程。** 以已知内容创建检查点；按上述方式中断；重新打开；把恢复状态与依据日志前缀独立计算出的预期状态比对；随后刻意删除或截断中间一个段。
- **必需工件。** 检查点文件及其记录位置；前后两次的段清单；恢复状态转储；截断场景的恢复诊断；退出码。
- **通过条件。** 恢复状态等于连续有效前缀所蕴含的状态；截断场景停止可见性并报告需要修复，而不是静默跳过缺口。
- **不计入。** 从未被中断的日志重放；只完成重开而未与独立计算的预期状态比对的运行。

### EP-06——部分记录、撕裂提交与崩溃安全的恢复激活（关闭 SC-06）

- **切点。** 记录写入中途；提交标记写入中途；恢复暂存过程中；暂存与激活之间。
- **流程。** 在具名偏移处注入截断与字节损坏；重新打开；尝试读取受影响记录；另外在暂存与激活之间中断一次恢复，随后提供服务。
- **必需工件。** 损坏后的数据库文件本体；被修改的确切字节偏移；读取结果与错误类别；恢复场景下暂存镜像与在线镜像的校验和；重启后的服务决策。
- **通过条件。** 不确定状态被扣留并上报为未知；损坏绝不转化为空库、静默回滚或假定提交；激活前的失败使原在线镜像逐字节不变。
- **不计入。** 损坏未使用的表；在记录已被读为有效之后才运行完整性检查。

### EP-10——读己之写与副本服务门控（关闭 SC-10）

- **切点。** 无：本检查点考察可观测读取的顺序，而不是崩溃。受控变量是副本已应用位置。
- **流程。** 在权威路径提交；从提交会话读取；从落后于提交位置的副本读取；再让副本推进到提交位置后读取一次。
- **必需工件。** 带位置的提交回执；每次读取的结果与所用连接标识；每次读取时副本的已应用位置；副本延迟测量。
- **通过条件。** 提交会话能看到自己的写入；落后副本要么拒绝权威读取，要么标记为陈旧；副本追平后返回已提交版本，且不返回更旧版本。
- **不计入。** 仅在同一连接上读取；副本始终已追平的测试；把缓存命中当作副本读取。

### EP-12——投影缺失、陈旧、损坏或覆盖不足时失败关闭（关闭 SC-12）

- **切点。** 无：受控变量是四种刻意构造的错误投影状态。
- **流程。** 分别构造：投影缺失；投影比 D 签发游标落后一个 generation；投影行损坏；投影 scope 窄于目标血缘——然后对受影响记录执行读取与发布。
- **必需工件。** 作为参照的 D 签发 generation/游标；注入前后投影行的内容；四种情况下各自的读取结果与错误类别；四种情况下各自的发布决策。
- **通过条件。** 四种情况均拒绝服务或发布，且拒绝原因指明投影状态；没有任何情况退化为按本地行序或仅凭 namespace 相等判断。
- **不计入。** 删除投影后观察到空结果；记录已因无关原因被遗忘的场景。

### EP-13——恢复在暴露前校验 D Fence 与 I PermissionEpoch（关闭 SC-13）

- **切点。** 恢复已激活但权威门控尚未执行；门控已执行但尚未提供服务。
- **流程。** 取一份位于某次 Fence 与 PermissionEpoch 变更之前的备份；恢复它；在允许任何读取之前执行门控；尝试读取被 Fence 抑制的记录。
- **必需工件。** 备份来源及其 Fence/PermissionEpoch 位置；恢复时读到的权威值；门控决策；读取结果；若 profile 声明了独立防回滚锚，则提供该锚的值。
- **通过条件。** Fence 之前的镜像不会复活该记录；门控比对在工件中可见；锚缺失或回退时阻止服务，而不是假定其当前有效。
- **不计入。** 备份取于 Fence 之后的恢复；读取已返回数据之后才执行的门控。

### EP-17——跨资源的参与者终态与确定性重放（关闭 SC-17）

- **切点。** 参与者 prepare 与其终态记录之间；终态决策与参与者确认之间。
- **流程。** 跨两个资源执行一次协调操作；在每个切点中断；以相同 GID 与摘要重放该参与者；再用变更后的摘要重放一次。
- **必需工件。** 每个参与者的 prepare 与终态记录；协调者决策记录；相同摘要与变更摘要的重放结果；各阶段受影响写入的可见性状态。
- **通过条件。** 相同重放返回原始终态结果且不产生第二次写入；变更摘要产生冲突；在所有必需参与者进入终态之前，已准备写入保持隐藏。
- **不计入。** 把单资源执行称为协调操作；创建新 GID 的重放。

### EP-18——在可重复负载下测量已声明的 RPO/RTO（关闭 SC-18）

- **切点。** 无：本检查点考察负载下的恢复目标测量。
- **流程。** 运行带提交速率记录的负载；在记录点取备份；销毁主库；恢复；测量数据丢失窗口与恢复服务耗时；该序列至少重复两次。
- **必需工件。** 负载定义与提交速率记录；备份与恢复计时；实测丢失提交数与窗口；从故障到首次权威服务的时间；每次重复各自的数值，而不只是平均值。
- **通过条件。** 每次重复实测的丢失与恢复时间都落在 profile 声明的 RPO 与 RTO 之内，且测量方法可由已记录命令复现。
- **不计入。** 仅运行一次；推算而非实测的窗口；依据备份计划而非丢失提交数声明的 RPO。

## 4. 证据包不能做到的事

证据包不改变检查点分类，不授权生产行为，也不构成 D、E、F、G、I 或 Storage 的接受。接受是另一项独立记录，须指明接受的 Owner 与确切提交。即使某份证据包满足了上述全部通过条件，它仍然只是接受候选。

## 5. 明确不主张

本文不主张任何证据包已存在，不主张任何检查点现在可以通过，不主张后端已选定，也不主张配套契约的候选文本已被接受。它只定义一种"可被拒绝性"明确的工件形态，仅此而已。
