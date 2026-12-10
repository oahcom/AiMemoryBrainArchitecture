---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: normative-standard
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
      last_verification_note: null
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
    canonical_scope: "Governance: Pre-Approved Full-Owner Fast-Track Auto-Merge and Release-Train Strict-Review Exemption Contract"
    canonical_scope_id: "architecture/release-fast-track-preapproval-contract"
    canonical_scope_keywords:
      - release-train
      - fast-track
      - owner-ack
      - receipt
      - fail-closed
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "00-governance/release-fast-track-preapproval-contract.md"
    en: "docs/en/00-governance/release-fast-track-preapproval-contract.md"
    zh-CN: null
---

# 发布快车道前置全量 Owner 承认与发布列车免严审豁免规范契约

- 源规范：[00-governance/release-fast-track-preapproval-contract.md](../../../00-governance/release-fast-track-preapproval-contract.md)
- 源版本：19f8720ef82ae56518b5ef8cd1c32540a149b6e5

- **文档编号**：`GOV-RT-FT-001`
- **版本**：`1.0.0`
- **状态**：`DRAFT / 规范候选`（待 Owner A 与 Owner I 批准生效）
- **父级总控 Issue**：`#3855`
- **跟踪 Issue**：`#3856`
- **对齐契约**：`#3401`（三层发布列车状态机与评审凭证）、`#3423`（审批有效期、重审分级矩阵与人机凭证分离）、`#2829`（PR–Issue 强制绑定与生命周期同步）
- **基线锚点**：`origin/release/2026-12-10` @ `88ec0983d2d39b085fe346dda07566c610d26a84`
- **机读 JSON Schema（Draft 2020-12）**：
  - `scripts/ci/fast_track/schemas/owner_ack.v1.schema.json`（`<!-- AIMBA_OWNER_ACK {...} -->`）
  - `scripts/ci/fast_track/schemas/fast_track_ack_verdict.v1.schema.json`（`fast_track_ack_verdict.v1`）
  - `scripts/ci/fast_track/schemas/fast_track_receipt.v1.schema.json`（`aimba.fast_track.receipt.v1`）

---

## 1. 范围、权威性与单一事实源对齐

本简体中文镜像与源规范 `00-governance/release-fast-track-preapproval-contract.md` 保持一致，为 `oahcom/AiMemoryBrainArchitecture` 建立唯一权威、机读可验、Fail-Closed 的**前置全量 Owner 承认快车道**契约：

1. **确定性全量 Owner 解析与合入前 ACK 校验**（`PR -> release/YYYY-MM-DD`，由 `#3857` 在 `scripts/ci/fast_track/path_owner_resolver.py` 与 `scripts/ci/fast_track/owner_ack_validator.py` 落地）；
2. **受控串行自动合入与加密回执签发**（`PR -> release/YYYY-MM-DD`，由 `#3858` 在 `scripts/ci/fast_track/receipt_signer.py` 与串行自合入工作流落地）；
3. **发布列车逐提交免严审豁免核验**（`release/YYYY-MM-DD -> main`，由 `#3859` 在 `scripts/ci/fast_track/train_commit_verifier.py` 落地）；
4. **增量兼容与 Agent 渐进指引**（由 `#3861` 落地）。

### 1.1 与既有治理契约的零冲突分层

- **与 `#3401`（发布列车与评审凭证）对齐**：保留单向三层发布列车（`Topic PR -> release/YYYY-MM-DD -> main`）、`Asia/Shanghai (UTC+08:00)` 1 个自然日滚动窗口、精确 40 位 SHA 绑定与 `--admin` 禁令。关键分层：`AIMBA_OWNER_ACK.head_sha` 与 `aimba.fast_track.receipt.v1.head_sha` 绑定进入 `release/*` 前的 **PR HEAD**，而 `#3401` 的 `AIMBA_RELEASE_APPROVAL.signed_sha` 绑定发布列车层的 `train_head_sha`；二者绝不混用 SHA 语义，且绝不替代列车级全局集成 CI 与 `main` 分支保护。
- **与 `#3423`（审批有效期与人机凭证分离）对齐**：严格分离机器验证（CI 检查）与 Owner 裁决（`AIMBA_OWNER_ACK`）。CI 机器人严禁伪造 Owner ACK；所有 ACK 与回执均受有效期约束并在 SHA 或语义 diff 漂移时立即失效。
- **与 `#2829`（PR–Issue 绑定与生命周期同步）对齐**：快车道 PR 保持同仓库 Issue 绑定与幂等生命周期同步。
- **纯架构边界（`I-01..I-24`，`I-23`/`I-24`）**：不引入 `I-25`，快车道严禁触碰 `crates/**`（`FORBIDDEN_PREFIXES = ("crates/",)`），并在同一变更集内同步维护 EN/ZH-CN 双语镜像。

