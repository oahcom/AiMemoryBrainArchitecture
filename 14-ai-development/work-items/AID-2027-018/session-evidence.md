---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-05"
      last_verification_note: "Conversation ownership and prompt execution provenance are NOT_VERIFIED."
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# AID-2027-018 Session Evidence — Issue #2620 / PR #2845

# Session role

本会话承担 Issue #2620 / PR #2845 的 AI 辅助架构审查与证据台账整理工作。具体用例是：以冻结基线 `40afc35eb83761aa0f64dac893198bb064542a49` 为依据，整理 RT-01–RT-20 的审查结论，将两套注册器的实测结果与对应证据关联，并刷新中英文证据台账，形成可追溯的工作项记录。

本会话提供审查分析和文档内容；PR 描述将 OpenCode lane D 标记为机械应用执行方。本节不将机械应用归属为本会话亲自执行，也不声称 SMC 已验证本会话的所有权。

## Session reference

- Work Item ID: `AID-2027-018`
- Issue: `#2620`
- PR: `#2845`
- Supplied conversation reference: `conversation:6b14ec09-18bc-83ee-b3e8-a0ee34e2aa63`
implementing_ai_session: 6b14ec09-18bc-83ee-b3e8-a0ee34e2aa63
- `session_reference_status`: `RECORDED`
- Session ownership verification: `NOT_VERIFIED`

SMC session deliverability returned `unknown` with
`SESSION_OWNERSHIP_UNKNOWN` and no Work Item association. The supplied
conversation reference is recorded as provided; this file does not assert
that SMC verified ownership or linked the conversation to this Work Item.

## Actual AI input

本会话实际处理的输入是 Issue #2620 的 RT-01–RT-20 证据台账审查任务。审查和结论整理以以下冻结基线为准：

`40afc35eb83761aa0f64dac893198bb064542a49`

任务输入还包括两套已注册检查器的实测命令及其报告结果：

**RT contract registry：**

```text
python -X utf8 scripts/ci/check_rt_contract.py --jobs 2 --timeout 1800
```

**Architecture Gates registry：**

```text
python scripts/ci/check_rt_gates.py --run --report /var/tmp/rt2620-gates-report-final.json
```

上述命令及其结果作为本次审查输入和证据记录。对应的完整提示词逐字快照声明为：

- Path: `14-ai-development/work-items/AID-2027-018/prompt-v1.md`
- Bytes: `63001`
- SHA-256: `f01bda1c67c507f905855fcda4a8c46286a2becdb772155267ed11740c5c3093`
- Prompt ID: `AID-2027-018-PROMPT`
- Version: `v1`
- Execution provenance: `NOT_VERIFIED`

上述 prompt 快照身份由操作者提供。本会话没有独立读取并重新计算落盘文件的字节数或 SHA-256，因此不声称已独立验证文件内容，也不推断 prompt 的 Git blob SHA、提交 SHA 或创建时间。

## AI-visible output

本会话形成的可见产出包括：

1. 刷新 `13-engineering-decisions/rt-evidence-ledger.md`，记录 RT-01–RT-20 的中文证据台账。
2. 刷新 `13-engineering-decisions/rt-evidence-ledger.en.md`，形成对应的英文台账。
3. 在两份台账中保留相同的结论分布：`13 PROVEN`、`7 PARTIAL`。
4. 保留 Gap Register 中的 13 个缺口，不将未完成的证据提升为已证明，也不改变 V3 合同或注册器定义。
5. 整理 Issue #2620 / PR #2845 的工作项记录，使用 `AID-2027-018` 登记 manifest、evidence 和 INDEX 条目，并记录 claim 创建及 B 注册表投影这一工作项注册步骤。

本次台账结论分布为：

- `13 PROVEN`
- `7 PARTIAL`

Gap Register 记录的 13 个缺口为：

- `RT-01-G1`
- `RT-01-G2`
- `RT-02-G1`
- `RT-02-G2`
- `RT-06-G1`
- `RT-07-G1`
- `RT-10-G1`
- `RT-18-G1`
- `RT-18-G2`
- `RT-20-G1`
- `RT-20-G2`
- `RT-20-G3`
- `RT-20-G4`

两套注册器的结果按其各自语义记录，不相互替代：

