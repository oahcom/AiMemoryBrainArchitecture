---
document_metadata:
  domain: protocol
  role: review-report
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Archived
    archival:
      archived_date: "2026-12-11"
      archival_reason: "Historical schema non-empty constraint audit ledger archived as Non-Normative artifact per Issue #3122."
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
---
# Schema 非空约束审计

**审计基线：** `main`，提交 `f3ddeb76`（2026-11-22）。范围：`08-bmcp-protocol/schemas/` 目录下全部直接子级 `*.json`；共 **32** 个文件。

## 统计

- 已检查 schema：**32** 个——`88bf4875` 基线审计的 2 个，加上 `#500` 合并的 30 个。
- 盘点约束：30 个新文件中 **5506** 个去重 `(schema, pointer, constraint)` 三元组，共 **5599** 处声明；另有已登记的 93 处。
- 裁定：**29** 条字段类别裁定，覆盖 **223** 个去重的 `(字段, 约束)` 对，投影到全部 5506 个三元组。下表每一行都可追溯到其中一条；没有任何一行是模板默认值。
- `minLength`：4289 处——`minLength: 1` 4287 处、`minLength: 3` 2 处（PostgreSQL `X/Y` 形式 LSN 的下限）。
- `pattern`：1236 处，共 9 种；其中 1193 处为定宽 `^[0-9a-f]{64}$` 摘要。
- 结构约束：`minItems` 56 处（28 处为 3、18 处为 1、10 处为 0），`minProperties: 1` 18 处。
- 30 个新文件的结论：**5492** 行判定为「否——不可合法为空」，**14** 行判定为「是——可合法为空」（10 处 `minItems: 0`——`owner_admission_bindings` 9 处、`recovery_observations` 1 处——以及 4 处被 1.0.2 改为条件分支的 `request_highwaters`/`admission_highwaters` 下限）。
- 30 个新文件的处理：其余为 `保留`；`保留（条件分支）` 17 处、`保留；1.0.2 起收窄` 4 处、`保留；1.0.1 起收紧` 1 处。

### 计数协调（实测）

实测各节数据行数决定本审计中物理存在的数据行数量。逐节实测计数为 A=107、B=14、C=5309、D=28、E=83、F=58、G=14，合计 **5613 行数据**。各节标题声明值之和为 **5599**，该值继续作为已记录的声明计数保留，但不决定实测物理行数。两者相差 14 行（`08-bmcp-protocol/schema-nonempty-audit.zh-CN.md:53`；`08-bmcp-protocol/schema-nonempty-audit.zh-CN.md:5629`；`08-bmcp-protocol/schema-nonempty-audit.zh-CN.md` §A；`08-bmcp-protocol/schema-nonempty-audit.zh-CN.md` §B；`08-bmcp-protocol/schema-nonempty-audit.zh-CN.md` §C；`08-bmcp-protocol/schema-nonempty-audit.zh-CN.md` §D；`08-bmcp-protocol/schema-nonempty-audit.zh-CN.md` §E；`08-bmcp-protocol/schema-nonempty-audit.zh-CN.md` §F；`08-bmcp-protocol/schema-nonempty-audit.zh-CN.md` §G）。

A 节标题声明 93 处约束，而其实测数据行共 107 行：`bmcp.applied-delivery-evidence-1.0.0.schema.json` 为 42 行，`bmcp.recovery-join-1.0.2.schema.json` 为 65 行。因此，A 节物理行数以 107 为准；93 继续作为原始声明计数保留，不替代该实测值（`08-bmcp-protocol/schema-nonempty-audit.zh-CN.md:53`；`08-bmcp-protocol/schema-nonempty-audit.zh-CN.md` §A）。

F 节标题声明 58 处约束，其实测数据行也为 58 行：RecoveryJoin 1.0.0 为 8 行，RecoveryJoin 1.0.1 为 50 行。F 节明确说明 1.0.2 已在 `88bf4875` 基线章节中审计，因此不在 F 节重复列出。这句话描述的是 F 节不重复列出的意图，不会否定 A 节中物理存在的 65 行 1.0.2 数据（`08-bmcp-protocol/schema-nonempty-audit.zh-CN.md:5629-5631`；`08-bmcp-protocol/schema-nonempty-audit.zh-CN.md` §A）。

Summary 中的 5506 个去重三元组、5599 处声明和另外登记的 93 处，继续作为原始聚合声明保留。它们不能与实测的 5613 个物理章节数据行混为一谈。物理审计行数以实测值为准；原始 Summary 数值仍可引用，但只能按照其声明的聚合口径解释（`08-bmcp-protocol/schema-nonempty-audit.zh-CN.md:22-26`）。
## 如何阅读本表

A 节是 `88bf4875` 的原始审计，原样保留。B–G 节审计 `#500` 合并的 30 个 schema，按协议家族分组。每个家族小节先给出家族级裁定——即得出逐行结论所依据的 schema 解读。其后的行是该裁定在每个 `(schema, pointer, constraint)` 三元组上的投影：裁定是判断，投影只是记账。若某字段语义与家族通例不同（条件分支、已被取代的修订、显式允许为空），该行单独给出裁定。

## 判定规则

required 属性不等于集合必须非空。required 数组键可以包含 `[]`。对 highwater，正数 observed count 或 COMPLETE_NON_EMPTY 状态意味着至少存在一项；零计数的 PARTIAL/NOT_ENUMERATED/UNAVAILABLE/UNKNOWN 状态可能没有可报告 highwater，不得合成。标识符、摘要、计数器、签名和 reason 在提供时不能是空值。

## A. 原始 `88bf4875` 盘点——2 个 schema、93 处约束

原样保留自本表上一修订。这些行由 `#505` 手写，未重新生成。

