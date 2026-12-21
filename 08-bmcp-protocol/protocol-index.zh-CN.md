---
document_metadata:
  domain: protocol
  role: index
  steward: "NOT_ASSERTED — no Owner act or delegated authorization"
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
---

# BMCP 协议消息类型索引

- 范围：`08-bmcp-protocol/`
- 审计基线：`2f8c00d835b04c75e71f1a6ba33e1e465445dec0`
- 目的：按 Schema 中真实的 `message_type` 约束登记消息及工件存在性。本索引不为语义正确性或生产一致性背书。
- 检查器：`python3 08-bmcp-protocol/scripts/check_protocol_index.py`
- 回归测试：`python3 -m unittest discover -s 08-bmcp-protocol/tests -p 'test_protocol_index_consistency.py' -v`

## 盘点方法与实测结果

盘点器只遍历 `08-bmcp-protocol/schemas/*.json`，只统计附着于名为 `message_type` 的属性上的有限字符串约束（`const`、`enum`，包括嵌套的 `oneOf`/`anyOf`/`allOf` 和条件分支）。其他枚举、状态值、事件名、散文、fixture，以及没有有限取值的通用声明 `message_type: { "type": "string" }` 均不计为消息类型。

| 指标 | 审计基线结果 |
|---|---:|
| `schemas/` 中的 JSON Schema 文件 | 32 |
| 含有限 `message_type` 约束的文件 | 31 |
| 不含有限 `message_type` 约束的文件 | 1 |
| 唯一消息类型 | 22 |
| 本索引消息类型行数 | 22 |
| 缺失 / 多余 / 重复 / 无效索引行 | 0 / 0 / 0 / 0 |

唯一不含有限消息类型约束的文件是 `schemas/bmcp.i-owner-snapshot-attestation-1.0.0.schema.json`。它计入 Schema 文件总数，但不被误判为漏索引的消息。

## 消息类型

以下 JSON Pointer 指向精确的 `const` 约束（另有说明时除外）。对于重复版本族，本索引记录代表性观测工件，不据此宣布该版本为规范当前版本。

