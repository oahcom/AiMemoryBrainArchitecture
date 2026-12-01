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

# 任务：为 AiMemoryBrainArchitecture 起草 BMCP 1.2.17 候选基线收敛文本（文档）

你是规格作者。工作产物是**要并入 PR 的 Markdown 正文**。执行者（我）只负责逐字落盘，不改写、不补全、不润色。因此你输出的每一个字符都会被直接写入仓库，请写成可直接发布的成品。

## 0. 铁律

1. 只能使用本 prompt 提供的事实（含行号、字节数、指针增量）。**不得**引入任何未给出的数字、文件、提交、行为或历史推断。若某结论缺少依据，明写 `OPEN — evidence not supplied`，不要编。
2. 每条事实性论断必须带 provenance，格式统一为 `` `path:line` `` 或 `` `path` §section ``；同一句可用多个 provenance。禁止无 provenance 的断言。
3. 只允许 **CANDIDATE（候选基线）** 口径。禁止出现 DECIDED、APPROVED、ACCEPTED、CANONICAL、Owner 已接受、已取代（终态 SUPERSEDED）、已归档（ARCHIVED）。既有的 `canonical current version: NOT DECLARED` 必须原样保持成立。
4. 遇到两份口径互相矛盾，必须逐条写出四件事：(a) 两份原文各自出自 `path:line`；(b) **以哪份为准**；(c) 为什么（判定依据，只能用本 prompt 的实测事实）；(d) 另一份如何被覆盖/降级（它变成什么、还能不能被引用）。不得和稀泥，不得两边都保留为有效。
5. 不得修改、不得建议修改 `crates/`、`10-storage-consistency/`、`.github/`；不得写出 schema 补丁文本（diff、JSON 片段）。发现 schema 缺陷只做**登记 + 处置口径**，并明确修复属于另一次 schema 变更与 Owner 裁定。
6. 中文与英文两版内容必须一一对应（同一组小节、同一组表格行、同一组判定词），不得一方多出结论。
7. 不要在正文里写"本 prompt""以上事实"之类元话语；不要写免责声明式套话；不要复述任务。

## 1. 仓库事实（只读，已实测）

- 仓库：`oahcom/AiMemoryBrainArchitecture`；本 lane 基线 `origin/main` = `d448fd6f657c70e6748870745848e81989e65983`。
- 目标文件（都要改，且必须成对）：
  - `08-bmcp-protocol/protocol-index.md`（英文，219 行）↔ `08-bmcp-protocol/protocol-index.zh-CN.md`（中文，215 行）
  - `docs/en/08-bmcp-protocol/protocol-index.md`（英文镜像，与根英文除 front matter 的 `bilingual_counterpart` 块外逐字相同）
  - `docs/zh-CN/08-bmcp-protocol/protocol-index.md`（中文镜像，与根中文除 front matter 的 `bilingual_counterpart` 块外逐字相同）
  - `08-bmcp-protocol/schema-nonempty-audit.md`（英文，5701 行）↔ `08-bmcp-protocol/schema-nonempty-audit.zh-CN.md`（中文，5701 行）
- 文档 front matter（`document_metadata`）不得改动：`decision_status: Draft`、`verification_status: Unverified`、`normative_status: Informative`、`canonical_status: Non-Canonical`。
- 双语门禁规则（已实测 `scripts/check_bilingual_docs.py`）：同一 PR 内 side-by-side 对必须双边同改；`docs/en/**` 与 `docs/zh-CN/**` 必须同改；PR body 需声明 `BILINGUAL-MANIFEST: COMPLETE`。
- 索引门禁（`08-bmcp-protocol/scripts/check_protocol_index.py`）只解析 `## Message types` 与下一个 `## ` 之间的表格，且要求 6 列。**新增内容必须追加在文件末尾（新 `## ` 小节），不得插入 `## Message types` 区段，不得改动该区段的 22 行表格。**

### 1.1 `08-bmcp-protocol/protocol-index.md` 现有结构与行号（英文根文件；中文根文件行号另列）

- `112`: `## Unified Schema version declaration`
- `114`: `**Latest observed artifact:** ...1.2.17...; **canonical current version: NOT DECLARED**.`
- `118`: 「1.2.17 has the highest observed semantic version ... That does not declare it the canonical current version.」
- `120`: 一致性材料仍引用 1.2.8/1.2.10/1.2.11/1.2.12/1.2.14/1.2.15/1.2.16
- `121`: `Therefore this index MUST NOT say 'Current unified schema: ...1.2.17...' until an authority decision is recorded.`
- `193`: `## BMCP Schema Consolidation & Canonical Baseline`
- `195`: `**Status: CANDIDATE — PENDING H OWNER & ARCHITECTURE OWNER RATIFICATION.** ...`
- `199`/`203`/`209`/`215`: `### Proposed Candidate Baseline` / `### Proposed Lifecycle Dispositions` / `### Equivalence Requirements` / `### Ratification Gate`
- `205`: 「1.2.0 through 1.2.16: **PROPOSED SUPERSESSION** ... MUST NOT be marked SUPERSEDED until formal approval ...」
- 中文根文件：`108` 版本声明、`110` NOT DECLARED、`117` MUST NOT、`189` 整合与规范基线、`191` CANDIDATE、`195/199/205/211` 对应小节。
- 审计基线行：根英文 `23` 写 `Audited base: 2f8c00d835b04c75e71f1a6ba33e1e465445dec0`（该值早于当前 main 基线，属需处置的过期锚点）。

### 1.2 `08-bmcp-protocol/schema-nonempty-audit.md` 实测行号与计数

- `5`–`14` `## Summary`：`7` 称 inspected 32（2 + 30）；`8` 称 `5506` 去重三元组 / `5599` 处声明 / 另有已登记 `93` 处；`9` 称 29 条裁定 / 223 个 `(field,constraint)` 对。
- `24` 小节标题（逐字，反引号内含提交号）：`` ## A. Original `88bf4875` inventory — 2 schemas, 93 constraints ``；`26` 说明 A 节 rows 为 `#505` 手写、不重新生成。
- 实测 A 节数据行 **107** 行：`bmcp.applied-delivery-evidence-1.0.0.schema.json` 42 行 + `bmcp.recovery-join-1.0.2.schema.json` 65 行。
- `5600` 小节标题：`## F. 'bmcp.recovery-join-*' (1.0.0, 1.0.1) — 2 files, 58 constraints`；`5602` 正文明确写「`1.0.2` was already audited in the `88bf4875` baseline section above and is not repeated」。F 节实测数据行 58 行（1.0.0 8 行 + 1.0.1 50 行）。
- 各节实测数据行：A=107、B=14、C=5309、D=28、E=83、F=58、G=14，合计 **5613** 行；各节标题声明值相加 = 93+14+5309+28+83+58+14 = **5599**。
- C 节 18 个 Unified 文件，逐文件实测行数：1.2.0=202，1.2.1=259，1.2.2=272，1.2.3=281，1.2.4=281，1.2.5=304，1.2.6=304，1.2.7=305，1.2.8=306，1.2.9=306，1.2.10=306，1.2.11=306，1.2.12=306，1.2.13=305，1.2.14=306，1.2.15=314，1.2.16=321，1.2.17=325。
- 中文同名文件行号一致：`5` 统计、`7`/`8` 同数字、`24` A 标题、`5600` F 标题、`5602` 正文说明。
- 结论口径：**C 节已覆盖 1.2.17 的全部 325 条非空约束**，即 1.2.17 的非空约束面已被审计；A/F 的计数与 Summary 聚合值与实测行数不一致，这属于计数口径冲突，不是缺审。

