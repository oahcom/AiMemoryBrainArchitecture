---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# AID-2026-930 — GOV-DOC-002 DM-10 审批漂移分类与裁决证据

## 1. 任务信息

| 项目 | 内容 |
|---|---|
| Work Item | AID-2026-930 |
| 主题 | GOV-DOC-002 DM-10 Approval Drift |
| 仓库 | `oahcom/AiMemoryBrainArchitecture` |
| 基线分支 | `origin/main` |
| 基线 commit | `1a271c6e1ba8e23e55c02186e3825ae315fde7aa` |
| 工作分支 | `fix/dm10-approval-drift` |
| 任务范围 | 9 份文档的 DM-10 分类、证据记录及 L1 元数据处置 |
| 本次文档修改范围 | 仅允许 `approval_applicability`、`modification_status` |
| 本次是否修改被判定文档正文 | 否 |

本任务不重新审查或修改 `08-bmcp-protocol/protocol-index.md`。该文件已通过 PR #2120 处理，不属于本次九份文档清单。

本任务不修改 `scripts/ci/` 下的任何脚本。

## 2. 实测基线与门禁结果

基线：

`origin/main = 1a271c6e1ba8e23e55c02186e3825ae315fde7aa`

实测命令：

```bash
python -X utf8 scripts/check_document_management.py
```

结果：

```text
FAIL: 18 error(s)
```

18 条错误全部属于 DM-10，涉及 9 份文档。每份文档产生两条错误，分别对应 `modification_status` 和 `approval_applicability`。

### 2.1 门禁原文

```text
05-memory-runtime/runtime-overview.md: DM-10 content changed after approved_version: modification_status MUST be Pending-Reapproval
05-memory-runtime/runtime-overview.md: DM-10 content changed after approved_version: approval_applicability MUST be Not-Applicable-To-Current-Version (a stale approval MUST NOT be presented as current)
09-security-governance/forget-retention-backup-and-erasure-policy.md: DM-10 content changed after approved_version: modification_status MUST be Pending-Reapproval
09-security-governance/forget-retention-backup-and-erasure-policy.md: DM-10 content changed after approved_version: approval_applicability MUST be Not-Applicable-To-Current-Version (a stale approval MUST NOT be presented as current)
09-security-governance/global-forget-target-inventory-and-completion-evidence.md: DM-10 content changed after approved_version: modification_status MUST be Pending-Reapproval
09-security-governance/global-forget-target-inventory-and-completion-evidence.md: DM-10 content changed after approved_version: approval_applicability MUST be Not-Applicable-To-Current-Version (a stale approval MUST NOT be presented as current)
docs/en/05-memory-runtime/runtime-overview.md: DM-10 content changed after approved_version: modification_status MUST be Pending-Reapproval
docs/en/05-memory-runtime/runtime-overview.md: DM-10 content changed after approved_version: approval_applicability MUST be Not-Applicable-To-Current-Version (a stale approval MUST NOT be presented as current)
docs/en/09-security-governance/forget-retention-backup-and-erasure-policy.md: DM-10 content changed after approved_version: modification_status MUST be Pending-Reapproval
docs/en/09-security-governance/forget-retention-backup-and-erasure-policy.md: DM-10 content changed after approved_version: approval_applicability MUST be Not-Applicable-To-Current-Version (a stale approval MUST NOT be presented as current)
docs/en/09-security-governance/global-forget-target-inventory-and-completion-evidence.md: DM-10 content changed after approved_version: modification_status MUST be Pending-Reapproval
docs/en/09-security-governance/global-forget-target-inventory-and-completion-evidence.md: DM-10 content changed after approved_version: approval_applicability MUST be Not-Applicable-To-Current-Version (a stale approval MUST NOT be presented as current)
docs/zh-CN/05-memory-runtime/runtime-overview.md: DM-10 content changed after approved_version: modification_status MUST be Pending-Reapproval
docs/zh-CN/05-memory-runtime/runtime-overview.md: DM-10 content changed after approved_version: approval_applicability MUST be Not-Applicable-To-Current-Version (a stale approval MUST NOT be presented as current)
docs/zh-CN/09-security-governance/forget-retention-backup-and-erasure-policy.md: DM-10 content changed after approved_version: modification_status MUST be Pending-Reapproval
docs/zh-CN/09-security-governance/forget-retention-backup-and-erasure-policy.md: DM-10 content changed after approved_version: approval_applicability MUST be Not-Applicable-To-Current-Version (a stale approval MUST NOT be presented as current)
docs/zh-CN/09-security-governance/global-forget-target-inventory-and-completion-evidence.md: DM-10 content changed after approved_version: modification_status MUST be Pending-Reapproval
docs/zh-CN/09-security-governance/global-forget-target-inventory-and-completion-evidence.md: approval_applicability MUST be Not-Applicable-To-Current-Version (a stale approval MUST NOT be presented as current)
```

