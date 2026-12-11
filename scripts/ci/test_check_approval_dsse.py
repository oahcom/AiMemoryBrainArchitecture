"""Positive and negative unit tests for scripts/ci/check_approval_dsse.py (G1)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_approval_dsse as dsse  # noqa: E402


def test_repo_root_passes_preserving_legacy_v1():
    repo_root = Path(__file__).resolve().parents[2]
    res = dsse.verify_repository(repo_root)
    assert res.ok, f"Expected repo check to pass, got errors: {res.errors}"
    assert res.legacy_count == 43


def test_v2_valid_signed_record_passes(tmp_path: Path):
    fixture = dsse._make_signed_v2_fixture(tmp_path / "ok")
    res = dsse.verify_repository(fixture)
    assert res.ok
    assert res.v2_verified_count == 1


def test_v2_frontmatter_tamper_fails_closed(tmp_path: Path):
    fixture = dsse._make_signed_v2_fixture(tmp_path / "tamper", tamper_frontmatter=True)
    res = dsse.verify_repository(fixture)
    assert not res.ok
    assert any("sha256 mismatch" in e for e in res.errors)


def test_v2_missing_sigstore_sidecar_fails_closed(tmp_path: Path):
    fixture = dsse._make_signed_v2_fixture(tmp_path / "nosidecar", omit_sidecar=True)
    res = dsse.verify_repository(fixture)
    assert not res.ok
    assert any("missing required .sigstore.json" in e for e in res.errors)


def test_v2_forged_script_approver_fails_closed(tmp_path: Path):
    fixture = dsse._make_signed_v2_fixture(tmp_path / "forged", forged_approver=True)
    res = dsse.verify_repository(fixture)
    assert not res.ok
    assert any("forbidden or missing approver" in e for e in res.errors)


def test_v2_duplicate_initial_fails_closed(tmp_path: Path):
    fixture = dsse._make_signed_v2_fixture(tmp_path / "dup", duplicate_initial=True)
    res = dsse.verify_repository(fixture)
    assert not res.ok
    assert any("duplicate INITIAL" in e for e in res.errors)


def test_v2_approved_targeting_draft_doc_fails_closed(tmp_path: Path):
    fixture = dsse._make_signed_v2_fixture(tmp_path / "draft", doc_status="Draft")
    res = dsse.verify_repository(fixture)
    assert not res.ok
    assert any("Draft document" in e for e in res.errors)


def test_rfc9162_merkle_root_deterministic():
    r1 = dsse.rfc9162_merkle_root([b"a", b"b", b"c"])
    r2 = dsse.rfc9162_merkle_root([b"a", b"b", b"c"])
    r3 = dsse.rfc9162_merkle_root([b"a", b"b", b"d"])
    assert r1 == r2 and r1 != r3 and len(r1) == 64
