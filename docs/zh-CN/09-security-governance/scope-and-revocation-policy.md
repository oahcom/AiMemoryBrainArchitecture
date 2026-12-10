---
document_metadata:
  steward: "Architecture Governance"
  domain: security-governance
  role: design-specification
  lifecycle:
    approval:
      decision_status: Approved
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "34328ae98d22852600ba7da92ef324754779433a529b7e2c0113c71a5ad2c1b0"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Canonical source blob 71df6aaf21bb1767cd9fe5c947581b871325e023 on session-i-security-governance-2026-11-16"
        - "AID-2026-109 bilingual source mirror; translation parity not implied"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: null
      last_verification_note: "The Chinese mirror contains a complete section-by-section semantic translation of the English source; the English source is retained below for parity review."
    usage_status: Active
    modification_status: Pending-Reapproval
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
    canonical_scope: "security-governance/scope-revocation bilingual mirror"
    canonical_scope_id: "security-governance/scope-revocation"
    canonical_scope_keywords:
      - security-governance
      - bilingual-mirror
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/scope-and-revocation-policy.md"
---
# Scope 与撤销政策

- Owner：Session I
- 源规范：[规范性原文](../../../09-security-governance/scope-and-revocation-policy.md)
- 源版本：f0a2b29d2ca3591f889f1671d2a15a141116d707
- 状态：**DECIDED — Phase 1 Scope、撤销、Epoch 与授权语义；端到端强制执行符合性仍为 TO_VALIDATE**。
- ActorRef / ScopeRef 强类型及引用语义以已合入的 `crates/memory-domain`、`crates/memory-authorization` 实现为权威基准。
- Epoch 必须单调递增；授权判定只能使用当前有效 Epoch。RevocationPending、Revoked、Expired、Unknown 均不得授权受保护操作。
- **DECIDED（Phase 1）：** 已注册密钥/算法版本校验，以及可撤销、有明确边界的旧密钥重叠/宽限与撤销处理均为必需门禁。
- 外部身份联邦、跨域信任、自动密钥轮换编排及高扇出传播协议为 **CANDIDATE（Phase 2）**，不阻塞 Phase 1。
- Related：INT-P0-02、INT-P1-03、INT-X-03、INT-X-04。

## 1. Scope 是领域边界，不是授权

B 将 ScopeRef 定义为强类型领域引用；I 定义 Scope 如何参与授权。必须评估以下四个彼此独立的维度：

1. 已认证的 Principal / ActorRef；
2. 资源所有权 Scope；
3. 资源适用性 Scope；
4. 针对具体操作的 Permission 与义务。

任一维度匹配都不能替代其他维度。不得根据显示名称、Agent 家族、项目标签、环境名称或推断的父子关系扩大访问范围。

## 2. Scope 解析

ScopeRef 必须解析为权威、带版本的注册表条目，包含：
- 不透明 Scope ID 与已注册类型；
- 所有者/租户边界；
- 可选父引用及明确的关系类型；
- 状态（active、suspended、retired）；
- 绑定的 Issuer/来源；
- 生效区间与注册表版本；
- 分类及适用策略配置。

安全绑定元组为 tenant/user/project/Agent/Agent-instance/task/session/environment。每类操作声明其必需子集。该元组作为经过认证且已解析的上下文传递，不得信任请求文本中的声明。

### 2.1 所有权与适用性

除非 B 明确定义复合所有者，普通受保护资产只有一个所有权 Scope。适用性 Scope 可以是零个或多个强类型上下文。适用性只缩小语义用途范围，不会使内容自动可读。共享授权可以允许接收方访问资源，但不会改变资源所有者。

跨 Scope 关系遍历必须分别授权：
- 边/关系本身；
- 每个端点对象；
- 每个展开的 Evidence/Provenance 引用；
- 返回的任何派生聚合或摘要。

调用方不得通过图计数、排名影响、错误详情或时间侧信道推断其无权访问的端点。F 必须在候选发出前完成过滤；事后过滤不充分。

### 2.2 部分 Scope 披露与投影

本小节折叠并取代 `partial-scope-projection-addendum.md`，确立 `scope-and-revocation-policy.md` 为部分 Scope 可见性、反探测、集合脱敏与输出前围栏校验的唯一权威规范源（SSOT）。本节直接消费 `02-domain-model` 中 `#3117` 定义的 8-`ScopeKind` DAG、最小继承规则及领域端口边界，不复写领域拓扑公理。

#### 2.2.1 披露基线、Option B 收敛方向与 #1191 元数据保留

当调用方仅对记忆条目或复合视图所引用 Scope 的严格子集拥有授权时，投影必须将可见字段与溯源引用严格限定在调用方授权的有效 Scope 集合内。

- **唯一选定收敛方向（Owner-selected Option B）**：Owner 选定的 Option B（收敛路径 (3)）是部分 Scope 投影的唯一规范方向；未选方案路径 (1) 与路径 (2) 均不得采用。
- **独立投影身份、重算摘要与选择器边界**：每个部分 Scope 投影必须拥有独立投影身份与重算投影摘要，绝不将规范 `MemoryVersion` 身份或规范摘要暴露为投影元数据，且调用方传入的 Scope 集合仅作为投影选择器，永不构成授权。
- **`claim_revision_refs` 与未落盘告警保留（`#1191`）**：执行部分 Scope 投影时，必须保留授权投影内可见声明的 `claim_revision_refs`，并在发生 Scope 截断时附加未落盘（临时）投影告警元数据。实现严禁伪造已持久化的 Scope 声明，或静默剥离可见条目的修订谱系。
- **禁止回退父级 Scope**：若 8-`ScopeKind` DAG 中任意必需 Scope 节点或端口绑定在投影求值期间解析失败，请求必须以 `SCOPE_DENIED` 显式安全失败（Fail-Closed），严禁回退至更宽泛的父级 Scope。

#### 2.2.2 单条三阶段校验与 `NOT_FOUND_OR_DENIED` 全层同构

所有按标识符定位的单条操作（读、写/更新、删及存在性检查 Exists/Head）必须严格按以下三阶段顺序执行：

1. **阶段 1 — 基础语法与认证**：校验请求结构并认证调用方主体身份。
2. **阶段 2 — 四态可见性门禁**：联合判定目标条目是否处于以下四种状态之一：（a）物理不存在、（b）落在调用方有效 Scope 投影之外、（c）对调用方已撤销、或（d）被有效 `ForgetFence` 遮蔽。命中任一状态必须立即终止，并统一归约为 `NOT_FOUND_OR_DENIED`。
3. **阶段 3 — 实体级校验**：仅在通过阶段 2 后，才允许校验实体级 `ETag` 前置条件、乐观锁并发版本或业务状态流转。

- **全层同构**：上述四种阶段 2 结果对外返回的协议状态码、`NOT_FOUND_OR_DENIED` 错误码、响应头集合与响应体结构必须严格同构。响应严禁泄露内部拒绝子类、目标所属 Scope 标识或存在性提示。
- **拒绝路径审计隔离（与 `#3117` 一致）**：记录 `NOT_FOUND_OR_DENIED` 拒绝事件时若内部审计日志写入失败，系统必须仅递增失败计数并触发内部告警；严禁将对外响应改返为 `AUDIT_UNAVAILABLE`。
- **Phase 1 时序侧信道边界**：恒定时间填充与时序侧信道防护显式排除在 Phase 1 范围之外。但阶段 2 拒绝分支仍严禁触发额外的深层实体读取、缓存填充或状态变更副作用。

#### 2.2.3 混合集合先投影后聚合与不透明游标

所有跨 Scope 或部分 Scope 集合查询（List、Search、Scan）必须强制执行“先投影后聚合”（Projection-Before-Aggregation）：先完成可见性过滤，再执行排序、计数、统计、分页或游标构造。

- **计数与后置投影统计**：
  - `count` 必须严格等于当前返回页中的可见条目数。响应严禁暴露 `raw_total`、`filtered_out_count` 或任何反映隐藏条目基数的字段。
  - 若包含 `total`，其值必须严格等于当前 `SecuritySnapshot` 下的投影后可见总数；否则必须省略 `total`。
  - 集合 `ETag`、`facet` 分桶及 `min`/`max` 统计值必须严格在投影过滤之后计算。因隐藏条目导致的零计数 `facet` 桶必须裁剪，严禁以 `count: 0` 形式返回。
  - 任何无法严格在投影可见子集上独立求值的聚合查询，必须整单以 `SCOPE_DENIED` 安全失败。
- **机密性与完整性保护游标**：
  - 分页游标必须采用 AEAD 认证加密令牌或服务端不透明句柄，同时提供机密性与完整性保护。客户端严禁通过解码获知物理偏移量、内部纪元、跳过条目数或越权标识符。
  - 每个游标必须绑定不可变五元组 `(principal_ref, effective_scope_digest, revocation_epoch, forget_fence_epoch, query_fingerprint)`。
  - **主体级撤销失效**：`revocation_epoch` 触发的游标失效判定必须且仅能基于主体级 `effective_scope_digest` 缩减（或主体级撤销纪元推进），严禁依据某条隐藏数据项是否被撤销来触发游标失效。
  - **统一游标错误码**：游标篡改、完整性校验失败、TTL 过期、跨主体重放及主体级撤销失效，对外必须统一返回单一错误码 `CURSOR_INVALID_OR_EXPIRED`。
- **有界扫描预算与空页脱敏**：
  - 单次分页请求受固定有界扫描预算约束。当扫描预算在凑满请求页大小前耗尽时，系统严禁伪造 `has_more: false`，必须返回目前已收集的可见条目（可为空数组 `items: []`）、`has_more: true` 及加密的 `next_cursor`。
  - 仅当底层扫描视图确已遍历至末尾时，才允许返回 `has_more: false`。因有界扫描导致的客户端往返次数上界声明为 Phase 1 已知残余边界。

#### 2.2.4 复用 `PermissionEpoch` / `ForgetFence`、输出前复检栅栏、主权切分与负向验收向量

部分 Scope 投影通过请求级不可变快照 `SecuritySnapshot = (effective_scope_digest, revocation_epoch, forget_fence_epoch, snapshot_ttl)`，直接复用本规范 §4 与 §8–§12 定义的 `PermissionEpoch` 与 `ForgetFence` 机制：

