# 任务：让「Audit red required merges」区分未处置与已处置的红合并（PR B）

你是本仓库（oahcom/AiMemoryBrainArchitecture）的治理工程师。仓库所有进入 PR 的文字必须由你产出；执行方只做机械落地与复验。

## Owner 已下的裁决（不得改判，只需实现）
`Audit red required merges` 固定 `--since 2026-11-28T00:00:00Z --limit 200` + **shrink-only baseline**；新出现的「红着被合并」的 PR 不入 baseline 就永久红，**不会自愈**。当前 main 上已因此长期红。Owner 裁决：
- **不允许把红合并写进 baseline 来变绿**（那等于给违规发豁免）。
- 正确做法是让门禁区分两类：① 尚未处置的红合并（真缺陷，必须红）；② 已登记处置（有 follow-up PR 或明确记录）的红合并（可放行）。因此需要你设计一个**处置登记**机制（例如在同一 baseline 文件里新增 `remediated:` 段，要求每条含 PR 号 + 处置说明 + 日期，且只允许**新增登记**、不允许删除既有条目），并给出对既有红合并的一次性登记内容（按实际数据生成，不许编造）。
- 若你判断更简洁的路径是「把该门禁从 required 改为 report-only，另设一个只审计最近 N 小时的窗口」，也可以采纳，但必须在 PR 正文写明取舍理由。

## 已核实的环境事实（不要重做归因）
- 该检查名就是 `Audit red required merges`；工作流 `.github/workflows/red-required-merges.yml`，触发 `push: main` / 每日 cron / workflow_dispatch，固定 `--since 2026-11-28T00:00:00Z --limit 200`，baseline `scripts/ci/baselines/red-required-merges.txt`。
- 它**不在** 19 个 required context 之内（不阻塞合并），红只体现在 main 的 check 上。
- main 最新提交 `8edd801145ee5cc691682dd63c6a94773b7ef8b5`（2026-11-30T14:30:52Z）上该 check = FAILURE。
- 现有 baseline 只有 2 条：#1543 与 #1550 的 `Repository hygiene (hard gate)` failure（HEAD 文件里已带注释说明来源）。
- 该门禁由 #1666 引入（AID-2026-034），#1778 追加了 supersession 审计（`REQUIRED_CONTEXT_SUPERSESSION`）。
- `--format schema` 与 text 两种输出；结论集合包括 `failure` / `cancelled` / `timed_out` 等；`MISSING` 不在 ratchet 内。

## 实测数据（授权：这是本地上报口径，不是 CI 输出）
执行方用 GraphQL（本机 token 是 App 型，REST 403）重建了 `merged:>=2026-11-28` 的 208 个已合并 PR 的 head check runs，并按 `check_red_required_merges.py` 的同一算法（completed 且 completedAt <= mergedAt 的每 context 最新一次运行，非 success 即红，MISSING 排除）得到下表。**这些是你可用的唯一既有红合并数据源；不得增补、不得臆造 PR 号或时间戳。**

