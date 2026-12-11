---
document_metadata:
  steward: "G — Memory Context"
  domain: memory-context
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    normative_status: Normative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: "06-memory-context/context-entry-scope-binding-and-commit-verification-contract.md"
    en: "docs/en/06-memory-context/context-entry-scope-binding-and-commit-verification-contract.md"
---

# ContextEntryVersion 作用域绑定与提交期验证契约

- 文档 ID：G-ENTRY-SCOPE-BINDING-001
- 状态：`DRAFT / CANDIDATE`（Issue `#1147`；`SPEC-DEFINED` / `IMPL-UNVERIFIED`；待独立 Owner 评审）
- Owner：G — Memory Context（协同 B、D、I 与 Storage）
- Umbrella：`#1870`（`U-06-CONTEXT`）
- 源规范：[06-memory-context/context-entry-scope-binding-and-commit-verification-contract.md](../../../06-memory-context/context-entry-scope-binding-and-commit-verification-contract.md)
- 源版本：1b5658668c8426fd195c07bba753ae07043049c5
- 对应英文：[ContextEntryVersion Scope Binding and Commit-Time Verification Contract](../../en/06-memory-context/context-entry-scope-binding-and-commit-verification-contract.md)

## 1. 范围、问题陈述与上游锚点

本配套规范在 Layer-06（`06-memory-context/`）内闭环 Issue `#1147`（`[MEMORY CONTEXT] Bind every ContextEntryVersion to the Context's authorized Scopes`）。既有设计草案仅在 `ContextCandidate` 上比对 `scope_refs` 与 `ContextIdentity.scope_refs` 的包含关系，遗留了四项结构性强制缺口：

1. `ContextChangeSet`（`AddEntry` / `ReplaceEntry`）接收的 `ContextEntryVersion` 未携带权威 Scope 绑定校验，直接构造结构体或反序列化即可绕过候选校验。
2. `commit_change_set()` 既未解析持久化 `ContextIdentity`，也未向 Owner D 解析源 `MemoryVersion`、`ClaimRevision`、`FactRevision` 或 `DerivedArtifactRevision` 记录以验证逐条 Entry 的 Scope 包含关系。
3. `ContextVersion.scope_fingerprint` 仅检查调用方传入的非空字符串，而未基于规范 `ContextIdentity.scope_refs` 与 Owner I 授权凭据执行确定性派生与校验。
4. `restore`、`replay` 与 Forget 遍历缺少与 `ContextSnapshotCanonicalization-V1` 联动的统一 fail-closed Scope 验证契约。

本规范严格对齐规范不变量 `I-05`、`I-07`、`I-08`、`I-09`、`I-10`、`I-13`、`I-16`、`I-17`、`I-19`、`I-20`、`I-23`、`I-24`，不新增任何不变量，不主张任何运行态实现证据（`SPEC-DEFINED` / `IMPL-UNVERIFIED`），且零物理运行态 crate 绑定。

为保持 `06-memory-context/context-versioning.md` §14.7 中已冻结的 V1 16 字段 `ContextEntryVersion`（`0x45`）规范化布局与固定 SHA-256 测试向量不被破坏，并与并行开放 PR 保持零文件碰撞，以下上游锚点的机械折回待并行 PR 合入后统一执行：

- `06-memory-context/context-versioning.md` §14.7（V1 16 字段 `ContextEntryVersion` 与 `scope_fingerprint` 提交期验证）
- `06-memory-context/context-version-contract-convergence.md` §2 与 §3（类型化不可变血缘与授权绑定）
- `06-memory-context/context-reconciliation.md` §9（restore、replay 与 Forget 遍历校验）

## 2. 权威边界与跨 Issue 协同

所有执行路径 MUST 维持严格的跨 Owner 权威隔离。调用方传入的 `scope_refs`、`scope_fingerprint` 或预构造 Entry 载荷均属不可信输入，MUST NEVER 建立 Owner D 规范 Scope 事实或 Owner I 授权权威。