- **单调收紧**：在 `SecuritySnapshot` 生命周期内，权限与围栏仅允许单调收紧，严禁放宽。
- **输出前复检栅栏**：在响应序列化输出前的最后时刻，系统必须复检 `forget_fence_epoch` 未越过已选定结果集且 `SecuritySnapshot` 仍满足单调收紧。若发生击穿，单条操作必须归约为 `NOT_FOUND_OR_DENIED`，集合操作必须中止并返回 `STALE_FENCE`。
- **确定性 Fail-Closed 错误码绑定**：

| 触发条件 | 确定性错误码 | 强制安全失败行为 |
| :--- | :--- | :--- |
| 单条四态门禁命中或单条输出前围栏击穿 | `NOT_FOUND_OR_DENIED` | 全层同构返回；拒绝路径审计失败仅告警不改错 |
| Scope 解析/继承失败或不可部分投影聚合 | `SCOPE_DENIED` | 整单拒决；严禁回退至父级或更宽泛 Scope |
| 快照 TTL 过期或集合输出前围栏/纪元击穿 | `STALE_FENCE` | 中止响应并要求重建快照；严禁复用陈旧缓存放行 |
| `revocation_epoch` 或 `forget_fence_epoch` 水位源不可达 | `WATERMARK_UNAVAILABLE` | 阻断读/写/分页路径；严禁假设未撤销或无围栏 |
| 游标篡改、过期、跨主体重放或主体级撤销失效 | `CURSOR_INVALID_OR_EXPIRED` | 拒绝续传并销毁游标；严禁回退全量扫描 |

- **跨层主权切分（`02` / `09` / `08`）**：

| 主权方 | 唯一权威职责（Must Own） | 明确边界禁区（Must Not Own） |
| :--- | :--- | :--- |
| Owner B：`02-domain-model`（`#3117`） | 8-`ScopeKind` 枚举、DAG 偏序公理、最小继承规则及领域端口边界 | 不得定义反探测归约、游标加密、围栏栅栏或外部错误码 |
| Owner I：`09-security-governance`（`#3123`） | 有效投影求值、单条四态门禁、后置投影聚合、AEAD/不透明游标、输出前栅栏及 `SCREAMING_SNAKE_CASE` 错误码绑定 | 严禁内联复写 02 DAG 公理；严禁定义 08 线协议帧格式、HTTP/JSON-RPC 状态码或 Rust 实现细节 |
| Owner H：`08-bmcp-protocol` | 线协议帧封装、09 错误码向传输状态码的 1-to-1 映射、不透明游标传输及入口幂等边界 | 严禁拆分 `NOT_FOUND_OR_DENIED` 或 `CURSOR_INVALID_OR_EXPIRED`；严禁泄露内部审计原因或绕过 09 投影 |

- **负向验收向量**：
  1. **NAV-01（单条 ETag/写/删/审计失败探测）**：携带不匹配 `If-Match` ETag 或在内部审计写入故障期间访问越权、已撤销或 `ForgetFence` 遮蔽 ID 时，必须返回与物理不存在 ID 状态码、响应头、响应体完全同构的 `NOT_FOUND_OR_DENIED`（严禁返回 `PRECONDITION_FAILED`、`CONFLICT` 或 `AUDIT_UNAVAILABLE`）。
  2. **NAV-02（混合集合基数与分桶泄露）**：跨 Scope 集合查询严禁返回 `raw_total`、`filtered_out_count` 或针对隐藏条目的 `count: 0` 分桶；任何不可部分投影的全局聚合必须整单返回 `SCOPE_DENIED`。
  3. **NAV-03（游标解码、重放与隐藏项撤销探测）**：解码不透明游标不得暴露任何偏移量、纪元或 ID；游标篡改、TTL 过期、跨主体重放或主体级 `effective_scope_digest` 缩减必须统一返回 `CURSOR_INVALID_OR_EXPIRED`，而撤销无关隐藏条目不得改变游标有效性。
  4. **NAV-04（并发围栏前移与水位源故障）**：扫描与序列化之间发生 `forget_fence_epoch` 前移时必须触发输出前复检栅栏（单条返 `NOT_FOUND_OR_DENIED`，集合返 `STALE_FENCE`）；`revocation_epoch` 或 `forget_fence_epoch` 水位源不可达时必须以 `WATERMARK_UNAVAILABLE` 安全失败。

## 3. 重新授权矩阵

| 阶段 | 必需的重新授权 | 撤销效果 |
|---|---|---|
| Ingress | Producer、`event.ingest`、来源 Scope、保留类别 | 拒绝新 Ingress；重新检查已排队工作 |
| Compile 启动/每次解引用 | Actor、来源/内容、用途、当前 Scope | 取消或隔离工作；不再派生 |
| 派生对象创建/发布 | 在提交/发布点检查当前权限与 Forget Fence | 拒绝陈旧任务输出；可见前登记依赖 |
| 规范提交/生命周期 | Actor、操作、所有者 Scope、预期版本、当前 Epoch/Fence | 若线性化点处状态陈旧则拒绝提交 |
| 检索候选生成 | 在候选/计数/融合前检查 Scope 与操作 | 候选绝不发给调用方 |
| 检索最终化 | 重新检查每个候选和 Evidence 引用 | 若与撤销竞态则丢弃或 Fail-closed |
| 缓存读/写 | Principal、Scopes、环境、Permission Epoch、Forget Epoch 与版本 | 失效/绕过缓存；不得命中陈旧受保护结果 |
| Evidence/Provenance 解引用 | 独立的资源级授权 | 即使父 Memory 可见也必须拒绝 |
| Context 规划/编辑/协调 | 条目的精确 MemoryVersion、Scope、权限、生命周期、Forget | Tombstone/阻断无效条目 |
| Context 快照/增量交付 | 接收方、Session/环境、目标版本、当前 Epoch | 取消/隔离待交付内容 |
| Adapter 应用/重连 | 最新策略/Fence、能力 Epoch 与快照版本 | 使用前必须清除/隔离陈旧受管区域 |
| 最终推理请求 | 提交前立即重新授权精确受管区域 | 阻断请求或省略/隔离 Memory 区域；绝不静默提交陈旧内容 |
| 导出/备份/恢复 | 目的地及保留/Forget 策略 | 在抑制 Fence 下拒绝复制或恢复 |

## 4. 撤销语义

撤销是权威策略事件，并伴随单调递增的 PermissionEpoch。撤销对象可以包括：
- Principal 凭据与 ProducerIdentity；
- 委派授权及其后代；
- 资源/操作授权；
- 外部接收方权限；
- Adapter 能力注册；
- Session/Task/Environment 绑定。

撤销具有两种效果：

- **停止准入：** 撤销权限下的新操作一律拒绝。
- **使在途操作失效：** 尚未越过其定义的提交/披露线性化点的工作，必须重新验证；若新 Epoch 拒绝则中止。

系统无法撤回已经披露给接收方的字节。对于已披露副本，I 启动适用的外部接收方/Forget 流程，并记录哪些事项可以确认、哪些无法确认。

### 4.1 Epoch 传播

每个策略域发布有序 Epoch/失效事件流。消费者保存已连续应用的最高 Epoch。事件缺口、事件缺失、未知 Epoch、离线状态或订阅者故障都不等于当前状态。消费者必须：
1. 停止受保护读/写/交付；
2. 同步获取权威当前策略/Epoch 及受影响 Fence 状态；
3. 失效本地决策/缓存/租约状态；
4. 仅在成功对账后恢复。

不得仅因缓存 TTL 尚未过期就使用陈旧缓存条目。TTL 是最长生命周期，不是撤销证明。

### 4.2 租约

决策租约绑定 Principal、Actor、操作、资源类别/ID、所有权/适用性 Scopes、受众、用途、策略版本、PermissionEpoch 与到期时间。租约必须短期且不可转让。高风险操作必须在提交/披露时在线检查。离线模式仅可在经批准的有界陈旧策略下服务明确分类的非敏感数据；不得声称受保护 Memory 当前已获授权，也不得确认 Forget 已完成。

### 4.3 撤销后的重新授权/恢复

**DECIDED（Phase 1）：**

1. 禁止静默恢复。撤销生效后，不得通过改写既有对象状态、复用旧标识、将 `revoked` 或 `closed` 改回 `active`、清除撤销时间戳，或重放旧决策/租约/缓存条目来恢复权限或数据可用性。
2. 重新授权只有一种有效形式：追加携带新 Provenance 和新 Epoch 的新 Revision、Claim 或 grant。新 Provenance 必须标识新的 Actor、时间戳、理由、审批证据和策略版本。旧对象必须作为历史事实保持不可变；其状态语义只能指向后继对象。
3. 历史必须严格 append-only。不得改写历史记录。通过恢复创建的每个后继对象必须可与已撤销前驱区分；审计记录必须允许同时观察历史撤销和新追加的后继对象。
4. 撤销后新建授权 grant 不等于恢复旧授权。新 grant 必须是具有独立标识、独立 Epoch 和独立有效期的独立对象。
5. 如果无法确立恢复 Provenance 的有效性，操作必须 DENY。

## 5. 边界专属规则

### E — Ingress 与 Compile
载荷中的 `producer_id`、`actor_ref`、tenant、project 和 environment 字段都只是声明。E 必须将其与已认证传输上下文比较。来源解引用、提取、实体匹配、合并、重放、DLQ 和重试都必须重新授权。持久化 Accepted receipt 不是长期权限。

### D — 规范存储与生命周期
D 必须在事务最终提交路径检查当前策略决策和 Forget Fence。在长时间验证阶段之前执行一次检查并不足够。如果策略或 Fence 在检查与提交之间前进，提交必须中止或针对当前状态重启。

### F — 检索与缓存
F 必须在词法、ANN、结构化、时间、图、Evidence 或 Provenance 候选影响输出前按 Scope 过滤。规范状态和 Forget Fence 优先于陈旧投影。缓存命名空间必须包含 Principal、Scope、环境、Permission Epoch、规范版本/水位及 Forget Fence。查询结果计数和排名特征也属于信息披露。

### G/H/C — Context、交付与推理
G 在 Context 变更和协调时重新授权；H 在 Adapter 应用前重新验证；C 定义受保护的最终请求边界。陈旧/离线 Adapter 保持 Pending/Unknown，不得重新应用旧快照。除非 H 能观察精确最终请求和当前 Epoch，否则不得声称 Full Applied。Applied 不证明模型确实关注内容或行为符合要求。