### 1.3 Unified 家族 1.2.0→1.2.17 实测（逐版）

字段说明：`bytes` 文件字节数（UTF-8）；`ptrs` JSON 指针总数；`+a/-r/~c` 相对上一版的指针新增/删除/取值变化数；`minLength/required/pattern/enum/minItems/minProperties` 为该 schema 内非空类约束声明的实测计数（`minLength` 仅计 ≥1）。

```
1.2.0 | bytes=55146 | ptrs=1428 | messages=11 | minLength=167 required=204 pattern=33 enum=11 minItems=2 minProperties=0
  messages: COC_RECOVERY_CUTOFF_BATCH, C_PROVIDER_OUTCOME_RECORDED, JF10_BRIDGE_RECONCILIATION_RECORDED, JF10_I_TERMINAL_DECISION_OBSERVED, JF10_PREPARED_PARTICIPANT_REGISTERED, JF10_PREPARE_INTENT_REGISTERED, JF10_STORAGE_PARTICIPANT_RESOLVED, OWNER_LOCAL_GATE_RELEASE, OWNER_LOCAL_PENDING_GATE, PARTICIPANT_SET_RECONCILIATION, RECOVERY_EPOCH_COMPLETED
1.2.1 | bytes=67665 | ptrs=1773 | +348/-3/~3 | messages=11 | minLength=211 required=270 pattern=46 enum=13 minItems=2 minProperties=0
  added-props: 0, 1, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 2, 20, 3, 4, 5, 7, 8, 9, coc_commit_proof_ref, coc_entry_digest, coc_previous_entry_digest, coc_record_position, coc_record_ref, const, enum, i_terminal_outcome, if, maxLength, minLength, not, not_invoked_proof_ref, owner_signature_ref, pattern, properties, provider_no_handoff_proof_ref, provider_outcome, required, storage_resolution_outcome
  removed-props: description
  changed-values: /$id 'https://schemas.aimemorybrainarchitectu->'https://schemas.aimemorybrainarchitectu; /description 'Documentation-derived unified wire sche->'Revised documentation-derived unified s; /title 'BMCP Unified COC / JF-10 / Provider Out->'BMCP Unified COC / JF-10 / Provider Out
  messages: COC_RECOVERY_CUTOFF_BATCH, C_PROVIDER_OUTCOME_RECORDED, JF10_BRIDGE_RECONCILIATION_RECORDED, JF10_I_TERMINAL_DECISION_OBSERVED, JF10_PREPARED_PARTICIPANT_REGISTERED, JF10_PREPARE_INTENT_REGISTERED, JF10_STORAGE_PARTICIPANT_RESOLVED, OWNER_LOCAL_GATE_RELEASE, OWNER_LOCAL_PENDING_GATE, PARTICIPANT_SET_RECONCILIATION, RECOVERY_EPOCH_COMPLETED
1.2.2 | bytes=71549 | ptrs=1874 | +184/-83/~3 | messages=11 | minLength=217 required=292 pattern=53 enum=15 minItems=2 minProperties=0
  added-props: 0, 1, 10, 11, 12, 13, 2, 3, 4, 5, 6, 7, 8, 9, additionalProperties, admission_state, allOf, attempt_ref, coc_absence_reason, coc_participant_entry_digest, coc_participant_intent_ref, coc_participant_position, const, enum, if, maxLength, member_kind, minLength, not, oneOf, owner_admission_digest, owner_admission_ref, owner_boundary_ref, owner_high_water, owner_kind, owner_ledger_ref, owner_ledger_root, owner_ledger_version, owner_local_sequence, participant_intent_ref
  removed-props: 0, 1, 2, 3, 4, 5, 6, additionalProperties, database_incarnation_ref, description, enum, maxLength, minLength, owner_boundary_ref, participant_intent_ref, participant_ledger_ref, participant_ledger_version, participant_owner, participant_tuple_digest, pattern, policy_domain_ref, prepare_attempt_generation, prepare_attempt_ref, prepared_transaction_gid, properties, provider_idempotency_key_ref, request_digest, required, storage_prepared_participant_ref, transaction_ref, type
  changed-values: /$id 'https://schemas.aimemorybrainarchitectu->'https://schemas.aimemorybrainarchitectu; /description 'Revised documentation-derived unified s->'Unified schema candidate with a typed u; /title 'BMCP Unified COC / JF-10 / Provider Out->'BMCP Unified COC / JF-10 / Provider Out
  messages: COC_RECOVERY_CUTOFF_BATCH, C_PROVIDER_OUTCOME_RECORDED, JF10_BRIDGE_RECONCILIATION_RECORDED, JF10_I_TERMINAL_DECISION_OBSERVED, JF10_PREPARED_PARTICIPANT_REGISTERED, JF10_PREPARE_INTENT_REGISTERED, JF10_STORAGE_PARTICIPANT_RESOLVED, OWNER_LOCAL_GATE_RELEASE, OWNER_LOCAL_PENDING_GATE, PARTICIPANT_SET_RECONCILIATION, RECOVERY_EPOCH_COMPLETED
1.2.3 | bytes=73842 | ptrs=1938 | +64/-0/~10 | messages=11 | minLength=224 required=303 pattern=55 enum=15 minItems=2 minProperties=0
  added-props: 0, 1, 18, 19, 20, 21, 22, 23, 24, 6, 7, coc_absence_reason, coc_participant_intent_ref, if, maxLength, minLength, not, owner_admission_digest, owner_admission_ref, owner_high_water, owner_ledger_ref, owner_ledger_root, owner_ledger_version, owner_local_sequence, pattern, properties, required, then, type
  changed-values: /$id 'https://schemas.aimemorybrainarchitectu->'https://schemas.aimemorybrainarchitectu; /description 'Unified schema candidate with a typed u->'Unified schema candidate with owner-loc; /oneOf/10/allOf/1/required/11 'participant_intent_ref'->'provider_outcome_evidence_ref'; /oneOf/10/allOf/1/required/12 'provider_outcome_evidence_ref'->'owner_signature_ref'; /oneOf/10/allOf/1/required/13 'owner_signature_ref'->'coc_commit_proof_ref'; /oneOf/10/allOf/1/required/14 'coc_commit_proof_ref'->'coc_record_ref'; /oneOf/10/allOf/1/required/15 'coc_record_ref'->'coc_record_position'; /oneOf/10/allOf/1/required/16 'coc_record_position'->'coc_entry_digest'; /oneOf/10/allOf/1/required/17 'coc_entry_digest'->'owner_admission_ref'; /title 'BMCP Unified COC / JF-10 / Provider Out->'BMCP Unified COC / JF-10 / Provider Out
  messages: COC_RECOVERY_CUTOFF_BATCH, C_PROVIDER_OUTCOME_RECORDED, JF10_BRIDGE_RECONCILIATION_RECORDED, JF10_I_TERMINAL_DECISION_OBSERVED, JF10_PREPARED_PARTICIPANT_REGISTERED, JF10_PREPARE_INTENT_REGISTERED, JF10_STORAGE_PARTICIPANT_RESOLVED, OWNER_LOCAL_GATE_RELEASE, OWNER_LOCAL_PENDING_GATE, PARTICIPANT_SET_RECONCILIATION, RECOVERY_EPOCH_COMPLETED
1.2.4 | bytes=74260 | ptrs=1949 | +12/-1/~17 | messages=11 | minLength=224 required=304 pattern=55 enum=16 minItems=2 minProperties=0
  added-props: 0, 1, 8, enum, if, properties, provider_outcome, required, then
  removed-props: 24
  changed-values: /$id 'https://schemas.aimemorybrainarchitectu->'https://schemas.aimemorybrainarchitectu; /description 'Unified schema candidate with owner-loc->'Unified schema candidate with typed own; /oneOf/10/allOf/1/required/10 'participant_reservation_ref'->'provider_outcome_evidence_ref'; /oneOf/10/allOf/1/required/11 'provider_outcome_evidence_ref'->'owner_signature_ref'; /oneOf/10/allOf/1/required/12 'owner_signature_ref'->'coc_commit_proof_ref'; /oneOf/10/allOf/1/required/13 'coc_commit_proof_ref'->'coc_record_ref'; /oneOf/10/allOf/1/required/14 'coc_record_ref'->'coc_record_position'; /oneOf/10/allOf/1/required/15 'coc_record_position'->'coc_entry_digest'; /oneOf/10/allOf/1/required/16 'coc_entry_digest'->'owner_admission_ref'; /oneOf/10/allOf/1/required/17 'owner_admission_ref'->'owner_admission_digest'; /oneOf/10/allOf/1/required/18 'owner_admission_digest'->'owner_ledger_ref'; /oneOf/10/allOf/1/required/19 'owner_ledger_ref'->'owner_ledger_version'; /oneOf/10/allOf/1/required/20 'owner_ledger_version'->'owner_local_sequence'; /oneOf/10/allOf/1/required/21 'owner_local_sequence'->'owner_high_water'; /oneOf/10/allOf/1/required/22 'owner_high_water'->'owner_ledger_root'
  messages: COC_RECOVERY_CUTOFF_BATCH, C_PROVIDER_OUTCOME_RECORDED, JF10_BRIDGE_RECONCILIATION_RECORDED, JF10_I_TERMINAL_DECISION_OBSERVED, JF10_PREPARED_PARTICIPANT_REGISTERED, JF10_PREPARE_INTENT_REGISTERED, JF10_STORAGE_PARTICIPANT_RESOLVED, OWNER_LOCAL_GATE_RELEASE, OWNER_LOCAL_PENDING_GATE, PARTICIPANT_SET_RECONCILIATION, RECOVERY_EPOCH_COMPLETED
1.2.5 | bytes=82813 | ptrs=2158 | +261/-52/~4 | messages=11 | minLength=232 required=352 pattern=71 enum=16 minItems=1 minProperties=0
  added-props: $ref, 0, 1, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 2, 20, 21, 22, 23, 24, 25, 3, 4, 9, C, D, I, additionalProperties, admission_count, admission_high_water, admission_ledger_root, admission_set_count, admission_set_digest, allOf, attempt_high_water, barrier_generation, barrier_root, batch_entry_digest, batch_position, const, description
  removed-props: 0, 1, 2, 3, 4, 5, 6, 7, additionalProperties, anti_rollback_anchor_ref, description, enum, items, maxItems, maxLength, minItems, minLength, minimum, owner, owner_gate_generation, owner_gate_ref, owner_snapshot_attestation_ref, pattern, properties, request_count, request_high_water, request_set_digest, required, type, uniqueItems
  changed-values: /$id 'https://schemas.aimemorybrainarchitectu->'https://schemas.aimemorybrainarchitectu; /description 'Unified schema candidate with typed own->'Schema artifact revision 1.2.5. The on-; /oneOf/0/allOf/1/properties/owner_snapshots/type 'array'->'object'; /title 'BMCP Unified COC / JF-10 / Provider Out->'BMCP Unified COC / JF-10 / Provider Out
  messages: COC_RECOVERY_CUTOFF_BATCH, C_PROVIDER_OUTCOME_RECORDED, JF10_BRIDGE_RECONCILIATION_RECORDED, JF10_I_TERMINAL_DECISION_OBSERVED, JF10_PREPARED_PARTICIPANT_REGISTERED, JF10_PREPARE_INTENT_REGISTERED, JF10_STORAGE_PARTICIPANT_RESOLVED, OWNER_LOCAL_GATE_RELEASE, OWNER_LOCAL_PENDING_GATE, PARTICIPANT_SET_RECONCILIATION, RECOVERY_EPOCH_COMPLETED
1.2.6 | bytes=82849 | ptrs=2158 | +0/-0/~4 | messages=11 | minLength=232 required=352 pattern=71 enum=16 minItems=1 minProperties=0
  added-props: 
  changed-values: /$id 'https://schemas.aimemorybrainarchitectu->'https://schemas.aimemorybrainarchitectu; /description 'Schema artifact revision 1.2.5. The on-->'Schema artifact revision 1.2.6. Uses ow; /oneOf/0/allOf/1/properties/owner_snapshots/description 'Exactly one owner snapshot for each I, ->'Exactly one signed owner snapshot per a; /title 'BMCP Unified COC / JF-10 / Provider Out->'BMCP Unified COC / JF-10 / Provider Out
  messages: COC_RECOVERY_CUTOFF_BATCH, C_PROVIDER_OUTCOME_RECORDED, JF10_BRIDGE_RECONCILIATION_RECORDED, JF10_I_TERMINAL_DECISION_OBSERVED, JF10_PREPARED_PARTICIPANT_REGISTERED, JF10_PREPARE_INTENT_REGISTERED, JF10_STORAGE_PARTICIPANT_RESOLVED, OWNER_LOCAL_GATE_RELEASE, OWNER_LOCAL_PENDING_GATE, PARTICIPANT_SET_RECONCILIATION, RECOVERY_EPOCH_COMPLETED
1.2.7 | bytes=83609 | ptrs=2164 | +6/-0/~6 | messages=11 | minLength=233 required=352 pattern=71 enum=16 minItems=1 minProperties=0
  added-props: description, maxLength, minLength, signature_profile_id, type
  changed-values: /$defs/commonEnvelope/properties/canonicalization_profile_id/description 'Versioned canonicalization profile; can->'Exact versioned canonicalization profil; /$defs/commonEnvelope/properties/key_id_ref/description 'Key reference; no key material'->'Authenticated issuer/owner key referenc; /$defs/commonEnvelope/properties/key_version/description 'Key version reference'->'Immutable signing key version reference; /$id 'https://schemas.aimemorybrainarchitectu->'https://schemas.aimemorybrainarchitectu; /description 'Schema artifact revision 1.2.6. Uses ow->'Schema artifact revision 1.2.7. Uses ow; /title 'BMCP Unified COC / JF-10 / Provider Out->'BMCP Unified COC / JF-10 / Provider Out
  messages: COC_RECOVERY_CUTOFF_BATCH, C_PROVIDER_OUTCOME_RECORDED, JF10_BRIDGE_RECONCILIATION_RECORDED, JF10_I_TERMINAL_DECISION_OBSERVED, JF10_PREPARED_PARTICIPANT_REGISTERED, JF10_PREPARE_INTENT_REGISTERED, JF10_STORAGE_PARTICIPANT_RESOLVED, OWNER_LOCAL_GATE_RELEASE, OWNER_LOCAL_PENDING_GATE, PARTICIPANT_SET_RECONCILIATION, RECOVERY_EPOCH_COMPLETED
1.2.8 | bytes=83913 | ptrs=2168 | +4/-0/~4 | messages=11 | minLength=233 required=352 pattern=72 enum=16 minItems=1 minProperties=0
  added-props: description, owner_snapshot_attestation_digest, pattern, type
  changed-values: /$defs/commonEnvelope/description 'Common authenticated message envelope. ->'Common authenticated message envelope. ; /$id 'https://schemas.aimemorybrainarchitectu->'https://schemas.aimemorybrainarchitectu; /description 'Schema artifact revision 1.2.7. Uses ow->'Schema artifact revision 1.2.8. Adds an; /title 'BMCP Unified COC / JF-10 / Provider Out->'BMCP Unified COC / JF-10 / Provider Out
  messages: COC_RECOVERY_CUTOFF_BATCH, C_PROVIDER_OUTCOME_RECORDED, JF10_BRIDGE_RECONCILIATION_RECORDED, JF10_I_TERMINAL_DECISION_OBSERVED, JF10_PREPARED_PARTICIPANT_REGISTERED, JF10_PREPARE_INTENT_REGISTERED, JF10_STORAGE_PARTICIPANT_RESOLVED, OWNER_LOCAL_GATE_RELEASE, OWNER_LOCAL_PENDING_GATE, PARTICIPANT_SET_RECONCILIATION, RECOVERY_EPOCH_COMPLETED
1.2.9 | bytes=95048 | ptrs=2455 | +394/-107/~54 | messages=11 | minLength=234 required=421 pattern=70 enum=21 minItems=2 minProperties=0
  added-props: $ref, 0, 1, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 2, 20, 21, 22, 23, 24, 3, 4, 5, 6, 7, 8, 9, C, D, I, additionalProperties, admission_high_water, admission_ledger_root, admission_state, anti_rollback_anchor_ref, cocParticipantMember, coc_absence_reason, coc_participant_count, coc_participant_intent_ref, const, database_incarnation_ref
  removed-props: 0, 1, 2, 3, 4, 5, 6, additionalProperties, database_incarnation_ref, description, enum, items, manifest_digest, maxLength, minLength, minimum, owner_boundary_ref, participant_count, participant_intent_ref, participant_ledger_ref, participant_ledger_version, participant_owner, participant_tuple_digest, participants, pattern, policy_domain_ref, prepare_attempt_generation, prepare_attempt_ref, prepared_transaction_gid, properties, provider_idempotency_key_ref, request_digest, required, storage_prepared_participant_ref, transaction_ref, type, uniqueItems
  changed-values: /$defs/commonEnvelope/properties/schema_version/const '1.2.0'->'1.3.0'; /$defs/commonEnvelope/properties/schema_version/description 'Protocol-family wire version. The JSON ->'Protocol-family wire version 1.3.0. Sch; /$defs/ownerSnapshot/properties/owner_snapshot_attestation_digest/description 'SHA-256 digest of the immutable owner-s->'Digest of the immutable owner-signed sn; /$id 'https://schemas.aimemorybrainarchitectu->'https://schemas.aimemorybrainarchitectu; /description 'Schema artifact revision 1.2.8. Adds an->'Schema artifact revision 1.2.9. Adds th; /oneOf/0/allOf/1/required/10 'coordinator_quorum_configuration_epoch'->'coc_commit_proof_ref'; /oneOf/0/allOf/1/required/11 'quorum_commit_proof_ref'->'coc_record_position'; /oneOf/0/allOf/1/required/12 'coc_commit_proof_ref'->'coc_entry_digest'; /oneOf/0/allOf/1/required/13 'coc_record_position'->'manifest_content_digest'; /oneOf/0/allOf/1/required/14 'coc_entry_digest'->'coc_participant_count'; /oneOf/0/allOf/1/required/6 'manifest_digest'->'enumeration_high_water'; /oneOf/0/allOf/1/required/7 'participant_count'->'batch_idempotency_identity'; /oneOf/0/allOf/1/required/8 'enumeration_high_water'->'coordinator_quorum_configuration_epoch'; /oneOf/0/allOf/1/required/9 'batch_idempotency_identity'->'quorum_commit_proof_ref'; /oneOf/1/allOf/1/required/10 'participants'->'coc_commit_proof_ref'
  messages: COC_RECOVERY_CUTOFF_BATCH, C_PROVIDER_OUTCOME_RECORDED, JF10_BRIDGE_RECONCILIATION_RECORDED, JF10_I_TERMINAL_DECISION_OBSERVED, JF10_PREPARED_PARTICIPANT_REGISTERED, JF10_PREPARE_INTENT_REGISTERED, JF10_STORAGE_PARTICIPANT_RESOLVED, OWNER_LOCAL_GATE_RELEASE, OWNER_LOCAL_PENDING_GATE, PARTICIPANT_SET_RECONCILIATION, RECOVERY_EPOCH_COMPLETED
1.2.10 | bytes=95332 | ptrs=2456 | +1/-0/~4 | messages=11 | minLength=234 required=421 pattern=70 enum=21 minItems=2 minProperties=0
  added-props: description
  changed-values: /$id 'https://schemas.aimemorybrainarchitectu->'https://schemas.aimemorybrainarchitectu; /description 'Schema artifact revision 1.2.9. Adds th->'Schema artifact revision 1.2.10. Preser; /oneOf/3/allOf/1/properties/release_type/const 'OUTAGE_ADMISSION_GATE_ONLY'->'OUTAGE_ADMISSION_RELEASE_ONLY'; /title 'BMCP Unified COC / JF-10 / Provider Out->'BMCP Unified COC / JF-10 / Provider Out
  messages: COC_RECOVERY_CUTOFF_BATCH, C_PROVIDER_OUTCOME_RECORDED, JF10_BRIDGE_RECONCILIATION_RECORDED, JF10_I_TERMINAL_DECISION_OBSERVED, JF10_PREPARED_PARTICIPANT_REGISTERED, JF10_PREPARE_INTENT_REGISTERED, JF10_STORAGE_PARTICIPANT_RESOLVED, OWNER_LOCAL_GATE_RELEASE, OWNER_LOCAL_PENDING_GATE, PARTICIPANT_SET_RECONCILIATION, RECOVERY_EPOCH_COMPLETED
1.2.11 | bytes=95586 | ptrs=2460 | +4/-0/~27 | messages=11 | minLength=234 required=422 pattern=70 enum=21 minItems=2 minProperties=0
  added-props: 24, const, description, schema_artifact_revision
  changed-values: /$defs/commonEnvelope/properties/schema_version/description 'Protocol-family wire version 1.3.0. Sch->'Protocol-family wire version 1.3.0. Sch; /$defs/commonEnvelope/required/1 'schema_version'->'schema_artifact_revision'; /$defs/commonEnvelope/required/10 'owner_authority'->'subject_ref'; /$defs/commonEnvelope/required/11 'owner_record_ref'->'owner_authority'; /$defs/commonEnvelope/required/12 'causal_order_profile_ref'->'owner_record_ref'; /$defs/commonEnvelope/required/13 'causal_order_coordinator_ref'->'causal_order_profile_ref'; /$defs/commonEnvelope/required/14 'causal_order_domain_ref'->'causal_order_coordinator_ref'; /$defs/commonEnvelope/required/15 'canonicalization_profile_id'->'causal_order_domain_ref'; /$defs/commonEnvelope/required/16 'digest_algorithm'->'canonicalization_profile_id'; /$defs/commonEnvelope/required/17 'payload_digest'->'digest_algorithm'; /$defs/commonEnvelope/required/18 'integrity_proof_ref'->'payload_digest'; /$defs/commonEnvelope/required/19 'channel_binding_proof_ref'->'integrity_proof_ref'; /$defs/commonEnvelope/required/2 'message_type'->'schema_version'; /$defs/commonEnvelope/required/20 'key_id_ref'->'channel_binding_proof_ref'; /$defs/commonEnvelope/required/21 'key_version'->'key_id_ref'
  messages: COC_RECOVERY_CUTOFF_BATCH, C_PROVIDER_OUTCOME_RECORDED, JF10_BRIDGE_RECONCILIATION_RECORDED, JF10_I_TERMINAL_DECISION_OBSERVED, JF10_PREPARED_PARTICIPANT_REGISTERED, JF10_PREPARE_INTENT_REGISTERED, JF10_STORAGE_PARTICIPANT_RESOLVED, OWNER_LOCAL_GATE_RELEASE, OWNER_LOCAL_PENDING_GATE, PARTICIPANT_SET_RECONCILIATION, RECOVERY_EPOCH_COMPLETED
1.2.12 | bytes=96505 | ptrs=2493 | +85/-52/~6 | messages=11 | minLength=234 required=435 pattern=70 enum=21 minItems=2 minProperties=0
  added-props: $ref, 0, 1, 2, 3, 4, additionalProperties, attempt_high_water, barrier_generation, barrier_root, description, inventory_epoch_ref, maxLength, minLength, oneOf, ownerSpecificHighWatersC, ownerSpecificHighWatersD, ownerSpecificHighWatersI, pattern, producer_registration_high_water, properties, provider_attempt_high_water, provider_outcome_high_water, receipt_consume_high_water, receipt_issue_high_water, registry_snapshot_digest, relevant_entry_set_root, required, reservation_high_water, type, work_item_high_water
  removed-props: additionalProperties, attempt_high_water, barrier_generation, barrier_root, inventory_epoch_ref, maxLength, minLength, pattern, producer_registration_high_water, properties, provider_attempt_high_water, provider_outcome_high_water, receipt_consume_high_water, receipt_issue_high_water, registry_snapshot_digest, relevant_entry_set_root, reservation_high_water, type, work_item_high_water
  changed-values: /$defs/commonEnvelope/properties/schema_artifact_revision/const '1.2.11'->'1.2.12'; /$defs/commonEnvelope/properties/schema_artifact_revision/description 'Exact JSON Schema artifact revision; th->'Exact JSON Schema artifact revision 1.2; /$defs/commonEnvelope/properties/schema_version/description 'Protocol-family wire version 1.3.0. Sch->'Protocol-family wire version 1.3.0. Sch; /$id 'https://schemas.aimemorybrainarchitectu->'https://schemas.aimemorybrainarchitectu; /description 'Schema artifact revision 1.2.11. Adds a->'Schema artifact revision 1.2.12. Makes ; /title 'BMCP Unified COC / JF-10 / Provider Out->'BMCP Unified COC / JF-10 / Provider Out
  messages: COC_RECOVERY_CUTOFF_BATCH, C_PROVIDER_OUTCOME_RECORDED, JF10_BRIDGE_RECONCILIATION_RECORDED, JF10_I_TERMINAL_DECISION_OBSERVED, JF10_PREPARED_PARTICIPANT_REGISTERED, JF10_PREPARE_INTENT_REGISTERED, JF10_STORAGE_PARTICIPANT_RESOLVED, OWNER_LOCAL_GATE_RELEASE, OWNER_LOCAL_PENDING_GATE, PARTICIPANT_SET_RECONCILIATION, RECOVERY_EPOCH_COMPLETED
1.2.13 | bytes=96851 | ptrs=2490 | +3/-6/~9 | messages=11 | minLength=233 required=434 pattern=70 enum=21 minItems=2 minProperties=0
  added-props: description
  removed-props: 2, description, maxLength, minLength, participant_intent_ref, type
  changed-values: /$defs/commonEnvelope/properties/schema_artifact_revision/const '1.2.12'->'1.2.13'; /$defs/commonEnvelope/properties/schema_artifact_revision/description 'Exact JSON Schema artifact revision 1.2->'Exact JSON Schema artifact revision 1.2; /$defs/commonEnvelope/properties/schema_version/description 'Protocol-family wire version 1.3.0. Sch->'Protocol-family wire version 1.3.0. Sch; /$id 'https://schemas.aimemorybrainarchitectu->'https://schemas.aimemorybrainarchitectu; /description 'Schema artifact revision 1.2.12. Makes ->'Schema artifact revision 1.2.13. Correc; /oneOf/10/allOf/1/allOf/1/then/required/0 'participant_reservation_ref'->'provider_request_ref'; /oneOf/10/allOf/1/allOf/1/then/required/1 'provider_no_handoff_proof_ref'->'provider_outcome_evidence_ref'; /oneOf/10/allOf/3/then/required/0 'provider_no_handoff_proof_ref'->'provider_request_ref'; /title 'BMCP Unified COC / JF-10 / Provider Out->'BMCP Unified COC / JF-10 / Provider Out
  messages: COC_RECOVERY_CUTOFF_BATCH, C_PROVIDER_OUTCOME_RECORDED, JF10_BRIDGE_RECONCILIATION_RECORDED, JF10_I_TERMINAL_DECISION_OBSERVED, JF10_PREPARED_PARTICIPANT_REGISTERED, JF10_PREPARE_INTENT_REGISTERED, JF10_STORAGE_PARTICIPANT_RESOLVED, OWNER_LOCAL_GATE_RELEASE, OWNER_LOCAL_PENDING_GATE, PARTICIPANT_SET_RECONCILIATION, RECOVERY_EPOCH_COMPLETED
1.2.14 | bytes=97175 | ptrs=2496 | +6/-0/~6 | messages=11 | minLength=234 required=435 pattern=70 enum=21 minItems=2 minProperties=0
  added-props: 5, description, forget_fence_generation_high_water, maxLength, minLength, type
  changed-values: /$defs/commonEnvelope/properties/schema_artifact_revision/const '1.2.13'->'1.2.14'; /$defs/commonEnvelope/properties/schema_artifact_revision/description 'Exact JSON Schema artifact revision 1.2->'Exact JSON Schema artifact revision 1.2; /$defs/commonEnvelope/properties/schema_version/description 'Protocol-family wire version 1.3.0. Sch->'Protocol-family wire version 1.3.0. Sch; /$id 'https://schemas.aimemorybrainarchitectu->'https://schemas.aimemorybrainarchitectu; /description 'Schema artifact revision 1.2.13. Correc->'Schema artifact revision 1.2.14. Correc; /title 'BMCP Unified COC / JF-10 / Provider Out->'BMCP Unified COC / JF-10 / Provider Out
  messages: COC_RECOVERY_CUTOFF_BATCH, C_PROVIDER_OUTCOME_RECORDED, JF10_BRIDGE_RECONCILIATION_RECORDED, JF10_I_TERMINAL_DECISION_OBSERVED, JF10_PREPARED_PARTICIPANT_REGISTERED, JF10_PREPARE_INTENT_REGISTERED, JF10_STORAGE_PARTICIPANT_RESOLVED, OWNER_LOCAL_GATE_RELEASE, OWNER_LOCAL_PENDING_GATE, PARTICIPANT_SET_RECONCILIATION, RECOVERY_EPOCH_COMPLETED
1.2.15 | bytes=101057 | ptrs=2569 | +73/-0/~7 | messages=11 | minLength=241 required=448 pattern=71 enum=21 minItems=2 minProperties=0
  added-props: $ref, 0, 1, 10, 11, 2, 3, 4, 5, 6, 7, 8, 9, const, description, format, if, maxLength, message_type, minLength, origin_authentication_context_ref, origin_channel_binding_proof_ref, origin_issuer_ref, origin_received_at, origin_received_bytes_digest, origin_sender_authority_ref, origin_sender_subject_ref, origin_transport_context_digest, origin_transport_context_ref, owner_authority, pattern, properties, required, signing_record_sequence, signing_sequence_namespace_ref, then, type
  changed-values: /$defs/commonEnvelope/description 'Common authenticated message envelope. ->'Common authenticated message envelope f; /$defs/commonEnvelope/properties/schema_artifact_revision/const '1.2.14'->'1.2.15'; /$defs/commonEnvelope/properties/schema_artifact_revision/description 'Exact JSON Schema artifact revision 1.2->'Exact JSON Schema artifact revision 1.2; /$defs/commonEnvelope/properties/signature_profile_id/description 'Exact owner/authority signature profile->'Exact owner/authority signature profile; /$id 'https://schemas.aimemorybrainarchitectu->'https://schemas.aimemorybrainarchitectu; /description 'Schema artifact revision 1.2.14. Correc->'Schema artifact revision 1.2.15. Correc; /title 'BMCP Unified COC / JF-10 / Provider Out->'BMCP Unified COC / JF-10 Schema 1.2.15'
  messages: COC_RECOVERY_CUTOFF_BATCH, C_PROVIDER_OUTCOME_RECORDED, JF10_BRIDGE_RECONCILIATION_RECORDED, JF10_I_TERMINAL_DECISION_OBSERVED, JF10_PREPARED_PARTICIPANT_REGISTERED, JF10_PREPARE_INTENT_REGISTERED, JF10_STORAGE_PARTICIPANT_RESOLVED, OWNER_LOCAL_GATE_RELEASE, OWNER_LOCAL_PENDING_GATE, PARTICIPANT_SET_RECONCILIATION, RECOVERY_EPOCH_COMPLETED
1.2.16 | bytes=103096 | ptrs=2611 | +46/-4/~31 | messages=11 | minLength=247 required=455 pattern=72 enum=21 minItems=2 minProperties=0
  added-props: 12, 17, 3, 4, 5, 6, 7, dependency_closure_cursor, dependency_closure_root, description, final_request_boundary_generation, maxLength, minLength, pattern, permission_epoch, producer_domain_inventory_epoch_ref, provider_idempotency_namespace_ref, scope_generation_ref, type
  removed-props: inventory_epoch_ref, maxLength, minLength, type
  changed-values: /$defs/commonEnvelope/properties/schema_artifact_revision/const '1.2.15'->'1.2.16'; /$defs/commonEnvelope/properties/schema_artifact_revision/description 'Exact JSON Schema artifact revision 1.2->'Exact JSON Schema artifact revision 1.2; /$defs/commonEnvelope/properties/schema_version/description 'Protocol-family wire version 1.3.0. Sch->'Protocol-family wire version 1.3.0. Sch; /$defs/ownerSnapshot/allOf/0/then/properties/owner_specific_high_waters/required/2 'inventory_epoch_ref'->'producer_domain_inventory_epoch_ref'; /$defs/ownerSnapshot/required/10 'admission_count'->'admission_high_water'; /$defs/ownerSnapshot/required/11 'admission_set_digest'->'admission_count'; /$defs/ownerSnapshot/required/12 'request_ledger_root'->'admission_set_digest'; /$defs/ownerSnapshot/required/13 'admission_ledger_root'->'request_ledger_root'; /$defs/ownerSnapshot/required/14 'owner_specific_high_waters'->'admission_ledger_root'; /$defs/ownerSnapshot/required/15 'owner_snapshot_attestation_digest'->'owner_specific_high_waters'; /$defs/ownerSnapshot/required/16 'owner_specific_high_waters_digest'->'owner_snapshot_attestation_digest'; /$defs/ownerSnapshot/required/3 'request_high_water'->'scope_generation_ref'; /$defs/ownerSnapshot/required/4 'request_count'->'request_high_water'; /$defs/ownerSnapshot/required/5 'request_set_digest'->'request_count'; /$defs/ownerSnapshot/required/6 'owner_snapshot_attestation_ref'->'request_set_digest'
  messages: COC_RECOVERY_CUTOFF_BATCH, C_PROVIDER_OUTCOME_RECORDED, JF10_BRIDGE_RECONCILIATION_RECORDED, JF10_I_TERMINAL_DECISION_OBSERVED, JF10_PREPARED_PARTICIPANT_REGISTERED, JF10_PREPARE_INTENT_REGISTERED, JF10_STORAGE_PARTICIPANT_RESOLVED, OWNER_LOCAL_GATE_RELEASE, OWNER_LOCAL_PENDING_GATE, PARTICIPANT_SET_RECONCILIATION, RECOVERY_EPOCH_COMPLETED
1.2.17 | bytes=105217 | ptrs=2656 | +45/-0/~7 | messages=11 | minLength=251 required=464 pattern=72 enum=21 minItems=2 minProperties=0
  added-props: $ref, 0, 1, 2, 26, 27, 28, 29, 30, 31, 32, 33, 34, anti_rollback_anchor_ref, description, maxLength, minLength, oneOf, owner_ledger_root, owner_snapshot_attestation_digest, owner_snapshot_attestation_ref, owner_snapshot_digest, owner_snapshot_ref, owner_specific_high_waters, owner_specific_high_waters_digest, scope_generation_ref, type
  changed-values: /$defs/commonEnvelope/properties/schema_artifact_revision/const '1.2.16'->'1.2.17'; /$defs/commonEnvelope/properties/schema_artifact_revision/description 'Exact JSON Schema artifact revision 1.2->'Exact JSON Schema artifact revision 1.2; /$defs/commonEnvelope/properties/schema_version/description 'Protocol-family wire version 1.3.0. Sch->'Protocol-family wire version 1.3.0. Sch; /$defs/ownerSnapshot/allOf/0/then/properties/owner_specific_high_waters/required/2 'producer_domain_inventory_epoch_ref'->'inventory_epoch_ref'; /$id 'https://schemas.aimemorybrainarchitectu->'https://schemas.aimemorybrainarchitectu; /description 'Schema artifact revision 1.2.16. Correc->'Schema artifact revision 1.2.17. Correc; /title 'BMCP Unified COC / JF-10 Schema 1.2.16'->'BMCP Unified COC / JF-10 Schema 1.2.17'
  messages: COC_RECOVERY_CUTOFF_BATCH, C_PROVIDER_OUTCOME_RECORDED, JF10_BRIDGE_RECONCILIATION_RECORDED, JF10_I_TERMINAL_DECISION_OBSERVED, JF10_PREPARED_PARTICIPANT_REGISTERED, JF10_PREPARE_INTENT_REGISTERED, JF10_STORAGE_PARTICIPANT_RESOLVED, OWNER_LOCAL_GATE_RELEASE, OWNER_LOCAL_PENDING_GATE, PARTICIPANT_SET_RECONCILIATION, RECOVERY_EPOCH_COMPLETED
```

