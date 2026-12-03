---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: decision-record
  lifecycle:
    approval:
      decision_status: Draft
      evidence_reference:
        - "14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md:39"
        - "14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md:86-90"
        - "14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md:143-156"
        - "08-bmcp-protocol/protocol-index.md:114"
        - "08-bmcp-protocol/protocol-index.md:195-197"
        - "08-bmcp-protocol/protocol-index.md:304-312"
        - "14-ai-development/adr/OWNER-RULING-bmcp-1217-status-2026-12-01.md"
        - "14-ai-development/governance/owner-ruling-consumption-register-2026-12-02.md"
        - "This record is made by USER-PRINCIPAL-DELEGATED (session ses_dc5f9642effefCwV1X2ImVt6bx); it does not constitute an independent review."
        - "The V3 ADR itself is 31680 bytes; SHA-256: 1c4db11ca488afb3b8534325faa757c522f33f6ccd9111239180e17477615395."
        - "The a146a9662337ced64d8ada5e655d40ff73a7dfb7e295a5b27d17bda9020fa444 fingerprint and 23595 bytes refer to the external V3 freeze specification, not the ADR."
        - "Recorded origin/main baseline: e3385b8823401d2054d28229e6ee3ac5ebd32079, fetched at 2026-12-03 12:26:44 +0800."
        - "approval status is Draft because this record only records existing conclusions and does not constitute independent approval or ratification."
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
      supersession_reason: "This record does not supersede, revoke, amend, or replace any existing decision record."
      effective_date: "2026-12-03"
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: Under-Review
    canonical_scope: "Record the existing BMCP Unified 1.2.17 Phase 1 protocol baseline decision and the outstanding canonical-current authority gap; does not establish a canonical current schema version or publish a release."
    canonical_scope_id: "BMCP-UNIFIED-1.2.17-PHASE-1"
    canonical_scope_keywords:
      - "BMCP Unified 1.2.17"
      - "Phase 1 protocol baseline"
      - "canonical current version"
      - "NOT DECLARED"
      - "validator gap"
      - "version-release/publication rules"
---

# BMCP Unified 1.2.17：Phase 1 基线再确认与 canonical-current 缺口登记

- Document type: Informative decision record
- Record date: 2026-12-03
- Repository: `oahcom/AiMemoryBrainArchitecture`
- Recorded baseline: `origin/main` = `e3385b8823401d2054d28229e6ee3ac5ebd32079`
- Recorded baseline fetch time: `2026-12-03 12:26:44 +0800`
- Status: `RECORDED — NOT A RATIFICATION OF CANONICAL CURRENT`

## 1. 作出主体与责任边界

本文件由 `USER-PRINCIPAL-DELEGATED` 作出，即协调会话代为行使 Owner 权限。本次会话 ID 为 `ses_dc5f9642effefCwV1X2ImVt6bx`。

本文件如实记录本次委派会话所完成的有限裁定记录工作，不将委派身份表述为独立 Architecture Owner、H Owner 本人或外部第三方。本文件明确不构成独立评审（does not constitute an independent review），不声称存在独立签署、独立批准或第三方验收。

仓库已登记自签授权冒充 Owner 行为这一治理缺陷：`14-ai-development/governance-register/GOV-NC-2026-11-20-SELF-AUTH-002.md`，标题为「授权闭环与验收裁定权限缺陷登记」，失效模式为 `Self-issued delegation presented as Owner act`，状态为 `OPEN` / `NOT_REMEDIATED`。本文件不关闭、不修复、不重新解释该缺陷，也不以本次委派记录替代尚缺失的独立权责闭环。

本文件只记录既有结论及未完成事项，不创设新的 authority，不改变任何既有治理状态。

## 2. 决定事项（Decision Items）

### 2.1 canonical current version

`canonical current version` 继续保持 `NOT DECLARED`。

本文件不宣布任何 schema version 为 canonical current，不新造 canonical 版本，也不把已观察到的 artifact、文件名排序或 Phase 1 protocol baseline 等同于 canonical current version。

协议索引现有记录明确写明：

`08-bmcp-protocol/protocol-index.md:114`：

`**Latest observed artifact:** `bmcp.coc-jf10-unified-1.2.17.schema.json`; **canonical current version: NOT DECLARED**.`