| schema | 位置 | 约束 | 可能合法为空？ | 处理 | 理由 |
|---|---|---|---|---|---|
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/issuer_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/sender_authority_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/sender_subject_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/audience` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/message_id` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须携带非空标识符或证据值。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/message_nonce` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须携带非空标识符或证据值。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/signing_sequence_namespace_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/signing_record_sequence` | `pattern=^(0\|[1-9][0-9]*)$` | 否——此分支要求值非空 | 保留并收窄条件 | 类型化计数器采用规范的非负十进制表示；空字符串不属于该数值域。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/signature_profile_id` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 空签名不包含认证材料。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/key_id_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/key_version` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 类型化序列、代际、epoch 或版本必须可在其命名空间内解析和比较。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/adapter_instance_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/runtime_session_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/delivery_id` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须携带非空标识符或证据值。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/delivery_attempt_id` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须携带非空标识符或证据值。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/inference_request_id` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须携带非空标识符或证据值。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/final_request_boundary_id` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须携带非空标识符或证据值。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/adapter_capability_epoch` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 类型化序列、代际、epoch 或版本必须可在其命名空间内解析和比较。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/adapter_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/runtime_instance_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/context_id` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须携带非空标识符或证据值。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/context_version` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 类型化序列、代际、epoch 或版本必须可在其命名空间内解析和比较。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/materialized_context_version` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 类型化序列、代际、epoch 或版本必须可在其命名空间内解析和比较。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/final_request_boundary_type` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须携带非空标识符或证据值。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/managed_region_id` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须携带非空标识符或证据值。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/managed_region_revision` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须携带非空标识符或证据值。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/managed_region_inventory_digest` | `pattern=^[0-9a-f]{64}$` | 否——此分支要求值非空 | 保留并收窄条件 | 摘要采用固定宽度的小写十六进制完整值；空串或不完整文本不是内容承诺。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/managed_region_digest` | `pattern=^[0-9a-f]{64}$` | 否——此分支要求值非空 | 保留并收窄条件 | 摘要采用固定宽度的小写十六进制完整值；空串或不完整文本不是内容承诺。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/digest_profile` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 摘要必须承载完整规范化内容承诺；空字符串不是摘要。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/evidence_issuer_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/evidence_schema_version` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 类型化序列、代际、epoch 或版本必须可在其命名空间内解析和比较。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/submission_monotonic_sequence` | `pattern=^(0\|[1-9][0-9]*)$` | 否——此分支要求值非空 | 保留并收窄条件 | 类型化计数器采用规范的非负十进制表示；空字符串不属于该数值域。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/correlation_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/causation_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/audit_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/c_submit_outcome_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/c_outcome_record_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/c_outcome_record_sequence` | `pattern=^(0\|[1-9][0-9]*)$` | 否——此分支要求值非空 | 保留并收窄条件 | 类型化计数器采用规范的非负十进制表示；空字符串不属于该数值域。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/c_outcome_payload_digest` | `pattern=^[0-9a-f]{64}$` | 否——此分支要求值非空 | 保留并收窄条件 | 摘要采用固定宽度的小写十六进制完整值；空串或不完整文本不是内容承诺。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/payload_digest` | `pattern=^[0-9a-f]{64}$` | 否——此分支要求值非空 | 保留并收窄条件 | 摘要采用固定宽度的小写十六进制完整值；空串或不完整文本不是内容承诺。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/signature` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 空签名不包含认证材料。 |
| `bmcp.applied-delivery-evidence-1.0.0.schema.json` | `/properties/integrity_proof_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/ref` | `pattern=^[A-Za-z][A-Za-z0-9._:/-]*$` | 否——此分支要求值非空 | 保留并收窄条件 | 引用必须以 ASCII 字母开头并包含标识符；空文本无法标识协议对象。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/digest` | `pattern=^[0-9a-f]{64}$` | 否——此分支要求值非空 | 保留并收窄条件 | 摘要采用固定宽度的小写十六进制完整值；空串或不完整文本不是内容承诺。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/counter` | `pattern=^(0\|[1-9][0-9]*)$` | 否——此分支要求值非空 | 保留并收窄条件 | 类型化计数器采用规范的非负十进制表示；空字符串不属于该数值域。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/ownerSnapshot/properties/request_ledger_query_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/ownerSnapshot/properties/admission_ledger_query_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/ownerSnapshot/properties/key_status_generation` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 类型化序列、代际、epoch 或版本必须可在其命名空间内解析和比较。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/ownerSnapshot/properties/request_complete_empty_proof_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/ownerSnapshot/properties/admission_complete_empty_proof_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/ownerSnapshot/allOf/0/then/properties/request_highwaters` | `minProperties=1` | 否——此分支要求值非空 | 保留并收窄条件 | 仅在已观察到至少一项或枚举状态为 COMPLETE_NON_EMPTY 时要求 map 非空；零计数的不完整/不可用状态仍允许为空。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/ownerSnapshot/allOf/1/then/properties/admission_highwaters` | `minProperties=1` | 否——此分支要求值非空 | 保留并收窄条件 | 仅在已观察到至少一项或枚举状态为 COMPLETE_NON_EMPTY 时要求 map 非空；零计数的不完整/不可用状态仍允许为空。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/noParticipantDisposition/properties/reason` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 空 reason 无法表达处置理由。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/noParticipantDisposition/properties/out_of_scope_proof_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/noParticipantDisposition/properties/out_of_scope_proof_digest` | `pattern=^[0-9a-f]{64}$` | 否——此分支要求值非空 | 保留并收窄条件 | 摘要采用固定宽度的小写十六进制完整值；空串或不完整文本不是内容承诺。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/jf10Join/properties/postgres_cluster_system_identifier` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 空值无法标识 PostgreSQL 集群。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/requestDisposition/properties/out_of_scope_proof_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/requestDisposition/properties/out_of_scope_proof_digest` | `pattern=^[0-9a-f]{64}$` | 否——此分支要求值非空 | 保留并收窄条件 | 摘要采用固定宽度的小写十六进制完整值；空串或不完整文本不是内容承诺。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/completeEmptyProof/properties/proof_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/completeEmptyProof/properties/owner_authority_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/completeEmptyProof/properties/scope_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/completeEmptyProof/properties/scope_generation` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 类型化序列、代际、epoch 或版本必须可在其命名空间内解析和比较。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/completeEmptyProof/properties/owner_ledger_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/completeEmptyProof/properties/owner_ledger_version` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 类型化序列、代际、epoch 或版本必须可在其命名空间内解析和比较。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/completeEmptyProof/properties/ledger_query_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/completeEmptyProof/properties/owner_high_water` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 类型化序列、代际、epoch 或版本必须可在其命名空间内解析和比较。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/completeEmptyProof/properties/canonical_empty_root` | `pattern=^[0-9a-f]{64}$` | 否——此分支要求值非空 | 保留并收窄条件 | 摘要采用固定宽度的小写十六进制完整值；空串或不完整文本不是内容承诺。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/completeEmptyProof/properties/key_status_generation` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 类型化序列、代际、epoch 或版本必须可在其命名空间内解析和比较。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/completeEmptyProof/properties/anti_rollback_anchor_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/completeEmptyProof/properties/signature_profile_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/completeEmptyProof/properties/signature_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/completeEmptyProof/properties/proof_digest` | `pattern=^[0-9a-f]{64}$` | 否——此分支要求值非空 | 保留并收窄条件 | 摘要采用固定宽度的小写十六进制完整值；空串或不完整文本不是内容承诺。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/outOfScopeProof/properties/proof_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/outOfScopeProof/properties/owner_authority_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/outOfScopeProof/properties/request_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/outOfScopeProof/properties/operation_identity_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/outOfScopeProof/properties/operation_digest` | `pattern=^[0-9a-f]{64}$` | 否——此分支要求值非空 | 保留并收窄条件 | 摘要采用固定宽度的小写十六进制完整值；空串或不完整文本不是内容承诺。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/outOfScopeProof/properties/target_class_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/outOfScopeProof/properties/scope_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/outOfScopeProof/properties/scope_generation` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 类型化序列、代际、epoch 或版本必须可在其命名空间内解析和比较。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/outOfScopeProof/properties/applicability_policy_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/outOfScopeProof/properties/reason_code` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 空 reason 无法表达处置理由。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/outOfScopeProof/properties/owner_ledger_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/outOfScopeProof/properties/owner_ledger_version` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 类型化序列、代际、epoch 或版本必须可在其命名空间内解析和比较。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/outOfScopeProof/properties/owner_high_water` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 类型化序列、代际、epoch 或版本必须可在其命名空间内解析和比较。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/outOfScopeProof/properties/ledger_query_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/outOfScopeProof/properties/key_status_generation` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 类型化序列、代际、epoch 或版本必须可在其命名空间内解析和比较。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/outOfScopeProof/properties/anti_rollback_anchor_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/outOfScopeProof/properties/signature_profile_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/outOfScopeProof/properties/signature_ref` | `minLength=1` | 否——此分支要求值非空 | 保留并收窄条件 | 字段出现时必须指向明确协议对象、Authority、接收方或资源；空字符串无法标识对象。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/outOfScopeProof/properties/proof_digest` | `pattern=^[0-9a-f]{64}$` | 否——此分支要求值非空 | 保留并收窄条件 | 摘要采用固定宽度的小写十六进制完整值；空串或不完整文本不是内容承诺。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/forgetFenceGeneration` | `pattern=^(0\|[1-9][0-9]*)$` | 否——此分支要求值非空 | 保留并收窄条件 | 该字段使用封闭规范词法表示；空字符串不属于该值域。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/properties/owner_admission_to_participant` | `required (array property)` | 是——结构上允许空数组 | 保留 required；不加 minItems | 没有 Owner admission→participant 关联边时为空。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/properties/owner_admission_no_participant` | `required (array property)` | 是——结构上允许空数组 | 保留 required；不加 minItems | 没有缺少 participant registration 的 Owner admission 时为空。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/properties/participant_to_owner_evidence` | `required (array property)` | 是——结构上允许空数组 | 保留 required；不加 minItems | 当前 cutoff 不存在 participant→owner evidence 关联边时为空。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/properties/jf10_participant_joins` | `required (array property)` | 是——结构上允许空数组 | 保留 required；不加 minItems | 没有纳入范围的 JF10 participant join 时为空。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/properties/owner_request_dispositions` | `required (array property)` | 是——结构上允许空数组 | 保留 required；不加 minItems | Owner request 集合为空时为空；completeness 与 difference 证据仍独立表达。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/properties/owner_snapshot_membership_proofs` | `required (array property)` | 是——结构上允许空数组 | 保留 required；不加 minItems | 没有 admission row 需要 membership proof 时为空；被引用的 proof 仍必须有对应记录。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/participantEvidenceJoin/properties/required_owner_set` | `required (array property)` | 是——结构上允许空数组 | 保留 required；不加 minItems | 结构上允许为空；具体 participant 是否允许没有 required owner，须由领域语义裁定。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/participantEvidenceJoin/properties/owner_evidence` | `required (array property)` | 是——结构上允许空数组 | 保留 required；不加 minItems | 结构上允许为空；具体 participant join 是否允许没有 owner evidence，须由领域语义裁定。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/differenceSets/properties/owner_registered_without_participant` | `required (array property)` | 是——结构上允许空数组 | 保留 required；不加 minItems | 为空表示未发现 owner 已注册但无 participant 的差异。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/differenceSets/properties/participant_without_primary_owner_admission` | `required (array property)` | 是——结构上允许空数组 | 保留 required；不加 minItems | 为空表示未发现 participant 缺少 primary owner admission 的差异。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/differenceSets/properties/participant_without_required_owner_evidence` | `required (array property)` | 是——结构上允许空数组 | 保留 required；不加 minItems | 为空表示未发现 participant 缺少 required owner evidence 的差异。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/differenceSets/properties/duplicate_or_conflicting_join_edges` | `required (array property)` | 是——结构上允许空数组 | 保留 required；不加 minItems | 为空表示未发现重复或冲突的 join edge。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/differenceSets/properties/unproved_not_registered_effects` | `required (array property)` | 是——结构上允许空数组 | 保留 required；不加 minItems | 为空表示未发现未证明的 not-registered effect。 |
| `bmcp.recovery-join-1.0.2.schema.json` | `/$defs/differenceSets/properties/owner_request_without_disposition` | `required (array property)` | 是——结构上允许空数组 | 保留 required；不加 minItems | 为空表示没有 owner request 缺少 disposition。 |

## B. `bmcp.applied-ack-*`——2 个文件、14 处约束

两个 JF10 prepare 确认 schema（`1.1.0-jf10-bridge`、`1.1.1-jf10-prepared-gid`）。受约束的字段全部是 PostgreSQL 引擎标识（集群 system identifier、database OID、prepare LSN、prepared GID、native XID）或不透明协议引用/摘要。裁定：没有任何字段存在合法的空状态——空的 system identifier 不指名集群，空的 LSN 不是 LSN。14 处约束全部保留。

| schema | 位置 | 约束 | 可能合法为空？ | 处理 | 理由 |
|---|---|---|---|---|---|
| `bmcp.applied-ack-1.1.0-jf10-bridge.schema.json` | `/$defs/opaqueRef` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.applied-ack-1.1.0-jf10-bridge.schema.json` | `/$defs/sha256` | `pattern=^[a-f0-9]{64}$` | 否——摘要为定宽内容承诺 | 保留 | 摘要必须是完整的定宽小写十六进制值；空串或不完整文本不构成内容承诺。 |
| `bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json` | `/$defs/engineNativeTransactionXidRef` | `minLength=1` | 否——引擎标识必须指名具体数据库对象 | 保留 | PostgreSQL 标识（集群 system identifier、database OID、native XID、prepared GID）必须指名具体引擎对象；空串不指名任何对象。 |
| `bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json` | `/$defs/opaqueRef` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json` | `/$defs/postgresDatabaseOid` | `minLength=1` | 否——引擎标识必须指名具体数据库对象 | 保留 | PostgreSQL 标识（集群 system identifier、database OID、native XID、prepared GID）必须指名具体引擎对象；空串不指名任何对象。 |
| `bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json` | `/$defs/postgresDatabaseOid` | `pattern=^[0-9]{1,10}$` | 否——引擎词法形式排除空串 | 保留 | 引擎标识使用其封闭词法（十进制 OID/XID、大写 `X/Y` 形式 LSN、GID 字符集）；空字符串不在值域内。 |
| `bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json` | `/$defs/postgresPrepareLsn` | `minLength=3` | 否——`X/Y` 形式 LSN 至少三字符 | 保留 | LSN 以 `X/Y` 十六进制段书写，最短合法形式为三字符；`minLength: 3` 只排除 pattern 本就拒绝的值。 |
| `bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json` | `/$defs/postgresPrepareLsn` | `pattern=^[0-9A-F]+/[0-9A-F]+$` | 否——引擎词法形式排除空串 | 保留 | 引擎标识使用其封闭词法（十进制 OID/XID、大写 `X/Y` 形式 LSN、GID 字符集）；空字符串不在值域内。 |
| `bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json` | `/$defs/postgresSystemIdentifier` | `minLength=1` | 否——引擎标识必须指名具体数据库对象 | 保留 | PostgreSQL 标识（集群 system identifier、database OID、native XID、prepared GID）必须指名具体引擎对象；空串不指名任何对象。 |
| `bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json` | `/$defs/postgresSystemIdentifier` | `pattern=^[0-9]{1,20}$` | 否——引擎词法形式排除空串 | 保留 | 引擎标识使用其封闭词法（十进制 OID/XID、大写 `X/Y` 形式 LSN、GID 字符集）；空字符串不在值域内。 |
| `bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json` | `/$defs/preparedParticipantRef` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json` | `/$defs/preparedTransactionGid` | `minLength=1` | 否——引擎标识必须指名具体数据库对象 | 保留 | PostgreSQL 标识（集群 system identifier、database OID、native XID、prepared GID）必须指名具体引擎对象；空串不指名任何对象。 |
| `bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json` | `/$defs/preparedTransactionGid` | `pattern=^[A-Za-z0-9_-]+$` | 否——引擎词法形式排除空串 | 保留 | 引擎标识使用其封闭词法（十进制 OID/XID、大写 `X/Y` 形式 LSN、GID 字符集）；空字符串不在值域内。 |
| `bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json` | `/$defs/sha256` | `pattern=^[a-f0-9]{64}$` | 否——摘要为定宽内容承诺 | 保留 | 摘要必须是完整的定宽小写十六进制值；空串或不完整文本不构成内容承诺。 |

