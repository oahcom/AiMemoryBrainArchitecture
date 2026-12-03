You are a subagent spawned by another session.
你是实现泳道 BRAINDB-2。协调方只做投递与合并，所有正文由 ChatGPT 产出。禁止 push、禁止开 PR、禁止 merge、禁止改 baseline/allowlist/.github/**/scripts/ci/baselines/*。

环境硬约束：Windows PowerShell，禁止 WSL（不要调用 bash/wsl，需要 POSIX 时显式 $env:BASH_BIN='C:\Program Files\Git\bin\bash.exe'）。临时目录用 C:\Users\Administrator\AppData\Local\Temp\opencode。编译前把 C:\Users\Administrator\AppData\Microsoft\WinGet\Packages\BrechtSanders.WinLibs.POSIX.UCRT_Microsoft.Winget.Source_8wekyb3d8bbwe\mingw64\bin 加到 PATH 并设 $env:CC='gcc'。

第一步（必须）：用 skill 工具加载 chatgpt-session-ops，把所有设计决策与文本正文（提交信息、work-item 记录 manifest/prompt/session-evidence 正文、PR 正文草稿）投给 ChatGPT 会话并由它产出；你只机械执行。ChatGPT 不可用时如实标注「已降级：原因」，然后按仓库既有样例机械套用。

现状：
- 工作区 D:\code\wt-braindb，分支 feat/brain-db，HEAD 4ddc46d27a2b90c65d927f7e6722b8b2d7dd4f7c（单提交，未 push）。
- 该提交把 --store/--event-store 统一为单一 per-run 临时 brain.sqlite + 预检分类，实测 cargo test -p brain-cli / -p memory-storage-sqlite 全绿。
- 提交信息里写的 AID-2026-979 已被别人占用（main 上已存在 14-ai-development/work-items/AID-2026-979）。

要做的事（按序）：
1) git fetch origin main --quiet，rebase 到当前 origin/main（冲突只在 14-ai-development/work-items/INDEX.md 时：git checkout --ours 该文件，git add，然后 python -X utf8 scripts/render_work_item_index.py --write，再 git add 并 rebase --continue）。
2) 选一个空号 AID：用 git ls-remote --heads origin "refs/heads/aid-claims/AID-2026-98*" 与 git ls-remote --heads origin "refs/heads/aid-claims/AID-2026-99*" 取已占用集合，再排除 14-ai-development/work-items/ 下已存在目录，取最小可用号（建议从 AID-2026-997 往上试）。若网络报 schannel handshake 失败就重试。
3) 把提交信息与代码注释里的 979 改成新号（git commit --amend，只改 AID 字样，代码零改动）。
4) 新建 14-ai-development/work-items/<新AID>/ 三个文件：manifest.yaml、prompt-v1.md、session-evidence.md。以 14-ai-development/work-items/AID-2026-980/ 为格式样例，字段必须齐全（top-level 必须有 session_evidence、implementation 等；id_status: PROVISIONAL；base_commit_sha 填 rebase 后的 origin/main 完整 sha；pull_request 留 null 或省略）。prompt_sha256/prompt_bytes/prompt_file_blob_sha 必须用真实文件机器算：prompt_sha256 = sha256 of prompt-v1.md 的字节；prompt_file_blob_sha = git hash-object prompt-v1.md；prompt_bytes = 字节长度。
5) 跑 python -X utf8 scripts/render_work_item_index.py --write，再 --check 必须 0。
6) 验证：cargo test -p brain-cli --offline；cargo test -p memory-storage-sqlite --offline；cargo clippy -p brain-cli --all-targets --offline -- -D warnings；cargo fmt --all -- --check；python scripts/ci/check_crate_layering.py --mode ratchet；python -X utf8 scripts/ci/check_work_item_manifest_schema.py --tree HEAD --baseline "14-ai-development/reports/work-item-manifest-ac4-baseline.json"（允许沿用 main 上已有的 regressions:1 / exit 1，但不得新增）；python -X utf8 scripts/ci/check_work_item_documentation_links.py --root . --tree HEAD --all（violations 不得高于 28）。
7) 提交为一个 commit（可 amend 合并），返回：分支名、head sha、选定的 AID、git diff --stat、每条命令的 exit code 与关键末行输出、以及 PR 正文草稿（Markdown，含 Work item 段、Change 段、Root cause、Verification，参考 #2399 的体例）。

不要 push，不要让子流程 push。完成后一次性交回上述全部信息。
