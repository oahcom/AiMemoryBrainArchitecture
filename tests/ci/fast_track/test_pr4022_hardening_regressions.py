"""Regression tests for PR #4022 P0/P1 hardening fixes (facade)."""

from __future__ import annotations

from pathlib import Path
import unittest

from tests.ci.fast_track.test_pr4022_identity_and_branch_regressions import (
    TestPR4022IdentityAndReleaseBranchRegressions,
)
from tests.ci.fast_track.test_pr4022_merge_and_symlink_regressions import (
    TestPR4022MergeAndSymlinkRegressions,
)
from tests.ci.fast_track.test_pr4022_workflow_and_ack_regressions import (
    TestPR4022WorkflowAndAckRegressions,
)

REPO_ROOT = Path(__file__).resolve().parents[3]

__all__ = [
    "REPO_ROOT",
    "TestPR4022IdentityAndReleaseBranchRegressions",
    "TestPR4022MergeAndSymlinkRegressions",
    "TestPR4022WorkflowAndAckRegressions",
    "TestSerialAutomergeModuleSplit",
]


class TestSerialAutomergeModuleSplit(unittest.TestCase):
    """Ensure automerge_validators split preserves facade exports and <1000-line ceiling."""

    def test_facade_reexports_match_validators_module(self) -> None:
        from scripts.ci.fast_track import automerge_validators as av
        from scripts.ci.fast_track import serial_automerge_engine as sae

        for name in (
            "ACK_VERDICT_SCHEMA_VERSION",
            "BLOCKING_LABELS",
            "DEFAULT_RECEIPT_TTL_SECONDS",
            "REQUIRED_CI_CHECKS",
            "AutomergeError",
            "AutomergeResult",
            "CasShaMismatchError",
            "ReceiptPersistenceError",
            "build_receipt_ref",
            "validate_ack_verdict",
            "validate_pr_changed_files_for_fast_track",
            "validate_pr_state",
            "validate_required_ci_checks",
        ):
            self.assertIs(getattr(sae, name), getattr(av, name))

    def test_all_fast_track_production_modules_under_1000_lines(self) -> None:
        fast_track_dir = Path(__file__).resolve().parents[3] / "scripts" / "ci" / "fast_track"
        for py_file in sorted(fast_track_dir.glob("*.py")):
            line_count = len(py_file.read_text(encoding="utf-8").splitlines())
            self.assertLess(
                line_count,
                1000,
                f"{py_file.name} has {line_count} lines (must be < 1000)",
            )


if __name__ == "__main__":
    unittest.main()


def test_fast_track_workflow_pins_checkout_to_validated_base_sha_and_positive_ack_run_id() -> None:
    wf = (Path(__file__).resolve().parents[3] / ".github/workflows/fast-track-automerge.yml").read_text(
        encoding="utf-8"
    )
    assert "id: validate_inputs" in wf
    assert 'if [[ ! "$INPUT_ACK_RUN_ID" =~ ^[1-9][0-9]*$ ]]; then' in wf
    assert 'base_sha={head_sha.lower()}' in wf
    assert "ref: ${{ steps.validate_inputs.outputs.base_sha }}" in wf
    assert "ref: ${{ inputs.base_branch }}" not in wf
    assert '--expected-base-sha "$EXPECTED_BASE_SHA"' in wf


def test_verify_local_head_matches_base_sha_fail_closed(tmp_path: Path) -> None:
    import subprocess
    import pytest
    from scripts.ci.fast_track.serial_automerge_engine import (
        AutomergeError,
        verify_local_head_matches_base_sha,
    )

    subprocess.run(["git", "init"], cwd=tmp_path, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=tmp_path, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=tmp_path, check=True)
    (tmp_path / "f.txt").write_text("hi\n", encoding="utf-8")
    subprocess.run(["git", "add", "f.txt"], cwd=tmp_path, check=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=tmp_path, check=True, capture_output=True)
    head_sha = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=tmp_path, text=True, capture_output=True, check=True
    ).stdout.strip().lower()

    assert verify_local_head_matches_base_sha(head_sha.upper(), repo_root=tmp_path) == head_sha

    with pytest.raises(AutomergeError) as exc_info:
        verify_local_head_matches_base_sha("0" * 40, repo_root=tmp_path)
    assert exc_info.value.code == "LOCAL_HEAD_MISMATCH"

    with pytest.raises(AutomergeError) as exc_bad:
        verify_local_head_matches_base_sha("not-a-sha", repo_root=tmp_path)
    assert exc_bad.value.code == "INVALID_EXPECTED_BASE_SHA"
