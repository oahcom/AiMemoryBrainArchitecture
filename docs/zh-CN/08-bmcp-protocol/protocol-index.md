---
document_metadata:
  domain: protocol
  role: index
  steward: "经账户所有者委托的用户授权操作员"
  lifecycle:
    approval:
      decision_status: Under-Review
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Pending-Reapproval
  authority:
    canonical_status: Non-Canonical
    normative_status: Normative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: "08-bmcp-protocol/protocol-index.md"
    en: "docs/en/08-bmcp-protocol/protocol-index.md"
    zh-CN: null
---

# BMCP 协议消息索引

- 范围：`08-bmcp-protocol/`
- 审计基线：`2f8c00d835b04c75e71f1a6ba33e1e465445dec0`
- 目的：按 Schema 来源和制品存在情况，清点实际的 `message_type` 约束。本索引不认证语义正确性，也不证明生产符合性。
- 检查器：`python3 08-bmcp-protocol/scripts/check_protocol_index.py`
- 回归测试：`python3 -m unittest discover -s 08-bmcp-protocol/tests -p 'test_protocol_index_consistency.py' -v`
- 英文对应文档：[BMCP Protocol Message Index](../../en/08-bmcp-protocol/protocol-index.md)
- 源规范：[08-bmcp-protocol/protocol-index.md](../../../08-bmcp-protocol/protocol-index.md)
- 源版本：3c2b2c600c57cc23c3c25e253093a7582f29faff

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
| `C_PROVIDER_OUTCOME_RECORDED` | C 所有的 CSubmitOutcome 1.0.1 源 Schema fixture；H Phase 3.8.26 join addendum；C outcome 语义仍归 C 所有 | `schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` — `/oneOf/10/allOf/1/properties/message_type/const`；重复条件 guard 位于 `/oneOf/10/allOf/9/if/properties/message_type/const` | `validators/canonical_validator.py`；`validators/envelope_auth_validator.py`；`validators/gateway_attestation_validator.py` | `tests/conformance/provider_outcome/test_provider_outcome.py`；`tests/conformance/provider_outcome/test_provider_outcome_validator.py`；`tests/conformance/provider_outcome/test_canonical_validator_coverage.py`；`tests/conformance/provider_outcome/test_envelope_auth_validator.py`；`tests/conformance/provider_outcome/test_gateway_attestation_validator.py` | **PARTIAL** — BMCP 结构/参考验证已经存在；C 所有的 issuer、ledger、gate、provider side effect 和 final-request authority 检查仍依赖外部权威，在不可用时必须保持 `UNKNOWN`。 |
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

文档 frontmatter 仍然具有权威性：`decision_status: Under-Review`、`verification_status: Unverified` 和 `normative_status: Normative`。本节 MUST NOT 覆盖或提升这些 metadata 值。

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

## Unified 1.2.17 Phase 1 基线证据台账（DECIDED；Canonical Current NOT DECLARED）

### 状态与 authority 边界

**状态：Phase 1 基线 DECIDED — BMCP Unified 1.2.17，已由 `14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md` 裁定；`canonical current version` 仍为 NOT DECLARED，1.2.17 validator 缺口以及版本发布/公布规则仍为 OPEN。** 以下 ledger 行是支持该决定的实测记录，而不是尚待批准的请求。

该 ledger 记录实测 Schema 制品、结构差异、审计覆盖、溯源冲突和未解决的候选基线风险。它不会独立提升超越已升级文档 metadata（`decision_status: Under-Review`、`verification_status: Unverified`、`normative_status: Normative`、`canonical_status: Non-Canonical`；`08-bmcp-protocol/protocol-index.md` §document_metadata）之外的批准、验证或规范权威状态。

现有声明保持不变：**canonical current version: NOT DECLARED**（`08-bmcp-protocol/protocol-index.md:114`）。观测到的最高制品修订号 1.2.17，以及 DECIDED 的 Phase 1 基线，都不是 canonical current version 声明（`08-bmcp-protocol/protocol-index.md:114-121`；`08-bmcp-protocol/protocol-index.md:193-205`）。

本 ledger 不构成对 canonical current version 的 ratification，不批准生命周期转换、supersession 或 archival。较早的制品修订版本保留其已记录的身份和证据；以下任何拟议替代处置仍然只是提案，而不是终态生命周期转换（`08-bmcp-protocol/protocol-index.md:195-205`）。

