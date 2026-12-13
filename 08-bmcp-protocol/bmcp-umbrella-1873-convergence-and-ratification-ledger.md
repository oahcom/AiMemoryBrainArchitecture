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

# BMCP 总单 `#1873`（`U-08-BMCP`）基线收敛与核准退出台账

- **总单 / 工作项**：`#1873` / `AID-2027-1243`；**基线**：`release/2026-12-13`（`32d2f0ca9365a3abc4030162829d4c4bade65dab`）
- **硬性边界**：遵循 `#1873` 与 `scripts/ci/pure_arch_policy.py`，**严禁**将 `1.2.17` 越权晋升为 `canonical-current` 或归档历史版本；仅消除 `protocol-index.md` 冲突措辞并沉淀 Owner 双签退出门禁。

## 1. 四项归并子单状态（`U-08-BMCP`）

| 子单 | 主题 | 纯架构落点（`release/2026-12-13`） | 剩余阻塞 |
| --- | --- | --- | --- |
| `#348` | `REQ-08` 多 Agent/模型互操作 | `mcp-transport-and-memory-read-contract.{md,en.md}`、`mcp-streamable-http-security-and-memory-read-isolation-contract.md` | 外部实现仓生产互操作待验证 |
| `#874` | `M05-E` MCP 会话与解析错误 | `bmcp-operation-registry-and-error-crosswalk-contract.md`、`idempotency-key-profile-conflict-and-pending-reconciliation-contract.md` | 运行态解析回归属外部实现仓 |
| `#1203` | `main` 规范性 BMCP（H）源集 | `protocol-index.md`（`BMCP-1.2.17-BASELINE-STATUS-01`）、`version-release-policy.yaml`、`version-lifecycle-state-machine.md` | `canonical-current` 仍为 `NOT_DECLARED` |
| `#1849` | MA 工程记忆契约（`AID-2026-511`） | `engineering-memory-data-contract.{md,en.md}`、`engineering-memory-provenance-profile-and-canonical-vectors-contract.md` | 规范就位，待随 H 总单验收 |

## 2. 权威状态元组与双版本轴（`BMCP-1.2.17-BASELINE-STATUS-01`）

| 维度 | 权威状态 | 唯一权威源 | 禁止语义 |
| --- | --- | --- | --- |
| **Schema 制品修订号** | `schema_artifact_revision = 1.2.17`（Phase 1 `DECIDED`） | `schemas/bmcp.coc-jf10-unified-1.2.17.schema.json` + `OWNER-RULING-2026-12-02-V3-APPROVED.md` | 不等同于 `canonical-current` |
| **信封线缆版本** | `schema_version = 1.3.0`（自 `1.2.9` 不变） | Unified Schema 公共信封 | 不与发布生命周期混用 |
| **Canonical-Current** | **`NOT_DECLARED`** | `version-release-policy.yaml` 与 `version-lifecycle-state-machine.md` | 禁止由 `protocol-index.md` 或局部 PR 覆盖 |

本 PR 同步修复 `protocol-index.md` 未实现表第 1 行残留冲突措辞，与 `docs/en/08-bmcp-protocol/protocol-index.md` 及 `BMCP-1.2.17-BASELINE-STATUS-01` 对齐。

## 3. 22 类 `message_type` 缺口与 `#1873` 退出清单

`check_protocol_index.py` 实测：`schema_files=32`，`unique_message_types=22`，`missing=0`，`extra=0`。
- **已覆盖（3 类）**：`APPLIED_DELIVERY_EVIDENCE_RECORDED`、`C_PROVIDER_OUTCOME_RECORDED`、`RECOVERY_JOIN_PROOF`（严禁降级）。
- **未覆盖（19 类）**：A 层 12 类（有测试无专用校验器）+ B 层 7 类（校验器与测试双空白），须在外部实现仓补齐权威校验器与 Fail-Closed 向量（见 `protocol-index.md` `#3145`）。

### 关闭 `#1873` 前置门禁（满足前保持 OPEN）
1. **双签核准**：`H_OWNER` 与 `ARCHITECTURE_OWNER` 在 `version-release-policy.yaml` 记录独立签字、日期、证据指针及显式版本轴。
2. **等价与退场**：完成 `1.2.0..1.2.17` 等价性矩阵与授权替代/归档裁决（严禁未授权归档）。
3. **生产实证**：外部实现仓交付 19 类权威校验器、CSubmitOutcome / RecoveryJoin 1.0.2 语义验证及生产互操作实证。