| 消息类型 | 定义来源 | Schema 与 JSON Pointer | Validator | 一致性测试 | 当前状态 |
|---|---|---|---|---|---|
| `APPLIED_DELIVERY_EVIDENCE_RECORDED` | `phase-3.8.25-h-applied-delivery-evidence-hardening-addendum.md`；`phase-3.8.26-h-applied-delivery-evidence-csubmitoutcome-join-addendum.md` | `schemas/bmcp.applied-delivery-evidence-1.0.0.schema.json` — `/properties/message_type/const` | `validators/applied_delivery_evidence_validator.py` | `tests/conformance/applied_delivery_evidence/test_applied_delivery_evidence.py` | **IMPLEMENTED (artifact presence)** — Schema、Validator 和测试文件均存在；不代表生产一致性。 |
| `COC_PARTICIPANT_MANIFEST` | Schema 内定义；`runtime_reference/recovery_cutoff_semantics.py` 是参考代码，不是权威来源 | `schemas/bmcp.recovery-cutoff-1.0.5.schema.json` — `/$defs/participantManifest/properties/message_type/const` | —（未找到专用 Validator） | `tests/conformance/recovery_cutoff/test_two_phase_recovery.py`（fixture/参考覆盖） | **SCHEMA PRESENT** — 测试/参考代码存在不等于权威一致性成立。 |
| `COC_RECOVERY_CUTOFF_BATCH` | Schema 内定义；`runtime_reference/unified_manifest_semantics.py` 是参考代码，不是权威来源 | `schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` — `/oneOf/0/allOf/1/properties/message_type/const` | —（参考语义不是生产 Validator） | `tests/conformance/recovery_cutoff/test_unified_manifest_1_2_15.py`；`tests/conformance/recovery_cutoff/test_unified_manifest_1_2_17.py` | **SCHEMA + REFERENCE TESTS PRESENT** — 不代表生产或权威一致性。 |
| `C_PROVIDER_OUTCOME_RECORDED` | C 所有的 CSubmitOutcome 1.0.1 来源 Schema fixture；H Phase 3.8.26 join 补充；C Outcome 语义仍归 C 所有 | `schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` — `/oneOf/10/allOf/1/properties/message_type/const`；重复条件 guard：`/oneOf/10/allOf/9/if/properties/message_type/const` | `validators/canonical_validator.py`；`validators/envelope_auth_validator.py`；`validators/gateway_attestation_validator.py` | `tests/conformance/provider_outcome/test_provider_outcome.py`；`tests/conformance/provider_outcome/test_provider_outcome_validator.py`；`tests/conformance/provider_outcome/test_canonical_validator_coverage.py`；`tests/conformance/provider_outcome/test_envelope_auth_validator.py`；`tests/conformance/provider_outcome/test_gateway_attestation_validator.py` | **PARTIAL** — BMCP 结构/参考验证已存在；C 所有的 issuer、ledger、gate、provider side-effect 和最终请求权威检查仍属外部依赖；证据不可用时保持 UNKNOWN。 |
| `I_JF10_TERMINAL_DECISION_OBSERVED` | `docs/en/07-agent-integration/phase-3.6-c-submit-cross-authority-causal-order-contract.md`（来源引用）；保留精确消息拼写 | `schemas/bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json` — `/oneOf/2/properties/message_type/const` | —（未找到专用 Validator） | —（未找到消息专属测试） | **SCHEMA PRESENT** — 不给出一致性结论。 |
| `JF10_BRIDGE_RECONCILIATION_RECORDED` | Schema 内定义；本次限定范围内未映射到独立规范来源 | `schemas/bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json` — `/oneOf/4/properties/message_type/const`；Unified 1.2.17：`/oneOf/9/allOf/1/properties/message_type/const` | —（未找到专用 Validator） | `tests/conformance/recovery_cutoff/test_unified_manifest_1_2_15.py`（消息族覆盖） | **SCHEMA + LIMITED TEST REFERENCE** — 无专用 Validator 或生产一致性结论。 |
| `JF10_I_TERMINAL_DECISION_OBSERVED` | Schema 内定义；不得与 `I_JF10_TERMINAL_DECISION_OBSERVED` 混为一谈 | `schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` — `/oneOf/7/allOf/1/properties/message_type/const` | —（未找到专用 Validator） | `tests/conformance/recovery_cutoff/test_unified_manifest_1_2_15.py`；`tests/conformance/recovery_cutoff/test_i_crypto_profile.py` | **SCHEMA + REFERENCE TESTS PRESENT** — 不代表生产权威验证。 |
| `JF10_PREPARED_PARTICIPANT_REGISTERED` | `docs/en/07-agent-integration/phase-3.6-c-submit-cross-authority-causal-order-contract.md` | `schemas/bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json` — `/oneOf/1/properties/message_type/const`；Unified 1.2.17：`/oneOf/6/allOf/1/properties/message_type/const` | —（未找到专用 Validator） | `tests/conformance/recovery_cutoff/test_unified_manifest_1_2_15.py`（消息族覆盖） | **SCHEMA + LIMITED TEST REFERENCE** — 无专用 Validator 或生产一致性结论。 |
| `JF10_PREPARE_INTENT_REGISTERED` | `docs/en/03-memory-brain/forget-fence-operation-and-publication-gate-part4.md`；`docs/en/07-agent-integration/phase-3.6-c-submit-cross-authority-causal-order-contract.md` | `schemas/bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json` — `/oneOf/0/properties/message_type/const`；Unified 1.2.17：`/oneOf/5/allOf/1/properties/message_type/const` | —（未找到专用 Validator） | `tests/conformance/recovery_cutoff/test_unified_manifest_1_2_15.py`（消息族覆盖） | **SCHEMA + LIMITED TEST REFERENCE** — 无专用 Validator 或生产一致性结论。 |
| `JF10_STORAGE_PARTICIPANT_RESOLVED` | Schema 内定义；不得与 `STORAGE_JF10_PARTICIPANT_RESOLVED` 混为一谈 | `schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` — `/oneOf/8/allOf/1/properties/message_type/const` | —（未找到专用 Validator） | `tests/conformance/recovery_cutoff/test_unified_manifest_1_2_15.py`（消息族覆盖） | **SCHEMA + LIMITED TEST REFERENCE** — 无专用 Validator 或生产一致性结论。 |
| `OWNER_ADMISSION_ENTRY` | Schema 内定义；本次限定范围内未映射到独立规范来源 | `schemas/bmcp.recovery-cutoff-1.0.5.schema.json` — `/$defs/admissionEntry/properties/message_type/const` | —（未找到专用 Validator） | —（未找到消息专属测试） | **SCHEMA PRESENT** — 不给出一致性结论。 |
| `OWNER_ADMISSION_SNAPSHOT_ATTESTATION` | Schema 内定义；本次限定范围内未映射到独立规范来源 | `schemas/bmcp.recovery-cutoff-1.0.5.schema.json` — `/$defs/ownerSnapshot/properties/message_type/const` | —（未找到专用 Validator） | —（未找到消息专属测试） | **SCHEMA PRESENT** — 不给出一致性结论。 |
| `OWNER_GATE_RELEASE_ATTESTATION` | Schema 内定义；本次限定范围内未映射到独立规范来源 | `schemas/bmcp.recovery-cutoff-1.0.5.schema.json` — `/$defs/gateRelease/properties/message_type/const` | —（未找到专用 Validator） | —（未找到消息专属测试） | **SCHEMA PRESENT** — 不给出一致性结论。 |
| `OWNER_LOCAL_GATE_RELEASE` | `runtime_reference/owner_gate_release_semantics_1_2_17.py`（仅参考语义） | `schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` — `/oneOf/3/allOf/1/properties/message_type/const` | —（参考代码不是权威生产 Validator） | `tests/conformance/recovery_cutoff/test_owner_gate_release_1_2_17.py`；`tests/conformance/recovery_cutoff/test_unified_manifest_1_2_17.py` | **SCHEMA + REFERENCE TESTS PRESENT** — 缺少 Owner verifier 时，权威检查仍为 UNKNOWN。 |
| `OWNER_LOCAL_PENDING_GATE` | `runtime_reference/unified_manifest_semantics.py`（仅参考语义） | `schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` — `/oneOf/2/allOf/1/properties/message_type/const` | —（参考代码不是权威生产 Validator） | `tests/conformance/recovery_cutoff/test_unified_manifest_1_2_15.py`；`tests/conformance/recovery_cutoff/test_i_crypto_profile.py` | **SCHEMA + REFERENCE TESTS PRESENT** — 缺少 Owner verifier 时，权威检查仍为 UNKNOWN。 |
| `PARTICIPANT_SET_RECONCILIATION` | `runtime_reference/unified_manifest_semantics.py`（仅参考语义） | `schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` — `/oneOf/1/allOf/1/properties/message_type/const` | —（参考代码不是权威生产 Validator） | `tests/conformance/recovery_cutoff/test_unified_manifest_1_2_15.py`；`tests/conformance/recovery_cutoff/test_unified_manifest_1_2_17.py` | **SCHEMA + REFERENCE TESTS PRESENT** — 缺少 Owner verifier 时，权威检查仍为 UNKNOWN。 |
| `RECOVERY_CUTOFF_BATCH` | `runtime_reference/recovery_cutoff_semantics.py`（仅参考语义） | `schemas/bmcp.recovery-cutoff-1.0.5.schema.json` — `/$defs/recoveryBatch/properties/message_type/const` | —（未找到专用权威 Validator） | `tests/conformance/recovery_cutoff/test_two_phase_recovery.py`；`tests/conformance/recovery_cutoff/test_hrc_semantics.py` | **SCHEMA + REFERENCE TESTS PRESENT** — 不代表生产或权威一致性。 |
| `RECOVERY_EPOCH_COMPLETED` | Schema 内定义；同时存在于 Recovery Cutoff 与 Unified 版本族 | `schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` — `/oneOf/4/allOf/1/properties/message_type/const`；以及 `schemas/bmcp.recovery-cutoff-1.0.5.schema.json` — `/$defs/epochCompleted/properties/message_type/const` | —（未找到专用 Validator） | `tests/conformance/recovery_cutoff/test_unified_manifest_1_2_15.py`; `tests/conformance/recovery_cutoff/test_unified_manifest_1_2_17.py`；`tests/conformance/recovery_cutoff/test_two_phase_recovery.py` | **SCHEMA + REFERENCE TESTS PRESENT** — 不代表生产一致性。 |
| `RECOVERY_JOIN_PROOF` | Phase 3.8 H-RJ-HW-01 §§5–7；消息类型拼写继承自固定源 Schema Blob `4b664e3bce465499bcdfd93796349a4ba7074002` | `schemas/bmcp.recovery-join-1.0.2.schema.json` — `/properties/message_type/const` | `validators/recovery_join_validator.py` | `tests/conformance/recovery_cutoff/test_recovery_join_schema_artifact.py`；`tests/conformance/recovery_cutoff/test_recovery_join_1_0_2.py` | **IMPLEMENTED (artifact presence)** — 不代表 D 已采纳 proof、生产一致性成立或权威 currentness 已验证；缺少 D callbacks 时保持 UNKNOWN。 |
| `STORAGE_JF10_PARTICIPANT_RESOLVED` | `docs/en/07-agent-integration/phase-3.6-c-submit-cross-authority-causal-order-contract.md`；精确拼写不同于 Unified 的 `JF10_STORAGE_PARTICIPANT_RESOLVED` | `schemas/bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json` — `/oneOf/3/properties/message_type/const` | —（未找到专用 Validator） | —（未找到消息专属测试） | **SCHEMA PRESENT** — 不给出一致性结论。 |
| `Storage.PreparedParticipantReceipt` | Schema 内定义；本次限定范围内未映射到独立规范来源 | `schemas/bmcp.storage-prepared-participant-proof-1.0.0.schema.json` — `/$defs/preparedReceiptMessage/properties/message_type/const; repeated conditional guard at /$defs/preparedReceiptMessage/allOf/0/if/properties/message_type/const` | —（未找到专用 Validator） | —（未找到消息专属测试） | **SCHEMA PRESENT** — 不给出一致性结论。 |
| `Storage.StorageResolutionProof` | Schema 内定义；本次限定范围内未映射到独立规范来源 | `schemas/bmcp.storage-prepared-participant-proof-1.0.0.schema.json` — `/$defs/storageResolutionMessage/properties/message_type/const; repeated conditional guard at /$defs/storageResolutionMessage/allOf/0/if/properties/message_type/const` | —（未找到专用 Validator） | —（未找到消息专属测试） | **SCHEMA PRESENT** — 不给出一致性结论。 |

