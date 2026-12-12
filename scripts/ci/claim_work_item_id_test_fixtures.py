#!/usr/bin/env python3
"""Tests for the create-only claim tool, the claim checker and the workflow.

Offline: a fake API exercises the six-step claim flow including the race, and a
throwaway local Git repository is the "remote" for the checker. The real
GitHub concurrency proof is scripts/ci/test_aid_claim_race.ps1, run manually
against a disposable repository; it is not part of this file.
"""
from __future__ import annotations

import base64
import contextlib
import hashlib
import http.client
import io
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import check_work_item_claims as checker  # noqa: E402
import claim_work_item_id as claim_tool  # noqa: E402

REPO_ROOT = os.path.dirname(os.path.dirname(HERE))
WORKFLOW = os.path.join(REPO_ROOT, ".github", "workflows", "architecture-consistency.yml")


class FakeApi:
    """In-memory GitHub git-data API with create-only ref semantics."""

    def __init__(
        self,
        refs: dict[str, str] | None = None,
        login: str = "alice",
        tree: dict[str, str] | None = None,
        truncated: bool = False,
    ) -> None:
        self.refs = dict(refs or {})
        self.login = login
        self.tree = dict(tree or {})
        self.truncated = truncated
        self.lock = threading.Lock()
        self.create_calls: list[tuple[str, str]] = []
        self.deleted: list[str] = []
        self.blobs: dict[str, str] = {}
        self._objects: dict[str, dict] = {}
        self._trees: dict[str, list[dict]] = {}
        self._commits: dict[str, dict] = {}

        base_entries = [
            {"path": name, "type": "blob", "sha": self._blob_sha(text)}
            for name, text in self.tree.items()
        ]
        self._trees["tree-base"] = base_entries

    def _store(self, kind: str, payload: dict) -> str:
        digest = hashlib.sha1(
            (kind + repr(sorted(payload.items()))).encode("utf-8")
        ).hexdigest()
        self._objects[digest] = payload
        return digest

    def _blob_sha(self, text: str) -> str:
        digest = hashlib.sha1(text.encode("utf-8")).hexdigest()
        self.blobs[digest] = text
        return digest

    def repo_path(self, suffix: str) -> str:
        return "/repos/o/r" + suffix

    def call(self, method: str, path: str, body: dict | None = None):
        body = body or {}

        if method == "GET" and path == "/user":
            return 200, {"login": self.login}

        if path.startswith("/repos/o/r/git/trees/") and method == "GET":
            sha = path.split("/git/trees/", 1)[1].split("?", 1)[0]
            entries = self._trees.get(sha)
            if entries is None:
                return 404, {"message": "Not Found"}
            return 200, {
                "sha": sha,
                "tree": [dict(entry) for entry in entries],
                "truncated": self.truncated,
            }

        if path.startswith("/repos/o/r/git/blobs/") and method == "GET":
            sha = path.rsplit("/", 1)[1]
            text = self.blobs.get(sha)
            if text is None:
                return 404, {"message": "Not Found"}
            return 200, {
                "sha": sha,
                "content": base64.b64encode(text.encode("utf-8")).decode("ascii"),
                "encoding": "base64",
            }

        if path.startswith("/repos/o/r/git/ref/heads/"):
            suffix = path[len("/repos/o/r/git/ref/heads/") :]
            sha = self.refs.get("refs/heads/" + suffix)
            if sha is None:
                return 404, {"message": "Not Found"}
            return 200, {
                "ref": "refs/heads/" + suffix,
                "object": {"sha": sha},
            }

        if (
            path.startswith("/repos/o/r/git/commits/")
            and method == "GET"
        ):
            sha = path.rsplit("/", 1)[1]
            commit = self._commits.get(sha)
            if commit is None:
                # 夹具仅模拟 base commit；生产代码必须 fail-closed。
                return 200, {"sha": sha, "tree": {"sha": "tree-base"}}
            return 200, dict(commit)

        if path == "/repos/o/r/git/blobs" and method == "POST":
            sha = self._blob_sha(body["content"])
            self._store("blob", body)
            return 201, {"sha": sha}

        if path == "/repos/o/r/git/trees" and method == "POST":
            base_sha = body.get("base_tree", "tree-base")
            base_entries = self._trees.get(base_sha)
            if base_entries is None:
                return 422, {"message": "Unknown base tree"}

            entries = {entry["path"]: dict(entry) for entry in base_entries}
            for item in body.get("tree", []):
                item = dict(item)
                if item.get("sha") is None:
                    entries.pop(item["path"], None)
                else:
                    entries[item["path"]] = item

            sha = self._store("tree", body)
            self._trees[sha] = sorted(
                entries.values(), key=lambda entry: entry["path"]
            )
            return 201, {"sha": sha}

        if path == "/repos/o/r/git/commits" and method == "POST":
            sha = self._store("commit", body)
            commit = {
                "sha": sha,
                "tree": {"sha": body["tree"]},
                "parents": [{"sha": parent} for parent in body.get("parents", [])],
            }
            self._commits[sha] = commit
            return 201, {"sha": sha}

        if path == "/repos/o/r/git/refs" and method == "POST":
            with self.lock:
                self.create_calls.append((body["ref"], body["sha"]))
                if body["ref"] in self.refs:
                    return 422, {"message": "Reference already exists"}
                self.refs[body["ref"]] = body["sha"]
                return 201, {
                    "ref": body["ref"],
                    "object": {"sha": body["sha"]},
                }

        if method == "DELETE" and path.startswith("/repos/o/r/git/refs/"):
            ref = "refs/" + path[len("/repos/o/r/git/refs/") :]
            with self.lock:
                self.deleted.append(ref)
                self.refs.pop(ref, None)
            return 204, None

        raise AssertionError(f"unexpected call {method} {path}")