- RT contract registry 的操作者报告结果为 `pass=3 fail=0 unverified=17`，退出码 `2`。
- Architecture Gates registry 的操作者报告结果为 `passed=20 failed=0 not_runnable=0 path_missing=0 registered_pending=0`，退出码 `0`。

这些结果不表示 17 个 `UNVERIFIED` contract 条目已经通过，也不表示 13 个台账缺口已经关闭。

本会话没有声称执行了未记录的命令，没有声称独立复跑上述两套注册器，也没有声称完成 Owner 接受、独立审查或 PR 合并。

## Executed prompt snapshot

- Path: `14-ai-development/work-items/AID-2027-018/prompt-v1.md`
- Bytes: `63001`
- SHA-256: `f01bda1c67c507f905855fcda4a8c46286a2becdb772155267ed11740c5c3093`
- Prompt ID: `AID-2027-018-PROMPT`
- Version: `v1`
- Execution provenance: `NOT_VERIFIED`

The prompt identity above is operator-supplied. The file is to be placed
byte-for-byte by the operator; this session has not independently hashed
the resulting file at the time of the original record.
## Scope classification (frozen prompt authorization and registration requirements)

### Prompt-authorized business scope

Section 1 of the frozen prompt snapshot at `14-ai-development/work-items/AID-2027-018/prompt-v1.md` authorizes exactly these two business-content paths:

- `13-engineering-decisions/rt-evidence-ledger.md`
- `13-engineering-decisions/rt-evidence-ledger.en.md`

No other business-content path is authorized by the frozen prompt.

### Work Item registration artifacts (authorization not established)

The following files are present in the PR's Work Item registration and traceability package:

- `14-ai-development/work-items/AID-2027-018/manifest.yaml`
- `14-ai-development/work-items/AID-2027-018/prompt-v1.md`
- `14-ai-development/work-items/AID-2027-018/evidence.md`
- `14-ai-development/work-items/AID-2027-018/session-evidence.md`
- `14-ai-development/work-items/INDEX.md`

The repository Session Evidence gate requires an AI-assisted PR to declare its Work Item ID and have the corresponding Work Item manifest and session-evidence record present at PR head. This is a repository gate requirement, not a grant of user authorization. The presence of the other package files records their registration and traceability role; it does not establish separate authorization for them.

No user-issued Session Evidence carve-out, Owner ruling, Owner authorization, or other authorization artifact is asserted. The five registration paths above are not included in the frozen prompt's two-path business authorization. Their presence must not be represented as authorized by an unverified exception.

This classification does not assert Owner acceptance, technical-content approval, RT verdict approval, independent review, or PR acceptance.

Session ownership and prompt execution provenance remain `NOT_VERIFIED`. The operator-supplied executed-prompt identity remains 63001 bytes with SHA-256 `f01bda1c67c507f905855fcda4a8c46286a2becdb772155267ed11740c5c3093`; this section does not modify or reinterpret that execution record. The repository copy was subsequently whitespace-normalized to 62998 bytes with SHA-256 `48bdb99751c1a1537971c6e7109317a61cecc36d7377f63462df123919f1f894`, without changing prompt text. Execution provenance remains `NOT_VERIFIED`.

## Evidence

See `14-ai-development/work-items/AID-2027-018/evidence.md` for the exact
base SHA, the reported RT contract and Architecture Gates runner results,
the 13 PROVEN / 7 PARTIAL verdict distribution, PR #2845 Head identity,
and the reported baseline and Session Evidence gate states.


## Repository artifact normalization addendum

During PR #2845 merge-conflict repair, `prompt-v1.md` was normalized solely for `git diff --check`: two trailing-space bytes and one extra terminal blank-line byte were removed. No prompt text was changed. The current repository artifact is 62998 bytes, SHA-256 `48bdb99751c1a1537971c6e7109317a61cecc36d7377f63462df123919f1f894`, Git blob `8816784f2dd1e0a3901bdf43a1ca7c53aa09f4d0`. The operator-supplied executed-prompt identity remains 63001 bytes, SHA-256 `f01bda1c67c507f905855fcda4a8c46286a2becdb772155267ed11740c5c3093`; it is retained as historical input evidence, not asserted as the current file identity. Execution provenance and session ownership remain `NOT_VERIFIED`.