## 完整 Schema 清单

本次审计目录中全部 32 个 JSON Schema 文件：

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

**最新观测工件：** `bmcp.coc-jf10-unified-1.2.17.schema.json`；基线/工件事实汇总见下文 `BMCP-1.2.17-BASELINE-STATUS-01`，而 canonical-current 声明权威唯一归属 `08-bmcp-protocol/version-release-policy.yaml` 与 `08-bmcp-protocol/version-lifecycle-state-machine.md`（当前 `NOT_DECLARED`）。

证据：
- 审计目录中存在 18 个不同的 Unified 工件，编号为 1.2.0 至 1.2.17。
- 1.2.17 是当前观测到的最高工件修订号。其排序本身不构成 canonical current version 声明。
- 版本发布/替代规则的存在本身不构成 canonical-current 声明。
- 一致性材料仍明确引用较早版本，包括 1.2.8、1.2.10、1.2.11、1.2.12、1.2.14、1.2.15 和 1.2.16。1.2.10 测试中的本地 skip 注释不是整个仓库的版本发布政策。
- 因此，在单独的 canonical-current 声明明确指定版本轴并提供所需权威证据之前，本索引 MUST NOT 写成 `Current unified schema: ...1.2.17...`。

**Canonical-current 权威边界：** Phase 1 基线裁定已经记录于 Owner ADR，但该裁定不满足或替代独立的 canonical-current 声明。任何未来的 canonical-current 声明 MUST 遵循版本发布与替代规则，并取得该规则要求的 Architecture Owner 批准。本索引 MUST NOT 根据工件排序或 Phase 1 基线裁定推断该声明。

## 类型定义（非消息类型）

以下类型不计入 22 个消息类型：

| 类型 | 定义来源 | 分类 |
|---|---|---|
| `ProducerRegistrationHighWater` | Phase 3.8 H-RJ-HW-01 §3 | 类型化 high-water 值；不是消息 envelope。 |
| `ForgetFenceGeneration` | Phase 3.8 H-RJ-HW-01 §5 | 类型化 Fence generation；不是消息 envelope。 |

## 证据边界声明

本索引记录 Schema 约束以及指定 Validator/测试工件是否存在。它**不**判定语义是否正确、完整、安全、可互操作或已获 Owner 接受。

- `IMPLEMENTED (artifact presence)` 不代表生产一致性、Runtime 集成、Owner 采纳或权威 currentness。
- `PARTIAL` 不等于 DONE；它表示边界未完成且仍依赖外部权威。
- BMCP 本地 Schema/结构验证不等于 C 语义验证。
- 参考实现或 fixture 测试不会自动成为权威 Validator。
- 必要权威或证据不可用时，`UNKNOWN` 必须继续保持 `UNKNOWN`。

没有 C 权威能力时，BMCP 无法确立 issuer/profile/key authenticity、C ledger inclusion 或 high-water currentness、gate linearization、provider evidence authenticity、实际 provider side-effect truth、COC transaction joins，或 `RequestDigest` 与最终 provider 请求边界实际字节之间的绑定。这些检查必须委托给 C 所有的 verifier；权威能力或证据不可用时必须保持 `UNKNOWN`。

I/D/Storage 所有的 trust、membership、fence 和 prepared-participant 权威也适用相同边界。本地结构或确定性绑定检查不能证明这些外部事实。

## 索引一致性门禁

检查器强制验证：
1. 每个 Schema 中发现的有限消息类型必须且只能出现在索引中一次。
2. 每个索引消息类型必须至少存在于一个 Schema。
3. 重复索引行必须失败。
4. 每行必须引用真实存在、且确实约束该消息类型的 Schema。
5. 新增 Schema 消息类型后，未更新索引必须失败。
6. 删除或重命名消息类型后，陈旧索引行必须被发现并失败。
7. 与 `message_type` 无关的枚举不得被计入。

从仓库根目录运行：

```sh
python3 08-bmcp-protocol/scripts/check_protocol_index.py
python3 -m unittest discover -s 08-bmcp-protocol/tests -p 'test_protocol_index_consistency.py' -v
```

该检查器只负责索引一致性，不验证消息语义、transport、framing、session、handshake、生产 Runtime 或 C/D/I/Storage 权威。

## 一致性测试运行入口

一致性测试位于 `08-bmcp-protocol/tests/conformance/` 下。

| 范围 | 运行命令或准备步骤 | 覆盖内容 |
|---|---|---|
| `applied_delivery_evidence/` | `python -m unittest discover -s 08-bmcp-protocol/tests/conformance/applied_delivery_evidence -p 'test_*.py' -v` | 此目录下的全部测试。 |
| `recovery_cutoff/` — RecoveryJoin | `python -m unittest discover -s 08-bmcp-protocol/tests/conformance/recovery_cutoff -p 'test_recovery_join*.py' -v` | 文件名匹配该模式的 RecoveryJoin 测试。 |
| `provider_outcome/` — C 加密配置 | `python -m unittest discover -s provider_outcome -p 'test_c_crypto_profile*interop.py' -v`（在 `08-bmcp-protocol/tests/conformance/` 下运行） | C 加密配置互操作测试；6 项。 |
| `recovery_cutoff/` — I 加密配置 | `python -m unittest discover -s recovery_cutoff -p 'test_i_crypto_profile.py' -v`（在 `08-bmcp-protocol/tests/conformance/` 下运行） | I 加密配置互操作测试；7 项。 |
| `recovery_cutoff/` — HRC 语义 | `python -m unittest discover -s recovery_cutoff -p 'test_hrc_semantics.py' -v`（在 `08-bmcp-protocol/tests/conformance/` 下运行） | HRC 语义测试；44 项。 |
| Conformance Node 依赖 | 在 `08-bmcp-protocol/tests/conformance/` 下运行 `npm ci`。 | 根据 `package-lock.json` 安装锁定的 `canonicalize@5.1.0` 依赖。三个 `.mjs` 参考实现均导入 `canonicalize`。 |

