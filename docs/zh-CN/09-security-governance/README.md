---
document_metadata:
  steward: "Architecture Governance"
  domain: security-governance
  role: index
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "93a5c5225e88b1753a04f8fc5d06fdc44cd79b551c1f1d2d2dc1d11e7d8dc2df"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "AID-2026-109 bounded I source-root recovery"
        - "Source branch session-i-security-governance-2026-11-16 @ 8abddf814467b271344a9814613a6b7ca6a446c6"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: null
      last_verification_note: "Chinese navigation summary only; English source text is preserved verbatim below; full semantic translation parity is NOT_VERIFIED."
    usage_status: Active
    modification_status: Pending-Reapproval
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Bounded I security-governance source-root navigation"
    canonical_scope_id: "security-governance/root-index"
    canonical_scope_keywords:
      - security-governance
      - source-root
      - navigation
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/README.md"
---
- 源规范：[09-security-governance/README.md](../../../09-security-governance/README.md)
- 源版本：fa5e96006fc5ab98b0652d825e48fe0130e57fdc

# 安全、身份与治理

## 中文镜像状态

本页是 I 域安全治理文档的受限导航根。此中文镜像提供导航摘要；下方英文正文为原文逐字保留，完整中文逐段译文及语义一致性尚未完成独立审核。因此本镜像仅为 Informative，不构成中文规范性政策。

## 本次恢复范围

AID-2026-109 仅恢复由 F4、F6、F7 缺口映射出的五份政策/契约文档，并新增本导航页。未整体迁入 2026-11-16 历史分支的其余文件。五份文档均在各自 frontmatter 中声明 `canonical_status: Canonical`；该字段以各自 frontmatter 为唯一权威，本 README 仅为导读，不是规范来源。它们的 `normative_status: Informative`、`decision_status: Draft` 保持原样；文档存在不代表 Phase 3.x 决策已获批准、生产政策已获批准或实现符合性已得到证明。

## 权威边界

- D 是 ForgetOperation identity 与 ForgetFence generation/cursor 的唯一逻辑权威；I 负责授权、保留、全局 inventory/completion 与物理擦除政策，不签发或推进 D Fence（AID-2026-089）。
- H replay disclosure 必须独立重查当前 I authorization 与当前 D Fence/lineage；任一拒绝或未知均 fail-closed（AID-2026-099 HIR-18）。
- Storage 本地 Fence 只能是 D 派生、可重建的 projection。
- 精确版本 Owner acceptance、实现证据与中文镜像语义审核仍未完成。

## Canonical I 文档

- [全局 Forget 目标清单与完成证据契约](global-forget-target-inventory-and-completion-evidence.md)
- [Forget、保留、备份与擦除政策](forget-retention-backup-and-erasure-policy.md)
- [Principal、ActorRef 与授权契约](principal-actor-and-authorization-contract.md)
- [Scope 与撤销政策](scope-and-revocation-policy.md)
- [安全与身份概览](security-and-identity-overview.md)

## Informative / Non-Canonical Decision Records

- [Phase 1 无状态授权裁决与 ADR](phase1-stateless-authorization-ruling-and-adr.md)

---

## 英文源正文（逐字保留）


# Security, Identity & Governance

This is the bounded canonical entry point for the restored I-domain source set.

## Scope of this recovery

AID-2026-109 restores only five policy/contract documents selected against the I-root blockers in F4, F6 and F7 of the 2026-11-26 A–I + Storage composition review. It does **not** import the historical `session-i-security-governance-2026-11-16` tree wholesale. That branch contains 91 files under this domain; the other files are not restored by this work item.

Each of the five documents declares `canonical_status: Canonical` in its own frontmatter. That field is authoritative; this README is a guide, not a normative source. Their `normative_status: Informative` and `decision_status: Draft` remain as recorded. Their presence does not ratify Phase 3.x decisions, approve a production policy, or establish implementation/conformance evidence.

## Canonical I documents

- [Global Forget Target Inventory and Completion Evidence Contract](global-forget-target-inventory-and-completion-evidence.md)
- [Forget, Retention, Backup and Physical Erasure Policy](forget-retention-backup-and-erasure-policy.md)
- [Principal, ActorRef and Authorization Contract](principal-actor-and-authorization-contract.md)
- [Scope and Revocation Policy](scope-and-revocation-policy.md)
- [Security, Identity & Governance Overview](security-and-identity-overview.md)