## C. `bmcp.coc-jf10-unified-*`——18 个文件、5309 处约束

同一 envelope 家族的十八个修订（`1.2.0`–`1.2.17`）。各修订复用相同的 `$defs` 词汇，约束集合只增不减，同一字段在跨版本时语义不变。裁定：引用必须指向明确的协议对象或 Authority，摘要为完整的定宽承诺，计数器/代际/位置为规范的类型化记号，签名为认证材料，reason 表达裁定依据——均不得为空。三处结构约束在下文单独裁定：`owner_snapshots`（每个 Owner Authority 一份快照）、`owner_release_refs`（epoch 完成时三方 release）、`owner_admission_bindings`（不存在适用 admission 时显式为空）。

为满足仓库单文件 `<1,000` 行卫生规范（Issue #4109 / C-08），C 节共 5309 条非空约束已无损拆分为 6 个双语配对分片文件（由 `08-bmcp-protocol/schemas/test_nonempty_audit.py` 自动聚合校验）：

| 分片 | 文件 | 行号范围 | 约束条数 |
|---|---|---|---|
| 第 1/6 部分 | [`schema-nonempty-audit-c-part1.zh-CN.md`](./schema-nonempty-audit-c-part1.zh-CN.md) | 1–885 | 885 |
| 第 2/6 部分 | [`schema-nonempty-audit-c-part2.zh-CN.md`](./schema-nonempty-audit-c-part2.zh-CN.md) | 886–1770 | 885 |
| 第 3/6 部分 | [`schema-nonempty-audit-c-part3.zh-CN.md`](./schema-nonempty-audit-c-part3.zh-CN.md) | 1771–2655 | 885 |
| 第 4/6 部分 | [`schema-nonempty-audit-c-part4.zh-CN.md`](./schema-nonempty-audit-c-part4.zh-CN.md) | 2656–3540 | 885 |
| 第 5/6 部分 | [`schema-nonempty-audit-c-part5.zh-CN.md`](./schema-nonempty-audit-c-part5.zh-CN.md) | 3541–4425 | 885 |
| 第 6/6 部分 | [`schema-nonempty-audit-c-part6.zh-CN.md`](./schema-nonempty-audit-c-part6.zh-CN.md) | 4426–5309 | 884 |


## D. `bmcp.i-owner-snapshot-attestation-*`——1 个文件、28 处约束

一份对冻结 I 快照的 owner 签名证明：snapshot/gate/attestation 引用、ledger 查询证明、high-water、ledger 与集合根，以及签名。裁定与 COC 家族一致：标识、摘要、类型化记号与签名均不存在合法空值。28 处约束全部保留。

