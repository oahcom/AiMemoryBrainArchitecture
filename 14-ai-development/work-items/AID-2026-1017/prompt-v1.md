你已挂载实时 MCP 工具，请立即检查 ALL_TOOLS 并直接调用你的 GitHub MCP、远程节点执行 MCP（如 RMC / vm-43-ubuntu / oachom-local）与 Session Ops MCP，自行读取仓库最新源码、PR diff、CI 日志与 Issue 评论；严禁假设自己没有工具、严禁靠记忆猜测代码或凭空编造结论。

你是本赛道的逻辑主导方（设计 + 实现 + 审查口径全部由你产出）。协调方（Windows OpenCode）只做机械执行：拉 worktree、按你给的字节落盘、跑命令、推提交、发评论、打标签。下面是我刚实测的原始事实，逐字转达。

## 0. 任务与时间
- 仓库：`oahcom/AiMemoryBrainArchitecture`
- Issue：#2858 `[P0][Release Train] release_train_integration.py 非锚定正则将提交标题中的 Issue 号误判为 PR 号（今晚 22:00 必炸），叠加双基底重复合入与堆叠 PR 隐身盲区`
- 现在 2026-12-06 16:08 +08:00；发布列车今晚 22:00 CST 发车，这是硬截止。
- 目标基底：`origin/release/2026-12-06` = `2eb02d619de1c697ce58781d0fc88f802c9b85bb`（已 fetch 核验）
- `origin/main` = `40afc35eb83761aa0f64dac893198bb064542a49`
- 我已建独立 worktree：`D:\code\wt-2858`，分支 `fix/2858-anchored-pr-subject`，HEAD = 2eb02d619d，工作区干净。
- PR 目标分支将指向 `release/2026-12-06`（不是 main）。

## 1. 修改范围红线（P0-2858 赛道，方案 A 纯架构红线）
允许改：
- `scripts/ci/release_train_integration.py`
- `scripts/ci/test_release_train_integration.py`
- `.ai/work-items/` 下本任务新认领的工作项归档文件（是否必须、怎么生成，由你读仓库门禁决定）
禁止触碰：`scripts/ci/release_train.py`（#2857 独占）、`scripts/ci/claim_issue.py`、`crates/**`、`benchmarks/**`、`docs/**`。

## 2. 已核实缺陷（Issue #2858 正文与代码对照）
1. 第 8 行 `_PR_SUBJECT_RE = re.compile(r"\(#([1-9][0-9]*)\)")` 未锚定，`extract_pr_numbers_from_commits`（第 36–41 行）对整行 `finditer`，把标题中间的 Issue 号也当 PR 号；`audit_integrated_commits`（第 57–109 行）对每个编号都 `fetch_pr_meta(number)` 并强校验 `mergeCommit.oid == commit_sha`，于是 Issue 号必然 Fail-Closed 崩溃。
2. `release/2026-12-06` 真实已合入提交首行样本（事实，供你写测试用；请用 GitHub MCP 复核完整列表）：
   - `47fd1e5d35` `fix(release-train): avoid narrative verdict false-negatives (#2817) and unlock today branch on early abort (#2816) (#2838)`
   - `2d83312342` `chore(release-train): post-PR#32 stability hardening and unified lock path (#2803) (#2839)`
   - `2eb02d619d` `chore(governance): converge AID-2027-011, AID-2027-015, and AID-2026-001 manifests via NR-001 & L0 Human Proxy (#2837) (#2842)`
   - `fd968b2205` `test(bmcp-server): pin per-tool OutputSchema parity and drift negatives in RT-18 (#2836) (#2840)`
   - `e792ae45f9` `fix(ci): sync release branch to main, fix canary timeout wrapper, and retry OUTCOME_UNKNOWN (#2811, AID-2026-1015) (#2815)`
   - `87540589cb` `feat(rt-contract): converge all 20 RT gates (RT-01..RT-20) across 4 tracks (#2789)`
   - `a7834edfb0` `fix(ci): converge PR #2734 governance and hygiene debt (#2747)`
3. 双基底重复合入（#2838 已合入日间分支，同 Issue 的 #2818 仍以 main 为基底 OPEN；#2839 已合入，同改锁路径的 #2785 仍挂 ready-for-release）与堆叠 PR 隐身（#2844 的 `baseRefName` 是特性分支，列车只扫 main 与当日 release/*）缺少诊断。

## 3. 当前文件原文（`scripts/ci/release_train_integration.py`，ref 2eb02d619d，共 280 行）