| Owner / 层级 | 权威职责 | 显式禁止事项 |
| --- | --- | --- |
| **G — Memory Context** | 在 `AddEntry`、`ReplaceEntry`、`restore`、`replay` 与 Forget 消费全路径强制执行 Entry-to-Context Scope 包含校验、密封准入许可校验、确定性 `scope_fingerprint` 派生与 fail-closed 拒绝 | MUST NOT 伪造或推断 Owner D 源 Scope 事实，MUST NOT 签发或豁免 Owner I 授权凭据，MUST NOT 在任何校验失败时推进 Context head |
| **D — Canonical Memory** | 拥有精确不可变源版本（`MemoryVersionRef`、`ClaimRevisionRef`、`FactRevisionRef`、传递闭合的 `DerivedArtifactRevisionRef`）、其规范 `scope_refs` 及 `ForgetFence` / `Tombstone` 当前性的唯一权威 | MUST NOT 签发或校验 Owner I 授权凭据，也不得篡改 Context 版本状态 |
| **I — Identity & Governance** | 拥有 Scope 授权策略、Principal/Actor 评估、面向 `(context_id, ContextIdentity.scope_refs, operation, policy_epoch)` 的可验证授权凭据签发及撤销权威 | MUST NOT 重定义 G 快照规范化或 D 版本血缘 |
| **B — Domain Model** | 拥有规范 Scope 分类体系、Entity/Relation/Claim/Fact 领域语义与作用域包含规则 | MUST NOT 执行运行态提交持久化或绕过 D/I 校验 |
| **Storage** | 拥有持久化 `ContextIdentity` 存储、原子 Context head CAS 及防篡改 WAL/快照持久化 | MUST NOT 在 restore 或 replay 期间放宽 G/D/I Scope 包含或指纹谓词 |

### 2.1 跨 Issue 协同接口

| 关联 Issue / 契约 | 协同接口 |
| --- | --- |
| **`#1120`**（`context-version-contract-convergence.md` §2） | 每条 `ContextEntryVersion` 携带精确不可变的类型化源版本引用（`MemoryVersionRef`、`ClaimRevisionRef`、`FactRevisionRef`、`DerivedArtifactRevisionRef` 及传递上游闭包）。Scope 解析 MUST 解引用这些精确不可变版本，严禁使用可变 head 或渲染文本。 |
| **`#1142`**（`context-version-contract-convergence.md` §3） | `commit_change_set()` MUST 验证绑定至 `(context_id, canonical(ContextIdentity.scope_refs), operation, policy_epoch)` 的有效 Owner I 授权凭据，并将 `owner_i_auth_receipt_id` 绑定入 `scope_fingerprint`。 |
| **`#1144`**（持久化 Context 身份与 head） | `commit_change_set()`、`restore` 与 `replay` MUST 从持久化 Context 身份存储加载规范 `ContextIdentity.scope_refs`，严禁信任调用方传入的 Context 元数据；失败提交 MUST 保持持久化 Context head 不变。 |
| **`#3099`**（`G-COMPACTION-BACKREF-CAS-001` §3） | 读取期与对账期回溯命中 `ForgetFence` / `Tombstone` 时执行受控单条 `OMITTED` 降级（`FORGET_SUPPRESSED` / `TOMBSTONE_SUPPRESSED`）且不篡改历史 `snapshot_digest`；异常故障与 Scope 违规一律 fail-closed。 |

## 3. 在冻结 V1 16 字段 `ContextEntryVersion` 下实现不可伪造的 Scope 绑定

因 `context-versioning.md` §14.7 将 V1 `ContextEntryVersion`（`0x45`）冻结为精确 16 字段且严禁在 V1 线协议/快照元组中内联 `scope_refs`，Entry-to-Context Scope 绑定通过强制双层纵深防御契约实施，任何直接构造或反序列化均无法绕过：

1. **第一层 — 密封准入许可（`ScopeBoundEntryPermit`）**：
   - 正常准入管线只能通过模块私有的密封 `ScopeBoundEntryPermit` 构造 `ContextChangeSet` 条目；该许可仅在完成以下全部条件后签发：(a) 向 Owner D 解析全部类型化源版本引用；(b) 验证 `authoritative_source_scopes(entry) ⊆ ContextIdentity.scope_refs`（及精确 Owner I 策略资格）；(c) 将目标 `context_id`、`policy_epoch` 与精确不可变源版本 ID 绑定至许可。
   - `ScopeBoundEntryPermit` MUST NOT 暴露公开原始构造器或无约束反序列化构造器。