工作流 `.github/workflows/h-applied-delivery-evidence-conformance.yml` 运行上述五条 Python discover 命令。三个加密配置互操作测试文件需要 Node 依赖；未安装该依赖时，其 Node 子进程会失败，而不是跳过测试。本机安装依赖后，三个测试文件通过（共 13 项）。HRC 语义测试文件分别通过 `python -m unittest` 和 `python -m pytest`（44 项）。这些本机结果不表示工作流已经通过。

## CSubmitOutcome 一致性边界

provider_outcome 测试套件只检查固定的 C 所有 Draft 2020-12 Schema 和确定性结构；它不是 C 的语义 Validator。CPO-02、CPO-04、CPO-05、CPO-09 和 CPO-10 仍依赖 C 所有的 Outcome 语义、Ledger/High-Water 权威、Gate 证据和最终请求边界证明。

BMCP 本地 Validator 可以检查 Schema 有效性、必填字段、类型、枚举、未知成员、重复 JSON member 拒绝，以及输入对象中实际存在字段之间的确定性关系。它不能把不可用的 C 证据转换为成功。

## RecoveryJoin 1.0.2 一致性边界

RecoveryJoin Schema、Validator 和一致性测试均存在。Validator 检查 JSON/Schema 结构及确定性的 D 类型化 high-water/Fence 元组绑定。若未提供 D 权威 membership-proof authentication 或 Fence currentness 验证，则返回 `UNKNOWN`。这不表示 D 已采纳 proposed proof 格式，也不表示生产/Runtime 一致性已经成立。

## BMCP Schema 整合与规范基线

**权威状态元组——`BMCP-1.2.17-BASELINE-STATUS-01`（本索引唯一的状态权威来源）：**

| 维度 | 规范值 | 权威来源与含义 |
|---|---|---|
| 构件修订号 | `schema_artifact_revision = 1.2.17` | 标识单个 Schema 构件修订版本。 |
| 线上族版本 | `schema_version = 1.3.0` | 标识协议族线上版本。 |
| Phase 1 基线裁定 | BMCP Unified 1.2.17 = `DECIDED` | Owner 裁定记录见 `14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md`。 |
| Canonical-current 声明 | `NOT DECLARED` | 仅为记录快照；Phase 1 裁定不构成 canonical-current 声明，canonical-current 声明权威唯一归属 `08-bmcp-protocol/version-release-policy.yaml` 与 `08-bmcp-protocol/version-lifecycle-state-machine.md`。 |
| 索引文档元数据 | `Under-Review` / `Unverified` / `Non-Canonical` / `Normative` | 适用于本索引文档本身（按 Issue #3122 升级），不代表 Phase 1 基线裁定状态。 |

上述维度相互独立。构件修订号和线上族版本标识不同的版本轴。Phase 1 基线裁定属于治理裁定。Canonical-current 状态属于独立的版本发布声明。索引 frontmatter 描述索引文档自身。

ADR 仅对 Phase 1 基线裁定具有权威性。其 canonical scope 不声明规范当前 Schema 版本，也不代表已经发布协议版本。本节 MUST NOT 提升索引 frontmatter 状态。

### 历史候选提案（保留溯源记录）

下文的提案候选措辞记录历史提案阶段。其仅在 Phase 1 基线裁定这一维度被后续决定取代：BMCP Unified 1.2.17 已被裁定为 Phase 1 的 DECIDED 基线。这不构成 canonical-current、版本取代或归档决定。

### 生命周期处置提案

- `bmcp.coc-jf10-unified-1.2.0` 至 `bmcp.coc-jf10-unified-1.2.16`：**PROPOSED SUPERSESSION（拟议取代）**。在 H Owner 和 Architecture Owner 均正式批准并留下记录之前，MUST NOT 标记为 `SUPERSEDED`。
- `bmcp.applied-ack-1.1.0-jf10-bridge.schema.json`：**PROPOSED ARCHIVAL（拟议归档）**。在 H Owner 和 Architecture Owner 均正式批准并留下记录之前，MUST NOT 标记为 `ARCHIVED`。
- `bmcp.coc-jf10-unified-1.2.17.schema.json`：Phase 1 基线为 `DECIDED`；canonical-current 状态仍为 `NOT DECLARED`。不隐含任何版本取代或归档决定。

### 等价性要求

Recovery Cutoff、Recovery Join、Attestation 及相关 Schema 继续保持 `EQUIVALENCE-REQUIRED`。不得仅依据版本顺序或文件名时间顺序自动取代或归档。

等价性验证 MUST 包含消息类型、必需/可选字段、约束、生命周期含义、生产者/消费者职责及权威边界的字段级和语义映射。未解决的映射 MUST 保持 `OPEN`，MUST NOT 表述为已经等价。

### 历史批准门槛

Phase 1 基线问题已经由 ADR 裁定。任何尚未完成的双重批准要求，仅适用于拟议取代、归档或独立的 canonical-current 声明，不再适用于重新裁定 Phase 1 基线。

在这些独立生命周期转换或 canonical-current 声明所要求的批准完成记录之前，对应处置 MUST 保持提案状态。任何实现、索引条目或测试结果均不能单独将拟议状态转为终态生命周期状态。

## Unified 1.2.17 Phase 1 基线证据台账（DECIDED；Canonical Current NOT DECLARED）

### 状态与权威边界

本台账记录支撑唯一权威状态元组 `BMCP-1.2.17-BASELINE-STATUS-01` 的实测证据。它是证据记录，不是第二个状态权威来源、候选状态或尚待处理的 Phase 1 批准请求。

本台账的构件和结构实测记录 MUST 按该状态元组解释。本台账不独立提升超越已升级文档 frontmatter（`decision_status: Under-Review`、`verification_status: Unverified`、`normative_status: Normative`、`canonical_status: Non-Canonical`）之外的批准、验证或规范权威状态。

根据权威状态元组，canonical-current 声明仍为 `NOT DECLARED`。Phase 1 基线裁定、构件修订号和线上族版本 MUST NOT 被替代解释为该声明。