```python
#!/usr/bin/env python3
"""Pure helpers for the daytime release integration branch lifecycle."""
from __future__ import annotations

import re
from typing import Any, Callable, Dict, List, Mapping, Sequence, Tuple

_PR_SUBJECT_RE = re.compile(r"\(#([1-9][0-9]*)\)")


def _is_strict_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def build_integration_protection_payload(
    required_checks: Sequence[str], *, locked: bool = False
) -> Dict[str, Any]:
    """Build the canonical protection payload for a release integration branch."""
    if not required_checks:
        raise ValueError("required_checks must not be empty")
    return {
        "required_status_checks": {
            "strict": True,
            "checks": [{"context": str(check), "app_id": 15368} for check in required_checks],
        },
        "enforce_admins": True,
        "required_pull_request_reviews": None,
        "restrictions": None,
        "required_linear_history": True,
        "allow_force_pushes": False,
        "allow_deletions": False,
        "lock_branch": bool(locked),
    }


def extract_pr_numbers_from_commits(subjects: Sequence[str]) -> List[int]:
    """Extract squash-merge PR numbers from commit subjects, preserving order."""
    numbers: List[int] = []
    for subject in subjects:
        numbers.extend(int(match.group(1)) for match in _PR_SUBJECT_RE.finditer(str(subject or "")))
    return numbers


def _commit_subject(commit: Any) -> str:
    if isinstance(commit, str):
        return commit.splitlines()[0] if commit else ""
    if isinstance(commit, Mapping):
        subject = commit.get("subject")
        if subject is not None:
            return str(subject)
        nested = commit.get("commit")
        if isinstance(nested, Mapping):
            return str(nested.get("message") or "").splitlines()[0]
    return ""


def audit_integrated_commits(
    commits: Sequence[Any],
    fetch_pr_meta: Callable[[int], Any],
    verify_evidence: Callable[[Any], Any],
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Fail-closed audit of squash commits already integrated into a release branch.

    ``fetch_pr_meta`` receives the PR number parsed from ``(#N)`` and must return
    its metadata. ``verify_evidence`` receives that metadata and may return a bool
    or ``(bool, reason)``; production callers should bind it to the strict 2/2
    AIMBA_REVIEW_EVIDENCE plus SQLite provenance verifier.
    """
    verified: List[Dict[str, Any]] = []
    unverified: List[Dict[str, Any]] = []
    for commit in commits:
        subject = _commit_subject(commit)
        numbers = extract_pr_numbers_from_commits([subject])
        if not numbers:
            unverified.append({"commit": commit, "pr_number": None, "reason": "commit subject has no (#PR) reference"})
            continue
        # Squash history is expected to be one PR per commit. Multiple references
        # are audited independently and the commit is accepted only if all pass.
        for number in numbers:
            record: Dict[str, Any] = {"commit": commit, "pr_number": number}
            try:
                meta = fetch_pr_meta(number)
                record["pr_meta"] = meta
                commit_sha = str(commit.get("sha") or "").strip() if isinstance(commit, Mapping) else ""
                merge_obj = meta.get("mergeCommit") if isinstance(meta, Mapping) else None
                merge_sha = str((merge_obj or {}).get("oid") or "").strip() if isinstance(merge_obj, Mapping) else ""
                if commit_sha and not merge_sha:
                    record["reason"] = "PR metadata is missing its squash merge commit SHA"
                    unverified.append(record)
                    continue
                if commit_sha and merge_sha != commit_sha:
                    record["reason"] = "integrated commit SHA does not match the PR squash merge commit"
                    unverified.append(record)
                    continue
                outcome = verify_evidence(meta)
                if isinstance(outcome, tuple):
                    ok = bool(outcome[0]) if outcome else False
                    reason = str(outcome[1]) if len(outcome) > 1 else "evidence rejected"
                else:
                    ok, reason = bool(outcome), "evidence rejected"
                if ok:
                    verified.append(record)
                else:
                    record["reason"] = reason
                    unverified.append(record)
            except Exception as exc:  # any lookup/verifier error is a hard audit failure
                record["reason"] = f"audit error: {exc}"
                unverified.append(record)
    return verified, unverified



def fetch_release_branch(
    fetch_refspec: Callable[[str], Any],
    verify_ref: Callable[[str], str],
    branch: str,
) -> str:
    """Fetch a release branch into an explicit remote-tracking ref and verify it."""
    ref = f"refs/remotes/origin/{branch}"
    fetch_refspec(f"refs/heads/{branch}:{ref}")
    sha = str(verify_ref(ref) or "").strip()
    if not sha:
        raise RuntimeError(f"Fetched release branch ref is missing: {ref}")
    return sha


def replay_verified_commits(
    verified: Sequence[Mapping[str, Any]],
    run_git: Callable[[Sequence[str]], Any],
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Cherry-pick audited commits in order; isolate conflicts and keep later commits eligible."""
    replayed: List[Dict[str, Any]] = []
    ejected: List[Dict[str, Any]] = []
    for item in verified:
        commit = item.get("commit")
        sha = str(commit.get("sha") or "").strip() if isinstance(commit, Mapping) else ""
        number = item.get("pr_number")
        if not sha:
            ejected.append({"number": number, "reason": "verified commit has no SHA"})
            continue
        proc = run_git([
            "-c", "user.name=aimba-release-train",
            "-c", "user.email=release-train@aimba.local",
            "cherry-pick", "--no-edit", sha,
        ])
        if getattr(proc, "returncode", 1) == 0:
            replayed.append(dict(item))
            continue
        run_git(["cherry-pick", "--abort"])
        ejected.append({
            "number": number,
            "commit": sha,
            "reason": "cherry_pick_conflict_after_main_hotfix",
        })
    return replayed, ejected

def initialize_staging_branch(
    staging_branch: str,
    main_sha: str,
    verified: Sequence[Mapping[str, Any]],
    run_git: Callable[[Sequence[str]], Any],
) -> Tuple[str, List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Always anchor staging at main; replay only commits that passed the audit."""
    checkout = run_git(["checkout", "-B", staging_branch, main_sha])
    if getattr(checkout, "returncode", 1) != 0:
        raise RuntimeError(f"Could not initialize {staging_branch} at main {main_sha}")
    replayed, ejected = replay_verified_commits(verified, run_git)
    head = run_git(["rev-parse", "HEAD"])
    if getattr(head, "returncode", 1) != 0:
        raise RuntimeError(f"Could not resolve staging HEAD for {staging_branch}")
    return str(head.stdout).strip(), replayed, ejected


def should_keep_release_branch_locked(
    branch: str,
    *,
    today_branch: str,
    next_branch: str,
    promoted_today: bool = False,
) -> bool:
    """Archive today's branch only after promotion; keep tomorrow's branch writable."""
    if branch == next_branch:
        return False
    if branch == today_branch:
        return bool(promoted_today)
    return False


def sync_release_branch_to_main(
    gh: Any,
    branch: str,
    *,
    locked: bool = False,
    base_branch: str = "main",
) -> Dict[str, Any]:
    """Safely fast-forward an unlocked release branch when it is behind main."""
    if locked:
        return {
            "branch": branch,
            "status": "skipped_locked",
            "fast_forwarded": False,
            "warning": None,
        }

    target_sha = str(gh.get_branch_sha(base_branch) or "").strip()
    if not target_sha:
        raise RuntimeError(f"Unable to resolve target SHA for {base_branch}")

    comparison = gh.compare_branches(branch, target_sha)
    if not isinstance(comparison, dict):
        raise RuntimeError(f"Invalid comparison response for branch {branch}")

    status = comparison.get("status")
    ahead_by = comparison.get("ahead_by")
    behind_by = comparison.get("behind_by")
    if not _is_strict_int(ahead_by) or not _is_strict_int(behind_by):
        raise RuntimeError(
            f"Invalid comparison counts for {branch} against {base_branch}: "
            f"ahead_by={ahead_by!r}, behind_by={behind_by!r}"
        )

    if status == "identical":
        return {
            "branch": branch,
            "status": "up_to_date",
            "fast_forwarded": False,
            "warning": None,
        }

    if status == "ahead" and behind_by == 0 and ahead_by > 0:
        gh.fast_forward_branch(branch, target_sha)
        return {
            "branch": branch,
            "status": "fast_forwarded",
            "fast_forwarded": True,
            "target_sha": target_sha,
            "warning": None,
        }

    if status == "behind" and ahead_by == 0 and behind_by > 0:
        return {
            "branch": branch,
            "status": "ahead_of_main",
            "fast_forwarded": False,
            "warning": None,
        }

    if status == "diverged" or (
        ahead_by > 0
        and behind_by > 0
    ):
        warning = (
            f"{branch} diverged from {base_branch} "
            f"(ahead_by={ahead_by}, behind_by={behind_by}); "
            "manual/train reconciliation is required; no force-push attempted"
        )
        return {
            "branch": branch,
            "status": "diverged_warning",
            "fast_forwarded": False,
            "warning": warning,
        }

    raise RuntimeError(
        f"Unexpected comparison state for {branch} against {base_branch}: "
        f"status={status!r}, ahead_by={ahead_by!r}, behind_by={behind_by!r}"
    )


def retarget_open_prs(gh: Any, old_base: str, new_base: str) -> List[int]:
    """Retarget every remaining open PR from one base branch to another."""
    if old_base == new_base:
        return []
    prs = gh.list_open_prs_by_base(old_base)
    retargeted: List[int] = []
    for pr in prs:
        number = int(pr["number"] if isinstance(pr, Mapping) else pr)
        gh.retarget_pr_base(number, new_base)
        retargeted.append(number)
    return retargeted
```