class GitFixture:
    """A throwaway repository that is also the 'origin' for the checker."""

    def __init__(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.path = self._tmp.name
        self.git("init", "-b", "main")
        self.git("config", "user.email", "t@example.invalid")
        self.git("config", "user.name", "t")

    def git(self, *args: str) -> str:
        result = subprocess.run(
            ["git", *args], cwd=self.path, capture_output=True, text=True
        )
        if result.returncode:
            raise AssertionError(f"git {' '.join(args)}: {result.stderr}")
        return result.stdout.strip()

    def write(self, relative: str, text: str) -> None:
        target = os.path.join(self.path, relative)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)

    def commit(self, message: str) -> str:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
        return self.git("rev-parse", "HEAD")

    def claim(self, work_item_id: str, record: str) -> str:
        path = f"scripts/ci/aid-claims/records/{work_item_id}.yaml"
        self.write(path, record)
        sha = self.commit(f"claim {work_item_id}")
        self.git("update-ref", f"refs/heads/aid-claims/{work_item_id}", sha)
        # Leave the claim commit behind so the next commit is the candidate head.
        self.git("reset", "-q", "--hard", "HEAD~1")
        return sha

    def write_event(self, work_item_id: str, event_id: str, event: dict) -> str:
        path = f"scripts/ci/aid-claims/events/{work_item_id}/{event_id}.yaml"
        self.write(path, yaml.safe_dump(event, sort_keys=False))
        sha = self.commit(f"event {event_id}")
        self.git(
            "update-ref",
            f"refs/heads/aid-claim-events/{work_item_id}/{event_id}",
            sha,
        )
        self.git("reset", "-q", "--hard", "HEAD~1")
        return sha

    def attest(self, work_item_id: str, attestation: dict) -> str:
        """Point the claim ref at a commit that carries only the attestation.

        Quarantine replaces records/<AID>.yaml with attestations/<AID>.yaml;
        the two never coexist.
        """
        path = f"scripts/ci/aid-claims/attestations/{work_item_id}.yaml"
        self.write(path, yaml.safe_dump(attestation, sort_keys=False))
        sha = self.commit(f"quarantine {work_item_id}")
        self.git("update-ref", f"refs/heads/aid-claims/{work_item_id}", sha)
        self.git("reset", "-q", "--hard", "HEAD~1")
        return sha

    def close(self) -> None:
        self._tmp.cleanup()


