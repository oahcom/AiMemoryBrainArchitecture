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
        - "14-ai-development/work-items/AID-2026-464/manifest.yaml"
        - "#1789"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "本文件用于归档实施会话收到的五段提示词；提示词全文由执行方按投递顺序拼接，提示词来源及字节级来源链尚未独立验证。"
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
    canonical_scope: "AID-2026-464 的提示词归档：投递给实施会话的五段提示词全文"
    canonical_scope_id: "ai-development/aid-2026-464-prompt-archive"
    canonical_scope_keywords:
      - "AID-2026-464"
      - "prompt"
      - "prompt-archive"
      - "implementation-session"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---

# Prompt Archive — AID-2026-464

This archive is intended to contain the five prompt segments delivered to the implementation session. The executor will concatenate the delivered prompt text verbatim, preserving the delivery order p1 through p5. Delivery p1 contains the materials package and implementation specification; deliveries p2 through p4 contain test-fixture repairs; delivery p5 contains the baseline additions and Issue body. This provenance note describes the archive assembly and does not claim independent verification of the prompt source bytes.

<!-- ARCHIVED DELIVERIES BELOW -->

### Delivery p1.txt

`````text
你就是 oahcom/AiMemoryBrainArchitecture 的架构作者。下面给出全部事实材料，你**逐字产出**四个文件的完整内容，不要提问、不要解释、不要复述材料、不要输出「我无法验证」之类的话（验证由执行方做，你只出代码）。

## 输出格式（必须遵守）

每个文件一个分段，严格按以下格式，分段之间不要有别的内容：

===FILE=== scripts/ci/check_claim_authority_drift.py
（完整文件内容，不要围栏）
===FILE=== scripts/ci/test_check_claim_authority_drift.py
（完整文件内容）
===FILE=== scripts/ci/baselines/claim-authority-drift.txt
（完整文件内容）
===FILE=== .github/workflows/claim-authority-drift.yml
（完整文件内容）
===END===

要求：四个分段必须齐全，内容必须可直接落盘运行。不要省略任何一行，不要写「...」。

## 背景：要修的缺陷（DUAL-AUTHORITY 漂移）

仓库里同一个 work item claim 的真值被两套权威各存一份，但没有任何检查器断言二者一致：

- 权威 A：`refs/heads/aid-claims/<AID>` 分支，其 tip commit 内含 `scripts/ci/aid-claims/records/<AID>.yaml`。由 `scripts/ci/claim_work_item_id.py` 写（create-only POST /git/refs），由 `scripts/ci/check_work_item_claims.py` 读。
- 权威 B：`refs/heads/work-item-claims` 分支上的 `14-ai-development/work-items/registry/work-item-claims.yaml`（schema_version: 2）。由 `scripts/ci/claim_work_item.py` 写，由 `scripts/ci/check_work_item_uniqueness.py` 读。
- PR #1733（main tip 58668e08f）加了 A→B 的投影写入（saga），但没有任何检查器比对两边对同一个 id 的结论。A 投影失败、手工补录、并发 claim 都会让两边永久分叉，而两道既有门禁各自 PASS。

你的交付物是一个新检查器 `scripts/ci/check_claim_authority_drift.py` + 自测 + 基线 + workflow，把「A 与 B 对同一 id 的结论一致」变成可 required 的门禁。

## A 记录的真实格式（`scripts/ci/aid-claims/records/<AID>.yaml` 逐字样例）

示例（AID-2026-424，A 分支 tip 上的真实内容）：

````yaml
schema_version: 1
work_item_id: AID-2026-424
status: CLAIMED

claim:
  principal: oahcom
  actor: oahcom
  issue_number: 1521
  pull_request_number: null
  source_branch: feat/2026-11-29-stage0-identity-consistency
  created_at: "2026-11-30T03:27:23Z"
  expires_at: "2026-12-14T03:27:23Z"
  nonce: "51ce305cd8ec7eb6c78dd8ac37061920"

target:
  manifest_path: 14-ai-development/work-items/AID-2026-424/manifest.yaml

provenance:
  kind: live_claim
  claim_commit: SELF
  claim_commit_derivation: ref_object_sha
````

`schema.yaml`（`scripts/ci/aid-claims/schema.yaml`，逐字）定义了 A 侧语义：

````yaml
# AID claim policy — create-only git refs (single source of occupancy)
#
# Authority: reply-6b0a78a3-173051.md (p76), section 1-2. This file is policy
# only. It never records a claim; a claim exists only when
# refs/heads/aid-claims/<work_item_id> exists.
#
# Records are not committed to main. One immutable file per claimed id lives
# inside the commit the claim ref points to, at
# scripts/ci/aid-claims/records/<work_item_id>.yaml. A copy on main is never
# authoritative. Events are append-only refs
# refs/heads/aid-claim-events/<work_item_id>/<event_id>, each pointing to an
# immutable commit that contains
# scripts/ci/aid-claims/events/<work_item_id>/<event_id>.yaml; an event never
# rewrites the initial claim record.
schema_version: 1

work_item_id_pattern: '^AID-[0-9]{4}-[0-9]{3}$'

claim_ref_prefix: refs/heads/aid-claims/
event_ref_prefix: refs/heads/aid-claim-events/
candidate_ref_prefix: refs/heads/aid-claim-candidates/

record_path_template: scripts/ci/aid-claims/records/{work_item_id}.yaml
event_path_template: scripts/ci/aid-claims/events/{work_item_id}/{event_id}.yaml

# The only atomic primitive: POST /git/refs on the claim ref. 201 means the
# caller owns the id; 409/422 means somebody else already created it. No other
# mechanism (file lock, Contents API If-Match, ref update, PR concurrency) is
# accepted as an occupancy decision.
atomic_primitive:
  method: POST
  endpoint: /git/refs
  success_status: 201
  conflict_statuses: [409, 422]
  on_conflict: READ_ONLY  # read the existing ref; never rewrite, overwrite or delete

# Every status is a permanent tombstone. None of them releases the id.
statuses:
  CLAIMED: "ref exists, claim valid, no terminal condition observed"
  MERGED: "exactly one manifest with this id and manifest_path exists on main"
  ABANDONED: "the bound pull request closed unmerged, or the principal abandoned it"
  EXPIRED: "expires_at passed with no open associated pull request"
terminal_statuses: [MERGED, ABANDONED, EXPIRED]
reusable_statuses: []   # by decision: an id is never reissued

claim:
  required:
    - work_item_id
    - status
    - principal
    - actor
    - created_at
    - expires_at
    - nonce
    - manifest_path
  # principal is the authenticated GitHub identity that created the ref; actor
  # is the identity that performed the call. Neither may be supplied by the
  # caller as free text and then trusted.
  identity_source: authenticated_api_user
  default_lease_days: 14
  # The record lives inside the commit the claim ref points to, so it cannot
  # contain that commit's own SHA. The literal value SELF is resolved by the
  # checker to the ref's object SHA; any other literal must equal it.
  claim_commit_sentinel: SELF

# Status is a projection of the initial claim plus append-only events plus
# GitHub-verifiable state. A hand-edited status field never decides anything.
events:
  required: [work_item_id, event_type, actor, created_at, reason, related_pr, claim_ref_sha]
  types: [RENEWED, PR_BOUND, ABANDONED, EXPIRED]
  append_only: true

checks:
  name: Work item ID claim
  fail_closed: true
  exit_codes:
    0: CLAIM_VALID
    1: UNCLAIMED_ID or CLAIM_INVALID
    2: INCOMPLETE
````

要点：A 记录 `status` 只有 CLAIMED（现场调查：28 个 A ref 全部是 CLAIMED）；`claim.pull_request_number` 在 claim 创建时通常为 null（PR 尚未建立），A 侧 PR 绑定可能为空 → **空绑定不算漂移，只有 A 绑定了非空 PR 且与 B 不同才算**。`target.manifest_path` 是 A 侧的 work-item 路径。

## B ledger 的真实格式（逐字片段）

文件头：

````yaml
schema_version: 2
registry:
  repository: oahcom/AiMemoryBrainArchitecture
  canonical_branch: work-item-claims
  canonical_path: 14-ai-development/work-items/registry/work-item-claims.yaml
  policy: atomic-single-owner
  created_at: '2026-11-28T04:53:18Z'
  updated_at: '2026-11-30T08:34:43Z'
claims:
- work_item_id: AID-2026-001
  status: MERGED
  repository: oahcom/AiMemoryBrainArchitecture
  pull_request: 42
  owner_work_item: AID-2026-001
  claimed_at: '2026-11-18T03:17:34+08:00'
  updated_at: '2026-11-18T03:17:34+08:00'
  expires_at: null
  head_sha: null
  merge_commit_sha: 43b76350a7d654b3d0a3602c51ae7ddce7c81af1
  reservation:
    method: migration
    ref: null
    ref_commit_sha: null
  evidence:
  - type: pull-request
    reference: https://github.com/oahcom/AiMemoryBrainArchitecture/pull/42
    description: Merged work item; first adding commit 43b76350a on origin/main
  history: []
- work_item_id: AID-2026-002
  status: MERGED
````

现役行与墓碑行：

````yaml
- work_item_id: AID-2026-406
  status: ABANDONED
  repository: oahcom/AiMemoryBrainArchitecture
  pull_request: 1648
  owner_work_item: AID-2026-406
  claimed_at: '2026-11-29T07:13:52Z'
  updated_at: '2026-11-29T08:00:05Z'
  expires_at: null
  head_sha: null
  merge_commit_sha: null
  reservation:
    method: git-ref
    ref: refs/heads/work-item-claims
    ref_commit_sha: null
  evidence:
  - type: pull-request
    reference: https://github.com/oahcom/AiMemoryBrainArchitecture/pull/1648
    description: Authoritative claim request; pull request attached after the claim was created
  history: []
- work_item_id: AID-2026-424
  status: CLAIMED
  repository: oahcom/AiMemoryBrainArchitecture
  pull_request: 1770
  owner_work_item: AID-2026-424
  claimed_at: '2026-11-30T08:16:32Z'
  updated_at: '2026-11-30T08:16:32Z'
  expires_at: '2026-12-14T08:16:32Z'
  head_sha: null
  merge_commit_sha: null
  reservation:
    method: git-ref
    ref: refs/heads/work-item-claims
    ref_commit_sha: null
  evidence:
  - type: pull-request
    reference: https://github.com/oahcom/AiMemoryBrainArchitecture/pull/1770
    description: Authoritative claim request
  history: []
````

要点：B 行字段 `work_item_id / status / repository / pull_request / owner_work_item / claimed_at / updated_at / expires_at / head_sha / merge_commit_sha / reservation{method,ref,ref_commit_sha} / evidence[] / history[]`。B 没有 `manifest_path` 字段，B 的 work-item 路径只能由 `owner_work_item` 推出：`14-ai-development/work-items/<owner_work_item>/manifest.yaml`。B 的 status 取值现状：CLAIMED / MERGED / ABANDONED（schema 允许 EXPIRED）。墓碑 = MERGED / ABANDONED / EXPIRED；活跃态 = 其余（当前即 CLAIMED）。

## 现网事实（2026-11-30T08:40Z 实测，供你写基线与默认参数）

- A ref 28 个，B 行 225 行，交集 22。
- 只在 A（B 缺行）：425, 428, 441, 444, 445（全是今天 03:27Z–08:3xZ 新建的 A claim，投影尚未落地 → 这是 saga 的**在途**状态，不是永久漂移）。
- 只在 B 且活跃：32 条，全部 CLAIMED，全部是 #1733 之前的遗留占位（reservation.method: migration）：AID-2026-034, AID-2026-262, AID-2026-263, AID-2026-313, AID-2026-336, AID-2026-350, AID-2026-356, AID-2026-357, AID-2026-383, AID-2026-384, AID-2026-385, AID-2026-386, AID-2026-387, AID-2026-388, AID-2026-396, AID-2026-402, AID-2026-404, AID-2026-408, AID-2026-410, AID-2026-411, AID-2026-413, AID-2026-414, AID-2026-415, AID-2026-416, AID-2026-417, AID-2026-418, AID-2026-419, AID-2026-420, AID-2026-421, AID-2026-422, AID-2026-423, AID-2026-426
- 两边都有但 status 不同：AID-2026-406（A=CLAIMED，B=ABANDONED，见上面的逐字行）。
- 两边都有但 PR 绑定不同：0 条（A 侧 PR 全为 null）。
- 两边都有但 work-item 路径不同：0 条。

**这两个事实决定了门禁必须能在今天的 main 上是绿的**（否则任何 PR 都永远红，检查器不可能被 required）：

1. 「只在 A」在 claim 刚创建、投影还没落地时是正常在途状态。所以：A-only 且 A 记录 `claim.created_at` 距 `now` 不超过宽限期（默认 6 小时，`--grace-hours` 可调，`--now` 可注入测试时间）→ 记为 `IN_FLIGHT`，打印但不构成 VIOLATION；超过宽限期仍未投影 → `A_ONLY` VIOLATION（这正是 #1733 投影永久失败的症状）。
2. 其余已知历史漂移必须由一个**基线文件**吸收，且基线是棘轮：出现基线外的新漂移 → exit 1；基线里的条目已经不再漂移 → 只打印 `BASELINE_STALE <line>`，**exit 仍为 0**（因为 A-only 会被别人修好、B 行会被别人补上，这类清除不由本 PR 负责；这与 `scripts/ci/gate_ratchet.py` 的 stale=1 语义不同，属有意选择，请在脚本 docstring 里写清理由）。

## 检查器规格（必须逐条实现）

路径 `scripts/ci/check_claim_authority_drift.py`，无第三方依赖除 `yaml`（PyYAML 6.0.2，仓库已用它）。

CLI：

```
python scripts/ci/check_claim_authority_drift.py
    [--claims-ref-prefix refs/remotes/origin/aid-claims]
    [--ledger-ref refs/remotes/origin/work-item-claims]
    [--ledger-path 14-ai-development/work-items/registry/work-item-claims.yaml]
    [--records-dir scripts/ci/aid-claims/records]
    [--baseline scripts/ci/baselines/claim-authority-drift.txt]
    [--grace-hours 6]
    [--now YYYY-MM-DDTHH:MM:SSZ]
    [--offline]
    [--format text|schema]