补充事实：

- 1.2.9 起 `schema_version` 的 `const` 由 `1.2.0` 变为 `1.3.0`（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.9.schema.json:2025-2027`），此后各版保持 `1.3.0`；1.2.17 的 `schema_version.const` 仍是 `1.3.0`（`...1.2.17.schema.json:2113-2115`），而 `schema_artifact_revision.const` 为 `1.2.17`（`...1.2.17.schema.json:2278-2280`）。
- 1.2.5→1.2.6 指针增删为 0/0，仅 4 处取值变化（`$id`、`description`、`title`、以及一处 description 文本）（`...1.2.6.schema.json` 全文件实测）。
- 1.2.13→1.2.14 新增 `forget_fence_generation_high_water`（`...1.2.14.schema.json` 实测指针新增 6）。
- 1.2.14→1.2.15 新增 `origin_*` 信封字段族（`origin_issuer_ref`、`origin_channel_binding_proof_ref`、`origin_received_at`、`origin_transport_context_ref` 等，共 73 个指针）。
- 1.2.15→1.2.16 新增 `permission_epoch`、`scope_generation_ref`、`provider_idempotency_namespace_ref`、`dependency_closure_cursor/root`、`final_request_boundary_generation`；同时把 I 分支的 `inventory_epoch_ref` 改名为 `producer_domain_inventory_epoch_ref`（`...1.2.16.schema.json:2499`、`:3258`、`:3269`）。
- 1.2.16→1.2.17 新增 45 个指针，`required` 声明 455→464，`minLength` 247→251；新增 `owner_snapshot_ref`、`owner_snapshot_digest`、`owner_snapshot_attestation_ref`、`owner_snapshot_attestation_digest`、`owner_ledger_root`、`scope_generation_ref`、`anti_rollback_anchor_ref`、`owner_specific_high_waters`、`owner_specific_high_waters_digest`。
- **1.2.17 的已知结构分叉（必须登记，不得静默）**：1.2.17 的 `$defs/ownerSnapshot/allOf[0]/then/properties/owner_specific_high_waters/required` 第 3 项回到 `inventory_epoch_ref`（`...1.2.17.schema.json:2557`），但整个 1.2.17 文件中**不存在**名为 `inventory_epoch_ref` 的属性定义；I 分支对象 `$defs/ownerSpecificHighWatersI` 是 `additionalProperties: false`（`:3290`），其属性叫 `producer_domain_inventory_epoch_ref`（`:3316`），其 `required` 为 `receipt_issue_high_water, receipt_consume_high_water, permission_epoch, producer_domain_inventory_epoch_ref, registry_snapshot_digest, relevant_entry_set_root`（`:3323-3330`）。即 1.2.17 内部同时要求两个互斥的字段名；1.2.16 在同位置写的是 `producer_domain_inventory_epoch_ref`（`...1.2.16.schema.json:2499`）。1.2.17 现有测试 `08-bmcp-protocol/tests/conformance/recovery_cutoff/test_unified_manifest_1_2_17.py` 的 `test_07` 只断言 `$defs` 侧（`producer_domain_inventory_epoch_ref`），不断言该条件分支。
- 1.2.13、1.2.14、1.2.15、1.2.16、1.2.17 的顶层 `description` 前 120 字符完全相同（均以 `Schema artifact revision 1.2.x. Corrects C Provider Outcome HANDOFF_REJECTED structural requirements ...` 开头），与实际逐版增量不符（`...1.2.13.schema.json:5` 至 `...1.2.17.schema.json:5`）。
- `08-bmcp-protocol/schemas/bmcp.applied-delivery-evidence-1.0.0.schema.json:5` 的 description 写 `This schema does not modify Unified 1.2.15 Gateway C Provider Outcome messages.`（钉在 1.2.15）。
- `08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md:779` 提出共享契约版本 `OWNER-SNAPSHOT-CONTRACT-1.2.18`，并声明现有 RecoveryJoin schema 标识保持 `bmcp.recovery-join-1.0.2.schema.json`（`:781`），升级到 1.0.3 时文件名与测试命名必须同步迁移（`:783`）。该文档同时是 `forgetFenceGeneration`/`ownerSnapshot` 字段族的规范性来源（英文 `§5`、`§7`；中文对应 `§5`、`§7`）。`08-bmcp-protocol/phase-3.8.25-...md`（45 行）与 `08-bmcp-protocol/phase-3.8.26-...md`（38 行）不含任何 `1.2.x` 版本字符串，只承载 `APPLIED_DELIVERY_EVIDENCE_RECORDED` 的语义与 join 要求。

## 2. 你要产出的四个区块（严格照此分块，便于逐字落盘）

### BLOCK A — 追加到 `08-bmcp-protocol/protocol-index.md` 与 `docs/en/08-bmcp-protocol/protocol-index.md` 末尾的英文小节

要求：

- 以 `## Unified 1.2.17 Candidate Baseline Convergence Ledger (CANDIDATE)` 开头，追加在文件最后一行之后（前面留一个空行）。
- 必须包含下列子小节，顺序固定：
  1. `### Status and authority boundary` —— 重申 CANDIDATE、Draft/Unverified/Informative 不被本节提升；`canonical current version` 仍为 `NOT DECLARED`；本节不构成批准、不构成 supersession/archival。
  2. `### Two version axes (measured)` —— 区分 artifact revision（`schema_artifact_revision`，1.2.17）与 wire family version（`schema_version`，1.3.0 自 1.2.9 起），给出两轴的权威来源行号，并明确「声明 canonical current 时必须点名是哪一轴；只写 'current 1.2.17' 属歧义表述」。要解释 `...1.2.17.schema.json:5` 的 description 与实际增量不符这一事实对溯源的影响（description 不能作为版本增量证据；增量证据是指针实测）。
  3. `### Convergence ledger 1.2.0 → 1.2.16` —— 表格，**16 行**（1.2.0 到 1.2.15 相对前版的实测增量 + 1.2.16 单列一行；共 16 个待收敛对象），列固定为：
     `| Artifact revision | Measured delta vs predecessor | Field families introduced or renamed | Provenance | Disposition toward 1.2.17 |`
     处置词只允许三种：`CANDIDATE-REPLACED (proposal only)`、`STRUCTURALLY-EQUAL (measured)`、`DIVERGENT (recorded, OPEN)`。1.2.5→1.2.6 一行必须用 `STRUCTURALLY-EQUAL (measured)`（0/0 指针增删）。每行 Provenance 必须给出 `schemas/<file>:<line>` 或 `schemas/<file>`（整文件实测）。
  4. `### The 1.2.17 delta and its divergences` —— 实测增量（45 指针、required 455→464、minLength 247→251、新增字段族）+ 三条 divergence：(i) `inventory_epoch_ref` 内部互斥（列行号 2557 / 3290 / 3316 / 3323-3330 与 1.2.16:2499）；(ii) description 复制粘贴不描述增量（1.2.13–1.2.17 行 5）；(iii) `applied-delivery-evidence-1.0.0.schema.json:5` 钉住 1.2.15。每条给出处置口径（登记为 OPEN / 归入哪份权威 / 修复属于哪个后续动作），但**不得**给 patch。
  5. `### Conflict register and resolutions` —— 表格，至少覆盖下列 6 条冲突（编号 C-1..C-6 或你的编号，必须逐条给「以哪份为准 / 为什么 / 另一份如何被覆盖」）：
     - C-a：`protocol-index.md:114`（NOT DECLARED）与 `:195`/`:199`（CANDIDATE 1.2.17）之间的口径关系；
     - C-b：artifact revision 1.2.17 vs wire `schema_version` 1.3.0（`:2113-2115`、`:2278-2280`）；
     - C-c：1.2.17 内部 `required` 与 `$defs` 字段名互斥（`:2557` vs `:3290`/`:3316`/`:3323-3330`）；
     - C-d：`schema-nonempty-audit.md:24`/`:5-8` 的计数（93 / 5599）与实测行数（107 / 5613），以及 A 节含 1.0.2 行、F 节正文 `:5602` 声明不重复审计的关系；
     - C-e：`schema-nonempty-audit.md` 的审计锚点（`88bf4875`/`#500`/`f3ddeb76`）与 `protocol-index.md:23` 的 `2f8c00d8` 与当前基线 `d448fd6f` 三者不一致，谁可作为本候选基线的审计锚点；
     - C-f：`phase-3.8-h-rj-hw-01...md:779` 的 `OWNER-SNAPSHOT-CONTRACT-1.2.18` 与 candidate baseline 1.2.17 的关系（前者是共享契约版本，不是 schema 版本；不得被读成 1.2.17 已被 1.2.18 取代）。
     - 每条必须写明残余风险/OPEN 项。
  6. `### Ratification inputs still missing` —— 明确列出候选基线转正所缺的输入（H Owner 版本发布/替代规则；Architecture Owner 对 canonical-current 的独立批准；1.2.17 I 分支字段名分叉的裁定），并声明本节不替代其中任何一项。
  7. `### Non-claims` —— 逐条列出本节不主张的东西（不含：生产一致性、生产运行时、C/D/I/Storage 权威、D 已采纳 proof、Owner 已接受、1.2.17 已被安全审计通过）。