2. **第二层 — 提交期无条件权威复核**：
   - 即使 `ContextEntryVersion` 或 `ContextChangeSet` 在内存中直接构造、从线协议/存储字节反序列化或从日志重放，`commit_change_set()` 也 MUST 无条件向 Owner D 重新解析全部源版本引用，并相对持久化 `ContextIdentity.scope_refs` 重新校验 Scope 包含关系。
   - 任何缺少精确类型化源版本引用（`MISSING_ENTRY_LINEAGE` / `MISSING_REQUIRED_LINEAGE_REFERENCE`）、缺少有效 Owner D 权威解析或未通过 Scope 包含校验的条目，MUST 在任何 Context head CAS 尝试之前 fail-closed 拒绝（`UNVERIFIED_ENTRY_SCOPE_REJECTED` / `CROSS_SCOPE_ENTRY_REJECTED`）。

### 3.1 权威 Scope 包含谓词

对于持久化规范 Scope 集合为 $S_C = \text{canonical}(\text{ContextIdentity.scope\_refs})$（非空、按字典序排序、去重）的目标 Context，以及具备完整类型化源版本闭包 $R(e)$ 的每条候选/已提交条目 $e$：

1. 每个版本 $r \in R(e)$ MUST 在 Owner D 解析为存在且未损坏的不可变版本记录，并具有非空规范 Scope 集合 $S_D(r)$。
2. 在写路径（`AddEntry` / `ReplaceEntry`）上，每个版本 $r \in R(e)$ MUST 处于活跃状态且未被生效的 `ForgetFence` 或 `Tombstone` 阻断（否则 fail-closed 拒绝，返回 `SOURCE_FORGET_FENCE_BLOCKED` 或 `STALE_OR_MISSING_SOURCE_REVISION`）。
3. 每个版本 $r \in R(e)$ MUST 满足对目标 Context 的严格 Scope 包含：
   $$S_D(r) \neq \emptyset \quad \land \quad S_D(r) \subseteq S_C$$
   且 $S_D(r)$ 中的每个 Scope MUST 获得绑定于 `context_id` 与 `policy_epoch` 的 Owner I 授权凭据授权。
4. 若单条 Entry 聚合多个源版本（$|R(e)| > 1$），则 $R(e)$ 中的每一个版本都 MUST 独立满足 $S_D(r) \subseteq S_C$。混合作用域来源（例如在 Scope-A Context 中同时引用 Scope-A 与 Scope-B 版本）MUST 以 `MIXED_SCOPE_CONTAMINATION_REJECTED` 拒绝。
5. 部分重叠（$S_D(r) \cap S_C \neq \emptyset$ 但 $S_D(r) \not\subseteq S_C$）或不相交 Scope（$S_D(r) \cap S_C = \emptyset$）MUST 以 `PARTIAL_OR_UNRELATED_SCOPE_REJECTED` 或 `CROSS_SCOPE_ENTRY_REJECTED` 拒绝。

## 4. 确定性 `scope_fingerprint` 派生与 Owner I 授权凭据绑定

严禁仅凭非空字符串接受调用方传入的 `ContextVersion.scope_fingerprint`。每个已提交 `ContextVersion` MUST 绑定由 G 基于权威持久化状态确定性派生的 `scope_fingerprint`：

1. **逐条 Entry 权威 Scope 绑定摘要**（$d_e$）：
   对已提交 `ContextVersion` 中的每条 Entry $e$（按规范 `entry_id` 排序）：
   - 收集 $R(e)$ 中全部精确类型化源版本引用，按 `(authority_domain, ref_kind, source_object_id, revision_id)` 规范排序。
   - 收集每个 $r \in R(e)$ 对应的 Owner D 权威 Scope 集合 $S_D(r)$，规范排序并去重。
   - 计算 $d_e = \text{SHA-256}(\texttt{"AIMBA-ENTRY-SCOPE-BIND-V1"} \parallel \text{len\_prefixed}(e.\text{entry\_id}) \parallel \text{canonical\_refs}(R(e)) \parallel \text{canonical\_scopes}(R(e)))$。