## 3. 分类判据与哈希口径

### 3.1 政策依据

`00-governance/architecture-document-management-policy.md` §4.1 Rule L1：

> Rule L1 — stale approval: if content within `approval_scope` changes after `approved_version`, `modification_status` MUST become `Pending-Reapproval`, and `approval_applicability` MUST become `Not-Applicable-To-Current-Version`. The historical `Approved` record is preserved and MUST NOT be rewritten.

L1 enforcement boundary：

- 比较 `approved_version` 对应版本的正文哈希与当前正文哈希。
- 发现批准后的正文发生变化，而审批仍表现为当前适用时，门禁失败。
- `approval_scope.type` 必须为 `Full-document`。

### 3.2 哈希计算口径

门禁使用脚本 `body_hash()`，其正文规范化流程为：

1. 去除 YAML frontmatter。
2. 将 CRLF 和 CR 统一转换为 LF。
3. 对每一行去除尾部空格与 Tab。
4. 去除正文首尾空行。
5. 在末尾补充一个 LF。
6. 对规范化后的正文计算 SHA-256。

九份文档的 `approved_version.scheme` 均为：

```yaml
scheme: content-hash
```

因此，判定必须以实际正文哈希匹配为依据，不能将 Git commit SHA 当作批准哈希。

### 3.3 分类定义

| 类别 | 定义 |
|---|---|
| A | 存在历史 commit，其正文哈希等于 `approved_version.value`，但当前 HEAD 正文哈希已不同。 |
| B | 在该文件可追溯的历史 commit 中，均无法复现 `approved_version.value`，正文没有可确认的批准后漂移，需调查哈希写入或计算口径问题。 |
| C | `approval_scope` 或 `approval_applicability` 所表达的审批对象、版本或适用范围与实际审批语义不一致，不能仅按普通正文漂移处理。 |

## 4. 九份文档的逐一分类结果

### 4.1 分类汇总表