def record_for(work_item_id: str, **overrides) -> str:
    base = {
        "schema_version": 1,
        "work_item_id": work_item_id,
        "status": "CLAIMED",
        "claim": {
            "principal": "alice",
            "actor": "alice",
            "issue_number": 1,
            "pull_request_number": None,
            "source_branch": "work/x",
            "created_at": "2026-11-29T00:00:00Z",
            "expires_at": "2026-12-13T00:00:00Z",
            "nonce": "n",
        },
        "target": {
            "manifest_path": f"14-ai-development/work-items/{work_item_id}/manifest.yaml"
        },
        "provenance": {"kind": "live_claim", "claim_commit": "SELF"},
    }
    for key, value in overrides.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            base[key] = {**base[key], **value}
        else:
            base[key] = value
    return yaml.safe_dump(base, sort_keys=False)


def manifest(work_item_id: str) -> str:
    return f"work_item_id: {work_item_id}\ntitle: t\n"


def quarantine_for(work_item_id: str) -> dict:
    """The attestation shape a quarantine commit publishes (AID-2026-566)."""
    return {
        "schema_version": 1,
        "work_item_id": work_item_id,
        "status": "QUARANTINED",
        "authorization_established": False,
        "approved_issue": "oahcom/AiMemoryBrainArchitecture#2204",
        "attestation": {
            "original_tip_sha": "8fa5cd42d3b12695e5586721822bdfe48819e34d",
            "reason": "UNUSED_CLAIM_NO_PROJECTION",
            "quarantined_at": "2026-12-02T10:33:57Z",
        },
    }

def stage0_manifest(
    proposed_id: str,
    identifier_status: str | None = (
        "coordinator_verified_unique_see_identifier_evidence"
    ),
) -> str:
    identifier_status_line = (
        f'  identifier_status: "{identifier_status}"\n'
        if identifier_status is not None
        else ""
    )
    return (
        'manifest_version: "1.0"\n'
        'record_type: "STAGE_0_WORK_ITEM_REGISTRATION"\n'
        'registration_stage: "STAGE_0"\n'
        'registration_status: "PENDING_COORDINATOR_REGISTRATION"\n'
        '\n'
        'work_item:\n'
        f'  proposed_id: "{proposed_id}"\n'
        f'{identifier_status_line}'
        '  title: "Stage 0 registration fixture"\n'
        '  requirement_id: "REQ-08"\n'
        '  requirement_issue: '
        '"https://github.com/oahcom/AiMemoryBrainArchitecture/issues/348"\n'
        '  coordination_issue: '
        '"https://github.com/oahcom/AiMemoryBrainArchitecture/issues/345"\n'
        '  work_class: "ARCHITECTURE_DESIGN"\n'
        '  risk_level: "R3_SECURITY_AND_PROTOCOL"\n'
        '  priority: "PENDING_AUTHORITY_DECISION"\n'
        '\n'
        'repository:\n'
        '  name: "oahcom/AiMemoryBrainArchitecture"\n'
        '  url: "https://github.com/oahcom/AiMemoryBrainArchitecture"\n'
        '  baseline_branch: "main"\n'
        '  baseline_commit: '
        '"c970c4a61b623c1f127624f60666b0a27e7e0594"\n'
        '  known_architecture_invariants: '
        '"33b037318e459ebb73bea33b3186f31a41d5dcfe"\n'
    )




class CountingApi(FakeApi):
    """FakeApi that records how many HTTP calls actually reached it."""

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.calls = 0

    def call(self, method, path, body=None):
        self.calls += 1
        return super().call(method, path, body)


