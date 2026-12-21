#!/usr/bin/env python3
"""Boundedly repair interrupted A-authoritative work-item claim projections."""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys

from work_item_claim_snapshot import AuthorityIncompleteError, bounded_env_int
import reconcile_work_item_claims as reconcile

CI = Path(__file__).resolve().parent
CLAIM_TOOL = CI / "claim_work_item.py"
B_PATH = reconcile.DEFAULT_B_PATH


def git(root: Path, *args: str, timeout: int) -> str:
    result = subprocess.run(["git", "-C", str(root), *args], text=True,
                            capture_output=True, timeout=timeout, check=False)
    if result.returncode:
        raise AuthorityIncompleteError(
            f"git {' '.join(args)} failed ({result.returncode}): {result.stderr.strip()}"
        )
    return result.stdout.strip()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--remote", default="origin")
    parser.add_argument("--ref", default="refs/heads/work-item-claims")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    try:
        limit = bounded_env_int(os.environ, "AIMBA_REPAIR_MAX_ITEMS", 10, 1, 50,
                                AuthorityIncompleteError)
        timeout = bounded_env_int(os.environ, "AIMBA_GIT_TIMEOUT_SECONDS", 30, 5, 120,
                                  AuthorityIncompleteError)
        root = Path(args.repo_root).resolve()
        if args.ref != "refs/heads/work-item-claims":
            raise AuthorityIncompleteError("--ref must name the canonical work-item-claims branch")
        remote_url = git(root, "remote", "get-url", args.remote, timeout=timeout)
        if not args.remote or "\n" in remote_url:
            raise AuthorityIncompleteError("invalid remote")
        prefix = f"refs/remotes/{args.remote}/"
        git(root, "fetch", "--no-tags", args.remote,
            f"+refs/heads/aid-claims/*:{prefix}aid-claims/*",
            f"+refs/heads/aid-claim-events/*:{prefix}aid-claim-events/*",
            f"+{args.ref}:{prefix}work-item-claims", timeout=timeout)
        report_out = io.StringIO()
        with contextlib.redirect_stdout(report_out):
            code = reconcile.main([
                "--repo-root", str(root), "--a-prefix", prefix + "aid-claims",
                "--events-prefix", prefix + "aid-claim-events",
                "--b-ref", prefix + "work-item-claims", "--b-path", B_PATH,
                "--tree-ref", "HEAD", "--json",
            ])
        if code != 0:
            raise AuthorityIncompleteError(f"reconciliation exited {code}")
        report = json.loads(report_out.getvalue())
        pending = report["slices"]["A_ref_only"]
        ids = [item["work_item_id"] for item in pending]
        selected = ids[:limit]
        print(f"A_ref_only pending={len(ids)} selected={len(selected)} limit={limit}")
        if args.dry_run:
            for aid in selected:
                print(f"DRY_RUN {aid}")
            return 0

        env = dict(os.environ)
        env["GIT_AUTHOR_NAME"] = env.get("GIT_AUTHOR_NAME") or "github-actions[bot]"
        env["GIT_AUTHOR_EMAIL"] = (
            env.get("GIT_AUTHOR_EMAIL") or
            "41898282+github-actions[bot]@users.noreply.github.com"
        )
        env["GIT_COMMITTER_NAME"] = env.get("GIT_COMMITTER_NAME") or "github-actions[bot]"
        env["GIT_COMMITTER_EMAIL"] = (
            env.get("GIT_COMMITTER_EMAIL") or
            "41898282+github-actions[bot]@users.noreply.github.com"
        )
        # claim_work_item.py deliberately uses origin; override only its URL so
        # --remote remains supported without changing the projection contract.
        env["GIT_CONFIG_COUNT"] = str(int(env.get("GIT_CONFIG_COUNT", "0")) + 1)
        slot = int(env["GIT_CONFIG_COUNT"]) - 1
        env[f"GIT_CONFIG_KEY_{slot}"] = "remote.origin.url"
        env[f"GIT_CONFIG_VALUE_{slot}"] = remote_url
        failures = []
        for aid in selected:
            try:
                result = subprocess.run(
                    [sys.executable, str(CLAIM_TOOL), "--id", aid,
                     "--repair-projection", "--repository",
                     os.environ.get("GITHUB_REPOSITORY", "oahcom/AiMemoryBrainArchitecture"),
                     "--ref", args.ref], cwd=root, env=env, text=True,
                    capture_output=True, timeout=timeout, check=False,
                )
            except (OSError, subprocess.TimeoutExpired) as exc:
                failures.append(f"repair {aid} could not complete: {exc}")
                continue
            if result.stdout:
                print(result.stdout, end="")
            if result.stderr:
                print(result.stderr, file=sys.stderr, end="")
            if result.returncode != 0:
                failures.append(f"repair {aid} failed with exit {result.returncode}")
        if len(ids) > limit:
            failures.append(f"repair limit reached; {len(ids) - limit} pending item(s) remain")
        if failures:
            for failure in failures:
                print(f"REPAIR INCOMPLETE: {failure}", file=sys.stderr)
            return 2
        return 0
    except (AuthorityIncompleteError, OSError, subprocess.TimeoutExpired, ValueError,
            KeyError, TypeError) as exc:
        print(f"REPAIR INCOMPLETE: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
