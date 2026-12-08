"""Regression tests for the trusted-base pure architecture CI entry point."""
from __future__ import annotations

import os
import pathlib
import sys
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import pure_arch_guard as guard
import pure_arch_policy as policy


BASE = "1" * 40
HEAD = "2" * 40
MERGE_BASE = "3" * 40
DIFF_COMMAND = (
    "git", "diff", "--name-status", "-z", "--find-renames", "--find-copies-harder", MERGE_BASE, HEAD
)


def _mock_enforce(payload: bytes, calls: list | None = None):
    def fake_run(command, **kwargs):
        if calls is not None:
            calls.append(command)
        output = {
            ("git", "rev-parse", "HEAD"): BASE.encode(),
            ("git", "merge-base", BASE, HEAD): MERGE_BASE.encode(),
            DIFF_COMMAND: payload,
        }.get(tuple(command), b"")
        return subprocess.CompletedProcess(command, 0, output, b"")
    return mock.patch.object(guard.subprocess, "run", side_effect=fake_run)


class TemporaryGitRepository:
    """A real worktree plus bare origin for exercising guard.enforce end to end."""

    def __init__(self, files: dict[str, str]):
        self.temp = tempfile.TemporaryDirectory(prefix="pure-arch-guard-")
        self.root = pathlib.Path(self.temp.name)
        self.remote = self.root / "remote.git"
        self.work = self.root / "work"
        subprocess.run(["git", "init", "--bare", str(self.remote)], check=True,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        subprocess.run(["git", "init", str(self.work)], check=True,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.git("config", "user.name", "Pure Arch Test")
        self.git("config", "user.email", "pure-arch-test@example.invalid")
        self.git("remote", "add", "origin", str(self.remote))
        for name, value in files.items():
            self.write(name, value)
        self.git("add", "-A")
        self.git("commit", "-m", "base")
        self.base = self.git("rev-parse", "HEAD").strip()
        self.git("push", "origin", "HEAD:refs/heads/base")

    def git(self, *args: str) -> str:
        result = subprocess.run(["git", *args], cwd=self.work, check=True,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return result.stdout.decode().strip()

    def write(self, name: str, value: str) -> None:
        path = self.work / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value, encoding="utf-8")

    def remove(self, name: str) -> None:
        (self.work / name).unlink()

    def make_head(self, message: str = "head") -> str:
        self.git("add", "-A")
        self.git("commit", "-m", message)
        head = self.git("rev-parse", "HEAD").strip()
        self.git("push", "--force", "origin", "HEAD:refs/heads/test-head")
        self.git("reset", "--hard", self.base)
        return head

    def close(self) -> None:
        self.temp.cleanup()


class PureArchGuardTests(unittest.TestCase):
    def test_pr_modified_guard_script_is_not_executed(self):
        calls = []
        with _mock_enforce(b"M\0scripts/ci/pure_arch_guard.py\0", calls):
            self.assertEqual(guard.enforce(BASE, HEAD), 0)
        self.assertIn(["git", "fetch", "--no-tags", "origin", HEAD], calls)
        self.assertTrue(all(command[0] == "git" for command in calls))
        self.assertFalse(any("python" in " ".join(command) for command in calls))

    def test_base_advance_uses_merge_base_as_diff_start(self):
        calls = []
        with _mock_enforce(b"M\0docs/allowed.md\0", calls):
            self.assertEqual(guard.enforce(BASE, HEAD), 0)
        self.assertIn(list(DIFF_COMMAND), calls)
        self.assertNotIn(
            ["git", "diff", "--name-status", "-z", "--find-renames", BASE, HEAD],
            calls,
        )

    def test_pure_deletion_of_every_forbidden_family_is_allowed(self):
        paths = (
            "crates/old/src/lib.rs",
            "benchmarks/old/bench.py",
            "Cargo.toml",
            "Cargo.lock",
            "nested/deep/old.RS",
        )
        payload = b"".join(b"D\0" + path.encode() + b"\0" for path in paths)
        with _mock_enforce(payload):
            self.assertEqual(guard.enforce(BASE, HEAD), 0)

    def test_mixed_deletion_and_non_deletion_is_blocked(self):
        payload = (
            b"D\0crates/removed.rs\0"
            b"M\0docs/allowed.md\0"
            b"A\0nested/new/CARGO.TOML\0"
        )
        with _mock_enforce(payload):
            self.assertEqual(guard.enforce(BASE, HEAD), 1)

    def test_repo_wide_case_insensitive_cargo_and_rust_names_block_a_m_t(self):
        forbidden = (
            "Cargo.toml", "nested/CARGO.LOCK", "deep/caRgo.TomL",
            "src/lib.rs", "Nested/MODULE.RS", "x/y/CoRe.Rs",
        )
        for status in ("A", "M", "T"):
            for path in forbidden:
                with self.subTest(status=status, path=path):
                    payload = status.encode() + b"\0" + path.encode() + b"\0"
                    with _mock_enforce(payload):
                        self.assertEqual(guard.enforce(BASE, HEAD), 1)

    def test_rename_and_copy_records_check_both_source_and_destination(self):
        records = (
            b"R100\0docs/old.md\0nested/CaRGo.LoCk\0",
            b"R100\0CrAtEs/old.rs\0docs/new.md\0",
            b"C100\0docs/template.md\0nested/COPY.RS\0",
            b"C100\0benchmarks/template.md\0docs/copy.md\0",
        )
        for payload in records:
            with self.subTest(payload=payload), _mock_enforce(payload):
                self.assertEqual(guard.enforce(BASE, HEAD), 1)

    def test_deletion_paths_still_fail_closed_on_invalid_path(self):
        for path in (b"../escape.rs", b"/absolute/Cargo.toml", b""):
            with self.subTest(path=path):
                payload = b"D\0" + path + b"\0"
                with _mock_enforce(payload):
                    with self.assertRaises(ValueError):
                        guard.enforce(BASE, HEAD)

        with mock.patch.dict(os.environ, {"BASE_SHA": BASE, "HEAD_SHA": HEAD}):
            with _mock_enforce(b"D\0../escape.rs\0"):
                self.assertEqual(guard.main(), 2)

    def test_legal_non_forbidden_paths_allow_all_supported_statuses(self):
        for status, payload in (
            ("D", b"D\0docs/removed.md\0"),
            ("A", b"A\0docs/new.md\0"),
            ("M", b"M\0README.md\0"),
            ("T", b"T\0docs/link.md\0"),
            ("R", b"R100\0docs/old.md\0guides/new.md\0"),
            ("C", b"C100\0docs/template.md\0guides/copy.md\0"),
        ):
            with self.subTest(status=status), _mock_enforce(payload):
                self.assertEqual(guard.enforce(BASE, HEAD), 0)

    def test_original_forbidden_roots_remain_blocked_for_non_deletions(self):
        for path in ("crates/new/file.txt", "benchmarks/new/bench.py", "CRATES/x", "BenchMarks/x"):
            with self.subTest(path=path):
                with _mock_enforce(b"A\0" + path.encode() + b"\0"):
                    self.assertEqual(guard.enforce(BASE, HEAD), 1)

    def test_policy_normalizes_case_but_rejects_invalid_paths(self):
        self.assertEqual(policy.FORBIDDEN_ROOTS, ("crates", "benchmarks"))
        self.assertEqual(policy.FORBIDDEN_FILENAMES, frozenset({"cargo.toml", "cargo.lock"}))
        for path in ("Cargo.toml", "a/CARGO.LOCK", "src/FILE.RS", "CRATES/a", "BenchMarks/a"):
            self.assertTrue(policy.is_forbidden_path(path), path)
        for path in ("", "../x", "a/../b", "/root/Cargo.toml", "C:\\Cargo.toml"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                policy.is_forbidden_path(path)

    def test_paths_rejects_malformed_status_and_truncated_records(self):
        for bad in (
            b"Afoo\0docs/ok.md\0", b"X\0docs/ok.md\0", b"Rabc\0a\0b\0",
            b"R100\0only_one_path\0", b"M\0", b"M\0docs/allowed.md",
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                guard._paths(bad)

    def test_invalid_sha_and_git_failure_return_exit_code_2_from_main(self):
        with mock.patch.dict(os.environ, {"BASE_SHA": "SHORT", "HEAD_SHA": HEAD}, clear=False):
            self.assertEqual(guard.main(), 2)
        def fail_run(command, **kwargs):
            return subprocess.CompletedProcess(command, 128, b"", b"fatal: bad object")
        with mock.patch.dict(os.environ, {"BASE_SHA": BASE, "HEAD_SHA": HEAD}, clear=False):
            with mock.patch.object(guard.subprocess, "run", side_effect=fail_run):
                self.assertEqual(guard.main(), 2)

    def test_checkout_must_match_trusted_base(self):
        def fake_run(command, **kwargs):
            return subprocess.CompletedProcess(command, 0, b"4" * 40, b"")
        with mock.patch.object(guard.subprocess, "run", side_effect=fake_run):
            with self.assertRaisesRegex(RuntimeError, "trusted checkout mismatch"):
                guard.enforce(BASE, HEAD)

    def test_real_git_fixture_pure_deletion_and_mixed_pr(self):
        fixture = TemporaryGitRepository({
            "crates/old/src/lib.rs": "fn old() {}\n",
            "benchmarks/old/bench.py": "print('old')\n",
            "Cargo.toml": "[workspace]\n",
            "Cargo.lock": "# old lock\n",
            "src/old.RS": "fn old() {}\n",
            "docs/readme.md": "base\n",
        })
        self.addCleanup(fixture.close)
        old_cwd = pathlib.Path.cwd()
        try:
            os.chdir(fixture.work)
            for name in (
                "crates/old/src/lib.rs", "benchmarks/old/bench.py",
                "Cargo.toml", "Cargo.lock", "src/old.RS",
            ):
                fixture.remove(name)
            deletion_head = fixture.make_head("pure forbidden deletions")
            self.assertEqual(guard.enforce(fixture.base, deletion_head), 0)

            fixture.write("crates/mixed.rs", "fn forbidden() {}\n")
            fixture.remove("benchmarks/old/bench.py")
            fixture.write("docs/readme.md", "changed\n")
            mixed_head = fixture.make_head("mixed change")
            self.assertEqual(guard.enforce(fixture.base, mixed_head), 1)

            fixture.write("docs/rename-source.md", "rename content\n")
            rename_base = fixture.make_head("add rename source")
            fixture.git("checkout", "-B", "rename-test", rename_base)
            (fixture.work / "deep").mkdir(parents=True, exist_ok=True)
            (fixture.work / "docs/rename-source.md").rename(fixture.work / "deep/CaRGo.LoCk")
            rename_head = fixture.make_head("rename into forbidden filename")
            fixture.git("checkout", "--detach", rename_base)
            self.assertEqual(guard.enforce(rename_base, rename_head), 1)

            fixture.write("docs/copy-source.md", "copy payload\n")
            copy_base = fixture.make_head("add copy source")
            fixture.git("checkout", "-B", "copy-test", copy_base)
            (fixture.work / "nested").mkdir(parents=True, exist_ok=True)
            shutil.copyfile(fixture.work / "docs/copy-source.md", fixture.work / "nested/COPY.RS")
            copy_head = fixture.make_head("copy into forbidden rust filename")
            raw_copy = subprocess.run(
                ["git", "diff", "--name-status", "-z", "--find-renames",
                 "--find-copies-harder", copy_base, copy_head],
                cwd=fixture.work, check=True, stdout=subprocess.PIPE,
            ).stdout
            self.assertTrue(any(kind == "C" for kind, _ in guard._paths(raw_copy)), raw_copy)
            fixture.git("checkout", "--detach", copy_base)
            self.assertEqual(guard.enforce(copy_base, copy_head), 1)

            for forbidden in ("nested/CARGO.TOML", "deep/CoRe.Rs"):
                fixture.write(forbidden, "new forbidden asset\n")
                file_head = fixture.make_head("add " + forbidden)
                self.assertEqual(guard.enforce(fixture.base, file_head), 1)
        finally:
            os.chdir(old_cwd)

    def test_workflow_controls_main_and_release_and_checks_out_base(self):
        root = pathlib.Path(__file__).resolve().parents[2]
        workflow = (root / ".github/workflows/pure-arch-guard.yml").read_text(encoding="utf-8")
        self.assertIn('branches: ["main", "release/*"]', workflow)
        checkout = workflow.split("- uses: actions/checkout@v4", 1)[1].split("- name:", 1)[0]
        self.assertIn("ref: ${{ github.event.pull_request.base.sha }}", checkout)
        self.assertNotIn("pull_request.head.sha", checkout)

    def test_workflow_disables_persisted_credentials_on_all_checkouts(self):
        root = pathlib.Path(__file__).resolve().parents[2]
        lines = (root / ".github/workflows/pure-arch-guard.yml").read_text(encoding="utf-8").splitlines()
        checkout_blocks = []
        idx = 0
        while idx < len(lines):
            stripped = lines[idx].strip()
            if stripped.startswith("- uses: actions/checkout@"):
                indent = len(lines[idx]) - len(lines[idx].lstrip(" "))
                block = [lines[idx]]
                idx += 1
                while idx < len(lines):
                    nxt = lines[idx]
                    nxt_indent = len(nxt) - len(nxt.lstrip(" "))
                    if nxt.strip() and nxt_indent <= indent:
                        break
                    block.append(nxt)
                    idx += 1
                checkout_blocks.append(block)
            else:
                idx += 1
        self.assertEqual(len(checkout_blocks), 2, f"expected 2 checkout steps, found {len(checkout_blocks)}")
        for step_index, block in enumerate(checkout_blocks):
            with_lines = [line.strip() for line in block]
            self.assertIn("with:", with_lines, f"checkout step {step_index} missing with: block")
            self.assertIn("persist-credentials: false", with_lines, f"checkout step {step_index} missing persist-credentials: false")


if __name__ == "__main__":
    unittest.main()
