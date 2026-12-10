主控派活（#3857 打包交付 + 本地门禁 + 推分支 + 建 PR）：
RMC 已恢复！请立刻在 `oachom-local` 上接管 `/tmp/wt-ft-3857`（分支 `feat/fast-track-3857`），完成以下交付闭环（主脑绝不代劳）：
1. 核对 `/tmp/wt-ft-3857` 中已有 5 个实现/测试/Workflow 文件（无 `__init__.py`），确认 `PYTHONPATH=. python3 -m unittest discover -s tests/ci/fast_track -p "test_*.py" -v` 全绿（23/23）。
2. 为 `#3857` 补齐合规的 `14-ai-development/work-items/AID-2027-502/{manifest.yaml,prompt-v1.md,session-evidence.md}`（格式严格对齐 `/tmp/wt-issue-3856-track1/14-ai-development/work-items/AID-2027-911/` 中已通过 `check_work_item_manifest_schema.py --workspace --strict` 与 `check_work_item_documentation_links.py` 的完整 schema 字段！`- Related issue(s)` 包含 `#1873` (`LEGACY_UNDECLARED | N/A`) 与 `#3857` (`PR_BOUND`)）。
3. 实跑全部本地门禁并确保 0 违规：
   - `python3 scripts/ci/check_work_item_manifest_schema.py --workspace --strict`
   - `python3 scripts/ci/check_work_item_documentation_links.py --baseline 88ec0983d2d39b085fe346dda07566c610d26a84`
   - `python3 scripts/check_document_management.py --require-changed 88ec0983d2d39b085fe346dda07566c610d26a84`（确认新增文件 0 报错）
   - 若 `session_evidence.validate` 需要环境变量（如 `GITHUB_REPOSITORY=oahcom/AiMemoryBrainArchitecture`），按仓库脚本要求实跑验证。
4. Commit 并推送 `feat/fast-track-3857` 到 `origin`（注意：若 WSL git 报 `schannel` 错误，加 `-c http.sslBackend=gnutls` 或调用 Windows `git.exe` 推送）。
5. 调用 Windows `"/mnt/c/Program Files/GitHub CLI/gh.exe" pr create --repo oahcom/AiMemoryBrainArchitecture --base release/2026-12-10 --head feat/fast-track-3857 ...` 创建 PR（正文含 `Refs #3855`、`Closes #3857`、`- AI-assisted work: YES`、`- Work Item ID: AID-2027-502`、`- Related issue(s): #1873, #3857`）。
6. 建 PR 后立刻返回 PR 编号、URL、40 位 `head_sha` 与门禁退出码。不要等待人工确认！
