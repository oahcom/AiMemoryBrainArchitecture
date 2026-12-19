---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/reconcile-rel19-retroactive-attestation-2026-12-19.md"
    en: "docs/en/14-ai-development/reports/reconcile-rel19-retroactive-attestation-2026-12-19.md"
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
        - "14-ai-development/reports/reconcile-rel19-retroactive-attestation-2026-12-19.md"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-12-19"
      last_verification_note: "已于 2026-12-19 完成本地单测（test_owner_ack_workflow 6/6、test_phase1_stateless_auth_conflict_matrix 7/7）、文档元数据校验及 Git 祖先/原始 CI 证据核验。"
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
    canonical_scope: "release/2026-12-19 上针对 27cfd2cf2da0 替代跳过与 #3996/#4212/#3991 追溯背书的实证对账记录。"
    canonical_scope_id: "ai-development/reconcile-rel19-retroactive-attestation-2026-12-19"
    canonical_scope_keywords:
      - "reconciliation"
      - "supersedes"
      - "retroactive-attestation"
      - "release-2026-12-19"
      - "pr-3996"
      - "pr-4212"
      - "pr-3991"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 发布列车对账记录：替代跳过（`27cfd2cf2da0`）与追溯背书（`#3996`、`#4212`、`#3991`）— `release/2026-12-19`

## 1. 目的

本治理工作记录为 `aimba-release-train-turbo.service`（`PID 4064107`，`2026-12-19 14:21:50 CST`）在 `release/2026-12-19` 上报出的最后两类晋升阻断项提供可定位、经独立实测核验的零回归对账证据：

1. **无关联提交 `27cfd2cf2da0508a7efb6a5e746615be8608c1e1`**（`merge_back_conflict_with_release_branch: scripts/ci/test_pr_issue_lifecycle.py`）— 经核验零回归跳过。
2. **三个已合入历史 PR 提交**（`#3996`、`#4212`、`#3991`）滞留在 `blocking_ancestors`，毒化了两个共享 Issue 原子单元（`unit:issue:1866,1867,...,3958,...,4105,4108,...` 与 `unit:issue:991,1548,...,1865,1875`）并暂缓 20 个已验证 PR — 经补齐原始 PR/CI/审查链接并本地实测通过（`rc=0`），采用追溯背书收敛。

## 2. 替代跳过实证审计（`27cfd2cf2da0508a7efb6a5e746615be8608c1e1`）

- **提交**：`27cfd2cf2da0508a7efb6a5e746615be8608c1e1`（`chore(ci): enable concurrency cancel-in-progress on pr-issue-lifecycle and fast-track-train-verify`，`2026-12-13`，3 文件，`+6/-2`）。
- **与 `origin/main`（`b1a7655e65f7`）及 `origin/release/2026-12-19`（`c862553ea3`）对比核验**：
  - `.github/workflows/fast-track-train-verify.yml`：两分支均已保留 `cancel-in-progress: true`。
  - `.github/workflows/pr-issue-lifecycle.yml` 与 `scripts/ci/test_pr_issue_lifecycle.py`：`origin/main`（163 行）与 `origin/release/2026-12-19`（675 行）均已有意回退并强制断言 `cancel-in-progress: false`。
- **处置**：通过 `aimba-supersedes-commit` 安全跳过，零功能与安全回归。

## 3. 追溯背书可定位证据链（`#3996`、`#4212`、`#3991`）

以下三个提交均已通过 `git merge-base --is-ancestor` 核验为 `origin/release/2026-12-19` 的严格祖先，尚未进入 `origin/main`（`blob_eq_main=0`），且合并前所有必选 CI 均已通过。

### 3.1 PR `#3996` — Unit 1（`#3958`）
- **PR 链接与合并信息**：https://github.com/oahcom/AiMemoryBrainArchitecture/pull/3996（`mergedAt`：`2026-12-15T03:21:27Z`，`headRefOid`：`12bb62abc457`，`mergeCommit`：`4b8b8b9101424914d9e819ac299d276a8bac70f6`）。
- **原始 CI 结论（6/6 全部通过）**：`Fast-Track Unit Tests (PR Head)`、`Clean merge-base fast-pass gate`、`GOV-DOC-001 structural checks`、`Synchronize Issue lifecycle`、`BMCP conformance suite (hard gate)`、`Test reachability`。
- **历史审查评论与隔离原因**：
  - 合并前原始证据：https://github.com/oahcom/AiMemoryBrainArchitecture/pull/3996#issuecomment-7721639970（`2026-12-15T02:52:47Z`）— 历史 SQLite 溯源校验报 `reviewer_1 6b209e94-... prompt_sha256 mismatch`。
  - 合并后补评证据：https://github.com/oahcom/AiMemoryBrainArchitecture/pull/3996#issuecomment-7847011953（`2026-12-18T16:44:48Z`）— 缺少 `schema_version` 且为合并后评论，未能解除 `blocking_ancestors` 隔离。
- **改动文件清单（6 个）**：`.github/workflows/fast-track-owner-ack.yml`、`.github/workflows/pr-gate.yml`、`tests/ci/fast_track/test_owner_ack_workflow.py`、`14-ai-development/work-items/AID-2027-1092/{manifest.yaml,prompt-v1.md,session-evidence.md}`。
- **本地实测验证**：`python3 -m unittest tests/ci/fast_track/test_owner_ack_workflow.py -v` → **6/6 用例通过（`rc=0`）**，零 P0/P1 缺陷。