## Informative / Non-Canonical Decision Records

- [Phase 1 Stateless Authorization Ruling and ADR](phase1-stateless-authorization-ruling-and-adr.md)

## Authority boundaries that remain controlling

- **D is the sole logical authority** for ForgetOperation identity and ForgetFence generation/cursor. I owns authorization, retention, global inventory/completion policy and physical-erasure requirements; it does not issue or advance D's Fence. See AID-2026-089.
- **H replay disclosure independently rechecks current I authorization and current D Fence/lineage**, fail-closed. A historical receipt/signature is not current authorization. See AID-2026-099 HIR-18.
- Storage-local Fence data, if present, is a D-derived rebuildable projection, not a second authority.
- All five restored documents are `normative_status: Informative`, `decision_status: Draft`, and have no `approved_version`. Exact Owner acceptance and implementation evidence remain outstanding.

## Evidence

Original source branch: `session-i-security-governance-2026-11-16` @ `8abddf814467b271344a9814613a6b7ca6a446c6`.

Restoration and source/new blob comparisons are recorded in [AID-2026-109](../14-ai-development/work-items/AID-2026-109/i-security-governance-root-restoration.md).

## 中文侧内容状态：重要说明

以下五份文档虽然具有 `canonical_status: Canonical` 元数据，但当前 zh-CN 镜像尚未形成中文规范文本。其正文主要为英文内容，仅包含少量中文标题或说明，不构成完整中文翻译，也不应被视为已经提供中文规范文本。

涉及文档：

- `forget-retention-backup-and-erasure-policy.md`
- `global-forget-target-inventory-and-completion-evidence.md`
- `principal-actor-and-authorization-contract.md`
- `scope-and-revocation-policy.md`
- `security-and-identity-overview.md`

阅读和引用规范内容时，应以对应的 Canonical 原文为准。此说明不改变 Canonical 身份、文档效力或现有镜像关系。

## 实现映射

以下内容按 `origin/main` 的 `b423e39850ffe3de326fb54a6ab427b8406d7f13` 实测。各行记录契约写在何处、代码入口在树中何处；存在不等于符合、不等于已获批准，也不构成运行时证据。

| I 域职责 | 文档位置 | 代码入口 | 状态 |
|---|---|---|---|
| 全局 Forget 目标清单与完成证据 | `09-security-governance/global-forget-target-inventory-and-completion-evidence.md:58` | 仅政策文档 | DOCUMENTED |
| Forget、保留、备份与物理擦除 | `09-security-governance/forget-retention-backup-and-erasure-policy.md:58` | `crates/memory-authorization/src/forget_fence.rs:423` | PRESENT（仅源码） |
| Principal、ActorRef 与授权决策 | `09-security-governance/principal-actor-and-authorization-contract.md:61` | `crates/memory-authorization/src/lib.rs:351`、`:423`；`src/evidence.rs:197` | PRESENT（仅源码） |
| Scope 绑定 | `09-security-governance/scope-and-revocation-policy.md` | `crates/memory-authorization/src/scope_binding.rs:154` | PRESENT（仅源码） |
| 撤销 | `09-security-governance/scope-and-revocation-policy.md` | `crates/memory-authorization/src/revocation.rs:136` | PRESENT（仅源码） |
| 委派深度与有效性 | `09-security-governance/principal-actor-and-authorization-contract.md:146` | `crates/memory-authorization/src/delegation.rs:169`；`src/delegation_validity.rs:109` | PRESENT（仅源码） |
| Break-glass 义务与授权审计记录 | `09-security-governance/security-and-identity-overview.md:193` | `crates/memory-authorization/src/break_glass.rs:70`；`src/audit.rs:111` | PRESENT（仅源码） |
| ActorRef / ScopeRef 决策输入 | `09-security-governance/security-and-identity-overview.md:193` | `crates/memory-domain/src/lib.rs:103`、`:225` | PRESENT（仅源码） |

本域的实测汇总已存在于 `09-security-governance/security-and-identity-overview.md:193`、`:205`、`:216`、`:226`；镜像位置为 `docs/en/09-security-governance/security-and-identity-overview.md:191`、`:203`、`:214`、`:224` 与 `docs/zh-CN/09-security-governance/security-and-identity-overview.md:205`、`:217`、`:228`、`:238`。本页只指向这些表，不复制其内容。