现有测试文件 `scripts/ci/test_release_train_integration.py` = 32613 字节，含 5 个 TestCase 类（`IntegrationProtectionTests`、`IntegrationWatchdogTests`、`ReleaseTrainLockLifecycleTests`、`LocalGitReplayTests` 等），已有 28 个 test 方法，其中 `test_extract_pr_numbers_preserves_commit_order` 现在断言 `["fix one (#12)", "docs (#34) and cherry-pick (#35)", "no PR reference"] -> [12, 34, 35]`，**这条断言与新语义直接冲突**（`(#35)` 不在行尾；`"docs (#34) and cherry-pick"` 中间那个也不该取）。请你读全文件后给出这条测试的处置（改写还是删除，及改写后的断言）。

## 4. 你要产出的东西（本轮，一次性给全）

### 4.1 设计说明（先讲因果链，再讲代码）
- 每处改动：原逻辑作用 → 缺陷根因 → 新逻辑为何根治 → 对既有调用方（`scripts/ci/release_train.py` 等，请你用 MCP 读出全部调用点并列出）的影响与兼容性。若语义从「一行多号」变成「行尾唯一号」，必须显式说明 `audit_integrated_commits` 的记录结构、`verified`/`unverified` 计数与下游消费方是否会变，以及你如何保持 Fail-Closed 不被削弱。