本台账不构成版本取代或归档。此前的构件修订号继续保留其已记录的身份和证据，直至相应生命周期批准完成记录。

现有 `## Message types` 区段及其 22 行、6 列表格仍不属于本台账的修改范围。本台账不修改该表格（`08-bmcp-protocol/scripts/check_protocol_index.py`）。

### 两条版本轴（实测）

上文唯一权威状态元组 `BMCP-1.2.17-BASELINE-STATUS-01` 的实测溯源（不再重复定义）：`schema_artifact_revision = 1.2.17`（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2278-2280`）标识单个 schema 构件修订版本（依据 `OWNER_RULING_20261202#16` 为 Phase 1 `DECIDED` 基线），`schema_version = 1.3.0`（`...:2113-2115`；自 `1.2.9:2025-2027` 起未变）仅标识信封线上族语法版本。二者均严格独立于协议发布/生命周期版本轴（`protocol_version` / Phase 2 BMCP `1.3.0` 演进及 `canonical_current_declaration.status = NOT_DECLARED`，唯一由 `08-bmcp-protocol/version-release-policy.yaml` 与 `08-bmcp-protocol/version-lifecycle-state-machine.md` 治理；Issue #3145）。未来任何 canonical-current 声明 MUST 明确点名版本轴；未限定的 `current 1.2.17` 存在歧义。

构件修订号 1.2.13、1.2.14、1.2.15、1.2.16 和 1.2.17 的顶层 `description` 前 120 个字符完全相同，尽管这些修订之间存在实测结构变化。因此，该 description 不能作为实际版本间结构增量的证据。指针实测才是本台账所记录结构变化的溯源依据（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.13.schema.json:5`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.14.schema.json:5`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.15.schema.json:5`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.16.schema.json:5`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:5`）。

### 1.2.0 → 1.2.16 收敛台账

下表包含 16 个以前一版本为比较基准的条目，从构件修订号 1.2.1 至 1.2.16。构件修订号 1.2.0 是该序列的实测起始构件，未提供其前一版本的增量。1.2.5 至 1.2.6 的条目单独保留，因为其实测指针新增数和删除数均为零（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.0.schema.json`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.6.schema.json`）。

| 构件修订号 | 相对前一版本的实测增量 | 引入或重命名的字段族 | 溯源 | 面向 1.2.17 的处置 |
|---|---|---|---|---|
| 1.2.1 | 指针 `+348 / -3 / ~3`；`minLength=211`、`required=270`、`pattern=46`、`enum=13`。 | COC commit-proof 和 record 引用；provider outcome 与 storage-resolution 字段；owner-signature 和 no-handoff proof 引用。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.1.schema.json` | CANDIDATE-REPLACED（仅提案） |
| 1.2.2 | 指针 `+184 / -83 / ~3`；`minLength=217`、`required=292`、`pattern=53`、`enum=15`。 | Admission state；participant intent 和 attempt 引用；owner admission、boundary、ledger、high-water 和 local-sequence 字段。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.2.schema.json` | CANDIDATE-REPLACED（仅提案） |
| 1.2.3 | 指针 `+64 / -0 / ~10`；`minLength=224`、`required=303`、`pattern=55`、`enum=15`。 | Owner-admission 和 participant-intent 要求；owner-local sequence 和 high-water 条件要求。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.3.schema.json` | CANDIDATE-REPLACED（仅提案） |
| 1.2.4 | 指针 `+12 / -1 / ~17`；`minLength=224`、`required=304`、`pattern=55`、`enum=16`。 | Provider-outcome 条件字段以及重新排序的 owner-admission 要求引用。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.4.schema.json` | CANDIDATE-REPLACED（仅提案） |
| 1.2.5 | 指针 `+261 / -52 / ~4`；`minLength=232`、`required=352`、`pattern=71`、`enum=16`。 | Admission ledger、admission set、batch-entry、barrier、attempt 和 owner-snapshot 结构；`owner_snapshots` 从 array 变为 object。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.5.schema.json` | CANDIDATE-REPLACED（仅提案） |
| 1.2.6 | 指针 `+0 / -0 / ~4`；`minLength=232`、`required=352`、`pattern=71`、`enum=16`。 | 没有指针新增或删除；发生 4 处取值变化，包括 `$id`、`description`、`title` 和一处 description 值。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.6.schema.json` | STRUCTURALLY-EQUAL（实测） |
| 1.2.7 | 指针 `+6 / -0 / ~6`；`minLength=233`、`required=352`、`pattern=71`、`enum=16`。 | Common-envelope signature profile、key-reference 描述、key-version 描述及相关签名元数据。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.7.schema.json` | CANDIDATE-REPLACED（仅提案） |
| 1.2.8 | 指针 `+4 / -0 / ~4`；`minLength=233`、`required=352`、`pattern=72`、`enum=16`。 | Owner-snapshot attestation digest 及相关 pattern/type 声明。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.8.schema.json` | CANDIDATE-REPLACED（仅提案） |
| 1.2.9 | 指针 `+394 / -107 / ~54`；`minLength=234`、`required=421`、`pattern=70`、`enum=21`。 | Common-envelope 线上版本变为 `1.3.0`；扩展 COC manifest、participant、quorum 和 commit-proof 结构。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.9.schema.json:2025-2027`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.9.schema.json` | CANDIDATE-REPLACED（仅提案） |
| 1.2.10 | 指针 `+1 / -0 / ~4`；`minLength=234`、`required=421`、`pattern=70`、`enum=21`。 | Outage-admission release type 变为 `OUTAGE_ADMISSION_RELEASE_ONLY`。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.10.schema.json` | CANDIDATE-REPLACED（仅提案） |
| 1.2.11 | 指针 `+4 / -0 / ~27`；`minLength=234`、`required=422`、`pattern=70`、`enum=21`。 | Common-envelope `schema_artifact_revision`，以及扩展的 subject、owner-authority、causal-order、integrity 和 channel-binding 要求。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.11.schema.json` | CANDIDATE-REPLACED（仅提案） |
| 1.2.12 | 指针 `+85 / -52 / ~6`；`minLength=234`、`required=435`、`pattern=70`、`enum=21`。 | Owner-specific high-water 结构及 inventory-epoch、producer-registration、provider-attempt、receipt、reservation 和 work-item high-water 字段。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.12.schema.json` | CANDIDATE-REPLACED（仅提案） |
| 1.2.13 | 指针 `+3 / -6 / ~9`；`minLength=233`、`required=434`、`pattern=70`、`enum=21`。 | 条件要求中的 provider request 和 provider outcome evidence 引用；移除先前的 participant-intent 引用。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.13.schema.json` | CANDIDATE-REPLACED（仅提案） |
| 1.2.14 | 指针 `+6 / -0 / ~6`；`minLength=234`、`required=435`、`pattern=70`、`enum=21`。 | `forget_fence_generation_high_water` 及相关类型声明。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.14.schema.json` | CANDIDATE-REPLACED（仅提案） |
| 1.2.15 | 指针 `+73 / -0 / ~7`；`minLength=241`、`required=448`、`pattern=71`、`enum=21`。 | Origin-authentication 和 transport-context 信封字段族，包括 issuer、channel-binding、received-at、sender-authority、sender-subject 以及 transport-context 引用和摘要。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.15.schema.json` | CANDIDATE-REPLACED（仅提案） |
| 1.2.16 | 指针 `+46 / -4 / ~31`；`minLength=247`、`required=455`、`pattern=72`、`enum=21`。 | `permission_epoch`、`scope_generation_ref`、`provider_idempotency_namespace_ref`、dependency-closure cursor/root、final-request-boundary generation；I 分支 inventory 字段重命名为 `producer_domain_inventory_epoch_ref`。 | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.16.schema.json:2499`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.16.schema.json:3258`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.16.schema.json:3269` | CANDIDATE-REPLACED（仅提案） |