- 所有表格列数 ≥3 即可，但**不要**出现只有一列的表格；不要用 `##` 级别（只用 `###` 及以下），因为 `## ` 会被其它脚本当作新章节边界。
- 用词：`MUST`/`MUST NOT` 只用于你已经给出依据的约束；不要发明新的规范性要求；如果只是记录，写 `records`/`recorded`。

### BLOCK B — 追加到 `08-bmcp-protocol/protocol-index.zh-CN.md` 与 `docs/zh-CN/08-bmcp-protocol/protocol-index.md` 末尾的中文小节

- 与 BLOCK A 结构、小节数、表格行数、处置词一一对应，标题为 `## Unified 1.2.17 候选基线收敛台账（CANDIDATE）`。
- 处置词沿用英文大写标签 + 中文括注，例如 `CANDIDATE-REPLACED（仅提案）`、`STRUCTURALLY-EQUAL（实测）`、`DIVERGENT（已登记，OPEN）`。
- 行号引用保持 `path:line` 原样（不要翻译路径或行号）。术语表：artifact revision=构件修订号；wire family version=线上族版本；provenance=溯源；divergence=分叉；convergence ledger=收敛台账；conflict register=冲突登记表。

### BLOCK C — `08-bmcp-protocol/schema-nonempty-audit.md` 的英文改动