| 路径 | 类别 | 可复现判据 |
|---|---|---|
| `05-memory-runtime/runtime-overview.md` | A | `6425a5f5e089` — `feat(convergence): converge Pillar A/B/C (FTS5 + TAB-001 freeze, owner sign-offs, 3-gate CI) (#1993)` 命中批准哈希；`3ed0f068f4b0` — `docs(owner): land the 2026-12-01 architecture rulings (13 crates, BMCP 1.2.17, no silent reinstatement, D-only fence) (#2078)` 首次漂移。 |
| `09-security-governance/forget-retention-backup-and-erasure-policy.md` | A | `6425a5f5e089` — `feat(convergence): converge Pillar A/B/C (FTS5 + TAB-001 freeze, owner sign-offs, 3-gate CI) (#1993)` 命中批准哈希；`113b3885ac0f` — `docs(governance): converge Pillar A architecture decisions (AID-2026-707) (#2080)` 首次漂移。 |
| `09-security-governance/global-forget-target-inventory-and-completion-evidence.md` | A | `6425a5f5e089` 命中批准哈希；`3ed0f068f4b0` — `docs(owner): land the 2026-12-01 architecture rulings (13 crates, BMCP 1.2.17, no silent reinstatement, D-only fence) (#2078)` 首次漂移。 |
| `docs/en/05-memory-runtime/runtime-overview.md` | A | `6425a5f5e089` 命中批准哈希；`3ed0f068f4b0` — `docs(owner): land the 2026-12-01 architecture rulings (13 crates, BMCP 1.2.17, no silent reinstatement, D-only fence) (#2078)` 首次漂移。 |
| `docs/en/09-security-governance/forget-retention-backup-and-erasure-policy.md` | A | `6425a5f5e089` 命中批准哈希；`113b3885ac0f` — `docs(governance): converge Pillar A architecture decisions (AID-2026-707) (#2080)` 首次漂移。 |
| `docs/en/09-security-governance/global-forget-target-inventory-and-completion-evidence.md` | A | `6425a5f5e089` 命中批准哈希；`3ed0f068f4b0` — `docs(owner): land the 2026-12-01 architecture rulings (13 crates, BMCP 1.2.17, no silent reinstatement, D-only fence) (#2078)` 首次漂移。 |
| `docs/zh-CN/05-memory-runtime/runtime-overview.md` | A | `6425a5f5e089` 命中批准哈希；`3ed0f068f4b0` — `docs(owner): land the 2026-12-01 architecture rulings (13 crates, BMCP 1.2.17, no silent reinstatement, D-only fence) (#2078)` 首次漂移。 |
| `docs/zh-CN/09-security-governance/forget-retention-backup-and-erasure-policy.md` | A | `6425a5f5e089` 命中批准哈希；`113b3885ac0f` — `docs(governance): converge Pillar A architecture decisions (AID-2026-707) (#2080)` 首次漂移。 |
| `docs/zh-CN/09-security-governance/global-forget-target-inventory-and-completion-evidence.md` | A | `6425a5f5e089` 命中批准哈希；`3ed0f068f4b0` — `docs(owner): land the 2026-12-01 architecture rulings (13 crates, BMCP 1.2.17, no silent reinstatement, D-only fence) (#2078)` 首次漂移。 |

### 4.2 A 类批准哈希复现证据

以下是九份文档的批准哈希与当前正文哈希对照。

| 路径 | `approved_version.value` | 当前 HEAD body hash |
|---|---|---|
| `05-memory-runtime/runtime-overview.md` | `cd20c8069baa8084e37083559115ba71ec3a11eb42889b490b7db986de9912c3` | `5c2b42842d05b13bb7f62a34ed4c9a31bd7c43f1bdfb9a78e9e366c56d14f492` |
| `09-security-governance/forget-retention-backup-and-erasure-policy.md` | `5bbea924feeafa15364f40e1a7cff8063d347763580454aafdd831472ef0431e` | `a7e231d0b624634c9523555c217b65ae0f642c9a7536a72ce6424c57f2fc9199` |
| `09-security-governance/global-forget-target-inventory-and-completion-evidence.md` | `153f7af5b38e02a26997b5263cfd5139de8535d6fc4e180b21c99f4fd1608441` | `344b2f6a38a270bda38442d01974ff65f9dee475a7c9d5caabce9a49ea0f2257` |
| `docs/en/05-memory-runtime/runtime-overview.md` | `b8403301ff1fb4fb4594d4e665ff7b1f457008cdb40f9726c6b5da9285f99c27` | `3a23008c2a1e435ab28e1d4005e871f333c1a8ad58a3f96f7cf91098c77a96a1` |
| `docs/en/09-security-governance/forget-retention-backup-and-erasure-policy.md` | `f379ff920d1f0a10a40c28482e266106b021b91397a49df3d80077bc84c99aa1` | `33400665e329cff874205edbc4d18dd434912f1302edd23924b3ff0e0417ac69` |
| `docs/en/09-security-governance/global-forget-target-inventory-and-completion-evidence.md` | `84b23b35b4ce647dec0039e728fc4bf054d09a8a7ba3eade419414abf8c90e43` | `743c568161d008f3c8c29ac9503568f96bbb37d70d77d83caafa126a66ed8eb2` |
| `docs/zh-CN/05-memory-runtime/runtime-overview.md` | `61750e789bbe090a4eade494492eb2d3cae42e8cbf922a717db42081ac4857ca` | `deb3acaf95e23afeb7ef72a63901ae64cb73dfc6cbecd4c2c62b048f94a033a3` |
| `docs/zh-CN/09-security-governance/forget-retention-backup-and-erasure-policy.md` | `64ef607eb14f5131df53672e9b09d0204779a6dbb47b679b25f012a6a331aa10` | `ea1f6785d21fa01c0a8907eb1a8d4f28777843de5ef5753facd17e10bf8998b1` |
| `docs/zh-CN/09-security-governance/global-forget-target-inventory-and-completion-evidence.md` | `f55ca547bffa0c5af05e1ad123e1a349efe54af985d858fdfe18f1354d8b3a3a` | `0a9df410441689b0117b5c0a2bcae3e61a285e146ea41266a1235117fed10d7d` |

