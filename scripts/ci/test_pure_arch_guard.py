"""Regression tests for the trusted-base pure architecture CI entry point."""
from __future__ import annotations

import os
import pathlib
import re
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
        consolidated = (root / ".github/workflows/ci-docs-protocol-hygiene.yml").read_text(encoding="utf-8")
        pr_gate = (root / ".github/workflows/pr-gate.yml").read_text(encoding="utf-8")
        self.assertTrue(
            self._covers_main_and_release(workflow)
            or (self._covers_main_and_release(consolidated) and "pure_arch_guard.py" in consolidated)
            or (self._covers_main_and_release(pr_gate) and "pure_arch_guard.py" in pr_gate),
            "pure-arch-guard must cover main and release/* via pure-arch-guard.yml, ci-docs-protocol-hygiene.yml, or pr-gate.yml",
        )
        checkout_steps = self._extract_checkout_steps(workflow)
        self.assertGreaterEqual(
            len(checkout_steps),
            1,
            "pure-arch-guard.yml must declare at least one actions/checkout step",
        )
        first_with = checkout_steps[0]["with"]
        self.assertIsInstance(first_with, dict, "first actions/checkout step must declare with: mapping")
        first_ref = str(first_with.get("ref", ""))
        self.assertEqual(first_ref, "${{ github.event.pull_request.base.sha }}")
        self.assertNotIn("pull_request.head.sha", first_ref)

    @staticmethod
    def _parse_yaml_scalar(raw: str) -> str | None:
        val = raw.strip()
        if not val:
            return None
        if val[0] in ("'", '"'):
            quote = val[0]
            end = val.find(quote, 1)
            if end == -1:
                return None
            trailing = val[end + 1 :].strip()
            if trailing and not trailing.startswith("#"):
                return None
            return val[1:end]
        return val.split("#", 1)[0].strip() or None

    @classmethod
    def _covers_main_and_release(cls, text: str) -> bool:
        # Match on.pull_request.branches structurally (flow or block sequence),
        # never matching push/other triggers or malformed flow lists.
        lines = text.splitlines()
        idx = 0
        while idx < len(lines):
            raw = lines[idx]
            stripped = raw.strip()
            if not stripped or stripped.startswith("#"):
                idx += 1
                continue
            indent = len(raw) - len(raw.lstrip(" "))
            if indent == 0 and re.match(r"""^(?:on|'on'|"on")\s*:\s*(?:#.*)?$""", stripped):
                idx += 1
                on_child_indent: int | None = None
                while idx < len(lines):
                    pr_raw = lines[idx]
                    pr_stripped = pr_raw.strip()
                    if not pr_stripped or pr_stripped.startswith("#"):
                        idx += 1
                        continue
                    pr_indent = len(pr_raw) - len(pr_raw.lstrip(" "))
                    if pr_indent <= 0:
                        break
                    if on_child_indent is None:
                        on_child_indent = pr_indent
                    if pr_indent == on_child_indent and re.match(r"^pull_request\s*:\s*(?:#.*)?$", pr_stripped):
                        idx += 1
                        pr_child_indent: int | None = None
                        while idx < len(lines):
                            b_raw = lines[idx]
                            b_stripped = b_raw.strip()
                            if not b_stripped or b_stripped.startswith("#"):
                                idx += 1
                                continue
                            b_indent = len(b_raw) - len(b_raw.lstrip(" "))
                            if b_indent <= pr_indent:
                                break
                            if pr_child_indent is None:
                                pr_child_indent = b_indent
                            if b_indent != pr_child_indent:
                                idx += 1
                                continue
                            m = re.match(r"^branches\s*:(.*)$", b_stripped)
                            if not m:
                                idx += 1
                                continue
                            rest = m.group(1).strip()
                            names: list[str] = []
                            if rest.startswith("["):
                                close_idx = rest.find("]")
                                if close_idx == -1:
                                    return False
                                trailing = rest[close_idx + 1 :].strip()
                                if trailing and not trailing.startswith("#"):
                                    return False
                                for item in rest[1:close_idx].split(","):
                                    parsed = cls._parse_yaml_scalar(item)
                                    if parsed is None:
                                        return False
                                    names.append(parsed)
                            elif not rest or rest.startswith("#"):
                                idx += 1
                                while idx < len(lines):
                                    item_raw = lines[idx]
                                    item_stripped = item_raw.strip()
                                    if not item_stripped or item_stripped.startswith("#"):
                                        idx += 1
                                        continue
                                    item_indent = len(item_raw) - len(item_raw.lstrip(" "))
                                    if item_indent < b_indent or (item_indent == b_indent and not item_stripped.startswith("-")):
                                        break
                                    item_match = re.match(r"^-\s+(.+)$", item_stripped)
                                    if not item_match:
                                        return False
                                    parsed = cls._parse_yaml_scalar(item_match.group(1))
                                    if parsed is None:
                                        return False
                                    names.append(parsed)
                                    idx += 1
                            else:
                                return False
                            return "main" in names and any(n in ("release/*", "release/**") for n in names)
                        continue
                    idx += 1
                continue
            idx += 1
        return False

    def test_covers_main_and_release_requires_pull_request_wildcard_release_branch(self):
        self.assertTrue(
            self._covers_main_and_release(
                'on:\n  pull_request:\n    branches: ["main", "release/*"]\n'
            )
        )
        self.assertTrue(
            self._covers_main_and_release(
                "on:\n  pull_request:\n    branches: [main, develop, 'release/**', 'hotfix/**']\n"
            )
        )
        self.assertTrue(
            self._covers_main_and_release(
                "on:\n  pull_request:\n    branches:\n      - main\n      - 'release/**'\n"
            )
        )
        self.assertFalse(
            self._covers_main_and_release(
                'on:\n  pull_request:\n    branches: ["main", "release/2026-12-16"]\n'
            )
        )
        self.assertFalse(
            self._covers_main_and_release(
                'on:\n  pull_request:\n    branches: ["release/*"]\n'
            )
        )
        self.assertFalse(
            self._covers_main_and_release(
                'on:\n  pull_request:\n    branches: ["main", "develop"]\n'
            )
        )
        self.assertFalse(
            self._covers_main_and_release(
                "on:\n  pull_request:\n    branches: [main, develop]\n  push:\n    branches: [main, 'release/**']\n"
            )
        )
        self.assertFalse(
            self._covers_main_and_release(
                "on:\n  pull_request:\n    branches: [main, 'release/**'\n"
            )
        )

    @staticmethod
    def _extract_checkout_steps(workflow_text: str) -> list[dict[str, object]]:
        """Parse workflow YAML steps structurally and return all actions/checkout steps."""
        def _parse_scalar(raw_val: str) -> str:
            val = raw_val.strip()
            if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
                return val[1:-1]
            return val.split("#", 1)[0].strip()

        block_indicators = frozenset({"|", ">", "|-", ">-", "|+", ">+"})
        lines = workflow_text.splitlines()
        checkout_steps: list[dict[str, object]] = []
        idx = 0
        while idx < len(lines):
            raw = lines[idx]
            stripped = raw.strip()
            if not stripped or stripped.startswith("#"):
                idx += 1
                continue
            if stripped == "steps:":
                steps_indent = len(raw) - len(raw.lstrip(" "))
                idx += 1
                step_indent: int | None = None
                while idx < len(lines):
                    step_raw = lines[idx]
                    step_stripped = step_raw.strip()
                    if not step_stripped or step_stripped.startswith("#"):
                        idx += 1
                        continue
                    cur_indent = len(step_raw) - len(step_raw.lstrip(" "))
                    if cur_indent <= steps_indent:
                        break
                    if step_indent is None:
                        if not step_stripped.startswith("- "):
                            break
                        step_indent = cur_indent
                    if cur_indent != step_indent or not step_stripped.startswith("- "):
                        idx += 1
                        continue
                    step_lines = [(cur_indent + 2, step_stripped[2:].strip())]
                    idx += 1
                    while idx < len(lines):
                        nxt = lines[idx]
                        nxt_stripped = nxt.strip()
                        if not nxt_stripped or nxt_stripped.startswith("#"):
                            idx += 1
                            continue
                        nxt_indent = len(nxt) - len(nxt.lstrip(" "))
                        if nxt_indent <= step_indent:
                            break
                        step_lines.append((nxt_indent, nxt_stripped))
                        idx += 1
                    uses_val = ""
                    with_map: dict[str, str] | None = None
                    s_idx = 0
                    top_key_indent = step_indent + 2
                    while s_idx < len(step_lines):
                        key_indent, content = step_lines[s_idx]
                        if key_indent != top_key_indent:
                            s_idx += 1
                            continue
                        if ":" in content:
                            k, v = content.split(":", 1)
                            k = k.strip()
                            v_stripped = v.split("#", 1)[0].strip()
                            if v_stripped in block_indicators:
                                s_idx += 1
                                while s_idx < len(step_lines) and step_lines[s_idx][0] > key_indent:
                                    s_idx += 1
                                continue
                            v = _parse_scalar(v)
                            if k == "uses":
                                uses_val = v
                            elif k == "with":
                                with_map = {}
                                s_idx += 1
                                while s_idx < len(step_lines) and step_lines[s_idx][0] > key_indent:
                                    w_content = step_lines[s_idx][1]
                                    if ":" in w_content:
                                        wk, wv = w_content.split(":", 1)
                                        with_map[wk.strip()] = _parse_scalar(wv)
                                    s_idx += 1
                                continue
                        s_idx += 1
                    if uses_val.startswith("actions/checkout@"):
                        checkout_steps.append({"uses": uses_val, "with": with_map})
                continue
            idx += 1
        return checkout_steps

    def test_workflow_disables_persisted_credentials_on_all_checkouts(self):
        root = pathlib.Path(__file__).resolve().parents[2]
        expected_workflows = {
            ".github/workflows/pure-arch-guard.yml": 2,
        }
        for rel_path, expected_count in expected_workflows.items():
            with self.subTest(workflow=rel_path):
                text = (root / rel_path).read_text(encoding="utf-8")
                checkout_steps = self._extract_checkout_steps(text)
                self.assertEqual(
                    len(checkout_steps),
                    expected_count,
                    f"{rel_path}: expected {expected_count} checkout steps, found {len(checkout_steps)}",
                )
                for step_index, step in enumerate(checkout_steps):
                    with_map = step["with"]
                    self.assertIsInstance(
                        with_map, dict, f"{rel_path} checkout step {step_index} missing with: mapping"
                    )
                    self.assertEqual(
                        with_map.get("persist-credentials"),
                        "false",
                        f"{rel_path} checkout step {step_index} must set with.persist-credentials: false",
                    )

    def test_extract_checkout_steps_ignores_run_block_scalar_and_unquotes_values(self):
        synthetic_workflow = (
            "jobs:\n"
            "  demo:\n"
            "    steps:\n"
            "      - name: Script with fake checkout lines\n"
            "        run: |\n"
            "          echo 'not a checkout step'\n"
            "          uses: actions/checkout@v4\n"
            "          with:\n"
            "            persist-credentials: true\n"
            "      - name: Real double-quoted checkout\n"
            "        uses: \"actions/checkout@v4\"\n"
            "        with:\n"
            "          persist-credentials: \"false\"\n"
            "      - uses: 'actions/checkout@v4'\n"
            "        with:\n"
            "          persist-credentials: 'false'\n"
        )
        checkout_steps = self._extract_checkout_steps(synthetic_workflow)
        self.assertEqual(len(checkout_steps), 2, f"unexpected checkout steps: {checkout_steps}")
        for step in checkout_steps:
            self.assertEqual(step["with"].get("persist-credentials"), "false")


if __name__ == "__main__":
    unittest.main()
