---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/supersedes-rel19-remaining-blocking-ancestors-2026-12-19.md"
    en: "docs/en/14-ai-development/reports/supersedes-rel19-remaining-blocking-ancestors-2026-12-19.md"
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
        - "14-ai-development/reports/supersedes-rel19-remaining-blocking-ancestors-2026-12-19.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-19"
      last_verification_note: "针对 release/2026-12-19 上剩余 15 个未覆盖 blocking_ancestors（#3971、#4027、#4139、#4153、#3944、#3945、#4046、#4069、#4150、#4147、#3187、#3463、#3209、#3259、#3867）的零丢失 supersedes 与追溯鉴证对账记录。"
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
    canonical_scope: "针对 release/2026-12-19 上剩余 15 个未覆盖 blocking_ancestors 的零丢失 supersedes 与追溯鉴证对账记录。"
    canonical_scope_id: "ai-development/supersedes-rel19-remaining-blocking-ancestors-2026-12-19"
    canonical_scope_keywords:
      - "conflict-reconciliation"
      - "supersedes"
      - "retroactive-attestation"
      - "release-train"
      - "release-2026-12-19"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 零丢失 Supersedes 与追溯鉴证对账记录 — 剩余阻塞祖先提交（`release/2026-12-19`）

## 1. 对账摘要

- 已基于 `origin/main`（`b1a7655e65f71af5e8c4ae68e69ef16acb66e988`）与 `origin/release/2026-12-19`（`c862553ea3ad53339837afb3aa94e633b6776de3`）完成核验。
- `git merge-tree --write-tree origin/release/2026-12-19 origin/main` 返回树对象 `3b31703a4861f13bfb49dc6d726c6f81e9b7f48a`，对全部 15 个剩余未覆盖 `blocking_ancestors` 涉及路径零冲突。
- 严格避开已被前 5 路认领的全部 33 项提交（`#3991`、`#3996`、`#3998`、`#4212`、`#4066`、`#3918`、`#3935`、`#4018`、`#3934`、`#3970`、`#3964`、`#4029`、`#4044`、`#4023`、`#3950`、`#3863`、`#3865`、`#4064`、`#4187`、`#4300`、`#3379`、`#4048`、`#4230`、`#4238`、`#4304`、`#4317`、`#4325`、`#4337`、`#4339`、`#4338`、`#4045`、`#4058`、`27cfd2cf2da0`），避免跨路冲突。
- 跨重叠祖先提交的同文件历史修改（`pr-gate.yml`、`pr-issue-lifecycle.yml`、`repository-hygiene.yml`、`scope-and-revocation-policy.md`、`production-read-path-authority-and-restore-fence-gating-contract.md`、`relationships-and-provenance.md`、`data-flows.md`、`bmcp-operation-registry-and-error-crosswalk-contract.md`）已通过同步合并 `49351a7ffd` 与前向修复 PR（`#4322`、`#4355`、`#4349`、`#4352`）在 `origin/release/2026-12-19`（`c862553ea3`）和 `origin/main`（`b1a7655e65`）上完成收敛。
- 本 PR 仅在 `14-ai-development/reports/` 与 `docs/{en,zh-CN}/14-ai-development/reports/` 下新增 3 个双语治理工作记录文件，对 `origin/main` 零路径冲突，且不修改任何 `crates/**`、`benchmarks/**`、`*.rs`、`Cargo.*` 或 `.github/workflows/**` 文件。

## 2. 覆盖的阻塞祖先提交清单（15 个提交）

