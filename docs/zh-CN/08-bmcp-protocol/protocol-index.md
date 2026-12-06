---
document_metadata:
  domain: protocol
  role: index
  steward: "经账户所有者委托的用户授权操作员"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Pending-Reapproval
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: "docs/en/08-bmcp-protocol/protocol-index.md"
---

# BMCP 协议消息索引

- 范围：`08-bmcp-protocol/`
- 审计基线：`2f8c00d835b04c75e71f1a6ba33e1e465445dec0`
- 目的：按 Schema 来源和制品存在情况，清点实际的 `message_type` 约束。本索引不认证语义正确性，也不证明生产符合性。
- 检查器：`python3 08-bmcp-protocol/scripts/check_protocol_index.py`
- 回归测试：`python3 -m unittest discover -s 08-bmcp-protocol/tests -p 'test_protocol_index_consistency.py' -v`
- 英文对应文档：[BMCP Protocol Message Index](../../en/08-bmcp-protocol/protocol-index.md)

## 清点方法与实测结果

清点仅遍历 `08-bmcp-protocol/schemas/*.json`，且只统计附着于名为 `message_type` 的属性的有限字符串约束（`const`、`enum`，包括嵌套的 `oneOf`、`anyOf`、`allOf` 和条件分支）。不统计无关的 enum、状态值、事件名称、正文、fixtures，也不统计没有有限取值的通用声明 `message_type: { "type": "string" }`。

| 测量项 | 审计基线结果 |
|---|---:|
| `schemas/` 中的 JSON Schema 文件数 | 32 |
| 含有限 `message_type` 约束的文件数 | 31 |
| 不含有限 `message_type` 约束的文件数 | 1 |
| 唯一消息类型数 | 22 |
| 本索引中的消息类型行数 | 22 |
| 缺失 / 多余 / 重复 / 无效索引行 | 0 / 0 / 0 / 0 |

唯一不含有限消息类型的 Schema 是 `schemas/bmcp.i-owner-snapshot-attestation-1.0.0.schema.json`。该文件计入 Schema 总数，不作为未编入索引的消息处理。

## 消息类型

下表中的 JSON Pointer 指向确切的 `const` 约束（或在特别说明时指向其外层属性）。对于重复的版本族，索引记录具有代表性的已观测制品；这不构成对相应版本为 canonical/current 的声明。

