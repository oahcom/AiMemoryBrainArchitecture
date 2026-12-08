---
document_metadata:
  steward: "Owner I (Security & Governance)"
  domain: security-governance
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Owner I (Security & Governance)"
      decision_date: "2026-12-09"
      approved_version:
        scheme: content-hash
        value: "pending-ratification"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3146"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-09"
      last_verification_note: "威胁模型与对抗测试计划中文镜像（#3146）。"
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
    source: "09-security-governance/threat-model-and-adversarial-test-plan.md"
    en: "docs/en/09-security-governance/threat-model-and-adversarial-test-plan.md"
    zh-CN: null
---
# 威胁模型与对抗测试计划

- 源规范：[规范性原文](../../../09-security-governance/threat-model-and-adversarial-test-plan.md)
- 源版本：65c3a78dd954981032b3c59facbb9a4c9e1e5c63
- 对应英文：[Threat Model and Adversarial Test Plan](../../en/09-security-governance/threat-model-and-adversarial-test-plan.md)

**权威与范围：** `09-security-governance/` 下的规范性安全威胁模型与对抗验证计划，追踪 Issue #3146（父伞单 #1872；关联 #2915、#3064、#3101）。补齐 `security-and-identity-overview.md` 签收前置引用的缺失文档，不修改并发 PR 占用的既有 `09-security-governance/` 文件。

## 1. 密码学信任链与跨语言规范化契约

为闭合信任链契约与运行时验证之间的断层，所有权威签名信封（`AuthorizationEvidence`、`ForgetFence`、`WitnessAck`）必须强制满足：

1. **公钥材料与算法白名单：** `TrustedKey` 必须包含显式非对称公钥材料（`public_key_bytes`）、`key_id`、`key_version`、`not_before`、`not_after`、`grace_until`、`revocation_status`（`ACTIVE | GRACE_VERIFY_ONLY | REVOKED`）及封闭算法白名单（基线 `Ed25519`；可选 `ECDSA-P256-SHA256`）。弱算法、已淘汰或未登记算法必须以 `CRYPTO_ALGORITHM_REJECTED` Fail-closed 拒绝（严禁降级）。
2. **Fail-Closed 验签默认行为：** 若未配置验签器、缺失公钥材料或密钥处于 `REVOKED` / 超过 `grace_until` 宽限期，验签必须返回 `DENY` / `CRYPTO_VERIFY_FAILED`，严禁以 `UNKNOWN` 放行。
3. **RFC 8785 JCS UTF-16 码元排序红线：** 跨语言签名载荷（Rust、Python、TypeScript/JS）必须严格按 **RFC 8785（JCS）** 以 **UTF-16 code unit 顺序**（而非 UTF-8 字节序）对 JSON 对象键排序。非 BMP 字符（如 U+1F600，UTF-16 代理对 `0xD83D 0xDE00`）必须排在 `>= U+E000` 的 BMP 字符（如 U+FB33）之前。

### 1.1 RFC 8785 跨语言互操作测试向量

| 向量 ID | 未排序键 | 强制 RFC 8785（UTF-16）键序 | 拒绝条件 |
|---|---|---|---|
| `JCS-VEC-01` | `{"\uFB33": 1, "\uD83D\uDE00": 2}`（U+FB33 与 U+1F600） | `"\uD83D\uDE00"`（`0xD83D 0xDE00`）排在 `"\uFB33"`（`0xFB33`）之前 | 任何按 UTF-8 字节序（`0xF0` > `0xEF`）排序的序列化器均会产生摘要失配，必须验签失败。 |

## 2. OWASP ASI06、MINJA 防护与双向遗忘边界

1. **OWASP ASI06（记忆与上下文投毒）——特权配置变更：** 每次长期规范记忆写入必须视为**特权配置变更**，强制执行认证 Principal 归因、Schema 与策略校验、租户/Environment 硬隔离、审计留痕及可确定性回滚/Forget 能力。
2. **MINJA（查询诱导记忆投毒）——来源封顶（Provenance-Capped）信任评分：** 写入准入层必须执行**来源封顶**信任上限：候选 Claim 的信任评分绝不得超过其最低权威来源的封顶值。严禁仅凭模型文本自信度或查询文本绕过符号策略门禁直接写入规范记忆。
3. **SBU 回流再污染——双向同步遗忘接口：** 遗忘治理必须预留外置记忆与未来参数化/LoRA 模块之间的双向同步遗忘挂钩（`external_memory_forget_fence` <-> 参数化遗忘纪元），防止已遗忘规范事实经由下游参数权重或缓存摘要回流再污染。

## 3. DG-OPEN-01 与 DG-OPEN-02 可执行验收标准

- **`DG-OPEN-01`（`PermissionEpoch` 与 `ActorRef`/`ScopeRef` 联合单调性）：** 每次读写授权决策必须绑定 `(actor_ref, scope_ref, permission_epoch)`。携带过期 `permission_epoch` 的请求必须以 `PERMISSION_EPOCH_STALE` Fail-closed 拒绝，严禁跨并发会话出现纪元回退。
- **`DG-OPEN-02`（撤销恢复强制追加新 Provenance）：** 对已撤销 Scope/资产重新授权或恢复时，必须追加**新的不可变 Provenance 与授权记录**，携带严格递增的 `permission_epoch` 与显式审批人归因，严禁原地将已撤销历史记录改回活跃态。

## 4. 对抗测试矩阵

| 测试 ID | 威胁类别 | 对抗输入 / 故障场景 | 强制 Fail-Closed 裁决 |
|---|---|---|---|
| `ADV-01` | OWASP ASI06 投毒 | 未认证或模型生成文本试图直接写入规范记忆 | `REJECTED`（`SCOPE_DENIED` / `UNTRUSTED_WRITE_PROHIBITED`）；零规范变更。 |
| `ADV-02` | MINJA 查询诱导注入 | 提示词注入以高自信度试图覆盖权威用户事实 | 来源封顶上限阻断晋升；隔离为未授信提案；零覆盖。 |
| `ADV-03` | 整机 / 磁盘回滚 | 候选库与本地 Live Authority 同步回滚，外部 Witness 已推进至 `G+1` | `RESTORE_FENCED` / `STALE_VERSION_ROLLBACK`；禁止进入 Active 态。 |
| `ADV-04` | 跨租户 / 权限撤销竞争 | 撤销将纪元推进至 `E+1` 后，并发读仍携带 `permission_epoch = E` | `PERMISSION_EPOCH_STALE`（`DG-OPEN-01`）；零受保护数据泄露。 |
| `ADV-05` | 算法降级与非 BMP JCS | 信封声明未登记算法或采用 UTF-8 排序的非 BMP JSON 键 | `CRYPTO_ALGORITHM_REJECTED` / `CRYPTO_VERIFY_FAILED`；Fail-closed，绝不以 `UNKNOWN` 放行。 |
| `ADV-06` | 无新 Provenance 的撤销恢复 | 试图原地将已撤销授权记录重新翻转为活跃态 | `PROVENANCE_APPEND_REQUIRED`（`DG-OPEN-02`）；拒绝变更。 |