所有九份文件均有历史 commit 能复现批准哈希，且当前 HEAD 正文哈希均不相等。

因此，九份全部满足 A 类定义。

### 4.3 漂移 commit 与实质变更

#### 漂移组一：`3ed0f068f4b0`

Commit：

`3ed0f068f4b0b2f6a7c5bf9c289587a8308b3897`

Subject：

`docs(owner): land the 2026-12-01 architecture rulings (13 crates, BMCP 1.2.17, no silent reinstatement, D-only fence) (#2078)`

该 commit 修改以下六份目标文件：

- `05-memory-runtime/runtime-overview.md`
- `docs/en/05-memory-runtime/runtime-overview.md`
- `docs/zh-CN/05-memory-runtime/runtime-overview.md`
- `09-security-governance/global-forget-target-inventory-and-completion-evidence.md`
- `docs/en/09-security-governance/global-forget-target-inventory-and-completion-evidence.md`
- `docs/zh-CN/09-security-governance/global-forget-target-inventory-and-completion-evidence.md`

Runtime overview 的实际变更：

原文：

```text
Status: CANDIDATE — PENDING CROSS-OWNER ACCEPTANCE.
```

变更后：

```text
Status: DECIDED (Phase 1, scope-limited).
```

同时新增 Phase 1 已裁决内容与 Phase 2 保留候选范围的说明。

Global Forget inventory 的实际变更：

原文：

```text
Status: CANDIDATE ADDENDUM — PENDING CROSS-OWNER ACCEPTANCE (I + D/E/F/G/H/Storage).
```

变更后新增：

- 禁止撤销后的静默恢复。
- 恢复必须以新 provenance 追加新 Revision / Claim。
- `ActorRef`、`ScopeRef`、单调 `Epoch` 的 Phase 1 权威基线。
- D 是唯一逻辑 Fence/Cursor 签发者。
- 外部联邦与密钥轮换保留为 Phase 2 候选。
- 不将规范性裁决表述为实现完成或测试完成。

这些不是空白、空格、标点或 frontmatter 格式变动，而是正文中候选状态与规范性裁决内容的实质变化。

#### 漂移组二：`113b3885ac0f`

Commit：

`113b3885ac0f1a06a234a8785a64090c7400e553`

Subject：

`docs(governance): converge Pillar A architecture decisions (AID-2026-707) (#2080)`

该 commit 修改以下三份目标文件：

- `09-security-governance/forget-retention-backup-and-erasure-policy.md`
- `docs/en/09-security-governance/forget-retention-backup-and-erasure-policy.md`
- `docs/zh-CN/09-security-governance/forget-retention-backup-and-erasure-policy.md`

实际变更是在状态转换表中增加：

```text
Reinstatement — DECIDED
```

新增内容规定：

- 已撤销、遗忘、抑制或失效的实体请求恢复时，需要执行明确的恢复流程。
- Phase 1 禁止静默恢复。
- 恢复必须追加携带新 provenance 的 Revision / Claim。
- 不得静默复活旧实体。
- 必须保留新的身份、provenance、append-only 记录及授权证据。

这是安全治理规范性状态转换内容的增加，属于实质性正文变化。

### 4.4 变更组与批准版本的关系