| 消息类型 | 定义来源 | Schema 与 JSON Pointer | Validator | 符合性测试 | 状态 |
|---|---|---|---|---|---|
| `APPLIED_DELIVERY_EVIDENCE_RECORDED` | `phase-3.8.25-h-applied-delivery-evidence-hardening-addendum.md`；`phase-3.8.26-h-applied-delivery-evidence-csubmitoutcome-join-addendum.md` | `schemas/bmcp.applied-delivery-evidence-1.0.0.schema.json` — `/properties/message_type/const` | `validators/applied_delivery_evidence_validator.py` | `tests/conformance/applied_delivery_evidence/test_applied_delivery_evidence.py` | **IMPLEMENTED（制品存在）** — Schema、validator 和测试文件均存在。不代表生产符合性。 |
| `COC_PARTICIPANT_MANIFEST` | Schema 内部定义；`runtime_reference/recovery_cutoff_semantics.py` 是参考代码，不是权威来源 | `schemas/bmcp.recovery-cutoff-1.0.5.schema.json` — `/$defs/participantManifest/properties/message_type/const` | —（未发现专用 validator） | `tests/conformance/recovery_cutoff/test_two_phase_recovery.py`（fixture/参考覆盖） | **SCHEMA PRESENT** — 测试/参考代码存在不代表权威符合性。 |
| `COC_RECOVERY_CUTOFF_BATCH` | Schema 内部定义；`runtime_reference/unified_manifest_semantics.py` 是参考代码，不是权威来源 | `schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` — `/oneOf/0/allOf/1/properties/message_type/const` | —（参考语义不是生产 validator） | `tests/conformance/recovery_cutoff/test_unified_manifest_1_2_15.py`；`tests/conformance/recovery_cutoff/test_unified_manifest_1_2_17.py` | **SCHEMA + REFERENCE TESTS PRESENT** — 不主张生产符合性或基于权威的符合性。 |
| `C_PROVIDER_OUTCOME_RECORDED` | C 所有的 CSubmitOutcome 1.0.1 源 Schema fixture；H Phase 3.8.26 join addendum；C outcome 语义仍归 C 所有 | `schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` — `/oneOf/10/allOf/1/properties/message_type/const`；重复条件 guard 位于 `/oneOf/10/allOf/9/if/properties/message_type/const` | `validators/provider_outcome_validator.py`；`validators/provider_outcome_validator_1_2_15.py`；`validators/envelope_auth_validator.py`；`validators/gateway_attestation_validator.py` | `tests/conformance/provider_outcome/test_provider_outcome.py`；`tests/conformance/provider_outcome/test_provider_outcome_validator.py`；`tests/conformance/provider_outcome/test_envelope_auth_validator.py`；`tests/conformance/provider_outcome/test_gateway_attestation_validator.py` | **PARTIAL** — BMCP 结构/参考验证已经存在；C 所有的 issuer、ledger、gate、provider side effect 和 final-request authority 检查仍依赖外部权威，在不可用时必须保持 `UNKNOWN`。 |
| `I_JF10_TERMINAL_DECISION_OBSERVED` | `docs/en/07-agent-integration/phase-3.6-c-submit-cross-authority-causal-order-contract.md`（来源引用）；保留消息类型的准确拼写 | `schemas/bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json` — `/oneOf/2/properties/message_type/const` | —（未发现专用 validator） | —（未发现消息专用测试） | **SCHEMA PRESENT** — 不给出符合性判定。 |
| `JF10_BRIDGE_RECONCILIATION_RECORDED` | Schema 内部定义；本次限定审计未映射到独立规范来源 | `schemas/bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json` — `/oneOf/4/properties/message_type/const`；Unified 1.2.17 中也位于 `/oneOf/9/allOf/1/properties/message_type/const` | —（未发现专用 validator） | `tests/conformance/recovery_cutoff/test_unified_manifest_1_2_15.py`（消息族覆盖） | **SCHEMA + LIMITED TEST REFERENCE** — 没有专用 validator，也不主张生产符合性。 |
| `JF10_I_TERMINAL_DECISION_OBSERVED` | Schema 内部定义；不得与 `I_JF10_TERMINAL_DECISION_OBSERVED` 混淆 | `schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` — `/oneOf/7/allOf/1/properties/message_type/const` | —（未发现专用 validator） | `tests/conformance/recovery_cutoff/test_unified_manifest_1_2_15.py`；`tests/conformance/recovery_cutoff/test_i_crypto_profile.py` | **SCHEMA + REFERENCE TESTS PRESENT** — 不主张生产权威符合性。 |
| `JF10_PREPARED_PARTICIPANT_REGISTERED` | `docs/en/07-agent-integration/phase-3.6-c-submit-cross-authority-causal-order-contract.md` | `schemas/bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json` — `/oneOf/1/properties/message_type/const`；Unified 1.2.17 中也位于 `/oneOf/6/allOf/1/properties/message_type/const` | —（未发现专用 validator） | `tests/conformance/recovery_cutoff/test_unified_manifest_1_2_15.py`（消息族覆盖） | **SCHEMA + LIMITED TEST REFERENCE** — 没有专用 validator，也不主张生产符合性。 |
| `JF10_PREPARE_INTENT_REGISTERED` | `docs/en/03-memory-brain/forget-fence-operation-and-publication-gate-part4.md`；`docs/en/07-agent-integration/phase-3.6-c-submit-cross-authority-causal-order-contract.md` | `schemas/bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json` — `/oneOf/0/properties/message_type/const`；Unified 1.2.17 中也位于 `/oneOf/5/allOf/1/properties/message_type/const` | —（未发现专用 validator） | `tests/conformance/recovery_cutoff/test_unified_manifest_1_2_15.py`（消息族覆盖） | **SCHEMA + LIMITED TEST REFERENCE** — 没有专用 validator，也不主张生产符合性。 |
| `JF10_STORAGE_PARTICIPANT_RESOLVED` | Schema 内部定义；不得与 `STORAGE_JF10_PARTICIPANT_RESOLVED` 混淆 | `schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` — `/oneOf/8/allOf/1/properties/message_type/const` | —（未发现专用 validator） | `tests/conformance/recovery_cutoff/test_unified_manifest_1_2_15.py`（消息族覆盖） | **SCHEMA + LIMITED TEST REFERENCE** — 没有专用 validator，也不主张生产符合性。 |
| `OWNER_ADMISSION_ENTRY` | Schema 内部定义；本次限定审计未映射到独立规范来源 | `schemas/bmcp.recovery-cutoff-1.0.5.schema.json` — `/$defs/admissionEntry/properties/message_type/const` | —（未发现专用 validator） | —（未发现消息专用测试） | **SCHEMA PRESENT** — 不给出符合性判定。 |
| `OWNER_ADMISSION_SNAPSHOT_ATTESTATION` | Schema 内部定义；本次限定审计未映射到独立规范来源 | `schemas/bmcp.recovery-cutoff-1.0.5.schema.json` — `/$defs/ownerSnapshot/properties/message_type/const` | —（未发现专用 validator） | —（未发现消息专用测试） | **SCHEMA PRESENT** — 不给出符合性判定。 |
| `OWNER_GATE_RELEASE_ATTESTATION` | Schema 内部定义；本次限定审计未映射到独立规范来源 | `schemas/bmcp.recovery-cutoff-1.0.5.schema.json` — `/$defs/gateRelease/properties/message_type/const` | —（未发现专用 validator） | —（未发现消息专用测试） | **SCHEMA PRESENT** — 不给出符合性判定。 |
| `OWNER_LOCAL_GATE_RELEASE` | `runtime_reference/owner_gate_release_semantics_1_2_17.py`（仅参考语义） | `schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` — `/oneOf/3/allOf/1/properties/message_type/const` | —（参考代码不是基于权威的生产 validator） | `tests/conformance/recovery_cutoff/test_owner_gate_release_1_2_17.py`；`tests/conformance/recovery_cutoff/test_unified_manifest_1_2_17.py` | **SCHEMA + REFERENCE TESTS PRESENT** — 在没有 Owner verifier 时，依赖权威的检查仍为 `UNKNOWN`。 |
| `OWNER_LOCAL_PENDING_GATE` | `runtime_reference/unified_manifest_semantics.py`（仅参考语义） | `schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` — `/oneOf/2/allOf/1/properties/message_type/const` | —（参考代码不是基于权威的生产 validator） | `tests/conformance/recovery_cutoff/test_unified_manifest_1_2_15.py`；`tests/conformance/recovery_cutoff/test_i_crypto_profile.py` | **SCHEMA + REFERENCE TESTS PRESENT** — 在没有 Owner verifier 时，依赖权威的检查仍为 `UNKNOWN`。 |
| `PARTICIPANT_SET_RECONCILIATION` | `runtime_reference/unified_manifest_semantics.py`（仅参考语义） | `schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` — `/oneOf/1/allOf/1/properties/message_type/const` | —（参考代码不是基于权威的生产 validator） | `tests/conformance/recovery_cutoff/test_unified_manifest_1_2_15.py`；`tests/conformance/recovery_cutoff/test_unified_manifest_1_2_17.py` | **SCHEMA + REFERENCE TESTS PRESENT** — 在没有 Owner verifier 时，依赖权威的检查仍为 `UNKNOWN`。 |
| `RECOVERY_CUTOFF_BATCH` | `runtime_reference/recovery_cutoff_semantics.py`（仅参考语义） | `schemas/bmcp.recovery-cutoff-1.0.5.schema.json` — `/$defs/recoveryBatch/properties/message_type/const` | —（未发现专用的 authority-backed validator） | `tests/conformance/recovery_cutoff/test_two_phase_recovery.py`；`tests/conformance/recovery_cutoff/test_hrc_semantics.py` | **SCHEMA + REFERENCE TESTS PRESENT** — 不主张生产符合性或基于权威的符合性。 |
| `RECOVERY_EPOCH_COMPLETED` | Schema 内部定义；同时存在于 Recovery Cutoff 和 Unified 两个族 | `schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` — `/oneOf/4/allOf/1/properties/message_type/const`；以及 `schemas/bmcp.recovery-cutoff-1.0.5.schema.json` — `/$defs/epochCompleted/properties/message_type/const` | —（未发现专用 validator） | `tests/conformance/recovery_cutoff/test_unified_manifest_1_2_15.py`；`tests/conformance/recovery_cutoff/test_unified_manifest_1_2_17.py`；`tests/conformance/recovery_cutoff/test_two_phase_recovery.py` | **SCHEMA + REFERENCE TESTS PRESENT** — 不主张生产符合性。 |
| `RECOVERY_JOIN_PROOF` | Phase 3.8 H-RJ-HW-01 §§5–7；消息类型拼写继承自固定的源 Schema Blob `4b664e3bce465499bcdfd93796349a4ba7074002` | `schemas/bmcp.recovery-join-1.0.2.schema.json` — `/properties/message_type/const` | `validators/recovery_join_validator.py` | `tests/conformance/recovery_cutoff/test_recovery_join_schema_artifact.py`；`tests/conformance/recovery_cutoff/test_recovery_join_1_0_2.py` | **IMPLEMENTED（制品存在）** — 不代表 D 已采纳 proof、生产符合性或基于权威的 currentness；缺少 D callbacks 时仍为 `UNKNOWN`。 |
| `STORAGE_JF10_PARTICIPANT_RESOLVED` | `docs/en/07-agent-integration/phase-3.6-c-submit-cross-authority-causal-order-contract.md`；其准确拼写不同于 Unified 中的 `JF10_STORAGE_PARTICIPANT_RESOLVED` | `schemas/bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json` — `/oneOf/3/properties/message_type/const` | —（未发现专用 validator） | —（未发现消息专用测试） | **SCHEMA PRESENT** — 不给出符合性判定。 |
| `Storage.PreparedParticipantReceipt` | Schema 内部定义；本次限定审计未映射到独立规范来源 | `schemas/bmcp.storage-prepared-participant-proof-1.0.0.schema.json` — `/$defs/preparedReceiptMessage/properties/message_type/const`；重复条件 guard 位于 `/$defs/preparedReceiptMessage/allOf/0/if/properties/message_type/const` | —（未发现专用 validator） | —（未发现消息专用测试） | **SCHEMA PRESENT** — 不给出符合性判定。 |
| `Storage.StorageResolutionProof` | Schema 内部定义；本次限定审计未映射到独立规范来源 | `schemas/bmcp.storage-prepared-participant-proof-1.0.0.schema.json` — `/$defs/storageResolutionMessage/properties/message_type/const`；重复条件 guard 位于 `/$defs/storageResolutionMessage/allOf/0/if/properties/message_type/const` | —（未发现专用 validator） | —（未发现消息专用测试） | **SCHEMA PRESENT** — 不给出符合性判定。 |