| schema | 位置 | 约束 | 可能合法为空？ | 处理 | 理由 |
|---|---|---|---|---|---|
| `bmcp.i-owner-snapshot-attestation-1.0.0.schema.json` | `/properties/admission_complete_empty_proof_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.i-owner-snapshot-attestation-1.0.0.schema.json` | `/properties/admission_high_water` | `minLength=1` | 否——类型化记号必须可解析可比较 | 保留 | 类型化序列、代际、epoch、位置或版本必须在声明的命名空间内可解析、可比较；空串没有位置。 |
| `bmcp.i-owner-snapshot-attestation-1.0.0.schema.json` | `/properties/admission_ledger_query_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.i-owner-snapshot-attestation-1.0.0.schema.json` | `/properties/admission_ledger_root` | `pattern=^[0-9a-f]{64}$` | 否——摘要为定宽内容承诺 | 保留 | 摘要必须是完整的定宽小写十六进制值；空串或不完整文本不构成内容承诺。 |
| `bmcp.i-owner-snapshot-attestation-1.0.0.schema.json` | `/properties/admission_set_digest` | `pattern=^[0-9a-f]{64}$` | 否——摘要为定宽内容承诺 | 保留 | 摘要必须是完整的定宽小写十六进制值；空串或不完整文本不构成内容承诺。 |
| `bmcp.i-owner-snapshot-attestation-1.0.0.schema.json` | `/properties/anti_rollback_anchor_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.i-owner-snapshot-attestation-1.0.0.schema.json` | `/properties/attestation_digest` | `pattern=^[0-9a-f]{64}$` | 否——摘要为定宽内容承诺 | 保留 | 摘要必须是完整的定宽小写十六进制值；空串或不完整文本不构成内容承诺。 |
| `bmcp.i-owner-snapshot-attestation-1.0.0.schema.json` | `/properties/attestation_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.i-owner-snapshot-attestation-1.0.0.schema.json` | `/properties/gate_generation` | `minLength=1` | 否——类型化记号必须可解析可比较 | 保留 | 类型化序列、代际、epoch、位置或版本必须在声明的命名空间内可解析、可比较；空串没有位置。 |
| `bmcp.i-owner-snapshot-attestation-1.0.0.schema.json` | `/properties/gate_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.i-owner-snapshot-attestation-1.0.0.schema.json` | `/properties/key_status_generation` | `minLength=1` | 否——类型化记号必须可解析可比较 | 保留 | 类型化序列、代际、epoch、位置或版本必须在声明的命名空间内可解析、可比较；空串没有位置。 |
| `bmcp.i-owner-snapshot-attestation-1.0.0.schema.json` | `/properties/owner_authority_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.i-owner-snapshot-attestation-1.0.0.schema.json` | `/properties/owner_ledger_root` | `pattern=^[0-9a-f]{64}$` | 否——摘要为定宽内容承诺 | 保留 | 摘要必须是完整的定宽小写十六进制值；空串或不完整文本不构成内容承诺。 |
| `bmcp.i-owner-snapshot-attestation-1.0.0.schema.json` | `/properties/owner_specific_high_waters/properties/inventory_epoch_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.i-owner-snapshot-attestation-1.0.0.schema.json` | `/properties/owner_specific_high_waters/properties/receipt_consume_high_water` | `minLength=1` | 否——类型化记号必须可解析可比较 | 保留 | 类型化序列、代际、epoch、位置或版本必须在声明的命名空间内可解析、可比较；空串没有位置。 |
| `bmcp.i-owner-snapshot-attestation-1.0.0.schema.json` | `/properties/owner_specific_high_waters/properties/receipt_issue_high_water` | `minLength=1` | 否——类型化记号必须可解析可比较 | 保留 | 类型化序列、代际、epoch、位置或版本必须在声明的命名空间内可解析、可比较；空串没有位置。 |
| `bmcp.i-owner-snapshot-attestation-1.0.0.schema.json` | `/properties/owner_specific_high_waters/properties/registry_snapshot_digest` | `pattern=^[0-9a-f]{64}$` | 否——摘要为定宽内容承诺 | 保留 | 摘要必须是完整的定宽小写十六进制值；空串或不完整文本不构成内容承诺。 |
| `bmcp.i-owner-snapshot-attestation-1.0.0.schema.json` | `/properties/owner_specific_high_waters/properties/relevant_entry_set_root` | `pattern=^[0-9a-f]{64}$` | 否——摘要为定宽内容承诺 | 保留 | 摘要必须是完整的定宽小写十六进制值；空串或不完整文本不构成内容承诺。 |
| `bmcp.i-owner-snapshot-attestation-1.0.0.schema.json` | `/properties/request_complete_empty_proof_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.i-owner-snapshot-attestation-1.0.0.schema.json` | `/properties/request_high_water` | `minLength=1` | 否——类型化记号必须可解析可比较 | 保留 | 类型化序列、代际、epoch、位置或版本必须在声明的命名空间内可解析、可比较；空串没有位置。 |
| `bmcp.i-owner-snapshot-attestation-1.0.0.schema.json` | `/properties/request_ledger_query_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.i-owner-snapshot-attestation-1.0.0.schema.json` | `/properties/request_ledger_root` | `pattern=^[0-9a-f]{64}$` | 否——摘要为定宽内容承诺 | 保留 | 摘要必须是完整的定宽小写十六进制值；空串或不完整文本不构成内容承诺。 |
| `bmcp.i-owner-snapshot-attestation-1.0.0.schema.json` | `/properties/request_set_digest` | `pattern=^[0-9a-f]{64}$` | 否——摘要为定宽内容承诺 | 保留 | 摘要必须是完整的定宽小写十六进制值；空串或不完整文本不构成内容承诺。 |
| `bmcp.i-owner-snapshot-attestation-1.0.0.schema.json` | `/properties/scope_generation` | `minLength=1` | 否——类型化记号必须可解析可比较 | 保留 | 类型化序列、代际、epoch、位置或版本必须在声明的命名空间内可解析、可比较；空串没有位置。 |
| `bmcp.i-owner-snapshot-attestation-1.0.0.schema.json` | `/properties/signature_profile_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.i-owner-snapshot-attestation-1.0.0.schema.json` | `/properties/signature_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.i-owner-snapshot-attestation-1.0.0.schema.json` | `/properties/snapshot_digest` | `pattern=^[0-9a-f]{64}$` | 否——摘要为定宽内容承诺 | 保留 | 摘要必须是完整的定宽小写十六进制值；空串或不完整文本不构成内容承诺。 |
| `bmcp.i-owner-snapshot-attestation-1.0.0.schema.json` | `/properties/snapshot_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |

## E. `bmcp.recovery-cutoff-*`——6 个文件、83 处约束

两阶段 cutoff 消息集的六个修订（`1.0.0`–`1.0.5`）。1.0.0 使用单一 enumeration status；自 1.0.1 起 owner snapshot 拆分 request/admission 枚举，epoch 完成要求三方 owner release。裁定：`minItems: 1` 的数组位于以 COMPLETE_NON_EMPTY 为条件的 `then` 分支（COMPLETE_EMPTY 分支将同一数组限制为 `maxItems: 0`），故它们不是无条件非空要求；`owner_snapshot_refs`/`owner_snapshot_digests` 虽为 `minProperties: 1`，但同时 `required: [I, D, C]`；`required_owner_release_refs` 在 1.0.0 为 `minItems: 1`，1.0.1+ 为 `minItems: 3`。

| schema | 位置 | 约束 | 可能合法为空？ | 处理 | 理由 |
|---|---|---|---|---|---|
| `bmcp.recovery-cutoff-1.0.0.schema.json` | `/$defs/admissionEntry/properties/not_registered_reason` | `minLength=1` | 否——空理由不表达任何裁定 | 保留 | reason 或 reason_code 必须说明该处置的依据；空字符串不表达任何理由。 |
| `bmcp.recovery-cutoff-1.0.0.schema.json` | `/$defs/counter` | `pattern=^(0\|[1-9][0-9]*)$` | 否——规范十进制值域不含空串 | 保留 | 该计数器使用规范的非负十进制表示；空字符串不在该值域内。 |
| `bmcp.recovery-cutoff-1.0.0.schema.json` | `/$defs/digest` | `pattern=^[0-9a-f]{64}$` | 否——摘要为定宽内容承诺 | 保留 | 摘要必须是完整的定宽小写十六进制值；空串或不完整文本不构成内容承诺。 |
| `bmcp.recovery-cutoff-1.0.0.schema.json` | `/$defs/envelope/properties/purpose` | `minLength=1` | 否——purpose 必须说明记录存在的原因 | 保留 | purpose 说明该记录为何存在；空字符串不说明任何内容，无法被审查。 |
| `bmcp.recovery-cutoff-1.0.0.schema.json` | `/$defs/epochCompleted/properties/required_owner_release_refs` | `minItems=1` | 否——至少需要一份 owner release | 保留；1.0.1 起收紧 | 1.0.0 在 epoch 完成时至少要求一份 owner release receipt；后续版本（1.0.1+）将同一字段收紧为 `minItems: 3`，本行记录冻结的 1.0.0 形态。 |
| `bmcp.recovery-cutoff-1.0.0.schema.json` | `/$defs/member/properties/not_registered_reason` | `minLength=1` | 否——空理由不表达任何裁定 | 保留 | reason 或 reason_code 必须说明该处置的依据；空字符串不表达任何理由。 |
| `bmcp.recovery-cutoff-1.0.0.schema.json` | `/$defs/ownerSnapshot/allOf/1/then/properties/members` | `minItems=1` | 否——本分支至少存在一个成员 | 保留（条件分支） | 该 `minItems: 1` 位于 enumeration status 为 COMPLETE_NON_EMPTY 的 `then` 分支；COMPLETE_EMPTY 分支将同一数组限制为 `maxItems: 0`。为空仅在另一分支合法。 |
| `bmcp.recovery-cutoff-1.0.0.schema.json` | `/$defs/ownerSnapshot/properties/secondary_high_waters/propertyNames` | `pattern=^[A-Z][A-Za-z0-9]*$` | 否——空属性名不是标识符 | 保留；并记录 schema 缺陷 | 该 pattern 拒绝空键，这正是本次审计要回答的问题。另一件独立的事：自 1.0.3 起，同级的 `allOf` 分支要求 `secondary_high_waters` 含 `receipt_issue`、`producer_registration`、`provider_attempt` 等键，而这些 snake_case 名称不匹配 `^[A-Z][A-Za-z0-9]*$`。在 1.0.3–1.0.5 中，owner_kind 为 I/D/C 时两条规则无法同时满足。本次审计不改 schema，也不为这一冲突编造结论：约束在“是否可空”问题上保留，命名冲突另行记录，需 Owner H 裁定。 |
| `bmcp.recovery-cutoff-1.0.0.schema.json` | `/$defs/participantManifest/allOf/1/then/properties/participant_refs` | `minItems=1` | 否——本分支至少存在一个 participant | 保留（条件分支） | 以 COMPLETE_NON_EMPTY 为条件：非空的 manifest 前缀必须列出至少一个 participant；COMPLETE_EMPTY 分支则设为 `maxItems: 0`。 |
| `bmcp.recovery-cutoff-1.0.0.schema.json` | `/$defs/recoveryBatch/properties/owner_snapshot_digests` | `minProperties=1` | 否——batch 必须绑定全部 owner snapshot 摘要 | 保留 | 与 owner_snapshot_refs 同形：`required: [I, D, C]` 且键限定为 I/D/C，三项强制，故 `minProperties: 1` 下限必然满足。 |
| `bmcp.recovery-cutoff-1.0.0.schema.json` | `/$defs/recoveryBatch/properties/owner_snapshot_refs` | `minProperties=1` | 否——batch 必须绑定全部 owner snapshot | 保留 | 该映射同时 `required: [I, D, C]` 且 `propertyNames` 限定为这三个键，故三项为强制；`minProperties: 1` 是更弱的下限，实际必然满足。 |
| `bmcp.recovery-cutoff-1.0.0.schema.json` | `/$defs/ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.recovery-cutoff-1.0.0.schema.json` | `/$defs/ref` | `pattern=^[A-Za-z][A-Za-z0-9._:/-]*$` | 否——封闭词法形式排除空串 | 保留 | 引用使用封闭词法 `^[A-Za-z][A-Za-z0-9._:/-]*$`；首字符为 ASCII 字母，空字符串本就不在值域内。 |
| `bmcp.recovery-cutoff-1.0.1.schema.json` | `/$defs/admissionEntry/properties/not_registered_reason` | `minLength=1` | 否——空理由不表达任何裁定 | 保留 | reason 或 reason_code 必须说明该处置的依据；空字符串不表达任何理由。 |
| `bmcp.recovery-cutoff-1.0.1.schema.json` | `/$defs/counter` | `pattern=^(0\|[1-9][0-9]*)$` | 否——规范十进制值域不含空串 | 保留 | 该计数器使用规范的非负十进制表示；空字符串不在该值域内。 |
| `bmcp.recovery-cutoff-1.0.1.schema.json` | `/$defs/digest` | `pattern=^[0-9a-f]{64}$` | 否——摘要为定宽内容承诺 | 保留 | 摘要必须是完整的定宽小写十六进制值；空串或不完整文本不构成内容承诺。 |
| `bmcp.recovery-cutoff-1.0.1.schema.json` | `/$defs/envelope/properties/purpose` | `minLength=1` | 否——purpose 必须说明记录存在的原因 | 保留 | purpose 说明该记录为何存在；空字符串不说明任何内容，无法被审查。 |
| `bmcp.recovery-cutoff-1.0.1.schema.json` | `/$defs/epochCompleted/properties/required_owner_release_refs` | `minItems=3` | 否——三方 release 齐备 | 保留 | 自 1.0.1 起，epoch 完成记录必须携带每个 Owner Authority 的 release receipt；少于三份说明有 Owner 未完成该轮。 |
| `bmcp.recovery-cutoff-1.0.1.schema.json` | `/$defs/member/properties/not_registered_reason` | `minLength=1` | 否——空理由不表达任何裁定 | 保留 | reason 或 reason_code 必须说明该处置的依据；空字符串不表达任何理由。 |
| `bmcp.recovery-cutoff-1.0.1.schema.json` | `/$defs/ownerSnapshot/allOf/1/then/properties/request_members` | `minItems=1` | 否——本分支至少枚举出一项 request | 保留（条件分支） | 以 request_enumeration_status 为 COMPLETE_NON_EMPTY 为条件；COMPLETE_EMPTY 分支要求 `maxItems: 0` 且计数为 0，故空数组不可能同时满足两个分支。 |
| `bmcp.recovery-cutoff-1.0.1.schema.json` | `/$defs/ownerSnapshot/allOf/3/then/properties/admission_members` | `minItems=1` | 否——本分支至少枚举出一项 admission | 保留（条件分支） | 以 admission_enumeration_status 为 COMPLETE_NON_EMPTY 为条件；COMPLETE_EMPTY 分支要求 `maxItems: 0` 且计数为 0。 |
| `bmcp.recovery-cutoff-1.0.1.schema.json` | `/$defs/ownerSnapshot/properties/secondary_high_waters/propertyNames` | `pattern=^[A-Z][A-Za-z0-9]*$` | 否——空属性名不是标识符 | 保留；并记录 schema 缺陷 | 该 pattern 拒绝空键，这正是本次审计要回答的问题。另一件独立的事：自 1.0.3 起，同级的 `allOf` 分支要求 `secondary_high_waters` 含 `receipt_issue`、`producer_registration`、`provider_attempt` 等键，而这些 snake_case 名称不匹配 `^[A-Z][A-Za-z0-9]*$`。在 1.0.3–1.0.5 中，owner_kind 为 I/D/C 时两条规则无法同时满足。本次审计不改 schema，也不为这一冲突编造结论：约束在“是否可空”问题上保留，命名冲突另行记录，需 Owner H 裁定。 |
| `bmcp.recovery-cutoff-1.0.1.schema.json` | `/$defs/participantManifest/allOf/1/then/properties/participant_entries` | `minItems=1` | 否——本分支至少存在一条 participant 记录 | 保留（条件分支） | 以 enumeration_status 为 COMPLETE_NON_EMPTY 为条件；COMPLETE_EMPTY 分支要求 `maxItems: 0` 且 participant_count 为 0。 |
| `bmcp.recovery-cutoff-1.0.1.schema.json` | `/$defs/recoveryBatch/properties/owner_snapshot_digests` | `minProperties=1` | 否——batch 必须绑定全部 owner snapshot 摘要 | 保留 | 与 owner_snapshot_refs 同形：`required: [I, D, C]` 且键限定为 I/D/C，三项强制，故 `minProperties: 1` 下限必然满足。 |
| `bmcp.recovery-cutoff-1.0.1.schema.json` | `/$defs/recoveryBatch/properties/owner_snapshot_refs` | `minProperties=1` | 否——batch 必须绑定全部 owner snapshot | 保留 | 该映射同时 `required: [I, D, C]` 且 `propertyNames` 限定为这三个键，故三项为强制；`minProperties: 1` 是更弱的下限，实际必然满足。 |
| `bmcp.recovery-cutoff-1.0.1.schema.json` | `/$defs/ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.recovery-cutoff-1.0.1.schema.json` | `/$defs/ref` | `pattern=^[A-Za-z][A-Za-z0-9._:/-]*$` | 否——封闭词法形式排除空串 | 保留 | 引用使用封闭词法 `^[A-Za-z][A-Za-z0-9._:/-]*$`；首字符为 ASCII 字母，空字符串本就不在值域内。 |
| `bmcp.recovery-cutoff-1.0.2.schema.json` | `/$defs/admissionEntry/properties/not_registered_reason` | `minLength=1` | 否——空理由不表达任何裁定 | 保留 | reason 或 reason_code 必须说明该处置的依据；空字符串不表达任何理由。 |
| `bmcp.recovery-cutoff-1.0.2.schema.json` | `/$defs/counter` | `pattern=^(0\|[1-9][0-9]*)$` | 否——规范十进制值域不含空串 | 保留 | 该计数器使用规范的非负十进制表示；空字符串不在该值域内。 |
| `bmcp.recovery-cutoff-1.0.2.schema.json` | `/$defs/digest` | `pattern=^[0-9a-f]{64}$` | 否——摘要为定宽内容承诺 | 保留 | 摘要必须是完整的定宽小写十六进制值；空串或不完整文本不构成内容承诺。 |
| `bmcp.recovery-cutoff-1.0.2.schema.json` | `/$defs/envelope/properties/purpose` | `minLength=1` | 否——purpose 必须说明记录存在的原因 | 保留 | purpose 说明该记录为何存在；空字符串不说明任何内容，无法被审查。 |
| `bmcp.recovery-cutoff-1.0.2.schema.json` | `/$defs/epochCompleted/properties/required_owner_release_refs` | `minItems=3` | 否——三方 release 齐备 | 保留 | 自 1.0.1 起，epoch 完成记录必须携带每个 Owner Authority 的 release receipt；少于三份说明有 Owner 未完成该轮。 |
| `bmcp.recovery-cutoff-1.0.2.schema.json` | `/$defs/member/properties/not_registered_reason` | `minLength=1` | 否——空理由不表达任何裁定 | 保留 | reason 或 reason_code 必须说明该处置的依据；空字符串不表达任何理由。 |
| `bmcp.recovery-cutoff-1.0.2.schema.json` | `/$defs/ownerSnapshot/allOf/1/then/properties/request_members` | `minItems=1` | 否——本分支至少枚举出一项 request | 保留（条件分支） | 以 request_enumeration_status 为 COMPLETE_NON_EMPTY 为条件；COMPLETE_EMPTY 分支要求 `maxItems: 0` 且计数为 0，故空数组不可能同时满足两个分支。 |
| `bmcp.recovery-cutoff-1.0.2.schema.json` | `/$defs/ownerSnapshot/allOf/3/then/properties/admission_members` | `minItems=1` | 否——本分支至少枚举出一项 admission | 保留（条件分支） | 以 admission_enumeration_status 为 COMPLETE_NON_EMPTY 为条件；COMPLETE_EMPTY 分支要求 `maxItems: 0` 且计数为 0。 |
| `bmcp.recovery-cutoff-1.0.2.schema.json` | `/$defs/ownerSnapshot/properties/secondary_high_waters/propertyNames` | `pattern=^[A-Z][A-Za-z0-9]*$` | 否——空属性名不是标识符 | 保留；并记录 schema 缺陷 | 该 pattern 拒绝空键，这正是本次审计要回答的问题。另一件独立的事：自 1.0.3 起，同级的 `allOf` 分支要求 `secondary_high_waters` 含 `receipt_issue`、`producer_registration`、`provider_attempt` 等键，而这些 snake_case 名称不匹配 `^[A-Z][A-Za-z0-9]*$`。在 1.0.3–1.0.5 中，owner_kind 为 I/D/C 时两条规则无法同时满足。本次审计不改 schema，也不为这一冲突编造结论：约束在“是否可空”问题上保留，命名冲突另行记录，需 Owner H 裁定。 |
| `bmcp.recovery-cutoff-1.0.2.schema.json` | `/$defs/participantManifest/allOf/1/then/properties/participant_entries` | `minItems=1` | 否——本分支至少存在一条 participant 记录 | 保留（条件分支） | 以 enumeration_status 为 COMPLETE_NON_EMPTY 为条件；COMPLETE_EMPTY 分支要求 `maxItems: 0` 且 participant_count 为 0。 |
| `bmcp.recovery-cutoff-1.0.2.schema.json` | `/$defs/recoveryBatch/properties/owner_snapshot_digests` | `minProperties=1` | 否——batch 必须绑定全部 owner snapshot 摘要 | 保留 | 与 owner_snapshot_refs 同形：`required: [I, D, C]` 且键限定为 I/D/C，三项强制，故 `minProperties: 1` 下限必然满足。 |
| `bmcp.recovery-cutoff-1.0.2.schema.json` | `/$defs/recoveryBatch/properties/owner_snapshot_refs` | `minProperties=1` | 否——batch 必须绑定全部 owner snapshot | 保留 | 该映射同时 `required: [I, D, C]` 且 `propertyNames` 限定为这三个键，故三项为强制；`minProperties: 1` 是更弱的下限，实际必然满足。 |
| `bmcp.recovery-cutoff-1.0.2.schema.json` | `/$defs/ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.recovery-cutoff-1.0.2.schema.json` | `/$defs/ref` | `pattern=^[A-Za-z][A-Za-z0-9._:/-]*$` | 否——封闭词法形式排除空串 | 保留 | 引用使用封闭词法 `^[A-Za-z][A-Za-z0-9._:/-]*$`；首字符为 ASCII 字母，空字符串本就不在值域内。 |
| `bmcp.recovery-cutoff-1.0.3.schema.json` | `/$defs/admissionEntry/properties/not_registered_reason` | `minLength=1` | 否——空理由不表达任何裁定 | 保留 | reason 或 reason_code 必须说明该处置的依据；空字符串不表达任何理由。 |
| `bmcp.recovery-cutoff-1.0.3.schema.json` | `/$defs/counter` | `pattern=^(0\|[1-9][0-9]*)$` | 否——规范十进制值域不含空串 | 保留 | 该计数器使用规范的非负十进制表示；空字符串不在该值域内。 |
| `bmcp.recovery-cutoff-1.0.3.schema.json` | `/$defs/digest` | `pattern=^[0-9a-f]{64}$` | 否——摘要为定宽内容承诺 | 保留 | 摘要必须是完整的定宽小写十六进制值；空串或不完整文本不构成内容承诺。 |
| `bmcp.recovery-cutoff-1.0.3.schema.json` | `/$defs/envelope/properties/purpose` | `minLength=1` | 否——purpose 必须说明记录存在的原因 | 保留 | purpose 说明该记录为何存在；空字符串不说明任何内容，无法被审查。 |
| `bmcp.recovery-cutoff-1.0.3.schema.json` | `/$defs/epochCompleted/properties/required_owner_release_refs` | `minItems=3` | 否——三方 release 齐备 | 保留 | 自 1.0.1 起，epoch 完成记录必须携带每个 Owner Authority 的 release receipt；少于三份说明有 Owner 未完成该轮。 |
| `bmcp.recovery-cutoff-1.0.3.schema.json` | `/$defs/member/properties/not_registered_reason` | `minLength=1` | 否——空理由不表达任何裁定 | 保留 | reason 或 reason_code 必须说明该处置的依据；空字符串不表达任何理由。 |
| `bmcp.recovery-cutoff-1.0.3.schema.json` | `/$defs/ownerSnapshot/allOf/1/then/properties/request_members` | `minItems=1` | 否——本分支至少枚举出一项 request | 保留（条件分支） | 以 request_enumeration_status 为 COMPLETE_NON_EMPTY 为条件；COMPLETE_EMPTY 分支要求 `maxItems: 0` 且计数为 0，故空数组不可能同时满足两个分支。 |
| `bmcp.recovery-cutoff-1.0.3.schema.json` | `/$defs/ownerSnapshot/allOf/3/then/properties/admission_members` | `minItems=1` | 否——本分支至少枚举出一项 admission | 保留（条件分支） | 以 admission_enumeration_status 为 COMPLETE_NON_EMPTY 为条件；COMPLETE_EMPTY 分支要求 `maxItems: 0` 且计数为 0。 |
| `bmcp.recovery-cutoff-1.0.3.schema.json` | `/$defs/ownerSnapshot/properties/secondary_high_waters/propertyNames` | `pattern=^[A-Z][A-Za-z0-9]*$` | 否——空属性名不是标识符 | 保留；并记录 schema 缺陷 | 该 pattern 拒绝空键，这正是本次审计要回答的问题。另一件独立的事：自 1.0.3 起，同级的 `allOf` 分支要求 `secondary_high_waters` 含 `receipt_issue`、`producer_registration`、`provider_attempt` 等键，而这些 snake_case 名称不匹配 `^[A-Z][A-Za-z0-9]*$`。在 1.0.3–1.0.5 中，owner_kind 为 I/D/C 时两条规则无法同时满足。本次审计不改 schema，也不为这一冲突编造结论：约束在“是否可空”问题上保留，命名冲突另行记录，需 Owner H 裁定。 |
| `bmcp.recovery-cutoff-1.0.3.schema.json` | `/$defs/participantManifest/allOf/1/then/properties/participant_entries` | `minItems=1` | 否——本分支至少存在一条 participant 记录 | 保留（条件分支） | 以 enumeration_status 为 COMPLETE_NON_EMPTY 为条件；COMPLETE_EMPTY 分支要求 `maxItems: 0` 且 participant_count 为 0。 |
| `bmcp.recovery-cutoff-1.0.3.schema.json` | `/$defs/recoveryBatch/properties/owner_snapshot_digests` | `minProperties=1` | 否——batch 必须绑定全部 owner snapshot 摘要 | 保留 | 与 owner_snapshot_refs 同形：`required: [I, D, C]` 且键限定为 I/D/C，三项强制，故 `minProperties: 1` 下限必然满足。 |
| `bmcp.recovery-cutoff-1.0.3.schema.json` | `/$defs/recoveryBatch/properties/owner_snapshot_refs` | `minProperties=1` | 否——batch 必须绑定全部 owner snapshot | 保留 | 该映射同时 `required: [I, D, C]` 且 `propertyNames` 限定为这三个键，故三项为强制；`minProperties: 1` 是更弱的下限，实际必然满足。 |
| `bmcp.recovery-cutoff-1.0.3.schema.json` | `/$defs/ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.recovery-cutoff-1.0.3.schema.json` | `/$defs/ref` | `pattern=^[A-Za-z][A-Za-z0-9._:/-]*$` | 否——封闭词法形式排除空串 | 保留 | 引用使用封闭词法 `^[A-Za-z][A-Za-z0-9._:/-]*$`；首字符为 ASCII 字母，空字符串本就不在值域内。 |
| `bmcp.recovery-cutoff-1.0.4.schema.json` | `/$defs/admissionEntry/properties/not_registered_reason` | `minLength=1` | 否——空理由不表达任何裁定 | 保留 | reason 或 reason_code 必须说明该处置的依据；空字符串不表达任何理由。 |
| `bmcp.recovery-cutoff-1.0.4.schema.json` | `/$defs/counter` | `pattern=^(0\|[1-9][0-9]*)$` | 否——规范十进制值域不含空串 | 保留 | 该计数器使用规范的非负十进制表示；空字符串不在该值域内。 |
| `bmcp.recovery-cutoff-1.0.4.schema.json` | `/$defs/digest` | `pattern=^[0-9a-f]{64}$` | 否——摘要为定宽内容承诺 | 保留 | 摘要必须是完整的定宽小写十六进制值；空串或不完整文本不构成内容承诺。 |
| `bmcp.recovery-cutoff-1.0.4.schema.json` | `/$defs/envelope/properties/purpose` | `minLength=1` | 否——purpose 必须说明记录存在的原因 | 保留 | purpose 说明该记录为何存在；空字符串不说明任何内容，无法被审查。 |
| `bmcp.recovery-cutoff-1.0.4.schema.json` | `/$defs/epochCompleted/properties/required_owner_release_refs` | `minItems=3` | 否——三方 release 齐备 | 保留 | 自 1.0.1 起，epoch 完成记录必须携带每个 Owner Authority 的 release receipt；少于三份说明有 Owner 未完成该轮。 |
| `bmcp.recovery-cutoff-1.0.4.schema.json` | `/$defs/member/properties/not_registered_reason` | `minLength=1` | 否——空理由不表达任何裁定 | 保留 | reason 或 reason_code 必须说明该处置的依据；空字符串不表达任何理由。 |
| `bmcp.recovery-cutoff-1.0.4.schema.json` | `/$defs/ownerSnapshot/allOf/1/then/properties/request_members` | `minItems=1` | 否——本分支至少枚举出一项 request | 保留（条件分支） | 以 request_enumeration_status 为 COMPLETE_NON_EMPTY 为条件；COMPLETE_EMPTY 分支要求 `maxItems: 0` 且计数为 0，故空数组不可能同时满足两个分支。 |
| `bmcp.recovery-cutoff-1.0.4.schema.json` | `/$defs/ownerSnapshot/allOf/3/then/properties/admission_members` | `minItems=1` | 否——本分支至少枚举出一项 admission | 保留（条件分支） | 以 admission_enumeration_status 为 COMPLETE_NON_EMPTY 为条件；COMPLETE_EMPTY 分支要求 `maxItems: 0` 且计数为 0。 |
| `bmcp.recovery-cutoff-1.0.4.schema.json` | `/$defs/ownerSnapshot/properties/secondary_high_waters/propertyNames` | `pattern=^[A-Z][A-Za-z0-9]*$` | 否——空属性名不是标识符 | 保留；并记录 schema 缺陷 | 该 pattern 拒绝空键，这正是本次审计要回答的问题。另一件独立的事：自 1.0.3 起，同级的 `allOf` 分支要求 `secondary_high_waters` 含 `receipt_issue`、`producer_registration`、`provider_attempt` 等键，而这些 snake_case 名称不匹配 `^[A-Z][A-Za-z0-9]*$`。在 1.0.3–1.0.5 中，owner_kind 为 I/D/C 时两条规则无法同时满足。本次审计不改 schema，也不为这一冲突编造结论：约束在“是否可空”问题上保留，命名冲突另行记录，需 Owner H 裁定。 |
| `bmcp.recovery-cutoff-1.0.4.schema.json` | `/$defs/participantManifest/allOf/1/then/properties/participant_entries` | `minItems=1` | 否——本分支至少存在一条 participant 记录 | 保留（条件分支） | 以 enumeration_status 为 COMPLETE_NON_EMPTY 为条件；COMPLETE_EMPTY 分支要求 `maxItems: 0` 且 participant_count 为 0。 |
| `bmcp.recovery-cutoff-1.0.4.schema.json` | `/$defs/recoveryBatch/properties/owner_snapshot_digests` | `minProperties=1` | 否——batch 必须绑定全部 owner snapshot 摘要 | 保留 | 与 owner_snapshot_refs 同形：`required: [I, D, C]` 且键限定为 I/D/C，三项强制，故 `minProperties: 1` 下限必然满足。 |
| `bmcp.recovery-cutoff-1.0.4.schema.json` | `/$defs/recoveryBatch/properties/owner_snapshot_refs` | `minProperties=1` | 否——batch 必须绑定全部 owner snapshot | 保留 | 该映射同时 `required: [I, D, C]` 且 `propertyNames` 限定为这三个键，故三项为强制；`minProperties: 1` 是更弱的下限，实际必然满足。 |
| `bmcp.recovery-cutoff-1.0.4.schema.json` | `/$defs/ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.recovery-cutoff-1.0.4.schema.json` | `/$defs/ref` | `pattern=^[A-Za-z][A-Za-z0-9._:/-]*$` | 否——封闭词法形式排除空串 | 保留 | 引用使用封闭词法 `^[A-Za-z][A-Za-z0-9._:/-]*$`；首字符为 ASCII 字母，空字符串本就不在值域内。 |
| `bmcp.recovery-cutoff-1.0.5.schema.json` | `/$defs/admissionEntry/properties/not_registered_reason` | `minLength=1` | 否——空理由不表达任何裁定 | 保留 | reason 或 reason_code 必须说明该处置的依据；空字符串不表达任何理由。 |
| `bmcp.recovery-cutoff-1.0.5.schema.json` | `/$defs/counter` | `pattern=^(0\|[1-9][0-9]*)$` | 否——规范十进制值域不含空串 | 保留 | 该计数器使用规范的非负十进制表示；空字符串不在该值域内。 |
| `bmcp.recovery-cutoff-1.0.5.schema.json` | `/$defs/digest` | `pattern=^[0-9a-f]{64}$` | 否——摘要为定宽内容承诺 | 保留 | 摘要必须是完整的定宽小写十六进制值；空串或不完整文本不构成内容承诺。 |
| `bmcp.recovery-cutoff-1.0.5.schema.json` | `/$defs/envelope/properties/purpose` | `minLength=1` | 否——purpose 必须说明记录存在的原因 | 保留 | purpose 说明该记录为何存在；空字符串不说明任何内容，无法被审查。 |
| `bmcp.recovery-cutoff-1.0.5.schema.json` | `/$defs/epochCompleted/properties/required_owner_release_refs` | `minItems=3` | 否——三方 release 齐备 | 保留 | 自 1.0.1 起，epoch 完成记录必须携带每个 Owner Authority 的 release receipt；少于三份说明有 Owner 未完成该轮。 |
| `bmcp.recovery-cutoff-1.0.5.schema.json` | `/$defs/member/properties/not_registered_reason` | `minLength=1` | 否——空理由不表达任何裁定 | 保留 | reason 或 reason_code 必须说明该处置的依据；空字符串不表达任何理由。 |
| `bmcp.recovery-cutoff-1.0.5.schema.json` | `/$defs/ownerSnapshot/allOf/1/then/properties/request_members` | `minItems=1` | 否——本分支至少枚举出一项 request | 保留（条件分支） | 以 request_enumeration_status 为 COMPLETE_NON_EMPTY 为条件；COMPLETE_EMPTY 分支要求 `maxItems: 0` 且计数为 0，故空数组不可能同时满足两个分支。 |
| `bmcp.recovery-cutoff-1.0.5.schema.json` | `/$defs/ownerSnapshot/allOf/3/then/properties/admission_members` | `minItems=1` | 否——本分支至少枚举出一项 admission | 保留（条件分支） | 以 admission_enumeration_status 为 COMPLETE_NON_EMPTY 为条件；COMPLETE_EMPTY 分支要求 `maxItems: 0` 且计数为 0。 |
| `bmcp.recovery-cutoff-1.0.5.schema.json` | `/$defs/ownerSnapshot/properties/secondary_high_waters/propertyNames` | `pattern=^[A-Z][A-Za-z0-9]*$` | 否——空属性名不是标识符 | 保留；并记录 schema 缺陷 | 该 pattern 拒绝空键，这正是本次审计要回答的问题。另一件独立的事：自 1.0.3 起，同级的 `allOf` 分支要求 `secondary_high_waters` 含 `receipt_issue`、`producer_registration`、`provider_attempt` 等键，而这些 snake_case 名称不匹配 `^[A-Z][A-Za-z0-9]*$`。在 1.0.3–1.0.5 中，owner_kind 为 I/D/C 时两条规则无法同时满足。本次审计不改 schema，也不为这一冲突编造结论：约束在“是否可空”问题上保留，命名冲突另行记录，需 Owner H 裁定。 |
| `bmcp.recovery-cutoff-1.0.5.schema.json` | `/$defs/participantManifest/allOf/1/then/properties/participant_entries` | `minItems=1` | 否——本分支至少存在一条 participant 记录 | 保留（条件分支） | 以 enumeration_status 为 COMPLETE_NON_EMPTY 为条件；COMPLETE_EMPTY 分支要求 `maxItems: 0` 且 participant_count 为 0。 |
| `bmcp.recovery-cutoff-1.0.5.schema.json` | `/$defs/recoveryBatch/properties/owner_snapshot_digests` | `minProperties=1` | 否——batch 必须绑定全部 owner snapshot 摘要 | 保留 | 与 owner_snapshot_refs 同形：`required: [I, D, C]` 且键限定为 I/D/C，三项强制，故 `minProperties: 1` 下限必然满足。 |
| `bmcp.recovery-cutoff-1.0.5.schema.json` | `/$defs/recoveryBatch/properties/owner_snapshot_refs` | `minProperties=1` | 否——batch 必须绑定全部 owner snapshot | 保留 | 该映射同时 `required: [I, D, C]` 且 `propertyNames` 限定为这三个键，故三项为强制；`minProperties: 1` 是更弱的下限，实际必然满足。 |
| `bmcp.recovery-cutoff-1.0.5.schema.json` | `/$defs/ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.recovery-cutoff-1.0.5.schema.json` | `/$defs/ref` | `pattern=^[A-Za-z][A-Za-z0-9._:/-]*$` | 否——封闭词法形式排除空串 | 保留 | 引用使用封闭词法 `^[A-Za-z][A-Za-z0-9._:/-]*$`；首字符为 ASCII 字母，空字符串本就不在值域内。 |

## F. `bmcp.recovery-join-*`（1.0.0、1.0.1）——2 个文件、58 处约束

Owner snapshot 关联证据。此处审计 `1.0.0` 与 `1.0.1`；`1.0.2` 已在上方 `88bf4875` 基线小节中审计，不再重复。裁定：全部引用、摘要、计数器与代际不得为空，理由同其他家族；唯一有争议的是 `request_highwaters`/`admission_highwaters`——1.0.0/1.0.1 无条件要求非空，1.0.2 改为条件分支。以 1.0.2 的形态为正确裁定；早期两版的无条件下限仅因版本已冻结而原样保留。

| schema | 位置 | 约束 | 可能合法为空？ | 处理 | 理由 |
|---|---|---|---|---|---|
| `bmcp.recovery-join-1.0.0.schema.json` | `/$defs/counter` | `pattern=^(0\|[1-9][0-9]*)$` | 否——规范十进制值域不含空串 | 保留 | 该计数器使用规范的非负十进制表示；空字符串不在该值域内。 |
| `bmcp.recovery-join-1.0.0.schema.json` | `/$defs/digest` | `pattern=^[0-9a-f]{64}$` | 否——摘要为定宽内容承诺 | 保留 | 摘要必须是完整的定宽小写十六进制值；空串或不完整文本不构成内容承诺。 |
| `bmcp.recovery-join-1.0.0.schema.json` | `/$defs/jf10Join/properties/postgres_cluster_system_identifier` | `minLength=1` | 否——引擎标识必须指名具体数据库对象 | 保留 | PostgreSQL 标识（集群 system identifier、database OID、native XID、prepared GID）必须指名具体引擎对象；空串不指名任何对象。 |
| `bmcp.recovery-join-1.0.0.schema.json` | `/$defs/noParticipantDisposition/properties/reason` | `minLength=1` | 否——空理由不表达任何裁定 | 保留 | reason 或 reason_code 必须说明该处置的依据；空字符串不表达任何理由。 |
| `bmcp.recovery-join-1.0.0.schema.json` | `/$defs/ownerSnapshot/properties/admission_highwaters` | `minProperties=1` | 是——仅在未观测到 admission 时合法 | 保留；1.0.2 起收窄 | 与 request_highwaters 对称：1.0.0/1.0.1 无条件要求非空，1.0.2 改为以“观测计数为正或 COMPLETE_NON_EMPTY”为条件。以 1.0.2 的裁定为准；早期下限作为冻结产物保留。 |
| `bmcp.recovery-join-1.0.0.schema.json` | `/$defs/ownerSnapshot/properties/request_highwaters` | `minProperties=1` | 是——仅在未观测到 request 时合法 | 保留；1.0.2 起收窄 | 1.0.0 与 1.0.1 无条件要求该映射非空。1.0.2 改为以“观测计数为正或 COMPLETE_NON_EMPTY”为条件的分支，故零计数的 PARTIAL/NOT_ENUMERATED/UNAVAILABLE/UNKNOWN 快照可以不带 high-water。1.0.2 的形态是正确的裁定；早期版本的无条件下限作为冻结产物原样保留。 |
| `bmcp.recovery-join-1.0.0.schema.json` | `/$defs/ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.recovery-join-1.0.0.schema.json` | `/$defs/ref` | `pattern=^[A-Za-z][A-Za-z0-9._:/-]*$` | 否——封闭词法形式排除空串 | 保留 | 引用使用封闭词法 `^[A-Za-z][A-Za-z0-9._:/-]*$`；首字符为 ASCII 字母，空字符串本就不在值域内。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/completeEmptyProof/properties/anti_rollback_anchor_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/completeEmptyProof/properties/canonical_empty_root` | `pattern=^[0-9a-f]{64}$` | 否——摘要为定宽内容承诺 | 保留 | 摘要必须是完整的定宽小写十六进制值；空串或不完整文本不构成内容承诺。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/completeEmptyProof/properties/key_status_generation` | `minLength=1` | 否——类型化记号必须可解析可比较 | 保留 | 类型化序列、代际、epoch、位置或版本必须在声明的命名空间内可解析、可比较；空串没有位置。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/completeEmptyProof/properties/ledger_query_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/completeEmptyProof/properties/owner_authority_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/completeEmptyProof/properties/owner_high_water` | `minLength=1` | 否——类型化记号必须可解析可比较 | 保留 | 类型化序列、代际、epoch、位置或版本必须在声明的命名空间内可解析、可比较；空串没有位置。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/completeEmptyProof/properties/owner_ledger_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/completeEmptyProof/properties/owner_ledger_version` | `minLength=1` | 否——类型化记号必须可解析可比较 | 保留 | 类型化序列、代际、epoch、位置或版本必须在声明的命名空间内可解析、可比较；空串没有位置。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/completeEmptyProof/properties/proof_digest` | `pattern=^[0-9a-f]{64}$` | 否——摘要为定宽内容承诺 | 保留 | 摘要必须是完整的定宽小写十六进制值；空串或不完整文本不构成内容承诺。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/completeEmptyProof/properties/proof_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/completeEmptyProof/properties/scope_generation` | `minLength=1` | 否——类型化记号必须可解析可比较 | 保留 | 类型化序列、代际、epoch、位置或版本必须在声明的命名空间内可解析、可比较；空串没有位置。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/completeEmptyProof/properties/scope_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/completeEmptyProof/properties/signature_profile_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/completeEmptyProof/properties/signature_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/counter` | `pattern=^(0\|[1-9][0-9]*)$` | 否——规范十进制值域不含空串 | 保留 | 该计数器使用规范的非负十进制表示；空字符串不在该值域内。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/digest` | `pattern=^[0-9a-f]{64}$` | 否——摘要为定宽内容承诺 | 保留 | 摘要必须是完整的定宽小写十六进制值；空串或不完整文本不构成内容承诺。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/jf10Join/properties/postgres_cluster_system_identifier` | `minLength=1` | 否——引擎标识必须指名具体数据库对象 | 保留 | PostgreSQL 标识（集群 system identifier、database OID、native XID、prepared GID）必须指名具体引擎对象；空串不指名任何对象。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/noParticipantDisposition/properties/out_of_scope_proof_digest` | `pattern=^[0-9a-f]{64}$` | 否——摘要为定宽内容承诺 | 保留 | 摘要必须是完整的定宽小写十六进制值；空串或不完整文本不构成内容承诺。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/noParticipantDisposition/properties/out_of_scope_proof_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/noParticipantDisposition/properties/reason` | `minLength=1` | 否——空理由不表达任何裁定 | 保留 | reason 或 reason_code 必须说明该处置的依据；空字符串不表达任何理由。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/outOfScopeProof/properties/anti_rollback_anchor_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/outOfScopeProof/properties/applicability_policy_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/outOfScopeProof/properties/key_status_generation` | `minLength=1` | 否——类型化记号必须可解析可比较 | 保留 | 类型化序列、代际、epoch、位置或版本必须在声明的命名空间内可解析、可比较；空串没有位置。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/outOfScopeProof/properties/ledger_query_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/outOfScopeProof/properties/operation_digest` | `pattern=^[0-9a-f]{64}$` | 否——摘要为定宽内容承诺 | 保留 | 摘要必须是完整的定宽小写十六进制值；空串或不完整文本不构成内容承诺。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/outOfScopeProof/properties/operation_identity_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/outOfScopeProof/properties/owner_authority_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/outOfScopeProof/properties/owner_high_water` | `minLength=1` | 否——类型化记号必须可解析可比较 | 保留 | 类型化序列、代际、epoch、位置或版本必须在声明的命名空间内可解析、可比较；空串没有位置。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/outOfScopeProof/properties/owner_ledger_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/outOfScopeProof/properties/owner_ledger_version` | `minLength=1` | 否——类型化记号必须可解析可比较 | 保留 | 类型化序列、代际、epoch、位置或版本必须在声明的命名空间内可解析、可比较；空串没有位置。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/outOfScopeProof/properties/proof_digest` | `pattern=^[0-9a-f]{64}$` | 否——摘要为定宽内容承诺 | 保留 | 摘要必须是完整的定宽小写十六进制值；空串或不完整文本不构成内容承诺。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/outOfScopeProof/properties/proof_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/outOfScopeProof/properties/reason_code` | `minLength=1` | 否——空理由不表达任何裁定 | 保留 | reason 或 reason_code 必须说明该处置的依据；空字符串不表达任何理由。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/outOfScopeProof/properties/request_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/outOfScopeProof/properties/scope_generation` | `minLength=1` | 否——类型化记号必须可解析可比较 | 保留 | 类型化序列、代际、epoch、位置或版本必须在声明的命名空间内可解析、可比较；空串没有位置。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/outOfScopeProof/properties/scope_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/outOfScopeProof/properties/signature_profile_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/outOfScopeProof/properties/signature_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/outOfScopeProof/properties/target_class_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/ownerSnapshot/properties/admission_complete_empty_proof_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/ownerSnapshot/properties/admission_highwaters` | `minProperties=1` | 是——仅在未观测到 admission 时合法 | 保留；1.0.2 起收窄 | 与 request_highwaters 对称：1.0.0/1.0.1 无条件要求非空，1.0.2 改为以“观测计数为正或 COMPLETE_NON_EMPTY”为条件。以 1.0.2 的裁定为准；早期下限作为冻结产物保留。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/ownerSnapshot/properties/admission_ledger_query_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/ownerSnapshot/properties/key_status_generation` | `minLength=1` | 否——类型化记号必须可解析可比较 | 保留 | 类型化序列、代际、epoch、位置或版本必须在声明的命名空间内可解析、可比较；空串没有位置。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/ownerSnapshot/properties/request_complete_empty_proof_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/ownerSnapshot/properties/request_highwaters` | `minProperties=1` | 是——仅在未观测到 request 时合法 | 保留；1.0.2 起收窄 | 1.0.0 与 1.0.1 无条件要求该映射非空。1.0.2 改为以“观测计数为正或 COMPLETE_NON_EMPTY”为条件的分支，故零计数的 PARTIAL/NOT_ENUMERATED/UNAVAILABLE/UNKNOWN 快照可以不带 high-water。1.0.2 的形态是正确的裁定；早期版本的无条件下限作为冻结产物原样保留。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/ownerSnapshot/properties/request_ledger_query_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/ref` | `pattern=^[A-Za-z][A-Za-z0-9._:/-]*$` | 否——封闭词法形式排除空串 | 保留 | 引用使用封闭词法 `^[A-Za-z][A-Za-z0-9._:/-]*$`；首字符为 ASCII 字母，空字符串本就不在值域内。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/requestDisposition/properties/out_of_scope_proof_digest` | `pattern=^[0-9a-f]{64}$` | 否——摘要为定宽内容承诺 | 保留 | 摘要必须是完整的定宽小写十六进制值；空串或不完整文本不构成内容承诺。 |
| `bmcp.recovery-join-1.0.1.schema.json` | `/$defs/requestDisposition/properties/out_of_scope_proof_ref` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |

