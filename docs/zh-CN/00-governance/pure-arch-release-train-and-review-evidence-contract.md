---
document_metadata:
  steward: "Architecture Governance"
  domain: security-governance
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Architecture Governance"
      decision_date: "2026-12-10"
      approved_version:
        scheme: content-hash
        value: "pending-ratification"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3401"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Issue #3401 PG3-06 纯架构三层发布列车、审查证据 Schema 与基线提示词去 Rust 化清单中文镜像。"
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "00-governance/pure-arch-release-train-and-review-evidence-contract.md"
    en: "docs/en/00-governance/pure-arch-release-train-and-review-evidence-contract.md"
    zh-CN: null
---
# 纯架构三层发布列车、双轮冷启动审查证据与基线提示词对齐契约

- 源规范：[规范性原文](../../../00-governance/pure-arch-release-train-and-review-evidence-contract.md)
- 源版本：bed06608d9fd15ef096e2c14408e25851799d4d5
- 英文镜像：[Pure-Architecture Release Train, Cold-Start Review Evidence, and Baseline Prompt Alignment Contract](../../en/00-governance/pure-arch-release-train-and-review-evidence-contract.md)

**权威与范围：** 本契约位于 `00-governance/`，追踪 Issue #3401（关联 #1865）。**Owner A（Architecture Authority）** 与 **`META_GOV`（Release Governance）** 共同主责；高危 **Forget / Fence / Auth** 域变更 MUST 具备独立的 **Owner D + Owner I** 联合双批。本契约严格保持 24 条架构不变量（`I-01`–`I-24`）。

## 1. 权威标准对标

1. **SLSA v1.0–v1.2 Source Track 与 in-toto Statement v1：** 绑定精确提交摘要的双人审查溯源（`SLSA_SOURCE_TWO_PARTY_REVIEWED`）。
2. **NIST SP 800-218（SSDF v1.1）与 SP 800-218A：** `PS.1.1`、`PS.2.1`、`PW.7.1` 与 `PW.7.2` 独立同行评审与发布门禁校验。
3. **发布工程与 GitHub Rulesets：** 三层发布列车（`Topic PR -> release/YYYY-MM-DD -> main`）、分支保护与产物证明。

## 2. 三仓职责物理隔离边界

| 仓库 | 规范角色 | 允许清单（Allowlist） | 禁止清单（Denylist） |
|---|---|---|---|
| `oahcom/AiMemoryBrainArchitecture` | 纯架构规范与 `I-01`–`I-24` | `00-governance/`–`14-ai-development/`、`docs/{en,zh-CN}/`、治理校验器 | `crates/**`、`.rs` 文件、业务 `.py`、任何第 25 条不变量 |
| `oahcom/AiMemoryBrain` | Rust/Python 运行时实现 | `crates/**`、运行时测试、锁定上游规范 SHA | 未锁定规范漂移、擅改上游不变量 |
| `oahcom/aimba-release-train` | 只读编排与门禁执行器 | 发布列车脚本、证据校验器 | 修改规范文件或绕过 `Owner A` 签字 |

`oahcom/AiMemoryBrainArchitecture` 中的变更 MUST NOT 新增 `crates/**`、`.rs` 源码或第 25 条架构不变量。

## 3. `.ai/BASELINE_PROMPT.md` 去 Rust 化精确修订清单

为消除 `.ai/BASELINE_PROMPT.md` 中残留的代码仓条款且不与在途 PR 碰撞，合入后对齐阶段 MUST 按以下逐行清单修订：
1. **移除必选 CI Rust 检查：** 将 `rust-workspace-test` 与 `crate-layering` 替换为纯架构双语、元数据（`GOV-DOC-001/002`）与 `pure_arch_policy` 门禁。
2. **移除 `14 Rust crates` 范围：** 将 `14 Rust crates map 1:1 to 14 spec layers` 替换为 §2 定义的三仓隔离边界（通过不可变 SHA 引用 `oahcom/AiMemoryBrain`）。
3. **移除 `<1000`-line prod files 条款：** 将 `<1000` 行生产文件检查替换为纯架构 Schema、双语对等与零占位符门禁。