## 完整 Schema 清单

审计目录 `schemas/` 中的全部 32 个 JSON Schema 文件：

- `bmcp.applied-ack-1.1.0-jf10-bridge.schema.json`
- `bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json`
- `bmcp.applied-delivery-evidence-1.0.0.schema.json`
- `bmcp.coc-jf10-unified-1.2.0.schema.json`
- `bmcp.coc-jf10-unified-1.2.1.schema.json`
- `bmcp.coc-jf10-unified-1.2.2.schema.json`
- `bmcp.coc-jf10-unified-1.2.3.schema.json`
- `bmcp.coc-jf10-unified-1.2.4.schema.json`
- `bmcp.coc-jf10-unified-1.2.5.schema.json`
- `bmcp.coc-jf10-unified-1.2.6.schema.json`
- `bmcp.coc-jf10-unified-1.2.7.schema.json`
- `bmcp.coc-jf10-unified-1.2.8.schema.json`
- `bmcp.coc-jf10-unified-1.2.9.schema.json`
- `bmcp.coc-jf10-unified-1.2.10.schema.json`
- `bmcp.coc-jf10-unified-1.2.11.schema.json`
- `bmcp.coc-jf10-unified-1.2.12.schema.json`
- `bmcp.coc-jf10-unified-1.2.13.schema.json`
- `bmcp.coc-jf10-unified-1.2.14.schema.json`
- `bmcp.coc-jf10-unified-1.2.15.schema.json`
- `bmcp.coc-jf10-unified-1.2.16.schema.json`
- `bmcp.coc-jf10-unified-1.2.17.schema.json`
- `bmcp.i-owner-snapshot-attestation-1.0.0.schema.json`
- `bmcp.recovery-cutoff-1.0.0.schema.json`
- `bmcp.recovery-cutoff-1.0.1.schema.json`
- `bmcp.recovery-cutoff-1.0.2.schema.json`
- `bmcp.recovery-cutoff-1.0.3.schema.json`
- `bmcp.recovery-cutoff-1.0.4.schema.json`
- `bmcp.recovery-cutoff-1.0.5.schema.json`
- `bmcp.recovery-join-1.0.0.schema.json`
- `bmcp.recovery-join-1.0.1.schema.json`
- `bmcp.recovery-join-1.0.2.schema.json`
- `bmcp.storage-prepared-participant-proof-1.0.0.schema.json`

## Unified Schema 版本声明

**Phase 1 协议基线：BMCP Unified 1.2.17 — DECIDED。** 这是已裁定的 Phase 1 基线决定，记录于 `14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md`。

**Canonical current version：NOT DECLARED。** 这是独立的声明状态。Phase 1 基线决定不声明 canonical current version，不建立版本发布/替代策略，也不改变本索引 frontmatter 中的 `canonical_status: Non-Canonical`。

证据：

- 审计目录包含 18 个不同的 Unified 制品，编号从 1.2.0 到 1.2.17。
- 1.2.17 是观测到的最高语义版本，其自身 description 将其标识为制品修订号 1.2.17。这并不意味着它被声明为 canonical current version。
- 在 Unified schemas 或本索引中，均未发现版本发布/替代规则或权威的 current-version 声明。
- 符合性材料仍明确引用更早的版本，包括 1.2.8、1.2.10、1.2.11、1.2.12、1.2.14、1.2.15 和 1.2.16。1.2.10 测试包含一条局部 skip 注释，称其语义已由 1.2.11/1.2.12 替代；该测试注释不是仓库范围的版本发布策略。
- 因此，在 canonical-current 声明获得权威决定之前，本索引 MUST NOT 写成 `Current unified schema: ...1.2.17...`。

**所需权威决定：** BMCP Protocol Owner（Owner H）必须提供版本发布/替代规则并推荐 canonical version；Architecture Owner 必须批准 canonical-current 声明。本索引不会通过文件名排序静默替代任何一个角色。

## 类型定义（非消息类型）

以下类型不计入 22 个消息类型：

| 类型 | 定义来源 | 分类 |
|---|---|---|
| `ProducerRegistrationHighWater` | Phase 3.8 H-RJ-HW-01 §3 | 类型化 high-water 值；不是消息 envelope。 |
| `ForgetFenceGeneration` | Phase 3.8 H-RJ-HW-01 §5 | 类型化 fence generation；不是消息 envelope。 |

## 证据边界声明

本索引记录 Schema 约束以及具名 validator/test 制品的存在或缺失。它**不**判定语义是否正确、完整、安全、可互操作，或是否已获 Owner 接受。

- `IMPLEMENTED（制品存在）` 不代表生产符合性、运行时集成、Owner 采纳或基于权威的 currentness。
- `PARTIAL` 不代表 DONE。它标识尚未完成的边界以及缺失的外部权威。
- BMCP 本地 Schema/结构验证不等于 C 语义验证。
- 参考实现或 fixture 测试不会自动成为权威 validator。
- 所需权威或证据不可用时，`UNKNOWN` 必须继续保持 `UNKNOWN`。

没有 C 权威时，BMCP 无法确立 issuer/profile/key authenticity、C ledger inclusion 或 high-water currentness、gate linearization、provider evidence authenticity、实际 provider side-effect truth、COC transaction joins，或 `RequestDigest` 与最终 provider request 边界所观测字节之间的绑定。这些检查必须委托给 C 所有的 verifier；不可用的权威或证据必须保持为 `UNKNOWN`。

相同边界也适用于 I/D/Storage 所有的 trust、membership、fence 和 prepared-participant authority。本地 shape 或确定性绑定检查不能确立这些外部事实。

## 索引一致性门禁

检查器强制执行以下要求：

1. Schema 中发现的每一种有限消息类型都必须在索引中恰好出现一次。
2. 每一种已编入索引的消息类型都必须至少存在于一个 Schema 中。
3. 重复的索引行会导致失败。
4. 每一行必须指向一个实际存在、且确实约束该确切消息类型的 Schema。
5. 新增 Schema 消息类型后，如果尚未更新索引，检查必须失败。
6. Schema 消息类型被删除或重命名后，会留下过期索引行并导致检查失败。
7. 与 `message_type` 属性无关的 enum 不计入统计。

从仓库根目录运行：

```sh
python3 08-bmcp-protocol/scripts/check_protocol_index.py
python3 -m unittest discover -s 08-bmcp-protocol/tests -p 'test_protocol_index_consistency.py' -v
```

该检查器仅是索引一致性门禁。它不验证消息语义、transport、framing、session、handshake、生产运行时，或 C/D/I/Storage authority。

## 符合性测试运行器

符合性测试组织在 `08-bmcp-protocol/tests/conformance/` 目录下。