只允许两类改动，且必须逐字给出 old → new：

1. 计数冲突处置：给出对 `:24` 小节标题、`:8` Summary 聚合句（必要时 `:7`）的**精确替换文本**；或者给出一段追加到 Summary 之后的 `### Count reconciliation (measured)` 小节，其中显式声明「which number governs / why / what the other becomes」。二选一或并用，但必须自洽，并且不得改动任何表格数据行、不得重算 5309 行。
2. 追加一段 `## Convergence state for the 1.2.17 candidate (CANDIDATE)`（放在文件末尾，位于 `## Open questions for Owner H` 之后），内容至少包含：A 节含 1.0.2 行的实测；C 节逐版行数（把 1.2.0–1.2.17 的 18 个数字写全）；1.2.17 的 325 条非空约束已被审计这一事实；1.2.17 内部字段名互斥对「非空约束审计」结论的影响（审计结论仍是「这些字段不可合法为空」，但字段名本身存在分叉，二者不互相抵消）；以及该小节的 CANDIDATE 边界声明。
- 若你改用替换 Summary 数字，必须给出替换后的完整句子（英文），不得只给片段。

### BLOCK D — `08-bmcp-protocol/schema-nonempty-audit.zh-CN.md` 的对应中文改动

- 与 BLOCK C 一一对应；小节标题 `## 1.2.17 候选基线的收敛状态（CANDIDATE）`。
- 若 BLOCK C 采用「替换标题/Summary」，这里给出中文文件的对应替换（中文文件 `:24` 标题为 `` ## A. 原始 `88bf4875` 盘点——2 个 schema、93 处约束 ``，`:8` 为中文 Summary 句）。