## 6. 故障与降级模式

以下情况必须 Fail-closed：
- 身份/Issuer/凭据存在歧义；
- 缺少必需 Scope 绑定；
- 受保护访问时策略服务不可用；
- PermissionEpoch 未知/陈旧或事件流缺口未解决；
- ForgetFence 缺失或陈旧；
- 委派或外部接收方未验证；
- Evidence/Provenance 目标未获独立授权；
- 受保护 Memory 将被应用时 Adapter 离线；
- 备份恢复无法查询 Forget 台账。

降级模式必须明确数据类别、允许操作、最大陈旧时间、到期时间、Owner 和审批。“尽力而为”不是策略。

### 6.1 审计 Sink I/O 失败处理契约与负向 Fail-Closed 向量

作用域授权决策的运行时审计 Sink I/O 失败处理遵循静态、零策略语言依赖的 Fail-closed 规则：

1. **`VALIDATED` 路径审计规则：** 在进入 `VALIDATED` 或允许任何下游受保护操作、作用域过滤执行或副作用开始之前，授权边界 MUST 持久化完成执行前授权决策审计写入。若该审计写入失败，请求 MUST 转为 `REJECTED` 并以 `AUDIT_UNAVAILABLE` fail-closed（零静默放行、零下游执行）。
2. **`REJECTED` 路径审计规则：** 确定性拒绝（`SCOPE_DENIED`、`SCOPE_INVALID` 或 `SCOPE_CYCLE_DETECTED`）严格先于审计写入发生。若后续审计写入失败，边界 MUST 保留并返回原始拒绝错误码（不得被审计错误掩盖），且 MUST 递增强制告警/指标 `scope_audit_write_failure_total`（不得静默吞掉）。

经授权（`VALIDATED`）的受保护操作执行后，授权边界 MUST 持久写入一条独立的执行后结果审计记录，以记录该操作的执行结果。 若受保护操作已经执行后，此执行后审计写入失败，运行时 MUST NOT 将已完成的操作结果追溯转换为 `AUDIT_UNAVAILABLE`，也 MUST NOT 因此重试受保护操作或触发重复执行；运行时 MUST 保留该操作结果，MUST 递增 `scope_audit_write_failure_total`，并 MUST 将待处理的结果审计记录持久入队，以供后续对账补写。

| 向量 ID | 故障 / 负向输入 | 预期边界结果 | 必需错误码与可观测效应 |
|---|---|---|---|
| `SP-NEG-04` | 请求通过作用域与权限检查（`VALIDATED` 路径），但强制审计 Sink 返回 I/O 错误 | `REJECTED` | `AUDIT_UNAVAILABLE`；fail-closed、零静默放行、零下游执行。 |
| `SP-NEG-05` | 请求因 `SCOPE_DENIED` 失败（`REJECTED` 路径），且后续审计 Sink 返回 I/O 错误 | `REJECTED` | 保留原始 `SCOPE_DENIED` 错误码（不得掩盖）且递增强制告警/指标 `scope_audit_write_failure_total`。 |

## 7. 对抗场景

- 载荷中伪造 tenant/user/Agent/environment 字段。
- Principal A 重用 Principal B 的幂等键或缓存响应。
- 撤销与提交、Evidence 解引用、缓存命中或最终推理提交发生竞态。
- 父 Memory 可读，但其附属 Evidence 受限。
- 图边可见，但端点位于调用方 Scope 之外。
- 陈旧 Adapter 使用旧 ContextVersion 和 Permission Epoch 重连。
- ANN 全局 top-k 在过滤前泄露跨 Scope 候选计数。
- Permission 事件流缺失 Epoch，或消费者处于网络分区。

## 8. 开放依赖

- B 必须批准强类型 ScopeRef/ActorRef 和显式 Scope 层级语义。
- H 必须绑定已认证传输 Principal、受众、Producer 和能力 Epoch；本文不规定 I 的线协议字段。
- C 必须公开最终推理边界，并区分受管区域纳入与模型行为。
- D/E/F/G 必须将本地重新授权映射到各自事务、Worker、查询、缓存和交付线性化点。
- A 必须注册通用强类型 Epoch/Cursor，但不得混淆 PermissionEpoch、ForgetFence、规范提交序列、索引水位、ContextVersion 或 Adapter 能力 Epoch。

---

## Phase 3 定向整改 — Permission Epoch、撤销与边界义务

**状态：DECIDED — Phase 1 Scope、撤销、Epoch 与授权语义。**

ActorRef / ScopeRef 强类型及 Epoch 单调性校验以已合入的 `crates/memory-domain`、`crates/memory-authorization` 实现为权威基准。授权判定必须使用当前有效 Epoch；撤销状态与重新授权规则不得被本地缓存、过期授权或旧 Epoch 绕过。

端到端强制执行符合性仍为 **TO_VALIDATE**；语义冻结不代表实现验证已通过。外部身份联邦、自动密钥轮换编排、跨域信任和高扇出传播细节为 **CANDIDATE（Phase 2）**，不阻塞 Phase 1。

### 7. PermissionEpoch 契约

PermissionEpoch 是由 I 的策略权威方针对命名策略域签发的不透明强类型代次。其域标识、Issuer、代次、策略版本、生效时间和撤销事件流位置均属于验证上下文。代次仅在该精确域与 Issuer 内单调递增；不同域之间不得进行数值运算或排序。

影响 Principal、委派、grant、ProducerIdentity、AdapterIdentity、Scope 成员关系或受保护资源的策略域变更，必须依据权威方发布的扇出映射递增受影响 Epoch。只有在消费者持有截至所需位置连续且经过认证的视图，或已与权威方同步重新验证时，才可依赖该 Epoch。分区映射未知、存在缺口、Issuer 不匹配、缓存陈旧或撤销状态离线时必须 Fail-closed。

PermissionEpoch 到期不构成授权。决策在以下最早时间失效：决策到期、凭据到期、委派到期、Session 到期、策略有效期结束或资源/Scope 绑定到期。到期后消费者必须重新授权，不得在本地延长先前 ALLOW。

### 8. Forget 并发

权限撤销与 Forget 是彼此独立的并发工作流：
- 撤销拒绝被撤销权限下的未来操作，并使尚未越过声明提交/披露点的在途操作失效；
- Forget 抑制仍由 D 的 ForgetFence 和 I 的全局完成策略治理；
- 撤销请求者权限不会回滚已提交 Fence，也不会把待处理目标转换为完成；
- 如果请求者在 Forget 授权/Fence 提交前失去权限，操作必须停止，或由当前获授权 Principal 重新授权；
- 请求者撤销后仍可继续清理，但仅限使用已注册服务 Principal 和有 Scope 限定、可审计的委派/策略授权；
- 证据必须分别绑定适用的 PermissionEpoch 与 D ForgetFence 引用。

### 9. 边界重新授权要求

| 边界 | 必需身份/策略证据 | Fail-closed 行为 |
|---|---|---|
| Ingress / Producer 注册 | 已认证 Principal、Issuer、ProducerIdentity、ActorRef 声明匹配、ScopeRef 和当前 PermissionEpoch | 拒绝接收/注册 |
| Compiler 执行/重放 | Producer 与 Actor 绑定、来源 ScopeRef、用途、委派、当前 PermissionEpoch 和 D Fence | 取消/隔离工作；不解引用/发布 |
| 规范提交 | Actor/Principal、操作/资源、所有权 ScopeRef、当前权限决策及提交时 D Fence | 按当前策略中止/重试 |
| Runtime 候选/最终化 | 调用方身份、请求 ScopeRef、当前 Epoch 和目标授权 | 发出前过滤；最终复查不可用时 Fail-closed |
| Cache / Working Set | Principal、Scope、环境、PermissionEpoch、ForgetFence 和版本命名空间 | 绕过/失效；绝不提供陈旧受保护命中 |
| Context 协调/交付 | 接收方 Principal/AdapterIdentity、Context 目标、ScopeRef、PermissionEpoch 和 D Fence | Pending/Unknown；不应用陈旧内容 |
| Adapter 重连/最终推理 | 已认证 AdapterIdentity、能力 Epoch、当前 PermissionEpoch、D Fence 和 G 目标 | 协调完成前隔离受管区域 |
| 外部接收方/导出 | 已认证接收方身份、受众、用途、ScopeRef、当前 Epoch 和保留策略 | 停止新导出；撤销凭据并发起撤回 |
| 备份/恢复 | 存储工作负载 Principal、恢复目标 Scope、当前权限和持久 Forget 台账 | 恢复到隔离区；协调完成前不得提供服务 |

### 10. 撤销状态与恢复

**状态：DECIDED。** 撤销状态为 `Active | RevocationPending | Revoked | Expired | Unknown`。只有具有当前、已验证且单调有效 Epoch 的 Active 状态可以授权。RevocationPending/Unknown 阻断受保护操作。恢复要求经过认证的重新同步、当前策略决策、旧决策/缓存/租约失效及审计记录。不得因为本地缓存 TTL 尚未到期就忽略迟到的失效事件。

ActorRef / ScopeRef 强类型及 Epoch 单调性校验以已合入的 `crates/memory-domain`、`crates/memory-authorization` 实现为权威基准。

**重新授权（撤销后恢复）— DECIDED：** Phase 1 禁止静默恢复；恢复必须以新 Provenance append-only 追加新 Revision / Claim，不得复活、重新激活或覆盖旧 Revision / Claim。不得沿用旧实体 Provenance 作为新授权依据。

### 11. 撤销句柄与线性化

撤销句柄必须且只能绑定一个目标类型和目标标识、Issuer、策略域、PermissionEpoch 以及权威撤销事件序号。目标类型/标识对必须解析为被撤销的 Principal、ProducerIdentity、委派、grant、资源/操作权限、外部接收方权限、Adapter 能力注册或 Session/Task/Environment 绑定；Issuer 必须标识权威事件签发者，domain 和 epoch 标识受影响授权代次，序号标识该 Issuer 有序域事件流中的对应事件。

撤销在权威事件流持久追加推进受影响 PermissionEpoch 的事件瞬间生效。该追加是撤销生效的线性化点；事件创建、通知、订阅者接收和 TTL 到期都不是。只有当消费者针对精确策略域+Issuer 的高水位不低于句柄 Epoch，且截至该高水位的每个事件（包括标识的序号）均已认证、完整、连续应用且无缺口时，才可将句柄视为已应用。来自其他 Issuer 或域的数值更大 Epoch 不满足此条件。

