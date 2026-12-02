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

# 任务：按 Owner 裁决 2026-12-01（裁决 2 + 裁决 3）产出文档替换块

你是仓库 `oahcom/AiMemoryBrainArchitecture` 的文档裁决执行会话。只产出**可直接落盘的 Markdown 正文块**，不要解释、不要建议、不要提问、不要复述本提示。

## 权威依据（原文）

裁决 2：Phase 1 唯一 `DECIDED` 协议基线锁定为 **BMCP 1.2.17**（`#2062`、`#1999`）。现有文档中超出 `1.2.17` 的 `1.3.0` 特性统一降标/归类为 **Phase 2 演进项**，不得阻塞 Phase 1 基线冻结与合入。

裁决 3：
- Reinstatement：Phase 1 **禁止静默恢复**；如需恢复，必须作为带有新 provenance 的新 Revision/Claim 追加（严格 append-only），不得原地复活旧对象。
- ActorRef / ScopeRef & Epoch：以 `crates/memory-domain` 与 `crates/memory-authorization` 已合入的强类型 `ActorRef` / `ScopeRef` 及单调 Epoch 校验为权威基准，将 `09-security-governance` 对应条目由 `CANDIDATE`/`OPEN` 升格为 **`DECIDED`**；外部身份联邦 / 密钥轮换等细节标 **`CANDIDATE (Phase-2)`**。

Owner 追加裁定（必须逐条落进正文）：
1. **`ScopeKind` 是封闭 8 类枚举**（User / Project / Agent / Agent Instance / Task / Session / Environment / System）。**不新增 `Tenant` 种类**：tenant 身份由 **Environment Scope 的 tenant 字段**（`tenant_or_project_scope_id`）承载。实现不得引入规范外种类；`ScopeKind::Tenant` 必须回退。
2. **required dimensions 必须由 action/resource class 显式声明**，**不得**从 required scope 集合推导（推导会产生「漏放 Environment scope → 该维度不被要求 → 缺维放行」的漏洞）。缺失或歧义一律 DENY。
3. **binding 必须携带 provenance 与 validity**；未认证来源的 scope 声明一律 **DENY**。

## 写作约束

- 状态词只用仓库既有写法：`DECIDED`、`CANDIDATE`、`CANDIDATE (Phase-2)`、`OPEN`、`TO_VALIDATE`、`NOT_DECIDED`。不要自创状态词。
- 英文块：规范英语，祈使/规范语气（MUST / MUST NOT），与既有文档同风格。
- 中文块：规范中文，术语与既有中文镜像一致（Scope 类型、维度、绑定、来源、有效性、撤销、恢复）。
- 不得改动版本号相关的其它声明；不得提到"Owner 真人签署""契约冻结"以外的授权升级。
- 每块**只**包含替换后的正文，不要加围栏之外的标题或说明。

## 输出格式（严格照此，缺一块即失败）

对每个块输出：

```
<<<BLOCK <ID>>>
<该块的完整替换正文>
<<<END>>>
```

块之间的说明文字一律不要。

---

## 待产出块

### B1-EN —— 文件 `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md`（英文部分第 1 节）

替换这三行（原文）：

```
- Document name: Owner Snapshot Namespace and Fence Currentness Contract
- Version: 1.3.0 (CANDIDATE)
- Status: Decisions made, **implementation unverified**, **no consistency run executed**.
```

要求：保留 `Document name` 行；把版本/状态改写为：Phase 1 唯一 DECIDED 协议基线是 BMCP 1.2.17（`#2062`、`#1999`）；本文档承载的 1.3.0 修订（NFKC 规范化流水线、段落级 trim 顺序、百分号等价范围、兼容派生斜线拒绝）属于 Phase 2 演进项，不阻塞 Phase 1 基线冻结；实现与一致性仍未验证。

### B2-ZH —— 同一文件（中文部分第 1 节）

替换这三行（原文）：

```
- 文档名：Owner Snapshot Namespace and Fence Currentness Contract
- 版本：1.3.0（CANDIDATE）
- 状态：决定已作出、**实现未验证**、**未执行任何一致性运行**。
```

要求同 B1，中文表述。

### B3-EN —— 文件 `09-security-governance/principal-actor-and-authorization-contract.md` 头部状态

替换这三行（原文）：

```
- Owner: Session I
- Status: **CANDIDATE semantic contract; joint approval required from B/H and Architecture Governance**
- Related: INT-P0-02, INT-P1-03, INT-P1-04, INT-X-03, INT-X-06.
```

要求：保留 Owner 与 Related 行；状态改为 Phase 1 `DECIDED`，覆盖三项：`ActorRef` / `ScopeRef` 强类型与引用语义以 `crates/memory-domain`、`crates/memory-authorization` 已合入实现为权威基准；单调 `PermissionEpoch` 校验；授权判定必须使用当前有效 epoch（禁止被旧 epoch、过期授权、本地缓存覆盖）。并补一条：外部身份联邦、凭证格式、密钥轮换、跨域信任与部署一致性 SLA 属 `CANDIDATE (Phase-2)`，不阻塞 Phase 1。用 3–5 条 `-` 列表表达。

