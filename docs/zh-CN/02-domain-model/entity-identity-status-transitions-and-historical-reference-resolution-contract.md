---
document_metadata:
  domain: domain-model
  role: design-specification
  steward: "Owner B (Primary, Domain Model); Owner D/I (Cross-Domain Co-Review)"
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
        - "14-ai-development/work-items/AID-2027-1066/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Issue #1167 的 Stage 1 候选架构契约；待 Owner B/D/I 联合裁定。"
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
    canonical_scope: "entity-identity-status-transitions-and-historical-reference-resolution-contract"
    canonical_scope_id: "domain-model/entity-identity-status-transitions-and-historical-reference-resolution-contract"
    canonical_scope_keywords:
      - "entity-identity-status"
      - "status-transitions"
      - "historical-reference-resolution"
      - "issue-1167"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "02-domain-model/entity-identity-status-transitions-and-historical-reference-resolution-contract.md"
    en: "docs/en/02-domain-model/entity-identity-status-transitions-and-historical-reference-resolution-contract.md"
---

# Entity 身份状态迁移与历史引用解析契约

> 原文：`02-domain-model/entity-identity-status-transitions-and-historical-reference-resolution-contract.md` · Source revision: `deacfe10b849b710b814c1e3f0e2074bb0eab5d4`

- 负责人：Owner B（主责，领域模型）；Owner D（Memory Brain 权威提交）与 Owner I（鉴权与 Scope）联合评审。
- 状态：**CANDIDATE（Stage 1 纯架构契约）** — 关联 Issue `#1167`；约束不变量 `I-04`、`I-05`、`I-13`、`I-14`、`I-16`、`I-23`、`I-24`。
- 基线锚点：`02-domain-model/core-entities.md`（§6）、`02-domain-model/phase-2-domain-extension.md`（§3.3）、`02-domain-model/claim-identity-classification-and-entity-merge-split-lineage-contract.md`（`CM19-02`）、`02-domain-model/resolution-lifecycle-and-typed-identity-contract.md`（`CM15-01`）。

## 1. 范围、对齐与权责边界

本 Stage 1 契约针对 Issue `#1167` 定义 `Entity.identity_status`（`provisional`、`resolved`、`merged`、`split`、`retired`）的规范状态机、迁移守卫、查询服务语义、恢复（reinstatement）规则以及历史引用与当前身份解析契约。本契约将 Owner B 的实体模型及相关身份议题（`#1108` 拆分引用分配、`#1112` 基础实体扩展绑定、`#1115` 别名 Scope/时间语义、`#1116` 身份证据与 profile 版本绑定）与 `CM19-02` 重定向谱系及 `CM15-01` `TypedObjectRef` / `ResolutionRecord` 对齐，不重复既有契约且不修改运行时代码（`rust-impl-out-of-scope`）。

- **权责划分**：Owner B 拥有状态分类、迁移不变量与服务语义；Owner D 拥有权威提交执行、重定向/拆分记录持久化及引用迁移协调；Owner I 拥有 Scope/Permission 授权证明（`I-13`）。

## 2. 允许与禁止的 `identity_status` 迁移

每个 `Entity` 必须（MUST）持有 `{provisional, resolved, merged, split, retired}` 中的唯一 `identity_status`。状态迁移必须（MUST）以仅追加方式通过不可变迁移/谱系记录落盘；严禁（MUST NOT）就地覆盖状态或静默回滚（`I-04`、`I-14`）。

| 源状态 | 允许目标状态 | 必需守卫与证据 | 禁止目标状态 |
| --- | --- | --- | --- |
| `provisional` | `resolved`、`retired` | 非空 `identity_evidence_refs`、`reason_code`、`decided_by_actor`、Owner I `AuthorizationDecisionRef`；迁往 `resolved` 需 `ResolutionRecord`（`ACCEPTED`） | `merged`、`split`（必须（MUST）先完成解析再合并/拆分） |
| `resolved` | `merged`、`split`、`retired` | `identity_evidence_refs`、`reason_code`、`decided_by_actor`、Owner I `AuthorizationDecisionRef`（跨 Scope 需双侧授权）、Owner D `EntityRedirectRecord` / 拆分分区记录 | `provisional`（禁止降级） |
| `merged` | 无（终态） | 终态源身份；目标解析遵循 `EntityRedirectRecord` | `provisional`、`resolved`、`split`、`retired` |
| `split` | 无（终态） | 终态前驱身份；后继身份记录于拆分分区清单（`#1108`） | `provisional`、`resolved`、`merged`、`retired` |
| `retired` | 无（终态） | 终态退役身份；保留供审计与历史查询 | `provisional`、`resolved`、`merged`、`split` |

