#!/usr/bin/env python3
"""Audit the content of closed-unmerged PRs for content that never reached main.

Why this exists
---------------
A PR that is closed without merging keeps its commits alive in exactly one
place: ``refs/pull/<N>/head`` on the remote. They are not in any local branch
and not in any worktree, so a branch/worktree ledger (ORPHAN_BRANCH_REGISTER)
cannot see them, and main cannot see them either. Delete the ref - or let a
fork be GC'd - and the work is gone with no trace in ``git log``.

This script walks that channel on a schedule instead of once, classifies each
closed-unmerged PR into one of five buckets, and (with ``--rescue``) pins every
LOST head to ``rescue/pr<N>-<slug>`` before anyone can make it disappear.

Five verdicts (see docstring of ``classify`` for the exact predicates)
----------------------------------------------------------------------
MERGED-EQUIVALENT  main already has the commits or the content
SUPERSEDED         a merged PR merged *after* this PR's base rewrote the same files
STALE              change too small to be worth keeping, or obvious wip/tmp residue
LOST               substantive content that main does not have -> back this up
LOST-crates        same, and the change touches ``crates/`` (boundary-bypass signal)

Exit codes
----------
0  no LOST
1  LOST found and ``--rescue`` was not given (make CI notice it)
2  ``--rescue`` ran but at least one push failed

No third-party dependencies: ``urllib`` for GitHub, ``subprocess`` for git.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

GRAPHQL_URL = "https://api.github.com/graphql"
CRATES_PREFIX = "crates/"
# A line shorter than this is boilerplate (braces, imports, blank-ish) and is
# excluded from the survival ratio, which compares added lines against the
# current content of main.
TRIVIAL_LINE = 20
# Fraction of a PR's added lines that must still exist verbatim in main before
# the PR counts as absorbed. Deliberately high: a false LOST costs one push, a
# false MERGED-EQUIVALENT costs the work.
ABSORBED_RATIO = 0.60
# File-set overlap with a later merged PR before SUPERSEDED is considered.
SUPERSEDED_OVERLAP = 0.50
# A superseder must also have carried at least this share of the PR's own added
# lines into main. Without it, sharing a hot file would masquerade as coverage.
PARTIAL_LANDING = 0.30
# Total changed lines at or below which a PR is STALE by size.
TINY_CHANGE = 20
WIP_MARKERS = ("wip", "tmp", "scratch", "draft", "_wip", ".orig", ".rej")


# --------------------------------------------------------------------------
# GitHub
# --------------------------------------------------------------------------

def read_token(explicit: str | None) -> str:
    if explicit:
        return Path(explicit).read_text(encoding="utf-8").strip()
    for name in ("GITHUB_TOKEN", "GH_TOKEN"):
        value = os.environ.get(name)
        if value:
            return value.strip()
    raise SystemExit(
        "no token: pass --token-file or set GITHUB_TOKEN/GH_TOKEN"
    )


def graphql(query: str, variables: dict, token: str) -> dict:
    body = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    request = urllib.request.Request(
        GRAPHQL_URL,
        data=body,
        headers={
            "Authorization": "Bearer " + token,
            "Content-Type": "application/json",
            "User-Agent": "closed-pr-content-audit",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            payload = json.loads(response.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as error:
        raise SystemExit(f"graphql HTTP {error.code}: {error.read()[:200]!r}")
    if "errors" in payload:
        raise SystemExit(f"graphql errors: {json.dumps(payload['errors'])[:400]}")
    return payload["data"]["repository"]


PR_PAGE = """
query($owner:String!,$name:String!,$cursor:String){
  repository(owner:$owner,name:$name){
    pullRequests(first:50,states:[CLOSED],
                 orderBy:{field:CREATED_AT,direction:DESC}, after:$cursor){
      pageInfo{hasNextPage endCursor}
      nodes{number title closedAt createdAt merged headRefOid}
    }
  }
}
"""

ONE_PR = """
query($owner:String!,$name:String!,$number:Int!){
  repository(owner:$owner,name:$name){
    pullRequest(number:$number){number title closedAt createdAt merged headRefOid}
  }
}
"""


def fetch_closed_unmerged(repo: str, since: dt.datetime, token: str,
                          only: list[int] | None = None) -> list[dict]:
    owner, name = repo.split("/", 1)
    found: list[dict] = []
    if only:
        for number in only:
            node = graphql(ONE_PR, {"owner": owner, "name": name,
                                    "number": number}, token)["pullRequest"]
            if node and not node["merged"]:
                found.append(node)
            elif node:
                print(f"PR{number} is merged; skipped", file=sys.stderr)
        return found

    cursor = None
    while True:
        page = graphql(PR_PAGE, {"owner": owner, "name": name,
                                 "cursor": cursor}, token)["pullRequests"]
        reached_boundary = False
        for node in page["nodes"]:
            # closedAt >= since implies createdAt >= since, so creation time is
            # the only safe stopping condition under CREATED_AT ordering.
            created = dt.datetime.fromisoformat(
                node["createdAt"].replace("Z", "+00:00"))
            if created < since:
                reached_boundary = True
                break
            if node["merged"]:
                continue
            closed = dt.datetime.fromisoformat(
                node["closedAt"].replace("Z", "+00:00"))
            if closed < since:
                continue
            found.append(node)
        if reached_boundary or not page["pageInfo"]["hasNextPage"]:
            return found
        cursor = page["pageInfo"]["endCursor"]


# --------------------------------------------------------------------------
# git
# --------------------------------------------------------------------------

class Git:
    def __init__(self, root: Path, main: str = "origin/main"):
        self.root = root
        self.main = main
        self._rev_lines: dict[tuple[str, str], set[str]] = {}

    def __call__(self, *args: str) -> str:
        result = subprocess.run(["git", "--no-pager", *args], cwd=self.root,
                                capture_output=True)
        return result.stdout.decode("utf-8", "replace")

    def ok(self, *args: str) -> bool:
        return subprocess.run(["git", *args], cwd=self.root,
                              capture_output=True).returncode == 0

    def is_ancestor(self, sha: str) -> bool:
        return self.ok("merge-base", "--is-ancestor", sha, self.main)

    def merge_base(self, sha: str) -> str:
        return self("merge-base", self.main, sha).strip()

    def exists_in_main(self, path: str) -> bool:
        return self.ok("cat-file", "-e", f"{self.main}:{path}")

    def commit_time(self, rev: str) -> int:
        raw = self("log", "-1", "--format=%ct", rev).strip()
        return int(raw) if raw else 0

    def changed_files(self, base: str, sha: str) -> list[str]:
        out = self("diff", "--name-only", base, sha)
        return [line for line in out.splitlines() if line.strip()]

    def added_lines(self, base: str, sha: str) -> list[str]:
        diff = self("diff", "-U0", base, sha)
        lines = []
        for raw in diff.splitlines():
            if raw.startswith("+") and not raw.startswith("+++"):
                text = raw[1:].strip()
                if len(text) >= TRIVIAL_LINE:
                    lines.append(text)
        return lines

    def lines_at(self, rev: str, path: str) -> set[str]:
        key = (rev, path)
        if key not in self._rev_lines:
            result = subprocess.run(["git", "show", f"{rev}:{path}"],
                                    cwd=self.root, capture_output=True)
            if result.returncode != 0:
                self._rev_lines[key] = set()
            else:
                self._rev_lines[key] = {
                    line.strip()
                    for line in result.stdout.decode("utf-8", "replace").splitlines()
                    if line.strip()
                }
        return self._rev_lines[key]

    def main_lines(self, path: str) -> set[str]:
        return self.lines_at(self.main, path)

    def identical_in_main(self, sha: str, path: str) -> bool:
        result = subprocess.run(["git", "show", f"{sha}:{path}"],
                                cwd=self.root, capture_output=True)
        if result.returncode != 0:
            return False
        return result.stdout == subprocess.run(
            ["git", "show", f"{self.main}:{path}"], cwd=self.root,
            capture_output=True).stdout

    def superseders(self, files: list[str], sha: str,
                    after_time: int) -> list[dict]:
        """Merged PRs that touched >=50% of ``files`` after this PR's base.

        A commit that is already an ancestor of ``sha`` is part of the PR's own
        base, so it cannot have superseded anything: the PR was written on top
        of it. That exclusion is what keeps a follow-up fix (which naturally
        shares the file it fixes) from being misread as its own replacement.
        """
        if not files:
            return []
        log = self("log", "--format=C%x1f%H%x1f%ct%x1f%s", "--name-only", self.main,
                   "--", *files)
        ours = set(files)
        blocks: dict[int, dict] = {}
        current: dict | None = None
        for line in log.splitlines():
            if line.startswith("C\x1f"):
                _, commit, when, subject = line.split("\x1f", 3)
                match = re.search(r"\(#(\d+)\)|Merge pull request #(\d+)", subject)
                current = {"commit": commit, "time": int(when),
                           "subject": subject, "files": set()}
                if match:
                    number = int(match.group(1) or match.group(2))
                    current["number"] = number
                    blocks.setdefault(number, current)
                continue
            if current is not None and line.strip():
                current["files"].add(line.strip())
        merged = []
        for number, block in blocks.items():
            if block["time"] <= after_time:
                continue
            if self.ok("merge-base", "--is-ancestor", block["commit"], sha):
                continue
            overlap = len(ours & block["files"]) / len(ours)
            if overlap >= SUPERSEDED_OVERLAP:
                merged.append({"number": number, "overlap": round(overlap, 2),
                               "commit": block["commit"][:10],
                               "subject": block["subject"][:90]})
        merged.sort(key=lambda item: (-item["overlap"], -item["number"]))
        return merged

    def push_rescue(self, sha: str, ref: str) -> tuple[bool, str]:
        result = subprocess.run(["git", "push", "origin",
                                 f"{sha}:refs/heads/{ref}"],
                                cwd=self.root, capture_output=True)
        if result.returncode != 0:
            return False, result.stderr.decode("utf-8", "replace").strip()[-200:]
        remote = self("ls-remote", "origin", f"refs/heads/{ref}").strip()
        return remote.startswith(sha), remote


# --------------------------------------------------------------------------
# facts + classification
# --------------------------------------------------------------------------

def collect(git: Git, pr: dict) -> dict:
    sha = pr["headRefOid"]
    base = git.merge_base(sha)
    files = git.changed_files(base, sha)
    added = git.added_lines(base, sha)
    now_lines: set[str] = set()
    base_lines: set[str] = set()
    absent = []
    for path in files:
        if git.exists_in_main(path):
            now_lines |= git.main_lines(path)
        else:
            absent.append(path)
        base_lines |= git.lines_at(base, path)
    # Only lines the PR actually introduced can prove the PR landed: a line that
    # already existed at the merge base is boilerplate shared with older code and
    # would otherwise inflate the ratio for any rewrite of the same file.
    introduced = [line for line in added if line not in base_lines]
    surviving = sum(1 for line in introduced if line in now_lines)
    total = len(introduced)
    stat = git("diff", "--shortstat", base, sha).strip()
    ins = int(re.search(r"(\d+) insertion", stat).group(1)) if "insertion" in stat else 0
    dele = int(re.search(r"(\d+) deletion", stat).group(1)) if "deletion" in stat else 0
    return {
        "number": pr["number"],
        "title": pr["title"],
        "closed_at": pr["closedAt"],
        "sha": sha,
        "merge_base": base,
        "files": files,
        "absent_in_main": absent,
        "has_crates": any(path.startswith(CRATES_PREFIX) for path in files),
        "insertions": ins,
        "deletions": dele,
        "added_lines": total,
        "surviving_lines": surviving,
        "survival": round(surviving / total, 3) if total else 1.0,
        "ancestor": git.is_ancestor(sha),
        "all_identical": bool(files) and not absent and all(
            git.identical_in_main(sha, path) for path in files),
        "superseders": [] if git.is_ancestor(sha) else git.superseders(
            files, sha, git.commit_time(base)),
    }


def classify(facts: dict) -> tuple[str, str]:
    """Return (verdict, reason). Pure: no git, no network.

    1. commits already in main                         -> MERGED-EQUIVALENT
    2. every changed file byte-identical in main       -> MERGED-EQUIVALENT
    3. >=60% of the added lines survive in main        -> MERGED-EQUIVALENT (absorbed)
    4. tiny change, or wip/tmp residue in the paths    -> STALE
    5. a merged PR merged after this PR's base rewrote
       >=50% of the same files AND >=30% of this PR's
       added lines landed in main                       -> SUPERSEDED
    6. otherwise                                       -> LOST[-crates]
    """
    if facts["ancestor"]:
        return "MERGED-EQUIVALENT", "commits are ancestors of main"
    if facts["all_identical"]:
        return "MERGED-EQUIVALENT", "every changed file is byte-identical in main"

    tiny = facts["insertions"] + facts["deletions"] <= TINY_CHANGE
    wip = any(marker in path.lower() for path in facts["files"]
              for marker in WIP_MARKERS)
    if tiny or wip:
        return "STALE", ("change is <=%d lines" % TINY_CHANGE) if tiny else \
            "path carries wip/tmp residue"

    if facts["survival"] >= ABSORBED_RATIO:
        return "MERGED-EQUIVALENT", (
            "%.0f%% of added lines survive verbatim in main"
            % (100 * facts["survival"]))

    # File overlap alone is not evidence of coverage: hot files (main.rs,
    # check_rt_gates.py, the GOV-DOC binder) are touched by every lane, so a
    # follow-up fix would look like a replacement. Demand that at least
    # PARTIAL_LANDING of the PR's own added lines actually reached main before
    # calling it SUPERSEDED; otherwise the safe answer is LOST.
    if facts["superseders"] and facts["survival"] >= PARTIAL_LANDING:
        best = facts["superseders"][0]
        return "SUPERSEDED", (
            "PR #%s merged later rewrote %.0f%% of the same files and %.0f%% of "
            "this PR's lines landed" % (best["number"], 100 * best["overlap"],
                                        100 * facts["survival"]))

    verdict = "LOST-crates" if facts["has_crates"] else "LOST"
    reason = "%d added lines, only %.0f%% survive in main" % (
        facts["added_lines"], 100 * facts["survival"])
    if facts["absent_in_main"]:
        reason += "; %d file(s) absent from main" % len(facts["absent_in_main"])
    return verdict, reason


def rescue_ref(facts: dict) -> str:
    words = re.sub(r"[^a-z0-9]+", " ", facts["title"].lower()).split()
    slug = ""
    for word in words:
        candidate = f"{slug}-{word}" if slug else word
        if len(candidate) > 40:
            break
        slug = candidate
    return f"rescue/pr{facts['number']}-{slug or 'untitled'}"


# --------------------------------------------------------------------------
# reporting
# --------------------------------------------------------------------------

def summarise(records: list[dict], as_of: str) -> str:
    lost = [r for r in records if r["verdict"].startswith("LOST")]
    lines = sum(r["insertions"] for r in lost)
    crates = [r for r in lost if r["has_crates"]]
    counts: dict[str, int] = {}
    for record in records:
        counts[record["verdict"]] = counts.get(record["verdict"], 0) + 1
    out = [
        f"# closed-PR content audit — {as_of}",
        "",
        f"scanned {len(records)} closed-unmerged PR(s): "
        + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())),
        "",
        "| PR | closed | crates | commits lost | insertions | verdict | evidence |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for record in sorted(records, key=lambda r: r["number"]):
        out.append("| #%d | %s | %s | %d | +%d | %s | %s |" % (
            record["number"], record["closed_at"][:10],
            "YES" if record["has_crates"] else "-",
            record["commits"], record["insertions"],
            record["verdict"], record["reason"]))
    out += [
        "",
        f"LOST: **{len(lost)}** / insertions **+{lines}** / with crates **{len(crates)}**",
    ]
    if lost:
        out.append("")
        out.append("rescue refs to pin:")
        for record in sorted(lost, key=lambda r: r["number"]):
            out.append(f"- `{record['sha']}:refs/heads/{rescue_ref(record)}`")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", default="oahcom/AiMemoryBrainArchitecture")
    parser.add_argument("--since", default=None,
                        help="ISO timestamp (default: 7 days ago)")
    parser.add_argument("--prs", default=None,
                        help="comma separated PR numbers, ignoring --since")
    parser.add_argument("--root", default=".")
    parser.add_argument("--main", default="origin/main")
    parser.add_argument("--token-file", default=None)
    parser.add_argument("--jsonl", default=None,
                        help="write one record per line here (default: stdout only)")
    parser.add_argument("--rescue", action="store_true",
                        help="push every LOST head to rescue/pr<N>-<slug>")
    args = parser.parse_args(argv)

    now = dt.datetime.now(dt.timezone.utc)
    since = (dt.datetime.fromisoformat(args.since.replace("Z", "+00:00"))
             if args.since else now - dt.timedelta(days=7))
    only = [int(x) for x in args.prs.split(",")] if args.prs else None
    token = read_token(args.token_file)
    git = Git(Path(args.root), args.main)

    prs = fetch_closed_unmerged(args.repo, since, token, only)
    records = []
    for pr in prs:
        facts = collect(git, pr)
        verdict, reason = classify(facts)
        facts["verdict"] = verdict
        facts["reason"] = reason
        facts["commits"] = len([line for line in git(
            "log", "--oneline", "%s..%s" % (git.main, facts["sha"])
        ).splitlines() if line.strip()])
        records.append(facts)

    if args.jsonl:
        Path(args.jsonl).write_text(
            "\n".join(json.dumps(r, ensure_ascii=False) for r in records) + "\n",
            encoding="utf-8")

    print(summarise(records, now.strftime("%Y-%m-%dT%H:%M:%SZ")))

    failures = 0
    if args.rescue:
        for record in records:
            if not record["verdict"].startswith("LOST"):
                continue
            ref = rescue_ref(record)
            pushed, detail = git.push_rescue(record["sha"], ref)
            print(f"rescue {ref}: {'ok' if pushed else 'FAILED'} {detail}",
                  file=sys.stderr)
            failures += 0 if pushed else 1

    lost = any(r["verdict"].startswith("LOST") for r in records)
    if args.rescue and failures:
        return 2
    return 1 if lost and not args.rescue else 0


if __name__ == "__main__":
    sys.exit(main())
