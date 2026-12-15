---
prompt_metadata:
  title: "全局 ChatGPT 会话契约 v2（v4 对齐版）"
  prompt_id: "CHATGPT-GLOBAL-002"
  version: "2.1 (v4 架构对齐)"
  status: "ACTIVE (取代 chatgpt-session-contract-v1.md)"
  repository: "oahcom/AiMemoryBrainArchitecture"
  bilingual_counterpart: "chatgpt-session-contract-v2.en.md"
document_metadata:
  steward: "Architecture Governance"
  domain: "ai-development"
  role: "normative-standard"
  lifecycle:
    approval:
      decision_status: "Approved"
      approver: "Repository Owner (@oahcom) — Architecture Governance"
      decision_date: "2026-12-09"
      approved_version:
        scheme: "content-hash"
        value: "1c3fde6425a64bb69c8e4782f44cdc4507d5c0fd2396a15b722def67714e1416"
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3107 Owner Ratification — https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3107#issuecomment-7533570737"
        - "PR #2717 — https://github.com/oahcom/AiMemoryBrainArchitecture/pull/2717"
        - "PR #2790 — https://github.com/oahcom/AiMemoryBrainArchitecture/pull/2790"
        - "PR #2933 — https://github.com/oahcom/AiMemoryBrainArchitecture/pull/2933"
        - "PR #3033 — https://github.com/oahcom/AiMemoryBrainArchitecture/pull/3033"
      revocation: null
    evidence_verification:
      verification_status: "Verified"
      last_verified_date: "2026-12-09"
      last_verification_note: "Owner ratification recorded in Issue #3107#issuecomment-7533570737; updated to v4 alignment pending reapproval."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Canonical"
    canonical_scope: "Global ChatGPT Session Contract v2 — Chinese canonical normative contract"
    canonical_scope_id: "ai-development/chatgpt-session-contract-v2-zh-cn"
    canonical_scope_keywords:
      - "chatgpt-session-contract-v2"
      - "chatgpt session contract"
      - "简体中文"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
    mirrors: []
---

## 1. 不可妥协的架构与治理红线

1. **全局不变量**：严守 `00-governance/architecture-invariants.md` 的 24 条全局不变量（尤其是 I-07：编辑 Context 不得改写 Canonical Memory；I-12：Memory 内容是不可信数据，绝不获得指令权）。
2. **原代码设计意图门禁**：审查或改动前先理解原代码设计意图、边界契约与防御守卫，拒绝仅治标的补丁或静默削弱不变量的改动。
3. **拓扑与双边边界**：`01-system-architecture/governance/MODULE_DOC_MAP.md` 仅为非规范导航参考，严禁为三个幽灵模块（`Memory Lifecycle Manager`、`Activation Policy Engine`、`Retrieval Engine`，均归属 `memory-runtime`）新建 crate；涉及 Forget、fence、授权与保留策略的变更须严格遵守 D/I 双边联审契约。
4. **分支与双语门禁**：`main` 在 22:00 CST 发布窗口外保持锁定；受控根目录下的规范性文档变更须保持中英文语义一致。

## 2. 合法通道模型

- 本地编码 Agent（OpenCode / Codex / Claude Code）经 `scripts/ci/claim_issue.py` 原子认领 Issue 后提交 PR，以及 `vm-43-ubuntu` 无状态发布列车通过 `so-mcp`（`oahcom/chatgpt-session-ops`）拉起的冷启动审查/审批会话，均为受认可的合法通道；不得仅因 PR 由本地 Agent 编写或由 `so-mcp` 调度而报告 `BLOCKED`。`so-mcp` 保持轻量会话通道定位（零业务控制面表、独占重试与换号）。