### B4-EN —— 同一文件 §2 的两段

替换第一段（原文）：

```
Not every operation requires every dimension. Each action/resource class declares required dimensions. Missing required dimension is DENY/INDETERMINATE, never a wildcard.
```

改为 `**DECIDED:**` 开头的规范段落，明确：required dimensions 由 action/resource class **显式声明**；**不得**由 required scope 集合、target 构造参数或调用方传入的 scope 列表推导；声明为 environment-dependent 的资源类必须包含 `environment` 维度；缺失、未声明或歧义一律 DENY/INDETERMINATE，绝不作通配。

替换第二段（原文）：

```
The tuple is a set of typed bindings with provenance and validity, not a positional wire schema. Environment must be bound whenever a Memory, Event, action or query is environment-dependent. An environment label supplied only in free text is insufficient.
```

改为 `**DECIDED:**` 开头的规范段落，明确：元组是带 provenance 与 validity 的强类型绑定集合，不是位置化 wire schema；每个绑定必须记录其认证来源（authenticated tenant membership / authenticated subject / registered project membership / registered Agent Principal / workload credential / task issuance / session binding / environment registry）；未认证来源的 scope 声明一律 DENY，payload 自报身份只是待比对的声明；validity 以权威注册表的 active/suspended/closed/revoked 状态为准，无法确认有效性即 DENY；`tenant` 维度取值来自 Environment Scope 的 tenant 字段，`ScopeKind` 不新增种类。

### B5-EN —— 同一文件 §8 三条 OPEN

替换这四条（原文）：

```
- **OPEN INT-P0-02:** B/I/H must jointly approve typed ScopeRef and authenticated principal binding; B owns domain reference semantics, I policy, H transport binding.
- **OPEN INT-P1-03:** C's producer/event identity and environment semantics require H/I binding and E ingestion conformance.
- **OPEN:** exact issuer federation, credential format, key management, epoch partitioning and consistency SLA require security engineering and deployment threat assessment.
- **OPEN:** B's typed ActorRef/ScopeRef details are candidate and must be reconciled before public schema freeze.
```

保留 `INT-P1-03` 原样；把 `INT-P0-02` 改为 `DECIDED`（Phase 1 类型与授权语义，权威基准见 B3）；把两条 `OPEN` 合并为一条 `CANDIDATE (Phase-2)`（外部 issuer 联邦、凭证格式、密钥轮换与 KMS、epoch 分区、跨域信任、一致性 SLA，待安全工程与部署威胁评估；不阻塞 Phase 1）。

### B6-EN —— 同一文件 "Phase 3 targeted remediation" 小节状态行

替换（原文）：

```
**Status: CANDIDATE security semantics; INT-P0-02 remains OPEN pending B typed-reference and H transport alignment.**
```

要求：改为 `**Status: DECIDED (Phase 1) for authenticated identity binding, scope-binding provenance and PermissionEpoch invalidation; CANDIDATE (Phase-2) for external issuer federation and key rotation.**` 后接 2–3 句说明其与本文件 B3/B4 的同一权威基准，且不再把 Phase 1 类型语义列为待协调项。

### B7-EN —— 文件 `09-security-governance/scope-and-revocation-policy.md` 状态行

替换（原文）：

```
- Status: **CANDIDATE policy; end-to-end enforcement proof OPEN**
```

要求：改为 Phase 1 `DECIDED`（撤销语义、PermissionEpoch 单调推进与传播、边界重新授权矩阵、禁止静默恢复），并注明外部接收方证明与端到端执行证据仍为 `OPEN`（不改变 `DECIDED` 语义）。

### B8-EN —— 同一文件新增 §4.3（插在 `### 4.2 Leases` 小节末尾之后、`## 5. Boundary-specific rules` 之前）

产出一个小节，标题 `### 4.3 Reinstatement after revocation`，写死：

1. Phase 1 **禁止静默恢复**：撤销生效后，不得通过改写既有对象的 status、复用旧标识、把 `revoked`/`closed` 改回 `active`、清空撤销时间戳、或重放旧 decision/lease/cache 来恢复权限或数据可用性。
2. 恢复只有一种合法形态：**追加**一个新 Revision / Claim / grant，携带新的 provenance（新的 actor、时间、理由、审批证据与 policy version）与新的 epoch；旧对象保持不可变的历史事实，仅状态语义指向后继。
3. 严格 append-only：历史不可重写；恢复产生的后继必须能与被撤销的前驱区分，审计可同时看到"曾撤销"与"新追加"。
4. 撤销后重新授权的授予不等于恢复旧授权：新 grant 是独立对象，具有独立 id、独立 epoch 与独立有效期。
5. 无法证明恢复来源有效即为 DENY。

### B9-EN —— 文件 `09-security-governance/security-and-identity-overview.md` 状态行 + 状态表

替换状态行（原文）：

```
- Status: **CANDIDATE architecture policy; not an approved production security policy or implementation certification**
```

