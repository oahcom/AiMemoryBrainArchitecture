---
document_metadata:
  domain: domain-model
  role: design-specification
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
        - "14-ai-development/work-items/AID-2027-457/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Issue #3762（CM19-02）的 Stage 1 候选架构契约；待 Owner 裁决与运行时核验。"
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
    canonical_scope: "claim-identity-classification-and-entity-merge-split-lineage-contract"
    canonical_scope_id: "domain-model/claim-identity-classification-and-entity-merge-split-lineage-contract"
    canonical_scope_keywords:
      - "cm19-02"
      - "claim-identity"
      - "ci-01-ci-13"
      - "entity-merge-split"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "02-domain-model/claim-identity-classification-and-entity-merge-split-lineage-contract.md"
    en: "docs/en/02-domain-model/claim-identity-classification-and-entity-merge-split-lineage-contract.md"
---

# 确定性 CI-01..CI-13 Claim 身份分类与 Entity 合并/拆分重定向谱系契约

- 源规范: [02-domain-model/claim-identity-classification-and-entity-merge-split-lineage-contract.md](../../../02-domain-model/claim-identity-classification-and-entity-merge-split-lineage-contract.md)
- 源版本: 71571921ea4968cb618fc3694f523db916cd28e2
- 责任人：Owner B（主责，Domain Model）；Owner D/E/F/G/I（跨域联审）
- 状态：**CANDIDATE（Stage 1 架构契约）** — 追踪 Issue `#3762`（`CM19-02`）；关联不变量 `I-04`、`I-05`、`I-13`、`I-14`、`I-16`、`I-22`、`I-23`、`I-24`。
- 基线锚点：`02-domain-model/domain-model-overview.md`、`02-domain-model/phase-2-domain-extension.md`、`02-domain-model/core-entities.md`。

## 1. 范围、非重叠边界与基线锚点

本 Stage 1 纯架构契约在基线 `origin/release/2026-12-10 @ acf223d17` 上收口 Issue `#3762`（`CM19-02`，关联不变量 `I-04`、`I-05`、`I-13`、`I-14`、`I-16`、`I-22`、`I-23`、`I-24`）的全部规范层缺口。本契约严格保留 24 条核心架构不变量（`I-01`–`I-24`），不修改任何运行时代码（`rust-impl-out-of-scope`）或被在途 PR 占用的上游基线文件。

- **严格非重叠边界**：不重复 CM16-01（#3490 记忆类型）、CM18-01（#3655 关系词表与溯源 DAG）或 CM18-02（#3657 Claim 恢复与双时态查询）。专攻确定性 CI-01..CI-13 身份分类决策信封、歧义 Fail-Closed 拒绝，以及不改写历史 ClaimRevisionRef 的 Entity 合并/拆分重定向谱系。

### 1.1 精确基线缺口锚点

- `02-domain-model/domain-model-overview.md` §2.4 L76–L150：`CI-01..CI-13` 仅有原则性散文，缺失字段级 `ClaimIdentityClassificationDecisionEnvelope`、歧义隔离信封结构与 `CI-08` 双 Scope 授权证明绑定字段。
- `02-domain-model/phase-2-domain-extension.md` §3.1 L62–L79 & §3.3 L103–L119（L119 `PENDING CROSS-OWNER DECISION` with D）+ `02-domain-model/core-entities.md` §6 L139–L155：单字段 `merged_into_entity_id` 无法承载多对一合并审计链、Unmerge 补偿与 `split` 后的受控引用分配及 `UNALLOCATED_AMBIGUOUS` 隔离态。

## 2. 防范的生产故障模式

1. **FM-01（非确定性分类器静默回退 `NEW_REVISION`）**：LLM 在极性（`CI-04`）、量词（`CI-05`）或时间限定词（`CI-07`）变化时置信不足并静默回退 `NEW_REVISION`，污染 Claim 身份与冲突共存（违背 `I-14`）。
2. **FM-02（`CI-08` 跨 Scope 静默转移越权泄露）**：原地修改 `ClaimRef` 归属 Scope 或跨 Scope 复用修订链，未做源/目标双侧独立鉴权导致高敏证据泄露（违背 `I-13`）。
3. **FM-03（原地 Entity 合并覆写历史 `ClaimRevision`）**：`UPDATE` 篡改历史已接受主语引用，破坏不可变摘要与误合并（Unmerge）回放能力（违背 `I-04`/`I-05`）。
4. **FM-04（未重定向 Entity 拆分孤立或启发式误配）**：拆分混同实体后用相似度启发式静默挂载或遗留悬空活跃引用，造成不可重放错配（违背 `I-14`/`I-16`）。

## 3. 字段级规范契约

### 3.1 `ClaimIdentityClassificationDecisionEnvelope`

分类器必须 (MUST) 绑定 `(candidate_proposition_canonical_digest, baseline_claim_revision_ref, rule_engine_version, normalization_profile_version)` 以确保确定性评估，且必须 (MUST) 全量枚举 `CI-01..CI-13` 维度状态（`UNCHANGED | CHANGED_SUBSTANTIVE | CHANGED_PRESENTATIONAL | AMBIGUOUS`）。

决策输出必须 (MUST) 为严格三态：`NEW_CLAIM | NEW_REVISION | AMBIGUOUS_REJECTED_FOR_GOVERNANCE`。任一 `CI-01..CI-08` 实质变化必须 (MUST) 产出 `NEW_CLAIM`；任一歧义必须 (MUST) 产出 `AMBIGUOUS_REJECTED_FOR_GOVERNANCE`（附 `governance_ticket_ref` 转交 Owner D），严禁 (MUST NOT) 静默回退 `NEW_REVISION`。