共 49 条，覆盖 41 个 PR：
PR 1477 | RED_REQUIRED_MERGE a0500d5196dc990d899d8ccaca2e270faaf29efc | Session Evidence | failure | 2026-11-28T00:16:23Z | 2026-11-28T00:20:19Z
PR 1470 | RED_REQUIRED_MERGE 1a15032fc686dd405b96b6b3b385d0d0f4267d9a | Session Evidence | failure | 2026-11-27T09:29:53Z | 2026-11-28T00:23:42Z
PR 1449 | RED_REQUIRED_MERGE 473f06d76f7a06ff91615a2dae0ddd75295391c0 | Session Evidence | failure | 2026-11-28T01:01:38Z | 2026-11-28T01:05:27Z
PR 1505 | RED_REQUIRED_MERGE 1641ea16be6e44a632463a2a758e301901a99593 | GOV-DOC-001 structural checks | cancelled | 2026-11-28T02:47:55Z | 2026-11-28T02:51:04Z
PR 1468 | RED_REQUIRED_MERGE 79545846ad844b5c588406581561fd5a859f4153 | GOV-DOC-001 structural checks | cancelled | 2026-11-28T04:03:46Z | 2026-11-28T04:09:18Z
PR 1468 | RED_REQUIRED_MERGE 79545846ad844b5c588406581561fd5a859f4153 | Session identity ratchet | failure | 2026-11-28T04:03:45Z | 2026-11-28T04:09:18Z
PR 1478 | RED_REQUIRED_MERGE 5ce2491275841d93f59e295a1741599b28ab16fb | Session identity ratchet | failure | 2026-11-28T04:13:00Z | 2026-11-28T04:14:34Z
PR 1526 | RED_REQUIRED_MERGE e40268e1231920bb4520fda02134cb395a2c039a | GOV-DOC-001 structural checks | cancelled | 2026-11-28T04:16:19Z | 2026-11-28T04:19:03Z
PR 1526 | RED_REQUIRED_MERGE e40268e1231920bb4520fda02134cb395a2c039a | Session identity ratchet | failure | 2026-11-28T04:16:23Z | 2026-11-28T04:19:03Z
PR 1489 | RED_REQUIRED_MERGE 4bed709ca5ec8b032931febdd1a22aa30bf93a8c | Session identity ratchet | failure | 2026-11-28T04:17:40Z | 2026-11-28T04:27:21Z
PR 1509 | RED_REQUIRED_MERGE bf7fd91cbb3ccad4d2dba5662b14b849e446d706 | Session identity ratchet | failure | 2026-11-28T04:24:39Z | 2026-11-28T04:30:11Z
PR 1528 | RED_REQUIRED_MERGE c72ba09685eff8f4e00cbf05182dcfdf5d1815a4 | Session identity ratchet | failure | 2026-11-28T04:31:15Z | 2026-11-28T04:34:43Z
PR 1527 | RED_REQUIRED_MERGE 3162d7ed13a8544e45769ec158a6bed8860076d1 | Session identity ratchet | failure | 2026-11-28T04:40:01Z | 2026-11-28T04:43:44Z
PR 1513 | RED_REQUIRED_MERGE 6c6f8cfe82d615048cd6379642079c946af71303 | Session identity ratchet | failure | 2026-11-28T04:40:40Z | 2026-11-28T04:50:32Z
PR 1512 | RED_REQUIRED_MERGE 2ab66153dbcdd8a8f2d68d234914751a748a8f74 | Session identity ratchet | failure | 2026-11-28T04:38:03Z | 2026-11-28T04:51:53Z
PR 1524 | RED_REQUIRED_MERGE f0843a8f38a420883921cfda96b515204967f885 | Session identity ratchet | failure | 2026-11-28T04:43:37Z | 2026-11-28T04:53:14Z
PR 1543 | RED_REQUIRED_MERGE 87e83795dbef99dff98a0d48d6fed28e3a768578 | Repository hygiene (hard gate) | failure | 2026-11-28T06:23:05Z | 2026-11-28T07:28:11Z
PR 1543 | RED_REQUIRED_MERGE 87e83795dbef99dff98a0d48d6fed28e3a768578 | Session Evidence | failure | 2026-11-28T06:22:48Z | 2026-11-28T07:28:11Z
PR 1543 | RED_REQUIRED_MERGE 87e83795dbef99dff98a0d48d6fed28e3a768578 | Session identity ratchet | failure | 2026-11-28T06:22:59Z | 2026-11-28T07:28:11Z
PR 1550 | RED_REQUIRED_MERGE 0194920a0b5e9c297d5baf92b236741386260404 | Repository hygiene (hard gate) | failure | 2026-11-28T06:27:59Z | 2026-11-28T07:28:16Z
PR 1550 | RED_REQUIRED_MERGE 0194920a0b5e9c297d5baf92b236741386260404 | Session Evidence | failure | 2026-11-28T06:27:42Z | 2026-11-28T07:28:16Z
PR 1487 | RED_REQUIRED_MERGE f026c5f4c60172a1feee53bfe2325ff2c6257e42 | Session Evidence | failure | 2026-11-28T07:31:29Z | 2026-11-28T07:51:02Z
PR 1554 | RED_REQUIRED_MERGE 5fc2acb460d2c96d0a600b55866255ec43e998b6 | Session Evidence | failure | 2026-11-28T07:49:37Z | 2026-11-28T07:52:12Z
PR 1557 | RED_REQUIRED_MERGE 73b3ebbee1a77b05e361990e0fd9f0911e00f097 | Session Evidence | failure | 2026-11-28T08:16:10Z | 2026-11-28T08:18:05Z
PR 1560 | RED_REQUIRED_MERGE d1ee214afa204c02ebeda327bdb5a617b22a9ba2 | GOV-DOC-001 structural checks | cancelled | 2026-11-29T04:31:29Z | 2026-11-29T04:41:37Z
PR 1577 | RED_REQUIRED_MERGE c8e44157df6d8c0b15f214a711b65fac69f43810 | Session identity preflight | failure | 2026-11-29T04:44:53Z | 2026-11-29T04:47:02Z
PR 1570 | RED_REQUIRED_MERGE 84b1454bdd31914417c4ded3a46dab4a4396fc19 | GOV-DOC-001 structural checks | cancelled | 2026-11-29T05:21:48Z | 2026-11-29T05:23:33Z
PR 1570 | RED_REQUIRED_MERGE 84b1454bdd31914417c4ded3a46dab4a4396fc19 | Session identity ratchet | failure | 2026-11-29T05:22:01Z | 2026-11-29T05:23:33Z
PR 1570 | RED_REQUIRED_MERGE 84b1454bdd31914417c4ded3a46dab4a4396fc19 | Session identity preflight | failure | 2026-11-29T05:21:52Z | 2026-11-29T05:23:33Z
PR 1592 | RED_REQUIRED_MERGE d2d5e94d048484894f3f6397757f2e27153986ff | Session Evidence | failure | 2026-11-29T05:31:17Z | 2026-11-29T05:39:17Z
PR 1590 | RED_REQUIRED_MERGE 5bb09bdf668003f14281f4166973d8e3b04ada88 | Session identity ratchet | failure | 2026-11-29T05:39:21Z | 2026-11-29T05:40:23Z
PR 1604 | RED_REQUIRED_MERGE 7debef2cae34856892f1ee03cdde8e89410bf6a4 | Session Evidence | failure | 2026-11-29T05:46:31Z | 2026-11-29T05:58:30Z
PR 1604 | RED_REQUIRED_MERGE 7debef2cae34856892f1ee03cdde8e89410bf6a4 | Session identity ratchet | failure | 2026-11-29T05:46:58Z | 2026-11-29T05:58:30Z
PR 1616 | RED_REQUIRED_MERGE 67a02bb4af501c6519c69cce0a9c3ee5ed616e54 | Session identity ratchet | failure | 2026-11-29T06:05:59Z | 2026-11-29T06:07:30Z
PR 1609 | RED_REQUIRED_MERGE b06f66f101c4bd78469458090e0047315ed4e7ce | Session identity ratchet | failure | 2026-11-29T06:11:08Z | 2026-11-29T06:13:23Z
PR 1631 | RED_REQUIRED_MERGE ecddc9a3567b8c29adcf30a943e3621613bcba00 | GOV-DOC-001 structural checks | cancelled | 2026-11-29T06:29:17Z | 2026-11-29T06:33:19Z
PR 1596 | RED_REQUIRED_MERGE d7f1a5a52810645ae2acadfbda1416564c0c7aab | GOV-DOC-001 structural checks | cancelled | 2026-11-29T06:30:27Z | 2026-11-29T06:40:12Z
PR 1646 | RED_REQUIRED_MERGE ca2262ef0efe58d0a409132271f9745f0a7ae32d | GOV-DOC-001 structural checks | cancelled | 2026-11-29T07:35:06Z | 2026-11-29T07:38:11Z
PR 1617 | RED_REQUIRED_MERGE bb759e89869af8114c70322ea9dfdb021b1ead1c | Session Evidence | failure | 2026-11-29T07:50:20Z | 2026-11-29T08:06:22Z
PR 1629 | RED_REQUIRED_MERGE 9ff0221f1efe1058898e8c37412b6156217d1048 | GOV-DOC-001 structural checks | cancelled | 2026-11-29T08:13:07Z | 2026-11-29T08:18:11Z
PR 1663 | RED_REQUIRED_MERGE b6196c47da929d137e751671787484e489d7d23b | GOV-DOC-001 structural checks | cancelled | 2026-11-29T08:43:52Z | 2026-11-29T08:46:16Z
PR 1654 | RED_REQUIRED_MERGE 354da02344df825d4eafe7aafff7552595c2bb45 | GOV-DOC-001 structural checks | cancelled | 2026-11-29T09:29:09Z | 2026-11-29T09:31:49Z
PR 1688 | RED_REQUIRED_MERGE cd49f789f2635e86bafb1c88faf42a97d2718d9a | Session Evidence | failure | 2026-11-29T10:22:55Z | 2026-11-29T10:25:02Z
PR 1696 | RED_REQUIRED_MERGE f1313bbe6783535518889ee0aa77a9e130a287b1 | Session Evidence | failure | 2026-11-29T10:51:57Z | 2026-11-29T11:10:19Z
PR 1680 | RED_REQUIRED_MERGE 020ea27b04ed14c9e619267f01be85a029f852ae | GOV-DOC-001 structural checks | cancelled | 2026-11-29T11:49:54Z | 2026-11-29T12:19:17Z
PR 1695 | RED_REQUIRED_MERGE 33cc43deac16c2ad43f2430144542190159c0f54 | Session Evidence | failure | 2026-11-29T10:51:07Z | 2026-11-30T04:09:32Z
PR 1731 | RED_REQUIRED_MERGE 4afbd83409b97a61c124e80ebe13b7591ada1743 | Session Evidence | failure | 2026-11-30T05:48:04Z | 2026-11-30T05:53:23Z
PR 1740 | RED_REQUIRED_MERGE 733d7ab72518d62026a7f310b45260f23819a5ad | Session Evidence | failure | 2026-11-30T05:50:26Z | 2026-11-30T05:57:36Z
PR 1706 | RED_REQUIRED_MERGE 3c948e2d42fa20f88dff81ec1c8a3206d76259c8 | Session Evidence | failure | 2026-11-30T06:33:15Z | 2026-11-30T06:42:21Z