## G. `bmcp.storage-prepared-participant-proof-*`——1 个文件、14 处约束

存储侧证明：说明某个 prepared participant 在给定 XID 上可解析，包含引擎标识（LSN、database OID、system identifier、GID）、base64url 签名、SHA-256 摘要与 purpose。裁定：引擎标识、签名、摘要与 purpose 均不存在合法空值；`recovery_observations` 为 `minItems: 0`，当解析未产生任何观测时明确允许为空。

| schema | 位置 | 约束 | 可能合法为空？ | 处理 | 理由 |
|---|---|---|---|---|---|
| `bmcp.storage-prepared-participant-proof-1.0.0.schema.json` | `/$defs/opaqueRef` | `minLength=1` | 否——引用必须指向具体对象 | 保留 | 字段出现时必须指向明确的协议对象、Authority、接收方或资源；空字符串不标识任何对象。 |
| `bmcp.storage-prepared-participant-proof-1.0.0.schema.json` | `/$defs/postgresqlDatabaseOid` | `minLength=1` | 否——引擎标识必须指名具体数据库对象 | 保留 | PostgreSQL 标识（集群 system identifier、database OID、native XID、prepared GID）必须指名具体引擎对象；空串不指名任何对象。 |
| `bmcp.storage-prepared-participant-proof-1.0.0.schema.json` | `/$defs/postgresqlDatabaseOid` | `pattern=^[0-9]{1,10}$` | 否——引擎词法形式排除空串 | 保留 | 引擎标识使用其封闭词法（十进制 OID/XID、大写 `X/Y` 形式 LSN、GID 字符集）；空字符串不在值域内。 |
| `bmcp.storage-prepared-participant-proof-1.0.0.schema.json` | `/$defs/postgresqlLsn` | `minLength=3` | 否——`X/Y` 形式 LSN 至少三字符 | 保留 | LSN 以 `X/Y` 十六进制分段书写，最短合法形式为三字符；`minLength: 3` 只排除 pattern 本就拒绝的值。 |
| `bmcp.storage-prepared-participant-proof-1.0.0.schema.json` | `/$defs/postgresqlLsn` | `pattern=^[0-9A-F]+/[0-9A-F]+$` | 否——引擎词法形式排除空串 | 保留 | 引擎标识使用其封闭词法（十进制 OID/XID、大写 `X/Y` 形式 LSN、GID 字符集）；空字符串不在值域内。 |
| `bmcp.storage-prepared-participant-proof-1.0.0.schema.json` | `/$defs/postgresqlSystemIdentifier` | `minLength=1` | 否——引擎标识必须指名具体数据库对象 | 保留 | PostgreSQL 标识（集群 system identifier、database OID、native XID、prepared GID）必须指名具体引擎对象；空串不指名任何对象。 |
| `bmcp.storage-prepared-participant-proof-1.0.0.schema.json` | `/$defs/postgresqlSystemIdentifier` | `pattern=^[0-9]{1,20}$` | 否——引擎词法形式排除空串 | 保留 | 引擎标识使用其封闭词法（十进制 OID/XID、大写 `X/Y` 形式 LSN、GID 字符集）；空字符串不在值域内。 |
| `bmcp.storage-prepared-participant-proof-1.0.0.schema.json` | `/$defs/preparedTransactionGid` | `minLength=1` | 否——引擎标识必须指名具体数据库对象 | 保留 | PostgreSQL 标识（集群 system identifier、database OID、native XID、prepared GID）必须指名具体引擎对象；空串不指名任何对象。 |
| `bmcp.storage-prepared-participant-proof-1.0.0.schema.json` | `/$defs/preparedTransactionGid` | `pattern=^[A-Za-z0-9_-]+$` | 否——引擎词法形式排除空串 | 保留 | 引擎标识使用其封闭词法（十进制 OID/XID、大写 `X/Y` 形式 LSN、GID 字符集）；空字符串不在值域内。 |
| `bmcp.storage-prepared-participant-proof-1.0.0.schema.json` | `/$defs/sha256` | `pattern=^[a-f0-9]{64}$` | 否——摘要为定宽内容承诺 | 保留 | 摘要必须是完整的定宽小写十六进制值；空串或不完整文本不构成内容承诺。 |
| `bmcp.storage-prepared-participant-proof-1.0.0.schema.json` | `/$defs/signatureEnvelope/properties/purpose` | `minLength=1` | 否——purpose 必须说明记录存在的原因 | 保留 | purpose 说明该记录为何存在；空字符串不说明任何内容，无法被审查。 |
| `bmcp.storage-prepared-participant-proof-1.0.0.schema.json` | `/$defs/signatureEnvelope/properties/signature` | `minLength=1` | 否——空签名不含认证材料 | 保留 | 签名必须携带认证材料；空字符串无法认证任何记录。 |
| `bmcp.storage-prepared-participant-proof-1.0.0.schema.json` | `/$defs/signatureEnvelope/properties/signature` | `pattern=^[A-Za-z0-9_-]+$` | 否——base64url 字符集排除空串 | 保留 | 签名为 base64url 形态且必须是非空的认证材料；该字符集 pattern 仅拒绝不可能构成签名编码的字节。 |
| `bmcp.storage-prepared-participant-proof-1.0.0.schema.json` | `/$defs/storageResolutionPayload/allOf/1/properties/recovery_observations` | `minItems=0` | 是——无观测结果时为空 | 保留 | 未观测到任何内容的存储解析没有可报告的 recovery observation；`minItems: 0` 明确这一点，而已出现的观测仍受其 item schema 约束。 |