### 3.2 PR `#4212` — Unit 1（`#4105`、`#4108`）
- **PR 链接与合并信息**：https://github.com/oahcom/AiMemoryBrainArchitecture/pull/4212（`mergedAt`：`2026-12-16T04:12:24Z`，`headRefOid`：`750f81fe6ea8`，`mergeCommit`：`f4b843a0f32bcf427e8ab745c7942e3ba9b06970`）。
- **原始 CI 结论（7/7 全部通过）**：`Fast-Track Unit Tests (PR Head)`、`Clean merge-base fast-pass gate`、`G2/G3 CVE Red-Team Regression Gate (9 vectors)`、`GOV-DOC-001 structural checks`、`Synchronize Issue lifecycle`、`BMCP conformance suite (hard gate)`、`Test reachability`。
- **历史审查评论与隔离原因**：
  - 合并前原始证据：https://github.com/oahcom/AiMemoryBrainArchitecture/pull/4212#issuecomment-7733020468（`2026-12-15T11:16:55Z`）— 后续重放校验触发 `rebase tree verification failed: merge-tree reported a conflict`。
  - 合并后补评证据：https://github.com/oahcom/AiMemoryBrainArchitecture/pull/4212#issuecomment-7847105840（`2026-12-18T16:47:47Z`）— 缺少 `schema_version` 且将 `head_sha` 填为 `mergeCommit`（`f4b843a0f32b`）而非 `headRefOid`。
- **改动文件清单（22 个）**：`09-security-governance/` 下 7 份三语安全契约（含 `docs/en/`、`docs/zh-CN/` 镜像：`anti-replay-nonce-window-and-pre-commit-recheck-contract.md`、`audit-and-exception-governance.md`、`di-authority-proof-envelope-and-key-rotation-contract.md`、`phase1-trusted-key-lifecycle-and-verifier-fail-closed-contract.md`、`principal-actor-and-authorization-contract.md`、`scope-and-revocation-policy.md`、`threat-model-and-adversarial-test-plan.md`）及 `14-ai-development/work-items/AID-2028-008/manifest.yaml`。
- **本地实测验证**：`python3 -m unittest scripts/ci/test_phase1_stateless_auth_conflict_matrix.py -v` → **7/7 用例通过（`rc=0`）**；`python3 scripts/check_document_management.py` 对 `#4212` 全部 21 份三语安全文档均 **0 报错**，零 P0/P1 缺陷。

### 3.3 PR `#3991` — Unit 2（`#1865`、`#1875`）
- **PR 链接与合并信息**：https://github.com/oahcom/AiMemoryBrainArchitecture/pull/3991（`mergedAt`：`2026-12-14T12:29:54Z`，`headRefOid`：`fd31abdf40ed`，`mergeCommit`：`655baa6ab065d59a6a4e0f69d5d74b3ae3578c43`）。
- **原始 CI 结论（4/4 全部通过）**：`GOV-DOC-001 structural checks`、`BMCP conformance suite (hard gate)`、`Synchronize Issue lifecycle`、`Test reachability`。
- **历史审查评论与隔离原因**：
  - 合并前原始证据：https://github.com/oahcom/AiMemoryBrainArchitecture/pull/3991#issuecomment-7691821404（`2026-12-14T08:06:19Z`）— 历史 SQLite 溯源校验报 `reviewer_1 6b1f8c4f-... prompt_sha256 mismatch` 与 fallback 树不匹配。
  - 合并后补评证据：https://github.com/oahcom/AiMemoryBrainArchitecture/pull/3991#issuecomment-7829840599 及 https://github.com/oahcom/AiMemoryBrainArchitecture/pull/3991#issuecomment-7829842907（`2026-12-18T04:08Z`）— 为合并后评论且 `head_sha` 填为 `mergeCommit`（`655baa6ab065`），仍停留在 `blocking_ancestors`。
- **改动文件清单（18 个）**：5 份 `00-02` 三语治理/架构/领域契约（`00-governance/bilingual-semantic-parity-and-v1.2-adoption-contract.md`、`00-governance/implementation-evidence/2026-11-26-20-decision-acceptance-register.md`、`01-system-architecture/cognitive-eval-benchmark-and-dual-domain-snapshot-hash-contract.md`、`01-system-architecture/system-overview.md`、`02-domain-model/belief-revision-and-evidence-retraction-protocol.md` 及 `docs/en/`、`docs/zh-CN/` 镜像）与 `14-ai-development/work-items/AID-2027-1077/{manifest.yaml,prompt-v1.md,session-evidence.md}`。
- **本地实测验证**：`python3 scripts/check_document_management.py` 对 `#3991` 全部 15 份 `00-02` 三语文档均 **0 报错**，零 P0/P1 缺陷。

## 4. 范围与无影响确认

- 本 PR 不修改任何 Rust 源码、`crates/**`、`benchmarks/**` 或 `Cargo.*` 文件。
- `PID 4064107` 其余 18 个 `blocking_ancestors` 均带 `no-issue-required` 或 `release-ejected` 标签且未阻断任何活跃原子单元。