### 4.2 完整可用代码
- 用**完整函数体**给出改动（不要 `...` 省略），标注插入位置（在第几行之后 / 替换哪个函数整体）。
- 新增两个纯函数（命名、签名、返回结构由你定，但要说明为什么这样设计）：
  a) 重复 Issue 覆盖检测：开放 PR vs 已集成提交的 `superseded-by-integration` 诊断；
  b) 非标准堆叠基底检测：`baseRefName` 既非 `main` 也非当日 `release/YYYY-MM-DD` 的诊断报告。
  两者都必须是纯函数（无网络、无 git 调用），输入为已取好的数据结构，输出为可 JSON 序列化的报告；并对缺字段/类型错做 Fail-Closed 处理。说明它们将来在 `release_train.py --preflight` 里怎么被调用（但本轮不改那个文件）。

### 4.3 单元测试
- 给出可直接追加到 `test_release_train_integration.py` 的完整测试类（含 import 变更行）。
- 必须覆盖：真实 `release/2026-12-06` 七条提交标题（上文第 2 节原文）、行尾无 PR 号、行尾 PR 号带尾部空格/标点、`(#2811, AID-2026-1015) (#2815)` 这类噪声、双号标题只取末号、同一提交含 Issue 号时不再误调 `fetch_pr_meta`、以及两个新函数的正例/反例/畸形输入。
- 说明如何做变异验证（把正则改回非锚定后哪条断言必须变红）。

### 4.4 我该执行的命令序列
- 我这边是 Windows PowerShell（禁 WSL、禁 cmd/.bat）。给出：落盘方式、`python -X utf8 -m pytest`/`unittest` 具体命令、`ruff`/`black`（若仓库用）、提交信息（符合仓库 Conventional Commits + 必带 `(#PR)` 由 GitHub 追加，不要自己写）、以及是否需要 `.ai/work-items` 归档文件（要的话给出完整文件内容与路径）。

### 4.5 后续合规件
- 从仓库 `.github/workflows/` 里读出 `Session Evidence` 的 11 字段 `AIMBA_REVIEW_EVIDENCE` 单行凭证格式，给出填写模板（用占位符），并说明它绑定的是 `head_sha` 还是 `mergeCommit`。
- 确认 6 项必选 check 在本仓库的准确 job 名称（我用 `gh pr checks` 只看到 `BMCP conformance suite (hard gate)`、`GOV-DOC-001 structural checks`、`Test reachability`、`Repository hygiene (hard gate)` 等，没看到 `rust-workspace-test`/`rt-gates`/`crate-layering`），给出准确名称与你判断的依据（workflow 文件原文路径+行号）。

## 5. 硬约束
1. 不触碰黑名单路径；不直接合并 main；终点是 `ready-for-release` 标签。
2. 所有结论必须来自你经 MCP 读到的原文或我给出的实测事实，禁止猜测。
3. 一轮一条指令、一次给全；不要给「若 A 则 B」的条件指令。
4. 输出用中文，代码与命令保留原文。
