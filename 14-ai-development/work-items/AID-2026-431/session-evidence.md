---
document_metadata:
  domain: ai-development
  role: work-record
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
        - "14-ai-development/work-items/AID-2026-431/manifest.yaml"
        - "#1701"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "会话标识由 Owner 在本轮明确提供；本记录忠实保留该值。prompt 文件是本轮整理的可读执行快照，provenance 为 NOT_VERIFIED。"
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: "记录 AID-2026-431 实施会话的身份、实际输入、AI 可见输出和验证边界。"
    canonical_scope_id: "ai-development/aid-2026-431-implementation-session-trace"
    canonical_scope_keywords:
      - "AID-2026-431"
      - "session"
      - "AI-input"
      - "AI-output"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---

# Session Evidence — AID-2026-431

## Session role / use case

- Role: `IMPLEMENTER`.
- Work item: `AID-2026-431`.
- Pull request: #1685.
- Tracking issue: #1701.
- Use case: prepare the review-contract baseline/ratchet governance repair, repair the post-freeze AID-2026-034 review mapping, author the Session Evidence digest diagnostics, and create the traceability records for PR #1685.

## Session identity

implementing_ai_session: 6b0ce9ec-19ac-83ec-a884-4f9dd9992e8d

- Session identity: `6b0ce9ec-19ac-83ec-a884-4f9dd9992e8d`
- Role: `IMPLEMENTER`
- Session reference status: `RECORDED`
- Identity source: explicitly supplied by the Owner in the current conversation.
- Related Issue: #1701.
- This session identity is not the AID-2026-034 implementation session. AID-2026-034 retains `6b0a8957-c720-83ec-8fe7-d8ec3acf3572`.

## Actual AI input

The actual input for this work included the Owner's explicit authorization to allocate AID-2026-431 to PR #1685 and the following supplied facts and requirements:

```text
Owner 授权：给 PR #1685 分配 AID-2026-431。

实施会话 UUID：
6b0ce9ec-19ac-83ec-a884-4f9dd9992e8d

PR head：
2c2fc9e8f7e9cc709e1fa0bacd7e822b4dac82e7

PR branch：
gov/2026-11-29-review-contract-baseline

变更文件：
modified .github/workflows/repository-hygiene.yml (+10/-0)
added scripts/ci/baselines/review-contract.txt (+1143/-0)
modified scripts/ci/check_repository_hygiene.py (+604/-202)
added scripts/ci/tests/test_review_contract_baseline.py (+714/-0)
modified scripts/test_check_repository_hygiene.py (+136/-64)

Owner-supplied registry facts:
- 424–428 are not registered.
- 429 belongs to PR #1699.
- 430 belongs to PR #1704.
- 431 is unoccupied.
- refs/heads/aid-claims/AID-2026-431 does not exist.

Required outputs:
- Repair AID-2026-034 manifest review as the nine-field mapping.
- Preserve AID-2026-034's existing implementing_ai_session.
- Replace the Session Evidence digest step with bounded diagnostics and retry.
- Create AID-2026-431 prompt-v1.md, manifest.yaml, evidence.md, and session-evidence.md.
- Use the supplied session UUID consistently in AID-2026-431 manifest, session-evidence, and PR body.
- Both evidence documents require modification_status: Unchanged and approval_applicability: Not-Applicable-To-Current-Version.
- Add an INDEX.md registration row.
- Replace the PR body with Work Item ID AID-2026-431, AI-assisted work YES, and the plain session-evidence path on its own line.
- Do not claim unobserved CI, test, independent-review, merge, or acceptance results.
```

The prompt snapshot at `14-ai-development/work-items/AID-2026-431/prompt-v1.md` contains the detailed task specification, frozen-baseline rules, post-freeze finding, digest-retry behavior, and traceability constraints. It is a reconstructed readable task snapshot, not a verbatim transport capture of every platform message.

## AI-visible output

