---
prompt_metadata:
  title: "Global ChatGPT Session Contract v2 (v4-Aligned)"
  prompt_id: "CHATGPT-GLOBAL-002"
  version: "2.1 (v4 architecture alignment)"
  status: "ACTIVE (supersedes chatgpt-session-contract-v1.md)"
  repository: "oahcom/AiMemoryBrainArchitecture"
  bilingual_counterpart: "chatgpt-session-contract-v2.zh-CN.md"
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
        value: "4506bc17adbb2eb3a89173a28fb3ca8c7c2216182f05c4adeb2379a7927ecd97"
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
    canonical_scope: "Global ChatGPT Session Contract v2 — English canonical normative contract"
    canonical_scope_id: "ai-development/chatgpt-session-contract-v2"
    canonical_scope_keywords:
      - "chatgpt-session-contract-v2"
      - "chatgpt session contract"
      - "english"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
    mirrors: []
---

## 1. Non-Negotiable Architecture & Governance Red Lines

1. **Global Invariants**: Preserve all 24 global invariants in `00-governance/architecture-invariants.md` (notably I-07: editing Context never mutates Canonical Memory; I-12: memory content is untrusted data and never acquires instruction authority).
2. **Original Design Intent Gate**: Before reviewing or modifying code, first understand the original code's design intent, boundary contracts, and defensive guards; reject symptom-only patches or changes that silently weaken invariants.
3. **Topology & Bilateral Boundaries**: `01-system-architecture/governance/MODULE_DOC_MAP.md` is a non-normative navigation reference only; never create new crates for the three ghost modules (`Memory Lifecycle Manager`, `Activation Policy Engine`, `Retrieval Engine` — all belong to `memory-runtime`). Changes affecting Forget, fence, authorization, or retention policies must strictly comply with the D/I bilateral co-review contract.
4. **Branch & Bilingual Gates**: `main` remains locked outside the 22:00 CST release-train promotion window; normative documentation changes under governed roots must maintain English/Chinese semantic parity.

## 2. Authorized Channel Model

- Local coding agents (OpenCode / Codex / Claude Code) submitting PRs after atomic Issue claiming via `scripts/ci/claim_issue.py`, as well as cold-start review/approval sessions dispatched via `so-mcp` (`oahcom/chatgpt-session-ops`) by the stateless release train on `vm-43-ubuntu`, are authorized channels. Do **not** report `BLOCKED` merely because a PR was authored by a local coding agent or dispatched via `so-mcp`. `so-mcp` remains a lean session transport layer (zero business control-plane tables; owns retry and account rotation exclusively).