现有 `## Message types` 章节及其 22 行、六列的表格仍位于本 ledger 之外。本 ledger 是追加章节，不修改该表格（`08-bmcp-protocol/protocol-index.md` §Message types；`08-bmcp-protocol/scripts/check_protocol_index.py`）。

### 两条版本轴（实测）

非权威镜像引用，唯一指向 `08-bmcp-protocol/protocol-index.md` 中的权威状态元组 `BMCP-1.2.17-BASELINE-STATUS-01`（不构成独立状态声明）：`schema_artifact_revision = 1.2.17`（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2278-2280`）标识单个 Schema 制品修订版本（依据 `OWNER_RULING_20261202#16` 为 Phase 1 `DECIDED` 基线），`schema_version = 1.3.0`（`...:2113-2115`；自 `1.2.9:2025-2027` 起未变）仅标识信封线上族语法版本。二者均严格独立于协议发布/生命周期版本轴（`protocol_version` / Phase 2 BMCP `1.3.0` 演进及 `canonical_current_declaration.status = NOT_DECLARED`，唯一由 `08-bmcp-protocol/version-release-policy.yaml` 与 `08-bmcp-protocol/version-lifecycle-state-machine.md` 治理；Issue #3145）。未来任何 canonical-current 声明 MUST 明确点名版本轴；未限定的 `current 1.2.17` 存在歧义。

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

文件：[`docs/zh-CN/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md`](../../zh-CN/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md)