## Pattern 说明

共出现 9 种 pattern，合计 1236 处声明，全部都是本身即排除空串的封闭词法：`^[0-9a-f]{64}$` 摘要（1193 处）、`^(0|[1-9][0-9]*)$` 计数器（16 处）、`^[A-Za-z][A-Za-z0-9._:/-]*$` 引用（9 处）、`^[A-Z][A-Za-z0-9]*$` 属性名形式（6 处）、`^[a-f0-9]{64}$` SHA-256 形式（3 处）、`^[A-Za-z0-9_-]+$` GID/签名形式（3 处）、十进制引擎标识 `^[0-9]{1,20}$` 与 `^[0-9]{1,10}$`（4 处）、`^[0-9A-F]+/[0-9A-F]+$` LSN 形式（2 处）。守卫保守地登记全部 pattern，故本表全部登记，而非只登记启发式判定为非空的那部分。

## 范围与限制

扫描范围仅为 `schemas/` 下的直接子级 JSON Schema 文件，不包括递归子目录、Markdown 中嵌入的 schema 片段、运行时 validator 或外部契约。守卫检测新增或变更的 `minProperties`、`minItems`、`minLength` 和 `pattern` 声明。它不能证明保留约束具有规范依据；这仍需人工对照契约审查。守卫也不裁定空数组的业务语义，亦不推断 schema 规则之外的业务含义。