## 偏差登记

| 编号 | 偏差 | 状态 | 依据 |
|---|---|---|---|
| DG-DEV-01 | 本页称五份恢复文档为 `normative_status: Informative`、`decision_status: Draft` 且无 `approved_version`；五份文件实测为 `decision_status: Approved`（`:8`）、存在 `approved_version`（`:11`）、`normative_status: Normative`（`:46`/`:47`） | DIVERGENT（本页表述与文件 frontmatter 不一致） | `09-security-governance/README.md:59`、`:74` |
| DG-DEV-02 | 单调 Epoch 必须与 ActorRef / ScopeRef 共同约束授权 | PARTIAL | `09-security-governance/security-and-identity-overview.md:205` |
| DG-DEV-03 | 每次恢复（reinstatement）都必须追加新 provenance，且不得复用历史记录 | PARTIAL | `09-security-governance/security-and-identity-overview.md:205` |

DG-DEV-01 仅在此登记、未就地改写：本片只追加章节，不改动本页既有表述。该行记录的是实测到的矛盾，避免读者在未察觉的情况下升级任何一侧的结论。

## 未实现事项

| 编号 | 事项 | 状态 | 依据 |
|---|---|---|---|
| DG-OPEN-01 | 授权过程中单调 Epoch 的联合强制 | NOT IMPLEMENTED | `09-security-governance/security-and-identity-overview.md:216` |
| DG-OPEN-02 | 每次 reinstatement 的新 provenance 强制 | NOT IMPLEMENTED | `09-security-governance/security-and-identity-overview.md:216` |
| DG-OPEN-03 | 外部联邦与密钥轮换（CANDIDATE，Phase-2） | NOT A CURRENT COMMITMENT | `09-security-governance/security-and-identity-overview.md:216` |
| DG-OPEN-04 | 五份恢复契约的实现与符合性证据 | NOT ESTABLISHED | `09-security-governance/README.md:74` |
| DG-OPEN-05 | 指明所覆盖工件版本的精确 Owner 验收 | NOT RECORDED | `09-security-governance/README.md:74` |

## 责任与所有权

以下内容复述 `09-security-governance/security-and-identity-overview.md:226`（Owner Ruling 2026-12-01）；crate 所有权不代表符合性已完成。

| 领域 | 责任 Owner | 依据 |
|---|---|---|
| 安全与身份政策；DECIDED 不变量 | Architecture Owner | Owner Ruling 2026-12-01 |
| 授权、ActorRef / ScopeRef 与 Epoch 强制 | CRATES/memory-authorization | `crates/memory-authorization/` |
| Provenance、claim 身份与 reinstatement 不变量 | CRATES/memory-domain | `crates/memory-domain/` |
| Forget 与生命周期强制 | CRATES/memory-store | `crates/memory-store/` |
| 外部联邦与密钥轮换的 Phase-2 决策 | Architecture Owner | Owner Ruling 2026-12-01 |

本页只登记存在性、偏差与所有权，不宣称符合性、不宣称 Owner 验收、不宣称任何运行时测试结果。
## 威胁模型、APR-v2 供应链防篡改与 CVE 红队门禁（`#3334`）

- **威胁模型与 CVE 回归向量**：[`threat-model-and-adversarial-test-plan.md`](./threat-model-and-adversarial-test-plan.md) §7 登记全部 9 组红队回归向量：`RT-CVE-49596`、`RT-CVE-6514`、`RT-CVE-32711`、`RT-CVE-54135`、`RT-CVE-53109`、`RT-CVE-67644`、`RT-CVE-64439`、`RT-CVE-68664`、`RT-CVE-33017`。
- **SQLite 适配器 CVE 加固**：[`02-domain-model/sqlite-adapter-cve-hardening-addendum.md`](../02-domain-model/sqlite-adapter-cve-hardening-addendum.md) 规范过滤键正则白名单、`realpath` + 分隔符前缀与禁多态反序列化条款。
- **CVE 红队 CI 门禁**：`scripts/ci/check_cve_redteam_gate.py`、`.github/workflows/security-redteam-gate.yml` 与 [`02-domain-model/sqlite-adapter-cve-hardening-addendum.md`](../02-domain-model/sqlite-adapter-cve-hardening-addendum.md)（APR-v2 DSSE/Sigstore 侧车与校验器由父 PR `#3960` 独立交付）。
