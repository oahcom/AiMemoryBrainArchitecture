# AID-2027-047 Prompt v1

## 任务目标

为 oahcom/AiMemoryBrainArchitecture 的 PR #2884（Issue #2857）补齐 P0-2857-A2 Work Item 证据链，消除 Session Evidence Gate 因缺少 Work Item ID 声明而产生的失败。独立读取 GitHub 当前 PR head、base、CI job 日志、工作项 schema、现有 AID 目录、claim refs 和所有 open PR 正文；不得把用户提供的状态快照当作当前事实。

## 执行要求

1. 选择一个不小于 AID-2027-020 且唯一未占用的编号。检查目标分支的 work-items 目录、所有 open PR 的 Work Item ID 声明以及 refs/heads/aid-claims 下的权威 claim refs。编号冲突时不得复用。
2. 按仓库当前 schema 新增该 Work Item 的 manifest.yaml、prompt-v1.md 和 session-evidence.md。manifest 必须记录真实 repository、base branch、base commit、prompt 文件路径、SHA-256、字节数、Git blob SHA、scope、evidence、documentation 和 session_evidence。
3. session_evidence 必须记录真实会话 conversation:6b1517ba-cb90-83ec-83eb-04fa741e3cc2，issue_refs 必须包含 #2857。executed_prompt_provenance 和 session_reference_status 必须反映实际可验证状态。
4. prompt_sha256、prompt_bytes 和 prompt_file_blob_sha 必须由实际 prompt-v1.md 字节计算，不得估算。提交前可用 git hash-object 计算 Git blob SHA，并在提交后从 GitHub 读取 blob 再核对。
5. 在 PR #2884 正文的字段块中添加独立字段：- Work Item ID: AID-2027-047。不得仅在 issue mapping 表中写入编号。
6. 读取 Work item ID claim 与 Session Evidence 的实际 job 日志。区分真实 gate verdict 和自测中的预期负向用例；如 claim gate 要求 create-only claim ref，必须先验证编号唯一并建立绑定到 PR #2884 的有效 claim。
7. 如 INDEX.md 的仓库规范或 renderer/check 要求新增行，则同步运行 scripts/render_work_item_index.py --write，并在范围声明中说明依据。
8. 只修改获准的 Work Item 目录、必要的 Work Item INDEX.md 和 PR #2884 正文。不得修改 crates/**、benchmarks/**、scripts/ci/release_train_integration.py、scripts/ci/check_release_train_drift.py、00-governance/**、.github/** 或 scripts/ci/config/main-required-contexts.json；不得 revert，不得合并 PR。

## 核验基线

- Repository: oahcom/AiMemoryBrainArchitecture
- Pull request: #2884
- Related issue: #2857
- Base branch: release/2026-12-06
- Verified base commit: 8f72263e960dc8bb8272cc297d2d6e3567e1c9ea
- Verified PR head before this evidence-only update: 575ddf3212b0b5757b9f97cfbbecb88ddc8f4aa0
- Work Item ID: AID-2027-047
- Session: conversation:6b1517ba-cb90-83ec-83eb-04fa741e3cc2

## 验收条件

- 编号在目录、open PR 声明和 claim refs 中无冲突，并且 claim ref 绑定 PR #2884 与正确 head branch。
- manifest 通过当前 work-item manifest schema 与 session evidence 检查。
- prompt SHA-256、字节数、Git blob SHA 与提交后的实际字节完全一致。
- session evidence 文件包含非空的 Session role / use case、Actual AI input、AI-visible output 三个必需部分，并且 issue_refs 指向 #2857。
- PR 正文字段块明确包含 Work Item ID。
- Session Evidence Gate 与 Work item ID claim 的最终 CI 结果按 job 名称、状态和 run id 如实记录；未完成的检查不得声称通过。
- 记录 git diff --stat、实际退出码、测试结果、复杂度和六问自检。保持 PR open，不执行 merge。