The AI-visible output in this session includes the following authored artifacts:

- The nine-field `review` mapping for `14-ai-development/work-items/AID-2026-034/manifest.yaml`, preserving the existing AID-2026-034 implementation UUID.
- The full replacement content for `.github/workflows/session-evidence.yml`, including the digest retry and diagnostic implementation.
- The AID-2026-431 prompt snapshot at `14-ai-development/work-items/AID-2026-431/prompt-v1.md`.
- The AID-2026-431 manifest at `14-ai-development/work-items/AID-2026-431/manifest.yaml`.
- The AID-2026-431 evidence record at `14-ai-development/work-items/AID-2026-431/evidence.md`.
- This session-evidence record.
- The AID-2026-431 INDEX registration row.
- The proposed complete replacement body for PR #1685.
- The ordered claim, pinning, commit, base-integration, and verification actions.

These are authored outputs. Their presence in this session does not establish that an operator has committed them to the repository or that CI has run.

## Executed prompt snapshot

- Snapshot path: `14-ai-development/work-items/AID-2026-431/prompt-v1.md`
- Byte count: `7189` UTF-8 bytes with LF line endings.
- SHA-256 of the authored snapshot text: `c0b971e3443e448e781a0f0f2a4da70edfaadeffe4a0f0b5888284f206a0b1ff`.
- Git blob SHA: `PENDING_PIN` until the exact file bytes are committed and resolved from the candidate tree.
- Prompt provenance: `NOT_VERIFIED`.

The manifest's three prompt pin fields are intentionally marked `PENDING_PIN` in this delivery. They are placeholders only. They must be replaced with the mechanically computed SHA-256 and Git blob SHA before the final Session Evidence and blob-pin validation can pass.

## Verification record

No final candidate-tree command result was supplied in this session.

| Verification | Result |
|---|---|
| Review-contract checker | `NOT_RUN` |
| Review-contract baseline tests | `NOT_RUN` |
| Repository hygiene tests | `NOT_RUN` |
| Session Evidence validator using repaired trusted-base workflow | `NOT_RUN` |
| GitHub Actions CI | `NOT_RUN` |
| Independent exact-Head review | `NOT_ASSIGNED` |
| Owner acceptance | `NOT_RECORDED` |
| Merge | `NOT_MERGED` |

The 1,137-entry freeze count, PR head, branch, changed-file list, and claim-registry facts are recorded as supplied facts, not as results independently reproduced by this session.

## Responsibility and limitations

