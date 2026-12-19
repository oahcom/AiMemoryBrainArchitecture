#!/usr/bin/env python3
"""Tests for the A allocation authority, the B projection and the gate wiring.

Run: python scripts/ci/test_work_item_claims.py
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import copy
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

CI = Path(__file__).resolve().parent
CHECKER = CI / "check_work_item_uniqueness.py"
CLAIM = CI / "claim_work_item.py"
REGISTRY = "14-ai-development/work-items/registry/work-item-claims.yaml"
ROOT = "14-ai-development/work-items"
REPOSITORY = "oahcom/AiMemoryBrainArchitecture"
REF = "work-item-claims"
AID = "AID-2026-500"

MANIFEST = "work_item_id: {id}\ntitle: t\n"


def load_checker():
    spec = importlib.util.spec_from_file_location("check_work_item_uniqueness", CHECKER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CHECKER_MODULE = load_checker()


def run(cwd, *args, env=None):
    return subprocess.run(
        [sys.executable, *map(str, args)],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        env=env,
    )


def git(cwd, *args):
    result = subprocess.run(
        ["git", *args], cwd=str(cwd), capture_output=True, text=True
    )
    if result.returncode:
        raise AssertionError(f"git {' '.join(args)}: {result.stderr}")
    return result.stdout.strip()


def init_repo(root: Path):
    repo = root / "repo"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.email", "t@example.com")
    git(repo, "config", "user.name", "t")
    (repo / "seed.txt").write_text("seed\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "seed")
    return repo


def commit_file(repo: Path, path: str, text: str, message: str) -> str:
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", message)
    return git(repo, "rev-parse", "HEAD")


def ledger(claims: list[dict], schema_version: int = 2) -> str:
    return yaml.safe_dump(
        {"schema_version": schema_version, "claims": claims},
        sort_keys=False,
        allow_unicode=True,
    )


def claim(work_item_id: str, status: str, pull_request=None, **extra) -> dict:
    record = {
        "work_item_id": work_item_id,
        "status": status,
        "repository": REPOSITORY,
        "pull_request": pull_request,
        "owner_work_item": work_item_id,
        "claimed_at": "2026-11-28T00:00:00Z",
        "updated_at": "2026-11-28T00:00:00Z",
    }
    record.update(extra)
    return record


def projection(work_item_id: str, a_sha: str, status: str = "CLAIMED", pr=42) -> dict:
    """The B row the writer produces for an A claim."""
    return claim(
        work_item_id,
        status,
        pr,
        reservation={
            "method": "migration",
            "ref": f"refs/heads/aid-claims/{work_item_id}",
            "ref_commit_sha": a_sha,
        },
    )


def historical(work_item_id: str, pr) -> dict:
    """A pre-migration B row: a permanent reservation, not an A projection."""
    return claim(
        work_item_id,
        "CLAIMED",
        pr,
        reservation={
            "method": "git-ref",
            "ref": "refs/heads/work-item-claims",
            "ref_commit_sha": None,
        },
    )


def a_record(work_item_id: str, status: str = "CLAIMED", pr=42) -> str:
    pull_request = "null" if pr is None else str(pr)
    return (
        "schema_version: 1\n"
        f"work_item_id: {work_item_id}\n"
        f"status: {status}\n"
        "\n"
        "claim:\n"
        "  principal: tester\n"
        "  actor: tester\n"
        "  issue_number: null\n"
        f"  pull_request_number: {pull_request}\n"
        "  source_branch: test\n"
        '  created_at: "2026-11-28T00:00:00Z"\n'
        '  expires_at: "2026-12-12T00:00:00Z"\n'
        '  nonce: "deadbeef"\n'
        "\n"
        "target:\n"
        f"  manifest_path: {ROOT}/{work_item_id}/manifest.yaml\n"
        "\n"
        "provenance:\n"
        "  kind: live_claim\n"
        f"  claim_ref: refs/heads/aid-claims/{work_item_id}\n"
        "  claim_commit: SELF\n"
        "  claim_commit_derivation: ref_object_sha\n"
    )


def publish_file_ref(repo: Path, ref: str, path: str, text: str, message: str) -> str:
    """Create a commit that carries one file and point refs/heads/<ref> at it.

    The commit is based on the current tip of the same ref when it exists
    (locally or as a remote-tracking ref), otherwise on HEAD, so repeated
    publishes stay fast-forward.
    """
    parent = None
    for candidate in (f"refs/heads/{ref}", f"refs/remotes/origin/{ref}"):
        probe = subprocess.run(
            ["git", "rev-parse", "--verify", "-q", f"{candidate}^{{commit}}"],
            cwd=str(repo),
            capture_output=True,
            text=True,
        )
        if probe.returncode == 0:
            parent = probe.stdout.strip()
            break
    if parent is None:
        parent = git(repo, "rev-parse", "HEAD")
    blob = subprocess.run(
        ["git", "hash-object", "-w", "--stdin"],
        cwd=str(repo),
        input=text,
        capture_output=True,
        text=True,
    ).stdout.strip()
    index = os.path.join(str(repo), ".git", "tmp-index")
    env = dict(os.environ, GIT_INDEX_FILE=index)
    subprocess.run(["git", "read-tree", parent], cwd=str(repo), env=env, check=True)
    subprocess.run(
        ["git", "update-index", "--add", "--cacheinfo", f"100644,{blob},{path}"],
        cwd=str(repo),
        env=env,
        check=True,
    )
    tree = subprocess.run(
        ["git", "write-tree"], cwd=str(repo), env=env, capture_output=True, text=True
    ).stdout.strip()
    os.remove(index)
    commit = subprocess.run(
        ["git", "commit-tree", tree, "-p", parent, "-m", message],
        cwd=str(repo),
        capture_output=True,
        text=True,
    ).stdout.strip()
    git(repo, "update-ref", f"refs/heads/{ref}", commit)
    return commit


def publish_ledger(repo: Path, text: str) -> str:
    return publish_file_ref(repo, REF, REGISTRY, text, "ledger")


def publish_a_claim(repo: Path, work_item_id: str, status: str = "CLAIMED", pr=42) -> str:
    return publish_file_ref(
        repo,
        f"aid-claims/{work_item_id}",
        f"scripts/ci/aid-claims/records/{work_item_id}.yaml",
        a_record(work_item_id, status=status, pr=pr),
        f"claim {work_item_id}",
    )


def invoke(repo: Path, base: str, head: str, *extra):
    return run(repo, CHECKER, "--base", base, "--head", head, *extra)