| 范围 | 运行命令或设置 | 覆盖范围 |
|---|---|---|
| `applied_delivery_evidence/` | `python -m unittest discover -s 08-bmcp-protocol/tests/conformance/applied_delivery_evidence -p 'test_*.py' -v` | 该目录中的全部测试。 |
| `recovery_cutoff/` — RecoveryJoin | `python -m unittest discover -s 08-bmcp-protocol/tests/conformance/recovery_cutoff -p 'test_recovery_join*.py' -v` | 文件名匹配该模式的 RecoveryJoin 测试。 |
| `provider_outcome/` — C crypto profile | 在 `08-bmcp-protocol/tests/conformance/` 下运行 `python -m unittest discover -s provider_outcome -p 'test_c_crypto_profile*interop.py' -v` | C crypto profile interoperability 测试；6 个测试。 |
| `recovery_cutoff/` — I crypto profile | 在 `08-bmcp-protocol/tests/conformance/` 下运行 `python -m unittest discover -s recovery_cutoff -p 'test_i_crypto_profile.py' -v` | I crypto profile interoperability 测试；7 个测试。 |
| `recovery_cutoff/` — HRC semantics | 在 `08-bmcp-protocol/tests/conformance/` 下运行 `python -m unittest discover -s recovery_cutoff -p 'test_hrc_semantics.py' -v` | HRC 语义测试；44 个测试。 |
| Conformance Node dependencies | 在 `08-bmcp-protocol/tests/conformance/` 下运行 `npm ci`。 | 从 `package-lock.json` 安装锁定的 `canonicalize@5.1.0` 依赖。三个 `.mjs` 参考实现均导入 `canonicalize`。 |

工作流 `.github/workflows/h-applied-delivery-evidence-conformance.yml` 运行上述五条 Python discovery 命令。三个 crypto profile interoperability 测试文件需要 Node 依赖：如果未安装该依赖，其 Node 子进程会失败，而不是跳过测试。在本地安装依赖后，三个测试文件均通过（共 13 个测试）。HRC 语义测试文件通过了 `python -m unittest` 和 `python -m pytest`（44 个测试）。这些本地结果不表示该 workflow 已通过。

## CSubmitOutcome 符合性边界

`provider_outcome` 测试套件检查固定的、由 C 所有的 Draft 2020-12 Schema 和确定性结构。它不是 C 的语义 validator。CPO-02、CPO-04、CPO-05、CPO-09 和 CPO-10 仍依赖 C 所有的 outcome 语义、ledger/high-water authority、gate evidence 和 final-request-boundary proof。

BMCP 本地 validator 可以检查 Schema validity、必需字段、类型、enum、未知成员、重复 JSON 成员拒绝，以及所提供对象中字段之间的确定性关系。它不能将不可用的 C 证据转换为成功。

## RecoveryJoin 1.0.2 符合性边界

RecoveryJoin Schema、validator 和符合性测试均已存在。validator 检查 JSON/Schema 结构以及确定性的 D typed-watermark/Fence tuple 绑定。如果未提供 D-authoritative membership-proof authentication 或 Fence currentness verification，则返回 `UNKNOWN`。这不意味着 D 已采纳所提议的 proof 格式，也不意味着生产/运行时符合性已经存在。

## BMCP Schema 整合与 Canonical Baseline

**状态：Phase 1 基线 DECIDED — BMCP Unified 1.2.17，已由 `14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md` 裁定。** `canonical current version` 仍为 NOT DECLARED；1.2.17 validator 缺口以及版本发布/公布规则仍为 OPEN。本节保留的提案文本是该决定所解决问题的历史记录；它本身不确立 canonical baseline、替代关系或归档处置。

文档 frontmatter 仍然具有权威性：`decision_status: Draft`、`verification_status: Unverified` 和 `normative_status: Informative`。本节 MUST NOT 覆盖或提升这些 metadata 值。

### 拟议候选基线

为保持可追溯性而保留的历史提案：`bmcp.coc-jf10-unified-1.2.17.schema.json`。其观测到的最高版本号仅确立制品排序。Phase 1 基线问题此后已被单独裁定：BMCP Unified 1.2.17 是 DECIDED 的 Phase 1 协议基线。这不声明 canonical current version，也不确立生产就绪状态。

### 拟议生命周期处置

- `bmcp.coc-jf10-unified-1.2.0` 至 `bmcp.coc-jf10-unified-1.2.16`：**PROPOSED SUPERSESSION**。在 H Owner 和 Architecture Owner 均记录生命周期转换的正式批准之前，MUST NOT 标记为 `SUPERSEDED`。
- `bmcp.applied-ack-1.1.0-jf10-bridge.schema.json`：**PROPOSED ARCHIVAL**。在 H Owner 和 Architecture Owner 均记录生命周期转换的正式批准之前，MUST NOT 标记为 `ARCHIVED`。
- `bmcp.coc-jf10-unified-1.2.17.schema.json`：DECIDED 的 Phase 1 协议基线；canonical-current 状态仍为 NOT DECLARED。

### 等价性要求

Recovery Cutoff、Recovery Join、attestation 及相关 schemas 仍为 `EQUIVALENCE-REQUIRED`。不得仅根据版本排序或文件名时间顺序自动执行 supersession 或 archival。

等价性 MUST 包含消息类型、必需/可选字段、约束、生命周期含义、生产者/消费者责任和 authority 边界的字段级及语义映射。未解决的映射 MUST 保持为 `OPEN`，且 MUST NOT 被表示为等价。

### Ratification Gate（历史门槛记录）

该 gate 所守护的 Phase 1 基线问题，已由 `14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md` 裁定（BMCP Unified 1.2.17 = DECIDED）。以下条件保留为独立的版本发布/公布规则、canonical-current 声明和生命周期转换的历史门槛记录；它们不是要求重新批准 Phase 1 基线的未完成请求。H Owner MUST 审查版本发布策略、Schema 兼容性和拟议生命周期处置。Architecture Owner MUST 独立批准任何 canonical-current 声明及生命周期转换。两项批准均 MUST 标识准确的审查修订版本并提供可审计证据。

在适用批准被记录之前，生命周期处置仍为提案，`canonical current version` 仍为 NOT DECLARED。任何实现、索引条目或测试结果都不能独立地将拟议状态转换为终态生命周期状态。

## Unified 1.2.17 候选基线收敛 ledger（CANDIDATE）

### 状态与 authority 边界

**状态：Phase 1 基线 DECIDED — BMCP Unified 1.2.17，已由 `14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md` 裁定；`canonical current version` 仍为 NOT DECLARED，1.2.17 validator 缺口以及版本发布/公布规则仍为 OPEN。** 以下 ledger 行是支持该决定的实测记录，而不是尚待批准的请求。

该 ledger 记录实测 Schema 制品、结构差异、审计覆盖、溯源冲突和未解决的候选基线风险。它不会提升现有文档 metadata：`decision_status: Draft`、`verification_status: Unverified`、`normative_status: Informative` 和 `canonical_status: Non-Canonical` 均保持不变（`08-bmcp-protocol/protocol-index.md` §document_metadata）。

现有声明保持不变：**canonical current version: NOT DECLARED**（`08-bmcp-protocol/protocol-index.md:114`）。观测到的最高制品修订号 1.2.17，以及 DECIDED 的 Phase 1 基线，都不是 canonical current version 声明（`08-bmcp-protocol/protocol-index.md:114-121`；`08-bmcp-protocol/protocol-index.md:193-205`）。

本 ledger 不构成对 canonical current version 的 ratification，不批准生命周期转换、supersession 或 archival。较早的制品修订版本保留其已记录的身份和证据；以下任何拟议替代处置仍然只是提案，而不是终态生命周期转换（`08-bmcp-protocol/protocol-index.md:195-205`）。

现有 `## Message types` 章节及其 22 行、六列的表格仍位于本 ledger 之外。本 ledger 是追加章节，不修改该表格（`08-bmcp-protocol/protocol-index.md` §Message types；`08-bmcp-protocol/scripts/check_protocol_index.py`）。

### 两条版本轴（实测）

Unified Schema 暴露出两条不同的版本轴：