每个在途受保护操作必须携带授权上下文，标明自身提交/披露线性化点，并在该点之前立即重新检查当前策略决策、受影响 PermissionEpoch、撤销状态和必需 ForgetFence。如果尚未越过该点且新 Epoch 拒绝，则必须中止，不得提交或披露。如果已经越过该点，系统不得声称能追溯撤回已提交变更或已披露字节；必须停止后续工作和披露，阻止继续使用已撤销权限，并记录竞态、句柄、Epoch 和操作结果。

### 12. Epoch 高水位与强制复查点

每个消费者必须针对精确策略域+Issuer 维护独立的、连续已应用 PermissionEpoch 最大高水位。它表示所有前置必需事件均已认证、完整并按序应用的最大 Epoch，而不是仅仅观察或接收过的最大 Epoch。消费者必须在以下八个位置复查适用高水位及连续性：准入（接受/启动受保护工作前）；规范提交（提交线性化前）；披露/最终推理（受保护内容、Evidence、Provenance 或受管 Memory 越过披露/最终请求点前）；缓存读/写（读取缓存 ALLOW/受保护结果前，以及发布/更新受保护条目前）；租约复用（每次受保护复用前）；Adapter 应用/重连（应用受管区域前及重连恢复前）；导出（每次受保护导出/交付披露前）；备份/恢复（恢复内容进入服务状态或可访问前）。

事件缺失/不完整、序号缺口、Issuer 不匹配、域映射未知或撤销状态离线，必须使受影响域+Issuer 的高水位进入 `uncertain`。`uncertain` 无论缓存决策、租约或凭据年龄如何，都必须阻断所有受保护操作。不确定期间，消费者必须停止受保护读、写、提交、披露、导出、交付、缓存复用和 Adapter 应用；获取权威事件流及策略状态，认证并对账缺失事件，使受影响决策/缓存/租约失效，并在恢复前建立连续高水位。超时或假设“没有发生撤销”不得清除不确定状态。只有当权威 Issuer 为精确域确立当前决策及适用 Epoch 时，同步重新验证才算有效；无法确立 Issuer 身份或事件完整性必须 Fail-closed。PermissionEpoch、ForgetFence 和 Adapter 能力 Epoch 必须保持独立强类型命名空间，不得合并为标量、跨命名空间比较或互相替代。

### 13. 委派撤销与链验证

委派必须默认拒绝且显式授予。受托方不得超出授予方当前权限、被委派操作、Scope、受众、用途和时间的交集，也不得取得所有权或数据主体权利。撤销授予方底层权限时，所有直接或间接依赖的委派及后代必须在同一个受影响 PermissionEpoch 失效。该级联必须通过该 Epoch 变更完成，而不是逐条签发、接收或应用后代撤销；这是一次 Epoch 范围的失效。除非显式授予 `delegate`，否则必须拒绝再次委派。委派深度必须有有限配置上限，且必须拒绝循环。

每次依赖委派执行受保护操作前，完整链中每个条目都必须满足八项条件：签名有效且 Issuer 已认证；受众正确；用途匹配；有效时间覆盖授权时点；授予方当前权限及适用 PermissionEpoch 有效；该条目及所有祖先的当前撤销状态有效；符合委派操作和 Scope 限制；符合最大深度且无循环。未知 Issuer、签名无效、Issuer 不匹配、受众错误、用途不匹配、条目过期/尚未生效、条目已撤销、链不可用、Epoch 不确定或祖先无法验证，都必须阻断操作。先前 ALLOW 不得证明委派链有效。即使后代自身尚未到期且没有收到单独撤销事件，所有依赖后代也必须在新 Epoch 下被拒绝。

### 14. 决策缓存与租约有效性

**Phase 1 无状态授权门禁（DECIDED）：** Phase 1 不得（MUST NOT）启用跨请求授权决策缓存或决策租约，无论是否存在显式撤销绑定；每条受保护请求必须（MUST）依据权威当前策略、`PermissionEpoch` 与 `ForgetFence` 状态执行单请求无状态求值。禁止隐式缓存、回退或静默降级为缓存决策。跨请求授权决策缓存与决策租约统一延后至 Phase 2；Phase 2 引入时，必须（MUST）满足下文全部十二维绑定、失效与 Epoch 连续性不变量。

每个受保护决策缓存键必须包含全部十二个绑定维度：已认证 Principal、已认证 ActorRef、操作、资源标识与类别、所有权 ScopeRef、适用性 ScopeRef 或完整适用 ScopeRef 集合、受众、用途、环境、策略版本、PermissionEpoch 和 ForgetFence 版本。不同值之间不得共享条目；维度缺失、有歧义或未经验证时不得命中受保护缓存。

缓存决策或租约必须在以下八种事件中最早发生者处失效：决策到期、凭据到期、委派到期、Session 到期、策略有效期结束、所有权/适用性 Scope 绑定失效、适用 PermissionEpoch 前进，或收到适用撤销事件。同一规则必须适用于租约复用；租约不得延长其决策，也不得在绑定维度失效后继续存在。PermissionEpoch 前进必须使绑定旧受影响 Epoch 的决策和租约失效；收到适用撤销必须立即失效匹配决策、租约和受保护缓存条目，不得等待 TTL 或定期刷新。

缓存读取必须证明绑定 PermissionEpoch 仍为当前值且高水位连续；缓存写入必须在发布前证明相同条件。失败必须导致绕过/失效，并拒绝或同步重新授权。TTL 只是最长生命周期上限，不是当前授权有效、没有撤销或已应用当前 Epoch 的证明。TTL 未到期不得保留陈旧命中、补偿不确定状态、延长 ALLOW 或证明租约可复用。

### 15. 能力传播与 Break-glass 边界

撤销必须通过三条独立路径传播：(1) Adapter 能力注册撤销必须推进 H 适用能力 Epoch，并立即隔离受影响受管区域；H 不得在该能力下应用/重新应用快照，复用要求已认证 AdapterIdentity、当前能力 Epoch、当前 PermissionEpoch、当前 ForgetFence 和区域协调；不得因为快照或租约仍可用而接受旧能力 Epoch。(2) 授权 grant、撤销或策略变更必须在其策略域+Issuer 下推进受影响 PermissionEpoch，使绑定旧 Epoch 的决策和租约失效，并要求在每个受保护提交/披露点重新授权。(3) 缓存条目必须绑定 PermissionEpoch 和 ForgetFence 版本；适用撤销事件或绑定 Epoch 前进必须立即使受影响条目失效，不得因 TTL 尚在而继续受保护命中。能力 Epoch、PermissionEpoch 和 ForgetFence 必须独立；验证或推进其中一个不得证明另一个有效。

Break-glass 是独立、短期的人类/管理员路径，不得视为隐式超级用户访问或 Fail-closed 要求的豁免。每次授权必须满足七项条件：自记录激活起最长 15 分钟；非空理由码；可验证审批证据；激活、使用、到期和终止记录可审计；明确限制操作、资源、所有权/适用性 Scope 和受众；激活时记录适用 PermissionEpoch 并在每次受保护操作检查其当前有效性；在最长时限或任何更早的凭据、策略、Session 或 Scope 到期时自动失效。

Break-glass 不得在其明确操作/资源/Scope/受众绑定之外授权，不得绕过 Issuer 验证、身份绑定、Epoch 连续性、撤销检查、ForgetFence 检查或任何 Fail-closed 条件。策略权威不可用、高水位不确定或撤销状态无法验证时，必须阻断受保护 Break-glass 操作。Break-glass 不得隐式授予 `delegate`、验证下游委派或延长/恢复已撤销授予方权限；下游委派必须独立满足第 13 节。Break-glass 不得用于常规自动化、计划任务、后台重试、普通 Adapter 操作或周期性服务授权。自动化操作必须使用可独立验证的 Principal、Scope 和授权；过期 Break-glass 记录不得复用为长期权限。

<a id="credential-freshness-key-rollover-anti-replay"></a>
## 16. 凭据新鲜度、密钥轮换与防重放

每个经过密码学认证的受保护请求都必须依据有界证据窗口和单次使用的重放标识进行验证。验证上下文必须绑定 Issuer、已认证 Principal、凭据 ID、已注册 key ID/版本、受支持算法/版本、受众、操作/资源/Scope、签名时间、not-before/expiry 边界以及 Nonce 或唯一请求编号。载荷中的身份字段仍只是声明，不能充当上述任何绑定的依据。