- The implementation session is recorded as `IMPLEMENTER`.
- The repository operator is responsible for mechanically applying the authored files, computing committed blob pins, running the stated checks, and reporting their actual outputs.
- Independent review remains separate from implementation.
- Owner acceptance remains separate from the existence of the frozen baseline.
- Baseline membership does not approve or accept historical work.
- This record does not claim a successful GitHub Actions run, independent review, Owner acceptance, or merge.
```

## 7. INDEX.md 新增行

按现有 INDEX 表格的列顺序，追加这一整行：

```text
| [AID-2026-431](AID-2026-431/manifest.yaml) | Freeze and ratchet the review-contract violation inventory for PR #1685 — Issue #1701 | USER-PRINCIPAL-DELEGATED | CI/QUALITY / R2 | IN_PROGRESS — PR #1685 open at supplied head `2c2fc9e8f7e9cc709e1fa0bacd7e822b4dac82e7`; governance records authored; final pins and verification pending | `prompt-v1.md`; 7189 bytes; SHA-256 `c0b971e3443e448e781a0f0f2a4da70edfaadeffe4a0f0b5888284f206a0b1ff`; Git blob pin pending; provenance `NOT_VERIFIED` | 1,137 frozen review-contract identities; monotonic baseline ratchet; post-freeze AID-2026-034 review-node repair; Session Evidence digest diagnostics; no baseline expansion or retroactive approval | NOT_ASSIGNED — independent exact-Head review not recorded | PENDING — final pinning, CI and Owner acceptance not recorded; PR #1685 remains open |
```

## 8. PR #1685 完整新 body

以下 body 使用独立 Work Item AID-2026-431，引用本次会话的真实证据文件路径。Session Evidence path 是单独一行的纯路径，不带反引号、不带列表前缀。

<<<NEW_PR_BODY
## Work item and traceability / 工作项与可追溯性

- Work Item ID: AID-2026-431
- Related issue(s): #1701
- AI-assisted work: YES
- Session evidence reference(s):
14-ai-development/work-items/AID-2026-431/session-evidence.md
- Accountable Owner: USER-PRINCIPAL-DELEGATED
- Implementing session / author: AI-assisted implementation session `6b0ce9ec-19ac-83ec-a884-4f9dd9992e8d`; delegated operator applies and verifies repository changes
- Independent reviewer (GitHub login): NOT_ASSIGNED
- Integration / Acceptance authority: Owner acceptance not recorded
- PR-GOVERNANCE-001 status: PROPOSED

## Change / 变更

**Defect measured on the immutable freeze commit `9d60851cdb3edb0dbff8ec9c92a6c1792223d0f5`.** The review contract introduced by #1500 was graded as `findings(head) - findings(base)`, effectively making the moving base tree the historical baseline. Every historical violation was therefore grandfathered without a fixed inventory.

The freeze snapshot measurement is:

| Measurement | Value |
| --- | --- |
| Work-item manifests | 196 |
| Compliant under the former nine-key interpretation | 25 (19 full nine-key mappings, 6 bare `review: PENDING` scalars) |
| Compliant under the strict nine-key contract | 19 |
| Manifests carrying at least one violation | 177 |
| Violation identities recorded in the frozen baseline | 1,137 |

Missing-shape distribution of the 177 manifests before this change: 66 have no `review:` node, 41 carry only `status`+`note`, 18 carry `status`+`report_ref`, 15 carry `status`+`independent_reviewer`+`natural_person_owner_acceptance`, 11 carry only `status`, 6 carry bare `review: PENDING`, 6 carry two-key variants, and 14 carry one-off legacy shapes.

**What this changes.**

1. `scripts/ci/baselines/review-contract.txt` records all 1,137 violation identities at the immutable freeze commit, using a fixed six-line header followed by sorted `<manifest-path><TAB><violation-code>` records, LF line endings, and a final newline.
2. The effective exemption is `baseline(base) & findings(base)`. A repaired manifest loses its exemption on the next pull request without anyone editing the baseline, and a stale baseline entry exempts nothing.
3. Findings carry stable violation codes from a fixed taxonomy, so one violation changing into a different violation is a regression. The former single code `REVIEW_CONTRACT_INVALID` could not express that distinction.
4. Bare `review: PENDING` scalars are no longer compliant. The six manifests that relied on this shape are represented as `REVIEW_NODE_NOT_MAPPING`.
5. The baseline may shrink but never grow. Deleting the baseline is an incomplete/error condition, not a reset.
6. Bootstrap is anchored to immutable commit `9d60851cdb3edb0dbff8ec9c92a6c1792223d0f5`, not to the moving PR base. The head baseline must equal the frozen snapshot exactly; base findings must belong to the frozen set; and the head may neither add a violation nor resurrect one repaired in the base tree.
7. The AC4 manifest-schema grandfather report `14-ai-development/reports/work-item-manifest-ac4-baseline.json` remains unchanged. It is an independent schema-gate input; the review ratchet neither reads it nor conditions bootstrap on it.

## Frozen baseline provenance

The review-contract baseline is frozen against the original migration snapshot:

`9d60851cdb3edb0dbff8ec9c92a6c1792223d0f5`

The frozen inventory contains exactly 1,137 violation identities. The bootstrap source is this immutable historical snapshot, not the moving PR base branch.

A subsequent main-branch change introduced a post-freeze review-contract violation:

- Manifest: `14-ai-development/work-items/AID-2026-034/manifest.yaml`
- Violation: `REVIEW_NODE_NOT_MAPPING`
- Introduced by: PR #1666

This finding was not present in the original frozen inventory. It is not grandfathered and is not admitted to the baseline. The manifest's `review: PENDING` scalar is repaired as a nine-field mapping while preserving the original AID-2026-034 implementation-session identity. The AID-2026-034 review status remains `PENDING`; this repair does not claim independent review, acceptance, or an exception.

The baseline remains limited to its original 1,137 identities. No baseline expansion, additional historical exemption, or retroactive approval is authorized.

## Bootstrap and monotonicity

Bootstrap is anchored to the immutable original freeze commit `9d60851cdb3edb0dbff8ec9c92a6c1792223d0f5` and to the complete finding identity set computed at that commit: exactly 1,137 identities.

The current PR base is not a source of new grandfathered identities.

Bootstrap and ratchet require all of the following:

- The head baseline equals the frozen 1,137 identities exactly: no additions and no deletions.
- Every base finding belongs to that frozen set.
- Every head finding belongs to both the head baseline and the base findings, so a head may neither introduce a violation nor resurrect one the base tree repaired.
- Any violation introduced after the freeze commit is repaired, not added to the baseline.

After bootstrap, the ordinary ratchet applies: the effective grandfather set is the intersection of base findings and base baseline identities; the head findings must be a subset of that effective set, and the head baseline must be a subset of the base baseline.

The baseline may only shrink. A snapshot that cannot be resolved, scanned, or reproduced at its recorded size is INCOMPLETE; there is no fallback to the current base tree's findings.

## Debt freeze — frozen, not accepted / 冻结，不是验收

**Historical debt inventory frozen. Historical debt not accepted. No new debt admitted.**

Baseline membership means only that the identity existed at the freeze commit and may not grow. It does not mean that the work item passed review, was approved, or was granted an exception. Nothing in `scripts/ci/baselines/review-contract.txt` asserts that a review happened.

Migration is not part of this change and remains tracked in #1701. The baseline does not certify the historical work items and does not replace their required reviews or acceptance records.

## Session Evidence digest diagnostics

The Session Evidence workflow's body-digest step now distinguishes API and transport failures instead of reducing them to one generic error.

- Transport failures and HTTP 5xx responses are retried up to three total attempts with 1s/2s backoff.
- Non-retryable HTTP errors fail immediately and report the HTTP status, GitHub request ID, and a bounded response excerpt.
- Malformed JSON, non-object responses, a missing `body` property, and invalid body types fail with explicit diagnostics.
- A JSON null body is normalized to the empty string.
- The digest is SHA-256 over the exact UTF-8 body string.
- Existing PR-number resolution, digest format validation, summary output, and merge-group member digest logic are preserved.

This workflow checks out trusted-base code. The workflow repair must first reach the PR base branch before a later Session Evidence run for this PR can use it.

## Verification and governance status

The PR's supplied changed-file inventory is:

- `.github/workflows/repository-hygiene.yml`
- `scripts/ci/baselines/review-contract.txt`
- `scripts/ci/check_repository_hygiene.py`
- `scripts/ci/tests/test_review_contract_baseline.py`
- `scripts/test_check_repository_hygiene.py`

The associated governance delivery also records:

- The AID-2026-034 nine-field review-node repair.
- The Session Evidence digest diagnostics and retry repair.
- AID-2026-431 prompt, manifest, evidence, and session-evidence records.
- The AID-2026-431 work-item INDEX registration.

The following results are not claimed by this PR body:

- Final-tree repository-hygiene test result: NOT_RECORDED.
- Final-tree review-contract baseline test result: NOT_RECORDED.
- Session Evidence run using the repaired trusted-base workflow: NOT_RUN.
- GitHub Actions CI success: NOT_CLAIMED.
- Independent exact-Head review: NOT_ASSIGNED.
- Owner acceptance: NOT_RECORDED.
- Merge: NOT_MERGED.

The prompt snapshot provenance is `NOT_VERIFIED`. Its SHA-256 and Git blob pins must be mechanically finalized from the exact committed bytes before the Session Evidence prompt-hash and blob-pin checks can pass.
NEW_PR_BODY>>>

## 9. 认领与提交顺序

<<<ACTIONS

**A. 认领 AID-2026-431**

1. 再次确认 claim registry 中 AID-2026-431 未被其他并发提交认领。
2. 按仓库 Work Item claim 机制创建并提交 claim ref：
   `refs/heads/aid-claims/AID-2026-431`
3. Claim 内容绑定 `AID-2026-431`、PR #1685、Issue #1701、Owner `USER-PRINCIPAL-DELEGATED` 和实现会话 UUID `6b0ce9ec-19ac-83ec-a884-4f9dd9992e8d`。
4. 若 claim ref 创建发生冲突，停止，不得覆盖已有 claim，也不得自动改用其他编号。

**B. 创建文件并完成 prompt pins**

1. 创建目录 `14-ai-development/work-items/AID-2026-431/`。
2. 应用本答复给出的 `prompt-v1.md`、`manifest.yaml`、`evidence.md`、`session-evidence.md`。
3. 确认 prompt 文件是 UTF-8、LF、无 BOM，并且内容与本答复完全一致。
4. 对 prompt 文件计算并核验：
   ```bash
   python - <<'PY'
   from pathlib import Path
   import hashlib

   p = Path("14-ai-development/work-items/AID-2026-431/prompt-v1.md")
   raw = p.read_bytes()
   print("bytes:", len(raw))
   print("sha256:", hashlib.sha256(raw).hexdigest())
   PY
   ```
   预期字节数 `7189`，预期 SHA-256：
   `c0b971e3443e448e781a0f0f2a4da70edfaadeffe4a0f0b5888284f206a0b1ff`
5. 在 manifest 中把三个 `PENDING_PIN` 替换为：
   - 顶层 `prompt_file_blob_sha`：提交后从该路径的 Git tree/blob 取得的 Git blob SHA；
   - 顶层 `prompt_sha256`：上面的 SHA-256；
   - `session_evidence[0].executed_prompt_sha256`：同一个 SHA-256。
6. `executed_prompt_bytes: 7189` 保持为整数，不要加引号。三个 pin 完成前不得宣称 Session Evidence 或 blob-pin 检查通过。

**C. 修复既有文件并登记 INDEX**

1. 将 AID-2026-034 manifest 的完整新内容应用到 `14-ai-development/work-items/AID-2026-034/manifest.yaml`。确认其原有 `implementing_ai_session` 仍为 `6b0a8957-c720-83ec-8fe7-d8ec3acf3572`。
2. 不修改 AID-2026-034 的 `session-evidence.md` 或其原有 prompt 文件。
3. 将 Session Evidence workflow 的完整新内容应用到 `.github/workflows/session-evidence.yml`。
4. 将第 7 节的完整 INDEX 行追加到 `14-ai-development/work-items/INDEX.md`，不要覆盖或重排其他登记行。
5. 检查两份新 evidence 文件的 front matter，确认两处都精确包含：
   `modification_status: Unchanged`
   `approval_applicability: Not-Applicable-To-Current-Version`

**D. 本地验证和提交**

1. 先检查差异：
   ```bash
   git diff --check
   git status --short
   ```
2. 运行 review-contract baseline 测试：
   ```bash
   python -m unittest scripts.ci.tests.test_review_contract_baseline -v
   ```
3. 运行 repository hygiene 测试：
   ```bash
   python scripts/test_check_repository_hygiene.py
