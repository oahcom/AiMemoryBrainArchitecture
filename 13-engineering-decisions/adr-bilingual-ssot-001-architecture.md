---
document_metadata:
  steward: "Architecture Governance"
  domain: "architecture"
  role: "decision-record"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: null
    usage_status: "Active"
    modification_status: "Modified"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Informative"
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
    mirrors: []
---

# ADR-SSOT-001：消除三副本规范漂移的单真源（SSOT）双语文档架构方案

- **关联单据：** `#3113`（关联 `#1865`；与 `#3105` 去重边界见下）
- **English counterpart:** [adr-bilingual-ssot-001-architecture.en.md](adr-bilingual-ssot-001-architecture.en.md)
- **裁决状态：** **候选草案（Candidate / Draft）— 待 Chief Owner A 与 Architecture Governance 联合签批**
- **去重边界：** `#3105` 聚焦 `CF-001`/`CF-002`/`CF-003`/`CF-004`/`CF-015`（规范路径地图与 PR `#89` 更正清单）；本 ADR 专打**三副本架构本身的结构性根因**，收敛根目录 `01-10` 与 `docs/{en,zh-CN}` 的冗余双写（`0 crates/**`、`0 scripts/ci/**`）。

## 1. 实测根因与四类结构性不对称

在审计基线（`origin/release/2026-12-09`）上，`01-system-architecture` 至 `10-storage-consistency` 同时维护三棵重叠的手工目录树（根 `01-10` 共 157 篇 `.md`、`docs/en/01-10` 共 100 篇、`docs/zh-CN/01-10` 共 100 篇），混用三种冲突的双语模式：

1. **三副本冗余双写：** 根英文 `.md` + `docs/en/**` 手工英文副本 + `docs/zh-CN/**` 中文镜像。每次单条款架构修订都须手改 3 棵树中的 3 份文件，放大跨 PR 文件撞车（如 `#3050`/`#3075`、`#3047`/`#3069`、`#3060`/`#3088`）与 `GOV-DOC-002` `approved_version` / `body_hash` 漂移。
2. **拆分页副本与根文件双写（`03-memory-brain`）：** 根目录维护单体规范，而 `docs/{en,zh-CN}/03-memory-brain/` 将 `forget-fence-operation-and-publication-gate` 拆分为 `part1..4.md` 与索引页，导致来源指针与审批溯源反复失步。
3. **根兄弟文件与镜像树混用（`04-memory-compiler`、`08-bmcp-protocol`）：** 根目录混用 `.zh-CN.md`/`.en.md` 兄弟文件与 `docs/{en,zh-CN}` 镜像（如 `04-memory-compiler` 根 45 篇 vs `docs/en` 13 篇；`08-bmcp-protocol` 根 18 篇 vs `docs/en` 7 篇）。
4. **无根源镜像层（`12-testing-and-acceptance`）：** `12-testing-and-acceptance/` 仅存在于 `docs/{en,zh-CN}` 且根目录下为 0 篇，破坏统一的来源指针解析不变量。

## 2. 目标单真源（SSOT）架构

1. **唯一规范真源树：** 根目录 `00-governance/` 至 `14-ai-development/` 为**唯一规范真源**；废弃 `docs/en/**` 手工英文复制副本，禁止对其执行独立规范修改。
2. **唯一受控双语配对：** 每份受治理规范文档**至多保留一份**受控对应语言文件（模块目录树用 `docs/zh-CN/<layer>/<file>.md`，或受治理兄弟目录用同目录 `<file>.zh-CN.md`/`.en.md`——同一文档严禁两套并存）。
3. **四类结构性不对称消解规则：**
   - **`docs/en/**` 退场：** 签批后将 `docs/en/**` 从手工副本转为机器生成的只读发布视图（零手工编辑）或指向根真源的退役跳转存根。
   - **`03-memory-brain` 拆分页（`part1..4`）：** 将拆分页严格定性为 `Informative / Non-Canonical` 阅读视图，或在根文档模块化至 1,000 行以内后退场；严禁在拆分页上声明独立 `Approved` 权威。
   - **`04`/`08` 兄弟与镜像统一：** 每份文档仅声明唯一 `bilingual_counterpart` 路径，禁止同时维护同目录译文与 `docs/zh-CN/**` 副本。
   - **`12-testing-and-acceptance` 真源锚定：** 建立 `12-testing-and-acceptance/` 规范根目录（或在 `MODULE_DOC_MAP` 显式绑定真源映射），使全层遵守同一真源-镜像不变量。

## 3. 单写者与防漂移门禁契约

签批并分阶段迁移后，所有架构 PR 必须遵守 4 条 fail-closed 不变量：

1. **单写者规范修改：** 单条款规范变更仅修改唯一规范根文件及其唯一声明的译文（每条款最多 2 个文件，彻底消除第 3 份 `docs/en/**` 冗余副本）。
2. **审批哈希唯一绑定真源：** `document_metadata.lifecycle.approval.approved_version` 与 `body_hash` 仅绑定规范真源；译文镜像仅记录 `source_revision` 指针，不独立主张 `Approved` 权威。
3. **消除双轨撞车：** CI 拒绝任何为既有根文档新增手工 `docs/en/**` 副本，或为同一规范路径同时创建同目录译文与 `docs/zh-CN/**` 副本的 PR。
4. **分阶段零破坏迁移：**
   - **Phase A（签批——本 ADR）：** 经 Owner A 与 Architecture Governance 签批冻结 SSOT 规则，不删除任何既有文件。
   - **Phase B（冻结新增三副本）：** 通过独立 CI PR 在 `GOV-DOC-001` / `check_bilingual_docs.py` 棘轮拦截新增三副本。
   - **Phase C（按模块收敛）：** 按模块逐 PR 迁移（`03`、`04`、`08`、`12` 及后续层级），确保 `check_source_revision_pointers.py` 零断链。
   - **Phase D（退役存量 `docs/en/**` 副本）：** 将存量手工 `docs/en/**` 副本替换为只读生成视图或跳转存根，使跨 PR 冲突面降低 >= 33%。

## 4. 非声明边界

- 本 ADR **不删除** `docs/en/**` 既有文件，亦**不修改**任何 CI 脚本或代码（`0 scripts/ci/**`、`0 crates/**`）；物理迁移仅在 Owner A 签批后按 Phase B–D 推进。