### 1.2.17 增量及其分叉

构件修订号 1.2.17 相对 1.2.16 的实测增量为指针 `+45 / -0 / ~7`。其实测非空约束声明包括 `required=464`，相对 455 增加；`minLength=251`，相对 247 增加。新增或扩展的字段族包括 `owner_snapshot_ref`、`owner_snapshot_digest`、`owner_snapshot_attestation_ref`、`owner_snapshot_attestation_digest`、`owner_ledger_root`、`scope_generation_ref`、`anti_rollback_anchor_ref`、`owner_specific_high_waters` 和 `owner_specific_high_waters_digest`（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2557`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3290-3330`）。

**分叉 1 — I 分支 inventory 字段名**

1.2.17 的条件要求在 `$defs/ownerSnapshot/allOf[0]/then/properties/owner_specific_high_waters/required` 第三项中使用 `producer_domain_inventory_epoch_ref`（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2557`）。I 分支对象设置了 `additionalProperties: false`（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3290`），定义了 `producer_domain_inventory_epoch_ref`（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3316`），并且其自身 required 列表要求相同字段（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3327`）。因此，条件要求与 I 分支对象现在使用相同的字段名，先前记录的 artifact 层分叉已不再存在。该分叉依据 #1999（`7eba3c63e`）判定为 CLOSED，该修正已合并至 `main`，对应提交为 `21e71a403d`。测试夹具 `neg_i_snapshot_legacy_inventory_alias.json` 仍作为回归锚点：当前 Rust validator 仍会接受该 legacy alias，因为尚未实现嵌套字段名检查。artifact 层分叉已经关闭；实现侧缺口仍由 CRATES/BMCP lane 在本台账之外跟踪。对应的 1.2.16 条件要求同样使用 `producer_domain_inventory_epoch_ref`（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.16.schema.json:2499`）。

处置：**CLOSED（artifact 层）**。条件要求与 I 分支对象现在一致使用 `producer_domain_inventory_epoch_ref`。此前的 schema 结构不匹配已由 #1999（`7eba3c63e`）修正，并合并至 `main`，对应提交为 `21e71a403d`。测试夹具 `neg_i_snapshot_legacy_inventory_alias.json` 仍作为回归锚点，但当前 Rust validator 仍会接受该 legacy alias，因为尚未实现嵌套字段名检查。实现侧缺口由 CRATES/BMCP lane 负责，并在本台账之外跟踪。本次关闭仅适用于 artifact 层分叉，不代表 Rust validator 已符合该项要求。

**分叉 2 — 复制粘贴的顶层 description**

