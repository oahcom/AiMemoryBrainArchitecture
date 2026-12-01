---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "Reconstructed implementation-task snapshot. The original platform-transmitted prompt bytes and provenance are not independently verified. Implementation and test measurements are operator-reported."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# 工作项 AID-2026-523：把 Protection fingerprint 的离线测试解释器钉住

## 已实测的事实（唯一依据）

- main `3d39fdedb`，`Protection fingerprint` 是唯一红，两个独立成因：
  **(a)** 该 job 的 `Run offline tests` 步骤在 CI 上跑 **Python 3.15.2**（`actions/setup-python` 的 `python-version: "3.x"` 解析到最新），
  导致 `test_auto_401_403_404_fail_closed_and_list_unverifiable_fields` 在 `status=401` 子测试失败；
  本机 **Python 3.12** 跑同一文件 66 tests OK，单测该用例也 OK。
  **(b)** 同 job 的 `Check live protection fingerprint` 步骤因 `secrets.PROTECTION_FINGERPRINT_TOKEN` 没有 Administration 读权限，
  输出 11 行 `UNVERIFIABLE …` 与 `INCOMPLETE: …summary-only…`，exit 2。我用仓库 git 凭据直连 `GET /branches/main/protection` 是 200
  （strict=true、22 contexts、enforce_admins=true），说明能力在、secret 不在——这条只能 owner 换 token。
- 仓库其它 job 用的是 3.12.16（`pythonLocation: /opt/hostedtoolcache/Python/3.12.16`），只有这个 job 用 `3.x`。
- 本 PR 只做 (a)：把该 job 的 `python-version` 从 `"3.x"` 钉到 `"3.12"`，让离线测试回到仓库其它 job 已验证的解释器。
  **不改** checker 逻辑、**不改** baseline、**不改** secret、**不绕过** INCOMPLETE 判据——(b) 仍会让这个 job 红，直到 owner 换 token。

## 结构模板（已合并的 AID-2026-473，逐字段同形）

manifest 顶层键顺序：`work_item_id / title / class / risk / risk_rationale / status / id_status / sponsor / accountable_owner / acceptance_authority / attribution / date / repository / base_branch / base_commit_sha / scope{objective,in_scope,out_of_scope,contract} / evidence / documentation / session_evidence / prompt_file / prompt_sha256 / prompt_file_blob_sha / prompt_commit_trace_initial_registration / review / implementation`

- `work_item_id: AID-2026-523`，`date: "2026-12-01"`，`base_branch: main`，`base_commit_sha: BASE_SHA_PLACEHOLDER`
- `documentation` 必须含至少一个 work-items/ 之外的路径（否则 `C3_DOC_EXTERNAL_TO_WORK_ITEMS` 违规）：
  `session-evidence.md`(evidence)、`prompt-v1.md`(reference)、`.github/workflows/protection-fingerprint.yml`(implementation)
- `session_evidence[0]`：`role: IMPLEMENTER`、`issue_refs: []`、`implementing_ai_session: NOT_RECORDED`、
  `executed_prompt_snapshot_file: "14-ai-development/work-items/AID-2026-523/prompt-v1.md"`、
  `executed_prompt_sha256: "PROMPT_SHA_PLACEHOLDER"`、`executed_prompt_bytes: PROMPT_BYTES_PLACEHOLDER`、
  `executed_prompt_provenance: NOT_VERIFIED`、`session_reference_status: NOT_RECORDED`、
  `session_evidence_ref: "14-ai-development/work-items/AID-2026-523/session-evidence.md"`
- 同三个值重复到 `prompt_file / prompt_sha256`；`prompt_file_blob_sha: "BLOB_SHA_PLACEHOLDER"`
- `implementation.files_changed`：`.github/workflows/protection-fingerprint.yml`、`14-ai-development/work-items/AID-2026-523/{manifest.yaml,prompt-v1.md,session-evidence.md}`、`14-ai-development/work-items/INDEX.md`
- `implementation.status: NOT_STARTED`、`implementation.tests` 写：`python -m unittest -v test_check_protection_fingerprint`（scripts/ci 下，3.12 实测 66 tests OK）

## 证据文档（`session-evidence.md`）硬要求

- 必须带 `document_metadata` front matter，`steward: "Architecture Governance"`（`ALLOWED_STEWARDS` 只认三个值之一），`verification_status: Unverified`。
- 必须含且**在 `##` 标题后紧跟散文**（不能直接接 `###`，否则校验器判 `empty section`）：
  `## Session role / use case`、`## Actual AI input`、`## AI-visible output`。
- 不得以「摘要:」开头；不得写「可能/大概」。

## 要你产出（四个区块）

1. `===FILE: 14-ai-development/work-items/AID-2026-523/manifest.yaml===`（完整）
2. `===FILE: 14-ai-development/work-items/AID-2026-523/session-evidence.md===`（完整）
3. `===ROW===` 一行 `INDEX.md` 表格行，9 列，ID 列必须是 `| [AID-2026-523](AID-2026-523/manifest.yaml) |`，prompt 列写 SHA-256/字节/blob 占位符
4. `===BODY===` PR 正文，必须含且各出现一次：`- Related issue(s): NONE`、`- Work Item ID: AID-2026-523`、
   `- AI-assisted work: YES`、`- Session evidence reference(s):`（下一行缩进两空格写 `14-ai-development/work-items/AID-2026-523/session-evidence.md`）；
   必须含三列表头 `| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |` + 一行 `| --- | --- | --- |` + **无数据行**；
   正文写：根因（`python-version: "3.x"` 在 CI 解析到 3.15.2）、证据（本机 3.12 66 tests OK / CI 3.15.2 1 failure）、
   改动（一行 pin）、边界（不碰 checker / baseline / secret，(b) 仍需 owner 换 token）、验证方式。
   中文为主，代码/路径原文，不加免责声明。

只输出这四个区块。