## 可引用的「门禁代码变更」事实（已核实改动文件，仅可作处置说明的引用，不得表述为“已修复该次合并”）
| 门禁 context | 变更过该门禁代码的已合并 PR（mergedAt） |
|---|---|
| Session Evidence | #1641 (2026-11-29T07:44:36Z, `scripts/governance/session_evidence/validate.py`)、#1680 (2026-11-29T12:19:17Z)、#1715 (2026-11-30T04:12:02Z)、#1725 (2026-11-30T05:20:14Z)、#1743 (2026-11-30T13:54:59Z) |
| Session identity ratchet / preflight | #1560 (2026-11-29T04:41:37Z, 新增 preflight + `check_session_identity.py`)、#1528、#1632 |
| GOV-DOC-001 structural checks | #1778 (2026-11-30T10:10:18Z, 新增 `bind_gov_doc_001_input.py`) |
| Repository hygiene (hard gate) | #1666、#1721（改过 `check_repository_hygiene.py`） |

## 交付物（严格按此格式，逐项给全）
1. **决策**：一行写清你选哪条路（登记机制 / report-only + 近 N 小时窗口 / 其它），并给 3–6 行取舍理由。
2. 若改代码：`scripts/ci/check_red_required_merges.py` 的**完整文件内容**（一个 ```python 代码块）。要求：既有 text/schema 输出、supersession、MISSING 语义、退出码（0/1/2）不退化；登记段解析失败必须 fail-closed（exit 2）；只允许新增登记（对已存在条目不得删除——把这条写成可执行的校验）。
3. `scripts/ci/baselines/red-required-merges.txt` 的**完整新内容**（一个 ```text 代码块），基于上面 49 条真实数据生成；注释里写清机制与来源。
4. `.github/workflows/red-required-merges.yml` 的**完整文件内容**（一个 ```yaml 代码块），若无需改则写 `NO CHANGE`。
5. 需要新增的离线测试清单：给出**完整测试函数**（可追加到 `scripts/ci/test_check_red_required_merges.py`），覆盖：登记段格式错误 fail-closed、未登记的红合并仍然 exit 1、已登记的红合并不报、旧条目不得删除、MISSING 行为不变。
6. 本地复验命令（Windows PowerShell，禁止 WSL/bash -lc）与期望输出。
7. PR 标题 + PR 正文全文（按 `.github/PULL_REQUEST_TEMPLATE.md`；能填的填，不能证实的一律 `NONE` / `N/A` / `NOT_VERIFIED`；**禁止编造 SHA、run URL、reviewer、审批**）。
8. AID 号：本 PR 使用 AID-2026-475（若被抢则 476）。

## 硬约束
- 只用标准库，不引入新依赖。
- 登记条目里的日期只能是上表里出现过的时刻或今天（2026-11-30），不得编造。
- 任何「已验证」结论只能写你确知的事实；执行方会回填真实命令输出。

## 当前文件内容（原文，逐字节）

### scripts/ci/check_red_required_merges.py

```python
#!/usr/bin/env python3
"""Detect required check runs that were red when a PR was merged into main.

Exit codes:
  0: no new red findings
  1: one or more new red findings
  2: evidence is incomplete or ambiguous
"""
from __future__ import annotations

import argparse
import datetime as dt
import http.client
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any, Iterable

from failure_set_diff import (
    Failure,
    FailureSetError,
    compare_failure_sets,
    make_failure_key,
)


API_ROOT = "https://api.github.com"
DEFAULT_REPOSITORY = "oahcom/AiMemoryBrainArchitecture"
DEFAULT_WINDOW_DAYS = 30
DEFAULT_LIMIT = 200
DEFAULT_BASELINE = "scripts/ci/baselines/red-required-merges.txt"
DEFAULT_REQUIRED_CONTEXTS = "scripts/ci/config/main-required-contexts.json"
PER_PAGE = 100
MAX_ATTEMPTS = 3
RETRY_BACKOFF_SECONDS = (1, 2)
RATE_LIMIT_BACKOFF_SECONDS = (5, 15, 45)
CHECKER = "red-required-merges"
VIOLATION_TYPE = "RED_REQUIRED_MERGE"

REQUIRED_CONTEXTS = (
    "GOV-DOC-001 structural checks",
    "Branch freshness vs base",
    "audit",
    "GOV-DOC-002 metadata checks",
    "BMCP protocol index (hard gate)",
    "BMCP conformance suite (hard gate)",
    "Schema non-empty audit (hard gate)",
    "Bilingual docs coverage (ratchet)",
    "Rust clippy (hard gate)",
    "Repository hygiene (hard gate)",
    "Rust format (hard gate)",
    "Rust doctests (hard gate)",
    "Session Evidence",
    "Session Evidence self-test (base)",
    "Session Evidence self-test (head)",
    "rust-workspace-test",
    "Session identity ratchet",
    "Work-item claim uniqueness",
    "Session identity preflight",
)

SHA_RE = re.compile(r"^[0-9a-f]{40}$")
SUPERSESSION_TYPE = "REQUIRED_CONTEXT_SUPERSESSION"
INPUT_IDENTITY_MARKER = "AI-GATE-INPUT-SHA256:"
INPUT_IDENTITY_RE = re.compile(
    r"^AI-GATE-INPUT-SHA256: ([0-9a-f]{64})$"
)


class Incomplete(Exception):
    """Raised when the evidence cannot support a trustworthy verdict."""


def parse_timestamp(value: str) -> dt.datetime:
    if not isinstance(value, str) or not value:
        raise Incomplete(f"invalid timestamp: {value!r}")
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise Incomplete(f"invalid timestamp: {value!r}") from exc
    if parsed.tzinfo is None:
        raise Incomplete(f"timestamp has no timezone: {value!r}")
    return parsed.astimezone(dt.timezone.utc)


def utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def isoformat_z(value: dt.datetime) -> str:
    return value.astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def positive_int(value: str) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError) as exc:
        raise argparse.ArgumentTypeError("must be an integer") from exc
    if parsed < 1:
        raise argparse.ArgumentTypeError("must be greater than or equal to 1")
    return parsed


@dataclass(frozen=True)
class RequiredContextInventory:
    effective_from: dt.datetime
    effective_until: dt.datetime | None
    contexts: tuple[str, ...]

    def contains(self, merged_at: dt.datetime) -> bool:
        return (
            self.effective_from <= merged_at
            and (
                self.effective_until is None
                or merged_at < self.effective_until
            )
        )


@dataclass(frozen=True)
class CheckRun:
    name: str
    run_id: int
    status: str
    conclusion: str | None
    started_at: str | None
    completed_at: str | None
    output_summary: str | None = None

    @classmethod
    def from_api(cls, item: dict[str, Any]) -> "CheckRun":
        try:
            name = item["name"]
            run_id = item["id"]
            status = item["status"]
        except (KeyError, TypeError) as exc:
            raise Incomplete(f"malformed check run: {item!r}") from exc

        if not isinstance(name, str):
            raise Incomplete(f"check run has invalid name: {item!r}")
        if not isinstance(run_id, int) or isinstance(run_id, bool):
            raise Incomplete(f"check run has invalid id: {item!r}")
        if not isinstance(status, str):
            raise Incomplete(f"check run has invalid status: {item!r}")

        conclusion = item.get("conclusion")
        started_at = item.get("started_at")
        completed_at = item.get("completed_at")
        output = item.get("output")
        if output is None:
            output_summary = None
        elif isinstance(output, dict):
            output_summary = output.get("summary")
            if output_summary is not None and not isinstance(output_summary, str):
                raise Incomplete(
                    f"check run has invalid output.summary: {item!r}"
                )
        else:
            raise Incomplete(f"check run has invalid output: {item!r}")

        if conclusion is not None and not isinstance(conclusion, str):
            raise Incomplete(f"check run has invalid conclusion: {item!r}")
        if started_at is not None and not isinstance(started_at, str):
            raise Incomplete(f"check run has invalid started_at: {item!r}")
        if completed_at is not None and not isinstance(completed_at, str):
            raise Incomplete(f"check run has invalid completed_at: {item!r}")

        return cls(
            name=name,
            run_id=run_id,
            status=status,
            conclusion=conclusion,
            started_at=started_at,
            completed_at=completed_at,
            output_summary=output_summary,
        )


@dataclass(frozen=True)
class Finding:
    merge_sha: str
    head_sha: str
    context: str
    conclusion: str
    completed_at: str
    merged_at: str

    def render(self) -> str:
        return (
            f"{VIOLATION_TYPE} {self.merge_sha} {self.context} "
            f"{self.conclusion} {self.completed_at} {self.merged_at}"
        )

    def as_failure(self) -> Failure:
        return Failure(
            key=make_failure_key(
                CHECKER,
                VIOLATION_TYPE,
                self.merge_sha,
                self.context,
                self.conclusion,
            ),
            evidence={
                "head_sha": self.head_sha,
                "completed_at": self.completed_at,
                "merged_at": self.merged_at,
            },
        )

    def to_dict(self) -> dict[str, str]:
        return {
            "type": VIOLATION_TYPE,
            "merge_sha": self.merge_sha,
            "head_sha": self.head_sha,
            "context": self.context,
            "conclusion": self.conclusion,
            "completed_at": self.completed_at,
            "merged_at": self.merged_at,
        }


@dataclass(frozen=True)
class SupersessionFinding:
    merge_sha: str
    head_sha: str
    context: str
    earlier_run_id: int
    earlier_conclusion: str
    earlier_completed_at: str
    later_run_id: int
    later_conclusion: str
    later_completed_at: str
    earlier_input_identity: str
    later_input_identity: str
    merged_at: str

    @property
    def same_verified_input(self) -> bool:
        return (
            self.earlier_input_identity != "UNAVAILABLE"
            and self.later_input_identity != "UNAVAILABLE"
            and self.earlier_input_identity == self.later_input_identity
        )

    def render(self) -> str:
        return (
            f"{SUPERSESSION_TYPE} "
            f"merge_sha={self.merge_sha} "
            f"head_sha={self.head_sha} "
            f"context={json.dumps(self.context, ensure_ascii=False)} "
            f"earlier_run_id={self.earlier_run_id} "
            f"earlier_conclusion={self.earlier_conclusion} "
            f"earlier_completed_at={self.earlier_completed_at} "
            f"later_run_id={self.later_run_id} "
            f"later_conclusion={self.later_conclusion} "
            f"later_completed_at={self.later_completed_at} "
            f"earlier_input_identity={self.earlier_input_identity} "
            f"later_input_identity={self.later_input_identity} "
            f"same_verified_input={str(self.same_verified_input).lower()} "
            f"merged_at={self.merged_at}"
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": SUPERSESSION_TYPE,
            "merge_sha": self.merge_sha,
            "head_sha": self.head_sha,
            "context": self.context,
            "earlier_run_id": self.earlier_run_id,
            "earlier_conclusion": self.earlier_conclusion,
            "earlier_completed_at": self.earlier_completed_at,
            "later_run_id": self.later_run_id,
            "later_conclusion": self.later_conclusion,
            "later_completed_at": self.later_completed_at,
            "earlier_input_identity": self.earlier_input_identity,
            "later_input_identity": self.later_input_identity,
            "same_verified_input": self.same_verified_input,
            "merged_at": self.merged_at,
        }