## 3. 输出格式（严格执行）

- 用四个顶层分隔行组织输出，分隔行必须逐字如下（不要加代码围栏包住整个文档）：
  `=== BLOCK A: EN protocol-index append ===`
  `=== BLOCK B: ZH protocol-index append ===`
  `=== BLOCK C: EN schema-nonempty-audit changes ===`
  `=== BLOCK D: ZH schema-nonempty-audit changes ===`
- 每个 BLOCK 内部直接给 Markdown 正文（BLOCK A/B 是要追加的整段；BLOCK C/D 先给 `REPLACE` 段落再给 `APPEND` 段落，REPLACE 用 `OLD:` / `NEW:` 成对给出，OLD 必须是文件里逐字存在的整行）。
- 不要在 BLOCK 之外写解释、总结、致谢、"如需调整请告知"之类内容。
- 篇幅长就分多条消息输出，但保持 BLOCK 标记与顺序；先说 `PART 1/…`，我回复「继续」你再续。

## 4. 自检清单（输出前自己过一遍，不要在文中复述）

- [ ] 每个事实句都有 `path:line` 或 `path` §section。
- [ ] 没有出现 DECIDED / APPROVED / ACCEPTED / CANONICAL（除既有 `Non-Canonical`、`NOT DECLARED` 原句）/ 终态 SUPERSEDED / ARCHIVED。
- [ ] 六个冲突每条都有「以哪份为准 / 为什么 / 另一份如何被覆盖」。
- [ ] 没有出现 schema patch、diff、JSON 片段、代码块（除极短的字符串引用）。
- [ ] 中英两版小节数与表格行数完全一致。
- [ ] 没有修改 `## Message types` 区段、没有新增 `##` 级标题到 protocol-index（除新章节那一个 `##`）。
- [ ] 所有数字与第 1 节给出的实测值一致（尤其 107 / 5613 / 93 / 5599 / 45 / 455→464 / 247→251 / 325）。
