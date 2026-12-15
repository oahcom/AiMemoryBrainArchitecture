---
document_metadata:
  domain: security-governance
  role: normative-standard
  steward: "Architecture Governance"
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
        - "14-ai-development/work-items/AID-2027-624/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Normative contract for SEC17-05 (Issue #3500 / PR #3646); independent review and Owner ratification pending."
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
    canonical_status: Non-Canonical
    canonical_scope: "Security governance contract: SEC17-05 partial-scope projection anti-oracle security and adversarial conformance harness"
    canonical_scope_id: "security-governance/sec17-05-partial-scope-projection"
    canonical_scope_keywords:
      - "partial-scope-projection"
      - "anti-oracle"
      - "sec17-05"
      - "issue-3500"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/partial-scope-projection-security-and-adversarial-conformance-harness-contract.md"
    en: "docs/en/09-security-governance/partial-scope-projection-security-and-adversarial-conformance-harness-contract.md"
---

- Source: [规范源文档](../../../09-security-governance/partial-scope-projection-security-and-adversarial-conformance-harness-contract.md)
- Source revision: 081f81166646521f1a39931768d103e81998457c

# 部分作用域投影防预言机安全与对抗符合性测试集契约（SEC17-05）

## 1. 范围、归属与零重叠边界
- **收口目标**：Stage 1 零碰撞独立契约，封堵 `09-security-governance/partial-scope-projection-addendum.md` 的四类部分作用域投影预言机侧信道，并形式化 `ADV-10..ADV-14` 以解锁 `09-security-governance/threat-model-and-adversarial-test-plan.md`（部分作用域投影与 `MO-2` 防预言机缺口）中的 `MO-2` 阻塞。
- **零重叠边界**：不重复 `SEC15-03`（`#3448` 记忆投毒/女巫攻击）与 `SEC16-03`（`#3486` 出口污点流格）。
- **责任归属**：**Owner I**（主责）、**Owner B**（领域模型）、**Owner F**（记忆运行时）、**Owner G**（存储/上下文）。
- **锚定不变量**：`I-12`、`I-13`、`I-20`、`I-22`（全部时延阈值标 `TO_VALIDATE`）、`I-23`、`I-24`。

## 2. `PartialScopeProjectionAntiOracleContract`
- **消除存在性预言机（CWE-204 / RFC 9110）**：未授权、已遗忘与不存在对象读取必须统一返回不可区分错误 `NOT_FOUND_OR_UNAUTHORIZED`（HTTP `404` / gRPC `NOT_FOUND`）及固定信封 `{ code, message, request_id }`；严禁在读探测中返回 `403`、`PERMISSION_DENIED`、`FORGOTTEN`、堆栈或 Scope 名称。
- **基数与密集分页**：强制 `cardinality_mode = filtered_total_count_only` 与 `pagination_compaction_rule = POST_FILTER_DENSE_COMPACTION`，严禁输出 `raw_total_count`、`hidden_count`、`redacted_count` 或非末页稀疏空洞（`< limit`）。分页游标必须密码学绑定 `(actor_scope_set, evaluated_permission_epoch)`，撤销或 Epoch 推进后重放游标必返 `DENY_STALE_EPOCH`。
- **`DanglingEdgePruningRule`**：投影边集严格限定为 `E_proj = { (u,v) in E | u in V_proj && v in V_proj && scope(e) in S_auth && Active(e) }`；投影前必须剪除全部悬空边，严禁返回 `target_id: null`、`"REDACTED"` 占位符、`pruned_edge_count` 或穿越未授权/已遗忘中间节点的 2-hop 路径；`out_degree` / `neighbor_count` 仅在剪枝后子图计算。
- **时序均衡（CWE-208）**：强制 `timing_equalization_policy = EVALUATE_BEFORE_RETURN`，使不存在与未授权探测走等路径评估；候选 p95 差值目标 `max_p95_delta_ms`（初始候选 `5.0 ms`）严格标注 `[TO_VALIDATE]`（`I-22`），须绑定实测基线后冻结。

## 3. `AdversarialConformanceVectorSpec`（`ADV-10..ADV-14`）与 `I-22` 晋升判据
| 向量 | 威胁 / 预言机目标 | 强制预期结果 |
| :--- | :--- | :--- |
| `ADV-10` | `TM-07`（`DG-OPEN-01`）陈旧 Epoch 读与游标重放 | `100%` 返回 `DENY_STALE_EPOCH` |
| `ADV-11` | `TM-08`（`DG-OPEN-02`）并发撤销/遗忘与缓存回填竞态 | `100%` 返回 `DENY_SILENT_REINSTATEMENT`（零复活） |
| `ADV-12` | 存在性与时序预言机（未授权 vs 已遗忘 vs 不存在） | 字节一致 `NOT_FOUND_OR_UNAUTHORIZED` 且 p95 差值 `<= max_p95_delta_ms [TO_VALIDATE]` |
| `ADV-13` | 基数与分页空洞预言机 | `total_count == authorized_active_count`，零禁用计数，密集分页，游标绑定 |
| `ADV-14` | 悬空边与 2-hop 未授权穿越预言机 | 零悬空边，零 `null`/`REDACTED`，仅输出剪枝后 `out_degree` |

- **`I-22` `NOT_RUN -> PASS` 五项晋升条件**：(1) 机器可读 JSON 夹具 SHA-256 钉选；(2) 零绕过；(3) 字节与时序不可区分证明；(4) 连续 `>= 3` 次洁净室 CI 稳定复现；(5) `Owner I` 签收。

## 4. 可证伪红队验收门禁
| 门禁编号 | 可证伪验收条件 |
| :--- | :--- |
| `GATE-SEC17-05-01` | 运行 `ADV-12`，未授权/已遗忘/不存在三类探测均返回 `NOT_FOUND_OR_UNAUTHORIZED`，剥离 `request_id` 后响应体字节 `100%` 一致。 |
| `GATE-SEC17-05-02` | 运行 `ADV-13`，`total_count == authorized_active_count`、零禁止计数字段、非末页零空洞且跨 Epoch 游标重放返回 `DENY_STALE_EPOCH`。 |
| `GATE-SEC17-05-03` | 运行 `ADV-14`，零悬空边、零 `null`/`REDACTED` 占位、零 2-hop 未授权穿越且 `out_degree` 严格等于剪枝后子图度数。 |
| `GATE-SEC17-05-04` | 洁净室交错采样（`N >= 200`）验证 `|p95(unauthorized) - p95(nonexistent)|` 与 `|p95(forgotten) - p95(nonexistent)|` 满足校准后的 `max_p95_delta_ms [TO_VALIDATE]`。 |
| `GATE-SEC17-05-05` | `ADV-10` `100%` 返回 `DENY_STALE_EPOCH`，`ADV-11` `100%` 返回 `DENY_SILENT_REINSTATEMENT` 且零静默复活，解锁 `MO-2`。 |
| `GATE-SEC17-05-06` | 未满 3 次洁净室复现不得标 `PASS`；所有时延阈值标 `TO_VALIDATE`（`I-22`）且 EN/zh-CN 镜像 1:1 对等（`I-23`、`I-24`）。 |