该状态在本次记录后保持不变。

### 2.2 Phase 1 protocol baseline

`BMCP Unified 1.2.17` 作为 `Phase 1 protocol baseline` 的既有决定继续为 `DECIDED`，本文件对该结论予以再确认（re-affirmed）。

这一结论来自既有 V3 ADR：

`14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md:86-90`：

`1. **Phase 1 protocol baseline:** BMCP Unified 1.2.17 — **DECIDED**.`

本次再确认仅再次记录该既有决定，不新增该决定的权威，不改变其原始证据，不扩大其适用范围，也不意味着实现完整、validator 完整或 release 已发布。

### 2.3 独立 canonical-current 裁决缺失

`Architecture Owner 独立 canonical-current 裁决缺失` 继续如实登记为 `OPEN`。

协议索引要求 Architecture Owner 独立 ratify canonical-current declaration，并要求相关批准识别准确的 reviewed revision 和可审计证据：`08-bmcp-protocol/protocol-index.md:123`、`08-bmcp-protocol/protocol-index.md:217`。

现有历史阈值记录明确列出该缺失：`08-bmcp-protocol/protocol-index.md:304-309`。

本次只完成两件事：

1. 再确认既有 `Phase 1 protocol baseline` 结论为 `DECIDED`。
2. 正式登记缺少独立签署这一事实，并维持其 `OPEN` 状态。

本次不提供独立 Architecture Owner 裁决，不替代独立签署，也不记录任何 ratification gate 已完成。

## 3. 依据（Basis）

### 3.1 V3 ADR 及其证据边界

依据 `14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md:39`，其 `authority.canonical_scope` 原文为：

`Owner decision record establishing the Phase 1 BMCP Unified protocol baseline and its ratification evidence; does not establish a canonical current schema version or publish a release.`

该 ADR 在 `:86-90` 独立记录三项状态：Phase 1 protocol baseline 为 `DECIDED`；`canonical current version` 为 `NOT DECLARED`；`1.2.17 validator gap` 和 `version-release/publication rules` 为 `OPEN`。三种状态相互独立。

该 ADR 自身在 `origin/main` 上的实测指纹为：31680 字节，SHA-256 为 `1c4db11ca488afb3b8534325faa757c522f33f6ccd9111239180e17477615395`。

另需区分：该 ADR 内部记录的 `a146a9662337ced64d8ada5e655d40ff73a7dfb7e295a5b27d17bda9020fa444` 与 `23595 bytes`，指向仓库外 V3 冻结规格来源文件 `D:\code\opencode-supervisor\research_reports\ARCH_FREEZE_2180_2186_V3.md`，不是上述 ADR 自身的指纹。两组数据不得混用。

V3 ADR 的 `:143-156` 还列明八项 explicit exclusions，包括不宣布 canonical current、不关闭 validator gap、不定义或关闭 version-release/publication rules、不发布 BMCP release，以及不以纯文档批准替代实现侧未完成工作。

### 3.2 协议索引的现有状态

`08-bmcp-protocol/protocol-index.md:114` 保留 `canonical current version: NOT DECLARED`。

`:121` 禁止在 authority decision 记录之前将 `Current unified schema` 写为 1.2.17。

`:123` 区分 BMCP Protocol Owner (Owner H) 对 version-release/supersession rule 的责任与 Architecture Owner 对 canonical-current declaration 的 ratification 责任。

`:195` 再次确认 Phase 1 baseline 为 `DECIDED`，同时保留 canonical current、validator gap 和 version-release/publication rules 的既有状态。

`:197` 明确要求 frontmatter 保持 `decision_status: Draft`、`verification_status: Unverified`、`normative_status: Informative`，不得由正文覆盖或升级。

`:225`、`:229` 保留 `NOT DECLARED` 和相关 `OPEN` 状态；`:306-312` 记录尚缺的独立裁决输入及本记录不得替代这些输入的边界。

### 3.3 历史与消费登记

`14-ai-development/adr/OWNER-RULING-bmcp-1217-status-2026-12-01.md` 的状态为 `decision_status: Revoked`，撤销决定 ID 为 `GOV-REV-2026-12-02-BMCP-1217-STATUS`。该文件保留为历史记录，正文未删改。本文件仅将其作为 append-only 历史保留方式的先例，不将其作为当前口径。