构件修订号 1.2.13、1.2.14、1.2.15、1.2.16 和 1.2.17 的顶层 `description` 前 120 个字符完全相同，均以 `Schema artifact revision 1.2.x. Corrects C Provider Outcome HANDOFF_REJECTED structural requirements ...` 开头。该重复文本无法描述这些构件之间实测的指针增量（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.13.schema.json:5`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.14.schema.json:5`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.15.schema.json:5`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.16.schema.json:5`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:5`）。

处置：**DIVERGENT（已登记，OPEN）**。保留 description 作为构件文本，但不将其作为版本间结构变化的证据。指针实测继续作为溯源依据。任何 description 修正均属于需要 Owner 裁定的单独 schema/文档变更。

**分叉 3 — applied-delivery-evidence description**

`bmcp.applied-delivery-evidence-1.0.0.schema.json` 的 description 特别引用 Unified 1.2.15 Gateway C Provider Outcome messages（`08-bmcp-protocol/schemas/bmcp.applied-delivery-evidence-1.0.0.schema.json:5`）。

处置：**DIVERGENT（已登记，OPEN）**。该 description 被视为针对 1.2.15 的文本引用，而不是证明 Unified 构件修订号 1.2.17 具有相同版本范围的证据。该 description 是否需要另行更新仍为 OPEN，属于需要 Owner 裁定的单独 schema 变更。

### 冲突登记表及处置

| 编号 | 冲突声明及溯源 | 以哪份为准及原因 | 另一份的处理方式 | 残余风险 / OPEN |
|---|---|---|---|---|
| C-a | `canonical current version: NOT DECLARED`（`08-bmcp-protocol/protocol-index.zh-CN.md:110`）与此前拟议的 1.2.17 候选基线（`08-bmcp-protocol/protocol-index.zh-CN.md:191-195`）。 | 明确的 NOT DECLARED 声明继续决定 canonical-current 状态。Owner 已批准 BMCP Unified 1.2.17 作为 Phase 1 协议基线，具体裁定记录于 `14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md`。 | 就 Phase 1 基线而言，候选基线提案已由 Owner 的正式决定取代；该决定不覆盖或替代 NOT DECLARED。 | Phase 1 ratification 问题已由 ADR 裁定。版本发布/公布规则及 1.2.17 validator 缺口仍为 OPEN。 |
| C-b | 构件修订号 1.2.17 与线上族版本 1.3.0（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2113-2115`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2278-2280`）。 | 两项声明分别对各自版本轴有效：`schema_artifact_revision` 标识 1.2.17；`schema_version` 标识 1.3.0。schema 中明确命名的属性和常量构成区分依据。 | 两个值互不覆盖。任何未限定的 `current 1.2.17` 表述均降级为有歧义的非权威引用。 | canonical-current 声明必须点名版本轴；目前没有提供此类声明（`08-bmcp-protocol/protocol-index.zh-CN.md:110`）。 |
| C-c | 条件要求与封闭的 I 分支对象均使用 `producer_domain_inventory_epoch_ref`（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2557`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3290`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3316`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3327`）。 | 条件要求、分支内属性定义和 required 列表在 `additionalProperties: false` 约束下标识相同的 I 分支字段词汇。此前的 artifact 层不匹配已由 #1999（`7eba3c63e`）修正，并合并至 `main`，对应提交为 `21e71a403d`。 | artifact 层分叉判定为 CLOSED。测试夹具 `neg_i_snapshot_legacy_inventory_alias.json` 仍作为回归锚点；当前 Rust validator 仍会接受该 legacy alias，因为尚未实现嵌套字段名检查。 | artifact 层修正已经完成。实现侧嵌套字段名验证仍存在缺口，由 CRATES/BMCP lane 负责，不由本台账判定为已关闭。 |
| C-d | Summary 和 A 节标题声明 93 与 5599（`08-bmcp-protocol/schema-nonempty-audit.zh-CN.md:22-25`；`08-bmcp-protocol/schema-nonempty-audit.zh-CN.md:53`），而实测各节数据行总计为 5613，A 节为 107 行。A 节含有 1.0.2 行；F 节声明 1.0.2 已在 A 节审计，不重复列出（`08-bmcp-protocol/schema-nonempty-audit.zh-CN.md:5629-5631`）。 | 实测各节数据行数决定当前审计中物理存在的行数：A=107，A 至 G 合计 5613。各节标题声明值之和仍为 5599，但属于另一项相互冲突的声明计数。A 节的 1.0.2 行决定这些行的实际位置；F 节不重复声明决定其所表达的不重复列出意图。 | 93 和 5599 保留为历史声明，但降级为不能代表当前实测各节数据行的聚合计数。F 节的不重复声明不会消除物理存在于 A 节的 1.0.2 行。 | 5613 实测行与 5599 声明值之间的 14 行差异，以及 A 节 107 实测行与 93 声明约束之间的差异，仍是计数协调证据。不静默删除或重算任何表格行。 |
| C-e | 审计包含 `88bf4875` 基线章节，并引用 `#500` 和 `f3ddeb76`；protocol index 将 `2f8c00d8` 标识为其审计基线（`08-bmcp-protocol/schema-nonempty-audit.zh-CN.md:53`；`08-bmcp-protocol/protocol-index.zh-CN.md:23`）。当前 lane 基线为 `d448fd6f657c70e6748870745848e81989e65983`。 | 本候选基线 lane 的身份以提供的当前 lane 基线 `d448fd6f657c70e6748870745848e81989e65983` 为准。没有证据证明任何较早的审计锚点与该基线相同。 | `88bf4875`、`#500`、`f3ddeb76` 和 `2f8c00d8` 保留为历史审计引用，不作为当前候选 lane 的审计锚点。 | 经验证的审计运行或明确映射到 `d448fd6f657c70e6748870745848e81989e65983` 的审计锚点仍为 OPEN。`88bf4875`、`#500`、`f3ddeb76` 和 `2f8c00d8` 之间的确切关系未提供。 |
| C-f | 共享契约提出 `OWNER-SNAPSHOT-CONTRACT-1.2.18`（`08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md:779`），候选 schema 构件则为 1.2.17（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2278-2280`）。 | schema 的 `schema_artifact_revision` 决定 schema 构件版本轴；phase 契约中明确命名的 `OWNER-SNAPSHOT-CONTRACT` 决定共享契约版本。两者的版本主体不同。 | 不将 `OWNER-SNAPSHOT-CONTRACT-1.2.18` 解释为替代 schema 修订号，也不将其视为 schema 1.2.17 已被替代的证据。该值仍可作为共享契约提案引用。 | 共享契约与候选 schema 具体字段要求之间的关系仍受该契约的 Owner 流程约束。契约声明 RecoveryJoin 1.0.2 标识保持不变，未来升级到 1.0.3 时必须同步迁移文件名和测试命名（`08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md:781-783`）。 |

### 仍缺少的转正输入（历史门槛记录）

以下输入系本条提案实测时记录为缺失。Phase 1 基线问题其后已由 `14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md` 裁定（BMCP Unified 1.2.17 = DECIDED）；版本发布/公布规则、独立的 `canonical current version` 决策及 1.2.17 validator 缺口仍为 OPEN。该清单继续作为历史门槛记录保留。

1. **H Owner 的版本发布与替代规则。** 用于确定如何提议将候选构件修订号作为替代版本的版本发布和生命周期规则仍为 OPEN（`08-bmcp-protocol/protocol-index.zh-CN.md:191-199`）。
2. **Architecture Owner 对 canonical-current 的独立裁定。** 需要单独的 Architecture Owner 输入，明确是否声明 canonical current version，以及该声明指向哪条版本轴，目前仍为 OPEN（`08-bmcp-protocol/protocol-index.zh-CN.md:110-117`；`08-bmcp-protocol/protocol-index.zh-CN.md:211`）。
3. **1.2.17 I 分支字段名分叉裁定。** 条件要求与 I 分支对象现在一致使用 `producer_domain_inventory_epoch_ref`；artifact 层冲突依据 #1999（`7eba3c63e`）判定为 CLOSED，该修正已合并至 `main`，对应提交为 `21e71a403d`（`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2557`；`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3290-3327`）。测试夹具 `neg_i_snapshot_legacy_inventory_alias.json` 仍作为回归锚点，但 Rust validator 仍会接受该 legacy alias，因为尚未实现嵌套字段名检查。实现侧关闭工作仍由 CRATES/BMCP lane 在本台账之外负责。

本台账不替代上述任何输入，也不记录任何 ratification gate 已完成（`08-bmcp-protocol/protocol-index.zh-CN.md:211`）。

### 非主张事项

本候选台账不主张：

- 生产一致性或生产运行时符合性；所记录证据涉及 schema 构件及其结构和非空约束实测数据（`08-bmcp-protocol/schema-nonempty-audit.zh-CN.md:22-26`）。
- 超出明确标识的 schema 和契约证据之外的 C、D、I 或 Storage 权威（`08-bmcp-protocol/protocol-index.zh-CN.md:189-211`）。
- D 已采纳任何 proof 或 proof profile；**OPEN — evidence not supplied**。
- Owner 接受候选基线的决定现已记录，并由 `14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md` 裁定。Phase 1 协议基线为 BMCP Unified 1.2.17（**DECIDED**）；`canonical current version` 仍为 `NOT DECLARED`。
- Unified schema 构件修订号 1.2.17 已通过完整安全审计；现有证据证明的是非空约束审计覆盖，而不是一般意义上的安全审计结果（`08-bmcp-protocol/schema-nonempty-audit.zh-CN.md:22-26`）。
- 已声明 `canonical current version`；现有声明仍为 `NOT DECLARED`（`08-bmcp-protocol/protocol-index.zh-CN.md:110`）。

## 实现映射

本节将协议清单及验证控制映射到已核验的 Crate 和仓库入口。

| 规格关注点 | Crate | 入口 | 状态 |
|---|---|---|---|
| Unified Schema 版本 1.2.0–1.2.17 及信封验证 | bmcp-protocol | crates/bmcp-protocol/src/unified_1_2_17.rs: validate_unified_1_2_17_envelope | PARTIAL |
| 协议消息类型及信封字段定义 | bmcp-protocol | crates/bmcp-protocol/src/lib.rs: message_type | IMPLEMENTED |
| 1.2.17 候选版本验证报告 | bmcp-protocol | crates/bmcp-protocol/src/unified_1_2_17.rs: Unified1217ValidationReport | IMPLEMENTED |
| 索引一致性门禁及 Schema 清单 | UNMAPPED | 08-bmcp-protocol/scripts/check_protocol_index.py: check_protocol_index.py | IMPLEMENTED |
| 索引一致性回归测试 | UNMAPPED | 08-bmcp-protocol/tests/test_protocol_index_consistency.py: test_protocol_index_consistency.py | IMPLEMENTED |
| 服务端请求处理 | bmcp-server | crates/bmcp-server/src/lib.rs: handle_request_body | PARTIAL |

## 偏差

本节记录有证据支持的差异，不依据清单证据推断语义符合性。

| 规格陈述 | 观测实现 | 偏差类别（NONE / PARTIAL / DIVERGENT） | 依据 |
|---|---|---|---|
| 索引仅清点消息类型和 Schema 制品，不认证语义正确性。 | bmcp-protocol 暴露了协议信封字段和消息类型标识符。 | NONE | crates/bmcp-protocol/src/lib.rs: message_type |
| Unified 1.2.17 已裁定为 Phase 1 协议基线；canonical current version 仍为 NOT DECLARED；1.2.17 I-branch 和版本发布实现义务继续由实现侧跟踪。 | 存在专用的 1.2.17 信封验证器和验证报告。 | NONE | crates/bmcp-protocol/src/unified_1_2_17.rs: validate_unified_1_2_17_envelope_report |
| Unified Schema 的 canonical current 仍为 NOT DECLARED。 | 实现证据能够证明验证能力，但不能证明 canonical-current 权限决策。 | NONE | crates/bmcp-protocol/src/unified_1_2_17.rs: Unified1217ValidatedMessage |
| CSubmitOutcome 符合性边界需要独立验证。 | 所提供的证据未能确认存在对应的实现符号。 | PARTIAL | NOT VERIFIED |
| RecoveryJoin 1.0.2 符合性边界需要独立验证。 | 所提供的证据未能确认存在对应的实现符号。 | PARTIAL | NOT VERIFIED |
| 索引一致性通过专用检查器和回归测试进行验证。 | 检查器和测试制品确实存在，但尚未证实其已集成到 CI 执行流程。 | PARTIAL | NOT VERIFIED |

## 未实现项

本节列出尚未解决的实现或验证缺口及其阻塞里程碑。

| 项 | 未实现原因 | 缺口 Owner | 阻塞里程碑 |
|---|---|---|---|
| 正式声明 canonical current | 独立的 canonical-current 决策与版本发布/公开规则仍待定；该决策与已裁定（DECIDED）的 Phase 1 基线（`BMCP-1.2.17-BASELINE-STATUS-01`）相互独立。 | H Owner | MO-4 |
| CSubmitOutcome 语义符合性验证 | 所提供的 Crate 证据未能证明所需的符合性实现已经存在。 | CRATES/A | MO-4 |
| RecoveryJoin 1.0.2 语义符合性验证 | 所提供的 Crate 证据未能证明所需的符合性实现已经存在。 | CRATES/A | MO-4 |
| 索引一致性门禁的 CI 强制执行 | 检查器和测试存在，并不能证明已经集成到 CI。 | ARCH_DOC | MO-5 |

## 责任 Owner

本节依据已记录的 Owner Ruling 分配责任。

| 领域 | 责任 Owner | 归属证据 |
|---|---|---|
| BMCP 协议版本管理与发布批准 | H Owner | Owner Ruling 2026-12-01 |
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

- [`bmcp-umbrella-1873-convergence-and-ratification-ledger.md`](bmcp-umbrella-1873-convergence-and-ratification-ledger.md)（英文对应：[`bmcp-umbrella-1873-convergence-and-ratification-ledger.en.md`](bmcp-umbrella-1873-convergence-and-ratification-ledger.en.md)）：汇总 4 个子单（`#348`、`#874`、`#1203`、`#1849`）、双版本轴溯源（`BMCP-1.2.17-BASELINE-STATUS-01`）、22 类消息符合性缺口摘要及 `H_OWNER` + `ARCHITECTURE_OWNER` 双签退出清单，且不将 `1.2.17` 越权晋升为 `canonical-current` 或归档旧版本。

