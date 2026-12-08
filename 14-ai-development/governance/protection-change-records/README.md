# 分支保护变更只增台账（Protection Change Records）

本目录落实 Issue #1946（Work Item `AID-2026-552`）的治理记录层契约：为 `oahcom/AiMemoryBrainArchitecture` 的 GitHub 分支保护配置变更建立**只增（append-only）、可机检、诚实归因**的台账规范与历史基线。

## 1. 设计意图与范围边界

- **为什么需要只增台账**：个人账号下 `GET /orgs/oahcom/audit-log` 返回 `404`，历史上 `strict` 状态漂移（`true -> false -> true`）以及必选检查项数量由 `16 -> 19 -> 22 -> 23` 的多次变更均未留下事前记录，仅靠事后 PR（`#1795`、`#1863`、`#1916`）被动同步指纹基线。
- **诚实归因原则**：
  - 凡新发起并被接受的分支保护基线更新，**必须**标记 `attribution_status: attributable`，并填写有效的 `actor` 与 `work_item_id`（`^AID-\d{4}-\d+$`）。
  - 仅允许对历史既成漂移（`PCR-2026-001` 至 `PCR-2026-004`）标记 `attribution_status: unattributable`，且**严禁**伪造 `actor`（必须为 `null`），同时必须在 `rationale` 与 `evidence_refs` 中说明不可归因的客观依据。
- **与 `scripts/ci/**` 门禁接线的切片边界**：
  - 本交付严格遵循纯治理与零冲突域边界（不改动 `crates/**` 与 `scripts/ci/**`），完成 `schema.json`、4 条历史漂移记录（`PCR-2026-001`..`PCR-2026-004`）以及独立 fail-closed 校验器 `scripts/governance/check_protection_change_records.py` 和单元测试 `tests/test_check_protection_change_records.py`。
  - `scripts/ci/check_protection_fingerprint.py` 在 REST/GraphQL 路径上对“任何变更（含收紧）均失败”及强制校验本台账的 CI 接线，留作后续独立的 `scripts/ci/**` 切片完成。

## 2. 目录结构与本地校验

- `schema.json`：只增记录的 JSON Schema（Draft 2020-12，`additionalProperties: false`）。
- `records/PCR-YYYY-NNN.yaml`：按单调递增编号归档的只增变更记录。
- 校验命令：`python3 scripts/governance/check_protection_change_records.py`
- 单元测试：`python3 -m unittest -v tests/test_check_protection_change_records.py`
