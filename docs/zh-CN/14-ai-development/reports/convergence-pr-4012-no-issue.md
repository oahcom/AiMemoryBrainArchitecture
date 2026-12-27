---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/convergence-pr-4012-no-issue.md"
    en: "docs/en/14-ai-development/reports/convergence-pr-4012-no-issue.md"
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
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "2026-12-27 有界树比较：origin/main 2a058d0d60fef88e1755d9c7fe7864c48d0ce635，origin/release/2026-12-27 a8e81fd2700108eef9e0eecd87e9233adf144ec9；PR #4012 的 28 个变更路径中有 12 个在精确树 tip 间存在差异。Owner 审查 GitHub 扫描有时间戳和范围限制；历史 ORI 仍未核实。"
    usage_status: Active
    modification_status: Modified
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
    canonical_scope: "PR #4012 合入 origin/main 的合并重放收敛核验记录。"
    canonical_scope_id: "ai-development/convergence-pr-4012-no-issue"
    canonical_scope_keywords:
      - "convergence-verification"
      - "pr-4012"
      - "issue-3201"
      - "release-2026-12-27"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 合并重放收敛核验 — PR #4012

- **跟踪 Issue**：NONE（`no-issue-required`；历史 Issue `#3201` 保持开放，本报告 PR 不修改该 Issue）。
- **关联提交**：PR `#4012`（`01e628f19e4e50e4b1479f208863b0846a8549f3`），合并时间 `2026-12-14T12:30:38Z`。
- **目标 Main 基线**：`origin/main`（`2a058d0d60fef88e1755d9c7fe7864c48d0ce635`）。
- **目标 Release 分支**：`origin/release/2026-12-27`（`a8e81fd2700108eef9e0eecd87e9233adf144ec9`）。
- **远端引用获取时间**：`2026-12-27T09:13:18Z`；比较直接使用两个精确树 tip，而非仅比较 merge-base 的差异。
- **合并基点**：`b5ffca5ad6c204f699ef3a560af816db11a149a4`；关联提交是当前 release tip 的祖先。

## combine_with_commits

- PR `#4012`：`01e628f19e4e50e4b1479f208863b0846a8549f3`（已核验的合并提交；是已获取的 release tip 的祖先）。

## 核验摘要

- **完整差异清单**：PR `#4012` 共修改 28 个文件。使用 `git diff --name-only origin/main origin/release/2026-12-27`，再与 `gh pr view 4012 --json files` 返回的 28 个路径求交集，确认当前远端树之间恰有 12 个 PR 路径存在差异；其余 16 个 PR 路径在这两个 tip 之间逐字节相同。以下列出全部 12 个路径及逐文件 `git diff --numstat`。

| # | PR #4012 路径 | Main → release | Release 侧变更说明 |
|---:|---|---:|---|
| 1 | `01-system-architecture/ATTENTION-COST-001.en.md` | `+27/-4` | 审批元数据调整为 Under-Review/Unverified/Pending-Reapproval；新增 §2.6 运行时注意力成本台账及 Fail-Closed 预算规则。 |
| 2 | `01-system-architecture/ATTENTION-COST-001.zh-CN.md` | `+27/-4` | §2.6 运行时台账、归因、预算与 Fail-Closed 规则的中文对应文档。 |
| 3 | `01-system-architecture/component-interactions.md` | `+38/-31` | Memory Observer 归属 Owner F/Runtime，增加经 Event Ingress 的持久化路由，并传递证据充分性/弃答语义。 |
| 4 | `01-system-architecture/system-overview.md` | `+12/-9` | 退役机器批量盖章的审批元数据；明确 Owner F Memory Observer 及运行时预检/注意力成本边界。 |
| 5 | `07-agent-integration/adapter-capability-tiers.md` | `+4/-0` | 新增 §18：适配器能力档位与防回滚见证档位正交，且编号方向相反。 |
| 6 | `07-agent-integration/adapter-capability-tiers.zh-CN.md` | `+4/-0` | §18 档位正交及禁止映射规则的中文对应文档。 |
| 7 | `docs/en/01-system-architecture/component-interactions.md` | `+36/-29` | Owner F/Memory Observer 路由与证据充分性契约更新的英文镜像。 |
| 8 | `docs/en/01-system-architecture/data-flows.md` | `+1/-0` | 新增 Wave 2 Batch 3 超集对账标记。 |
| 9 | `docs/en/01-system-architecture/system-overview.md` | `+11/-9` | 系统概览英文镜像更新审批元数据、Owner F Runtime 归属及预检/注意力成本边界。 |
| 10 | `docs/zh-CN/01-system-architecture/component-interactions.md` | `+37/-30` | Owner F/Memory Observer 路由与证据充分性契约更新的中文镜像。 |
| 11 | `docs/zh-CN/01-system-architecture/data-flows.md` | `+1/-0` | 新增与英文镜像相同的 Wave 2 Batch 3 对账标记。 |
| 12 | `docs/zh-CN/01-system-architecture/system-overview.md` | `+11/-9` | 系统概览中文镜像更新审批元数据、Owner F Runtime 归属及预检/注意力成本边界。 |