本次修改未改动任何 schema，也未改动 validator 脚本。GAP-09 闭合判据 4（把守卫接入 CI 并阻断合并）**未**因本次修改而满足：CI 计费停摆，把门禁接入无法执行的 workflow 只会制造不可观测的红状态。该判据仍然开放，已记录在工作项中。

## 待 Owner H 裁定的问题

以下是本次为写审计而读 schema 时发现的问题。此处均未修复——修复意味着改动 schema，超出本次变更范围。

1. **`secondary_high_waters` 键名，`recovery-cutoff` 1.0.3–1.0.5。** `propertyNames` 要求 `^[A-Z][A-Za-z0-9]*$`，而同级的 `allOf` 分支要求键为 `receipt_issue`、`receipt_consume`、`producer_domain_inventory_epoch`（I）、`producer_registration`、`work_item`、`attempt`、`barrier`（D）、`reservation`、`provider_attempt`（C）。九个键全为 snake_case，无一匹配该 pattern。故 `owner_kind` 为 I/D/C 时，1.0.3–1.0.5 不存在可满足的实例。1.0.0–1.0.2 没有这些 `allOf` 分支，不受影响。需要裁定：pattern 本意是否为 `^[A-Za-z][A-Za-z0-9_]*$`，或这些 required 键本应为 UpperCamelCase。
2. **`owner_snapshots` 形态变更，`coc-jf10-unified` 1.2.5。** 1.2.0–1.2.4 为 3 元素数组；1.2.5 将同一属性改为 `required: [I, D, C]` 的对象。两者在构造上都非空，但用同一代码路径校验 1.2.4 与 1.2.5 的消费方会遇到类型变化。