命中 `CI-08` 时，信封必须 (MUST) 附带 `scope_transition_proof`（源/目标双侧 Owner I `AuthorizationDecisionRef`），Owner F/G 消费方必须 (MUST) 仅消费精确 `resulting_claim_revision_ref`。

### 3.2 `EntityMergeRedirectAndSuccessorContract`

Entity 合并与解合并操作必须 (MUST) 记为 Append-only `EntityRedirectRecord`（`operation_kind ∈ {MERGE_REDIRECT, UNMERGE_COMPENSATION}`），永久冻结源 `EntityRef` 为 `merged` 且永不复用 (MUST NOT)；`historical_rewrite_policy: FORBIDDEN_IMMUTABLE_HISTORY` 必须 (MUST) 严禁改写历史 `ClaimRevisionRef`。

提交前 Owner D 必须 (MUST) 校验无自环/多跳环且 `redirect_hop_count <= max_redirect_hops`（初始建议 `<= 3`，标 `[TO_VALIDATE]` 守 `I-22`）；跨 Scope 合并必须 (MUST) 附 Owner I 双侧授权引用。

### 3.3 `EntitySplitAllocationAndLineageContract`

Entity 拆分必须 (MUST) 冻结源 `EntityRef` 为 `split` 并声明 `len(child_entity_refs) >= 2`（`max_split_fanout [TO_VALIDATE]`）；必须 (MUST) 逐项覆盖源实体全部活跃下游引用（`ALLOCATED | DUPLICATED_EXPLICIT | UNALLOCATED_AMBIGUOUS`），严禁 (MUST NOT) 使用 `HEURISTIC_SIMILARITY` 启发式分配。

`UNALLOCATED_AMBIGUOUS` 必须 (MUST) 绑定 `quarantine_ticket_ref` 进入治理队列并在 `CurrentCanonical` 解析路径以 `SPLIT_AMBIGUOUS` 失效封闭（与 `02-domain-model/fact-retraction-propagation-and-relation-registry-contract.md` §4.2 对齐），Owner F/G 读路径不得 (MUST NOT) 将其纳入确定性上下文装配，历史精确 `ClaimRevisionRef` 必须 (MUST) 原样保留源 `EntityRef`。

## 4. Fail-Closed 错误码与可证伪验收门禁

- **规范错误码**：`ERR_CLAIM_CLASSIFICATION_AMBIGUOUS`、`ERR_CLAIM_CLASSIFICATION_NONDETERMINISTIC`、`ERR_CLAIM_SILENT_REVISION_FALLBACK_FORBIDDEN`、`ERR_CLAIM_CROSS_SCOPE_TRANSFER_UNAUTHORIZED`、`ERR_CLAIM_REVISION_EXACT_REF_REQUIRED`、`ERR_ENTITY_REDIRECT_CYCLE_DETECTED`、`ERR_ENTITY_REDIRECT_DEPTH_EXCEEDED`、`ERR_ENTITY_HISTORY_MUTATION_FORBIDDEN`、`ERR_ENTITY_SPLIT_COVERAGE_INCOMPLETE`、`ERR_ENTITY_SPLIT_HEURISTIC_ALLOCATION_FORBIDDEN`

1. **`GATE-CM19-02-01`**：CI-01..CI-13 全量与歧义向量重放确定性 100% 一致，零实质变更落入 NEW_REVISION，零歧义静默回退。
2. **`GATE-CM19-02-02`**：CI-08 缺源/目标任一授权或企图复用原 ClaimRef 100% 拒绝且源 Scope 私有证据零泄露。
3. **`GATE-CM19-02-03`**：自环、多跳环、超 max_redirect_hops 与源 EntityRef 复用 100% 拒绝。
4. **`GATE-CM19-02-04`**：合并/Unmerge/拆分前后历史 ClaimRevisionRef 字节摘要 100% 不变且 Unmerge 可完整审计回放。
5. **`GATE-CM19-02-05`**：拆分遗漏活跃引用或使用启发式分配 100% 拒绝，UNALLOCATED_AMBIGUOUS 100% 隔离出确定性装配。
6. **`GATE-CM19-02-06`**：Stage 1 独立规范及 docs/{en,zh-CN}/ 双语镜像满足 I-23/I-24，跳数/扇出上限均标 [TO_VALIDATE]（I-22）。

## 5. 外部权威参考

- [Wikidata Help:Merge](https://www.wikidata.org/wiki/Help:Merge/en)
- [Wikibase Architecture](https://wmde.github.io/wikidata-wikibase-architecture/systems/Repository/05-Building_Block_View.html)
- [Wikidata Help:Conflation](https://www.wikidata.org/wiki/Help:Conflation)
- [W3C OWL 2 Structural Specification](https://www.w3.org/TR/owl2-syntax/)
- [Halpin et al., ISWC 2010 — When owl:sameAs Isn't the Same](https://dblp.org/rec/conf/semweb/HalpinHMMT10)
- [ISO/IEC TR 19583-21:2025 (ISO/IEC 11179-3/-31/-32)](https://committee.iso.org/ru/standard/87339.html)
- [W3C PROV-O Ontology](https://www.w3.org/TR/prov-o/)