## 3. 服务语义、历史与当前解析及恢复规则

1. **服务隔离**：消费者严禁（MUST NOT）将 `merged`、`split` 或 `retired` 身份静默当作普通 `resolved` 身份处理。面向权威当前实体的查询必须（MUST）默认排除 `provisional` 实体，除非调用方显式设置 `include_provisional: true` 并自行承担未验证身份风险。
2. **历史引用（不可变）**：指向 `provisional`、`merged`、`split` 或 `retired` `entity_id` 的历史 `ClaimRevisionRef` 与 `TypedObjectRef` 记录必须（MUST）保持字节不可变，严禁（MUST NOT）就地改写（`I-04`、`I-05`）。时间点历史查询必须（MUST）返回查询切面时刻所引用的精确身份状态。
3. **当前身份解析**：
   - 对 `merged` 身份，当前身份解析必须（MUST）沿仅追加 `EntityRedirectRecord` 链追踪（受 `CM19-02` `max_redirect_hops` 上限与无环约束），并同时返回解析后的当前目标 `TypedObjectRef` 与可审计重定向谱系。
   - 对 `split` 身份，当前身份解析严禁（MUST NOT）启发式挑选后继或静默重分配依赖引用（`#1108`）；必须（MUST）返回 `SPLIT_PARTITIONED` 及显式后继 `TypedObjectRef[]` 列表与受治理的分配引用。
   - 对 `retired` 身份，当前身份解析必须（MUST）返回 `RETIRED_TERMINAL` 及退役元数据，严禁（MUST NOT）静默替换为其他实体。
4. **恢复（Reinstatement）**：从 `merged`、`split` 或 `retired` 就地逆转回 `resolved` 或 `provisional` 必须（MUST）被拒绝（`ERR_IDENTITY_TERMINAL_REVERSAL_FORBIDDEN`）。经策略批准的恢复必须（MUST）创建携带 `reinstated_from_entity_ref`、新 `identity_evidence_refs`、`profile_version`（`#1116`）与 Owner I 授权的新后继 `Entity`（`TypedObjectRef`）。

## 4. 并发控制、幂等重放与验证门禁（`GATE-ID-TR-01..06`）

同一 `entity_id` 上的并发迁移必须（MUST）通过 Owner D 以 `(scope_id, entity_id, expected_version_id, transition_idempotency_key)` 为键执行原子 compare-and-append：相同重放必须（MUST）幂等返回已提交迁移记录，冲突并发迁移必须（MUST）以 `ERR_IDENTITY_TRANSITION_CONFLICT` 故障关闭且不得产生部分引用迁移。

| 门禁 ID | 验证目标 | 通过标准（确定性正向与负向向量） |
| --- | --- | --- |
| `GATE-ID-TR-01` | 完备五态状态机 | 每种状态均具显式允许/禁止迁移；`provisional -> merged/split` 与 `resolved -> provisional` 强制拒绝。 |
| `GATE-ID-TR-02` | 终态不可变与恢复 | `merged`/`split`/`retired` 就地逆转返回 `ERR_IDENTITY_TERMINAL_REVERSAL_FORBIDDEN`；恢复须创建新后继 `TypedObjectRef`。 |
| `GATE-ID-TR-03` | 服务隔离 | 默认权威服务排除 `provisional`，且永不将 `merged`/`split`/`retired` 呈现为普通 `resolved`。 |
| `GATE-ID-TR-04` | 历史与当前解析 | 历史 `ClaimRevisionRef` 保持不变；`merged` 遵循有界重定向谱系；`split` 返回 `SPLIT_PARTITIONED` 且无静默重分配。 |
| `GATE-ID-TR-05` | 权限、证据与并发 | 缺失 `identity_evidence_refs` 或 Owner I 授权证明须故障关闭；冲突并发迁移返回 `ERR_IDENTITY_TRANSITION_CONFLICT`。 |
| `GATE-ID-TR-06` | 双语与 RFC 2119 一致性（`I-23`/`I-24`） | 根目录、`docs/en/` 与 `docs/zh-CN/` 的规范动词、枚举与错误码 100% 对齐。 |