## 1.2.17 候选基线的收敛状态（CANDIDATE）

### 审计覆盖与章节计数

A 节盘点中物理存在 107 行数据：`bmcp.applied-delivery-evidence-1.0.0.schema.json` 对应 42 行，`bmcp.recovery-join-1.0.2.schema.json` 对应 65 行。F 节包含 58 行数据，其中 RecoveryJoin 1.0.0 为 8 行，RecoveryJoin 1.0.1 为 50 行。F 节明确声明 RecoveryJoin 1.0.2 已在 `88bf4875` 基线章节中审计，因此不在 F 节重复列出（`08-bmcp-protocol/schema-nonempty-audit.zh-CN.md:53`；`08-bmcp-protocol/schema-nonempty-audit.zh-CN.md:5629-5631`）。

C 节实测盘点覆盖 18 个 Unified schema 构件。各构件实测数据行数如下：

| 构件修订号 | C 节实测数据行数 | 溯源 |
|---|---:|---|
| 1.2.0 | 202 | `08-bmcp-protocol/schema-nonempty-audit.zh-CN.md` §C |
| 1.2.1 | 259 | `08-bmcp-protocol/schema-nonempty-audit.zh-CN.md` §C |
| 1.2.2 | 272 | `08-bmcp-protocol/schema-nonempty-audit.zh-CN.md` §C |
| 1.2.3 | 281 | `08-bmcp-protocol/schema-nonempty-audit.zh-CN.md` §C |
| 1.2.4 | 281 | `08-bmcp-protocol/schema-nonempty-audit.zh-CN.md` §C |
| 1.2.5 | 304 | `08-bmcp-protocol/schema-nonempty-audit.zh-CN.md` §C |
| 1.2.6 | 304 | `08-bmcp-protocol/schema-nonempty-audit.zh-CN.md` §C |
| 1.2.7 | 305 | `08-bmcp-protocol/schema-nonempty-audit.zh-CN.md` §C |
| 1.2.8 | 306 | `08-bmcp-protocol/schema-nonempty-audit.zh-CN.md` §C |
| 1.2.9 | 306 | `08-bmcp-protocol/schema-nonempty-audit.zh-CN.md` §C |
| 1.2.10 | 306 | `08-bmcp-protocol/schema-nonempty-audit.zh-CN.md` §C |
| 1.2.11 | 306 | `08-bmcp-protocol/schema-nonempty-audit.zh-CN.md` §C |
| 1.2.12 | 306 | `08-bmcp-protocol/schema-nonempty-audit.zh-CN.md` §C |
| 1.2.13 | 305 | `08-bmcp-protocol/schema-nonempty-audit.zh-CN.md` §C |
| 1.2.14 | 306 | `08-bmcp-protocol/schema-nonempty-audit.zh-CN.md` §C |
| 1.2.15 | 314 | `08-bmcp-protocol/schema-nonempty-audit.zh-CN.md` §C |
| 1.2.16 | 321 | `08-bmcp-protocol/schema-nonempty-audit.zh-CN.md` §C |
| 1.2.17 | 325 | `08-bmcp-protocol/schema-nonempty-audit.zh-CN.md` §C |

1.2.17 的 C 节包含 Unified 构件修订号 1.2.17 的全部 **325 条非空约束**。因此，构件修订号 1.2.17 的非空约束面已经完成审计（`08-bmcp-protocol/schema-nonempty-audit.zh-CN.md` §C）。

### 1.2.17 字段名分叉与审计解释

1.2.17 的 I 分支条件要求使用 `inventory_epoch_ref`（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2557`）。I 分支对象设置了 `additionalProperties: false`（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3290`），定义了 `producer_domain_inventory_epoch_ref`（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3316`），并且在自身的 required 列表中要求该字段（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3323-3330`）。

这一结构分叉不会取消或使非空约束审计结果失效。审计结论仍然是：按照已记录的非空约束，被审计的字段和声明不能合法为空。另一方面，条件要求与 I 分支定义之间的字段名一致性仍然存在分叉，状态为 OPEN。非空约束覆盖和结构字段名一致性属于不同的审计发现；两者互不抵消（`08-bmcp-protocol/schema-nonempty-audit.zh-CN.md` §C；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2557`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3290-3330`）。

该字段名差异登记为尚未解决的 schema 缺陷。修正需要单独的 schema 变更及 Owner 裁定；本审计章节不提供或暗示任何 schema 修正（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2557`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3290-3330`）。

### 候选基线边界

**状态：CANDIDATE — PENDING H OWNER AND ARCHITECTURE OWNER RATIFICATION.**

本节记录 Unified 构件修订号 1.2.17 的非空约束审计实测覆盖情况。本节不提升审计文档现有的 `Draft`、`Unverified`、`Informative` 或 `Non-Canonical` 元数据（`08-bmcp-protocol/schema-nonempty-audit.zh-CN.md` §document_metadata）。

325 条实测 C 节数据行证明非空约束面的审计覆盖，但不证明生产运行时符合性、生产一致性、schema 完整正确性，也不证明 I 分支字段名分叉已经解决（`08-bmcp-protocol/schema-nonempty-audit.zh-CN.md` §C；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2557`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3290-3330`）。

候选状态不声明 canonical current version，不批准替代规则，也不记录 Owner 已接受该候选基线（`08-bmcp-protocol/protocol-index.md:114`；`08-bmcp-protocol/protocol-index.md:195-205`；`08-bmcp-protocol/protocol-index.md:215`）。