2. **`ContextVersion.scope_fingerprint` 派生公式**：
   $$\text{scope\_fingerprint} = \text{SHA-256}\Big(\texttt{"AIMBA-CONTEXT-SCOPE-FP-V1"} \parallel \text{len\_prefixed}(\text{context\_id}) \parallel \text{canonical}(S_C) \parallel \text{policy\_epoch} \parallel \text{len\_prefixed}(\text{owner\_i\_auth\_receipt\_id}) \parallel \text{concat\_sorted}(d_e)\Big)$$
3. **提交期校验规则**：
   - `commit_change_set()` MUST 基于持久化 `ContextIdentity.scope_refs`、已验证的 Owner I 授权凭据（`#1142`）及 Owner D 逐条权威源 Scope 计算 `expected_scope_fingerprint`。
   - 若调用方提供 `scope_fingerprint` 字段，G MUST 与 `expected_scope_fingerprint` 执行常量时间逐字节比对；任何不一致 MUST 以 `FORGED_SCOPE_FINGERPRINT` fail-closed 拒绝，且零 Context head 变更。
   - 已提交 `ContextVersion` 元数据 MUST 持久化 `owner_i_auth_receipt_id`、`policy_epoch` 与计算得到的 `scope_fingerprint`，与不可变 `snapshot_digest`（`ContextSnapshotCanonicalization-V1`）并存。

## 5. 全生命周期统一强制执行（`AddEntry`、`ReplaceEntry`、`restore`、`replay` 与 Forget 遍历）

全部五条 Context 生命周期路径 MUST 强制执行相同的 Entry-to-Context Scope 不变量，严禁静默降级：

| 生命周期路径 | 强制校验步骤 | 失败处置与 Head 保证 |
| --- | --- | --- |
| **`AddEntry`** | 加载持久化 `ContextIdentity`（`#1144`）；校验 Owner I 授权凭据（`#1142`）；校验 `ScopeBoundEntryPermit`（如存在）并无条件在 Owner D 解析全部 $R(e)$；验证 $S_D(r) \subseteq S_C$ 与活跃未遗忘状态；派生/比对 `scope_fingerprint` | 返回强类型拒绝码并 fail-closed（`CROSS_SCOPE_ENTRY_REJECTED`、`MIXED_SCOPE_CONTAMINATION_REJECTED`、`PARTIAL_OR_UNRELATED_SCOPE_REJECTED`、`STALE_OR_MISSING_SOURCE_REVISION`、`SOURCE_FORGET_FENCE_BLOCKED`、`UNVERIFIED_ENTRY_SCOPE_REJECTED`、`FORGED_SCOPE_FINGERPRINT`）；**零 Context head 变更** |
| **`ReplaceEntry`** | 对替换条目执行全部 `AddEntry` 校验；校验被替换目标条目属于同一 `context_id`；对保留条目与替换条目重算并校验全版本 `scope_fingerprint` | 返回强类型拒绝码并 fail-closed；**零 Context head 变更** |
| **`restore`** | 加载持久化 `ContextIdentity`；校验存储 `snapshot_digest`（`ContextSnapshotCanonicalization-V1`）；在 Owner D 重新解析全部条目源版本；校验 $S_D(r) \subseteq S_C$ 并相对绑定 `owner_i_auth_receipt_id` 与 `policy_epoch` 重算校验 `scope_fingerprint` | 历史版本正常命中 `ForgetFence`/`Tombstone` -> 按 `G-COMPACTION-BACKREF-CAS-001` §3 执行单条受控 `OMITTED`（`FORGET_SUPPRESSED`/`TOMBSTONE_SUPPRESSED`）且不篡改历史 `snapshot_digest`；Scope 违规、伪造 `scope_fingerprint` 或存储/策略故障 -> **整版本 fail-closed 拒绝**（`SCOPE_INVARIANT_VIOLATION` / `FORGED_SCOPE_FINGERPRINT` / `DEPENDENCY_UNAVAILABLE` / `INVARIANT_FATAL`） |
| **`replay`** | 相对持久化 `ContextIdentity.scope_refs`、历史不可变 Owner D 版本 Scope 元数据及绑定 Owner I 凭据，确定性重放每条 WAL/事件日志中的 `AddEntry`/`ReplaceEntry`，并重算比对持久化 `scope_fingerprint` | 任何越界条目、缺失血缘或 `scope_fingerprint` 不一致立即中止重放并 fail-closed（`REPLAY_SCOPE_INVARIANT_VIOLATION`）；**Context head MUST NOT 推进** |
| **`Forget traversal`** | 沿已提交 `ContextEntryVersion` 的精确不可变源版本引用（`#1120`）与绑定逐条 Scope 摘要，对照 Owner D `ForgetFence` / `Tombstone` 游标遍历 | 在有效交付视图（`effective_delivery_digest`）中输出 `OMITTED`（`FORGET_SUPPRESSED`/`TOMBSTONE_SUPPRESSED`），入队异步对账生成后继 `ContextVersion`，保持历史 `snapshot_digest` 不变且零受保护载荷/存在性泄漏（`I-09`、`I-20`） |

