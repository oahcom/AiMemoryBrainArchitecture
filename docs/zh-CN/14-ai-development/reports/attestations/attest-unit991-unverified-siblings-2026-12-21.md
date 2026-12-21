---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/attestations/attest-unit991-unverified-siblings-2026-12-21.md"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/reports/attestations/attest-unit991-unverified-siblings-2026-12-21.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-21"
      last_verification_note: "Retroactive attestation audit record for the 4 unverified strict-ancestor siblings (#3976, #4016, #4018, #4427) blocking atomic unit unit:issue:991,1175,...,4246 on release/2026-12-21 (base 25f113fd6b8f84fe84883825547181844dbe0a16)."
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
    canonical_scope: "Retroactive attestation audit record for PRs #3976, #4016, #4018, and #4427 on release/2026-12-21."
    canonical_scope_id: "ai-development/retroactive-attestation-unit991-unverified-siblings-2026-12-21"
    canonical_scope_keywords:
      - "retroactive-attestation"
      - "pr-3976"
      - "pr-4016"
      - "pr-4018"
      - "pr-4427"
      - "release-2026-12-21"
      - "release-train"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 追溯认证记录 — `unit:issue:991,1175,...,4246` 未核验同单元兄弟提交（`release/2026-12-21`）

## 1. 基线校验

- 基线分支：`release/2026-12-21`
- 已验证基线 HEAD：`25f113fd6b8f84fe84883825547181844dbe0a16`
- 目标原子单元：`unit:issue:991,1175,...,4246`（`release/2026-12-21` 上的 56-PR 原子单元）
- 未核验兄弟提交数量：**4**（`#3976`、`#4016`、`#4018`、`#4427`）；已全量审计 `origin/main..origin/release/2026-12-21` 中其余全部被排除/隔离 PR，确认无第 5 笔未覆盖的同单元兄弟提交。

## 2. 认证的严格祖先提交（4）

| 目标 SHA | 历史 PR | 关联 Issue | `25f113fd` 严格祖先 | 改动文件数 / 后续叠加提交数 | `25f113fd` HEAD 根因核验结论 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `eb555bcda380231627085ec888e4f026500ebfc3` | `#3976` | `#3328` | 是 | 19 个文件 / 292 次后续提交 | 先前 `c0866af2052b` 上的 `owner_J: REJECT` 已在合入前修复（`aimba-owner-gate run=2/2 head=caad4b2c222d status=passed`，孤立 `scripts/ci/rt_gates/` 已移除）；未认证仅因 Phase 0 变基树不匹配被移出。已在 HEAD 实测通过（`108 passed, 87 subtests passed`）。 |
| `55b96efe064f9c9ba474729c0c7914c3aa92de52` | `#4016` | `#1759` | 是 | 相对 `^1` 净差 0 文件（11 个 PR 文件已落地）/ 294 次后续提交 | `4b9b168959d5` 上 `owner_J: REJECT` 指出的两项缺陷均已在合入前提交 `72e6ea759b05` 修复：两套对账单测已接入在线 `pr-gate.yml:286` 与 `ci-docs-protocol-hygiene.yml:501`，且 `commit_fetcher` mock 已补齐 `"sha": _sha`（第 785、835 行）。未核验仅因 `72e6ea759b05` 触达 2 次 Owner Gate 上限（`status=auto_bypassed`）。已在 HEAD 实测通过（`33 tests OK`）。 |
| `ecd1f4dfc662e389ddfdcc63393f2d8153d3b1ea` | `#4018` | `#1872` | 是 | 5 个文件 / 410 次后续提交 | Owner I 隔离（`2754bf5b3400` 上的 `aimba-owner-reject-isolation: pr=#4018 owner=I`）系当时前置 PR `#3970` 与父 PR `#3990` 尚未合入所致。当前 `25f113fd` HEAD 上 `10-storage-consistency/unified-forget-restore-fenced-witness-contract.md`（L212–L215、L226–L229）与 `09-security-governance/local-hardware-witness-keychain-attestation-and-offline-lease-contract.md`（L51–L57）已与 `ADR-TEC-010.{md,en.md}` 完全对齐（`TIER_1/2=[TO_VALIDATE]`、`TIER_3=0 ms`、`TIER_4=0 ms`）。旧替代载体 `#4371` 本身未认证。 |
| `b726a8620aa45129b4e2f2024aa9410a99a868b0` | `#4427` | `#1175` | 是 | 6 个文件 / 4 次后续提交 | 已于 `2026-12-21T05:40:35Z` 凭 `d39e93a267a4` 上的 `aimba-owner-gate run=1/2 status=passed` 与 `APPROVE_2X` 合入 `release/2026-12-21`；8 分钟后（`05:49:01Z`）并发过期的发布列车预演误贴 `release-ejected`（合并冲突）。当前 HEAD 内容完整干净。 |

## 3. 边界声明

- 零修改既有文件、`crates/**`、`scripts/**`、`.github/workflows/**` 或 `14-ai-development/work-items/INDEX.md`。
- 不触碰 `main`，不使用 `Aimba-Supersedes-Commit`，不声称 Owner 批准。
- 4 个严格祖先提交的结构化认证标记（`Aimba-Attests-Commit` / `<!-- aimba-attests-commit: ... -->`）仅放置在提交信息与 PR 正文中。