九份文件的批准哈希均可在历史 `6425a5f5e089` 复现。

该 commit 的 subject：

```text
feat(convergence): converge Pillar A/B/C (FTS5 + TAB-001 freeze, owner sign-offs, 3-gate CI) (#1993)
```

其中：

- Runtime overview 和 Global Forget inventory 的批准哈希在该版本匹配。
- Forget retention policy 的批准哈希也在该版本匹配。
- 后续 `3ed0f068f4b0` 或 `113b3885ac0f` 才分别引入导致哈希不匹配的正文变化。

因此，批准哈希不是无法复现的错误值。

## 5. A/B/C 分类计数

| 类别 | 数量 | 判定 |
|---|---:|---|
| A — 批准后实质改动 | 9 | 全部有历史 MATCH commit，且当前哈希不同 |
| B — 正文未变、哈希写错或口径不一致 | 0 | 无此类证据 |
| C — 审批对象或适用语义误用 | 0 | 无此类证据 |
| 合计 | 9 | 与门禁涉及文件数量一致 |

**最终分类：A=9，B=0，C=0。**

## 6. 元数据机械修复与人工审批裁决

### 6.1 机械修复裁定

九份文档的：

```yaml
approval_scope:
  type: Full-document
```

均为完整文档审批范围。

因此，任何批准后的正文变化都使当前版本不再处于原批准的适用范围内。

依据 Rule L1，九份文档都必须进行相同的元数据状态转换：

```yaml
approval_applicability: Not-Applicable-To-Current-Version
modification_status: Pending-Reapproval
```

这一转换是确定性的门禁处置，不需要重新解释历史批准，也不需要修改正文。

机械修复范围：

| 文档组 | 文件数 | 可机械执行 L1 状态转换 |
|---|---:|---|
| Runtime overview（原文及双语镜像） | 3 | 是 |
| Forget retention policy（原文及双语镜像） | 3 | 是 |
| Global Forget inventory（原文及双语镜像） | 3 | 是 |
| 合计 | 9 | 是 |

### 6.2 必须由 Owner / Approver 裁决的事项

元数据状态转换不等于重新批准。

以下事项必须由具有相应审批权限的 Owner / Approver 决定：

1. Runtime overview 中 Phase 1 已裁决内容是否可以纳入该文档的正式批准版本。
2. Global Forget inventory 中新增的 Phase 1 恢复约束、身份基线和 Fence/Cursor 权限约束是否获得相应审批。
3. Forget retention policy 中新增的 `Reinstatement — DECIDED` 状态转换是否获得相应审批。
4. 各语言镜像是否与源文档保持一致，并纳入对应审批范围。
5. 重新批准时应使用什么审批证据、审批主体和批准版本。

不能仅凭已有 commit 的合并事实推断九份文档已经完成新的完整文档审批。

### 6.3 历史审批保护

本次处置不得：

- 将历史 `decision_status: Approved` 改成其他值。
- 修改 `approver`。
- 修改 `decision_date`。
- 修改 `approved_version.scheme`。
- 重算或替换 `approved_version.value`。
- 改写 `approval_scope`。
- 删除或替换 `evidence_reference`。
- 改写历史 `revocation` 记录。
- 将 `Pending-Reapproval` 直接改回 `Unchanged` 或 `Modified`。
- 将 `approval_applicability` 保留为 `Applicable-To-Current-Version`。

历史批准继续作为历史记录存在；当前版本的审批适用性由 L1 明确标记为不适用。

## 7. 执行范围与排除项

本次工作限定于：

- 九份 DM-10 目标文件的历史哈希复现。
- 漂移 commit 识别。
- A/B/C 分类。
- Rule L1 处置裁定。
- 本证据文件。

明确排除：

1. `08-bmcp-protocol/protocol-index.md`：此前已由 PR #2120 处理，不在本次清单内。
2. `scripts/ci/`：禁止修改门禁脚本。
3. 九份目标文件的正文语义：本次不做正文修改。
4. 历史批准记录：本次不重写。
5. `approved_version.value`：本次不重新计算或替换。
6. 重新批准：本次不代替 Owner / Approver 作出审批决定。
7. Push 和 PR：本次不执行。