- [§1. 阅读规则与术语](../../zh-CN/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#1-阅读规则与术语)
- [§2. 权限边界与精确源 pin](../../zh-CN/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#2-权限边界与精确源-pin)
- [§3. 幂等命名空间与 Key 所有权](../../zh-CN/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#3-幂等命名空间与-key-所有权)
- [§3.1 拟议查找身份](../../zh-CN/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#31-拟议查找身份)
- [§3.2 规范化与确定性元组编码](../../zh-CN/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#32-规范化与确定性元组编码)
- [§3.3 生成与碰撞隔离](../../zh-CN/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#33-生成与碰撞隔离)
- [§3.4 Request digest 绑定](../../zh-CN/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#34-request-digest-绑定)
- [§4. 去重窗口与持久化](../../zh-CN/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#4-去重窗口与持久化)
- [§5. 线性化点](../../zh-CN/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#5-线性化点)
- [§6. 持久回执与不可变性](../../zh-CN/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#6-持久回执与不可变性)
- [§7. 失败与重复语义](../../zh-CN/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#7-失败与重复语义)
- [§8. 重放与崩溃恢复](../../zh-CN/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#8-重放与崩溃恢复)
- [§8.1 C/G Applied 关联](../../zh-CN/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#81-cg-applied-关联)
- [§9. Fence 与重放披露](../../zh-CN/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#9-fence-与重放披露)
- [§10. 非目标与未决事项](../../zh-CN/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#10-非目标与未决事项)
- [§11. 审查检查点](../../zh-CN/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#11-审查检查点)
- [§12. 当前处置](../../zh-CN/08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md#12-当前处置)

### Owner Snapshot Namespace and Fence Currentness Contract

文件：[`docs/zh-CN/08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md`](../../zh-CN/08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md)

以下 § 条目仅为正文粗体小标题的标签，并非可点击的章节锚点。若要实现逐节跳转，须先将正文伪标题改为 Markdown 标题。

- §1. 文档标识与状态
- §2. 适用范围与不适用范围
- §2.1. Owner Snapshot 捕获边界——新设计提案，非 BMCP 1.2.17 已批准事实
- §3. 命名空间定义（NS-PR-01..05）
- §3.1. 三个独立命名空间及其判定点——新设计提案，非 BMCP 1.2.17 已批准事实
- §4. Canonicalization 算法
- §5. 双高水位比较
- §6. 当前性判定
- §6.1. 必须具备权威状态，否则拒绝——新设计提案，非 BMCP 1.2.17 已批准事实
- §7. 签发主体与密钥
- §8. 判定表
- §9. 未决项（NOT_DECIDED）
- §10. 一致性状态

### Adapter Capability and Applied Attestation

文件：[`docs/zh-CN/08-bmcp-protocol/adapter-capability-and-applied-attestation.md`](../../zh-CN/08-bmcp-protocol/adapter-capability-and-applied-attestation.md)

- [§1. 能力声明](../../zh-CN/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#1-能力声明)
- [§1.1 封闭的能力声明字段集 — 新增候选规范约束](../../zh-CN/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#11-封闭的能力声明字段集--新增候选规范约束)
- [§1.2 默认拒绝能力评估 — 新增候选规范约束](../../zh-CN/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#12-默认拒绝能力评估--新增候选规范约束)
- [§1.3 能力 Epoch 与声明不可变性](../../zh-CN/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#13-能力-epoch-与声明不可变性)
- [§1.4 能力声明不等于逐请求证明](../../zh-CN/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#14-能力声明不等于逐请求证明)
- [§2. 一致性等级](../../zh-CN/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#2-一致性等级)
- [§2.1 明确的证明层级边界 — 新增候选规范澄清](../../zh-CN/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#21-明确的证明层级边界--新增候选规范澄清)
- [§3. Attestation 数据模型](../../zh-CN/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#3-attestation-数据模型)
- [§3.1 Applied Attestation 必须绑定精确操作 — 新增候选规范澄清](../../zh-CN/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#31-applied-attestation-必须绑定精确操作--新增候选规范澄清)
- [§4. Full Applied 证明谓词](../../zh-CN/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#4-full-applied-证明谓词)
- [§5. 证据配置与隐私](../../zh-CN/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#5-证据配置与隐私)
- [§6. 受保护区域不变量](../../zh-CN/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#6-受保护区域不变量)
- [§7. 能力协商与 Epoch 失效](../../zh-CN/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#7-能力协商与-epoch-失效)
- [§8. 必需的一致性测试](../../zh-CN/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#8-必需的一致性测试)
- [§8.1 能力与 Attestation 补充负向测试 — 新增候选规范条款](../../zh-CN/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#81-能力与-attestation-补充负向测试--新增候选规范条款)
- [§9. 责任归属与开放决策](../../zh-CN/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#9-责任归属与开放决策)
- [§10. Forget 能力声明与 ACK 边界](../../zh-CN/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#10-forget-能力声明与-ack-边界)
- [§11. Phase 3.6 精确 Final Request 字段映射 — H 候选补充](../../zh-CN/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#11-phase-36-精确-final-request-字段映射--h-候选补充)
- [§11.1 规范请求和 Delivery 绑定](../../zh-CN/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#111-规范请求和-delivery-绑定)
- [§11.2 Managed Region 完整性与摘要](../../zh-CN/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#112-managed-region-完整性与摘要)
- [§11.3 受保护身份与权威绑定](../../zh-CN/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#113-受保护身份与权威绑定)
- [§11.4 证据来源、完整性和关联](../../zh-CN/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#114-证据来源完整性和关联)
- [§11.5 逐请求覆盖和能力上限](../../zh-CN/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#115-逐请求覆盖和能力上限)
- [§11.6 幂等、重放和时间规则](../../zh-CN/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#116-幂等重放和时间规则)
- [§11.7 必需 Owner 决议与非声明](../../zh-CN/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#117-必需-owner-决议与非声明)
- [§11.8 CGH-APPLIED-1.1 因果顺序与 recovery-batch 证据桥接 — 候选](../../zh-CN/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#118-cgh-applied-11-因果顺序与-recovery-batch-证据桥接--候选)
- [§11.9 明确的 C Provider outcome 与 Owner-local gate release 绑定 — 候选](../../zh-CN/08-bmcp-protocol/adapter-capability-and-applied-attestation.md#119-明确的-c-provider-outcome-与-owner-local-gate-release-绑定--候选)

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

## 语义校验器与 Conformance 验收矩阵（Issue #3145）

本索引 22 类 `message_type` 中，3 类已有专用语义校验器，剩余 **19 类** 需补齐专用校验器（其中 **7 类** 同步缺失 conformance 测试）；双版本轴规则以正文 `### 两条版本轴（实测）` 为唯一权威源，此处不重复定义。

| 覆盖分层（22 类映射） | 登记簿 `message_type` 标识符 | 强制语义校验与 Conformance 验收要求 | 责任方 |
| --- | --- | --- | --- |
| **已覆盖（3 类）** | `APPLIED_DELIVERY_EVIDENCE_RECORDED`、`C_PROVIDER_OUTCOME_RECORDED`、`RECOVERY_JOIN_PROOF` | 维持现有 `validators/*` 专用校验器与 conformance 回归基线，严禁静默降级。 | `H Owner` + `CRATES/A` |
| **A 层 — 缺校验器、有测试（12 类）** | `COC_PARTICIPANT_MANIFEST`、`COC_RECOVERY_CUTOFF_BATCH`、`JF10_BRIDGE_RECONCILIATION_RECORDED`、`JF10_I_TERMINAL_DECISION_OBSERVED`、`JF10_PREPARED_PARTICIPANT_REGISTERED`、`JF10_PREPARE_INTENT_REGISTERED`、`JF10_STORAGE_PARTICIPANT_RESOLVED`、`OWNER_LOCAL_GATE_RELEASE`、`OWNER_LOCAL_PENDING_GATE`、`PARTICIPANT_SET_RECONCILIATION`、`RECOVERY_CUTOFF_BATCH`、`RECOVERY_EPOCH_COMPLETED` | 补齐权威语义校验器（必填字段、水位/纪元单调性、`scope` 绑定、未知字段 Fail-Closed 拒绝），并在既有夹具上补齐版本错配与越权 Scope 负向向量。 | `H Owner` + `CRATES/A` |
| **B 层 — 校验器与测试双空白（7 类）** | `I_JF10_TERMINAL_DECISION_OBSERVED`、`OWNER_ADMISSION_ENTRY`、`OWNER_ADMISSION_SNAPSHOT_ATTESTATION`、`OWNER_GATE_RELEASE_ATTESTATION`、`STORAGE_JF10_PARTICIPANT_RESOLVED`、`Storage.PreparedParticipantReceipt`、`Storage.StorageResolutionProof` | 补齐专用语义校验器及每类至少 1 组正向黄金夹具 + 3 组负向 Fail-Closed 向量（信封畸形、权威过期、越权 Scope）；晋升 `CANDIDATE -> DECIDED` 前纳入 CI 强门禁。 | `H Owner` + `CRATES/A` |

### 能力协商（`adapter-capability-and-applied-attestation.md`）退出 `CANDIDATE` 晋升门禁

退出 `CANDIDATE` 状态 MUST 同时满足：（1）专用语义校验器强制校验 `1.2.17` 基线与显式能力白名单（严禁静默降级）；（2）正向协商、不支持能力 Fail-Closed 拒绝与 Applied Attestation 绑定向量全部通过；（3）经 `H_OWNER` + `ARCHITECTURE_OWNER` 双签登记于 `version-release-policy.yaml`，且不擅自变更 `canonical_current_declaration`。

### 总单 `#1873`（`U-08-BMCP`）收敛与核准台账

- [`bmcp-umbrella-1873-convergence-and-ratification-ledger.md`](../../../08-bmcp-protocol/bmcp-umbrella-1873-convergence-and-ratification-ledger.md)（英文对应：[`bmcp-umbrella-1873-convergence-and-ratification-ledger.en.md`](../../../08-bmcp-protocol/bmcp-umbrella-1873-convergence-and-ratification-ledger.en.md)）：汇总 4 个子单（`#348`、`#874`、`#1203`、`#1849`）、`BMCP-1.2.17-BASELINE-STATUS-01` 状态元组、22 类消息符合性缺口与 `H_OWNER` + `ARCHITECTURE_OWNER` 双签退出清单，且不将 `1.2.17` 越权晋升为 `canonical-current`。

### 7 个双盲区消息类型的 Sidecar Schema 归属与 `PG7-03` 映射（`#4464`）

- **7 个 Tier-B 盲区类型位于 Sidecar Schema：** 上述 7 个 Tier-B `message_type`（`I_JF10_TERMINAL_DECISION_OBSERVED`、`OWNER_ADMISSION_ENTRY`、`OWNER_ADMISSION_SNAPSHOT_ATTESTATION`、`OWNER_GATE_RELEASE_ATTESTATION`、`STORAGE_JF10_PARTICIPANT_RESOLVED`、`Storage.PreparedParticipantReceipt`、`Storage.StorageResolutionProof`）仅定义在三份旁侧 Schema（`schemas/bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json`、`schemas/bmcp.recovery-cutoff-1.0.5.schema.json`、`schemas/bmcp.storage-prepared-participant-proof-1.0.0.schema.json`）中，而非统一信封 `schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` 内；在 `CANDIDATE -> DECIDED` 晋级前仍须补齐独立语义校验器与一致性测试向量。
- **`PG7-03` 跨族等价互链：** 依据 `pg7-03-recovery-cutoff-105-unified-1217-equivalence-contract.md`（区别于 `version-release-policy.yaml` 的封闭制品状态枚举 `{CANDIDATE, DECIDED, SUPERSEDED, ARCHIVED}`），`1.0.5` 不可变保留并在跨族映射中归类为 `SUPERSEDED_BY_UNIFIED`，指向 `1.2.17` 统一 Phase 1 基线（`BMCP-1.2.17-BASELINE-STATUS-01`）。