| 轴 | 实测声明 | 含义 | 溯源 |
|---|---|---|---|
| 制品修订号 | `schema_artifact_revision = 1.2.17` | 标识单个 Schema 制品修订版本。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2278-2280` |
| Wire family 版本 | `schema_version = 1.3.0` | 标识协议族 wire 版本。从制品修订号 1.2.9 起，该值一直保持为 1.3.0。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2113-2115`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.9.schema.json:2025-2027` |

未来的 canonical-current 声明必须明确指出其命名的是哪条轴。未限定的表达式 `current 1.2.17` 存在歧义，因为 1.2.17 是制品修订号，而实测 wire family 版本为 1.3.0（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2113-2115`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2278-2280`）。

制品修订号 1.2.13 至 1.2.17 的顶层 `description` 文本前 120 个字符完全相同，尽管这些修订版本之间存在实测结构变化。因此，该 description 不能作为版本间实际结构差异的证据。记录结构变化时，以 pointer 测量而不是复制的 description 文本作为溯源依据（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.13.schema.json:5`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.14.schema.json:5`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.15.schema.json:5`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.16.schema.json:5`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:5`）。

### 1.2.0 → 1.2.16 收敛 ledger

以下 ledger 包含 16 条相对于前一版本的记录，涵盖制品修订号 1.2.1 至 1.2.16。制品修订号 1.2.0 是此序列中实测的起始制品；未提供 1.2.0 的前序差异。1.2.5 至 1.2.6 的条目单独保留，因为其实测 pointer 新增和删除数量均为零（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.0.schema.json`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.6.schema.json`）。

| 制品修订号 | 相对前一版本的实测差异 | 引入或重命名的字段族 | 溯源 | 面向 1.2.17 的处置 |
|---|---|---|---|---|
| 1.2.1 | `+348 / -3 / ~3` 个 pointers；`minLength=211`、`required=270`、`pattern=46`、`enum=13`。 | COC commit-proof 和 record references；provider outcome 和 storage-resolution 字段；owner-signature 和 no-handoff proof references。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.1.schema.json` | CANDIDATE-REPLACED（仅为提案） |
| 1.2.2 | `+184 / -83 / ~3` 个 pointers；`minLength=217`、`required=292`、`pattern=53`、`enum=15`。 | Admission state；participant intent 和 attempt references；owner admission、boundary、ledger、high-water 和 local-sequence 字段。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.2.schema.json` | CANDIDATE-REPLACED（仅为提案） |
| 1.2.3 | `+64 / -0 / ~10` 个 pointers；`minLength=224`、`required=303`、`pattern=55`、`enum=15`。 | Owner-admission 和 participant-intent requirements；owner-local sequence 和 high-water conditional requirements。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.3.schema.json` | CANDIDATE-REPLACED（仅为提案） |
| 1.2.4 | `+12 / -1 / ~17` 个 pointers；`minLength=224`、`required=304`、`pattern=55`、`enum=16`。 | Provider-outcome conditional fields，以及重新排序的 owner-admission requirement references。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.4.schema.json` | CANDIDATE-REPLACED（仅为提案） |
| 1.2.5 | `+261 / -52 / ~4` 个 pointers；`minLength=232`、`required=352`、`pattern=71`、`enum=16`。 | Admission ledger、admission set、batch-entry、barrier、attempt 和 owner-snapshot structures；`owner_snapshots` 从 array 改为 object。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.5.schema.json` | CANDIDATE-REPLACED（仅为提案） |
| 1.2.6 | `+0 / -0 / ~4` 个 pointers；`minLength=232`、`required=352`、`pattern=71`、`enum=16`。 | 没有 pointer 新增或删除；有四处值变化，包括 `$id`、`description`、`title` 和一个 description 值。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.6.schema.json` | STRUCTURALLY-EQUAL（实测） |
| 1.2.7 | `+6 / -0 / ~6` 个 pointers；`minLength=233`、`required=352`、`pattern=71`、`enum=16`。 | Common-envelope signature profile、key-reference descriptions、key-version description 及相关 signature metadata。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.7.schema.json` | CANDIDATE-REPLACED（仅为提案） |
| 1.2.8 | `+4 / -0 / ~4` 个 pointers；`minLength=233`、`required=352`、`pattern=72`、`enum=16`。 | Owner-snapshot attestation digest 及相关 pattern/type declarations。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.8.schema.json` | CANDIDATE-REPLACED（仅为提案） |
| 1.2.9 | `+394 / -107 / ~54` 个 pointers；`minLength=234`、`required=421`、`pattern=70`、`enum=21`。 | Common-envelope wire version 变更为 `1.3.0`；扩展的 COC manifest、participant、quorum 和 commit-proof structures。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.9.schema.json:2025-2027`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.9.schema.json` | CANDIDATE-REPLACED（仅为提案） |
| 1.2.10 | `+1 / -0 / ~4` 个 pointers；`minLength=234`、`required=421`、`pattern=70`、`enum=21`。 | Outage-admission release type 变更为 `OUTAGE_ADMISSION_RELEASE_ONLY`。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.10.schema.json` | CANDIDATE-REPLACED（仅为提案） |
| 1.2.11 | `+4 / -0 / ~27` 个 pointers；`minLength=234`、`required=422`、`pattern=70`、`enum=21`。 | Common-envelope `schema_artifact_revision`，以及扩展的 subject、owner-authority、causal-order、integrity 和 channel-binding requirements。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.11.schema.json` | CANDIDATE-REPLACED（仅为提案） |
| 1.2.12 | `+85 / -52 / ~6` 个 pointers；`minLength=234`、`required=435`、`pattern=70`、`enum=21`。 | Owner-specific high-water structures，以及 inventory-epoch、producer-registration、provider-attempt、receipt、reservation 和 work-item high-water 字段。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.12.schema.json` | CANDIDATE-REPLACED（仅为提案） |
| 1.2.13 | `+3 / -6 / ~9` 个 pointers；`minLength=233`、`required=434`、`pattern=70`、`enum=21`。 | 在 conditional requirements 中增加 provider request 和 provider outcome evidence references；移除较早的 participant-intent reference。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.13.schema.json` | CANDIDATE-REPLACED（仅为提案） |
| 1.2.14 | `+6 / -0 / ~6` 个 pointers；`minLength=234`、`required=435`、`pattern=70`、`enum=21`。 | `forget_fence_generation_high_water` 及相关类型化声明。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.14.schema.json` | CANDIDATE-REPLACED（仅为提案） |
| 1.2.15 | `+73 / -0 / ~7` 个 pointers；`minLength=241`、`required=448`、`pattern=71`、`enum=21`。 | Origin-authentication 和 transport-context envelope 族，包括 issuer、channel-binding、received-at、sender-authority、sender-subject，以及 transport-context references 和 digests。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.15.schema.json` | CANDIDATE-REPLACED（仅为提案） |
| 1.2.16 | `+46 / -4 / ~31` 个 pointers；`minLength=247`、`required=455`、`pattern=72`、`enum=21`。 | `permission_epoch`、`scope_generation_ref`、`provider_idempotency_namespace_ref`、dependency-closure cursor/root、final-request-boundary generation；I-branch inventory 字段重命名为 `producer_domain_inventory_epoch_ref`。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.16.schema.json:2499`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.16.schema.json:3258`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.16.schema.json:3269` | CANDIDATE-REPLACED（仅为提案） |

### 1.2.17 的差异与分叉

相对于 1.2.16，制品修订号 1.2.17 的实测差异为 `+45 / -0 / ~7` 个 pointers。其非空约束声明实测包括 `required=464`（从 455 增加）和 `minLength=251`（从 247 增加）。新增或扩展的字段族包括 `owner_snapshot_ref`、`owner_snapshot_digest`、`owner_snapshot_attestation_ref`、`owner_snapshot_attestation_digest`、`owner_ledger_root`、`scope_generation_ref`、`anti_rollback_anchor_ref`、`owner_specific_high_waters` 和 `owner_specific_high_waters_digest`（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2557`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3290-3330`）。

**分叉 1 — I-branch inventory 字段名**

1.2.17 conditional requirement 在 `$defs/ownerSnapshot/allOf[0]/then/properties/owner_specific_high_waters/required` 的第三项中命名为 `producer_domain_inventory_epoch_ref`（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2557`）。I-branch object 设置了 `additionalProperties: false`（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3290`），定义了 `producer_domain_inventory_epoch_ref`（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3316`），并在自身的 required list 中要求同一字段（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3327`）。因此，conditional requirement 和 I-branch object 命名的是同一个字段；此前记录的 artifact-level 冲突已不存在。基于 #1999（`7eba3c63e`），该分叉已判定为 CLOSED，并已在 `21e71a403d` 合并至 `main`。fixture `neg_i_snapshot_legacy_inventory_alias.json` 仍作为回归锚点：当前 Rust validator 仍会接受该 legacy alias，因为尚未实现嵌套字段名检查。artifact-level 分叉已关闭；实现侧缺口仍由 CRATES/BMCP lane 在本 ledger 之外跟踪。对应的 1.2.16 conditional requirement 也使用 `producer_domain_inventory_epoch_ref`（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.16.schema.json:2499`）。