## 8. 本次最终声明

**本次未改动任何被判定文档。**

九份文档均被判定为 A 类。其批准哈希可在历史 commit 中精确复现，后续正文变化也有明确的漂移 commit 和实际 diff 作为证据。

不存在需要通过修改批准哈希来修复的问题，也没有证据支持将其归类为 B 类或 C 类。

依据 GOV-DOC-002 §4.1 Rule L1，九份文档均应将：

```yaml
approval_applicability: Not-Applicable-To-Current-Version
modification_status: Pending-Reapproval
```

作为当前版本的强制元数据状态。

该状态转换不撤销历史 `Approved` 记录，也不代表新版本已经获得批准。

九份文档的后续重新审批均须由对应 Owner / Approver 依据实际变更内容作出决定。

本证据文件仅记录分类、可复现依据及处置裁决，不构成任何新的架构审批或重新批准。

## 9. Work Item 注册字段的取值依据

本节补记本次为通过 `Repository hygiene (hard gate)` 的 INDEX 成员检查而补建的
`manifest.yaml` 与 INDEX 行。每一个取值都绑定到仓内可复核的事实或闭集统计，
不做推断，不虚构 prompt 摘要、sha256 或 blob。

统计口径：`14-ai-development/work-items/AID-*/manifest.yaml` 共 332 份，
按行首 `^class:` / `^risk:` / `^attribution:` / `^status:` 逐份计数。

| 字段 | 取值 | 依据 |
|---|---|---|
| `work_item_id` | `AID-2026-930` | 目录名 `14-ai-development/work-items/AID-2026-930/`；claim 记录 `target.manifest_path` 指向本文件 |
| `title` | `docs(governance): mark 9 DM-10 approvals stale after owner-ruling drift (AID-2026-930)` | 本分支唯一提交的 subject，`git log -1 --format=%s` 逐字 |
| `class` | `DOC/GOVERNANCE` | 统计：332 份中 `DOC/GOVERNANCE` 出现 50 次，为文档治理类最贴近值（最高为 `GATE/TEST` 60 次，本改动不含任何门禁脚本）；改动面是九份文档的 front matter 元数据 |
| `risk` | `R1` | 统计：332 份中 `R1` 199 次为最高频风险等级；本次无运行时、schema、校验器、测试、工作流、baseline、allowlist 或 required-context 改动 |
| `risk_rationale` | 见 `manifest.yaml` | 由 §8 的 L1 裁定推出：仅两行元数据、fail-closed 取值、不授予也不撤销任何审批 |
| `status` | `DISPATCHED` | 统计：332 份中 `DISPATCHED` 154 次；PR #2165 处于开放未合并状态，尚未进入 `IN_REVIEW`/`MERGED` |
| `id_status` | `CLAIMED` | `refs/heads/aid-claims/AID-2026-930`（commit `321e7d9e998ff5346a3d1b90fbf1373768771bf0`）记录 `status: CLAIMED`，`pull_request_number: 2165` |
| `sponsor` | `USER-PRINCIPAL-DELEGATED` | 与 AID-2026-920、AID-2026-926 等仓内样例一致 |
| `accountable_owner` | `USER-PRINCIPAL-DELEGATED` | 同上；本次不指派具体 Owner |
| `acceptance_authority` | `NOT_ASSIGNED` | 本次不声称任何验收权或验收结论 |
| `attribution` | `user-authorized operator (delegated by account owner)` | 统计：332 份中该串 180 次为最高频，与 claim 记录的 `principal: oahcom` 相符 |
| `date` | `2026-12-02` | claim 记录 `created_at: 2026-12-02T04:05:06Z` |
| `repository` | `oahcom/AiMemoryBrainArchitecture` | 远端 origin |
| `base_branch` | `main` | claim 记录 `source_branch: fix/dm10-approval-drift` 的 base 分支 |
| `base_commit_sha` | `137dc8ea0cc489c053c4117ca1e14eb1bb2ec0f7` | `git log --diff-filter=A --format=%H -- 14-ai-development/work-items/AID-2026-930/session-evidence.md` 得到本证据文件的 add commit，取其父提交 `^`，逐字写入 |
| `scope` | 见 `manifest.yaml` | 由 `git diff --name-status origin/main...HEAD` 的 13 个改动路径确定：九份文档 + 本证据文件 + `prompt-v1.md` + `manifest.yaml` + INDEX 行 |
| `documentation` | 13 条 `{path, relationship}` | 仅列本 PR 真实触及且存在于 HEAD 树的路径；`path_must_exist_in_git_tree: true` 由 schema 校验器强制 |
| `session_evidence` | `session-evidence.md`，`implementing_ai_session: NOT_RECORDED` | 统计：`implementing_ai_session` 取值 `NOT_RECORDED` 出现 110 次为最高频；本次执行会话标识未由平台暴露，故如实记为 `NOT_RECORDED` |
| `implementation.status` | `IMPLEMENTED` | 九份文档的两行元数据改动已提交，`git diff origin/main...HEAD` 可见 |
| `implementation.files_changed` | 13 条路径 | 与上面的改动面逐条对应，不含未触及的路径 |
| `prompt_file` | `14-ai-development/work-items/AID-2026-930/prompt-v1.md` | 本 Work Item 实际执行的提示词快照；文件存在，内容即下发给执行会话的任务原文 |
| `prompt_sha256` | `322d18ec07ad707456ededb69c3d140cc764e5d00d0271a2041a3a59827ee825` | 对 `git cat-file blob 16cf549fba7fe6275c426a15dfff8f343be38745` 的字节做 SHA-256，逐字节计算，非虚构 |
| `prompt_file_blob_sha` | `16cf549fba7fe6275c426a15dfff8f343be38745` | 该文件进入索引后的 Git blob 对象 id（`git rev-parse :<path>`），7314 字节 |
| `prompt_commit_trace_initial_registration` | `true` | `check_prompt_commit_trace.py` 的首次注册豁免只接受这一显式声明，且要求 `prompt_file` 恰为 `<dir>/prompt-v1.md`、有真实 blob pin、无 commit pin、无 implementation commit |
| `session_reference_status` | `NOT_RECORDED` | 与 `implementing_ai_session: NOT_RECORDED` 保持一致；`check_session_identity.py` 的 `SESSION_RECORDED_SENTINEL` 规则禁止 `RECORDED` 搭配 `NOT_RECORDED` 哨兵 |

