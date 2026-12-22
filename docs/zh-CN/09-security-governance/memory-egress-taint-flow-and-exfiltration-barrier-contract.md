---
document_metadata:
  steward: "Architecture Governance"
  domain: security-governance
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
      last_verification_note: null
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/memory-egress-taint-flow-and-exfiltration-barrier-contract.md"
    en: "docs/en/09-security-governance/memory-egress-taint-flow-and-exfiltration-barrier-contract.md"
    zh-CN: null
---

- Source: [Normative source specification](../../../09-security-governance/memory-egress-taint-flow-and-exfiltration-barrier-contract.md)
- Source revision: d4e6f08bd58e804b63890d45de5b7b16812e46c0

# 记忆出站污点流格、工具参数外泄屏障与跨作用域回写防火墙契约（SEC16-03）

## 1. 范围、权威性与零重叠边界
- **闭环目标**：本文件为 Stage 1 零碰撞规范契约，闭环 `SEC16-03`（`#3486`），定义确定性记忆出站污点流格、失败关闭工具参数外泄屏障、Markdown/URL 渲染净化器以及单调跨作用域回写防火墙。
- **延后 Stage 2 反向索引**：合并后反向索引将接入 `09-security-governance/security-and-identity-overview.md`。
- **零重叠边界**：不与 `SEC13-06`（`#3385`，写入态污点信封 / MCP TOFU 架构摘要）或 `SEC15-03`（`#3448`，写/检投毒防线与 Spotlighting）重叠。
- **责任人**：**Owner I**（安全与隔离，主责）；**Owner C**（代理集成）、**Owner H**（协议与出站网关）、**Owner G**（治理与策略引擎）。
- **绑定不变量**：`I-10`、`I-12`、`I-13`、`I-18`、`I-23`、`I-24`。

## 2. 记忆污点流格与标签（MemoryTaintLatticeAndLabel）
- **单一污点格 SSOT 投影声明（`#4462`）：** `SEC12-03`（`09-security-governance/memory-poisoning-taint-lattice-and-i12-isolation-contract.md`）是 5 级升序风险 `taint_class` 格（`verified_internal < user_direct < tool_untrusted < external_untrusted < quarantined`）的唯一规范 SSOT，而 `SEC13-06` `taint_origin` 承载正交溯源元数据。本契约的 3 级 `integrity_trust_class`（`UNTRUSTED_MEMORY_DATA < USER_DIRECT_INPUT < SYSTEM_POLICY`）是从 `SEC12-03` 到出口策略层的**无损投影**（`{tool_untrusted, external_untrusted, quarantined}` -> `UNTRUSTED_MEMORY_DATA`、`user_direct` -> `USER_DIRECT_INPUT`、`verified_internal` -> `SYSTEM_POLICY`），严禁重定义或反转 `SEC12-03`。
- 每条检索记忆与衍生回合产物均携带二维标签 `(confidentiality_scope_set, integrity_trust_class)`，其中 `integrity_trust_class` 满足严格全序：`UNTRUSTED_MEMORY_DATA < USER_DIRECT_INPUT < SYSTEM_POLICY`。
- **聚合语义**：任意由输入 `{x_1, ..., x_n}` 衍生的回合输出或工具调用 `T`，其合成标签必须（MUST）按 `L(T) = (Union(C(x_i)), min(I(x_i)))` 计算。
- **禁止自证安全（`I-12`、`I-18`）**：运行时策略引擎必须（MUST）忽略模型输出内部自声明的安全标记、信任声明或降密指令。

## 3. 出站工具参数策略门禁（EgressToolArgumentPolicyGate）
- 所有工具汇聚点必须（MUST）注册至四个封闭 `sink_risk_class` 等级之一：`READ_ONLY_LOCAL`、`SCOPED_MEMORY_WRITE`、`EXTERNAL_NETWORK_EGRESS`、`PRIVILEGED_EXECUTION`。未注册汇聚点默认失败关闭归类为 `PRIVILEGED_EXECUTION`。
- **失败关闭规则**：当 `L(T)` 包含 `UNTRUSTED_MEMORY_DATA` 或受限保密作用域并流向 `EXTERNAL_NETWORK_EGRESS` 或 `PRIVILEGED_EXECUTION` 时，门禁必须（MUST）返回 `DENY_FAIL_CLOSED`，除非满足其一：
  1. 存在已签名静态策略白名单明确授权该精确汇聚点与作用域转移；或
  2. 获得与 `argument_digest_sha256` 密码学绑定的新鲜主体确认（工具参数发生任意 1 字节变更即作废确认并中止执行）。

## 4. Markdown 与 URL 外泄净化器契约
- 在渲染或传输包含受污染记忆数据的模型输出前，出站净化器必须（MUST）剥离或中和：
  - 外部 Markdown 图片 `![...](...)` 与 Markdown 引用式链接定义；
  - 原始 HTML 媒体或主动拉取标签（`<img>`、`<audio>`、`<video>`、`<iframe>`、`<link>`）；
  - 非白名单 URL、未锚定查询参数外泄载荷、开放重定向链及客户端自动预取提示。

## 5. 跨作用域回写防火墙（CrossScopeWriteBackFirewall）
- 任何由受污染回合生成的记忆回写、蒸馏或摘要必须（MUST）满足 `target_scope_ref subseteq Intersection(AuthorizedOriginScopes)`。
- 回写过程的保密标签必须（MUST）单调不降级，且 `UNTRUSTED_MEMORY_DATA` 完整性污点必须（MUST）在摘要与衍生记忆产物中持续保留，除非经授权信任根显式重验证。

## 6. 可证伪验证门禁
- `GATE-SEC16-03-01`：验证 `L(T) = (Union(C(x_i)), min(I(x_i)))` 忽略模型自声明安全标签。
- `GATE-SEC16-03-02`：验证未注册工具汇聚点默认归类为 `PRIVILEGED_EXECUTION` 并在受污染输入下返回 `DENY_FAIL_CLOSED`。
- `GATE-SEC16-03-03`：验证工具参数发生 1 字节变更即令绑定 `argument_digest_sha256` 的主体确认失效并中止执行。
- `GATE-SEC16-03-04`：验证外部 Markdown 图片、引用链接及 HTML 媒体标签（`<img>`/`<audio>`/`<video>`/`<iframe>`/`<link>`）被阻断或剥离。
- `GATE-SEC16-03-05`：验证非白名单 URL、未锚定查询参数、开放重定向与自动预取提示被中和。
- `GATE-SEC16-03-06`：验证跨作用域回写拒绝越出 `Intersection(AuthorizedOriginScopes)` 的目标并在摘要中保留 `UNTRUSTED_MEMORY_DATA`。