规范化负载编码、受保护头部结构、签名信封和精确待签名字节的构造规则，以 [Principal/Actor 授权契约](principal-actor-and-authorization-contract.md#canonical-signed-payload-and-signature-envelope) 为规范性依据。本节消费该契约，不得定义另一种序列化或签名格式。

- **新鲜度：** Owner I 必须针对每类凭据定义有限的证据最大年龄和允许时钟偏差。只有签名时间未超出允许的未来偏差、凭据处于当前 not-before/expiry 有效区间内、且证据年龄不超过已配置最大值时，请求才可通过。缺少边界、证据陈旧/过期、时间戳无效或超出未来偏差均必须拒绝。可信时间或新鲜度策略不可用时必须 Fail-closed。本政策不隐含任何统一数值窗口。
- **密钥/算法版本：** 验证器只能接受已注册密钥版本和显式支持的算法版本。轮换期间的任何重叠期都必须注册明确的起止边界。退役密钥仅可在该有界重叠期内接受，且必须未被撤销，凭据自身也必须仍在有效期内。未知密钥版本、不支持/已淘汰算法、降级尝试以及重叠期结束后的旧密钥凭据均必须拒绝。撤销优先于重叠期。
- **撤销：** 验证器必须确认 Issuer/策略域当前撤销状态，以及连续的 PermissionEpoch/事件高水位。凭据/密钥已撤销、快照过期、事件缺失、序号断档或撤销权威不可用时，即使签名有效、本地 TTL 未过期或先前曾 ALLOW，也必须拒绝请求。
- **防重放：** Nonce/请求编号在其 Issuer/Principal/受众/操作绑定及有效区间内必须唯一。首次使用必须在受保护操作跨越提交/披露点之前以原子方式登记。重复或过期值必须拒绝。重放状态读取/写入失败或状态不确定时必须拒绝；不得将其当作缓存未命中或新请求。
- **服务故障与恢复：** 验证超时、服务不可用、响应格式错误或结果不确定时，所有边界都必须拒绝受保护操作。服务恢复后，边界必须认证验证服务、将权威信任与撤销状态核对至连续高水位、使陈旧决策/租约/缓存失效，并在恢复操作前重新授权。不得重放先前的 ALLOW，也不得要求人工删除陈旧状态。

本契约仅冻结验证行为和有界旧密钥接受规则。自动密钥轮换、KMS 调度/编排和无感凭据迁移仍属于 Phase 2 候选。

<a id="mandatory-adversarial-rejection-cases-a10-2"></a>
### 17. 强制攻击对抗拒绝用例（A10-2）

| 攻击/请求条件 | 必须给出的裁决 | 对应门禁 |
|---|---|---|
| 签名有效，但 Principal 没有执行目标操作/资源/Scope 的授权 | DENY | 身份与授权绑定 |
| 凭据或签名密钥已撤销 | DENY | 当前权威 RevocationState / PermissionEpoch |
| 签名证据陈旧、过期或超出允许的未来时钟偏差 | DENY | 证据新鲜度窗口 |
| 重放此前已接受的 Nonce/请求编号 | DENY | 原子防重放状态 |
| 签名使用不支持或已淘汰的算法 | DENY | 已注册密钥/算法版本策略 |
| 凭据在已注册的重叠/宽限边界之后仍使用退役密钥 | DENY | 有界旧密钥处置 |

与在途请求竞态的撤销事件，必须在请求自身的提交/披露线性化点重新检查。如果该点尚未越过，则当前 Epoch 拒绝时请求中止；如果已经越过，则不得声称能追溯回滚已披露字节，但必须停止所有后续受保护工作并审计该竞态。

---

## 英文源正文（逐字保留）
# Scope and Revocation Policy

- Owner: Session I
- Status: **DECIDED (Phase 1):** Revocation semantics, monotonic `PermissionEpoch` advancement and propagation, boundary-specific reauthorization matrix, and prohibition of silent reinstatement. External recipient proof and end-to-end enforcement evidence remain **OPEN**; these evidence gaps do not change or downgrade the DECIDED Phase 1 semantics.
- Related: INT-P0-02, INT-P1-03, INT-X-03, INT-X-04.

## 1. Scope is a domain boundary, not a grant

B defines ScopeRef as a typed domain reference. I defines how Scope participates in authorization. Four independent dimensions must be evaluated:

1. authenticated Principal / ActorRef;
2. resource ownership Scope;
3. resource applicability Scope;
4. action-specific Permission and obligations.

A match in any one dimension does not substitute for the others. No broadening by display name, Agent family, project label, environment name or inferred parent-child relationship is permitted.

## 2. Scope resolution

A ScopeRef resolves to an authoritative, versioned registry entry with:
- opaque scope ID and registered kind;
- owner/tenant boundary;
- optional parent reference and explicit relationship type;
- status (active, suspended, retired);
- issuer/source of binding;
- effective interval and registry version;
- classification and applicable policy profile.

The security binding tuple is tenant/user/project/Agent/Agent-instance/task/session/environment. Each operation class declares its required subset. The tuple is carried as authenticated, resolved context, not trusted from request text.

### 2.1 Ownership and applicability

Ownership Scope is singular for ordinary protected assets unless B explicitly defines a composite owner. Applicability Scope may be zero or more typed contexts. Applicability narrows semantic use; it does not make content readable. A share grant can authorize a recipient to access a resource without changing its owner.

Cross-scope relation traversal requires independent authorization of:
- the edge/relation;
- each endpoint object;
- every expanded evidence/provenance reference;
- any derived aggregate or summary returned.

A caller cannot infer an inaccessible endpoint from a graph count, ranking effect, error detail or timing side channel. F must filter before candidate emission; post-filtering is insufficient.

### 2.2 Partial-Scope Disclosure and Projection

This subsection folds and supersedes `partial-scope-projection-addendum.md`, establishing `scope-and-revocation-policy.md` as the single source of truth (SSOT) for partial-scope visibility, anti-probing, collection sanitization, and pre-output fence enforcement. It consumes the 8-`ScopeKind` DAG, least-inheritance rules, and domain port boundaries defined by `#3117` in `02-domain-model` without restating domain topology axioms.

#### 2.2.1 Disclosure baseline, Option B convergence, and #1191 metadata preservation

When a caller holds authorization over only a strict subset of scopes referenced by a memory item or composite view, projection MUST restrict visible fields and provenance references strictly to the caller's authorized effective scope set.

- **Sole selected convergence direction (Owner-selected Option B)**: Owner-selected Option B (convergence path (3)) is the sole selected normative direction for partial-scope projection; unselected alternatives (paths (1) and (2)) MUST NOT be adopted.
- **Independent projection identity, recomputed digest, and selector-only caller scopes**: Every partial-scope projection MUST carry an independent projection identity and a recomputed projection digest, MUST NEVER expose the canonical `MemoryVersion` identity or canonical digest as projection metadata, and any caller-supplied scope set serves strictly as a projection selector and NEVER constitutes authorization.
- **Preservation of `claim_revision_refs` and non-persisted warnings (`#1191`)**: Partial-scope projection MUST preserve `claim_revision_refs` for visible claims within the authorized projection and attach non-persisted (ephemeral) projection warning metadata whenever scope truncation occurs. Implementations MUST NOT fabricate persisted scope claims or silently strip revision lineage from visible entries.
- **No parent-scope fallback**: If any required scope node or port binding in the 8-`ScopeKind` DAG fails to resolve during projection evaluation, the request MUST fail closed with `SCOPE_DENIED` rather than falling back to a broader parent scope.

#### 2.2.2 Single-item three-stage validation and `NOT_FOUND_OR_DENIED` isomorphism

Every single-item operation addressed by identifier (Read, Write/Update, Delete, and Exists/Head) MUST execute in the following strict three-stage order:

1. **Stage 1 — Syntax and authentication**: Validate request structure and authenticate the caller principal.
2. **Stage 2 — Four-state visibility gate**: Jointly evaluate whether the target item is (a) physically absent, (b) outside the caller's effective scope projection, (c) revoked for the caller, or (d) masked by an active `ForgetFence`. If any of these four states holds, execution MUST terminate immediately and collapse to `NOT_FOUND_OR_DENIED`.
3. **Stage 3 — Entity-level validation**: Only after passing Stage 2 may the operation evaluate entity-level `ETag` preconditions, optimistic concurrency versions, or business-state transitions.

- **Full-layer isomorphism**: Across all four Stage 2 outcomes, the external protocol status code, `NOT_FOUND_OR_DENIED` error code, response header set, and response body structure MUST be strictly isomorphic. Responses MUST NOT leak internal denial subcategories, target scope identifiers, or existence hints.
- **Denial-path audit isolation (aligned with `#3117`)**: If internal audit logging fails while recording a `NOT_FOUND_OR_DENIED` rejection, the system MUST increment a failure counter and emit an internal alert only; it MUST NOT alter the external response to `AUDIT_UNAVAILABLE`.
- **Phase 1 timing side-channel boundary**: Constant-time response padding and timing side-channel mitigation are explicitly excluded from Phase 1 scope. However, Stage 2 rejection branches MUST NOT perform extra deep entity reads, cache population, or state-mutating side effects.

#### 2.2.3 Mixed-collection projection-before-aggregation and opaque cursor

All multi-scope or partial-scope collection queries (List, Search, Scan) MUST enforce projection-before-aggregation: visibility filtering runs before sorting, counting, statistics, pagination, or cursor construction.

- **Counts and post-projection statistics**:
  - `count` MUST equal the exact number of visible items in the returned page. Responses MUST NOT expose `raw_total`, `filtered_out_count`, or any field revealing hidden-item cardinality.
  - If `total` is included, it MUST equal the post-projection visible total under the active `SecuritySnapshot`; otherwise `total` MUST be omitted.
  - Collection `ETag`, `facet` buckets, and `min`/`max` statistics MUST be computed strictly post-projection. Zero-count `facet` buckets caused by hidden items MUST be pruned and MUST NOT appear with `count: 0`.
  - Any aggregation query that cannot be evaluated strictly over the projected visible subset MUST fail closed for the entire request with `SCOPE_DENIED`.
- **Confidential and integrity-protected cursor**:
  - Pagination cursors MUST be AEAD-encrypted tokens or server-side opaque handles providing both confidentiality and integrity. Clients MUST NOT be able to decode physical offsets, internal epochs, skipped-item counts, or unauthorized identifiers.
  - Each cursor MUST bind the immutable 5-tuple `(principal_ref, effective_scope_digest, revocation_epoch, forget_fence_epoch, query_fingerprint)`.
  - **Principal-scoped revocation invalidation**: `revocation_epoch` cursor invalidation MUST be evaluated solely on principal-level `effective_scope_digest` contraction (or principal-scoped revocation epoch advancement) and MUST NOT be triggered by whether a specific hidden item was revoked.
  - **Unified cursor error code**: Cursor tampering, integrity failure, TTL expiration, cross-principal replay, and principal-level revocation invalidation MUST all return the single error code `CURSOR_INVALID_OR_EXPIRED`.
- **Bounded scan budget and empty-page sanitization**:
  - Each paginated request operates under a fixed bounded scan budget. When the scan budget is exhausted before filling the requested page size, the system MUST NOT fabricate `has_more: false`; it MUST return the visible items collected so far (which may be an empty array `items: []`), `has_more: true`, and an encrypted `next_cursor`.
  - `has_more: false` MAY be returned only when the underlying scanned view is genuinely exhausted. The upper bound on client round-trips induced by bounded scanning is declared as a known Phase 1 residual boundary.

#### 2.2.4 Reuse of `PermissionEpoch` / `ForgetFence`, pre-output re-check barrier, sovereignty split, and negative acceptance vectors

Partial-scope projection reuses the `PermissionEpoch` and `ForgetFence` mechanisms specified in §4 and §8–§12 of this policy via an immutable request-scoped `SecuritySnapshot = (effective_scope_digest, revocation_epoch, forget_fence_epoch, snapshot_ttl)`:

- **Monotonic tightening**: During `SecuritySnapshot` lifetime, permissions and fences may only tighten monotonically (never widen).
- **Pre-output re-check barrier**: Immediately prior to response serialization, the system MUST re-verify that `forget_fence_epoch` has not advanced past the selected result set and that `SecuritySnapshot` monotonic tightening still holds. If breached, single-item operations MUST collapse to `NOT_FOUND_OR_DENIED`, and collection operations MUST abort with `STALE_FENCE`.
- **Deterministic Fail-Closed error bindings**:

| Condition | Deterministic Error Code | Mandatory Fail-Closed Behavior |
| :--- | :--- | :--- |
| Single-item 4-state gate hit or single-item pre-output fence breach | `NOT_FOUND_OR_DENIED` | Full-layer isomorphic response; denial-path audit failure alerts only |
| Scope resolution/inheritance failure or non-projectable aggregation | `SCOPE_DENIED` | Reject entire request; never fall back to parent or broader scopes |
| Snapshot TTL expired or collection pre-output fence/epoch breach | `STALE_FENCE` | Abort response and require fresh snapshot; never serve stale cache |
| `revocation_epoch` or `forget_fence_epoch` watermark source unreachable | `WATERMARK_UNAVAILABLE` | Block read/write/pagination paths; never assume unrevoked or unfenced |
| Cursor tampered, expired, replayed cross-principal, or principal-revoked | `CURSOR_INVALID_OR_EXPIRED` | Reject continuation and discard cursor; never fall back to full scan |

- **Cross-layer sovereignty split (`02` / `09` / `08`)**:

| Authority | Normative Ownership (Must Own) | Explicit Boundary (Must Not Own) |
| :--- | :--- | :--- |
| Owner B: `02-domain-model` (`#3117`) | 8-`ScopeKind` enum, DAG partial-order axioms, least-inheritance rules, and domain port boundaries | Must not define anti-probing collapse, cursor encryption, fence barriers, or error codes |
| Owner I: `09-security-governance` (`#3123`) | Effective projection evaluation, 4-state single-item gate, post-projection aggregation, AEAD/opaque cursors, pre-output barrier, and `SCREAMING_SNAKE_CASE` error bindings | Must not inline or duplicate 02 DAG axioms; must not define 08 wire framing, HTTP/JSON-RPC status codes, or Rust implementation details |
| Owner H: `08-bmcp-protocol` | Wire-protocol framing, 1-to-1 transport mapping of 09 error codes, opaque cursor transport, and ingress idempotency boundaries | Must not split `NOT_FOUND_OR_DENIED` or `CURSOR_INVALID_OR_EXPIRED`; must not leak internal audit reasons or bypass 09 projection |

- **Negative acceptance vectors**:
  1. **NAV-01 (Single-item probing via ETag/Write/Delete/Audit failure)**: Targeting an out-of-scope, revoked, or `ForgetFence`-masked ID with a mismatched `If-Match` ETag or during an internal audit write outage MUST return `NOT_FOUND_OR_DENIED` with status, headers, and body strictly isomorphic to a physically absent ID (never `PRECONDITION_FAILED`, `CONFLICT`, or `AUDIT_UNAVAILABLE`).
  2. **NAV-02 (Mixed-collection cardinality and facet leakage)**: A mixed-scope collection query MUST NOT emit `raw_total`, `filtered_out_count`, or `count: 0` facet buckets for hidden items; any non-projectable global aggregation MUST fail closed with `SCOPE_DENIED`.
  3. **NAV-03 (Cursor decode, replay, and hidden-item revocation probe)**: Decoding an opaque cursor MUST expose zero offsets, epochs, or IDs; tampering, TTL expiry, cross-principal replay, or principal-level `effective_scope_digest` contraction MUST uniformly return `CURSOR_INVALID_OR_EXPIRED`, whereas revoking an unrelated hidden item MUST NOT alter cursor validity.
  4. **NAV-04 (Concurrent fence advance and watermark outage)**: Advancing `forget_fence_epoch` between scan and serialization MUST trip the pre-output re-check barrier (`NOT_FOUND_OR_DENIED` for single-item, `STALE_FENCE` for collection); an unreachable `revocation_epoch` or `forget_fence_epoch` watermark source MUST fail closed with `WATERMARK_UNAVAILABLE`.

## 3. Reauthorization matrix

| Stage | Reauthorization required | Revocation effect |
|---|---|---|
| Ingress | Producer, `event.ingest`, source scope, retention class | Reject new ingress; queued work rechecked |
| Compile start / each dereference | Actor, source/content, purpose, current scope | Cancel or quarantine work; no new derivation |
| Derivative creation/publication | Current permission + Forget fence at commit/publication | Reject stale job output; register dependencies before visibility |
| Canonical commit / lifecycle | Actor, action, owner scope, expected version, current epoch/fence | Commit rejected if stale at linearization point |
| Retrieval candidate generation | Scope + action before candidate/count/fusion | Candidate never emitted to caller |
| Retrieval finalization | Recheck every candidate and evidence reference | Drop or fail-closed if revocation raced |
| Cache read/write | Principal, scopes, environment, permission epoch, Forget epoch and version | Cache invalidated/bypassed; no stale protected hit |
| Evidence/Provenance dereference | Independent resource-level authorization | Deny even if parent Memory is visible |
| Context plan/edit/reconcile | Entry's exact MemoryVersion, scope, permission, lifecycle, Forget | Tombstone/block invalid entries |
| Context snapshot/delta delivery | Recipient, session/environment, target version, current epochs | Cancel/quarantine pending delivery |
| Adapter apply / reconnect | Fresh policy/fence, capability epoch and snapshot version | Must clear/quarantine stale managed region before use |
| Final inference request | Reauthorize exact managed region immediately before submission | Block request or omit/quarantine Memory region; never silently submit stale content |
| Export / backup / restore | Destination and retention/Forget policy | Deny copy or restore under suppression fence |

## 4. Revocation semantics

Revocation is an authoritative policy event with a monotonically increasing PermissionEpoch. It can revoke:
- Principal credentials and ProducerIdentity;
- delegation grants and descendants;
- resource/action grants;
- external recipient permissions;
- Adapter capability registration;
- session/task/environment bindings.

Revocation has two effects:

- **Admission stop:** new operations under the revoked authority are denied.
- **In-flight invalidation:** work not yet past its defined commit/disclosure linearization point must revalidate and abort if the new epoch denies it.

No system can retract bytes already disclosed to a recipient. For already-disclosed copies, I starts the applicable external recipient/Forget workflow and records what can and cannot be confirmed.

### 4.1 Epoch propagation

Each policy domain publishes an ordered epoch/invalidation stream. Consumers store the highest contiguous applied epoch. A gap, missing event, unknown epoch, offline state or failed subscriber is not equivalent to current state. The consumer must:
1. stop protected reads/writes/delivery;
2. synchronously obtain authoritative current policy/epoch and affected fence state;
3. invalidate local decision/cache/lease state;
4. resume only after successful reconciliation.

A stale cache entry cannot be used just because its TTL has not expired. TTL is a maximum lifetime, not revocation proof.

### 4.2 Leases

A decision lease is bound to principal, actor, action, resource class/ID, ownership/applicability scopes, audience, purpose, policy version, PermissionEpoch and expiry. Leases are short-lived and non-transferable. High-risk operations require online check at commit/disclosure. Offline mode may serve only explicitly classified non-sensitive data under an approved bounded-staleness policy; it cannot claim current authorization for protected Memory or confirm Forget completion.

### 4.3 Reinstatement after revocation

**DECIDED (Phase 1):**

1. Silent reinstatement is prohibited. Once revocation takes effect, permissions or data availability MUST NOT be restored by rewriting the status of an existing object, reusing an old identifier, changing `revoked` or `closed` back to `active`, clearing revocation timestamps, or replaying an old decision, lease, or cache entry.

2. Reinstatement has only one valid form: append a new Revision, Claim, or grant carrying new provenance and a new epoch. The new provenance MUST identify a new actor, timestamp, reason, approval evidence, and policy version. The old object MUST remain immutable as a historical fact; its status semantics may only point to its successor.

3. History MUST be strictly append-only. Historical records MUST NOT be rewritten. Every successor created through reinstatement MUST be distinguishable from its revoked predecessor, and the audit record MUST allow both the historical revocation and the newly appended successor to be observed simultaneously.

4. A new authorization grant after revocation is not reinstatement of the old authorization. The new grant MUST be an independent object with its own identifier, independent epoch, and independent validity period.

5. If the validity of the reinstatement provenance cannot be established, the operation MUST result in DENY.

## 5. Boundary-specific rules

### E — Ingress and compile
Payload `producer_id`, `actor_ref`, tenant, project and environment fields are claims only. E compares them with authenticated transport context. Source dereference, extraction, entity matching, consolidation, replay, DLQ and retry all reauthorize. A durable Accepted receipt is not a standing permission.

### D — Canonical store and lifecycle
D checks the current policy decision and Forget fence in the transaction's final commit path. A check performed before a long-running validation phase is insufficient. If policy or fence advances between check and commit, the commit aborts or restarts against current state.

### F — Retrieval and caches
F must scope-filter before lexical, ANN, structured, temporal, graph, evidence or provenance candidates can influence output. Canonical status and Forget fences override stale projections. Cache namespaces include principal, scope, environment, permission epoch, canonical version/watermark and Forget fence. Query-result counts and ranking features are also disclosure.

### G/H/C — Context, delivery and inference
G reauthorizes at Context mutation and reconciliation; H revalidates before Adapter application; C defines the protected final-request boundary. A stale/offline Adapter remains Pending/Unknown and must not reapply an old snapshot. Full Applied is not asserted unless H can observe the exact final request and current epochs. Applied does not prove model attention or behavioral compliance.

## 6. Failure and degraded mode

Fail closed for:
- identity/issuer/credential ambiguity;
- missing required Scope binding;
- policy service unavailable for protected access;
- unknown/stale PermissionEpoch or unresolved stream gap;
- missing or stale ForgetFence;
- unverified delegation or external recipient;
- Evidence/Provenance target not independently authorized;
- Adapter offline when protected Memory would be applied;
- backup restore unable to consult Forget ledger.

A degraded mode must name the data class, permitted action, maximum staleness, expiry, owner and approval. “Best effort” is not a policy.

### 6.1 Audit-Sink I/O Failure Handling Contract & Negative Fail-Closed Vectors

Runtime audit-sink I/O failure handling for scoped authorization decisions is governed by a static, fail-closed rule with zero policy-language dependency:

1. **`VALIDATED` Path Audit Rule:** Before entering `VALIDATED` or allowing any downstream protected operation, scope-filtered execution, or side effect to begin, the authorization boundary MUST durably complete the pre-execution authorization decision audit write. If that audit write fails, the request MUST transition to `REJECTED` and fail closed with `AUDIT_UNAVAILABLE` (zero silent allow, zero downstream execution).
2. **`REJECTED` Path Audit Rule:** Deterministic rejection (`SCOPE_DENIED`, `SCOPE_INVALID`, or `SCOPE_CYCLE_DETECTED`) occurs strictly BEFORE audit write. If the subsequent audit write fails, the boundary MUST preserve and return the original rejection error code (never masked by an audit error) and MUST increment the mandatory `scope_audit_write_failure_total` alert/metric (never silently swallowed).

After an authorized (`VALIDATED`) protected operation executes, the authorization boundary MUST durably write a separate post-execution outcome audit record that records the operation outcome. If this post-execution audit write fails after the protected operation has executed, the runtime MUST NOT retroactively convert the completed outcome into `AUDIT_UNAVAILABLE` or trigger a duplicate retry of the protected operation; it MUST preserve the operation outcome, MUST increment `scope_audit_write_failure_total`, and MUST durably enqueue the pending outcome audit record for subsequent reconciliation.

| Vector ID | Fault / Negative Input | Expected Boundary Outcome | Required Error Code & Observable Effect |
|---|---|---|---|
| `SP-NEG-04` | Request passes scope and permission checks (`VALIDATED` path) but mandatory audit sink returns I/O error | `REJECTED` | `AUDIT_UNAVAILABLE`; fail-closed, zero silent allow, zero downstream execution. |
| `SP-NEG-05` | Request fails with `SCOPE_DENIED` (`REJECTED` path) and subsequent audit sink returns I/O error | `REJECTED` | Preserves original `SCOPE_DENIED` code (not masked) AND increments mandatory `scope_audit_write_failure_total` alert/metric. |

## 7. Adversarial cases

- Forged tenant/user/Agent/environment field in payload.
- Principal A reuses Principal B's idempotency key or cached response.
- Revocation races with commit, evidence dereference, cache hit or final inference submission.
- Parent Memory readable but attached Evidence restricted.
- Graph edge visible but endpoint outside caller's Scope.
- Stale adapter reconnects with older ContextVersion and permission epoch.
- ANN global top-k leaks cross-scope candidate counts before filtering.
- Permission event stream has a missing epoch or consumer is partitioned.

## 8. Open dependencies

- B must approve typed ScopeRef/ActorRef and explicit scope hierarchy semantics.
- H must bind authenticated transport principal, audience, producer and capability epoch; no I wire fields are prescribed here.
- C must expose the final inference boundary and distinguish managed-region inclusion from model behavior.
- D/E/F/G must map local reauthorization to their transaction, worker, query, cache and delivery linearization points.
- A must register common typed epochs/cursors without conflating PermissionEpoch, ForgetFence, canonical commit sequence, index watermark, ContextVersion or Adapter capability epoch.

---

## Phase 3 targeted remediation — permission epoch, revocation and boundary obligations

**Status: DECIDED — Phase 1 scope、revocation、Epoch 与 authorization semantics.**

ActorRef / ScopeRef 强类型及 Epoch 单调性校验以 `crates/memory-domain`、`crates/memory-authorization` 已合入实现为权威基准。授权判定必须使用当前有效 Epoch；撤销状态及重新授权规则不得被本地缓存、过期授权或旧 Epoch 绕过。

端到端 enforcement conformance 为 **TO_VALIDATE**，不因语义冻结而宣称实现验证通过。外部身份联邦、自动密钥轮换编排、跨域信任及高扇出传播细节为 **CANDIDATE (Phase-2)**，不阻塞 Phase 1。

### 7. PermissionEpoch contract

PermissionEpoch is an opaque typed generation issued by I's policy authority for a named policy domain. Its domain identifier, issuer, generation, policy version, effective time and revocation-stream position are part of its verification context. The generation is monotonic only within that exact domain and issuer. No cross-domain arithmetic or ordering is valid.

A policy-domain change affecting a Principal, delegation, grant, ProducerIdentity, AdapterIdentity, scope membership or protected resource increments the affected epoch(s) according to the authority's published fan-out map. A consumer may rely on an epoch only when it has a contiguous, authenticated view through the required point or has synchronously revalidated with the authority. Unknown partition mapping, gap, issuer mismatch, stale cache or offline revocation state fails closed.

PermissionEpoch expiry is not a permission grant. A decision expires at the earliest of decision expiry, credential expiry, delegation expiry, session expiry, policy validity end or resource/Scope binding expiry. At expiry the consumer must reauthorize; it cannot extend the prior ALLOW locally.

### 8. Forget concurrency

Permission revocation and Forget are distinct concurrent workflows:
- revocation denies future actions under the revoked authority and invalidates in-flight operations not past their declared commit/disclosure point;
- Forget suppression remains governed by D's ForgetFence and I's global completion policy;
- revoking the requester does not roll back a committed fence or convert pending targets to complete;
- if the requester loses authority before the Forget authorization/fence commit, the operation must stop or be reauthorized by a currently authorized Principal;
- cleanup after requester revocation may continue only under a registered service Principal with a scoped, auditable delegation/policy grant;
- evidence binds both the applicable PermissionEpoch and D ForgetFence reference separately.

### 9. Boundary reauthorization requirements

| Boundary | Required identity/policy evidence | Fail-closed behavior |
|---|---|---|
| Ingress / producer registration | authenticated Principal, Issuer, ProducerIdentity, ActorRef claim match, ScopeRef and current PermissionEpoch | reject acceptance/registration |
| Compiler execution / replay | producer + actor binding, source ScopeRef, purpose, delegation, current PermissionEpoch and D fence | cancel/quarantine work; no dereference/publication |
| Canonical commit | actor/principal, action/resource, ownership ScopeRef, current permission decision and D fence at commit | abort/retry against current policy |
| Runtime candidate/finalization | caller identity, requested ScopeRef, current epoch and target authorization | filter before emission; fail closed if final recheck unavailable |
| Cache / Working Set | principal, scope, environment, PermissionEpoch, ForgetFence and version namespace | bypass/invalidate; never serve stale protected hit |
| Context reconciliation/delivery | recipient Principal/AdapterIdentity, Context target, ScopeRef, PermissionEpoch and D fence | pending/unknown; no stale apply |
| Adapter reconnect/final inference | authenticated AdapterIdentity, capability epoch, current PermissionEpoch, D fence and G target | quarantine managed region until reconciled |
| External recipient/export | authenticated recipient identity, audience, purpose, ScopeRef, current epoch and retention policy | stop new export; revoke credentials and issue withdrawal |
| Backup/restore | storage workload Principal, restore target scope, current permission and persistent Forget ledger | restore to quarantine; no serving before reconciliation |

### 10. Revocation state and recovery

**Status: DECIDED.** Revocation states are `Active | RevocationPending | Revoked | Expired | Unknown`. Only Active with a current, verified, monotonically valid Epoch may authorize. RevocationPending/Unknown blocks protected actions. Recovery requires authenticated resynchronization, current policy decision, invalidation of old decision/cache/lease state and audit record. A late invalidation cannot be ignored because a local cache is still within TTL.

ActorRef / ScopeRef 强类型及 Epoch 单调性校验以 `crates/memory-domain`、`crates/memory-authorization` 已合入实现为权威基准。

**Reinstatement（撤销后恢复）— DECIDED:** Phase 1 禁止静默恢复；恢复必须以新 provenance 追加新 Revision / Claim（append-only），不得复活、重新激活或覆盖旧 Revision / Claim。恢复不得沿用旧实体的 provenance 作为新授权依据。

### 11. Revocation handle and linearization

A revocation handle MUST bind exactly one target type and target identifier, issuer, policy domain, PermissionEpoch and authoritative revocation event sequence number. The target pair MUST resolve to the revoked Principal, ProducerIdentity, delegation, grant, resource/action permission, external recipient permission, Adapter capability registration or session/task/environment binding; the issuer MUST identify the authoritative event issuer, the domain and epoch the affected authorization generation, and the sequence number that event in that issuer's ordered domain stream.

Revocation becomes effective at the instant the authoritative event stream durably appends the event advancing the affected PermissionEpoch. This append is its effective linearization point; event creation, notification, subscriber receipt and TTL expiry are not. A consumer MUST treat the handle as applied only when its high-water mark for that exact policy domain+issuer is at least the handle epoch AND every event through that mark, including the identified sequence, is authenticated, complete and continuously applied without a gap. A numerically larger epoch from another issuer or domain MUST NOT satisfy this condition.

Every in-flight protected operation MUST carry authorization context identifying its own commit/disclosure linearization point and MUST recheck current policy decision, affected PermissionEpoch, revocation state and required ForgetFence immediately before that point. If it has not crossed that point and the new epoch denies it, it MUST abort without commit or disclosure. If it has crossed that point, the system MUST NOT claim retroactive withdrawal of committed mutations or disclosed bytes; it MUST stop subsequent work and disclosure, prevent further use of the revoked authority and record the race, handle, epoch and operation outcome.

### 12. Epoch high-water mark and mandatory recheck points

Each consumer MUST maintain a separate maximum continuously applied PermissionEpoch high-water mark keyed by exact policy domain+issuer. It represents the greatest epoch for which every preceding required event is authenticated, complete and applied in order, NOT the greatest epoch merely observed or received. The consumer MUST recheck its applicable high-water mark and continuity at all eight points: admission before accepting or starting protected work; canonical commit immediately before commit linearization; disclosure/final inference immediately before protected content, evidence, provenance or managed Memory crosses its disclosure/final-request point; cache read/write before reading cached ALLOW or protected results and before publishing/updating protected entries; lease reuse before any protected reuse; Adapter apply/reconnect before applying a managed region and before resuming after reconnect; export before each protected export/delivery disclosure; backup/restore before restored content enters serving state or becomes accessible.

A missing or incomplete event, sequence gap, issuer mismatch, unknown domain mapping or offline revocation state MUST put the affected domain+issuer high-water mark into `uncertain`. `uncertain` MUST block every protected operation regardless of cached decision, lease or credential age. While uncertain, consumers MUST stop protected reads, writes, commits, disclosure, export, delivery, cache reuse and Adapter application; obtain authoritative stream and policy state, authenticate and reconcile missing events, invalidate affected decisions/caches/leases and establish a continuous high-water mark before resuming. Timeout or an assumption that no revocation occurred MUST NOT clear uncertainty. Synchronous revalidation counts only when the authoritative issuer establishes the current decision and applicable epoch for the exact domain; inability to establish issuer identity or event completeness MUST fail closed. PermissionEpoch, ForgetFence and Adapter capability epoch MUST remain separate typed namespaces and MUST NOT be combined into a scalar, compared across namespaces or substituted for one another.

### 13. Delegation revocation and chain validation

Delegation MUST be deny-by-default and explicitly granted. A delegate MUST NOT exceed the intersection of the grantor's current authority, delegated actions, scopes, audience, purpose and time, and MUST NOT acquire ownership or data subject rights. Revoking a grantor's underlying authority MUST invalidate every directly or indirectly dependent delegation and descendant at the same affected PermissionEpoch. This cascade MUST occur through that epoch change, NOT through individually issued, received or applied descendant revocations; it is one epoch-wide invalidation. Further delegation MUST be denied unless `delegate` is explicitly granted. Delegation depth MUST have a finite configured maximum and cycles MUST be rejected.

Before every protected operation relying on delegation, the complete chain MUST establish all eight conditions for every entry: valid signature and authenticated issuer; correct audience; matching purpose; validity time covering the authorization point; current grantor authority and applicable PermissionEpoch; current revocation state of the entry and all ancestors; compliance with delegated actions and Scope restrictions; and compliance with maximum depth and absence of cycles. Unknown issuer, invalid signature, issuer mismatch, wrong audience, purpose mismatch, expired/not-yet-valid entry, revoked entry, unavailable chain, uncertain epoch or unverifiable ancestor MUST block the operation. A previous ALLOW MUST NOT establish chain validity. Every dependent descendant MUST be denied at the resulting epoch even if its individual expiry has not passed and no individual revocation event was received.

### 14. Decision cache and lease validity

**Phase 1 Stateless Authorization Gate (DECIDED):** Phase 1 MUST NOT enable cross-request authorization decision caching or decision leases, regardless of revocation binding; every protected request MUST be evaluated statelessly against the authoritative current policy, `PermissionEpoch`, and `ForgetFence` state. Implicit caching, silent fallback, or silent degradation to cached decisions is prohibited. Cross-request authorization decision caching and decision leases are deferred to Phase 2; when introduced in Phase 2, they MUST satisfy all twelve-dimension binding, invalidation, and epoch-continuity invariants below.

Every protected decision cache key MUST contain all twelve binding dimensions: authenticated Principal, authenticated ActorRef, action, resource identifier and class, ownership ScopeRef, applicability ScopeRef or complete applicable ScopeRef set, audience, purpose, environment, policy version, PermissionEpoch and ForgetFence version. Entries MUST NOT be shared across differing values; missing, ambiguous or unverified dimensions MUST prevent a protected hit.

A cached decision or lease MUST become invalid at the earliest of these eight events: decision expiry, credential expiry, delegation expiry, session expiry, policy validity end, ownership/applicability Scope binding invalidation, advancement of the applicable PermissionEpoch, or receipt of an applicable revocation event. The same rule MUST govern lease reuse; a lease MUST NOT extend its decision or survive invalidation of a bound dimension. PermissionEpoch advancement MUST invalidate decisions and leases bound to the prior affected epoch; receipt of an applicable revocation MUST immediately invalidate matching decisions, leases and protected cache entries without waiting for TTL or periodic refresh.

Cache reads MUST establish that the bound PermissionEpoch remains current and its high-water mark continuous; cache writes MUST establish the same before publication. Failure MUST cause bypass/invalidation and denial or synchronous reauthorization. TTL is only an upper lifetime bound, NOT proof of active authorization, absence of revocation or application of the current epoch. An unexpired TTL MUST NOT preserve a stale hit, compensate for uncertainty, extend an ALLOW or justify lease reuse.

### 15. Capability propagation and Break-glass boundary

Revocation MUST propagate through three independent paths: (1) Adapter capability registration revocation MUST advance H's applicable capability epoch and immediately quarantine the affected managed region; H MUST NOT apply/reapply snapshots under that capability, and reuse requires authenticated AdapterIdentity, current capability epoch, current PermissionEpoch, current ForgetFence and region reconciliation; an old capability epoch MUST NOT be accepted because a snapshot or lease remains available. (2) Authorization grant, revoke or policy change MUST advance the affected PermissionEpoch under its policy domain+issuer, invalidate decisions and leases bound to the prior epoch, and require reauthorization at each protected commit/disclosure point. (3) Cache entries MUST bind PermissionEpoch and ForgetFence version; an applicable revocation event or bound epoch advancement MUST immediately invalidate affected entries, and a protected hit MUST NOT continue because TTL remains. Capability epoch, PermissionEpoch and ForgetFence MUST remain independent; verification or advancement of one MUST NOT establish another's validity.

Break-glass is a separate, short-lived human/admin path and MUST NOT be treated as implicit superuser access or exemption from fail-closed requirements. Each authorization MUST satisfy all seven conditions: maximum duration of 15 minutes from recorded activation; a non-empty reason code; verifiable approval evidence; auditable activation, use, expiry and termination records; explicit restrictions on actions, resources, ownership/applicability scopes and audience; recording of the applicable PermissionEpoch at activation and checking its current validity at every protected operation; and automatic expiry at the maximum duration or any earlier bound credential, policy, session or scope expiry.

Break-glass MUST NOT authorize outside its explicit action/resource/Scope/audience bindings, bypass issuer verification, identity binding, epoch continuity, revocation checks, ForgetFence checks or any fail-closed condition. An unavailable policy authority, uncertain high-water mark or unverifiable revocation state MUST block protected Break-glass operations. Break-glass MUST NOT implicitly grant `delegate`, validate downstream delegation, or extend/reinstate revoked grantor authority; downstream delegation MUST independently satisfy Section 13. Break-glass MUST NOT be used for routine automation, scheduled jobs, background retries, ordinary Adapter operation or recurring service authorization. Automated operations MUST use independently verifiable Principal, scope and authorization; an expired Break-glass record MUST NOT be reused as standing permission.


<a id="credential-freshness-key-rollover-anti-replay"></a>
## 16. Credential freshness, key rollover and anti-replay

Every cryptographically authenticated protected request MUST be evaluated against a bounded evidence window and a single-use replay identity. The verification context MUST bind the issuer, authenticated Principal, credential ID, registered key ID/version, supported algorithm/version, audience, action/resource/Scope, signed time, not-before/expiry bounds and a nonce or unique request ID. Payload identity fields remain claims and cannot supply any of these bindings.

The canonical payload encoding, protected-header structure, signature envelope and exact signing-input byte construction are normative requirements defined by [the Principal/Actor authorization contract](principal-actor-and-authorization-contract.md#canonical-signed-payload-and-signature-envelope). This section consumes that contract and MUST NOT define an alternative serialization or signature format.

- **Freshness:** Owner I MUST define a finite maximum evidence age and permitted clock-skew bound for each credential class. A request passes only when its signed time is not beyond the allowed future skew, its credential is currently within not-before/expiry bounds, and its evidence age does not exceed the configured maximum. Missing bounds, stale/expired evidence, invalid timestamps or time beyond the future-skew bound MUST be denied. Trusted time or freshness-policy unavailability MUST fail closed. No universal numeric window is implied by this policy.
- **Key/algorithm version:** The verifier MUST accept only a registered key version and an explicitly supported algorithm version. Any overlap during rotation MUST have a registered start and end boundary. A retired key MAY be accepted only within that bounded overlap, only while not revoked, and only for credentials whose own validity window remains current. Unknown key versions, unsupported/deprecated algorithms, downgrade attempts and old-key credentials after the overlap end MUST be denied. Revocation takes precedence over overlap.
- **Revocation:** The verifier MUST establish current issuer/domain revocation state and its continuous PermissionEpoch/event high-water mark. A revoked credential/key, stale snapshot, missing event, sequence gap or unavailable revocation authority MUST deny the request regardless of credential signature validity, local TTL or prior ALLOW.
- **Anti-replay:** The nonce/request ID MUST be unique within its issuer/principal/audience/action binding and validity interval. First use MUST be atomically recorded before the protected action crosses its commit/disclosure point. Duplicate or expired values MUST be denied. Replay-state read/write failure or uncertain state MUST deny; it MUST NOT be treated as a cache miss or fresh request.
- **Service failure and recovery:** Verification timeout, service unavailability, malformed response or indeterminate result MUST deny protected operations across all boundaries. After recovery, a boundary MUST authenticate the verifier, reconcile authoritative trust and revocation state through a continuous high-water mark, invalidate stale decisions/leases/caches and reauthorize before resuming. It MUST NOT replay an earlier ALLOW or require manual deletion of stale state.

The contract freezes verification behavior and bounded old-key acceptance only. Automated key rotation, KMS scheduling/orchestration and transparent credential migration remain Phase 2 candidates.


<a id="mandatory-adversarial-rejection-cases-a10-2"></a>
### 17. Mandatory adversarial rejection cases (A10-2)

| Attack/request condition | Required verdict | Governing check |
|---|---|---|
| Signature is valid but the Principal has no grant for the requested action/resource/Scope | DENY | Identity-to-Authorization Binding |
| Credential or signing key is revoked | DENY | Current authoritative RevocationState / PermissionEpoch |
| Signed evidence is stale, expired or outside the permitted future clock skew | DENY | Evidence Freshness Window |
| A previously accepted nonce/request ID is replayed | DENY | Atomic Anti-Replay state |
| Signature uses an unsupported or deprecated algorithm | DENY | Registered Key/Algorithm Version policy |
| Credential uses a retired key after the registered overlap/grace boundary | DENY | Bounded legacy-key handling |

A revocation event that races an in-flight request MUST be checked again at the request's own commit/disclosure linearization point. If that point has not passed, the request aborts when the current epoch denies it; if it has passed, no retroactive rollback of disclosed bytes is claimed, but all subsequent protected work is stopped and the race is audited.