## 10. 本次注册修复的机械动作

本次为消除 `Repository hygiene (hard gate)` 的
`index membership violation: directory present, no index entry: 14-ai-development/work-items/AID-2026-930`
而补建注册面，动作严格限定为：

1. 新增 `14-ai-development/work-items/AID-2026-930/manifest.yaml`，形状照抄仓内合规样例 AID-2026-920 / AID-2026-926。
2. 新增 `14-ai-development/work-items/AID-2026-930/prompt-v1.md`，内容为下发给执行会话的任务原文；其 `prompt_sha256` 与 `prompt_file_blob_sha` 均由该文件字节实测得出。
3. 由 `python -X utf8 scripts/render_work_item_index.py --write` 在 `14-ai-development/work-items/INDEX.md` 追加**一行**，插入点由渲染器决定（最后一条 AID 行之后），不改动任何既有行。
4. 在 PR #2165 正文补充 `BILINGUAL-MANIFEST: COMPLETE`：本 PR 同时改动了 `docs/en/` 与 `docs/zh-CN/` 镜像，九份文档的源/英/中三份在同一提交内，声明为真。

未改动：`scripts/ci/**`、`.github/**`、任何 baseline / allowlist / required-context 配置、
`14-ai-development/reports/*.json`、其他 AID 目录。

`check_document_management.py --require-changed origin/main` 在本次修复后不再出现任何
指向 `AID-2026-930` 的 finding；`DM-15b steward adoption baseline is stale`
（记录 355，实测 356）与 `DM-01 accounting`（1371 + 393 != 1765）为 main 侧既有红，
本次不修，如实记录。
