# AID-2027-064: Remove legacy 2-arg _exec_members compatibility branch and normalize null PR metadata

## 中文工程提示词摘要

针对 `oahcom/AiMemoryBrainArchitecture` 仓库（基线分支 `release/2026-12-06`，基线提交 `8f72263e960dc8bb8272cc297d2d6e3567e1c9ea`）执行 merge-group 候选执行器隔离硬化与测试迁移任务：
1. `scripts/governance/merge_group/candidate.py`：移除 `_exec_members` 中的双参数旧版兼容分支（强制要求 `repo_dir`/`base_sha`/`head_sha` 隔离上下文，缺失或空串直接返回退出码 2），并将隔离分支中 `PR_NUMBER` 与 `PR_BODY` 的 `None` 值规范化为空字符串。
2. `tests/merge_group/test_candidate.py`：将 6 个 `_exec_members` 测试从 `candidate.subprocess.run` + 双参数调用迁移为 `candidate_isolation.run_isolated_candidate` + 5 参数隔离调用，并新增 `test_missing_isolation_context_returns_two` 与 `test_null_member_body_normalizes_to_empty_string`。
3. 按工作项治理规范完成 `AID-2027-064` 的提示词存证、会话证据、清单注册与索引更新。

## English Engineering Prompt Summary

Execute merge-group candidate isolation hardening and test migration for `oahcom/AiMemoryBrainArchitecture` (base branch `release/2026-12-06`, base commit `8f72263e960dc8bb8272cc297d2d6e3567e1c9ea`):
1. `scripts/governance/merge_group/candidate.py`: remove the legacy 2-arg `_exec_members` compatibility branch (require `repo_dir`/`base_sha`/`head_sha` isolation context and return exit code 2 when missing or empty), and normalize `None` values of `PR_NUMBER` and `PR_BODY` to empty strings in the isolated branch.
2. `tests/merge_group/test_candidate.py`: migrate the 6 `_exec_members` tests from `candidate.subprocess.run` + 2-arg calls to `candidate_isolation.run_isolated_candidate` + 5-arg isolated calls, and add `test_missing_isolation_context_returns_two` and `test_null_member_body_normalizes_to_empty_string`.
3. Register `AID-2027-064` with verified prompt provenance, session evidence, manifest metadata, and synchronized work-item index.