`14-ai-development/governance/owner-ruling-consumption-register-2026-12-02.md` 已存在，含五条有限消费记录，并明确不批准、不追认、不修订任何裁决，也不在无记录处创设 Owner 批准、独立评审或验收证据。本文件与该登记表并列，不并入、不改写、不替代它。

## 4. 不做的事（Non-Goals / Explicit Exclusions）

本文件明确不执行以下事项：

1. 不宣布 `canonical current version`，不新造 canonical 版本。
2. 不修改 `08-bmcp-protocol/protocol-index.md` 的 `NOT DECLARED` 结论。
3. 不将任何既有文档的 frontmatter 升级为 `Verified`，也不改变其 `Draft`、`Unverified` 或 `Informative` 状态。
4. 不关闭 `1.2.17 validator gap`，不宣称 validator 实现完整。
5. 不定义、批准或关闭 `version-release/publication rules`。
6. 不发布 BMCP release，不宣称 production conformance 或实现完成。
7. 不修改 baseline、允许集、豁免、门禁阈值或既有治理登记。
8. 不主张独立评审、第三方批准、独立签署或独立验收已经发生。
9. 不替代 BMCP Protocol Owner (Owner H) 或 Architecture Owner 尚未完成的职责。
10. 不改变既有 ADR、协议索引、消费登记表或撤销记录的内容和状态。

## 5. 剩余 OPEN 清单（Remaining Open Items）

以下事项在本文件记录后仍为 `OPEN`：

1. **Version-release/publication rules**：BMCP Protocol Owner (Owner H) 尚需提供版本发布、替换及 supersession 规则，并明确相关版本轴与证据要求。
2. **1.2.17 validator gap**：validator gap 尚未关闭，本文件不提供实现完整性或验证完整性的结论。
3. **独立 canonical-current 裁决**：Architecture Owner 独立确定是否声明 canonical current version，以及其所指版本轴的裁决仍缺失。
4. **独立评审与签署**：尚无本文件所声称的独立评审、独立签署或第三方批准。本文件明确不构成独立评审。
5. **相关 ratification inputs**：协议索引 `:308-312` 所列的缺失输入仍须由各自责任主体提供；本文件不记录任何 ratification gate 完成。

上述事项不能因本文件新增、被消费、被引用或被合并而自动关闭。

## 6. 元数据状态解释

本文件的 `decision_status` 选择 `Draft`，是因为本文件属于有限范围的治理记录，不构成独立批准或完整 ratification。

`verification_status` 选择 `Unverified`，因为本文件未在本次记录中逐条独立核验所有被引用仓内文件的实际字节、行号和历史状态。文中指纹、行号及基线值均按本任务提供的实测事实记录，不将其表述为本次会话独立验证的结果。

`usage_status` 为 `Active`，表示本记录作为信息性记录可供引用；不表示其拥有 canonical authority。

`modification_status` 为 `Unchanged`，表示本文件不修改任何既有文件。

`canonical_status` 为 `Non-Canonical`，`normative_status` 为 `Informative`，`canonical_conflict_status` 为 `Under-Review`。这些值共同表达：本文件记录治理状态，但不构成规范性 canonical-current declaration。

`supersedes: []` 表示本文件不取代任何现有文件。`effective_date` 仅为记录日期，不构成 canonical current 的生效日期。

## 7. Append-only 与文件变更边界

本文件遵循 append-only 原则。

本次变更只新增以下两个文件：

- `14-ai-development/adr/OWNER-RULING-bmcp-1217-canonical-current-2026-12-03.md`
- `14-ai-development/adr/OWNER-RULING-bmcp-1217-canonical-current-2026-12-03.en.md`

不删除、不修改、不重写任何既有文档内容。对既有 ADR、协议索引、治理登记表和消费登记表的引用，仅用于说明既有事实，不构成对其内容的修改。

本文件与英文镜像结构对应，均为信息性记录，不产生新的 canonical authority。

## 8. 生效状态

RECORDED — NOT A RATIFICATION OF CANONICAL CURRENT

本状态仅表示上述有限记录被登记，不表示本文件获得独立批准，不表示 canonical current version 已声明，不表示任何 OPEN 项目已关闭，也不表示任何既有门禁或 ratification gate 已完成。