### 7 个双盲区消息类型的 Sidecar Schema 归属与 `PG7-03` 映射（`#4464`）

- **7 个 Tier-B 盲区类型位于 Sidecar Schema：** 上述 7 个 Tier-B `message_type`（`I_JF10_TERMINAL_DECISION_OBSERVED`、`OWNER_ADMISSION_ENTRY`、`OWNER_ADMISSION_SNAPSHOT_ATTESTATION`、`OWNER_GATE_RELEASE_ATTESTATION`、`STORAGE_JF10_PARTICIPANT_RESOLVED`、`Storage.PreparedParticipantReceipt`、`Storage.StorageResolutionProof`）仅定义在三份旁侧 Schema（`schemas/bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json`、`schemas/bmcp.recovery-cutoff-1.0.5.schema.json`、`schemas/bmcp.storage-prepared-participant-proof-1.0.0.schema.json`）中，而非统一信封 `schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` 内；在 `CANDIDATE -> DECIDED` 晋级前仍须补齐独立语义校验器与一致性测试向量。
- **`PG7-03` 跨族等价互链：** 依据 `pg7-03-recovery-cutoff-105-unified-1217-equivalence-contract.md`（区别于 `version-release-policy.yaml` 的封闭制品状态枚举 `{CANDIDATE, DECIDED, SUPERSEDED, ARCHIVED}`），`1.0.5` 不可变保留并在跨族映射中归类为 `SUPERSEDED_BY_UNIFIED`，指向 `1.2.17` 统一 Phase 1 基线（`BMCP-1.2.17-BASELINE-STATUS-01`）。