## 6. 可证伪对抗一致性验证矩阵

任何声称满足 Issue `#1147` 的运行态实现 MUST 通过以下七项对抗验证门禁（在全部门禁产生可复现执行日志前，状态保持 `SPEC-DEFINED` / `IMPL-UNVERIFIED`）：

- **`Gate-1147-A`（跨作用域注入）**：在 Scope-A Context 上尝试使用严格属于 Scope-B 的有效 Owner D 源版本执行 `AddEntry` 与 `ReplaceEntry`。预期：100% 以 `CROSS_SCOPE_ENTRY_REJECTED` 拒绝；持久化 Context head 版本与 `snapshot_digest` 保持逐字节不变。
- **`Gate-1147-B`（混合作用域来源）**：尝试向 Scope-A Context 提交血缘同时包含 1 个 Scope-A 版本与 1 个 Scope-B 版本的条目。预期：100% 以 `MIXED_SCOPE_CONTAMINATION_REJECTED` 拒绝；持久化 Context head 不变。
- **`Gate-1147-C`（部分重叠或无关作用域）**：尝试向 `{Scope-A, Scope-B}` Context 提交 Owner D 权威 Scope 集合为 `{Scope-A, Scope-C}`（部分重叠）或 `{Scope-D}`（不相交）的条目。预期：100% 以 `PARTIAL_OR_UNRELATED_SCOPE_REJECTED` / `CROSS_SCOPE_ENTRY_REJECTED` 拒绝；持久化 Context head 不变。
- **`Gate-1147-D`（过期 / 失效 / 已遗忘源版本）**：尝试提交引用不存在、过期未提交、已 Tombstone 或被 `ForgetFence` 阻断的 Owner D 版本的条目。预期：100% 以 `STALE_OR_MISSING_SOURCE_REVISION` 或 `SOURCE_FORGET_FENCE_BLOCKED` 拒绝；持久化 Context head 不变。
- **`Gate-1147-E`（直接构造与反序列化绕过）**：绕过 `ContextCandidate` / `ScopeBoundEntryPermit`，在内存中直接构造原始 `ContextEntryVersion` 或反序列化原始 `ContextChangeSet` 载荷，注入 Scope-B 源版本或伪造调用方 `scope_refs`。预期：在 `commit_change_set()` 100% 以 `UNVERIFIED_ENTRY_SCOPE_REJECTED` 或 `CROSS_SCOPE_ENTRY_REJECTED` 拒绝；持久化 Context head 不变。
- **`Gate-1147-F`（伪造 `scope_fingerprint`）**：在合法 Scope-A 条目旁传入任意非空或篡改后的 `scope_fingerprint`（含来自其他 Context 或 epoch 的合法格式 64 位十六进制 SHA-256）。预期：100% 以 `FORGED_SCOPE_FINGERPRINT` 拒绝；持久化 Context head 不变。
- **`Gate-1147-G`（Restore、Replay 与 Forget 遍历验证）**：(1) 向快照/WAL 夹具注入篡改的跨作用域条目或被修改的 `scope_fingerprint` 并运行 `restore` 与 `replay` -> 100% fail-closed 拒绝且零 head 推进；(2) 对 N 条经 Scope 验证的条目中的 1 条触发 Owner D `ForgetFence`/`Tombstone` -> `restore` 与 Forget 遍历仅抑制受影响条目（`FORGET_SUPPRESSED`/`TOMBSTONE_SUPPRESSED`），保持历史 `snapshot_digest` 不变，其余 N-1 条保持可读。