---

## 2. 增量向后兼容原则（Opt-In 快车道，零破坏老路）

快车道机制严格采用**增量可选（Opt-In）**设计，**严禁破坏或降级既有流程**：

1. **老路 100% 保留**：未集齐前置 `AIMBA_OWNER_ACK` 或未通过任一快车道校验的 PR 绝不被阻断开发与评审。`#3857` 在默认非严格模式下退出码为 `0` 并输出 `FAST_TRACK_STATUS: FALLBACK_TO_TRAIN_STRICT_REVIEW`，沿用既有发布列车严格 Owner 审查（`release/YYYY-MM-DD -> main`）。
2. **与必选 CI 正交**：快车道绝不跳过或削弱任何必选 CI 检查（`enforce-release-base`、`Session Evidence`、`GOV-DOC-001`、`GOV-DOC-002`、`Repository hygiene` 等）。
3. **Fail-Closed 退化**：任何歧义、未映射路径、触碰 `crates/`、过期 SHA、语义 diff 漂移、缺失回执、HMAC 无效或手工合入，均确定性退化为 `FALLBACK_TO_TRAIN_STRICT_REVIEW`（合入前）或 `TRAIN_STRICT_OWNER_REVIEW_REQUIRED`（发布列车侧）。

---

## 3. 权威 A–I Owner 确定性推导规则（`L-01`）

对于每个指向 `release/YYYY-MM-DD` 的 PR，`#3857`（`path_owner_resolver.py`）以**不可扣减并集**确定性计算 `required_owners`：

```text
required_owners = sort_unique(PathOwners ∪ HighRiskOverlays ∪ LabelOwners)
```

任何标签或 Issue 元数据均严禁扣减由变更路径或高危域叠加推导出的 Owner。

### 3.1 真实 AIMBA A–I 权威目录映射矩阵（`DIRECTORY_TO_OWNER`）

| Owner | 权威顶级目录 / 映射根文件 |
| :--- | :--- |
| **Owner A** | `01-system-architecture`、`11-roadmap-and-phases`、`12-testing-and-acceptance`、`13-engineering-decisions`、`ARCHITECTURE_ROADMAP.md` |
| **Owner B** | `02-domain-model` |
| **Owner C** | `07-agent-integration` |
| **Owner D** | `03-memory-brain` |
| **Owner E** | `04-memory-compiler` |
| **Owner F** | `05-memory-runtime` |
| **Owner G** | `06-memory-context` |
| **Owner H** | `08-bmcp-protocol` |
| **Owner I** | `00-governance`、`09-security-governance`、`10-storage-consistency`、`14-ai-development`、`.github`、`scripts`、`tests`、`.governance`（含 CI 治理前缀 `.github/`、`scripts/ci/`、`tests/ci/`） |

### 3.2 路径归一化、双语剥离、重命名与 Fail-Closed 规则

1. **路径安全归一化**：所有路径必须为合法相对 POSIX 路径；空路径、NUL 字节（`\x00`）、反斜杠（`\`）、前导 `/` 或 `.`/`..` 目录穿越段立即 Fail-Closed（`PathResolutionError`）。
2. **禁止前缀**：任何 `crates/` 下路径在快车道严格禁止并立即 Fail-Closed。
3. **双语镜像前缀剥离**：剥离 `docs/en/` 与 `docs/zh-CN/` 前缀后再匹配顶级目录（保留根文件 `ARCHITECTURE_ROADMAP.md`，其余必须包含 `<layer>/<subpath>`）。
4. **增/改/删/重命名双路径覆盖**：必须评估全部变更文件；**重命名/复制**必须同时解析 `filename` 与 `previous_filename`；**删除**必须解析原路径。
5. **未映射路径与空集合 Fail-Closed**：`changed_files` 为空或任意顶级目录未映射到 `A`–`I` 时抛出 `PathResolutionError` 并拒入快车道（`FALLBACK_TO_TRAIN_STRICT_REVIEW`）。
6. **高危域联动叠加（`HIGH_RISK_OVERLAY_RULES`）**：
   - `security_forget_fence_auth`：大小写不敏感匹配 `(?:^|[/._-])(forget|fence|auth)(?:$|[/._-])`，并入 **`{"D", "I"}`**；
   - `governance_fast_track_ratchet_receipt`：大小写不敏感匹配 `(?:^|[/._-])(fast[-_]?track|ratchet|receipt)(?:$|[/._-])`，并入 **`{"I"}`**。
7. **Owner 标签（`owner:A`..`owner:I`）**：合法 `owner:[A-I]` 标签并入 `required_owners`；畸形 `owner:*` 标签 Fail-Closed。

---

## 4. 机读接口契约（`#3857`、`#3858`、`#3859`）