处置：**CLOSED（artifact-level）**。conditional requirement 和 I-branch object 现在一致使用 `producer_domain_inventory_epoch_ref`。此前的 Schema 结构不匹配已由 #1999（`7eba3c63e`）修正，并在 `21e71a403d` 合并至 `main`。fixture `neg_i_snapshot_legacy_inventory_alias.json` 仍作为回归锚点，但当前 Rust validator 仍会接受该 legacy alias，因为尚未实现嵌套字段名检查。实现侧关闭工作由 CRATES/BMCP lane 负责，并在本 ledger 之外跟踪。本次关闭仅适用于 artifact-level 分叉；不代表 Rust validator 已符合要求。

**分叉 2 — 复制的顶层 description**

制品修订号 1.2.13、1.2.14、1.2.15、1.2.16 和 1.2.17 的顶层 `description` 前 120 个字符完全相同，均以 `Schema artifact revision 1.2.x. Corrects C Provider Outcome HANDOFF_REJECTED structural requirements ...` 开头。这段重复文本无法描述这些制品之间实测的 pointer 差异（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.13.schema.json:5`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.14.schema.json:5`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.15.schema.json:5`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.16.schema.json:5`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:5`）。

处置：**DIVERGENT（已登记，OPEN）**。保留该 description 作为制品文本，但不将其用于证明版本间结构变化。Pointer 测量仍是溯源依据。任何 description 修正都属于需要 Owner 裁定的独立 Schema/文档变更。

**分叉 3 — applied-delivery-evidence description**

`bmcp.applied-delivery-evidence-1.0.0.schema.json` 的 description 特别引用 Unified 1.2.15 Gateway C Provider Outcome messages（`08-bmcp-protocol/schemas/bmcp.applied-delivery-evidence-1.0.0.schema.json:5`）。

处置：**DIVERGENT（已登记，OPEN）**。该 description 被视为针对 1.2.15 的特定文本引用，而不是证明 Unified 制品修订号 1.2.17 具有相同版本范围的证据。该 description 是否需要单独更新仍为 OPEN，并属于需要 Owner 裁定的独立 Schema 变更。

### 冲突登记表及处置

| ID | 冲突声明及溯源 | 以哪份来源为准及原因 | 对另一来源的处理 | 残余风险 / OPEN |
|---|---|---|---|---|
| C-a | `canonical current version: NOT DECLARED`（`08-bmcp-protocol/protocol-index.md:114`）与此前拟议的 1.2.17 候选基线（`08-bmcp-protocol/protocol-index.md:195-199`）。 | 明确的 NOT DECLARED 声明继续决定 canonical-current 状态。Owner 已批准 BMCP Unified 1.2.17 作为 Phase 1 协议基线，记录于 `14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md`。 | 就 Phase 1 基线而言，候选基线提案已由记录在案的 Owner 决定取代；但该决定不覆盖或替代 NOT DECLARED。 | Phase 1 ratification 问题已由 ADR 裁定。版本发布/公布规则和 1.2.17 validator 缺口仍为 OPEN。 |
| C-b | 制品修订号 1.2.17 与 wire family 版本 1.3.0（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2113-2115`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2278-2280`）。 | 两项声明分别决定各自的版本轴：`schema_artifact_revision` 标识 1.2.17；`schema_version` 标识 1.3.0。Schema 中明确命名的属性和常量确立了这一差异。 | 两个值互不覆盖。任何未限定的 `current 1.2.17` 表述均降级为有歧义的非权威引用。 | canonical-current 声明必须明确命名其版本轴；目前没有提供此类声明（`08-bmcp-protocol/protocol-index.md:114`）。 |
| C-c | conditional requirement 和已关闭的 I-branch object 均使用 `producer_domain_inventory_epoch_ref`（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2557`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3290`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3316`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3327`）。 | 在 `additionalProperties: false` 约束下，conditional requirement、分支内属性定义和 required list 标识了相同的 I-branch 字段词汇。此前的 artifact-level 不匹配已由 #1999（`7eba3c63e`）修正，并在 `21e71a403d` 合并至 `main`。 | artifact-level 分叉已 CLOSED。fixture `neg_i_snapshot_legacy_inventory_alias.json` 仍作为回归锚点；当前 Rust validator 仍会接受 legacy alias，因为尚未实现嵌套字段名检查。 | artifact-level 修正已完成。实现侧嵌套字段名验证仍是未解决缺口，由 CRATES/BMCP lane 负责，本 ledger 不将其判定为已关闭。 |
| C-d | Summary 和 A 节声明了 93 和 5599 个约束（`08-bmcp-protocol/schema-nonempty-audit.md:22-25`；`08-bmcp-protocol/schema-nonempty-audit.md:53`），而实测各节数据行合计为 5613，A 节包含 107 行。A 节包含 1.0.2 行；F 节说明 1.0.2 已在 A 节审计，不重复列出（`08-bmcp-protocol/schema-nonempty-audit.md:5629-5631`）。 | 实测各节行数决定审计中物理存在的行数：A=107，A 至 G 合计=5613。各节标题声明值之和仍为 5599，这是另一项存在冲突的声明计数。A 节的 1.0.2 行决定这些行的实际位置；F 节的 no-repeat 声明决定其所表达的不重复列出意图。 | 93 和 5599 保留为历史声明，但不再作为当前实测各节行数的聚合计数。F 节的不重复声明不会移除物理存在于 A 节的 1.0.2 行。 | 5613 实测行与 5599 声明值之间的 14 行差异，以及 A 节 107 条实测行与 93 条声明约束之间的差异，仍是计数协调证据。不静默删除或重新计算任何表格行。 |
| C-e | 审计包含 `88bf4875` 基线章节，并引用 `#500` 和 `f3ddeb76`；protocol index 将 `2f8c00d8` 标识为其审计基线（`08-bmcp-protocol/schema-nonempty-audit.md:53`；`08-bmcp-protocol/protocol-index.md:23`）。当前 lane 基线为 `d448fd6f657c70e6748870745848e81989e65983`。 | 提供的当前 lane 基线 `d448fd6f657c70e6748870745848e81989e65983` 决定本候选基线 lane 的身份。没有证据证明任何较早的审计锚点与该基线相同。 | `88bf4875`、`#500`、`f3ddeb76` 和 `2f8c00d8` 保留为历史审计引用，不作为当前候选 lane 的审计锚点。 | 经验证的审计运行或明确映射至 `d448fd6f657c70e6748870745848e81989e65983` 的审计锚点仍为 OPEN。未提供 `88bf4875`、`#500`、`f3ddeb76` 和 `2f8c00d8` 之间的确切关系。 |
| C-f | 共享契约提出 `OWNER-SNAPSHOT-CONTRACT-1.2.18`（`08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md:779`），而候选 Schema 制品为 1.2.17（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2278-2280`）。 | Schema 的 `schema_artifact_revision` 决定 Schema 制品版本轴；Phase 契约中明确命名的 `OWNER-SNAPSHOT-CONTRACT` 决定共享契约版本。这是两个名称不同的版本主体。 | 不将 `OWNER-SNAPSHOT-CONTRACT-1.2.18` 解释为替代 Schema 修订号，也不将其视为 Schema 1.2.17 已被替代的证据。它仍可作为共享契约提案引用。 | 共享契约与候选 Schema 详细字段要求之间的关系仍受该契约的 Owner 流程约束。契约声明 RecoveryJoin 1.0.2 标识保持不变；未来升级到 1.0.3 时，必须同步迁移文件名和测试命名（`08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md:781-783`）。 |

### 仍缺少的 Ratification 输入（历史门槛记录）

以下输入是在本提案实测时记录为缺失的。Phase 1 基线问题此后已由 `14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md` 裁定（BMCP Unified 1.2.17 = DECIDED）；版本发布/公布规则、任何独立的 `canonical current version` 决策，以及 1.2.17 validator 缺口仍为 OPEN。该清单保留为历史门槛记录。

1. **H Owner 的版本公布与替代规则。** 用于确定如何将候选制品修订版本提议为替代版本的版本公布和生命周期规则仍为 OPEN（`08-bmcp-protocol/protocol-index.md:195-205`）。
2. **Architecture Owner 对 canonical-current 的独立裁定。** 仍需单独的 Architecture Owner 输入，明确是否声明 canonical current version，以及该声明指向哪条版本轴（`08-bmcp-protocol/protocol-index.md:114-121`；`08-bmcp-protocol/protocol-index.md:215`）。
3. **1.2.17 I-branch 字段名分叉裁定。** conditional requirement 和 I-branch object 现在一致使用 `producer_domain_inventory_epoch_ref`；基于 #1999（`7eba3c63e`），artifact-level 冲突已判定为 CLOSED，并在 `21e71a403d` 合并至 `main`（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2557`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3290-3327`）。fixture `neg_i_snapshot_legacy_inventory_alias.json` 仍作为回归锚点，但 Rust validator 仍会接受 legacy alias，因为尚未实现嵌套字段名检查。实现侧关闭工作仍由 CRATES/BMCP 在本 ledger 之外负责。

本 ledger 不替代上述任何输入，也不记录任何 ratification gate 已完成（`08-bmcp-protocol/protocol-index.md:215`）。

### 非主张事项

本候选 ledger 不主张：

- 生产一致性或生产运行时符合性；所记录证据涉及 Schema 制品及其实测结构和非空约束数据（`08-bmcp-protocol/schema-nonempty-audit.md:22-26`）。
- 超出明确标识的 Schema 和契约证据之外的 C、D、I 或 Storage authority（`08-bmcp-protocol/protocol-index.md:193-215`）。
- D 已采纳任何 proof 或 proof profile；**OPEN — 未提供证据**。
- Owner acceptance 已记录，并由 `14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md` 裁定。Phase 1 协议基线为 BMCP Unified 1.2.17（**DECIDED**）；`canonical current version` 仍为 `NOT DECLARED`。
- Unified Schema 制品修订号 1.2.17 已通过完整安全审计；现有证据证明的是非空约束审计覆盖，而不是一般意义上的安全审计结果（`08-bmcp-protocol/schema-nonempty-audit.md:22-26`）。
- `canonical current version` 已经声明；现有声明仍为 `NOT DECLARED`（`08-bmcp-protocol/protocol-index.md:114`）。

## 相关协议契约与章节索引

### H Idempotency Namespace and Replay Boundary Contract

文件：[`docs/en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md`](../../en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md)

- [§1. Reading rules and vocabulary](../../en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#1-reading-rules-and-vocabulary)
- [§2. Authority boundaries and exact source pins](../../en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#2-authority-boundaries-and-exact-source-pins)
- [§3. Idempotency namespace and key ownership](../../en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#3-idempotency-namespace-and-key-ownership)
- [§3.1 Proposed lookup identity](../../en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#31-proposed-lookup-identity)
- [§3.2 Canonicalization and deterministic tuple encoding](../../en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#32-canonicalization-and-deterministic-tuple-encoding)
- [§3.3 Generation and collision isolation](../../en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#33-generation-and-collision-isolation)
- [§3.4 Request digest binding](../../en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#34-request-digest-binding)
- [§4. Deduplication window and persistence](../../en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#4-deduplication-window-and-persistence)
- [§5. Linearization points](../../en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#5-linearization-points)
- [§6. Durable receipt and immutability](../../en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#6-durable-receipt-and-immutability)
- [§7. Failure and duplicate semantics](../../en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#7-failure-and-duplicate-semantics)
- [§8. Replay and crash recovery](../../en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#8-replay-and-crash-recovery)
- [§8.1 C/G Applied join](../../en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#81-cg-applied-join)
- [§9. Fence and replay disclosure](../../en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#9-fence-and-replay-disclosure)
- [§10. Non-goals and unresolved decisions](../../en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#10-non-goals-and-unresolved-decisions)
- [§11. Reviewer checkpoints](../../en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#11-reviewer-checkpoints)
- [§12. Current disposition](../../en/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#12-current-disposition)

### Owner Snapshot Namespace and Fence Currentness Contract

文件：[`docs/en/08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md`](../../en/08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md)

- §1. Document identity and status
- §2. Scope and out-of-scope
- §2.1. Owner Snapshot capture boundary — NEW DESIGN PROPOSAL, NOT A BMCP 1.2.17 APPROVED FACT
- §3. Namespace definition (NS-PR-01..05)
- §3.1. Three independent namespaces and their decision points — NEW DESIGN PROPOSAL, NOT A BMCP 1.2.17 APPROVED FACT
- §4. Canonicalization algorithm
- §5. Dual high-water comparison
- §6. Currentness determination
- §6.1. Mandatory authoritative-state availability and rejection — NEW DESIGN PROPOSAL, NOT A BMCP 1.2.17 APPROVED FACT
- §7. Issuer identity and keys
- §8. Decision table
- §9. NOT_DECIDED items
- §10. Conformance status

### Adapter Capability and Applied Attestation

文件：[`docs/en/08-bmcp-protocol/adapter-capability-and-applied-attestation.md`](../../en/08-bmcp-protocol/adapter-capability-and-applied-attestation.md)

- [§1. Capability declaration](../../en/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#1-capability-declaration)
- [§1.1 Closed capability declaration field set — proposed normative constraint](../../en/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#11-closed-capability-declaration-field-set--proposed-normative-constraint)
- [§1.2 Deny-by-default capability evaluation — proposed normative constraint](../../en/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#12-deny-by-default-capability-evaluation--proposed-normative-constraint)
- [§1.3 Capability epoch and declaration immutability](../../en/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#13-capability-epoch-and-declaration-immutability)
- [§1.4 Capability declaration is not per-request proof](../../en/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#14-capability-declaration-is-not-per-request-proof)
- [§2. Conformance tiers](../../en/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#2-conformance-tiers)
- [§2.1 Explicit proof-layer boundaries — proposed normative clarification](../../en/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#21-explicit-proof-layer-boundaries--proposed-normative-clarification)
- [§3. Attestation data model](../../en/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#3-attestation-data-model)
- [§3.1 Applied attestation must bind the exact operation — proposed normative clarification](../../en/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#31-applied-attestation-must-bind-the-exact-operation--proposed-normative-clarification)
- [§4. Full Applied proof predicate](../../en/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#4-full-applied-proof-predicate)
- [§5. Evidence profile and privacy](../../en/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#5-evidence-profile-and-privacy)
- [§6. Protected region invariant](../../en/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#6-protected-region-invariant)
- [§7. Capability negotiation and epoch invalidation](../../en/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#7-capability-negotiation-and-epoch-invalidation)
- [§8. Required conformance tests](../../en/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#8-required-conformance-tests)
- [§8.1 Additional capability and attestation negative tests — proposed normative additions](../../en/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#81-additional-capability-and-attestation-negative-tests--proposed-normative-additions)
- [§9. Ownership and open decisions](../../en/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#9-ownership-and-open-decisions)
- [§10. Forget capability declaration and ACK boundary](../../en/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#10-forget-capability-declaration-and-ack-boundary)
- [§11. Phase 3.6 exact final-request field mapping — H candidate addendum](../../en/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#11-phase-36-exact-final-request-field-mapping--h-candidate-addendum)
- [§11.1 Canonical request and delivery binding](../../en/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#111-canonical-request-and-delivery-binding)
- [§11.2 Managed Region completeness and digest](../../en/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#112-managed-region-completeness-and-digest)
- [§11.3 Protected identity and authority bindings](../../en/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#113-protected-identity-and-authority-bindings)
- [§11.4 Evidence provenance, integrity and correlation](../../en/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#114-evidence-provenance-integrity-and-correlation)
- [§11.5 Per-request coverage and capability ceiling](../../en/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#115-per-request-coverage-and-capability-ceiling)
- [§11.6 Idempotency, replay and temporal rules](../../en/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#116-idempotency-replay-and-temporal-rules)
- [§11.7 Required owner decisions and non-claims](../../en/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#117-required-owner-decisions-and-non-claims)
- [§11.8 CGH-APPLIED-1.1 causal-order and recovery-batch evidence bridge — candidate](../../en/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#118-cgh-applied-11-causal-order-and-recovery-batch-evidence-bridge--candidate)
- [§11.9 Explicit C provider outcome and owner-local gate release bindings — candidate](../../en/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#119-explicit-c-provider-outcome-and-owner-local-gate-release-bindings--candidate)

## 实现映射

本节将协议清单和验证控制映射到已核验的 Crate 及仓库入口。

| 规格关注点 | Crate | 入口 | 状态 |
|---|---|---|---|
| Unified Schema 版本 1.2.0–1.2.17 及 envelope 验证 | bmcp-protocol | crates/bmcp-protocol/src/unified_1_2_17.rs: validate_unified_1_2_17_envelope | PARTIAL |
| 协议消息类型及 envelope 字段定义 | bmcp-protocol | crates/bmcp-protocol/src/lib.rs: message_type | IMPLEMENTED |
| 1.2.17 候选版本验证报告 | bmcp-protocol | crates/bmcp-protocol/src/unified_1_2_17.rs: Unified1217ValidationReport | IMPLEMENTED |
| 索引一致性门禁及 Schema 清单 | UNMAPPED | 08-bmcp-protocol/scripts/check_protocol_index.py: check_protocol_index.py | IMPLEMENTED |
| 索引一致性回归测试 | UNMAPPED | 08-bmcp-protocol/tests/test_protocol_index_consistency.py: test_protocol_index_consistency.py | IMPLEMENTED |
| 服务端请求处理 | bmcp-server | crates/bmcp-server/src/lib.rs: handle_request_body | PARTIAL |

## 偏差

本节记录有证据支持的差异，不依据清单证据主张语义符合性。

| 规格陈述 | 观测到的实现 | 偏差类别（NONE / PARTIAL / DIVERGENT） | 依据 |
|---|---|---|---|
| 索引清点消息类型和 Schema 制品，但不认证语义正确性。 | `bmcp-protocol` 暴露协议 envelope 字段和消息类型标识符。 | NONE | crates/bmcp-protocol/src/lib.rs: message_type |
| Unified 1.2.17 是 DECIDED 的 Phase 1 协议基线；canonical current version 仍为 NOT DECLARED；1.2.17 I-branch 和版本发布实现义务继续由实现侧跟踪。 | 存在专用的 1.2.17 envelope validator 和验证报告。 | NONE | crates/bmcp-protocol/src/unified_1_2_17.rs: validate_unified_1_2_17_envelope_report |
| Unified Schema 的 canonical current 仍为 NOT DECLARED。 | 实现证据能够证明验证能力，但不能证明 canonical-current authority。 | NONE | crates/bmcp-protocol/src/unified_1_2_17.rs: Unified1217ValidatedMessage |
| CSubmitOutcome 符合性边界需要独立验证。 | 所提供的证据未能确立存在对应的实现符号。 | PARTIAL | NOT VERIFIED |
| RecoveryJoin 1.0.2 符合性边界需要独立验证。 | 所提供的证据未能确立存在对应的实现符号。 | PARTIAL | NOT VERIFIED |
| 索引一致性由专用检查器和回归测试强制执行。 | 检查器和测试制品确实存在；尚未确立它们已在 CI 中运行并强制执行。 | PARTIAL | NOT VERIFIED |

## 未实现项

本节列出尚未解决的实现或验证缺口及其阻塞里程碑。

| 项目 | 未实现原因 | 缺口 Owner | 阻塞里程碑 |
|---|---|---|---|
| 正式声明 canonical current | 独立的 canonical-current 决策以及版本发布/公布规则仍未解决；这与已 DECIDED 的 Phase 1 基线相互独立。 | H Owner | MO-4 |
| CSubmitOutcome 语义符合性验证 | 所提供的 Crate 证据未能证明所需的符合性实现已经存在。 | CRATES/A | MO-4 |
| RecoveryJoin 1.0.2 语义符合性验证 | 所提供的 Crate 证据未能证明所需的符合性实现已经存在。 | CRATES/A | MO-4 |
| 索引一致性门禁的 CI 强制执行 | 检查器和测试存在，并不能证明已经集成到 CI。 | ARCH_DOC | MO-5 |

## 责任 Owner

本节依据已记录的 Owner Ruling 分配责任。

| 领域 | 责任 Owner | 责任归属证据 |
|---|---|---|
| BMCP 协议版本管理与发布 ratification | H Owner | Owner Ruling 2026-12-01 |
| Canonical Schema 基线与架构兼容性 | Architecture Owner | Owner Ruling 2026-12-01 |
| BMCP 协议 Crate 实现 | CRATES/A | Owner Ruling 2026-12-01 |
| 协议索引与制品清单文档 | ARCH_DOC | Owner Ruling 2026-12-01 |
| 跨支柱治理与里程碑控制 | META_GOV | Owner Ruling 2026-12-01 |