- **根文档/镜像配对**：当前 release 根文档 `01-system-architecture/component-interactions.md` 的 blob 为 `3ca42eed0995d940d68b5f007c6b7b0ad7cc3ffa`；当前 release EN 与 ZH-CN component-interactions 镜像仍固定引用该根文档版本。当前 release 镜像 blob 分别为 `d0d3b5ecb663d32b202475ae570eaf46ec0af067` 和 `20f4986b4247186539c7178d772880429c02fa1e`；含 EN/ZH-CN 对账标记的 data-flows blob 分别为 `c6c1ed3c867fb516789c3a17802354efb23ffe45` 和 `68fa7927adb3869f37ce7c11c5300553493e2693`。
- **Manifest Pin 扫描**：在当前 `origin/main` 与当前 `origin/release/2026-12-27` 两个快照中，对 `scripts/ci/manifest-pin-ledger.md` 和 `14-ai-development/work-items/` 内上述五个当前 release blob ID 做精确搜索，均无命中。此结论仅限于所列路径及这五个精确 blob ID。
- **Owner 审查/ORI 有界证据**：在 `2026-12-27T09:13:55Z`，`gh api repos/oahcom/AiMemoryBrainArchitecture/issues/4012` 返回标签 `release-ejected`、`needs-owner-triage`。对 GitHub issue 全部 27 条对话评论分页扫描（创建时间范围 `2026-12-11T20:51:09Z` 至 `2026-12-24T03:49:46Z`），不区分大小写检索 `owner-reject`、`owner_reject_invalid`、`owner_review_invalid`、`aimba-owner-reject-isolation`，没有评论命中。复现命令：`gh api repos/oahcom/AiMemoryBrainArchitecture/issues/4012 --jq '[.labels[].name]'` 与 `gh api --paginate repos/oahcom/AiMemoryBrainArchitecture/issues/4012/comments --jq '[.[] | {id,created_at,updated_at,body}]'`，再对四个标记做不区分大小写扫描。
- **Fail-Closed 限制**：以上仅是带时间戳的 GitHub 标签/评论快照；没有查询 Turbo 评估存储、宿主服务 journal、已删除/轮转日志或 27 条评论之外的记录，因此不能证明历史上不存在无效 Owner 审查。本报告不作确定性的否定结论；除上述 GitHub 有界扫描外，ORI 状态仍未核实。
- **变更范围**：PR `#4898` 仍为纯报告变更，仅新增以下三份 LF 编码报告；本报告不修改 PR `#4012`、其标签或任何运行时/业务源文件。
  - `14-ai-development/reports/convergence-pr-4012-no-issue.md`
  - `docs/en/14-ai-development/reports/convergence-pr-4012-no-issue.md`
  - `docs/zh-CN/14-ai-development/reports/convergence-pr-4012-no-issue.md`

## 双语语义一致性审查

- **审查方**：Architecture Governance
- **配对文档**：`14-ai-development/reports/convergence-pr-4012-no-issue.md`（EN/ZH-CN）