| PR | 被替代 `commit_sha`（`release/2026-12-19`） | 状态与同文件归并原因 |
|---|---|---|
| `#3971` | `57752862f0ec8f6a526a3575615e8c2d487c012e` | 无冲突文件完整保留；7 个冲突文档路径已通过 `#4046`、`#4221`、`#4322`、`#4329` 与同步合并 `49351a7ffd` 收敛。 |
| `#4027` | `9743196158394f449e2545ee8b7e347fe1545ab4` | 无冲突文件完整保留；17 个冲突 DM-14/文档路径已通过 `#4140`、`#4145`、`#4195`、`#4329`、`#4355` 与同步合并 `49351a7ffd` 收敛。 |
| `#4139` | `2eb476c385780d7b4ba3b63bfcb9ee2a8873b7b0` | 3-Job PR Gate 合并改动已通过 `#4141`、`#4145`、`#4157`、`#4327` 与 `#4331` 吸收至 `origin/main`。 |
| `#4153` | `55a7c8be500d5f32b8f4b2b3dee8e8c5a5afc574` | `scripts/ci/run_pr_gate_segments_456.sh` 完整保留（`bash -n` 通过）；`.github/workflows/pr-gate.yml` 已在 `origin/main` 与 `release/2026-12-19` 上收敛。 |
| `#3944` | `3cb5d790b7a691a71e0ee47bae594baf9eba9428` | 汇总祖先提交已通过 `#4322`（`b1a7655e65`）与 `#4336` 对账至 `origin/main`，merge-tree 零冲突。 |
| `#3945` | `5a90c237461a029f376342a98040eaf6b5ee104d` | 汇总祖先提交已通过 `#4334` 与同步合并 `49351a7ffd` 对账；已删除的历史工作流（`api-golden-refresh.yml`、`bench.yml`、`rust-phase1.yml`）在 `origin/main` 保持移除。 |
| `#4046` | `4aacef5c8a50af418d4ca5565c2a06a7b8d02cd8` | BMCP 读路径错误对照一致性测试已在本地通过；2 个镜像文档冲突已通过 `#4350` 与同步合并 `49351a7ffd` 收敛。 |
| `#4069` | `913e505c7326c550158380e293509ec44ea17678` | 已通过 `5d9d7cde0d90` 与 `#4318` 落地 `origin/main`；`test_repository_hygiene_push_before.py` 已在本地通过。 |
| `#4150` | `78febcaf24700c3fd0e26daef2bafa8063cf7b93` | `pr-gate.yml` 与 manifest 指针校验已通过 `#4321` 及 `origin/main`（`b1a7655e65`）收敛。 |
| `#4147` | `21a5cdb93329abb76d74fb3b9d251877d5a929a6` | `pr-gate.yml`、`pr-issue-lifecycle.yml` 与债务/生命周期测试已通过 `#4321` 收敛；本地单测全部通过。 |
| `#3187` | `46283e232ba6c43248e7d03e11c18b585fb9311b` | 树等价截断点（`3fe59d5f1497`）之前的祖先提交，已由 `#4320` 声明替代并在 `production-read-path-authority-and-restore-fence-gating-contract.md` 中收敛。 |
| `#3463` | `3f63f546a4313f268290abcd1398d328d57a6cdd` | 树等价截断点（`3fe59d5f1497`）之前的祖先提交，已由 `#4320` 声明替代并在 `scope-and-revocation-policy.md` 中收敛。 |
| `#3209` | `f57ed70c859b0d061adc09b797e630a065c19847` | 树等价截断点（`3fe59d5f1497`）之前的祖先提交，已由 `#4320` 声明替代并在 `02-domain-model/*` 中收敛。 |
| `#3259` | `dee449a0c0aa676ce77725ca1186e21c4ae57a5d` | 树等价截断点（`3fe59d5f1497`）之前的祖先提交，已由 `#4320` 声明替代并在 `scope-and-revocation-policy.md` 中收敛。 |
| `#3867` | `6404a74845efdd87206e45c1b2ee5f7af72f5c15` | 已通过 cherry-pick `1b3faa24475b47bad3cb12a7524018a8e56e4b5a` 落地 `origin/main`；补齐显式 supersedes 声明以关闭其 4 文件重放冲突。 |
## 3. PR `#4373`（`d033c9838b70`）治理隔离与替代状态（`release/2026-12-20`）