三份 JSON Schema 均冻结为 Draft 2020-12，位于 `scripts/ci/fast_track/schemas/`（PEP 420 命名空间包，不创建 `__init__.py`）。

### 4.1 单 Owner 承认载荷（`<!-- AIMBA_OWNER_ACK {...} -->`）

- **Schema**：`scripts/ci/fast_track/schemas/owner_ack.v1.schema.json`
- **双受控传输通道（`L-02`）**：
  1. `cross_account_approved_review`：与 `pr_author`/`worker_login`/`committer_login` 不同的 GitHub 账号提交的原生 `APPROVED` PR Review（最新未撤销且 `commit_id == head_sha`），内嵌 `<!-- AIMBA_OWNER_ACK {...} -->`；
  2. `shared_account_ratchet_comment`：共享账号下的非折叠（`is_minimized == false`）PR 评论，严格受 `SessionIdentityRatchetContext` 门控：必须存在非空生产方会话 ID（`worker_session_id` / `author_session_id` / `committer_session_id`）、合法 36 位标准 UUID `owner_session_id`（与所有生产方/退役/其他 Owner 会话互斥），以及允许的 `owner_role`（`owner`、`architect`、`owner:<a-i>`，严禁 `worker`/`author`/`committer`）。
- **防注入与否决权**：严禁从 PR 正文（`pr_body`）解析 ACK；忽略已折叠评论；任意未解 `CHANGES_REQUESTED` 均构成绝对一票否决（`unresolved_changes_requested_veto`）。
- **时间戳与 TTL（`L-07`）**：`ack_timestamp` 必须 `>= head_commit_timestamp` 且在 `ACK_TTL_HOURS`（默认 `168` 小时）内。
- **语义 Diff 绑定（`L-05`）**：校验 `diff_text` 时，`semantic_patch_hash` 必须匹配 `compute_semantic_patch_hash(diff_text)`；任何增删行或路径变更立即使旧 ACK 失效。

### 4.2 全量 Owner 判定结果（`fast_track_ack_verdict.v1`）

- **Schema**：`scripts/ci/fast_track/schemas/fast_track_ack_verdict.v1.schema.json`
- **核心字段**：`schema_version`（`"fast_track_ack_verdict.v1"`）、`fast_track_status`（`"ELIGIBLE" | "FALLBACK_TO_TRAIN_STRICT_REVIEW"`）、`eligible`、`fast_track_eligible`、`repo`、`pr_number`、`head_sha`、`bound_head_sha`、`required_owners`（`owner:A`..`owner:I`）、`approved_owners`、`missing_owners`、`vetoed_by_changes_requested`、`semantic_patch_hash`、`ack_ttl_hours`（默认 `168`）、`evaluated_at`、`acks`、`approved_records`、`failures`。
- **幂等 PR 状态评论标记**：`<!-- AIMBA_FAST_TRACK_STATUS_COMMENT -->`，输出 `FAST_TRACK_STATUS`、`MISSING_OWNERS`、`BOUND_HEAD_SHA`、`REQUIRED_OWNERS`、`APPROVED_OWNERS`、可选 `SEMANTIC_PATCH_HASH` 与 `DIAGNOSTICS`。

### 4.3 签名发布回执（`aimba.fast_track.receipt.v1`）