class GitHubAPI:
    def __init__(
        self,
        token: str,
        repository: str = DEFAULT_REPOSITORY,
        timeout: float = 30.0,
    ) -> None:
        if not token:
            raise Incomplete("GITHUB_TOKEN is missing")
        if "/" not in repository:
            raise Incomplete(f"invalid repository: {repository!r}")
        self.token = token
        self.repository = repository
        self.timeout = timeout
        self.filtered_out_of_window = 0

    @staticmethod
    def _is_retryable_transport_error(exc: BaseException) -> bool:
        return isinstance(
            exc,
            (
                http.client.HTTPException,
                ConnectionError,
                ssl.SSLError,
                TimeoutError,
                OSError,
            ),
        )

    @staticmethod
    def _read_http_error_body(exc: urllib.error.HTTPError) -> str:
        try:
            return exc.read().decode("utf-8", errors="replace")
        except (
            http.client.HTTPException,
            ConnectionError,
            ssl.SSLError,
            TimeoutError,
            OSError,
        ):
            return ""

    def request(self, url: str) -> dict[str, Any]:
        request = urllib.request.Request(
            url,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {self.token}",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "check-red-required-merges",
            },
        )

        last_error: BaseException | None = None
        rate_limit_retries = 0

        while True:
            try:
                with urllib.request.urlopen(
                    request,
                    timeout=self.timeout,
                ) as response:
                    raw = response.read()

            except urllib.error.HTTPError as exc:
                body = self._read_http_error_body(exc)

                if exc.code == 403 and "rate limit" in body.lower():
                    last_error = exc
                    if rate_limit_retries < len(RATE_LIMIT_BACKOFF_SECONDS):
                        time.sleep(
                            RATE_LIMIT_BACKOFF_SECONDS[rate_limit_retries]
                        )
                        rate_limit_retries += 1
                        continue
                    raise Incomplete(
                        "GitHub API rate limit remained active after "
                        f"{rate_limit_retries} retries (HTTP 403): "
                        f"{body[:500]}"
                    ) from exc

                if 500 <= exc.code <= 599:
                    last_error = exc
                    attempt = getattr(self, "_http_5xx_attempt", 0)
                    if attempt + 1 < MAX_ATTEMPTS:
                        self._http_5xx_attempt = attempt + 1
                        time.sleep(RETRY_BACKOFF_SECONDS[attempt])
                        continue
                    self._http_5xx_attempt = 0
                    raise Incomplete(
                        f"GitHub API returned HTTP {exc.code} after "
                        f"{MAX_ATTEMPTS} attempts: {body[:500]}"
                    ) from exc

                raise Incomplete(
                    f"GitHub API returned HTTP {exc.code}: {body[:500]}"
                ) from exc

            except (
                http.client.HTTPException,
                ConnectionError,
                ssl.SSLError,
                TimeoutError,
                OSError,
            ) as exc:
                last_error = exc
                attempt = getattr(self, "_transport_attempt", 0)
                if attempt + 1 < MAX_ATTEMPTS:
                    self._transport_attempt = attempt + 1
                    time.sleep(RETRY_BACKOFF_SECONDS[attempt])
                    continue
                self._transport_attempt = 0
                raise Incomplete(
                    "GitHub API response was incomplete or transport failed "
                    f"after {MAX_ATTEMPTS} attempts: {exc}"
                ) from exc

            self._transport_attempt = 0
            self._http_5xx_attempt = 0
            try:
                payload = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise Incomplete(
                    f"GitHub API returned invalid JSON for {url}"
                ) from exc

            if not isinstance(payload, dict):
                raise Incomplete(
                    f"GitHub API returned a non-object JSON payload: {url}"
                )
            return payload

    @staticmethod
    def _items(payload: dict[str, Any], url: str) -> tuple[list[Any], int]:
        collection = None
        for key in ("check_runs", "items", "pulls"):
            if key in payload:
                collection = payload[key]
                break
        if not isinstance(collection, list):
            raise Incomplete(f"GitHub API response has no item list: {url}")

        total_count = payload.get("total_count")
        if (
            not isinstance(total_count, int)
            or isinstance(total_count, bool)
            or total_count < 0
        ):
            raise Incomplete(f"GitHub API response has invalid total_count: {url}")
        return collection, total_count

    def paginated(
        self,
        url: str,
        *,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """Read pages until a short page or an explicit result limit."""
        if limit is not None and limit < 1:
            raise Incomplete("pagination limit must be greater than or equal to 1")

        parsed = urllib.parse.urlparse(url)
        query = urllib.parse.parse_qs(parsed.query, keep_blank_values=True)
        query["per_page"] = [str(PER_PAGE)]
        query["page"] = ["1"]
        page_url = urllib.parse.urlunparse(
            parsed._replace(query=urllib.parse.urlencode(query, doseq=True))
        )

        received: list[dict[str, Any]] = []
        expected_total: int | None = None
        page_number = 1
        intentionally_limited = False

        while True:
            payload = self.request(page_url)
            items, total_count = self._items(payload, page_url)

            if expected_total is None:
                expected_total = total_count

            for item in items:
                if not isinstance(item, dict):
                    raise Incomplete(
                        f"GitHub API page {page_number} contains a malformed item"
                    )
                received.append(item)

            if limit is not None and len(received) >= limit:
                received = received[:limit]
                intentionally_limited = True
                break

            if len(items) < PER_PAGE:
                break

            page_number += 1
            next_query = dict(query)
            next_query["page"] = [str(page_number)]
            page_url = urllib.parse.urlunparse(
                parsed._replace(
                    query=urllib.parse.urlencode(next_query, doseq=True)
                )
            )

        assert expected_total is not None
        if not intentionally_limited and len(received) < expected_total:
            raise Incomplete(
                "GitHub API pagination incomplete: "
                f"received {len(received)} items but total_count lower bound "
                f"is {expected_total}"
            )
        return received

    def merged_pull_requests(
        self,
        since: dt.datetime,
        until: dt.datetime,
        limit: int = DEFAULT_LIMIT,
    ) -> list[dict[str, Any]]:
        """Search by day, then enforce the exact inclusive UTC window locally."""
        query = (
            f"repo:{self.repository} is:pr is:merged "
            f"merged:>={since.date().isoformat()} "
            f"merged:<={until.date().isoformat()}"
        )
        url = f"{API_ROOT}/search/issues?{urllib.parse.urlencode({'q': query})}"
        items = self.paginated(url, limit=limit)
        pulls: list[dict[str, Any]] = []
        self.filtered_out_of_window = 0

        for item in items:
            number = item.get("number")
            if not isinstance(number, int) or isinstance(number, bool):
                raise Incomplete(f"search result has invalid PR number: {item!r}")
            detail = self.request(
                f"{API_ROOT}/repos/{self.repository}/pulls/{number}"
            )
            _, _, _, merged_at = _pr_fields(detail)
            if not since <= merged_at <= until:
                self.filtered_out_of_window += 1
                continue
            pulls.append(detail)

        return pulls

    def check_runs_for_head(self, head_sha: str) -> list[dict[str, Any]]:
        if not SHA_RE.fullmatch(head_sha):
            raise Incomplete(f"invalid PR head SHA: {head_sha!r}")
        url = (
            f"{API_ROOT}/repos/{self.repository}/commits/"
            f"{head_sha}/check-runs"
        )
        return self.paginated(url)


def _validate_contexts(contexts: Any) -> tuple[str, ...]:
    if not isinstance(contexts, list) or not contexts:
        raise Incomplete(
            "required-context inventory has no non-empty contexts list"
        )
    if any(not isinstance(item, str) or not item.strip() for item in contexts):
        raise Incomplete("required-context inventory contains an invalid context")
    if len(set(contexts)) != len(contexts):
        raise Incomplete("required-context inventory contains duplicate contexts")
    return tuple(contexts)


def _required_contexts(
    path: str | None,
) -> tuple[RequiredContextInventory, ...]:
    """Load effective-dated inventories, retaining legacy flat-file support."""
    if path is None:
        return (
            RequiredContextInventory(
                effective_from=dt.datetime.min.replace(tzinfo=dt.timezone.utc),
                effective_until=None,
                contexts=REQUIRED_CONTEXTS,
            ),
        )

    try:
        with open(path, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        raise Incomplete(f"cannot read required-context inventory: {exc}") from exc

    if not isinstance(payload, dict):
        raise Incomplete("required-context inventory must be a JSON object")

    if "contexts" in payload:
        contexts = _validate_contexts(payload.get("contexts"))
        return (
            RequiredContextInventory(
                effective_from=dt.datetime.min.replace(tzinfo=dt.timezone.utc),
                effective_until=None,
                contexts=contexts,
            ),
        )

    raw_inventories = payload.get("inventories")
    if not isinstance(raw_inventories, list) or not raw_inventories:
        raise Incomplete(
            "required-context inventory has no non-empty inventories list"
        )

    schema_version = payload.get("schema_version")
    if schema_version is not None and schema_version != "1":
        raise Incomplete(
            f"unsupported required-context inventory schema_version: "
            f"{schema_version!r}"
        )

    inventories: list[RequiredContextInventory] = []
    for index, raw_inventory in enumerate(raw_inventories, start=1):
        if not isinstance(raw_inventory, dict):
            raise Incomplete(
                f"required-context inventory entry {index} must be an object"
            )

        effective_from_value = raw_inventory.get("effective_from")
        effective_until_value = raw_inventory.get("effective_until")

        effective_from = parse_timestamp(effective_from_value)
        effective_until = (
            None
            if effective_until_value is None
            else parse_timestamp(effective_until_value)
        )
        if effective_until is not None and effective_until <= effective_from:
            raise Incomplete(
                f"required-context inventory entry {index} has an invalid "
                "effective interval"
            )

        contexts = _validate_contexts(raw_inventory.get("contexts"))
        inventories.append(
            RequiredContextInventory(
                effective_from=effective_from,
                effective_until=effective_until,
                contexts=contexts,
            )
        )

    return tuple(inventories)


def required_contexts_for_merge(
    inventories: Iterable[RequiredContextInventory],
    merged_at: dt.datetime,
) -> tuple[str, ...]:
    """Select the unique inventory active at merge time."""
    inventory_list = tuple(inventories)
    matches = [
        inventory
        for inventory in inventory_list
        if inventory.contains(merged_at)
    ]

    if len(matches) > 1:
        raise Incomplete(
            "required-context inventories overlap at "
            f"{isoformat_z(merged_at)}"
        )
    if len(matches) == 1:
        return matches[0].contexts

    union: list[str] = []
    seen: set[str] = set()
    for inventory in inventory_list:
        for context in inventory.contexts:
            if context not in seen:
                seen.add(context)
                union.append(context)
    return tuple(union)


def _pr_fields(pull: dict[str, Any]) -> tuple[int, str, str, dt.datetime]:
    number = pull.get("number")
    merge_sha = pull.get("merge_commit_sha")
    head = pull.get("head")
    merged_at_value = pull.get("merged_at")

    if not isinstance(number, int) or isinstance(number, bool):
        raise Incomplete(f"PR has invalid number: {pull!r}")
    if not isinstance(merge_sha, str) or not SHA_RE.fullmatch(merge_sha):
        raise Incomplete(f"PR #{number} has invalid merge_commit_sha")
    if not isinstance(head, dict):
        raise Incomplete(f"PR #{number} has no head object")
    head_sha = head.get("sha")
    if not isinstance(head_sha, str) or not SHA_RE.fullmatch(head_sha):
        raise Incomplete(f"PR #{number} has invalid head.sha")
    merged_at = parse_timestamp(merged_at_value)
    return number, merge_sha, head_sha, merged_at


def select_latest_runs(
    runs: Iterable[CheckRun],
    merged_at: dt.datetime,
) -> dict[str, CheckRun]:
    """Select the latest eligible run per context deterministically."""
    candidates: dict[str, list[tuple[dt.datetime, CheckRun]]] = {}

    for run in runs:
        if run.status != "completed":
            continue
        if run.completed_at is None:
            raise Incomplete(
                f"completed run has no completed_at for context {run.name!r}"
            )

        completed_at = parse_timestamp(run.completed_at)
        if completed_at > merged_at:
            continue
        if run.conclusion is None:
            raise Incomplete(
                f"completed run has no conclusion for context {run.name!r}"
            )

        candidates.setdefault(run.name, []).append((completed_at, run))

    selected: dict[str, CheckRun] = {}
    for context, entries in candidates.items():
        latest_time = max(timestamp for timestamp, _ in entries)
        latest_runs = [
            run for timestamp, run in entries if timestamp == latest_time
        ]

        conclusions = {run.conclusion for run in latest_runs}
        if len(conclusions) != 1:
            details = [
                {
                    "id": run.run_id,
                    "conclusion": run.conclusion,
                    "completed_at": run.completed_at,
                }
                for run in sorted(latest_runs, key=lambda item: item.run_id)
            ]
            raise Incomplete(
                f"PR has ambiguous latest runs for context {context!r}: "
                f"{json.dumps(details, ensure_ascii=False, sort_keys=True)}"
            )

        selected[context] = max(latest_runs, key=lambda item: item.run_id)

    return selected


def input_identity(run: CheckRun) -> str:
    """Extract the unique, strictly formatted gate input identity."""
    summary = run.output_summary
    if summary is None:
        return "UNAVAILABLE"

    matching_lines = [
        line.strip()
        for line in summary.splitlines()
        if INPUT_IDENTITY_MARKER in line
    ]
    if not matching_lines:
        return "UNAVAILABLE"
    if len(matching_lines) != 1:
        raise Incomplete(
            f"check run {run.run_id} has duplicate input identity markers"
        )

    match = INPUT_IDENTITY_RE.fullmatch(matching_lines[0])
    if match is None:
        raise Incomplete(
            f"check run {run.run_id} has a malformed input identity marker"
        )
    return match.group(1)


def supersession_findings_for_pull(
    pull: dict[str, Any],
    raw_runs: Iterable[dict[str, Any]],
    required_contexts: Iterable[str],
) -> list[SupersessionFinding]:
    """Report every pre-merge failure followed by its first later success."""
    _, merge_sha, head_sha, merged_at = _pr_fields(pull)
    runs = [CheckRun.from_api(item) for item in raw_runs]
    required = set(required_contexts)
    candidates: dict[str, list[tuple[dt.datetime, CheckRun]]] = {}

    for run in runs:
        if run.name not in required or run.status != "completed":
            continue
        if run.completed_at is None:
            raise Incomplete(
                f"completed run has no completed_at for context {run.name!r}"
            )
        if run.conclusion is None:
            raise Incomplete(
                f"completed run has no conclusion for context {run.name!r}"
            )

        completed_at = parse_timestamp(run.completed_at)
        if completed_at > merged_at:
            continue
        input_identity(run)
        candidates.setdefault(run.name, []).append((completed_at, run))

    events: list[SupersessionFinding] = []
    for context, entries in candidates.items():
        ordered = sorted(
            entries,
            key=lambda entry: (entry[0], entry[1].run_id),
        )
        for index, (earlier_at, earlier_run) in enumerate(ordered):
            if earlier_run.conclusion == "success":
                continue

            later = next(
                (
                    (later_at, later_run)
                    for later_at, later_run in ordered[index + 1:]
                    if later_run.conclusion == "success"
                ),
                None,
            )
            if later is None:
                continue

            later_at, later_run = later
            events.append(
                SupersessionFinding(
                    merge_sha=merge_sha,
                    head_sha=head_sha,
                    context=context,
                    earlier_run_id=earlier_run.run_id,
                    earlier_conclusion=earlier_run.conclusion,
                    earlier_completed_at=isoformat_z(earlier_at),
                    later_run_id=later_run.run_id,
                    later_conclusion=later_run.conclusion,
                    later_completed_at=isoformat_z(later_at),
                    earlier_input_identity=input_identity(earlier_run),
                    later_input_identity=input_identity(later_run),
                    merged_at=isoformat_z(merged_at),
                )
            )

    return events


def findings_for_pull(
    pull: dict[str, Any],
    raw_runs: Iterable[dict[str, Any]],
    required_contexts: Iterable[str],
) -> list[Finding]:
    number, merge_sha, head_sha, merged_at = _pr_fields(pull)
    runs = [CheckRun.from_api(item) for item in raw_runs]
    latest = select_latest_runs(runs, merged_at)

    findings: list[Finding] = []
    for context in required_contexts:
        run = latest.get(context)
        if run is None:
            findings.append(
                Finding(
                    merge_sha=merge_sha,
                    head_sha=head_sha,
                    context=context,
                    conclusion="MISSING",
                    completed_at="MISSING",
                    merged_at=isoformat_z(merged_at),
                )
            )
        elif run.conclusion != "success":
            assert run.completed_at is not None
            findings.append(
                Finding(
                    merge_sha=merge_sha,
                    head_sha=head_sha,
                    context=context,
                    conclusion=run.conclusion,
                    completed_at=isoformat_z(parse_timestamp(run.completed_at)),
                    merged_at=isoformat_z(merged_at),
                )
            )

    return findings


def load_baseline(path: str | None) -> list[Failure]:
    if path is None:
        return []
    try:
        with open(path, "r", encoding="utf-8") as handle:
            lines = handle.readlines()
    except OSError as exc:
        raise Incomplete(f"cannot read baseline: {exc}") from exc

    failures: list[Failure] = []
    for line_number, raw_line in enumerate(lines, start=1):
        line = raw_line.rstrip("\r\n")
        if not line or line.startswith("#"):
            continue

        parts = line.split(" ", 2)
        if len(parts) != 3 or parts[0] != VIOLATION_TYPE:
            raise Incomplete(f"invalid baseline line {line_number}: {line!r}")

        merge_sha = parts[1]
        tail = parts[2].rsplit(" ", 3)
        if len(tail) != 4:
            raise Incomplete(f"invalid baseline line {line_number}: {line!r}")
        context, conclusion, completed_at, merged_at = tail

        if not SHA_RE.fullmatch(merge_sha):
            raise Incomplete(f"invalid baseline merge SHA on line {line_number}")
        if not context.strip() or not conclusion.strip():
            raise Incomplete(f"invalid baseline identity on line {line_number}")

        failures.append(
            Failure(
                key=make_failure_key(
                    CHECKER, VIOLATION_TYPE, merge_sha, context, conclusion
                ),
                evidence={
                    "completed_at": completed_at,
                    "merged_at": merged_at,
                },
            )
        )
    return failures


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repo",
        "--repository",
        dest="repository",
        default=DEFAULT_REPOSITORY,
        help=f"GitHub repository (default: {DEFAULT_REPOSITORY})",
    )
    parser.add_argument(
        "--days",
        type=positive_int,
        default=DEFAULT_WINDOW_DAYS,
        help="fallback lookback window when --since is omitted",
    )
    parser.add_argument(
        "--since",
        help="inclusive ISO8601 lower bound; takes precedence over --days",
    )
    parser.add_argument(
        "--until",
        help="inclusive ISO8601 upper bound (default: current UTC time)",
    )
    parser.add_argument(
        "--limit",
        type=positive_int,
        default=DEFAULT_LIMIT,
        help=f"maximum number of merged PRs to inspect (default: {DEFAULT_LIMIT})",
    )
    parser.add_argument(
        "--baseline",
        default=DEFAULT_BASELINE,
        help=f"baseline file (default: {DEFAULT_BASELINE})",
    )
    parser.add_argument(
        "--required-contexts",
        default=DEFAULT_REQUIRED_CONTEXTS,
        help=f"required-context inventory (default: {DEFAULT_REQUIRED_CONTEXTS})",
    )
    parser.add_argument(
        "--format",
        choices=("text", "schema"),
        default="text",
        help="output format (default: text)",
    )
    parser.add_argument("--diff-base")
    parser.add_argument("--commit")
    parser.add_argument(
        "--token-env",
        default="GITHUB_TOKEN",
        help="environment variable containing the GitHub token",
    )
    parser.add_argument("--token", help=argparse.SUPPRESS)
    return parser


def _red_findings(findings: Iterable[Finding]) -> list[Finding]:
    return [finding for finding in findings if finding.conclusion != "MISSING"]


def _schema_output(
    since: dt.datetime,
    until: dt.datetime,
    repository: str,
    limit: int,
    findings: list[Finding],
    supersessions: list[SupersessionFinding],
    new_failures: list[Failure],
    filtered_out_of_window: int,
    baselined_count: int,
) -> dict[str, Any]:
    new_keys = {failure.key for failure in new_failures}
    new_findings = [
        finding
        for finding in findings
        if finding.conclusion != "MISSING"
        and finding.as_failure().key in new_keys
    ]
    missing_count = sum(
        finding.conclusion == "MISSING" for finding in findings
    )
    red_count = len(findings) - missing_count
    return {
        "schema_version": 1,
        "checker": CHECKER,
        "repository": repository,
        "since": isoformat_z(since),
        "until": isoformat_z(until),
        "limit": limit,
        "finding_count": len(findings),
        "red_count": red_count,
        "missing_count": missing_count,
        "baselined_count": baselined_count,
        "new_finding_count": len(new_findings),
        "filtered_out_of_window": filtered_out_of_window,
        "findings": [finding.to_dict() for finding in findings],
        "new_findings": [finding.to_dict() for finding in new_findings],
        "supersession_count": len(supersessions),
        "supersessions": [event.to_dict() for event in supersessions],
    }


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.diff_base is not None:
            if not args.commit:
                raise Incomplete("--diff-base requires --commit")
            raise Incomplete(
                "--diff-base is fail-closed: live REST Check Runs cannot "
                "reconstruct immutable historical base/candidate snapshots"
            )
        if args.commit and args.diff_base is None:
            raise Incomplete("--commit may only be used with --diff-base")

        inventories = _required_contexts(args.required_contexts)
        baseline = load_baseline(args.baseline)

        until = parse_timestamp(args.until) if args.until else utc_now()
        since = (
            parse_timestamp(args.since)
            if args.since
            else until - dt.timedelta(days=args.days)
        )
        if since > until:
            raise Incomplete("--since is later than --until")

        token = args.token or os.environ.get(args.token_env)
        api = GitHubAPI(token or "", args.repository)
        pulls = api.merged_pull_requests(since, until, limit=args.limit)

        observed: list[Finding] = []
        supersessions: list[SupersessionFinding] = []
        for pull_item in pulls:
            number, _, head_sha, merged_at = _pr_fields(pull_item)
            try:
                contexts = required_contexts_for_merge(inventories, merged_at)
                check_runs = api.check_runs_for_head(head_sha)
                observed.extend(
                    findings_for_pull(pull_item, check_runs, contexts)
                )
                supersessions.extend(
                    supersession_findings_for_pull(
                        pull_item, check_runs, contexts
                    )
                )
            except Incomplete as exc:
                raise Incomplete(f"PR #{number}: {exc}") from exc

        # MISSING remains observable but is deliberately outside the ratchet.
        # Supersession events are observational and never enter the ratchet.
        red_observed = _red_findings(observed)
        red_baseline = [
            failure
            for failure in baseline
            if failure.key.subject[2] != "MISSING"
        ]
        new_failures = compare_failure_sets(
            red_baseline,
            [finding.as_failure() for finding in red_observed],
        )
        baselined_count = len(red_observed) - len(new_failures)
        missing_count = len(observed) - len(red_observed)

        if args.format == "schema":
            print(
                json.dumps(
                    _schema_output(
                        since,
                        until,
                        args.repository,
                        args.limit,
                        observed,
                        supersessions,
                        new_failures,
                        api.filtered_out_of_window,
                        baselined_count,
                    ),
                    ensure_ascii=False,
                    sort_keys=True,
                )
            )
        else:
            # Emit every finding for observability, including MISSING and
            # already-baselined red conclusions.
            for finding in observed:
                print(finding.render())
            for event in supersessions:
                print(event.render())
            print(
                "RED_REQUIRED_MERGES_SUMMARY "
                f"total={len(observed)} "
                f"red={len(red_observed)} "
                f"missing={missing_count} "
                f"baselined={baselined_count} "
                f"new={len(new_failures)} "
                f"supersessions={len(supersessions)} "
                f"filtered_out_of_window={api.filtered_out_of_window}"
            )

        return 1 if new_failures else 0

    except (Incomplete, FailureSetError, IndexError, TypeError) as exc:
        print(f"INCOMPLETE: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

```

### scripts/ci/baselines/red-required-merges.txt

```text
# AID-2026-034 historical findings.
# Record key: pull_request.merge_commit_sha (the commit landed on main).
# Check-run lookup anchor: pull_request.head.sha, never merge_commit_sha or first-parent.
# A finding is evaluated against completed Check Runs on the PR head with completed_at <= merged_at.
# Required-context inventory: scripts/ci/config/main-required-contexts.json.
# Baseline is shrink-only: existing findings may be retired, but new findings may not be added.
# Historical evidence: GitHub REST measurements supplied for PR #1543 and PR #1550.
RED_REQUIRED_MERGE 87e83795dbef99dff98a0d48d6fed28e3a768578 Repository hygiene (hard gate) failure 2026-11-28T06:23:05Z 2026-11-28T07:28:11Z
RED_REQUIRED_MERGE 0194920a0b5e9c297d5baf92b236741386260404 Repository hygiene (hard gate) failure 2026-11-28T06:27:59Z 2026-11-28T07:28:16Z

```

### .github/workflows/red-required-merges.yml

```yaml
name: Red required merges audit

on:
  push:
    branches: [main]
  schedule:
    - cron: "17 4 * * *"
  workflow_dispatch:

permissions:
  contents: read
  checks: read
  pull-requests: read

concurrency:
  group: red-required-merges-main
  cancel-in-progress: false

jobs:
  audit:
    name: Audit red required merges
    runs-on: ubuntu-latest
    timeout-minutes: 15

    steps:
      - name: Checkout
        uses: actions/checkout@v4
        with:
          fetch-depth: 0

      - name: Self-test detector
        run: |
          set -euo pipefail
          cd scripts/ci
          python3 -m unittest -v test_check_red_required_merges.py
          python3 -m unittest -v test_failure_set_diff.py
          python3 -m unittest -v test_bind_gov_doc_001_input.py

      - name: Audit required-check state at merge time
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        run: |
          set -euo pipefail
          set +e
          python3 scripts/ci/check_red_required_merges.py \
            --repo "${GITHUB_REPOSITORY}" \
            --since "2026-11-28T00:00:00Z" \
            --limit 200 \
            --baseline scripts/ci/baselines/red-required-merges.txt \
            --format text > red-required-merges.txt
          audit_status=$?
          set -e

          cat red-required-merges.txt

          {
            echo "## Red required merges audit"
            echo
            echo 'Check-run lookup anchor: `pull_request.head.sha`.'
            echo
            echo 'Finding record key: `pull_request.merge_commit_sha`.'
            echo
            if grep -q '^RED_REQUIRED_MERGE ' red-required-merges.txt; then
              echo '### Findings'
              echo
              echo '```text'
              cat red-required-merges.txt
              echo '```'
            elif [ "$audit_status" -eq 2 ]; then
              echo '### Audit incomplete'
              echo
              echo 'The checker could not establish a complete verdict.'
            else
              echo 'No new red-required-merge findings.'
            fi
          } >> "$GITHUB_STEP_SUMMARY"

          exit "$audit_status"

```