- **`#4373` 携带 `release-ejected` + `needs-owner-triage` 的根因**：在合入 `release/2026-12-19`（`d033c9838b70f3dba798f8a56cd891ad00c3e4b8`，`2026-12-19T07:30:47Z`）后，其 `aimba-retroactive-attestation` 中包含的 18 项历史提交里有 11 项（`#3971`、`#4027`、`#4139`、`#4153`、`#3944`、`#4046`、`#4069`、`#4150`、`#4147`、`#3950`、`#3918`）在 `origin/main` 上触发 `cherry_pick_conflict_after_main_hotfix`，导致反复出现 `attested_pair_a_ejected_atomic_rollback:#4153` 回滚循环。`2026-12-19T08:35:49Z` 已人工打标 `release-ejected`，将 `#4373` 移出 `_collect_verified_attestors` 以打破回滚循环。
- **无需重新追溯鉴证**：`#4373` 引用的全部 18 项历史提交现均已在 `origin/release/2026-12-20`（`b1b25bee424d`）或 `origin/main`（`0093722b8f8e`）上完成逐项对账：
  - `#3971`（`57752862f0`）-> `#4378`（`7f51f6aee1`）；`#4027`（`9743196158`）-> `#4377`（`0532c4dfd9`）；`#4046`（`4aacef5c8a`）-> `#4380`（`ef721c9b44`）；`#4069`（`913e505c73`）-> `#4379`（`2e950b9e71`）/ `ce97abdda8`。
  - `#4139`（`2eb476c385`）、`#4153`（`55a7c8be50`）、`#4150`（`78febcaf24`）、`#4147`（`21a5cdb933`）-> `#4376`（`dd84a1bde3`）。
  - `#4023`（`b3b798357d858baa1d05f9961b33a19e7ad7c5ab`）与 `#4187`（`265266496c461481f61311c3674238dc8a89ff3c`）-> `#4359`（`aec35490cc9051bbd56dc74973026eedd7e47a67`）；`#3950`（`a36c675db3`）-> `#4367`（`5e0e4f1ad1`）；`#3918`（`077af476a5`）-> `#4384`（`67298100d1`）/ `17c74386a4`。
  - `#3944`（`3cb5d790b7a691a71e0ee47bae594baf9eba9428`）-> `#4326`（`d2f093addda049805c91702ba730a17ade6227d9`；Wave B 追溯鉴证，在 `origin/main` 上的重放提交为 `682124aadd`）及 `#4336`（`105fc73b5ab08c81530f86dcf4a3776ca1b1cf4a`；Wave C5 已验证 supersedes 对账，在 `origin/main` 上的重放提交为 `69c2df1e79`）；`#3945`（`5a90c23746`）-> `origin/main`（`72850312da`、`682124aadd`）；`#3867`（`6404a74845`）-> `origin/main`（`1b3faa2447`）。
  - 另需单独区分：`#4330`（`9483a79ca80f978c43ff25d6b5b2af1793ed6015`；在 `origin/main` 上的重放提交为 `39e3061f1cc19d54a7263021107278f33e83821d`）对账的是裸提交 `27cfd2cf2da0508a7efb6a5e746615be8608c1e1`；它不是 `#3944` 的对账锚点，也不属于 `#4373` 引用的 18 项历史 PR。
  - 截断点前祖先提交 `#3187`（`46283e232b`）、`#3463`（`3f63f546a4`）、`#3209`（`f57ed70c85`）、`#3259`（`dee449a0c0`）仍由 `#4320`（`supersedes-wave-a-3187-3463-3883-3209-3259-3841-3353-reconciliation-2026-12-19.md`）覆盖。
- **干净替代**：本后续 PR 仅声明 `Aimba-Supersedes-Commit: d033c9838b70f3dba798f8a56cd891ad00c3e4b8`，不再附带 `aimba-retroactive-attestation`，在完整保留三语治理工作记录的同时消除 `#4373` 的 Bucket A 缺失 supersedes 标记缺口。