```

行为：

1. 读 A：`git for-each-ref --format=%(refname)` 列出 `<claims-ref-prefix>/*`，对每个 ref 取 id（最后一段），`git show <ref>:<records-dir>/<id>.yaml` 解析。**不得用 GitHub REST**（配额与速率问题），只用 git 命令。
2. 读 B：`git show <ledger-ref>:<ledger-path>` 解析为 dict，取 `claims` list。
3. 计算四类差异，每条打印一行，格式固定（这一行就是身份，基线按它匹配）：
   - `A_ONLY <id>` — 只在 A
   - `B_ONLY_ACTIVE <id> <status>` — 只在 B 且 status 非墓碑
   - `STATUS_MISMATCH <id> claim=<A.status> ledger=<B.status>`
   - `BINDING_MISMATCH <id> pr claim=<A 值或 null> ledger=<B 值或 null>` / `BINDING_MISMATCH <id> work_item claim=<A.target.manifest_path> ledger=<由 owner_work_item 推出的路径>`
   `A_ONLY` 在宽限期内输出 `IN_FLIGHT <id> created_at=<ts> age_hours=<n>` 且不计入 violation。
4. 基线条目匹配只看 **kind + id**（`A_ONLY AID-2026-425`、`B_ONLY_ACTIVE AID-2026-034`、`STATUS_MISMATCH AID-2026-406`），字段差异不影响匹配（否则 B 的 status 一变基线就失效）。
5. fail-closed：git 读不到 ref/对象、YAML 不可解析、ledger 顶层结构不是 dict 或 `claims` 不是 list、A 记录缺必填字段（`work_item_id`、`status`、`claim.principal`、`claim.actor`、`claim.created_at`、`claim.expires_at`、`claim.nonce`、`target.manifest_path`）、`work_item_id` 与 ref 名不符、同 id 在 ledger 出现多行 → `INCOMPLETE`，exit 2，打印具体原因，**绝不 PASS**。
6. 退出码：0 PASS / 1 VIOLATION / 2 INCOMPLETE，与仓库其余检查器一致。最后一行必须是 `CLAIM-AUTHORITY-DRIFT: PASS` / `: VIOLATION` / `: INCOMPLETE`（workflow 会 grep 这个前缀）。
7. `--offline`：完全不触网。A 从本地 checkout 的 `<records-dir>/*.yaml` 读（目录不存在 = 本地没有 A 记录，空集合，合法）；B 从本地 `<ledger-path>` 文件读（文件不存在 → INCOMPLETE exit 2）。offline 下 `IN_FLIGHT` 判定照旧。
8. `--format schema`：额外输出一行 JSON（单行），字段至少 `verdict / a_count / b_count / in_flight / violations / baselined / baseline_stale / counts_by_kind`。默认 text。
9. 全部输出英文（仓库 CI 都是英文）；注释用英文、解释「为什么」而不是「做什么」，风格对齐下面的 `check_branch_freshness.py`。只用标准库 + yaml；兼容 Python 3.12/3.13；Windows 与 Linux 都能跑（不要用 POSIX-only 调用、不要 os.fork、不要 shell=True）。

**风格样例**（`scripts/ci/check_branch_freshness.py` 逐字，照它的语气写 docstring / 打印 / 退出码处理）：

````python
#!/usr/bin/env python3
"""Stale-branch gate (#719).

A pull request's diff is computed from `merge-base(base, head)` to `head`. When
the branch is old, that diff is wrong in both directions at once and it does not
say so: files `main` changed after the merge base appear as if the PR changed
them, and files `main` added after the merge base do not appear at all, so a PR
that re-implements one reads as "adds it for the first time".

The diff cannot report its own staleness. The commit graph can:

    git merge-base --is-ancestor BASE HEAD    -> 0 means head contains all of base

When that is false the branch is behind, and the increment it shows is not the
increment merging it would produce. This gate fails that case only for the path
classes #719 names -- governance documents, bilingual mirrors, `crates/*/src` --
because a stale typo fix is tolerable and a stale issuer allowlist is not.

    BASE_SHA=<sha> HEAD_SHA=<sha> python3 scripts/ci/check_branch_freshness.py

Exit: 0 fresh or stale-but-tolerable, 1 stale on a guarded path, 2 cannot decide.
2 is never 0: a gate that cannot read the graph must not certify the branch.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

# Normative roots come from the bilingual gate, so "governed" means one thing in
# this repository. A second hand-kept list is how 08-protocols stopped existing.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from check_bilingual_docs import NORMATIVE_ROOTS  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
# #719 names three classes. Only governance documents and bilingual mirrors are
# here as directories; code is matched by shape below, since `crates/*/src` is
# every crate and no fixed prefix.
GUARDED_ROOTS = tuple(sorted(NORMATIVE_ROOTS)) + ("docs/en", "docs/zh-CN")
GUARDED_CODE_ROOT = "crates/"
GUARDED_CODE_INFIX = "/src/"


def git(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=REPO_ROOT,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
    )


def names(raw: str) -> set[str]:
    """NUL-separated path list. Splitting on whitespace would let
    `00-governance/new policy.md` escape classification."""
    return {p for p in raw.split("\0") if p}


def is_guarded(path: str) -> bool:
    if any(path == root or path.startswith(root + "/") for root in GUARDED_ROOTS):
        return True
    return path.startswith(GUARDED_CODE_ROOT) and GUARDED_CODE_INFIX in path


def undecidable(reason: str) -> int:
    print(f"::error::branch freshness cannot be determined: {reason}")
    return 2


def main() -> int:
    base = os.environ.get("BASE_SHA", "").strip()
    head = os.environ.get("HEAD_SHA", "").strip()
    if not base or not head:
        return undecidable("BASE_SHA and HEAD_SHA are both required")

    ancestor = git("merge-base", "--is-ancestor", base, head)
    if ancestor.returncode == 0:
        print(f"fresh: {base[:9]} is an ancestor of {head[:9]}")
        return 0
    # 1 is the answer "not an ancestor". Anything else -- 128 for an unknown
    # object, 129 for bad usage, a missing git -- is not an answer, and must not
    # be read as one.
    if ancestor.returncode != 1:
        return undecidable(
            f"git merge-base --is-ancestor exited {ancestor.returncode}: "
            f"{ancestor.stderr.strip()[:200]} (shallow checkout? fetch-depth must be 0)"
        )

    merge_base = git("merge-base", base, head).stdout.strip()
    if not merge_base:
        return undecidable(f"no merge base for {base[:9]} and {head[:9]}")
    behind = int(git("rev-list", "--count", f"{head}..{base}").stdout.strip() or 0)

    increment = names(git("diff", "--name-only", "-z", f"{merge_base}...{head}").stdout)
    moved = names(
        git("diff", "--name-only", "-z", "--diff-filter=AMR", f"{merge_base}..{base}").stdout
    )
    # Two distinct lies, and #719 gives one PR per shape.
    #
    # False positive: a path the branch changed AND main changed after the merge
    # base. The displayed diff shows main's change as the PR's doing (#699).
    ambiguous = sorted(increment & moved)
    # False negative: a path main ADDED after the merge base. It is absent from
    # the branch and absent from the diff, so a PR that re-implements it reads
    # as adding it for the first time (#703's attestor.rs).
    added_on_base = names(
        git("diff", "--name-only", "-z", "--diff-filter=A", f"{merge_base}..{base}").stdout
    )
    hidden = sorted(added_on_base - increment)

    guarded = sorted(path for path in increment if is_guarded(path))

    # Printed before the verdict: both lies are reported whether or not the
    # branch is allowed to stay stale. A tolerable stale branch still has a
    # misleading diff, and the reviewer is the one who has to know that.
    print(f"stale: {behind} commit(s) behind {base[:9]}, merge_base {merge_base[:9]}")
    if ambiguous:
        print(f"diff shows base's changes as this PR's on {len(ambiguous)} path(s):")
        for path in ambiguous[:20]:
            print(f"  both-sides: {path}")
    if hidden:
        print(f"{len(hidden)} path(s) added on base are invisible in this diff:")
        for path in hidden[:20]:
            print(f"  hidden: {path}")

    if not guarded:
        print(
            f"::warning::{behind} commit(s) behind (merge_base {merge_base[:9]}) but no "
            "guarded path is touched; rebase when convenient"
        )
        return 0

    print(
        f"::error::branch is {behind} commit(s) behind {base[:9]} and touches "
        f"{len(guarded)} guarded path(s); rebase before review so the diff equals "
        f"the increment (merge_base {merge_base[:9]})"
    )
    for path in guarded[:20]:
        print(f"  guarded: {path}")
    if len(guarded) > 20:
        print(f"  ... and {len(guarded) - 20} more")
    return 1


if __name__ == "__main__":
    sys.exit(main())
````

## 测试规格 `scripts/ci/test_check_claim_authority_drift.py`

用 `unittest`（`python -m unittest discover -s scripts/ci -p 'test_check_claim_authority_drift.py'` 必须能跑），也可 `python scripts/ci/test_check_claim_authority_drift.py` 直接跑。**真建临时 git 仓库**（`tempfile.mkdtemp` + `git init` + 本地 refs），用环境变量或 CLI 参数把检查器指向本地 `refs/heads/aid-claims/*` 前缀与本地 ledger 文件路径。**绝不联网**，绝不读真实仓库的远程 refs。必须覆盖（用例名英文、断言 exit code 与输出子串）：

1. 完全一致 → 0，`PASS`
2. A 多一条且超出宽限期 → 1，`A_ONLY AID-...`
3. A 多一条但在宽限期内 → 0，`IN_FLIGHT`
4. B 多一条活跃态（未基线化）→ 1，`B_ONLY_ACTIVE`
5. B 多一条墓碑（MERGED）→ 0 `PASS`（墓碑不算漂移）
6. status 不一致 → 1，`STATUS_MISMATCH`
7. A 绑定了非空 PR 且与 B 不同 → 1，`BINDING_MISMATCH ... pr`
8. A 的 manifest_path 与 B 的 owner_work_item 推出的路径不同 → 1，`BINDING_MISMATCH ... work_item`
9. A 记录缺必填字段 → 2，`INCOMPLETE`
10. ledger YAML 不可解析 → 2，`INCOMPLETE`
11. remote/ledger ref 不可读（`--ledger-ref` 指向不存在的 ref）→ 2，`INCOMPLETE`
12. `--offline` 且本地 records 与本地 ledger 不一致 → 1
13. `--offline` 且本地没有 records 目录、只有 ledger → 0（`B_ONLY_ACTIVE` 若已被基线吸收则 PASS；本用例用空 ledger 或无活跃行，明确断言可用）
14. 基线吸收：把第 2/4/6 条的差异写进临时基线文件 → 0 `PASS`；基线外的同类新条目 → 1
15. 基线 stale：基线里列一个当前不存在的条目 → 0，打印 `BASELINE_STALE`

测试里所有 `git` 调用都要显式设置 `user.email` / `user.name` / `commit.gpgsign false`，并且不要依赖调用者的全局 git 配置（`env` 里可以设 `GIT_CONFIG_GLOBAL`/`GIT_CONFIG_SYSTEM` 指向临时空文件，避免宿主机配置污染）。测试通过要打印 `N/M passed` 并 return 0。

**测试风格样例**（`scripts/ci/test_check_branch_freshness.py` 逐字，照它自己搭仓库、自己数 PASS/FAIL 的写法）：

````python
#!/usr/bin/env python3
"""Self-check for scripts/ci/check_branch_freshness.py (#719).

Builds real repositories. A mock of the commit graph would prove the mock, and
the whole point of this gate is that the graph is the only thing that knows the
branch is stale.

    python3 scripts/ci/test_check_branch_freshness.py
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
GATE = HERE / "check_branch_freshness.py"
REPO = HERE.parents[1]
# Real paths in this tree. `crates/*/src` and `docs/en` are the guarded classes
# #719 names; a non-existent fixture path would test the string prefix and
# nothing else.
CODE_FILE = "crates/memory-compiler/src/admission.rs"
NEW_CODE_FILE = "crates/memory-compiler/src/branch_freshness_probe.rs"
DOC_FILE = "docs/en/00-governance/architecture-invariants.md"
PLAIN_FILE = "ARCHITECTURE_ROADMAP.md"

RESULTS: list[tuple[str, bool, str]] = []


def git(repo: Path, *args: str) -> str:
    out = subprocess.run(
        ["git", *args],
        cwd=repo,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=True,
    )
    return out.stdout.strip()


def make_repo(tmp: Path) -> Path:
    """A copy of this repository, re-initialised as its own git history.

    The gate imports NORMATIVE_ROOTS from check_bilingual_docs.py, which is
    fail-closed at import time against files on disk. A hand-built fixture
    therefore cannot exercise the gate at all: it exits 2 before main() runs.
    Copying the real tree is both simpler and more honest -- the gate is tested
    against the layout it will actually see.
    """
    repo = tmp / "repo"
    shutil.copytree(
        REPO,
        repo,
        ignore=shutil.ignore_patterns(".git", "target", "__pycache__"),
        symlinks=True,
    )
    git(repo, "init", "-q", ".")
    git(repo, "config", "user.email", "self-check@example.invalid")
    git(repo, "config", "user.name", "self-check")
    git(repo, "config", "commit.gpgsign", "false")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "base")
    return repo


def run_gate(repo: Path, base: str, head: str) -> tuple[int, str]:
    env = dict(os.environ, BASE_SHA=base, HEAD_SHA=head)
    out = subprocess.run(
        [sys.executable, str(repo / "scripts" / "ci" / GATE.name)],
        cwd=repo,
        env=env,
        text=True,
        capture_output=True,
    )
    return out.returncode, out.stdout + out.stderr


def case(name: str, expect_code: int, expect_in: str, base: str, head: str, repo: Path) -> None:
    code, text = run_gate(repo, base, head)
    ok = code == expect_code and expect_in in text
    RESULTS.append((name, ok, f"exit={code} want={expect_code} looking for {expect_in!r}\n{text}"))


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="freshness-"))
    try:
        repo = make_repo(tmp)
        base = git(repo, "rev-parse", "HEAD")

        # main advances on three paths, one per shape the gate must tell apart:
        #   CODE_FILE     changed here and on the branch   -> ambiguous (code)
        #   NEW_CODE_FILE added here, absent on the branch -> hidden
        #   DOC_FILE      changed here and on the branch   -> ambiguous (governed)
        (repo / CODE_FILE).write_text("v2\n", encoding="utf-8")
        (repo / NEW_CODE_FILE).write_text("new\n", encoding="utf-8")
        (repo / DOC_FILE).write_text("doc2\n", encoding="utf-8")
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "main advances")
        advanced = git(repo, "rev-parse", "HEAD")

        # Case 1: branch at base, touches a governed doc only.
        git(repo, "checkout", "-q", "-b", "doc-only", base)
        (repo / DOC_FILE).write_text("doc3\n", encoding="utf-8")
        git(repo, "commit", "-qam", "doc only")
        doc_head = git(repo, "rev-parse", "HEAD")
        case(
            "stale on a governed path fails",
            1,
            "guarded: " + DOC_FILE,
            advanced,
            doc_head,
            repo,
        )
        case(
            "the path whose diff lies is named, not just counted",
            1,
            "both-sides: " + DOC_FILE,
            advanced,
            doc_head,
            repo,
        )

        # Case 2: same base, touches a non-governed path only.
        git(repo, "checkout", "-q", "-b", "unguarded", base)
        (repo / PLAIN_FILE).write_text("x\n", encoding="utf-8")
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "readme")
        readme_head = git(repo, "rev-parse", "HEAD")
        case(
            "stale but tolerable warns and passes",
            0,
            "no guarded path is touched",
            advanced,
            readme_head,
            repo,
        )

        # Case 2b: main ADDED a file the branch does not have. #719 Case A: it is
        # absent from the diff entirely, so a PR re-implementing it looks like a
        # first addition. Reported even though it cannot be "guarded" -- an
        # absent path is not a changed path.
        case(
            "a file added on base is reported as hidden",
            0,
            "hidden: " + NEW_CODE_FILE,
            advanced,
            readme_head,
            repo,
        )
        case(
            "the hidden path is reported on a governed-only branch too",
            1,
            "hidden: " + NEW_CODE_FILE,
            advanced,
            doc_head,
            repo,
        )

        # Case 3: rebased onto main -- the state the gate asks for.
        git(repo, "checkout", "-q", "-b", "rebased", advanced)
        (repo / DOC_FILE).write_text("doc3\n", encoding="utf-8")
        git(repo, "commit", "-qam", "doc only, rebased")
        rebased_head = git(repo, "rev-parse", "HEAD")
        case("fresh passes", 0, "fresh:", advanced, rebased_head, repo)

        # Case 4: `crates/*/src` is guarded even though it is not a normative
        # root -- #719 names it, and it is where the issuer allowlist lives.
        git(repo, "checkout", "-q", "-b", "code", base)
        (repo / CODE_FILE).write_text("v3\n", encoding="utf-8")
        git(repo, "commit", "-qam", "code")
        code_head = git(repo, "rev-parse", "HEAD")
        case(
            "stale on crates/*/src fails",
            1,
            "guarded: " + CODE_FILE,
            advanced,
            code_head,
            repo,
        )

        # Case 5: cannot decide. An unknown sha must not read as "fresh".
        case("unknown base is undecidable, not fresh", 2, "cannot be determined", "0" * 40, code_head, repo)
        case("missing shas are undecidable", 2, "both required", "", "", repo)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    failed = [r for r in RESULTS if not r[1]]
    for name, ok, detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
        if not ok:
            print("  " + detail.replace("\n", "\n  "))
    print(f"\n{len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
````

## 基线文件 `scripts/ci/baselines/claim-authority-drift.txt`

纯文本，`#` 开头是注释，空行忽略，每行 `<KIND> <id>`，KIND ∈ {A_ONLY, B_ONLY_ACTIVE, STATUS_MISMATCH, BINDING_MISMATCH}。内容必须**恰好**吸收今天的历史漂移（不要多、不要少、不要吸收在途的 A-only）：

- 32 行 `B_ONLY_ACTIVE <id>`，id 依次为：AID-2026-034 AID-2026-262 AID-2026-263 AID-2026-313 AID-2026-336 AID-2026-350 AID-2026-356 AID-2026-357 AID-2026-383 AID-2026-384 AID-2026-385 AID-2026-386 AID-2026-387 AID-2026-388 AID-2026-396 AID-2026-402 AID-2026-404 AID-2026-408 AID-2026-410 AID-2026-411 AID-2026-413 AID-2026-414 AID-2026-415 AID-2026-416 AID-2026-417 AID-2026-418 AID-2026-419 AID-2026-420 AID-2026-421 AID-2026-422 AID-2026-423 AID-2026-426
- 1 行 `STATUS_MISMATCH AID-2026-406`
- 不写任何 `A_ONLY`（在途由宽限期处理）
- 文件头注释必须写明：这是棘轮基线，登记 #1733 DUAL-AUTHORITY 投影之前遗留的 B-only 活跃占位与 AID-2026-406 的状态分歧；新增同类漂移一律 exit 1；条目修好后删掉对应行即可（stale 不失败）。

## workflow `.github/workflows/claim-authority-drift.yml`

- `name: Claim authority drift`
- **必须同时声明两条事件**（merge queue 只上报 merge_group 产生的 check，只监听 pull_request 的 context 在队列里永远缺失）：
  ```yaml
  on:
    pull_request:
      types: [opened, synchronize, reopened]
    merge_group:
      types: [checks_requested]
  ```
- `permissions: contents: read`
- 并发组按 head sha 取消旧跑；`cancel-in-progress: false` 或 true 均可，按 `session-evidence.yml` 的写法给注释说明。
- 单个 job，id `claim-authority-drift`，`name: Claim authority drift`（**job 的 display name 就是将来的 required context，必须逐字**），`runs-on: ubuntu-latest`，`timeout-minutes: 10`。
- 步骤：`actions/checkout@v4`（`fetch-depth: 1` 够用即可，但要能 fetch 追加 ref；`persist-credentials: false` 时公共仓库匿名 fetch 可行——若你认为需要凭据请保持默认并说明）；`actions/setup-python@v5` `python-version: "3.12"`；`python -m pip install --disable-pip-version-check PyYAML==6.0.2`；自测 `python -m unittest discover -s scripts/ci -p 'test_check_claim_authority_drift.py' -v`；fetch 两个权威：
  ```bash
  git fetch --no-tags origin '+refs/heads/aid-claims/*:refs/remotes/origin/aid-claims/*'
  git fetch --no-tags origin '+refs/heads/work-item-claims:refs/remotes/origin/work-item-claims'
  ```
  任一失败 → `echo "::error::..."` 并 `exit 2`（INCOMPLETE，绝不跳过、绝不绿）；最后跑检查器本体，`set +e` 捕获退出码后写入 `$GITHUB_STEP_SUMMARY` 一行 `CLAIM-AUTHORITY-DRIFT: ...` 再 `exit "$code"`。
- glob fetch 匹配 0 个 ref 不算失败（仓库 `work-item-id-claim.yml` 就这么写），但 **ledger ref 的 fetch 必须显式检查**。
- 注释里写清：job 名即 required context；本 PR 不把它加进 branch protection。

**workflow 风格样例**（`.github/workflows/session-identity-ratchet.yml` 与 `.github/workflows/work-item-id-claim.yml` 逐字）：

````yaml
name: Session identity ratchet

on:
  pull_request:
    types:
      - opened
      - synchronize
      - reopened
      - ready_for_review
  merge_group:
    types: [checks_requested]
  push:
    branches:
      - main

permissions:
  contents: read

concurrency:
  group: session-identity-ratchet-${{ github.event.pull_request.head.sha || github.event.merge_group.head_sha || github.sha }}
  cancel-in-progress: true

jobs:
  session-identity-preflight:
    name: Session identity preflight
    if: github.event_name == 'pull_request' || github.event_name == 'merge_group'
    runs-on: ubuntu-latest
    timeout-minutes: 10

    permissions:
      contents: read

    steps:
      - name: Checkout candidate with complete Git history
        uses: actions/checkout@v4
        with:
          fetch-depth: 0
          persist-credentials: false

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.12"

      - name: Install pinned YAML parser
        run: |
          python -m pip install \
            --disable-pip-version-check \
            PyYAML==6.0.2

      - name: Resolve trusted base commit
        id: base
        env:
          EVENT_NAME: ${{ github.event_name }}
          PR_BASE_SHA: ${{ github.event.pull_request.base.sha }}
          MERGE_GROUP_BASE_SHA: ${{ github.event.merge_group.base_sha }}
        run: |
          set -euo pipefail

          if [ "$EVENT_NAME" = "pull_request" ]; then
            BASE_SHA="$PR_BASE_SHA"
          elif [ "$EVENT_NAME" = "merge_group" ]; then
            BASE_SHA="$MERGE_GROUP_BASE_SHA"
          else
            echo "::error::Unsupported event for session identity preflight"
            exit 2
          fi

          if ! printf '%s' "$BASE_SHA" | grep -Eq '^[0-9a-fA-F]{40}$'; then
            echo "::error::Base SHA is missing or invalid: $BASE_SHA"
            exit 2
          fi

          git cat-file -e "${BASE_SHA}^{commit}"
          echo "base_sha=$BASE_SHA" >> "$GITHUB_OUTPUT"

      - name: Run session identity preflight
        env:
          BASE_SHA: ${{ steps.base.outputs.base_sha }}
        run: |
          python scripts/ci/check_session_identity.py \
            --preflight \
            --base-ref "$BASE_SHA"

  session-identity-ratchet:
    name: Session identity ratchet
    runs-on: ubuntu-latest
    timeout-minutes: 10

    steps:
      - name: Checkout complete Git history
        uses: actions/checkout@v4
        with:
          fetch-depth: 0

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.12"

      - name: Install the existing YAML parser dependency
        run: python -m pip install --disable-pip-version-check PyYAML==6.0.2

      - name: Run session identity checker tests
        run: |
          python -m unittest discover \
            -s scripts/ci \
            -p 'test_check_session_identity.py' \
            -v

      - name: Run session identity ratchet
        run: |
          python scripts/ci/check_session_identity.py \
            --baseline scripts/ci/baselines/session-identity.txt
````

````yaml
name: Work item ID claim

# Verifies the tree-external occupancy fact for every work-item id this pull
# request introduces or re-identifies. The claim ledger is a set of create-only
# git refs (refs/heads/aid-claims/<AID>), never a file that a pull request can
# edit (p76 sections 1-4).
#
# The job name is the required status context. It must be exactly
# "Work item ID claim". It is not added to branch protection by this change.
#
# A ledger that cannot be read is INCOMPLETE and fails this job; it is never
# skipped and never reported as success.

concurrency:
  group: work-item-id-claim-${{ github.event.pull_request.number }}
  cancel-in-progress: false

on:
  pull_request:
    types: [opened, synchronize, reopened, ready_for_review]

permissions:
  contents: read
  pull-requests: read

jobs:
  work-item-id-claim:
    name: Work item ID claim
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - name: Checkout the pull request merge candidate
        uses: actions/checkout@v4
        with:
          # Full history: the base tree, the candidate tree and the claim
          # commits are all read as committed Git objects.
          fetch-depth: 0

      - uses: actions/setup-python@v5
        with:
          python-version: "3.13"

      - name: Install the repository's pinned YAML parser
        run: python -m pip install PyYAML==6.0.2

      - name: Self-test the claim tools
        run: python scripts/ci/test_claim_work_item_id.py

      - name: Fetch the claim ledger refs
        run: |
          set -euo pipefail
          if ! git fetch origin '+refs/heads/aid-claims/*:refs/remotes/origin/aid-claims/*'; then
            echo "::error::cannot fetch refs/heads/aid-claims/*; the claim ledger is unreadable and the verdict is INCOMPLETE"
            exit 2
          fi

      - name: Verify work-item ID claims
        env:
          BASE_REF: ${{ github.event.pull_request.base.ref }}
          CANDIDATE_SHA: ${{ github.sha }}
          PR_NUMBER: ${{ github.event.pull_request.number }}
          REPOSITORY: ${{ github.repository }}
        run: |
          set -euo pipefail
          if [ -z "${BASE_REF}" ] || [ -z "${CANDIDATE_SHA}" ] || [ -z "${PR_NUMBER}" ]; then
            echo "::error::pull_request payload has no base ref, candidate SHA or number; the verdict is INCOMPLETE"
            exit 2
          fi
          git fetch origin "+refs/heads/${BASE_REF}:refs/remotes/origin/${BASE_REF}"
          python3 scripts/ci/check_work_item_claims.py \
            --base-ref "refs/remotes/origin/${BASE_REF}" \
            --head-ref "${CANDIDATE_SHA}" \
            --pull-request "${PR_NUMBER}" \
            --repository "${REPOSITORY}"
````

现在输出四个分段。
`````


### Delivery p2.txt

`````text
你的四个文件已落盘，基线文件与 workflow 无需改动。`scripts/ci/test_check_claim_authority_drift.py` 自测**没通过**：16 个用例里 9 failures + 2 errors。以下是逐字输出（Windows + git 2.56.1.windows.1 + Python 3.12，真实落盘后运行 `python -m unittest discover -s scripts/ci -p 'test_check_claim_authority_drift.py'` 的结果）：

````text
======================================================================
ERROR: test_12_offline_mismatch_is_detected (test_check_claim_authority_drift.ClaimAuthorityDriftTests.test_12_offline_mismatch_is_detected)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "D:\code\wt-aid445\scripts\ci\test_check_claim_authority_drift.py", line 374, in test_12_offline_mismatch_is_detected
    self.write_ledger([])
  File "D:\code\wt-aid445\scripts\ci\test_check_claim_authority_drift.py", line 189, in write_ledger
    self.commit("update ledger")
  File "D:\code\wt-aid445\scripts\ci\test_check_claim_authority_drift.py", line 182, in commit
    git(self.repo, self.env, "commit", "-qm", message)
  File "D:\code\wt-aid445\scripts\ci\test_check_claim_authority_drift.py", line 51, in git
    out = subprocess.run(
          ^^^^^^^^^^^^^^^
  File "C:\Users\Administrator\AppData\Local\Programs\Python\Python312\Lib\subprocess.py", line 571, in run
    raise CalledProcessError(retcode, process.args,
subprocess.CalledProcessError: Command '['git', 'commit', '-qm', 'update ledger']' returned non-zero exit status 1.

======================================================================
ERROR: test_13_offline_without_records_directory_passes (test_check_claim_authority_drift.ClaimAuthorityDriftTests.test_13_offline_without_records_directory_passes)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "D:\code\wt-aid445\scripts\ci\test_check_claim_authority_drift.py", line 384, in test_13_offline_without_records_directory_passes
    self.write_ledger([])
  File "D:\code\wt-aid445\scripts\ci\test_check_claim_authority_drift.py", line 189, in write_ledger
    self.commit("update ledger")
  File "D:\code\wt-aid445\scripts\ci\test_check_claim_authority_drift.py", line 182, in commit
    git(self.repo, self.env, "commit", "-qm", message)
  File "D:\code\wt-aid445\scripts\ci\test_check_claim_authority_drift.py", line 51, in git
    out = subprocess.run(
          ^^^^^^^^^^^^^^^
  File "C:\Users\Administrator\AppData\Local\Programs\Python\Python312\Lib\subprocess.py", line 571, in run
    raise CalledProcessError(retcode, process.args,
subprocess.CalledProcessError: Command '['git', 'commit', '-qm', 'update ledger']' returned non-zero exit status 1.

======================================================================
FAIL: test_01_matching_authorities_pass (test_check_claim_authority_drift.ClaimAuthorityDriftTests.test_01_matching_authorities_pass)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "D:\code\wt-aid445\scripts\ci\test_check_claim_authority_drift.py", line 292, in test_01_matching_authorities_pass
    self.check_case("matching authorities", 0, "CLAIM-AUTHORITY-DRIFT: PASS")
  File "D:\code\wt-aid445\scripts\ci\test_check_claim_authority_drift.py", line 281, in check_case
    self.assertEqual(
AssertionError: 1 != 0 : matching authorities
B_ONLY_ACTIVE AID-2026-001 CLAIMED
::error::B_ONLY_ACTIVE AID-2026-001 CLAIMED
CLAIM-AUTHORITY-DRIFT: VIOLATION


======================================================================
FAIL: test_02_old_a_only_fails (test_check_claim_authority_drift.ClaimAuthorityDriftTests.test_02_old_a_only_fails)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "D:\code\wt-aid445\scripts\ci\test_check_claim_authority_drift.py", line 299, in test_02_old_a_only_fails
    self.check_case("old A-only claim", 1, "A_ONLY AID-2026-002")
  File "D:\code\wt-aid445\scripts\ci\test_check_claim_authority_drift.py", line 281, in check_case
    self.assertEqual(
AssertionError: 2 != 1 : old A-only claim
::error::claim authority drift cannot be determined: B ledger claims is not a list
CLAIM-AUTHORITY-DRIFT: INCOMPLETE


======================================================================
FAIL: test_03_recent_a_only_is_in_flight (test_check_claim_authority_drift.ClaimAuthorityDriftTests.test_03_recent_a_only_is_in_flight)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "D:\code\wt-aid445\scripts\ci\test_check_claim_authority_drift.py", line 306, in test_03_recent_a_only_is_in_flight
    self.check_case("recent A-only claim", 0, "IN_FLIGHT AID-2026-003")
  File "D:\code\wt-aid445\scripts\ci\test_check_claim_authority_drift.py", line 281, in check_case
    self.assertEqual(
AssertionError: 2 != 0 : recent A-only claim
::error::claim authority drift cannot be determined: B ledger claims is not a list
CLAIM-AUTHORITY-DRIFT: INCOMPLETE


======================================================================
FAIL: test_06_status_mismatch_fails (test_check_claim_authority_drift.ClaimAuthorityDriftTests.test_06_status_mismatch_fails)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "D:\code\wt-aid445\scripts\ci\test_check_claim_authority_drift.py", line 322, in test_06_status_mismatch_fails
    self.check_case("status mismatch", 1, "STATUS_MISMATCH AID-2026-006")
  File "D:\code\wt-aid445\scripts\ci\test_check_claim_authority_drift.py", line 281, in check_case
    self.assertEqual(
AssertionError: 0 != 1 : status mismatch
claim authorities agree within policy: A=0 B=1 in_flight=0 baselined=0
CLAIM-AUTHORITY-DRIFT: PASS


======================================================================
FAIL: test_07_pr_binding_mismatch_fails (test_check_claim_authority_drift.ClaimAuthorityDriftTests.test_07_pr_binding_mismatch_fails)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "D:\code\wt-aid445\scripts\ci\test_check_claim_authority_drift.py", line 328, in test_07_pr_binding_mismatch_fails
    self.check_case("PR binding mismatch", 1, "BINDING_MISMATCH AID-2026-007 pr")
  File "D:\code\wt-aid445\scripts\ci\test_check_claim_authority_drift.py", line 286, in check_case
    self.assertIn(expected_text, output, name)
AssertionError: 'BINDING_MISMATCH AID-2026-007 pr' not found in 'B_ONLY_ACTIVE AID-2026-007 CLAIMED\n::error::B_ONLY_ACTIVE AID-2026-007 CLAIMED\nCLAIM-AUTHORITY-DRIFT: VIOLATION\n' : PR binding mismatch

======================================================================
FAIL: test_08_work_item_path_mismatch_fails (test_check_claim_authority_drift.ClaimAuthorityDriftTests.test_08_work_item_path_mismatch_fails)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "D:\code\wt-aid445\scripts\ci\test_check_claim_authority_drift.py", line 336, in test_08_work_item_path_mismatch_fails
    self.check_case(
  File "D:\code\wt-aid445\scripts\ci\test_check_claim_authority_drift.py", line 286, in check_case
    self.assertIn(expected_text, output, name)
AssertionError: 'BINDING_MISMATCH AID-2026-008 work_item' not found in 'B_ONLY_ACTIVE AID-2026-008 CLAIMED\n::error::B_ONLY_ACTIVE AID-2026-008 CLAIMED\nCLAIM-AUTHORITY-DRIFT: VIOLATION\n' : work-item path mismatch

======================================================================
FAIL: test_14_baseline_absorbs_known_drift_and_not_new_drift (test_check_claim_authority_drift.ClaimAuthorityDriftTests.test_14_baseline_absorbs_known_drift_and_not_new_drift)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "D:\code\wt-aid445\scripts\ci\test_check_claim_authority_drift.py", line 423, in test_14_baseline_absorbs_known_drift_and_not_new_drift
    self.check_case(
  File "D:\code\wt-aid445\scripts\ci\test_check_claim_authority_drift.py", line 281, in check_case
    self.assertEqual(
AssertionError: 0 != 1 : new drift outside baseline fails
B_ONLY_ACTIVE AID-2026-015 CLAIMED
BASELINED B_ONLY_ACTIVE AID-2026-015
BASELINE_STALE A_ONLY AID-2026-014
BASELINE_STALE STATUS_MISMATCH AID-2026-016
claim authorities agree within policy: A=0 B=2 in_flight=0 baselined=1
CLAIM-AUTHORITY-DRIFT: PASS


======================================================================
FAIL: test_15_stale_baseline_does_not_fail (test_check_claim_authority_drift.ClaimAuthorityDriftTests.test_15_stale_baseline_does_not_fail)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "D:\code\wt-aid445\scripts\ci\test_check_claim_authority_drift.py", line 431, in test_15_stale_baseline_does_not_fail
    self.check_case(
  File "D:\code\wt-aid445\scripts\ci\test_check_claim_authority_drift.py", line 281, in check_case
    self.assertEqual(
AssertionError: 2 != 0 : stale baseline passes
::error::claim authority drift cannot be determined: B ledger claims is not a list
CLAIM-AUTHORITY-DRIFT: INCOMPLETE


======================================================================
FAIL: test_16_schema_format_reports_counts (test_check_claim_authority_drift.ClaimAuthorityDriftTests.test_16_schema_format_reports_counts)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "D:\code\wt-aid445\scripts\ci\test_check_claim_authority_drift.py", line 440, in test_16_schema_format_reports_counts
    self.assertEqual(code, 0, output)
AssertionError: 2 != 0 : ::error::claim authority drift cannot be determined: B ledger claims is not a list
CLAIM-AUTHORITY-DRIFT: INCOMPLETE


----------------------------------------------------------------------
Ran 16 tests in 70.497s

FAILED (failures=9, errors=2)

````

## 我（执行方）已定位的根因，供你修复时对齐（结论已验证，请照此修）

1. **测试夹具用 `git branch refs/heads/<name>` 建 ref，Git 会再套一层前缀**，实际建出 `refs/heads/refs/heads/aid-claims/AID-...` 与 `refs/heads/refs/heads/work-item-claims`。后果：
   - `git for-each-ref <prefix>/` 不会 DWIM，A 集合恒为空（所以 test_01 只报 `B_ONLY_ACTIVE AID-2026-001`，test_06/07/08 看不到 A 侧记录）；
   - `git show refs/heads/work-item-claims:...` 恰好能靠 `refs/heads/%s` 解析规则读到双层 ref，所以 B 侧"看起来正常"——这是巧合，不是正确。
   验证：在临时仓库里 `git branch refs/heads/aid-claims/AID-2026-001 HEAD` 后 `git for-each-ref --format=%(refname)` 输出 `refs/heads/refs/heads/aid-claims/AID-2026-001`；改用 `git update-ref refs/heads/aid-claims/AID-2026-001 <sha>` 后 `for-each-ref --format=%(refname) refs/heads/aid-claims/` 正常列出该 ref（检查器的 for-each-ref 写法本身没问题，不要改）。
   → 夹具里所有建 ref 的地方改成 `git update-ref <完整 ref> <sha>`（`-f` 语义用 `git update-ref` 覆盖即可）。
2. **`make_ledger([])` 产出 `claims:`（YAML null）**，检查器按设计判 INCOMPLETE（`B ledger claims is not a list`）。空 ledger 必须写成 `claims: []`。这也是 test_02/03/12/13/15/16 得到 exit 2 的原因。
3. **`commit()` 在内容未变化时 `git commit` 退出 1**（test_12/13 的 `write_ledger([])` 与 setUp 内容相同 → ERROR）。改用 `git commit --allow-empty -qm` 或内容变化才提交。
4. test_14 的基线/夹具与其断言自相矛盾：实际输出把 `B_ONLY_ACTIVE AID-2026-015` 判成 BASELINED、把 `A_ONLY AID-2026-014` 判成 BASELINE_STALE，而用例期望"基线外新漂移 → 1"。基线匹配必须是 (KIND, id) 二元组（检查器已如此实现），所以这是夹具把错误的条目写进了基线文件 / 期望条目写错。请让 test_14 真正构造：基线内 1 条（例如 `B_ONLY_ACTIVE AID-2026-014`）→ 先 PASS；再新增 1 条基线外的同 kind 漂移（`B_ONLY_ACTIVE AID-2026-015`）→ 1，且输出含 `B_ONLY_ACTIVE AID-2026-015`。
5. test_15（stale 不失败）、test_16（schema 计数）同理，先修 1-3 再看断言是否与检查器实际输出一致（例如 schema 行是 JSON，用 `json.loads` 解析最后一行含 `"verdict"` 的行，不要子串猜）。

## 要求

- **只改测试文件**（`scripts/ci/test_check_claim_authority_drift.py`），除非你确认检查器本身有 bug——若有，请一并给出检查器完整文件并说明理由。
- 16 个用例一个都不能少，断言要能真正区分对错（不要为了绿而放宽断言）。
- 仍然**绝不联网**、绝不读真实仓库 refs、绝不依赖宿主机全局 git 配置。
- 输出格式：需要改的文件用 `===FILE=== <path>` 分段给出**完整文件全文**，最后一行 `===END===`。不要解释。

当前测试文件全文（逐字，请基于它改）：

````python
#!/usr/bin/env python3
"""Self-check for scripts/ci/check_claim_authority_drift.py (#1733).

Builds real temporary Git repositories and local claim refs. No remote,
GitHub API, caller-global Git configuration, or production ref is used.

    python scripts/ci/test_check_claim_authority_drift.py
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
GATE = HERE / "check_claim_authority_drift.py"

LEDGER_PATH = "ledger/work-item-claims.yaml"
RECORDS_DIR = "records"

RESULTS: list[tuple[str, bool, str]] = []


def isolated_env(tmp: Path) -> dict[str, str]:
    empty_global = tmp / "empty-global.gitconfig"
    empty_system = tmp / "empty-system.gitconfig"
    empty_global.write_text("", encoding="utf-8")
    empty_system.write_text("", encoding="utf-8")
    env = dict(os.environ)
    env.update(
        {
            "GIT_CONFIG_GLOBAL": str(empty_global),
            "GIT_CONFIG_SYSTEM": str(empty_system),
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": "self-check",
            "GIT_AUTHOR_EMAIL": "self-check@example.invalid",
            "GIT_COMMITTER_NAME": "self-check",
            "GIT_COMMITTER_EMAIL": "self-check@example.invalid",
        }
    )
    return env


def git(repo: Path, env: dict[str, str], *args: str) -> str:
    out = subprocess.run(
        ["git", *args],
        cwd=repo,
        env=env,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=True,
    )
    return out.stdout.strip()


def record(
    work_item_id: str,
    *,
    status: str = "CLAIMED",
    created_at: str = "2026-11-30T08:00:00Z",
    pr: int | None = None,
    manifest_path: str | None = None,
    missing: str | None = None,
) -> str:
    path = manifest_path or (
        f"14-ai-development/work-items/{work_item_id}/manifest.yaml"
    )
    fields = [
        "schema_version: 1",
        f"work_item_id: {work_item_id}",
        f"status: {status}",
        "",
        "claim:",
        "  principal: oahcom",
        "  actor: oahcom",
        "  issue_number: 100",
        f"  pull_request_number: {'null' if pr is None else pr}",
        "  source_branch: feat/self-check",
        f'  created_at: "{created_at}"',
        '  expires_at: "2026-12-14T08:00:00Z"',
        '  nonce: "0123456789abcdef"',
        "",
        "target:",
        f"  manifest_path: {path}",
        "",
        "provenance:",
        "  kind: live_claim",
        "  claim_commit: SELF",
        "  claim_commit_derivation: ref_object_sha",
    ]
    if missing == "nonce":
        fields.remove('  nonce: "0123456789abcdef"')
    if missing == "principal":
        fields.remove("  principal: oahcom")
    return "\n".join(fields) + "\n"


def ledger_row(
    work_item_id: str,
    *,
    status: str = "CLAIMED",
    pr: int | None = None,
    owner: str | None = None,
    method: str = "git-ref",
) -> str:
    return "\n".join(
        [
            f"- work_item_id: {work_item_id}",
            f"  status: {status}",
            "  repository: oahcom/AiMemoryBrainArchitecture",
            f"  pull_request: {'null' if pr is None else pr}",
            f"  owner_work_item: {owner or work_item_id}",
            "  claimed_at: '2026-11-30T08:00:00Z'",
            "  updated_at: '2026-11-30T08:00:00Z'",
            "  expires_at: null",
            "  head_sha: null",
            "  merge_commit_sha: null",
            "  reservation:",
            f"    method: {method}",
            "    ref: refs/heads/work-item-claims",
            "    ref_commit_sha: null",
            "  evidence: []",
            "  history: []",
        ]
    )


def make_ledger(rows: list[str]) -> str:
    return "\n".join(
        [
            "schema_version: 2",
            "registry:",
            "  repository: oahcom/AiMemoryBrainArchitecture",
            "  canonical_branch: work-item-claims",
            f"  canonical_path: {LEDGER_PATH}",
            "claims:",
            *rows,
            "",
        ]
    )


class ClaimAuthorityDriftTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="claim-drift-"))
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        self.env = isolated_env(self.tmp)
        git(self.repo, self.env, "init", "-q")
        git(self.repo, self.env, "config", "user.email", "self-check@example.invalid")
        git(self.repo, self.env, "config", "user.name", "self-check")
        git(self.repo, self.env, "config", "commit.gpgsign", "false")

        (self.repo / RECORDS_DIR).mkdir()
        (self.repo / "ledger").mkdir()
        (self.repo / "baseline.txt").write_text("", encoding="utf-8")
        (self.repo / LEDGER_PATH).write_text(
            make_ledger([]), encoding="utf-8"
        )
        self.commit("initial")
        git(
            self.repo,
            self.env,
            "branch",
            "refs/heads/work-item-claims",
            "HEAD",
        )
        self.now = "2026-11-30T12:00:00Z"

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def commit(self, message: str) -> str:
        git(self.repo, self.env, "add", "-A")
        git(self.repo, self.env, "commit", "-qm", message)
        return git(self.repo, self.env, "rev-parse", "HEAD")

    def write_ledger(self, rows: list[str]) -> None:
        (self.repo / LEDGER_PATH).write_text(
            make_ledger(rows), encoding="utf-8"
        )
        self.commit("update ledger")
        git(
            self.repo,
            self.env,
            "branch",
            "-f",
            "refs/heads/work-item-claims",
            "HEAD",
        )

    def add_a(
        self,
        work_item_id: str,
        *,
        status: str = "CLAIMED",
        created_at: str = "2026-11-30T08:00:00Z",
        pr: int | None = None,
        manifest_path: str | None = None,
        missing: str | None = None,
    ) -> None:
        path = self.repo / RECORDS_DIR / f"{work_item_id}.yaml"
        path.write_text(
            record(
                work_item_id,
                status=status,
                created_at=created_at,
                pr=pr,
                manifest_path=manifest_path,
                missing=missing,
            ),
            encoding="utf-8",
        )
        commit = self.commit(f"add {work_item_id}")
        git(
            self.repo,
            self.env,
            "branch",
            f"refs/heads/aid-claims/{work_item_id}",
            commit,
        )

    def baseline(self, *entries: str) -> None:
        (self.repo / "baseline.txt").write_text(
            "\n".join(entries) + "\n", encoding="utf-8"
        )

    def run_gate(self, *extra: str) -> tuple[int, str]:
        args = [
            sys.executable,
            str(GATE),
            "--claims-ref-prefix",
            "refs/heads/aid-claims",
            "--ledger-ref",
            "refs/heads/work-item-claims",
            "--ledger-path",
            LEDGER_PATH,
            "--records-dir",
            RECORDS_DIR,
            "--baseline",
            "baseline.txt",
            "--now",
            self.now,
            *extra,
        ]
        out = subprocess.run(
            args,
            cwd=self.repo,
            env=self.env,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            check=False,
        )
        return out.returncode, out.stdout + out.stderr

    def check_case(
        self,
        name: str,
        expected_code: int,
        expected_text: str,
        *extra: str,
    ) -> None:
        code, output = self.run_gate(*extra)
        ok = code == expected_code and expected_text in output
        RESULTS.append(
            (
                name,
                ok,
                f"exit={code} want={expected_code} "
                f"looking for {expected_text!r}\n{output}",
            )
        )
        self.assertEqual(
            code,
            expected_code,
            f"{name}\n{output}",
        )
        self.assertIn(expected_text, output, name)

    def test_01_matching_authorities_pass(self) -> None:
        item = "AID-2026-001"
        self.add_a(item)
        self.write_ledger([ledger_row(item)])
        self.check_case("matching authorities", 0, "CLAIM-AUTHORITY-DRIFT: PASS")

    def test_02_old_a_only_fails(self) -> None:
        self.add_a(
            "AID-2026-002",
            created_at="2026-11-30T01:00:00Z",
        )
        self.check_case("old A-only claim", 1, "A_ONLY AID-2026-002")

    def test_03_recent_a_only_is_in_flight(self) -> None:
        self.add_a(
            "AID-2026-003",
            created_at="2026-11-30T11:00:00Z",
        )
        self.check_case("recent A-only claim", 0, "IN_FLIGHT AID-2026-003")

    def test_04_active_b_only_fails(self) -> None:
        self.write_ledger([ledger_row("AID-2026-004")])
        self.check_case("active B-only claim", 1, "B_ONLY_ACTIVE AID-2026-004")

    def test_05_b_tombstone_passes(self) -> None:
        self.write_ledger(
            [ledger_row("AID-2026-005", status="MERGED")]
        )
        self.check_case("B tombstone", 0, "CLAIM-AUTHORITY-DRIFT: PASS")

    def test_06_status_mismatch_fails(self) -> None:
        item = "AID-2026-006"
        self.add_a(item, status="CLAIMED")
        self.write_ledger([ledger_row(item, status="ABANDONED")])
        self.check_case("status mismatch", 1, "STATUS_MISMATCH AID-2026-006")

    def test_07_pr_binding_mismatch_fails(self) -> None:
        item = "AID-2026-007"
        self.add_a(item, pr=1770)
        self.write_ledger([ledger_row(item, pr=1771)])
        self.check_case("PR binding mismatch", 1, "BINDING_MISMATCH AID-2026-007 pr")

    def test_08_work_item_path_mismatch_fails(self) -> None:
        item = "AID-2026-008"
        self.add_a(item)
        self.write_ledger(
            [ledger_row(item, owner="AID-2026-999")]
        )
        self.check_case(
            "work-item path mismatch",
            1,
            "BINDING_MISMATCH AID-2026-008 work_item",
        )

    def test_09_missing_a_required_field_is_incomplete(self) -> None:
        self.add_a("AID-2026-009", missing="nonce")
        self.check_case("missing A field", 2, "INCOMPLETE")

    def test_10_invalid_ledger_yaml_is_incomplete(self) -> None:
        path = self.repo / LEDGER_PATH
        path.write_text("claims: [this: is: invalid\n", encoding="utf-8")
        self.commit("invalid ledger")
        git(
            self.repo,
            self.env,
            "branch",
            "-f",
            "refs/heads/work-item-claims",
            "HEAD",
        )
        self.check_case("invalid ledger YAML", 2, "INCOMPLETE")

    def test_11_missing_ledger_ref_is_incomplete(self) -> None:
        self.check_case(
            "missing ledger ref",
            2,
            "INCOMPLETE",
            "--ledger-ref",
            "refs/heads/does-not-exist",
        )

    def test_12_offline_mismatch_is_detected(self) -> None:
        self.add_a(
            "AID-2026-012",
            created_at="2026-11-30T01:00:00Z",
        )
        self.write_ledger([])
        self.check_case(
            "offline mismatch",
            1,
            "A_ONLY AID-2026-012",
            "--offline",
        )

    def test_13_offline_without_records_directory_passes(self) -> None:
        shutil.rmtree(self.repo / RECORDS_DIR)
        self.write_ledger([])
        self.check_case(
            "offline absent records directory",
            0,
            "CLAIM-AUTHORITY-DRIFT: PASS",
            "--offline",
        )

    def test_14_baseline_absorbs_known_drift_and_not_new_drift(self) -> None:
        a_only = "AID-2026-014"
        b_only = "AID-2026-015"
        mismatch = "AID-2026-016"

        self.add_a(
            a_only,
            created_at="2026-11-30T01:00:00Z",
        )
        self.add_a(mismatch, status="CLAIMED")
        self.write_ledger(
            [
                ledger_row(b_only),
                ledger_row(mismatch, status="ABANDONED"),
            ]
        )
        self.baseline(
            f"A_ONLY {a_only}",
            f"B_ONLY_ACTIVE {b_only}",
            f"STATUS_MISMATCH {mismatch}",
        )
        self.check_case(
            "baseline absorbs known drift",
            0,
            "CLAIM-AUTHORITY-DRIFT: PASS",
        )

        self.add_a(
            "AID-2026-017",
            created_at="2026-11-30T01:00:00Z",
        )
        self.check_case(
            "new drift outside baseline fails",
            1,
            "A_ONLY AID-2026-017",
        )

    def test_15_stale_baseline_does_not_fail(self) -> None:
        self.baseline("A_ONLY AID-2026-999")
        self.check_case(
            "stale baseline passes",
            0,
            "BASELINE_STALE A_ONLY AID-2026-999",
        )

    def test_16_schema_format_reports_counts(self) -> None:
        self.add_a("AID-2026-018")
        code, output = self.run_gate("--format", "schema")
        self.assertEqual(code, 0, output)
        self.assertIn('"a_count": 1', output)
        self.assertIn('"b_count": 0', output)
        self.assertIn('"verdict": "PASS"', output)


def main() -> int:
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(
        ClaimAuthorityDriftTests
    )
    result = unittest.TextTestRunner(verbosity=0).run(suite)

    for name, ok, detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
        if not ok:
            print("  " + detail.replace("\n", "\n  "))

    total = result.testsRun
    failed = len(result.failures) + len(result.errors)
    print(f"\n{total - failed}/{total} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
````

当前检查器全文（逐字，供你核对语义；若无需改动不要重复输出）：

````python
#!/usr/bin/env python3
"""Claim authority drift gate (#1733).

A work-item claim has two independently stored representations:

* A: refs/heads/aid-claims/<AID>, whose tip contains the immutable claim record.
* B: refs/heads/work-item-claims, whose tip contains the claim registry.

The projection introduced by #1733 writes A into B as a saga. A successful
write to A does not prove that the projection reached B, and the existing
claim checkers independently validate their own authority. Neither can detect
a disagreement between them.

This gate compares both authorities without using the GitHub API. The Git
objects are the evidence: a remote-tracking ref identifies the A claim commit,
and the ledger ref identifies the B registry commit.

A newly created A-only claim is allowed six hours for its projection to arrive.
This is necessary because the A ref is created before the projection can finish.
After that interval, the missing projection is drift, not an indefinitely
acceptable intermediate state.

Known historical drift is recorded in a ratchet baseline. New drift fails.
Resolved baseline entries are reported as BASELINE_STALE but deliberately do
not fail: removing an old disagreement is not work that the PR introducing
this gate owns. Unlike gate_ratchet.py, stale baseline entries therefore have
no adverse exit-code meaning.

A B tombstone is not an active disagreement merely because A no longer has a
matching row. Tombstones preserve historical occupancy and are not reusable.

    python scripts/ci/check_claim_authority_drift.py

Exit: 0 authorities agree, drift is baselined, or A-only is in flight;
       1 unbaselined drift;
       2 the authorities cannot be read or validated.

Exit 2 is never 0: unreadable evidence must not certify the authorities.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml


REPO_ROOT = Path.cwd()

DEFAULT_CLAIMS_REF_PREFIX = "refs/remotes/origin/aid-claims"
DEFAULT_LEDGER_REF = "refs/remotes/origin/work-item-claims"
DEFAULT_LEDGER_PATH = "14-ai-development/work-items/registry/work-item-claims.yaml"
DEFAULT_RECORDS_DIR = "scripts/ci/aid-claims/records"
DEFAULT_BASELINE = "scripts/ci/baselines/claim-authority-drift.txt"
DEFAULT_GRACE_HOURS = 6.0

TOMBSTONE_STATUSES = {"MERGED", "ABANDONED", "EXPIRED"}
BASELINE_KINDS = {
    "A_ONLY",
    "B_ONLY_ACTIVE",
    "STATUS_MISMATCH",
    "BINDING_MISMATCH",
}

A_REQUIRED_FIELDS = (
    "work_item_id",
    "status",
    "principal",
    "actor",
    "created_at",
    "expires_at",
    "nonce",
    "manifest_path",
)


class IncompleteError(Exception):
    """The evidence cannot support a comparison."""


def git(*args: str) -> subprocess.CompletedProcess[str]:
    """Read committed objects rather than trusting a working-tree projection."""
    return subprocess.run(
        ["git", *args],
        cwd=REPO_ROOT,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=False,
    )


def undecidable(reason: str) -> int:
    print(f"::error::claim authority drift cannot be determined: {reason}")
    print("CLAIM-AUTHORITY-DRIFT: INCOMPLETE")
    return 2


def parse_yaml(raw: str, description: str) -> Any:
    try:
        return yaml.safe_load(raw)
    except yaml.YAMLError as exc:
        raise IncompleteError(
            f"{description} contains invalid YAML: {str(exc)[:300]}"
        ) from exc


def read_git_file(ref: str, path: str, description: str) -> str:
    result = git("show", f"{ref}:{path}")
    if result.returncode != 0:
        raise IncompleteError(
            f"cannot read {description} {ref}:{path}: "
            f"{result.stderr.strip()[:300]}"
        )
    return result.stdout


def parse_timestamp(value: Any, description: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise IncompleteError(f"{description} is missing or is not a timestamp")
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError as exc:
        raise IncompleteError(
            f"{description} is not a valid ISO-8601 timestamp: {value!r}"
        ) from exc
    if parsed.tzinfo is None:
        raise IncompleteError(f"{description} has no timezone")
    return parsed.astimezone(timezone.utc)


def load_a_record(raw: str, expected_id: str, description: str) -> dict[str, Any]:
    record = parse_yaml(raw, description)
    if not isinstance(record, dict):
        raise IncompleteError(f"{description} is not a YAML mapping")

    for field in ("work_item_id", "status", "target", "claim"):
        if field not in record:
            raise IncompleteError(f"{description} is missing required field {field}")

    claim = record["claim"]
    target = record["target"]
    if not isinstance(claim, dict):
        raise IncompleteError(f"{description} claim is not a mapping")
    if not isinstance(target, dict):
        raise IncompleteError(f"{description} target is not a mapping")

    for field in A_REQUIRED_FIELDS:
        if field in ("principal", "actor", "created_at", "expires_at", "nonce"):
            value = claim.get(field)
            if field not in claim:
                raise IncompleteError(
                    f"{description} is missing required field claim.{field}"
                )
        elif field == "manifest_path":
            value = target.get(field)
            if field not in target:
                raise IncompleteError(
                    f"{description} is missing required field target.manifest_path"
                )
        else:
            value = record.get(field)

        if field != "expires_at" and (
            value is None or (isinstance(value, str) and not value.strip())
        ):
            raise IncompleteError(
                f"{description} has an empty required field {field}"
            )

    if record["work_item_id"] != expected_id:
        raise IncompleteError(
            f"{description} work_item_id {record['work_item_id']!r} "
            f"does not match ref id {expected_id!r}"
        )

    parse_timestamp(claim["created_at"], f"{description} claim.created_at")

    if not isinstance(record["status"], str):
        raise IncompleteError(f"{description} status is not a string")
    if not isinstance(claim["principal"], str):
        raise IncompleteError(f"{description} claim.principal is not a string")
    if not isinstance(claim["actor"], str):
        raise IncompleteError(f"{description} claim.actor is not a string")
    if not isinstance(claim["nonce"], str):
        raise IncompleteError(f"{description} claim.nonce is not a string")
    if not isinstance(target["manifest_path"], str):
        raise IncompleteError(
            f"{description} target.manifest_path is not a string"
        )

    return record


def load_a_authority(args: argparse.Namespace) -> dict[str, dict[str, Any]]:
    records: dict[str, dict[str, Any]] = {}

    if args.offline:
        directory = REPO_ROOT / args.records_dir
        if not directory.exists():
            return records
        if not directory.is_dir():
            raise IncompleteError(
                f"offline records path is not a directory: {args.records_dir}"
            )

        for path in sorted(directory.glob("*.yaml")):
            work_item_id = path.stem
            try:
                raw = path.read_text(encoding="utf-8")
            except OSError as exc:
                raise IncompleteError(
                    f"cannot read offline A record {path}: {exc}"
                ) from exc
            records[work_item_id] = load_a_record(
                raw, work_item_id, f"A record {path}"
            )
        return records

    prefix = args.claims_ref_prefix.rstrip("/")
    refs_result = git("for-each-ref", "--format=%(refname)", prefix + "/")
    if refs_result.returncode != 0:
        raise IncompleteError(
            "cannot enumerate A claim refs: "
            + refs_result.stderr.strip()[:300]
        )

    refs = sorted(ref for ref in refs_result.stdout.splitlines() if ref)
    for ref in refs:
        work_item_id = ref.rsplit("/", 1)[-1]
        if not work_item_id:
            raise IncompleteError(f"invalid empty A claim ref: {ref}")
        path = f"{args.records_dir.rstrip('/')}/{work_item_id}.yaml"
        raw = read_git_file(ref, path, "A claim record")
        records[work_item_id] = load_a_record(
            raw, work_item_id, f"A record {ref}:{path}"
        )

    return records


def load_b_authority(args: argparse.Namespace) -> dict[str, dict[str, Any]]:
    if args.offline:
        path = REPO_ROOT / args.ledger_path
        try:
            raw = path.read_text(encoding="utf-8")
        except OSError as exc:
            raise IncompleteError(
                f"cannot read offline B ledger {path}: {exc}"
            ) from exc
    else:
        raw = read_git_file(
            args.ledger_ref, args.ledger_path, "B claim ledger"
        )

    ledger = parse_yaml(raw, "B claim ledger")
    if not isinstance(ledger, dict):
        raise IncompleteError("B ledger top-level YAML value is not a mapping")

    claims = ledger.get("claims")
    if not isinstance(claims, list):
        raise IncompleteError("B ledger claims is not a list")

    records: dict[str, dict[str, Any]] = {}

    for index, row in enumerate(claims):
        description = f"B ledger claims[{index}]"
        if not isinstance(row, dict):
            raise IncompleteError(f"{description} is not a mapping")

        work_item_id = row.get("work_item_id")
        if not isinstance(work_item_id, str) or not work_item_id.strip():
            raise IncompleteError(f"{description} has no valid work_item_id")

        if work_item_id in records:
            raise IncompleteError(
                f"duplicate work_item_id in B ledger: {work_item_id}"
            )

        status = row.get("status")
        if not isinstance(status, str) or not status.strip():
            raise IncompleteError(f"{description} has no valid status")

        if "pull_request" not in row:
            raise IncompleteError(
                f"{description} is missing required field pull_request"
            )

        owner = row.get("owner_work_item")
        if not isinstance(owner, str) or not owner.strip():
            raise IncompleteError(
                f"{description} has no valid owner_work_item"
            )

        records[work_item_id] = row

    return records


def parse_baseline(path: Path) -> set[tuple[str, str]]:
    entries: set[tuple[str, str]] = set()
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise IncompleteError(f"cannot read baseline {path}: {exc}") from exc

    for number, raw in enumerate(lines, 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) != 2:
            raise IncompleteError(
                f"baseline line {number} must contain exactly KIND and id"
            )
        kind, work_item_id = parts
        if kind not in BASELINE_KINDS:
            raise IncompleteError(
                f"baseline line {number} has unknown kind {kind!r}"
            )
        entries.add((kind, work_item_id))

    return entries


def current_time(value: str | None) -> datetime:
    if value is None:
        return datetime.now(timezone.utc)
    return parse_timestamp(value, "--now")


def compare_authorities(
    a_records: dict[str, dict[str, Any]],
    b_records: dict[str, dict[str, Any]],
    now: datetime,
    grace_hours: float,
) -> tuple[list[str], list[str]]:
    """Return report lines and A-only records still inside the saga window."""
    lines: list[str] = []
    in_flight: list[str] = []

    a_ids = set(a_records)
    b_ids = set(b_records)

    for work_item_id in sorted(a_ids - b_ids):
        record = a_records[work_item_id]
        created = parse_timestamp(
            record["claim"]["created_at"],
            f"A record {work_item_id} claim.created_at",
        )
        age_hours = (now - created).total_seconds() / 3600.0

        if age_hours <= grace_hours:
            line = (
                f"IN_FLIGHT {work_item_id} "
                f"created_at={record['claim']['created_at']} "
                f"age_hours={age_hours:.2f}"
            )
            lines.append(line)
            in_flight.append(line)
        else:
            lines.append(f"A_ONLY {work_item_id}")

    for work_item_id in sorted(b_ids - a_ids):
        row = b_records[work_item_id]
        if row["status"] not in TOMBSTONE_STATUSES:
            lines.append(
                f"B_ONLY_ACTIVE {work_item_id} {row['status']}"
            )

    for work_item_id in sorted(a_ids & b_ids):
        a_record = a_records[work_item_id]
        b_record = b_records[work_item_id]

        a_status = a_record["status"]
        b_status = b_record["status"]

        if a_status != b_status:
            lines.append(
                f"STATUS_MISMATCH {work_item_id} "
                f"claim={a_status} ledger={b_status}"
            )

        a_pr = a_record["claim"].get("pull_request_number")
        b_pr = b_record["pull_request"]
        if a_pr is not None and a_pr != b_pr:
            lines.append(
                f"BINDING_MISMATCH {work_item_id} pr "
                f"claim={a_pr if a_pr is not None else 'null'} "
                f"ledger={b_pr if b_pr is not None else 'null'}"
            )

        a_path = a_record["target"]["manifest_path"]
        b_path = (
            "14-ai-development/work-items/"
            f"{b_record['owner_work_item']}/manifest.yaml"
        )
        if a_path != b_path:
            lines.append(
                f"BINDING_MISMATCH {work_item_id} work_item "
                f"claim={a_path} ledger={b_path}"
            )

    return lines, in_flight


def identity(line: str) -> tuple[str, str] | None:
    parts = line.split()
    if len(parts) < 2:
        return None
    if parts[0] in BASELINE_KINDS:
        return parts[0], parts[1]
    return None


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Compare the AID claim refs with the work-item claim registry."
    )
    parser.add_argument(
        "--claims-ref-prefix",
        default=DEFAULT_CLAIMS_REF_PREFIX,
    )
    parser.add_argument("--ledger-ref", default=DEFAULT_LEDGER_REF)
    parser.add_argument("--ledger-path", default=DEFAULT_LEDGER_PATH)
    parser.add_argument("--records-dir", default=DEFAULT_RECORDS_DIR)
    parser.add_argument("--baseline", default=DEFAULT_BASELINE)
    parser.add_argument("--grace-hours", type=float, default=DEFAULT_GRACE_HOURS)
    parser.add_argument("--now", default=None)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--format", choices=("text", "schema"), default="text")
    args = parser.parse_args()

    if args.grace_hours < 0:
        return undecidable("--grace-hours must not be negative")

    try:
        now = current_time(args.now)
        a_records = load_a_authority(args)
        b_records = load_b_authority(args)
        baseline = parse_baseline(REPO_ROOT / args.baseline)

        lines, in_flight = compare_authorities(
            a_records, b_records, now, args.grace_hours
        )

        for line in lines:
            print(line)

        drift = {
            key: line
            for line in lines
            if (key := identity(line)) is not None
        }

        observed = set(drift)
        baselined = observed & baseline
        unbaselined = observed - baseline
        stale = baseline - observed

        for kind, work_item_id in sorted(baselined):
            print(f"BASELINED {kind} {work_item_id}")

        for kind, work_item_id in sorted(stale):
            print(f"BASELINE_STALE {kind} {work_item_id}")

        violations = [
            drift[key] for key in sorted(unbaselined)
        ]

        for line in violations:
            print(f"::error::{line}")

        verdict = "VIOLATION" if violations else "PASS"

        if args.format == "schema":
            counts = Counter(kind for kind, _ in observed)
            schema = {
                "verdict": verdict,
                "a_count": len(a_records),
                "b_count": len(b_records),
                "in_flight": in_flight,
                "violations": violations,
                "baselined": [
                    drift[key] for key in sorted(baselined)
                ],
                "baseline_stale": [
                    f"{kind} {work_item_id}"
                    for kind, work_item_id in sorted(stale)
                ],
                "counts_by_kind": dict(sorted(counts.items())),
            }
            print(json.dumps(schema, sort_keys=True))

        if verdict == "PASS":
            print(
                f"claim authorities agree within policy: "
                f"A={len(a_records)} B={len(b_records)} "
                f"in_flight={len(in_flight)} "
                f"baselined={len(baselined)}"
            )
            print("CLAIM-AUTHORITY-DRIFT: PASS")
            return 0

        print("CLAIM-AUTHORITY-DRIFT: VIOLATION")
        return 1

    except (IncompleteError, OSError, ValueError) as exc:
        return undecidable(str(exc))


if __name__ == "__main__":
    sys.exit(main())
````
`````


### Delivery p3.txt

`````text
测试文件已更新，16 个用例现在 15 过 1 败。逐字失败输出：

````text
FAIL: test_16_schema_format_reports_counts (test_check_claim_authority_drift.ClaimAuthorityDriftTests.test_16_schema_format_reports_counts)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "D:\code\wt-aid445\scripts\ci\test_check_claim_authority_drift.py", line 452, in test_16_schema_format_reports_counts
    self.assertEqual(schema["in_flight"], [])
AssertionError: Lists differ: ['IN_FLIGHT AID-2026-018 created_at=2026-11-30T08:00:00Z age_hours=4.00'] != []

First list contains 1 additional elements.
First extra element 0:
'IN_FLIGHT AID-2026-018 created_at=2026-11-30T08:00:00Z age_hours=4.00'

- ['IN_FLIGHT AID-2026-018 created_at=2026-11-30T08:00:00Z age_hours=4.00']
+ []

----------------------------------------------------------------------
Ran 16 tests in 103.255s

FAILED (failures=1)

````

失败点：test_16 用 `self.add_a("AID-2026-018")`（默认 created_at `2026-11-30T08:00:00Z`）后断言 `schema["in_flight"] == []`，但 `--now` 是 `2026-11-30T12:00:00Z`，该记录 age=4h < 6h 宽限期 → 检查器正确地把它报为 IN_FLIGHT。**检查器行为正确，是断言写错了。**

请只改测试文件（必要时在 test_16 里把该 A 记录的 created_at 设成超出宽限期、或把断言改成期望那条 IN_FLIGHT），并确保 schema 断言同时覆盖 `verdict` / `a_count` / `b_count` / `in_flight` / `violations` / `baselined` / `baseline_stale` / `counts_by_kind` 的真实取值（该 repo 其余 schema 测试都这么断言），不要放空断言。

输出：`===FILE=== scripts/ci/test_check_claim_authority_drift.py` 完整全文 + `===END===`，不要解释。

当前文件全文：

````python
#!/usr/bin/env python3
"""Self-check for scripts/ci/check_claim_authority_drift.py (#1733).

Builds real temporary Git repositories and local claim refs. No remote,
GitHub API, caller-global Git configuration, or production ref is used.

    python scripts/ci/test_check_claim_authority_drift.py
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
GATE = HERE / "check_claim_authority_drift.py"

LEDGER_PATH = "ledger/work-item-claims.yaml"
RECORDS_DIR = "records"

RESULTS: list[tuple[str, bool, str]] = []


def isolated_env(tmp: Path) -> dict[str, str]:
    empty_global = tmp / "empty-global.gitconfig"
    empty_system = tmp / "empty-system.gitconfig"
    empty_global.write_text("", encoding="utf-8")
    empty_system.write_text("", encoding="utf-8")
    env = dict(os.environ)
    env.update(
        {
            "GIT_CONFIG_GLOBAL": str(empty_global),
            "GIT_CONFIG_SYSTEM": str(empty_system),
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": "self-check",
            "GIT_AUTHOR_EMAIL": "self-check@example.invalid",
            "GIT_COMMITTER_NAME": "self-check",
            "GIT_COMMITTER_EMAIL": "self-check@example.invalid",
        }
    )
    return env


def git(repo: Path, env: dict[str, str], *args: str) -> str:
    out = subprocess.run(
        ["git", *args],
        cwd=repo,
        env=env,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=True,
    )
    return out.stdout.strip()


def record(
    work_item_id: str,
    *,
    status: str = "CLAIMED",
    created_at: str = "2026-11-30T08:00:00Z",
    pr: int | None = None,
    manifest_path: str | None = None,
    missing: str | None = None,
) -> str:
    path = manifest_path or (
        f"14-ai-development/work-items/{work_item_id}/manifest.yaml"
    )
    fields = [
        "schema_version: 1",
        f"work_item_id: {work_item_id}",
        f"status: {status}",
        "",
        "claim:",
        "  principal: oahcom",
        "  actor: oahcom",
        "  issue_number: 100",
        f"  pull_request_number: {'null' if pr is None else pr}",
        "  source_branch: feat/self-check",
        f'  created_at: "{created_at}"',
        '  expires_at: "2026-12-14T08:00:00Z"',
        '  nonce: "0123456789abcdef"',
        "",
        "target:",
        f"  manifest_path: {path}",
        "",
        "provenance:",
        "  kind: live_claim",
        "  claim_commit: SELF",
        "  claim_commit_derivation: ref_object_sha",
    ]
    if missing == "nonce":
        fields.remove('  nonce: "0123456789abcdef"')
    if missing == "principal":
        fields.remove("  principal: oahcom")
    return "\n".join(fields) + "\n"


def ledger_row(
    work_item_id: str,
    *,
    status: str = "CLAIMED",
    pr: int | None = None,
    owner: str | None = None,
    method: str = "git-ref",
) -> str:
    return "\n".join(
        [
            f"- work_item_id: {work_item_id}",
            f"  status: {status}",
            "  repository: oahcom/AiMemoryBrainArchitecture",
            f"  pull_request: {'null' if pr is None else pr}",
            f"  owner_work_item: {owner or work_item_id}",
            "  claimed_at: '2026-11-30T08:00:00Z'",
            "  updated_at: '2026-11-30T08:00:00Z'",
            "  expires_at: null",
            "  head_sha: null",
            "  merge_commit_sha: null",
            "  reservation:",
            f"    method: {method}",
            "    ref: refs/heads/work-item-claims",
            "    ref_commit_sha: null",
            "  evidence: []",
            "  history: []",
        ]
    )


def make_ledger(rows: list[str]) -> str:
    return "\n".join(
        [
            "schema_version: 2",
            "registry:",
            "  repository: oahcom/AiMemoryBrainArchitecture",
            "  canonical_branch: work-item-claims",
            f"  canonical_path: {LEDGER_PATH}",
            "claims: []" if not rows else "claims:",
            *rows,
            "",
        ]
    )


class ClaimAuthorityDriftTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="claim-drift-"))
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        self.env = isolated_env(self.tmp)
        git(self.repo, self.env, "init", "-q")
        git(self.repo, self.env, "config", "user.email", "self-check@example.invalid")
        git(self.repo, self.env, "config", "user.name", "self-check")
        git(self.repo, self.env, "config", "commit.gpgsign", "false")

        (self.repo / RECORDS_DIR).mkdir()
        (self.repo / "ledger").mkdir()
        (self.repo / "baseline.txt").write_text("", encoding="utf-8")
        (self.repo / LEDGER_PATH).write_text(
            make_ledger([]), encoding="utf-8"
        )
        initial_commit = self.commit("initial")
        git(
            self.repo,
            self.env,
            "update-ref",
            "refs/heads/work-item-claims",
            initial_commit,
        )
        self.now = "2026-11-30T12:00:00Z"

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def commit(self, message: str) -> str:
        git(self.repo, self.env, "add", "-A")
        git(
            self.repo,
            self.env,
            "commit",
            "--allow-empty",
            "-qm",
            message,
        )
        return git(self.repo, self.env, "rev-parse", "HEAD")

    def write_ledger(self, rows: list[str]) -> None:
        (self.repo / LEDGER_PATH).write_text(
            make_ledger(rows), encoding="utf-8"
        )
        commit = self.commit("update ledger")
        git(
            self.repo,
            self.env,
            "update-ref",
            "refs/heads/work-item-claims",
            commit,
        )

    def add_a(
        self,
        work_item_id: str,
        *,
        status: str = "CLAIMED",
        created_at: str = "2026-11-30T08:00:00Z",
        pr: int | None = None,
        manifest_path: str | None = None,
        missing: str | None = None,
    ) -> None:
        path = self.repo / RECORDS_DIR / f"{work_item_id}.yaml"
        path.write_text(
            record(
                work_item_id,
                status=status,
                created_at=created_at,
                pr=pr,
                manifest_path=manifest_path,
                missing=missing,
            ),
            encoding="utf-8",
        )
        commit = self.commit(f"add {work_item_id}")
        git(
            self.repo,
            self.env,
            "update-ref",
            f"refs/heads/aid-claims/{work_item_id}",
            commit,
        )

    def baseline(self, *entries: str) -> None:
        (self.repo / "baseline.txt").write_text(
            "\n".join(entries) + "\n", encoding="utf-8"
        )

    def run_gate(self, *extra: str) -> tuple[int, str]:
        args = [
            sys.executable,
            str(GATE),
            "--claims-ref-prefix",
            "refs/heads/aid-claims",
            "--ledger-ref",
            "refs/heads/work-item-claims",
            "--ledger-path",
            LEDGER_PATH,
            "--records-dir",
            RECORDS_DIR,
            "--baseline",
            "baseline.txt",
            "--now",
            self.now,
            *extra,
        ]
        out = subprocess.run(
            args,
            cwd=self.repo,
            env=self.env,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            check=False,
        )
        return out.returncode, out.stdout + out.stderr

    def check_case(
        self,
        name: str,
        expected_code: int,
        expected_text: str,
        *extra: str,
    ) -> None:
        code, output = self.run_gate(*extra)
        ok = code == expected_code and expected_text in output
        RESULTS.append(
            (
                name,
                ok,
                f"exit={code} want={expected_code} "
                f"looking for {expected_text!r}\n{output}",
            )
        )
        self.assertEqual(
            code,
            expected_code,
            f"{name}\n{output}",
        )
        self.assertIn(expected_text, output, name)

    def test_01_matching_authorities_pass(self) -> None:
        item = "AID-2026-001"
        self.add_a(item)
        self.write_ledger([ledger_row(item)])
        self.check_case("matching authorities", 0, "CLAIM-AUTHORITY-DRIFT: PASS")

    def test_02_old_a_only_fails(self) -> None:
        self.add_a(
            "AID-2026-002",
            created_at="2026-11-30T01:00:00Z",
        )
        self.check_case("old A-only claim", 1, "A_ONLY AID-2026-002")

    def test_03_recent_a_only_is_in_flight(self) -> None:
        self.add_a(
            "AID-2026-003",
            created_at="2026-11-30T11:00:00Z",
        )
        self.check_case("recent A-only claim", 0, "IN_FLIGHT AID-2026-003")

    def test_04_active_b_only_fails(self) -> None:
        self.write_ledger([ledger_row("AID-2026-004")])
        self.check_case("active B-only claim", 1, "B_ONLY_ACTIVE AID-2026-004")

    def test_05_b_tombstone_passes(self) -> None:
        self.write_ledger(
            [ledger_row("AID-2026-005", status="MERGED")]
        )
        self.check_case("B tombstone", 0, "CLAIM-AUTHORITY-DRIFT: PASS")

    def test_06_status_mismatch_fails(self) -> None:
        item = "AID-2026-006"
        self.add_a(item, status="CLAIMED")
        self.write_ledger([ledger_row(item, status="ABANDONED")])
        self.check_case("status mismatch", 1, "STATUS_MISMATCH AID-2026-006")

    def test_07_pr_binding_mismatch_fails(self) -> None:
        item = "AID-2026-007"
        self.add_a(item, pr=1770)
        self.write_ledger([ledger_row(item, pr=1771)])
        self.check_case("PR binding mismatch", 1, "BINDING_MISMATCH AID-2026-007 pr")

    def test_08_work_item_path_mismatch_fails(self) -> None:
        item = "AID-2026-008"
        self.add_a(item)
        self.write_ledger(
            [ledger_row(item, owner="AID-2026-999")]
        )
        self.check_case(
            "work-item path mismatch",
            1,
            "BINDING_MISMATCH AID-2026-008 work_item",
        )

    def test_09_missing_a_required_field_is_incomplete(self) -> None:
        self.add_a("AID-2026-009", missing="nonce")
        self.check_case("missing A field", 2, "INCOMPLETE")

    def test_10_invalid_ledger_yaml_is_incomplete(self) -> None:
        path = self.repo / LEDGER_PATH
        path.write_text("claims: [this: is: invalid\n", encoding="utf-8")
        commit = self.commit("invalid ledger")
        git(
            self.repo,
            self.env,
            "update-ref",
            "refs/heads/work-item-claims",
            commit,
        )
        self.check_case("invalid ledger YAML", 2, "INCOMPLETE")

    def test_11_missing_ledger_ref_is_incomplete(self) -> None:
        self.check_case(
            "missing ledger ref",
            2,
            "INCOMPLETE",
            "--ledger-ref",
            "refs/heads/does-not-exist",
        )

    def test_12_offline_mismatch_is_detected(self) -> None:
        self.add_a(
            "AID-2026-012",
            created_at="2026-11-30T01:00:00Z",
        )
        self.write_ledger([])
        self.check_case(
            "offline mismatch",
            1,
            "A_ONLY AID-2026-012",
            "--offline",
        )

    def test_13_offline_without_records_directory_passes(self) -> None:
        shutil.rmtree(self.repo / RECORDS_DIR)
        self.write_ledger([])
        self.check_case(
            "offline absent records directory",
            0,
            "CLAIM-AUTHORITY-DRIFT: PASS",
            "--offline",
        )

    def test_14_baseline_absorbs_known_drift_and_not_new_drift(self) -> None:
        known_drift = "AID-2026-014"
        new_drift = "AID-2026-015"

        self.write_ledger([ledger_row(known_drift)])
        self.baseline(f"B_ONLY_ACTIVE {known_drift}")

        self.check_case(
            "baseline absorbs known drift",
            0,
            "BASELINED B_ONLY_ACTIVE AID-2026-014",
        )

        self.write_ledger(
            [
                ledger_row(known_drift),
                ledger_row(new_drift),
            ]
        )

        self.check_case(
            "new drift outside baseline fails",
            1,
            "B_ONLY_ACTIVE AID-2026-015",
        )

    def test_15_stale_baseline_does_not_fail(self) -> None:
        self.baseline("A_ONLY AID-2026-999")
        self.check_case(
            "stale baseline passes",
            0,
            "BASELINE_STALE A_ONLY AID-2026-999",
        )

    def test_16_schema_format_reports_counts(self) -> None:
        self.add_a("AID-2026-018")
        code, output = self.run_gate("--format", "schema")
        self.assertEqual(code, 0, output)

        schema_lines = [
            line
            for line in output.splitlines()
            if line.startswith("{") and '"verdict"' in line
        ]
        self.assertEqual(
            len(schema_lines),
            1,
            f"expected exactly one schema JSON line:\n{output}",
        )

        schema = json.loads(schema_lines[0])
        self.assertEqual(schema["a_count"], 1)
        self.assertEqual(schema["b_count"], 0)
        self.assertEqual(schema["verdict"], "PASS")
        self.assertEqual(schema["in_flight"], [])
        self.assertEqual(schema["violations"], [])
        self.assertEqual(schema["baselined"], [])
        self.assertEqual(schema["counts_by_kind"], {})


def main() -> int:
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(
        ClaimAuthorityDriftTests
    )
    result = unittest.TextTestRunner(verbosity=0).run(suite)

    for name, ok, detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
        if not ok:
            print("  " + detail.replace("\n", "\n  "))

    total = result.testsRun
    failed = len(result.failures) + len(result.errors)
    print(f"\n{total - failed}/{total} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
````
`````


### Delivery p4.txt

`````text
只剩一行断言错，其余 15 个用例全绿。逐字失败：

````text
FAIL: test_16_schema_format_reports_counts (test_check_claim_authority_drift.ClaimAuthorityDriftTests.test_16_schema_format_reports_counts)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "D:\code\wt-aid445\scripts\ci\test_check_claim_authority_drift.py", line 462, in test_16_schema_format_reports_counts
    self.assertIs(schema["baseline_stale"], False)
AssertionError: [] is not False

Ran 16 tests in 86.611s
FAILED (failures=1)
````

检查器在 `--format schema` 里把 `baseline_stale` 输出为**列表**（当前无 stale 条目 → `[]`），这是正确形状；测试用 `assertIs(..., False)` 断言类型错误。

只改这一行：改成 `self.assertEqual(schema["baseline_stale"], [])`。不要动其他断言、不要放宽、不要改检查器。

输出：`===FILE=== scripts/ci/test_check_claim_authority_drift.py` 完整全文 + `===END===`。

当前文件全文：

````python
#!/usr/bin/env python3
"""Self-check for scripts/ci/check_claim_authority_drift.py (#1733).

Builds real temporary Git repositories and local claim refs. No remote,
GitHub API, caller-global Git configuration, or production ref is used.

    python scripts/ci/test_check_claim_authority_drift.py
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
GATE = HERE / "check_claim_authority_drift.py"

LEDGER_PATH = "ledger/work-item-claims.yaml"
RECORDS_DIR = "records"

RESULTS: list[tuple[str, bool, str]] = []


def isolated_env(tmp: Path) -> dict[str, str]:
    empty_global = tmp / "empty-global.gitconfig"
    empty_system = tmp / "empty-system.gitconfig"
    empty_global.write_text("", encoding="utf-8")
    empty_system.write_text("", encoding="utf-8")
    env = dict(os.environ)
    env.update(
        {
            "GIT_CONFIG_GLOBAL": str(empty_global),
            "GIT_CONFIG_SYSTEM": str(empty_system),
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": "self-check",
            "GIT_AUTHOR_EMAIL": "self-check@example.invalid",
            "GIT_COMMITTER_NAME": "self-check",
            "GIT_COMMITTER_EMAIL": "self-check@example.invalid",
        }
    )
    return env


def git(repo: Path, env: dict[str, str], *args: str) -> str:
    out = subprocess.run(
        ["git", *args],
        cwd=repo,
        env=env,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=True,
    )
    return out.stdout.strip()


def record(
    work_item_id: str,
    *,
    status: str = "CLAIMED",
    created_at: str = "2026-11-30T08:00:00Z",
    pr: int | None = None,
    manifest_path: str | None = None,
    missing: str | None = None,
) -> str:
    path = manifest_path or (
        f"14-ai-development/work-items/{work_item_id}/manifest.yaml"
    )
    fields = [
        "schema_version: 1",
        f"work_item_id: {work_item_id}",
        f"status: {status}",
        "",
        "claim:",
        "  principal: oahcom",
        "  actor: oahcom",
        "  issue_number: 100",
        f"  pull_request_number: {'null' if pr is None else pr}",
        "  source_branch: feat/self-check",
        f'  created_at: "{created_at}"',
        '  expires_at: "2026-12-14T08:00:00Z"',
        '  nonce: "0123456789abcdef"',
        "",
        "target:",
        f"  manifest_path: {path}",
        "",
        "provenance:",
        "  kind: live_claim",
        "  claim_commit: SELF",
        "  claim_commit_derivation: ref_object_sha",
    ]
    if missing == "nonce":
        fields.remove('  nonce: "0123456789abcdef"')
    if missing == "principal":
        fields.remove("  principal: oahcom")
    return "\n".join(fields) + "\n"


def ledger_row(
    work_item_id: str,
    *,
    status: str = "CLAIMED",
    pr: int | None = None,
    owner: str | None = None,
    method: str = "git-ref",
) -> str:
    return "\n".join(
        [
            f"- work_item_id: {work_item_id}",
            f"  status: {status}",
            "  repository: oahcom/AiMemoryBrainArchitecture",
            f"  pull_request: {'null' if pr is None else pr}",
            f"  owner_work_item: {owner or work_item_id}",
            "  claimed_at: '2026-11-30T08:00:00Z'",
            "  updated_at: '2026-11-30T08:00:00Z'",
            "  expires_at: null",
            "  head_sha: null",
            "  merge_commit_sha: null",
            "  reservation:",
            f"    method: {method}",
            "    ref: refs/heads/work-item-claims",
            "    ref_commit_sha: null",
            "  evidence: []",
            "  history: []",
        ]
    )


def make_ledger(rows: list[str]) -> str:
    return "\n".join(
        [
            "schema_version: 2",
            "registry:",
            "  repository: oahcom/AiMemoryBrainArchitecture",
            "  canonical_branch: work-item-claims",
            f"  canonical_path: {LEDGER_PATH}",
            "claims: []" if not rows else "claims:",
            *rows,
            "",
        ]
    )


class ClaimAuthorityDriftTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="claim-drift-"))
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        self.env = isolated_env(self.tmp)
        git(self.repo, self.env, "init", "-q")
        git(self.repo, self.env, "config", "user.email", "self-check@example.invalid")
        git(self.repo, self.env, "config", "user.name", "self-check")
        git(self.repo, self.env, "config", "commit.gpgsign", "false")

        (self.repo / RECORDS_DIR).mkdir()
        (self.repo / "ledger").mkdir()
        (self.repo / "baseline.txt").write_text("", encoding="utf-8")
        (self.repo / LEDGER_PATH).write_text(
            make_ledger([]), encoding="utf-8"
        )
        initial_commit = self.commit("initial")
        git(
            self.repo,
            self.env,
            "update-ref",
            "refs/heads/work-item-claims",
            initial_commit,
        )
        self.now = "2026-11-30T12:00:00Z"

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def commit(self, message: str) -> str:
        git(self.repo, self.env, "add", "-A")
        git(
            self.repo,
            self.env,
            "commit",
            "--allow-empty",
            "-qm",
            message,
        )
        return git(self.repo, self.env, "rev-parse", "HEAD")

    def write_ledger(self, rows: list[str]) -> None:
        (self.repo / LEDGER_PATH).write_text(
            make_ledger(rows), encoding="utf-8"
        )
        commit = self.commit("update ledger")
        git(
            self.repo,
            self.env,
            "update-ref",
            "refs/heads/work-item-claims",
            commit,
        )

    def add_a(
        self,
        work_item_id: str,
        *,
        status: str = "CLAIMED",
        created_at: str = "2026-11-30T08:00:00Z",
        pr: int | None = None,
        manifest_path: str | None = None,
        missing: str | None = None,
    ) -> None:
        path = self.repo / RECORDS_DIR / f"{work_item_id}.yaml"
        path.write_text(
            record(
                work_item_id,
                status=status,
                created_at=created_at,
                pr=pr,
                manifest_path=manifest_path,
                missing=missing,
            ),
            encoding="utf-8",
        )
        commit = self.commit(f"add {work_item_id}")
        git(
            self.repo,
            self.env,
            "update-ref",
            f"refs/heads/aid-claims/{work_item_id}",
            commit,
        )

    def baseline(self, *entries: str) -> None:
        (self.repo / "baseline.txt").write_text(
            "\n".join(entries) + "\n", encoding="utf-8"
        )

    def run_gate(self, *extra: str) -> tuple[int, str]:
        args = [
            sys.executable,
            str(GATE),
            "--claims-ref-prefix",
            "refs/heads/aid-claims",
            "--ledger-ref",
            "refs/heads/work-item-claims",
            "--ledger-path",
            LEDGER_PATH,
            "--records-dir",
            RECORDS_DIR,
            "--baseline",
            "baseline.txt",
            "--now",
            self.now,
            *extra,
        ]
        out = subprocess.run(
            args,
            cwd=self.repo,
            env=self.env,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            check=False,
        )
        return out.returncode, out.stdout + out.stderr

    def check_case(
        self,
        name: str,
        expected_code: int,
        expected_text: str,
        *extra: str,
    ) -> None:
        code, output = self.run_gate(*extra)
        ok = code == expected_code and expected_text in output
        RESULTS.append(
            (
                name,
                ok,
                f"exit={code} want={expected_code} "
                f"looking for {expected_text!r}\n{output}",
            )
        )
        self.assertEqual(
            code,
            expected_code,
            f"{name}\n{output}",
        )
        self.assertIn(expected_text, output, name)

    def test_01_matching_authorities_pass(self) -> None:
        item = "AID-2026-001"
        self.add_a(item)
        self.write_ledger([ledger_row(item)])
        self.check_case("matching authorities", 0, "CLAIM-AUTHORITY-DRIFT: PASS")

    def test_02_old_a_only_fails(self) -> None:
        self.add_a(
            "AID-2026-002",
            created_at="2026-11-30T01:00:00Z",
        )
        self.check_case("old A-only claim", 1, "A_ONLY AID-2026-002")

    def test_03_recent_a_only_is_in_flight(self) -> None:
        self.add_a(
            "AID-2026-003",
            created_at="2026-11-30T11:00:00Z",
        )
        self.check_case("recent A-only claim", 0, "IN_FLIGHT AID-2026-003")

    def test_04_active_b_only_fails(self) -> None:
        self.write_ledger([ledger_row("AID-2026-004")])
        self.check_case("active B-only claim", 1, "B_ONLY_ACTIVE AID-2026-004")

    def test_05_b_tombstone_passes(self) -> None:
        self.write_ledger(
            [ledger_row("AID-2026-005", status="MERGED")]
        )
        self.check_case("B tombstone", 0, "CLAIM-AUTHORITY-DRIFT: PASS")

    def test_06_status_mismatch_fails(self) -> None:
        item = "AID-2026-006"
        self.add_a(item, status="CLAIMED")
        self.write_ledger([ledger_row(item, status="ABANDONED")])
        self.check_case("status mismatch", 1, "STATUS_MISMATCH AID-2026-006")

    def test_07_pr_binding_mismatch_fails(self) -> None:
        item = "AID-2026-007"
        self.add_a(item, pr=1770)
        self.write_ledger([ledger_row(item, pr=1771)])
        self.check_case("PR binding mismatch", 1, "BINDING_MISMATCH AID-2026-007 pr")

    def test_08_work_item_path_mismatch_fails(self) -> None:
        item = "AID-2026-008"
        self.add_a(item)
        self.write_ledger(
            [ledger_row(item, owner="AID-2026-999")]
        )
        self.check_case(
            "work-item path mismatch",
            1,
            "BINDING_MISMATCH AID-2026-008 work_item",
        )

    def test_09_missing_a_required_field_is_incomplete(self) -> None:
        self.add_a("AID-2026-009", missing="nonce")
        self.check_case("missing A field", 2, "INCOMPLETE")

    def test_10_invalid_ledger_yaml_is_incomplete(self) -> None:
        path = self.repo / LEDGER_PATH
        path.write_text("claims: [this: is: invalid\n", encoding="utf-8")
        commit = self.commit("invalid ledger")
        git(
            self.repo,
            self.env,
            "update-ref",
            "refs/heads/work-item-claims",
            commit,
        )
        self.check_case("invalid ledger YAML", 2, "INCOMPLETE")

    def test_11_missing_ledger_ref_is_incomplete(self) -> None:
        self.check_case(
            "missing ledger ref",
            2,
            "INCOMPLETE",
            "--ledger-ref",
            "refs/heads/does-not-exist",
        )

    def test_12_offline_mismatch_is_detected(self) -> None:
        self.add_a(
            "AID-2026-012",
            created_at="2026-11-30T01:00:00Z",
        )
        self.write_ledger([])
        self.check_case(
            "offline mismatch",
            1,
            "A_ONLY AID-2026-012",
            "--offline",
        )

    def test_13_offline_without_records_directory_passes(self) -> None:
        shutil.rmtree(self.repo / RECORDS_DIR)
        self.write_ledger([])
        self.check_case(
            "offline absent records directory",
            0,
            "CLAIM-AUTHORITY-DRIFT: PASS",
            "--offline",
        )

    def test_14_baseline_absorbs_known_drift_and_not_new_drift(self) -> None:
        known_drift = "AID-2026-014"
        new_drift = "AID-2026-015"

        self.write_ledger([ledger_row(known_drift)])
        self.baseline(f"B_ONLY_ACTIVE {known_drift}")

        self.check_case(
            "baseline absorbs known drift",
            0,
            "BASELINED B_ONLY_ACTIVE AID-2026-014",
        )

        self.write_ledger(
            [
                ledger_row(known_drift),
                ledger_row(new_drift),
            ]
        )

        self.check_case(
            "new drift outside baseline fails",
            1,
            "B_ONLY_ACTIVE AID-2026-015",
        )

    def test_15_stale_baseline_does_not_fail(self) -> None:
        self.baseline("A_ONLY AID-2026-999")
        self.check_case(
            "stale baseline passes",
            0,
            "BASELINE_STALE A_ONLY AID-2026-999",
        )

    def test_16_schema_format_reports_counts(self) -> None:
        item = "AID-2026-018"
        self.add_a(item)
        code, output = self.run_gate("--format", "schema")
        self.assertEqual(code, 0, output)

        schema_lines = [
            line
            for line in output.splitlines()
            if line.startswith("{") and '"verdict"' in line
        ]
        self.assertEqual(
            len(schema_lines),
            1,
            f"expected exactly one schema JSON line:\n{output}",
        )

        schema = json.loads(schema_lines[0])
        self.assertEqual(schema["verdict"], "PASS")
        self.assertEqual(schema["a_count"], 1)
        self.assertEqual(schema["b_count"], 0)
        self.assertEqual(
            schema["in_flight"],
            [
                "IN_FLIGHT AID-2026-018 "
                "created_at=2026-11-30T08:00:00Z age_hours=4.00"
            ],
        )
        self.assertEqual(schema["violations"], [])
        self.assertEqual(schema["baselined"], [])
        self.assertIs(schema["baseline_stale"], False)
        self.assertEqual(schema["counts_by_kind"], {})


def main() -> int:
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(
        ClaimAuthorityDriftTests
    )
    result = unittest.TextTestRunner(verbosity=0).run(suite)

    for name, ok, detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
        if not ok:
            print("  " + detail.replace("\n", "\n  "))

    total = result.testsRun
    failed = len(result.failures) + len(result.errors)
    print(f"\n{total - failed}/{total} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
````
`````


### Delivery p5.txt

`````text
自测 16/16 全绿，实跑也 PASS。现在两件事，一次给齐。

## 任务 A：基线补两行

检查器对真实 refs 实跑（2026-11-30T09:15Z 左右）输出：

````text
IN_FLIGHT AID-2026-425 created_at=2026-11-30T03:30:51Z age_hours=5.68
IN_FLIGHT AID-2026-428 created_at=2026-11-30T03:36:34Z age_hours=5.58
... (32 条 B_ONLY_ACTIVE 已基线化)
STATUS_MISMATCH AID-2026-406 claim=CLAIMED ledger=ABANDONED
claim authorities agree within policy: A=31 B=229 in_flight=4 baselined=33
CLAIM-AUTHORITY-DRIFT: PASS
````

AID-2026-425 与 AID-2026-428 的 A claim 建于今天 03:30Z 左右，B 投影始终没落地，即将越过 6 小时宽限期 → 会从 IN_FLIGHT 变成 `A_ONLY` VIOLATION，把门禁打红。所以基线必须补 `A_ONLY AID-2026-425` 与 `A_ONLY AID-2026-428` 两行（并在注释里写明：这两条 claim 的 B 投影在宽限期内未落地，属于 #1733 saga 的永久丢失案例，修复后删行即可）。其余内容不要动。

## 任务 B：GitHub Issue 标题与正文

这是本工作项的跟踪 Issue，正文按仓库 Issue 模板（`.github/ISSUE_TEMPLATE/session-evidence.md`）的章节与字段名逐字来：`## Summary`、`## AI-assisted work`、`## Session evidence reference(s)`、`## Related issue(s)`、`## Acceptance criteria`。

硬要求：
- `## AI-assisted work` 下第一行非空内容必须是 `YES`。
- `## Session evidence reference(s)` 下第一行非空内容必须是 `14-ai-development/work-items/AID-2026-464/session-evidence.md`。
- `## Related issue(s)` 下写 `N/A`（本 Issue 是该项的跟踪 Issue，没有上游 Issue）。
- 正文里出现的**每个仓库路径单独成行**，禁止用 `、` `,` `;` 把两条路径串在一行。
- 标题一行，英文，具体到能力，不要 "improve"、"misc" 这类空话。

事实（写 Issue 用）：
- 工作项 id：`AID-2026-464`（AID-2026-445 已被并行工作占用，顺延到 449）。
- 能力：新增 `scripts/ci/check_claim_authority_drift.py`，比较 A（`refs/heads/aid-claims/<AID>` 分支里的 `scripts/ci/aid-claims/records/<AID>.yaml`）与 B（`refs/heads/work-item-claims` 上的 `14-ai-development/work-items/registry/work-item-claims.yaml`）对同一个 work item id 的结论，把「两边永久分叉而两道既有门禁各自 PASS」变成可 required 的门禁。
- 缺陷背景：PR #1733（main tip 58668e08f）加了 A→B 投影写入，但没有任何检查器断言两边一致；写入失败/手工补录/并发 claim 会造成永久分叉。
- 四种违规：只在 A（超出宽限期）、只在 B 且活跃态、status 不一致、PR 或 work-item 路径绑定不一致。fail-closed：读不到 ref / YAML 不可解析 / 记录缺必填字段 → exit 2 INCOMPLETE。退出码 0/1/2。`--offline` 模式用本地记录 + 本地 ledger。自带 16 用例自测（临时 git 仓库、不联网）。新增 `.github/workflows/claim-authority-drift.yml`，`pull_request` 与 `merge_group` 两条事件都声明，job 显示名即将来 required context `Claim authority drift`。
- 实施会话：ChatGPT 会话 `6b0d3678-ea64-83ec-b7b4-0e1dc5b746f2`，内容由该会话逐字产出，执行方只做投递/落盘/验证。
- 已知历史漂移由棘轮基线 `scripts/ci/baselines/claim-authority-drift.txt` 吸收（32 条 B-only 活跃遗留占位 + AID-2026-406 状态分歧 + 2 条 A-only 永久丢失），新增漂移一律 exit 1；条目修复后删行，stale 不失败。

输出格式：

===FILE=== scripts/ci/baselines/claim-authority-drift.txt
（完整文件）
===FILE=== ISSUE_TITLE
（一行标题）
===FILE=== ISSUE_BODY
（完整正文，Markdown）
===END===

当前基线文件全文：

````text
# Ratchet baseline for historical drift predating the #1733 DUAL-AUTHORITY
# projection. It records legacy active B-only migration reservations and the
# status disagreement for AID-2026-406.
#
# New drift of these kinds always exits 1 unless explicitly added through a
# separately reviewed baseline change. Remove an entry when its disagreement
# is repaired. A stale entry is informational and does not fail the gate.

B_ONLY_ACTIVE AID-2026-034
B_ONLY_ACTIVE AID-2026-262
B_ONLY_ACTIVE AID-2026-263
B_ONLY_ACTIVE AID-2026-313
B_ONLY_ACTIVE AID-2026-336
B_ONLY_ACTIVE AID-2026-350
B_ONLY_ACTIVE AID-2026-356
B_ONLY_ACTIVE AID-2026-357
B_ONLY_ACTIVE AID-2026-383
B_ONLY_ACTIVE AID-2026-384
B_ONLY_ACTIVE AID-2026-385
B_ONLY_ACTIVE AID-2026-386
B_ONLY_ACTIVE AID-2026-387
B_ONLY_ACTIVE AID-2026-388
B_ONLY_ACTIVE AID-2026-396
B_ONLY_ACTIVE AID-2026-402
B_ONLY_ACTIVE AID-2026-404
B_ONLY_ACTIVE AID-2026-408
B_ONLY_ACTIVE AID-2026-410
B_ONLY_ACTIVE AID-2026-411
B_ONLY_ACTIVE AID-2026-413
B_ONLY_ACTIVE AID-2026-414
B_ONLY_ACTIVE AID-2026-415
B_ONLY_ACTIVE AID-2026-416
B_ONLY_ACTIVE AID-2026-417
B_ONLY_ACTIVE AID-2026-418
B_ONLY_ACTIVE AID-2026-419
B_ONLY_ACTIVE AID-2026-420
B_ONLY_ACTIVE AID-2026-421
B_ONLY_ACTIVE AID-2026-422
B_ONLY_ACTIVE AID-2026-423
B_ONLY_ACTIVE AID-2026-426

STATUS_MISMATCH AID-2026-406
````
`````