## 4. 三层发布列车与 1-CST-Day 跨午夜窗口谓词

1. **严格单向晋升：** 变更 MUST 严格沿 `Topic PR -> release/YYYY-MM-DD -> main` 晋升；普通 Topic PR MUST NOT 直接合入 `main`。
2. **1-CST-Day 滚动窗口：** 以 `Asia/Shanghai (UTC+08:00)` 权威服务端日期 $D_{\text{today}}$ 为准，发布列车分支 `release/YYYY-MM-DD`（$D_{\text{branch}}$）合法当且仅当：
   $$\text{ValidTrainBranch}(D_{\text{branch}}, D_{\text{today}}) \iff (D_{\text{branch}} \le D_{\text{today}}) \land (D_{\text{today}} - D_{\text{branch}} \le 1\text{d})$$
   未来日期分支（$D_{\text{branch}} > D_{\text{today}}$）、超窗过期分支（$D_{\text{today}} - D_{\text{branch}} > 1\text{d}$）或权威时钟不可达时，门禁 MUST 触发 fail-closed。

## 5. `AIMBA_REVIEW_EVIDENCE` 与 `AIMBA_RELEASE_APPROVAL` 契约

1. **`AIMBA_REVIEW_EVIDENCE`（JSON Schema Draft 2020-12 / in-toto Statement v1）：** 机器可读 Schema 定义于 `00-governance/schemas/aimba-review-evidence.schema.json`（包含 11 个必填字段：`pr_number`、`head_sha`、`merge_base_sha`、`ci_conclusion`、`session_evidence_conclusion`、`review_verdicts`、`finding_counts`、`session_identities`、`six_dimension_coverage`、`bilingual_manifest`、`ready_for_release`）。当 `ready_for_release == true` 时，Schema 强制 `ci_conclusion == "SUCCESS"`、`session_evidence_conclusion` 属于 `["PASS", "NOT_APPLICABLE"]`、`review_verdicts` 长度满足 `minItems == 2` 且 `maxItems == 2` 且每轮均满足 `cold_start_verified == true`、`verdict == "CLEAN_PASS"`、`p0_count == 0` 与 `p1_count == 0`，且 `parity_verified == true`。鉴于 JSON Schema Draft 2020-12 无法表达跨字段等式或不等式约束，配套语义校验器 MUST 额外强制：(a) 两次审查的 `review_verdicts[*].reviewed_head_sha` MUST 均等于顶层 `head_sha`（及实时 `PR.head.sha` / `PR.merge_base`）；(b) 两名审查员会话（$u_1, u_2$）MUST 与 `author_session_uuid`（`worker_session`，$u_0$）及彼此两两互异（$|\{u_0, u_1, u_2\}| = 3$）并与 `session_identities.reviewer_session_uuids` 一致；(c) 对抗性负例校验 MUST 拒绝过期 `reviewed_head_sha != head_sha`、自审（`u_1 == u_0` 或 `u_2 == u_0`）、重复审查员会话（`u_1 == u_2`）或伪造 `distinct_session_count`，以及 `ready_for_release == true` 但 `session_evidence_conclusion == "FAIL"`、非 `CLEAN_PASS` 结论或非零 `p0_count`/`p1_count`。任意新推送或 merge-base 漂移 MUST 使既有证据自动失活。
2. **`AIMBA_RELEASE_APPROVAL`（JSON Schema Draft 2020-12）：** 机器可读的单 Owner 发布签字 Schema 定义于 `00-governance/schemas/aimba-release-approval.schema.json`（包含 6 个必填字段：`owner`、`release_sha`、`session_id`、`verdict`、`rejected_prs`、`summary`；`unevaluatedProperties: false`）。每个受影响 `Owner B–I` 域及首席发布官 `Owner A / META_GOV` 均 MUST 提交通过该 Schema 校验的 `AIMBA_RELEASE_APPROVAL` 记录，满足 `owner` 属于 `["A".."I"]`、`release_sha == train_head_sha`（归一化小写 40 位十六进制 `^[0-9a-f]{40}$`）、非空 `session_id`、`verdict == "APPROVE"`、`rejected_prs == []`（当 `verdict == "REJECT"` 时，`rejected_prs` MUST 至少包含 1 个正整数 PR 编号），以及包含实质评审依据的非空 `summary`。凡 diff 触及 **Forget / Fence / Auth** 域，均 MUST 强制 `Owner D` 与 `Owner I` 双边覆盖。鉴于 JSON Schema 仅校验单条 Owner 记录而无法表达跨记录互异或外部 diff 覆盖校验，配套语义校验器（`scripts/ci/release_approval.py`：`resolve_impacted_owners`、`parse_owner_approval`、`verify_all_owner_approvals`）MUST 额外强制：(a) 100% 覆盖基于 diff 独立判定的全部受影响 `Owner B–I` 域（含 Forget/Fence/Auth 变更的 `Owner D` + `Owner I` 双边覆盖）及 `Owner A`，且每条记录的 `release_sha` 均精确绑定实时 `train_head_sha`；(b) 所有批准 Owner（含 `Owner D` 与 `Owner I`）的冷启动 `session_id` 两两互异，且与任何 PR Worker 会话互异；(c) `APPROVE` 时的 `summary` 非套话且正文与摘要均不含冲突的拒绝措辞；(d) 对抗性负例校验 MUST 拒绝未知/重复/缺失字段、`release_sha` 不一致、复用或与 Worker 冲突的 `session_id`、跨块或跨评论的冲突裁决、`APPROVE` 附带非空 `rejected_prs` 或 `REJECT` 附带空 `rejected_prs`，以及遗漏受影响 Owner（含 Forget/Fence/Auth 变更遗漏 `Owner D` 或 `Owner I`）。