- **Schema**：`scripts/ci/fast_track/schemas/fast_track_receipt.v1.schema.json`
- **持久化引用**：`refs/fast-track/receipts/<pr_number>-<head_sha>`（仅由 `#3858` 在 CAS 合入后写入）。
- **规范摘要与 HMAC 签名（`L-06`）**：
  - `payload_sha256 = SHA-256(canonical_json_bytes(payload_without_hashes))`（`sort_keys=True, separators=(",", ":"), ensure_ascii=False`）；
  - `hmac_sha256 = HMAC-SHA256(FAST_TRACK_HMAC_SECRET, payload_sha256.encode("ascii"))`（密钥长度 `>= 32` 字节）。
- **核心字段**：`schema_version`（`"aimba.fast_track.receipt.v1"`）、`repo`、`base_branch`（`^release/\d{4}-\d{2}-\d{2}$`）、`pr_number`、`head_sha`、`merge_commit_sha`、`expected_patch_id`（`git patch-id --stable`）、`worker_session_id`、`required_owners`、`acks`（100% 覆盖 `required_owners` 且绑定 `head_sha`、`approved != false`）、`automerge_actor_id`（默认 `"41898282"` 即 `github-actions[bot]`）、`issued_at`、`expires_at`（`expires_at > issued_at`）、`payload_sha256`、`hmac_sha256`。

---

## 5. 发布列车逐提交免严审豁免与 Fail-Closed 回退（`#3859`）

在 `release/YYYY-MM-DD -> main` 阶段，`TrainCommitVerifier`（`scripts/ci/fast_track/train_commit_verifier.py`）扫描 `main..release/YYYY-MM-DD` 的**每个 first-parent 提交**：

1. **唯一关联已合入 PR（`L-04`）**：0 个 PR（直推/无主提交）或 `> 1` 个 PR 均 Fail-Closed 返回 `L04_DIRECT_PUSH_OR_UNBOUND_COMMIT`。
2. **受控自合入执行者（`L-06`）**：`pr.merged_by_id` 与 `receipt.automerge_actor_id` 均必须等于 `CONTROLLED_AUTOMERGE_ACTOR_ID`（默认 `"41898282"`）；手工 `gh pr merge` 返回 `L06_MANUAL_MERGE_FORBIDDEN`。
3. **回执存在性、Schema 与 HMAC（`L-06`）**：`refs/fast-track/receipts/<pr_number>-<head_sha>` 必须存在（`L06_RECEIPT_NOT_FOUND`）、结构合法（`L06_INVALID_RECEIPT_PAYLOAD`），且 `payload_sha256` 与 `hmac_sha256` 验真通过（`L06_HMAC_SIGNATURE_INVALID`）。
4. **身份、仓库、分支与 TTL 绑定（`L-07`）**：核验 `pr_number`、`head_sha`（`L07_HEAD_SHA_MISMATCH`）、`repo`（`L07_REPO_MISMATCH`）、`base_branch == target_branch`（`L07_TARGET_BRANCH_MISMATCH`）及 `now_utc <= expires_at`（`L07_RECEIPT_EXPIRED`）。
5. **逐提交 Diff 完整性（`L-04`）**：`git diff-tree --no-commit-id -p --binary <commit_sha> | git patch-id --stable` 必须等于 `receipt.expected_patch_id`（`L04_COMMIT_DIFF_TAMPERED`）。
6. **全量 Owner 覆盖（`L-01`）**：`required_owners ⊆ extract_approved_ack_owners(receipt.acks, receipt.head_sha)`（`L01_REQUIRED_OWNERS_INCOMPLETE`）。

仅当全部 6 项均通过时，该提交获得 `verified=True`（`FAST_TRACK_VERIFIED`）并免除逐 PR 严格 Owner 复审；任一失败即回退为 `TRAIN_STRICT_OWNER_REVIEW_REQUIRED`。列车级集成 CI 与 `main` 分支保护始终强制执行。

---

## 6. 七类零漏洞防绕过矩阵（`L-01` – `L-07`）

