---
document_metadata:
  domain: protocol
  role: reference
  steward: "NOT_ASSERTED — no Owner act or delegated authorization"
  lifecycle:
    approval:
      decision_status: Under-Review
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
---

# BMCP 协议总单 `#1873`（`U-08-BMCP`）基线收敛与核准退出台账

- **关联总单**：`#1873`（`[protocol-baseline][P0] Umbrella: BMCP Protocol Canonical Baseline & Conformance`）
- **工作项 ID**：`AID-2027-1243`
- **基线分支 / 提交**：`release/2026-12-13`（`32d2f0ca9365a3abc4030162829d4c4bade65dab`）
- **核心不变量约束**：本台账严格遵循 `#1873` 处置边界与 `scripts/ci/pure_arch_policy.py`：**严禁**仅凭 Schema 文件存在、参考测试通过或历史文案将 `1.2.17` 越权晋升为 `canonical-current`，亦**严禁**归档历史协议版本；仅在纯架构文档层消除 `protocol-index.md` 残留状态冲突并沉淀可核验的 Owner 双签退出门禁。

## 1. 四项归并子单实证状态矩阵（`U-08-BMCP`）

| 子单 | 原主题 | 纯架构规范落点（`release/2026-12-13`） | 剩余阻塞项 |
| --- | --- | --- | --- |
| `#348` | `REQ-08` 多 Agent / 多模型互操作与可迁移性 | `08-bmcp-protocol/mcp-transport-and-memory-read-contract.md` / `.en.md`、`mcp-streamable-http-security-and-memory-read-isolation-contract.md` | 外部实现仓生产互操作验证未完成 |
| `#874` | `M05-E` 标准 MCP 会话互操作与 JSON-RPC 解析错误边界 | `08-bmcp-protocol/bmcp-operation-registry-and-error-crosswalk-contract.md`、`idempotency-key-profile-conflict-and-pending-reconciliation-contract.md` | 运行态解析错误回归属外部实现仓 |
| `#1203` | 建立当前 `main` 规范性 BMCP（H）源规范集 | `08-bmcp-protocol/protocol-index.md`（`BMCP-1.2.17-BASELINE-STATUS-01`）、`version-release-policy.yaml`、`version-lifecycle-state-machine.md` | `canonical-current` 仍为 `NOT_DECLARED`，待双签 |
| `#1849` | 增补 MA 工程记忆协议契约（`AID-2026-511`） | `08-bmcp-protocol/engineering-memory-data-contract.md` / `.en.md`、`engineering-memory-provenance-profile-and-canonical-vectors-contract.md` | 规范契约已就位，待随 H 总单统一验收 |

## 2. 权威状态元组与双版本轴消除歧义（对齐 `BMCP-1.2.17-BASELINE-STATUS-01`）

| 维度 | 实测权威状态 | 唯一权威源 | 禁止越界语义 |
| --- | --- | --- | --- |
| **Schema 制品修订号** | `schema_artifact_revision = 1.2.17`（Phase 1 基线 `DECIDED`） | `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` + `OWNER-RULING-2026-12-02-V3-APPROVED.md` | 不得等同于 `canonical-current` 声明 |
| **信封线缆语法版本** | `schema_version = 1.3.0`（自 `1.2.9` 起保持不变） | Unified Schema 公共信封约束 | 不得与协议发布生命周期版本混用 |
| **Canonical-Current 声明** | **`NOT_DECLARED`** | 唯一归属 `08-bmcp-protocol/version-release-policy.yaml` 与 `version-lifecycle-state-machine.md` | 禁止通过 `protocol-index.md` 或局部 PR 隐式覆盖 |

本 PR 同步修复了 `08-bmcp-protocol/protocol-index.md` 未实现清单表第 1 行残留的 `"Formal 1.2.17 canonical-current declaration | Candidate ratification remains pending..."` 冲突措辞，与 `docs/en/08-bmcp-protocol/protocol-index.md` 及 `BMCP-1.2.17-BASELINE-STATUS-01` 保持严格一致。

## 3. 22 类 `message_type` 符合性缺口汇总与 Owner 双签退出清单

基于 `python3 08-bmcp-protocol/scripts/check_protocol_index.py` 实测（`schema_files=32`，`unique_message_types=22`，`missing=0`，`extra=0`）：
- **已覆盖（3 类）**：`APPLIED_DELIVERY_EVIDENCE_RECORDED`、`C_PROVIDER_OUTCOME_RECORDED`、`RECOVERY_JOIN_PROOF`（维持回归基线，严禁静默降级）。
- **A 层（12 类 — 缺专用语义校验器、有参考测试）** 与 **B 层（7 类 — 校验器与测试双空白）**：共计 **19 类** 需在外部实现仓补齐权威语义校验器与 Fail-Closed 负向向量（详见 `protocol-index.md` `#3145` 验收矩阵）。

### `#1873` 关闭前置门禁（全部满足前保持 `#1873` OPEN）
1. **双签核准**：`H_OWNER` 与 `ARCHITECTURE_OWNER` 在 `version-release-policy.yaml` 记录独立签字身份、日期与证据指针，显式声明版本轴。
2. **跨版本等价与退场**：完成 `1.2.0..1.2.17` 字段/语义等价性矩阵与授权替代/归档裁决（严禁未授权静默归档）。
3. **生产符合性实证**：外部实现仓交付 19 类未覆盖消息类型的权威校验器、CSubmitOutcome / RecoveryJoin 1.0.2 语义验证及生产互操作实证。
