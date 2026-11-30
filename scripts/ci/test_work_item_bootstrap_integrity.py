#!/usr/bin/env python3
"""Negative-first tests for the bootstrap integrity gate.

Every case builds a real Git repository with a real claim ref and a real
ledger ref, generates a work item, then damages the result by hand.  A case
passes only when the gate reports the expected violation -- a mocked return
value would not prove the gate reads the files.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
CHECKER = HERE / "check_work_item_bootstrap_integrity.py"
AUTHORITY = HERE / "claim_authority.py"
AID = "AID-2026-900"
REPOSITORY = "oahcom/AiMemoryBrainArchitecture"
DIRECTORY = "14-ai-development/work-items/" + AID


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=repo, check=True, capture_output=True,
        text=True, encoding="utf-8",
    ).stdout.strip()


def metadata(domain: str = "security-governance", role: str = "work-record",
             steward: str = "Architecture Governance") -> dict:
    return {
        "steward": steward,
        "domain": domain,
        "role": role,
        "lifecycle": {
            "approval": {"decision_status": "Draft"},
            "evidence_verification": {"verification_status": "Unverified"},
            "usage_status": "Active",
            "modification_status": "Modified",
        },
        "authority": {"canonical_status": "Non-Canonical", "normative_status": "Informative"},
    }


def front_matter(meta: dict) -> str:
    return "---\n" + yaml.safe_dump({"document_metadata": meta}, sort_keys=False) + "---\n"


def manifest_text(**overrides) -> str:
    manifest = {
        "schema_version": 1,
        "work_item_id": AID,
        "title": "Fixture work item",
        "owner": "oahcom",
        "repository": REPOSITORY,
        "document_metadata": metadata(),
        "session_evidence": [{
            "role": "IMPLEMENTATION_SESSION",
            "session_reference_status": "NOT_RECORDED",
            "session_reference_reason": "test fixture",
        }],
        "implementation": {"status": "NOT_STARTED"},
    }
    manifest.update(overrides)
    return yaml.safe_dump(manifest, sort_keys=False, allow_unicode=True)


def ledger_text(*, status: str = "CLAIMED", pull_request: int = 9999,
                history: list | None = None, include: bool = True) -> str:
    claims = []
    if include:
        claims.append({
            "work_item_id": AID,
            "status": status,
            "repository": REPOSITORY,
            "pull_request": pull_request,
            "owner_work_item": AID,
            "claimed_at": "2026-11-30T00:00:00Z",
            "updated_at": "2026-11-30T00:00:00Z",
            "history": history or [],
        })
    return yaml.safe_dump({
        "schema_version": 2,
        "registry": {"repository": REPOSITORY, "canonical_branch": "work-item-claims"},
        "claims": claims,
    }, sort_keys=False)


def claim_text(principal: str = "oahcom") -> str:
    return yaml.safe_dump({
        "schema_version": 1,
        "work_item_id": AID,
        "status": "CLAIMED",
        "claim": {
            "principal": principal,
            "actor": principal,
            "pull_request_number": None,
            "source_branch": "test/fixture",
            "created_at": "2026-11-30T00:00:00Z",
            "nonce": "0" * 32,
        },
        "target": {"manifest_path": DIRECTORY + "/manifest.yaml"},
    }, sort_keys=False)


def commit_all(repo: Path, message: str) -> str:
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)
    return git(repo, "rev-parse", "HEAD")


def build_fixture(root: Path) -> Path:
    repo = root / "repo"
    repo.mkdir()
    git(repo, "init", "-q")
    git(repo, "config", "user.email", "gate-test@example.invalid")
    git(repo, "config", "user.name", "Gate Test")
    (repo / "scripts/ci").mkdir(parents=True)
    shutil.copy(AUTHORITY, repo / "scripts/ci/claim_authority.py")

    (repo / "14-ai-development/work-items").mkdir(parents=True)
    index = repo / "14-ai-development/work-items/INDEX.md"
    index.write_text("# Work items\n\n| Work Item | Title |\n|---|---|\n", encoding="utf-8")
    commit_all(repo, "base")

    record = repo / ("scripts/ci/aid-claims/records/%s.yaml" % AID)
    record.parent.mkdir(parents=True)
    record.write_text(claim_text(), encoding="utf-8")
    claim_commit = commit_all(repo, "claim")
    git(repo, "update-ref", "refs/remotes/origin/aid-claims/" + AID, claim_commit)

    target = repo / DIRECTORY
    target.mkdir(parents=True)
    (target / "manifest.yaml").write_text(manifest_text(), encoding="utf-8")
    (target / "prompt-v1.md").write_text(
        front_matter(metadata()) + "# prompt\n", encoding="utf-8")
    (target / "session-evidence.md").write_text(
        front_matter(metadata()) + "# evidence\n", encoding="utf-8")
    index.write_text(
        index.read_text(encoding="utf-8")
        + "| [%s](%s/manifest.yaml) | Fixture |\n" % (AID, AID),
        encoding="utf-8",
    )
    commit_all(repo, "work item")

    ledger = repo / "14-ai-development/work-items/registry/work-item-claims.yaml"
    ledger.parent.mkdir(parents=True, exist_ok=True)
    ledger.write_text(ledger_text(), encoding="utf-8")
    ledger_commit = commit_all(repo, "ledger")
    git(repo, "update-ref", "refs/remotes/origin/work-item-claims", ledger_commit)
    return repo


def run_gate(repo: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(CHECKER), "--root", str(repo), "--paths", DIRECTORY,
         "--repository", REPOSITORY, "--pull-request", "9999"],
        cwd=repo, capture_output=True, text=True, encoding="utf-8",
    )


class BootstrapIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.repo = build_fixture(self.root)
        self.target = self.repo / DIRECTORY

    def tearDown(self):
        self.temp.cleanup()

    def assertViolation(self, code: int, output: str, marker: str) -> None:
        self.assertEqual(code, 1, output)
        self.assertIn(marker, output)

    def rewrite(self, name: str, text: str) -> None:
        (self.target / name).write_text(text, encoding="utf-8")

    def repoint_ledger(self, text: str) -> None:
        path = self.repo / "14-ai-development/work-items/registry/work-item-claims.yaml"
        path.write_text(text, encoding="utf-8")
        commit = commit_all(self.repo, "ledger mutation")
        git(self.repo, "update-ref", "refs/remotes/origin/work-item-claims", commit)

    def repoint_claim(self, text: str) -> None:
        path = self.repo / ("scripts/ci/aid-claims/records/%s.yaml" % AID)
        path.write_text(text, encoding="utf-8")
        commit = commit_all(self.repo, "claim mutation")
        git(self.repo, "update-ref", "refs/remotes/origin/aid-claims/" + AID, commit)

    def test_generated_work_item_passes(self):
        result = run_gate(self.repo)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("PASS", result.stdout)

    def test_missing_manifest(self):
        (self.target / "manifest.yaml").unlink()
        result = run_gate(self.repo)
        self.assertViolation(result.returncode, result.stdout, "BOOTSTRAP_MANIFEST_MISSING")

    def test_missing_prompt(self):
        (self.target / "prompt-v1.md").unlink()
        result = run_gate(self.repo)
        self.assertViolation(result.returncode, result.stdout, "BOOTSTRAP_PROMPT_MISSING")

    def test_missing_session_evidence(self):
        (self.target / "session-evidence.md").unlink()
        result = run_gate(self.repo)
        self.assertViolation(result.returncode, result.stdout, "BOOTSTRAP_SESSION_EVIDENCE_MISSING")

    def test_prompt_without_metadata(self):
        self.rewrite("prompt-v1.md", "# prompt without front matter\n")
        result = run_gate(self.repo)
        self.assertViolation(result.returncode, result.stdout, "BOOTSTRAP_PROMPT_METADATA_MISSING")

    def test_invalid_domain(self):
        self.rewrite("manifest.yaml", manifest_text(
            document_metadata=metadata(domain="unknown-domain")))
        result = run_gate(self.repo)
        self.assertViolation(result.returncode, result.stdout, "BOOTSTRAP_CLASSIFICATION_INVALID")

    def test_missing_role(self):
        broken = metadata()
        broken.pop("role")
        self.rewrite("manifest.yaml", manifest_text(document_metadata=broken))
        result = run_gate(self.repo)
        self.assertViolation(result.returncode, result.stdout, "BOOTSTRAP_CLASSIFICATION_INVALID")

    def test_invalid_session_status(self):
        self.rewrite("manifest.yaml", manifest_text(session_evidence=[{
            "role": "IMPLEMENTATION_SESSION",
            "session_reference_status": "UNKNOWN",
        }]))
        result = run_gate(self.repo)
        self.assertViolation(result.returncode, result.stdout, "BOOTSTRAP_SESSION_STATUS_INVALID")

    def test_invalid_implementation_status(self):
        self.rewrite("manifest.yaml", manifest_text(implementation={"status": "DONE"}))
        result = run_gate(self.repo)
        self.assertViolation(result.returncode, result.stdout, "BOOTSTRAP_IMPLEMENTATION_STATUS_INVALID")

    def test_ledger_entry_removed(self):
        self.repoint_ledger(ledger_text(include=False))
        result = run_gate(self.repo)
        self.assertViolation(result.returncode, result.stdout, "BOOTSTRAP_DUAL_REGISTRATION_MISSING")

    def test_claim_principal_changed(self):
        self.repoint_claim(claim_text(principal="someone-else"))
        result = run_gate(self.repo)
        self.assertViolation(result.returncode, result.stdout, "BOOTSTRAP_AUTHORITY_MISMATCH")

    def test_ledger_pull_request_changed(self):
        self.repoint_ledger(ledger_text(pull_request=1234))
        result = run_gate(self.repo)
        self.assertViolation(result.returncode, result.stdout, "BOOTSTRAP_PR_OWNER_MISMATCH")

    def test_withdrawn_claim_is_not_active(self):
        history = [{
            "event": "WITHDRAWN_BEFORE_MERGE",
            "reason_code": "PR_DECLARATION_MISMATCH",
            "evidence": {"main_contains_work_item": False},
        }]
        self.repoint_ledger(ledger_text(status="WITHDRAWN_BEFORE_MERGE", history=history))
        result = run_gate(self.repo)
        self.assertViolation(result.returncode, result.stdout, "BOOTSTRAP_CLAIM_NOT_ACTIVE")

    def test_unreadable_manifest_is_incomplete(self):
        self.rewrite("manifest.yaml", "work_item_id: [unclosed\n")
        result = run_gate(self.repo)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("INCOMPLETE", result.stdout)

    def test_marker_does_not_buy_a_pass(self):
        broken = metadata()
        broken.pop("domain")
        text = manifest_text(document_metadata=broken) + "bootstrap-generated: true\n"
        self.rewrite("manifest.yaml", text)
        result = run_gate(self.repo)
        self.assertViolation(result.returncode, result.stdout, "BOOTSTRAP_CLASSIFICATION_INVALID")

    def test_manifest_identity_tamper(self):
        self.rewrite("manifest.yaml", manifest_text(work_item_id="AID-2026-901"))
        result = run_gate(self.repo)
        self.assertViolation(result.returncode, result.stdout, "BOOTSTRAP_AUTHORITY_MISMATCH")


if __name__ == "__main__":
    unittest.main()