改为：Phase 1 已 `DECIDED` 的部分（Principal / ActorRef / ScopeRef 强类型与绑定来源、PermissionEpoch 单调校验与失效、撤销语义与禁止静默恢复）与仍为 `CANDIDATE (Phase-2)` 的部分（外部 issuer 联邦、密钥轮换与 KMS、跨域信任、部署一致性 SLA）；仍非生产安全策略或实现认证。

替换表格四行（原文）：

```
| Principal / ActorRef / ProducerIdentity | Define authenticated subject and provenance chain | CANDIDATE; I + H + B |
| Ownership vs applicability Scope | Preserve B's domain distinction; authorization remains separate | CANDIDATE; B + I |
| Permission decision / epoch | Versioned, expiring, audience-bound decision; deny on stale epoch | CANDIDATE; I |
| Reauthorization points | Required at ingress through final inference boundary | CANDIDATE; all boundary owners |
```

改为：前两行与第三行的"权限判定 / epoch"标 `DECIDED (Phase 1)`（权威基准：`crates/memory-domain`、`crates/memory-authorization` 已合入强类型与单调 epoch 校验）；"Reauthorization points" 保持 `DECIDED (Phase 1)` 并要求 required dimensions 显式声明；新增一行 `External issuer federation / key rotation | ... | CANDIDATE (Phase-2); I`。

### B10-EN —— 文件 `02-domain-model/scope-and-permission-model.md` §3 表后段落

替换（原文）：

```
Not every object needs every dimension. It must bind all dimensions necessary to disambiguate ownership and meaning. Environment-specific claims/events explicitly include Environment Scope.
```

要求：分两点写死。第一点：`ScopeKind` 是**封闭枚举**，就是上表 8 类；实现不得引入规范外种类（含 `Tenant`），种类扩充必须走 schema/版本兼容流程。第二点：**tenant 不是 Scope 种类**，tenant 身份由 Environment Scope 的 tenant 字段（`tenant_or_project_scope_id`）承载，因此 tenant 隔离通过 Environment Scope 表达；第三点：对象必须绑定足以消歧所有权与含义的维度，环境相关 Claim/Event 显式带 Environment Scope；无法确定必需维度即拒绝。

### B11-EN —— 同一文件 §5 组合规则之后新增一段（`**CANDIDATE default rules:**` 列表后）

产出 `**DECIDED:**` 段落，写死三条：required dimensions 由 action/resource class 显式声明，不得由 scope 集合推导；scope 绑定必须携带 provenance 与 validity；未认证来源的 scope 声明一律 DENY，且 payload 自报不能替代认证。

### B12-EN —— 同一文件 §14 末尾

替换（原文）：

```
- **CANDIDATE:** default-deny with explicit sharing grants and policy obligations.
```

改为 `- **DECIDED:** default-deny with explicit sharing grants and policy obligations; closed scope-kind enumeration; declared required dimensions; binding provenance and validity with DENY on unauthenticated scope claims.`

### B13-EN —— 文件 `02-domain-model/lifecycle-model.md` `### Archived → Active` 小节

替换（原文）：

```
### Archived → Active
Requires explicit restore authorization, revalidation of scope/evidence/currentness, and new version or lifecycle event. No silent reactivation.
```

要求：保留首句要求，并把"No silent reactivation"扩写为 Phase 1 规范：禁止静默恢复（不得改写旧对象的 status、不得复用旧标识、不得清空撤销/遗忘痕迹）；恢复必须以**新 Revision 携带新 provenance** 的形式追加，历史 append-only；`Forgotten` 终态不得恢复为任何其它状态（只能新建 Memory 身份与 provenance）。

### B14-EN —— 同一文件 §12

替换（原文）：

```
- **OPEN:** Archived restore requirements.
```

改为 `- **DECIDED (Phase 1):** Archived restore is an append of a new Revision with new provenance; silent reinstatement of a revoked, closed or forgotten object is prohibited.`（`OPEN` 仅保留物理擦除与备份到期，不在本块内改动。）

### Z1–Z14 —— 上述各块的中文镜像文本

对 `B1`…`B14` 中的 **Z 类**，只需产出两块中文：`Z1`（对应 B1/B2 的 09 中文摘要要点，1 条要点即可）、`Z2`（`02-domain-model/scope-and-permission-model.md` 中文 §3 段落替换）、`Z3`（同文件中文 §5 新增段落）、`Z4`（`lifecycle-model.md` 中文 `### Archived → Active` 小节替换）、`Z5`（`09-security-governance/scope-and-revocation-policy.md` 中文摘要中新增的撤销/恢复要点，1–2 条）、`Z6`（`security-and-identity-overview.md` 中文摘要中新增状态要点，1–2 条）、`Z7`（`principal-actor-and-authorization-contract.md` 中文摘要中新增状态要点，2–3 条）。

注意：`Z2`、`Z3`、`Z4` 是**整段中文正文替换**（`02-domain-model` 中文镜像为完整中文翻译，不是摘要）。`Z1`、`Z5`、`Z6`、`Z7` 是中文镜像摘要区里的 `-` 要点。

块 ID 用 `Z1`…`Z7`。