## 6. 可证伪治理门禁（`GATE-GOV-RT-01..06`）

| 门禁编号 | 验证目标 | 通过条件 |
|---|---|---|
| `GATE-GOV-RT-01` | 纯架构仓洁净度 | 零 `crates/**`、零 `.rs`、零第 25 条不变量、`.ai/BASELINE_PROMPT.md` 清单完备 |
| `GATE-GOV-RT-02` | 三层列车路由 | 零普通 Topic PR 直合 `main` |
| `GATE-GOV-RT-03` | 1-CST-Day 滚动窗口守卫 | 未来或过期 `release/*` 分支触发 fail-closed |
| `GATE-GOV-RT-04` | 冷启动双审 Schema 与语义校验器 | 恰好 2 轮 `CLEAN_PASS`（`p0=p1=0`）、`session_evidence_conclusion in {PASS,NOT_APPLICABLE}`、`|\u007bu_0, u_1, u_2\u007d| == 3` 两两互异；对抗性负例一律拒绝 |
| `GATE-GOV-RT-05` | 精确 SHA 与 merge-base 绑定 | 两次 `reviewed_head_sha == head_sha == PR.head.sha` 且 `merge_base_sha == PR.merge_base`；过期 SHA 或漂移触发 fail-closed |
| `GATE-GOV-RT-06` | `AIMBA_RELEASE_APPROVAL` 与 D/I 双批 | 独立校验全量 `Owner B–I` + `Owner A` 通过 6 字段 `AIMBA_RELEASE_APPROVAL`（`owner`、`release_sha`、`session_id`、`verdict`、`rejected_prs`、`summary`）覆盖，满足 `verdict == "APPROVE"`、`release_sha == train_head_sha`、`rejected_prs == []`、两两互异冷启动 `session_id`、Forget/Fence/Auth 变更 `Owner D` + `Owner I` 双边覆盖与负例拒绝 |