| 编号 | 威胁 / 绕过向量 | 规范级 Fail-Closed 防护 | 落地子单 |
| :--- | :--- | :--- | :--- |
| **L-01** | 少算 Owner（修改/重命名/删除未打标路径或高危域） | 不可扣减并集 `DIRECTORY_TO_OWNER（增删改重命名双路径 + docs/{en,zh-CN}/ 剥离）∪ HIGH_RISK_OVERLAY_RULES（D+I / I）∪ owner:* 标签`；未映射路径、`crates/` 或空集合直接 Fail-Closed。 | `#3857`、`#3858`、`#3859` |
| **L-02** | 自写自批 / PR 正文注入 / 折叠评论 / 裸机器人评论 | 忽略 `pr_body` 与 `is_minimized=true`；强制双受控通道（跨账号原生 `APPROVED` 或受 `SessionIdentityRatchetContext` 门控的共享账号评论，强制 UUID 互斥且禁止 `worker`/`author`/`committer` 角色）。 | `#3857`、`#3858`、`#3861` |
| **L-03** | 承认后 TOCTOU 追加提交、强推或并发基线漂移 | ACK、Verdict（`bound_head_sha`）与 Receipt 精确绑定 40 位 `head_sha` + 按 `release/YYYY-MM-DD` 串行队列 + GitHub Merge API `sha=<head_sha>` CAS 锁。 | `#3857`、`#3858` |
| **L-04** | 合入后蹭车篡改或直推 `release/*` | 逐提交扫描 `main..release/YYYY-MM-DD`，核验 1:1 已合入 PR 关联与 `git patch-id --stable == expected_patch_id`（`L04_DIRECT_PUSH_OR_UNBOUND_COMMIT`、`L04_COMMIT_DIFF_TAMPERED`）。 | `#3858`、`#3859` |
| **L-05** | 借 `update-branch` / 解冲突夹带私货 | 任何 `head_sha` 变更或 `compute_semantic_patch_hash(diff_text)` 漂移立即使旧 ACK 失效（`head_sha_mismatch` / `semantic_patch_hash_drift`），强制全量重认。 | `#3857`、`#3858`、`#3859` |
| **L-06** | 手工 `gh pr merge`、伪造回执或绕过必选 CI | 仅认受控自合入工作流（`automerge_actor_id == merged_by_id == CONTROLLED_AUTOMERGE_ACTOR_ID`）；`payload_sha256` + `hmac_sha256`（`>=32B` 密钥）持久化至 `refs/fast-track/receipts/<pr>-<head_sha>`；合入前必选 CI 白名单全绿。 | `#3858`、`#3859`、`#3861` |
| **L-07** | 重放过期或跨分支/跨仓库 ACK 或回执 | 强制 `ack_timestamp >= head_commit_timestamp`、`ACK_TTL_HOURS`（默认 `168h`）、`expires_at > issued_at`、`now_utc <= expires_at`，以及精确 `repo` + `base_branch`（`release/YYYY-MM-DD`）+ `pr_number` + `head_sha` 绑定。 | `#3857`、`#3858`、`#3859` |

---

## 7. 可证伪一致性门禁（`GATE-GOV-FT-01` – `GATE-GOV-FT-07`）

- **`GATE-GOV-FT-01`**：`scripts/ci/fast_track/schemas/` 下三份 JSON Schema 全部通过 Draft 2020-12 元校验，100% 接受 `#3857`/`#3858`/`#3859` 真实输出并拒绝畸形/伪造载荷。
- **`GATE-GOV-FT-02`（`L-01`）**：未映射路径、`crates/` 路径、空文件集或重命名漏算 `previous_filename` 必须 Fail-Closed。
- **`GATE-GOV-FT-03`（`L-02`）**：PR 正文 ACK、折叠评论、自写自批、禁用角色（`worker`/`author`/`committer`）及冲突/退役会话 UUID 必须拒绝。
- **`GATE-GOV-FT-04`（`L-03`/`L-05`）**：任何 `head_sha` 失配、`semantic_patch_hash` 漂移或未解 `CHANGES_REQUESTED` 必须使快车道资格失效。
- **`GATE-GOV-FT-05`（`L-04`/`L-06`）**：直推、手工合入（`L06_MANUAL_MERGE_FORBIDDEN`）、提交 diff 篡改（`L04_COMMIT_DIFF_TAMPERED`）或 HMAC 无效（`L06_HMAC_SIGNATURE_INVALID`）必须触发 `TRAIN_STRICT_OWNER_REVIEW_REQUIRED`。
- **`GATE-GOV-FT-06`（`L-07`）**：早于提交时间的 ACK、超时 ACK/回执或仓库/分支失配必须拒绝。
- **`GATE-GOV-FT-07`**：规范源文档与 `docs/{en,zh-CN}/00-governance/release-fast-track-preapproval-contract.md` 必须以 0 新增违规通过 `check_source_revision_pointers.py`、`check_document_management.py`、`check_work_item_manifest_schema.py` 与 `check_work_item_documentation_links.py`。
