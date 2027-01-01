import json
import os
import pathlib
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = pathlib.Path(__file__).with_name("prepare_task.py")
# Forward-only coverage append for main: the release version of this class is
# defined later in the module and wins on release; on main there is no later
# definition, so these assertions test the shared staged-change validator.
import os
import shlex
import subprocess
from pathlib import Path


class PublishHardeningTests(unittest.TestCase):
    WORKFLOW_PATH = (
        Path(__file__).resolve().parents[2]
        / ".github"
        / "workflows"
        / "ai-owner-worker.yml"
    )

    VALIDATOR = (
        Path(__file__).resolve().parents[2]
        / "scripts"
        / "ai_worker"
        / "validate_owner_worker_staged_changes.sh"
    )

    def _extract_step_run_script(self, step_name: str) -> str:
        text = self.WORKFLOW_PATH.read_text(encoding="utf-8")
        idx = text.find(f"- name: {step_name}")
        self.assertNotEqual(idx, -1, f"step not found: {step_name}")
        run_idx = text.find("        run: |\n", idx)
        self.assertNotEqual(run_idx, -1, "publish run block not found")
        block_lines = []
        for line in text[run_idx + len("        run: |\n") :].splitlines():
            if line.startswith("          "):
                block_lines.append(line[10:])
            elif line.strip() == "":
                block_lines.append("")
            else:
                break
        return "\n".join(block_lines)

    def _extract_publish_run_script(self) -> str:
        return self._extract_step_run_script("Apply patch and publish branch")

    def _extract_validation_snippet(self) -> str:
        return (
            "set -euo pipefail\n"
            f"bash {shlex.quote(str(self.VALIDATOR))} strict\n"
        )

    def _extract_codex_validation_snippet(self) -> str:
        return (
            "set -euo pipefail\n"
            f"bash {shlex.quote(str(self.VALIDATOR))} allow-empty\n"
        )

    def _run_validation_in_repo(self, setup_fn, *, snippet: str | None = None) -> subprocess.CompletedProcess:
        if snippet is None:
            snippet = self._extract_validation_snippet()
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.name", "test"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True)
            (repo / "README.md").write_text("# init\n", encoding="utf-8")
            subprocess.run(["git", "add", "README.md"], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=repo, check=True)
            gh_out = repo / ".github_output"
            gh_out.write_text("", encoding="utf-8")
            env = dict(os.environ, GITHUB_OUTPUT=str(gh_out))
            setup_fn(repo)
            return subprocess.run(
                ["bash", "-c", snippet],
                cwd=repo,
                env=env,
                capture_output=True,
                text=True,
            )

    def test_publish_uses_draft_pr_and_validates_before_commit(self):
        publish_script = self._extract_publish_run_script()
        codex_script = self._extract_step_run_script("Validate and export proposed patch")
        validator = self.VALIDATOR.read_text(encoding="utf-8")
        publish_marker = publish_script.find(
            "validate_owner_worker_staged_changes.sh strict"
        )
        codex_marker = codex_script.find(
            "validate_owner_worker_staged_changes.sh allow-empty"
        )
        self.assertIn("--draft", publish_script)
        self.assertNotEqual(publish_marker, -1)
        self.assertNotEqual(codex_marker, -1)
        self.assertLess(publish_marker, publish_script.find("git commit"))
        self.assertLess(codex_marker, codex_script.find("git diff --cached --binary"))
        self.assertNotIn("grep -q", validator)
        self.assertIn("protected path change blocked", validator)
        self.assertIn("symlink changes are not allowed", validator)
        self.assertIn("non-Markdown change blocked", validator)

    def test_publish_validation_allows_valid_markdown(self):
        def setup(repo: Path):
            target = repo / "docs" / "note.md"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("# Allowed\n", encoding="utf-8")
            subprocess.run(["git", "add", "docs/note.md"], cwd=repo, check=True)

        res = self._run_validation_in_repo(setup)
        self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)

    def test_publish_validation_rejects_non_markdown(self):
        def setup(repo: Path):
            (repo / "evil.py").write_text("print(1)\n", encoding="utf-8")
            subprocess.run(["git", "add", "evil.py"], cwd=repo, check=True)

        res = self._run_validation_in_repo(setup)
        self.assertEqual(res.returncode, 3)
        self.assertIn("non-Markdown change blocked", res.stdout + res.stderr)

    def test_publish_validation_rejects_symlink_creation(self):
        def setup(repo: Path):
            (repo / "link.md").symlink_to("README.md")
            subprocess.run(["git", "add", "link.md"], cwd=repo, check=True)

        res = self._run_validation_in_repo(setup)
        self.assertEqual(res.returncode, 3)
        self.assertIn("symlink changes are not allowed", res.stdout + res.stderr)

    def test_publish_validation_rejects_symlink_typechange(self):
        def setup(repo: Path):
            (repo / "README.md").unlink()
            (repo / "README.md").symlink_to("/etc/hosts")
            subprocess.run(["git", "add", "README.md"], cwd=repo, check=True)

        res = self._run_validation_in_repo(setup)
        self.assertEqual(res.returncode, 3)
        self.assertIn("symlink changes are not allowed", res.stdout + res.stderr)

    def test_publish_validation_rejects_protected_paths(self):
        for rel in (
            ".github/workflows/evil.md",
            "14-ai-development/evil.md",
            "scripts/ai_worker/evil.md",
            "reviews/ai-run-003/evil.md",
        ):
            with self.subTest(path=rel):
                def setup(repo: Path, rel_path=rel):
                    p = repo / rel_path
                    p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_text("# tampered\n", encoding="utf-8")
                    subprocess.run(["git", "add", rel_path], cwd=repo, check=True)

                res = self._run_validation_in_repo(setup)
                self.assertEqual(res.returncode, 3)
                self.assertIn("protected path change blocked", res.stdout + res.stderr)

    def test_publish_validation_rejects_empty_staged_diff(self):
        res = self._run_validation_in_repo(lambda _repo: None)
        self.assertEqual(res.returncode, 3)
        self.assertIn("no staged changes", res.stdout + res.stderr)

    def test_large_staged_diff_over_100kib_with_symlink_fails_closed_without_sigpipe_bypass(self):
        def setup(repo: Path):
            docs_dir = repo / "docs"
            docs_dir.mkdir(parents=True, exist_ok=True)
            # Place symlink lexicographically first so any early-exit grep -q would trigger SIGPIPE on >64 KiB pipe.
            (docs_dir / "0000_symlink.md").symlink_to("../README.md")
            for idx in range(1500):
                (docs_dir / f"file_{idx:04d}_padding_for_raw_diff_size.md").write_text(
                    f"# Doc {idx}\n", encoding="utf-8"
                )
            subprocess.run(["git", "add", "docs"], cwd=repo, check=True)
            raw = subprocess.run(
                ["git", "diff", "--cached", "--raw", "--no-renames"],
                cwd=repo,
                capture_output=True,
                text=True,
                check=True,
            ).stdout
            self.assertGreater(len(raw.encode("utf-8")), 100 * 1024)

        for label, snippet in (
            ("publish", self._extract_validation_snippet()),
            ("codex", self._extract_codex_validation_snippet()),
        ):
            with self.subTest(job=label):
                res = self._run_validation_in_repo(setup, snippet=snippet)
                self.assertEqual(res.returncode, 3, msg=res.stdout + res.stderr)
                self.assertIn("Disallowed staged mode:", res.stderr)
                self.assertIn("symlink changes are not allowed", res.stdout + res.stderr)

    def test_validation_rejects_gitlink_160000_in_both_jobs(self):
        def setup(repo: Path):
            head_sha = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                cwd=repo,
                capture_output=True,
                text=True,
                check=True,
            ).stdout.strip()
            subprocess.run(
                ["git", "update-index", "--add", "--cacheinfo", f"160000,{head_sha},docs/submod.md"],
                cwd=repo,
                check=True,
            )

        for label, snippet in (
            ("publish", self._extract_validation_snippet()),
            ("codex", self._extract_codex_validation_snippet()),
        ):
            with self.subTest(job=label):
                res = self._run_validation_in_repo(setup, snippet=snippet)
                self.assertEqual(res.returncode, 3, msg=res.stdout + res.stderr)
                self.assertIn("Disallowed staged mode:", res.stderr)

    def test_validation_allows_100644_100755_and_000000_deletion_in_both_jobs(self):
        def setup(repo: Path):
            docs_dir = repo / "docs"
            docs_dir.mkdir(parents=True, exist_ok=True)
            (docs_dir / "regular.md").write_text("# Regular\n", encoding="utf-8")
            (docs_dir / "exec.md").write_text("# Exec\n", encoding="utf-8")
            subprocess.run(["git", "add", "docs/regular.md", "docs/exec.md"], cwd=repo, check=True)
            subprocess.run(["git", "update-index", "--chmod=+x", "docs/exec.md"], cwd=repo, check=True)
            subprocess.run(["git", "rm", "-q", "README.md"], cwd=repo, check=True)

        for label, snippet in (
            ("publish", self._extract_validation_snippet()),
            ("codex", self._extract_codex_validation_snippet()),
        ):
            with self.subTest(job=label):
                res = self._run_validation_in_repo(setup, snippet=snippet)
                self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)

    def test_validation_rejects_symlink_deletion_in_both_jobs(self):
        def setup(repo: Path):
            (repo / "existing_link.md").symlink_to("README.md")
            subprocess.run(["git", "add", "existing_link.md"], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "add symlink"], cwd=repo, check=True)
            subprocess.run(["git", "rm", "-q", "existing_link.md"], cwd=repo, check=True)

        for label, snippet in (
            ("publish", self._extract_validation_snippet()),
            ("codex", self._extract_codex_validation_snippet()),
        ):
            with self.subTest(job=label):
                res = self._run_validation_in_repo(setup, snippet=snippet)
                self.assertEqual(res.returncode, 3, msg=res.stdout + res.stderr)
                self.assertIn("Disallowed staged mode:", res.stderr)
                self.assertIn("symlink changes are not allowed", res.stdout + res.stderr)

    def test_validation_rejects_symlink_replaced_by_regular_file_in_both_jobs(self):
        def setup(repo: Path):
            (repo / "existing_link.md").symlink_to("README.md")
            subprocess.run(["git", "add", "existing_link.md"], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "add symlink"], cwd=repo, check=True)
            (repo / "existing_link.md").unlink()
            (repo / "existing_link.md").write_text("# Replaced regular file\n", encoding="utf-8")
            subprocess.run(["git", "add", "existing_link.md"], cwd=repo, check=True)

        for label, snippet in (
            ("publish", self._extract_validation_snippet()),
            ("codex", self._extract_codex_validation_snippet()),
        ):
            with self.subTest(job=label):
                res = self._run_validation_in_repo(setup, snippet=snippet)
                self.assertEqual(res.returncode, 3, msg=res.stdout + res.stderr)
                self.assertIn("Disallowed staged mode:", res.stderr)
                self.assertIn("symlink changes are not allowed", res.stdout + res.stderr)

    def test_validation_rejects_regular_to_symlink_in_both_jobs(self):
        def setup(repo: Path):
            (repo / "README.md").unlink()
            (repo / "README.md").symlink_to("/etc/hosts")
            subprocess.run(["git", "add", "README.md"], cwd=repo, check=True)

        for label, snippet in (
            ("publish", self._extract_validation_snippet()),
            ("codex", self._extract_codex_validation_snippet()),
        ):
            with self.subTest(job=label):
                res = self._run_validation_in_repo(setup, snippet=snippet)
                self.assertEqual(res.returncode, 3, msg=res.stdout + res.stderr)
                self.assertIn("Disallowed staged mode:", res.stderr)
                self.assertIn("symlink changes are not allowed", res.stdout + res.stderr)

    def test_validation_allows_regular_to_regular_modification_in_both_jobs(self):
        def setup(repo: Path):
            (repo / "README.md").write_text("# Updated regular file\n", encoding="utf-8")
            subprocess.run(["git", "add", "README.md"], cwd=repo, check=True)

        for label, snippet in (
            ("publish", self._extract_validation_snippet()),
            ("codex", self._extract_codex_validation_snippet()),
        ):
            with self.subTest(job=label):
                res = self._run_validation_in_repo(setup, snippet=snippet)
                self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)

    def test_large_valid_staged_diff_over_100kib_passes_without_sigpipe_false_positive(self):
        def setup(repo: Path):
            docs_dir = repo / "docs"
            docs_dir.mkdir(parents=True, exist_ok=True)
            for idx in range(1500):
                (docs_dir / f"ok_{idx:04d}_padding_for_raw_diff_size.md").write_text(
                    f"# OK {idx}\n", encoding="utf-8"
                )
            subprocess.run(["git", "add", "docs"], cwd=repo, check=True)
            raw = subprocess.run(
                ["git", "diff", "--cached", "--raw", "--no-renames"],
                cwd=repo,
                capture_output=True,
                text=True,
                check=True,
            ).stdout
            self.assertGreater(len(raw.encode("utf-8")), 100 * 1024)

        for label, snippet in (
            ("publish", self._extract_validation_snippet()),
            ("codex", self._extract_codex_validation_snippet()),
        ):
            with self.subTest(job=label):
                res = self._run_validation_in_repo(setup, snippet=snippet)
                self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)
class PrepareTaskTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = pathlib.Path(self.tmp.name)
        self.issue = {
            "number": 42,
            "title": "Bilingual docs correction",
            "html_url": "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/42",
            "state": "open",
            "labels": [
                {"name": "ai:ready"}, {"name": "owner:a"},
                {"name": "risk:r0"}, {"name": "work:doc"}
            ],
            "body": "## Objective\nClarify docs.\n## Acceptance Criteria\nBilingual.\n## Non-goals\nNo code."
        }

    def invoke(self, issue):
        src = self.root / "issue.json"
        dst = self.root / "out" / "task.json"
        src.write_text(json.dumps(issue), encoding="utf-8")
        # Run as a subprocess to exercise the command-line contract.
        import subprocess, sys
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(src), str(dst)],
            capture_output=True, text=True
        ), dst

    def test_accepts_exactly_one_owner_risk_and_work_class(self):
        result, dst = self.invoke(self.issue)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(dst.read_text(encoding="utf-8"))
        self.assertEqual(data["owner"], "A")
        self.assertEqual(data["risk"], "R0")
        self.assertEqual(data["work_class"], "DOC")

    def test_rejects_unlabeled_issue(self):
        issue = dict(self.issue)
        issue["labels"] = [{"name": "owner:a"}, {"name": "risk:r0"}, {"name": "work:doc"}]
        result, _ = self.invoke(issue)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ai:ready", result.stderr)

    def test_rejects_multiple_owners(self):
        issue = dict(self.issue)
        issue["labels"] = self.issue["labels"] + [{"name": "owner:b"}]
        result, _ = self.invoke(issue)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("exactly one owner", result.stderr)

    def test_rejects_risk_above_pilot_limit(self):
        issue = dict(self.issue)
        issue["labels"] = [x for x in self.issue["labels"] if not x["name"].startswith("risk:")]
        issue["labels"].append({"name": "risk:r2"})
        result, _ = self.invoke(issue)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("risk:R0 or risk:R1", result.stderr)

    def test_rejects_pull_request(self):
        issue = dict(self.issue)
        issue["pull_request"] = {"url": "https://api.github.com/pulls/42"}
        result, _ = self.invoke(issue)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("pull requests", result.stderr)

    def test_rejects_missing_acceptance_headings(self):
        issue = dict(self.issue)
        issue["body"] = "## Objective\nDo work."
        result, _ = self.invoke(issue)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Acceptance Criteria", result.stderr)


class PublishHardeningTests(unittest.TestCase):
    WORKFLOW_PATH = (
        Path(__file__).resolve().parents[2]
        / ".github"
        / "workflows"
        / "ai-owner-worker.yml"
    )

    def _extract_step_run_script(self, step_name: str) -> str:
        text = self.WORKFLOW_PATH.read_text(encoding="utf-8")
        idx = text.find(f"- name: {step_name}")
        self.assertNotEqual(idx, -1, f"step not found: {step_name}")
        run_idx = text.find("        run: |\n", idx)
        self.assertNotEqual(run_idx, -1, "publish run block not found")
        block_lines = []
        for line in text[run_idx + len("        run: |\n") :].splitlines():
            if line.startswith("          "):
                block_lines.append(line[10:])
            elif line.strip() == "":
                block_lines.append("")
            else:
                break
        return "\n".join(block_lines)

    def _extract_publish_run_script(self) -> str:
        return self._extract_step_run_script("Apply patch and publish branch")

    def _extract_validation_snippet(self) -> str:
        script = self._extract_publish_run_script()
        start = script.find("git diff --cached --check")
        end = script.find('branch="ai/owner-')
        self.assertNotEqual(start, -1, "validation start not found in publish step")
        self.assertNotEqual(end, -1, "branch creation marker not found in publish step")
        self.assertLess(start, end, "validation must precede branch/commit/push")
        return "set -euo pipefail\n" + script[start:end]

    def _extract_codex_validation_snippet(self) -> str:
        script = self._extract_step_run_script("Validate and export proposed patch")
        start = script.find("git diff --cached --check")
        end = script.find("git diff --cached --binary > /tmp/ai-owner-worker.patch")
        self.assertNotEqual(start, -1, "validation start not found in codex step")
        self.assertNotEqual(end, -1, "patch export marker not found in codex step")
        self.assertLess(start, end, "validation must precede patch export")
        return "set -euo pipefail\n" + script[start:end]

    def _run_validation_in_repo(self, setup_fn, *, snippet: str | None = None) -> subprocess.CompletedProcess:
        if snippet is None:
            snippet = self._extract_validation_snippet()
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.name", "test"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True)
            (repo / "README.md").write_text("# init\n", encoding="utf-8")
            subprocess.run(["git", "add", "README.md"], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=repo, check=True)
            gh_out = repo / ".github_output"
            gh_out.write_text("", encoding="utf-8")
            env = dict(os.environ, GITHUB_OUTPUT=str(gh_out))
            setup_fn(repo)
            return subprocess.run(
                ["bash", "-c", snippet],
                cwd=repo,
                env=env,
                capture_output=True,
                text=True,
            )

    def test_publish_uses_draft_pr_and_validates_before_commit(self):
        script = self._extract_publish_run_script()
        self.assertIn("--draft", script)
        self.assertLess(script.find("protected path change blocked"), script.find("git commit"))
        self.assertLess(script.find("symlink changes are not allowed"), script.find("git commit"))
        self.assertLess(script.find("non-Markdown change blocked"), script.find("git push"))
        self.assertNotIn("grep -q", self._extract_validation_snippet())
        self.assertNotIn("grep -q", self._extract_codex_validation_snippet())

    def test_publish_validation_allows_valid_markdown(self):
        def setup(repo: Path):
            target = repo / "docs" / "note.md"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("# Allowed\n", encoding="utf-8")
            subprocess.run(["git", "add", "docs/note.md"], cwd=repo, check=True)

        res = self._run_validation_in_repo(setup)
        self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)

    def test_publish_validation_rejects_non_markdown(self):
        def setup(repo: Path):
            (repo / "evil.py").write_text("print(1)\n", encoding="utf-8")
            subprocess.run(["git", "add", "evil.py"], cwd=repo, check=True)

        res = self._run_validation_in_repo(setup)
        self.assertEqual(res.returncode, 3)
        self.assertIn("non-Markdown change blocked", res.stdout + res.stderr)

    def test_publish_validation_rejects_symlink_creation(self):
        def setup(repo: Path):
            (repo / "link.md").symlink_to("README.md")
            subprocess.run(["git", "add", "link.md"], cwd=repo, check=True)

        res = self._run_validation_in_repo(setup)
        self.assertEqual(res.returncode, 3)
        self.assertIn("symlink changes are not allowed", res.stdout + res.stderr)

    def test_publish_validation_rejects_symlink_typechange(self):
        def setup(repo: Path):
            (repo / "README.md").unlink()
            (repo / "README.md").symlink_to("/etc/hosts")
            subprocess.run(["git", "add", "README.md"], cwd=repo, check=True)

        res = self._run_validation_in_repo(setup)
        self.assertEqual(res.returncode, 3)
        self.assertIn("symlink changes are not allowed", res.stdout + res.stderr)

    def test_publish_validation_rejects_protected_paths(self):
        for rel in (
            ".github/workflows/evil.md",
            "14-ai-development/evil.md",
            "scripts/ai_worker/evil.md",
            "reviews/ai-run-003/evil.md",
        ):
            with self.subTest(path=rel):
                def setup(repo: Path, rel_path=rel):
                    p = repo / rel_path
                    p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_text("# tampered\n", encoding="utf-8")
                    subprocess.run(["git", "add", rel_path], cwd=repo, check=True)

                res = self._run_validation_in_repo(setup)
                self.assertEqual(res.returncode, 3)
                self.assertIn("protected path change blocked", res.stdout + res.stderr)

    def test_publish_validation_rejects_empty_staged_diff(self):
        res = self._run_validation_in_repo(lambda _repo: None)
        self.assertEqual(res.returncode, 3)
        self.assertIn("no staged changes", res.stdout + res.stderr)

    def test_large_staged_diff_over_100kib_with_symlink_fails_closed_without_sigpipe_bypass(self):
        def setup(repo: Path):
            docs_dir = repo / "docs"
            docs_dir.mkdir(parents=True, exist_ok=True)
            # Place symlink lexicographically first so any early-exit grep -q would trigger SIGPIPE on >64 KiB pipe.
            (docs_dir / "0000_symlink.md").symlink_to("../README.md")
            for idx in range(1500):
                (docs_dir / f"file_{idx:04d}_padding_for_raw_diff_size.md").write_text(
                    f"# Doc {idx}\n", encoding="utf-8"
                )
            subprocess.run(["git", "add", "docs"], cwd=repo, check=True)
            raw = subprocess.run(
                ["git", "diff", "--cached", "--raw", "--no-renames"],
                cwd=repo,
                capture_output=True,
                text=True,
                check=True,
            ).stdout
            self.assertGreater(len(raw.encode("utf-8")), 100 * 1024)

        for label, snippet in (
            ("publish", self._extract_validation_snippet()),
            ("codex", self._extract_codex_validation_snippet()),
        ):
            with self.subTest(job=label):
                res = self._run_validation_in_repo(setup, snippet=snippet)
                self.assertEqual(res.returncode, 3, msg=res.stdout + res.stderr)
                self.assertIn("Disallowed staged mode:", res.stderr)
                self.assertIn("symlink changes are not allowed", res.stdout + res.stderr)

    def test_validation_rejects_gitlink_160000_in_both_jobs(self):
        def setup(repo: Path):
            head_sha = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                cwd=repo,
                capture_output=True,
                text=True,
                check=True,
            ).stdout.strip()
            subprocess.run(
                ["git", "update-index", "--add", "--cacheinfo", f"160000,{head_sha},docs/submod.md"],
                cwd=repo,
                check=True,
            )

        for label, snippet in (
            ("publish", self._extract_validation_snippet()),
            ("codex", self._extract_codex_validation_snippet()),
        ):
            with self.subTest(job=label):
                res = self._run_validation_in_repo(setup, snippet=snippet)
                self.assertEqual(res.returncode, 3, msg=res.stdout + res.stderr)
                self.assertIn("Disallowed staged mode:", res.stderr)

    def test_validation_allows_100644_100755_and_000000_deletion_in_both_jobs(self):
        def setup(repo: Path):
            docs_dir = repo / "docs"
            docs_dir.mkdir(parents=True, exist_ok=True)
            (docs_dir / "regular.md").write_text("# Regular\n", encoding="utf-8")
            (docs_dir / "exec.md").write_text("# Exec\n", encoding="utf-8")
            subprocess.run(["git", "add", "docs/regular.md", "docs/exec.md"], cwd=repo, check=True)
            subprocess.run(["git", "update-index", "--chmod=+x", "docs/exec.md"], cwd=repo, check=True)
            subprocess.run(["git", "rm", "-q", "README.md"], cwd=repo, check=True)

        for label, snippet in (
            ("publish", self._extract_validation_snippet()),
            ("codex", self._extract_codex_validation_snippet()),
        ):
            with self.subTest(job=label):
                res = self._run_validation_in_repo(setup, snippet=snippet)
                self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)

    def test_validation_rejects_symlink_deletion_in_both_jobs(self):
        def setup(repo: Path):
            (repo / "existing_link.md").symlink_to("README.md")
            subprocess.run(["git", "add", "existing_link.md"], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "add symlink"], cwd=repo, check=True)
            subprocess.run(["git", "rm", "-q", "existing_link.md"], cwd=repo, check=True)

        for label, snippet in (
            ("publish", self._extract_validation_snippet()),
            ("codex", self._extract_codex_validation_snippet()),
        ):
            with self.subTest(job=label):
                res = self._run_validation_in_repo(setup, snippet=snippet)
                self.assertEqual(res.returncode, 3, msg=res.stdout + res.stderr)
                self.assertIn("Disallowed staged mode:", res.stderr)
                self.assertIn("symlink changes are not allowed", res.stdout + res.stderr)

    def test_validation_rejects_symlink_replaced_by_regular_file_in_both_jobs(self):
        def setup(repo: Path):
            (repo / "existing_link.md").symlink_to("README.md")
            subprocess.run(["git", "add", "existing_link.md"], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "add symlink"], cwd=repo, check=True)
            (repo / "existing_link.md").unlink()
            (repo / "existing_link.md").write_text("# Replaced regular file\n", encoding="utf-8")
            subprocess.run(["git", "add", "existing_link.md"], cwd=repo, check=True)

        for label, snippet in (
            ("publish", self._extract_validation_snippet()),
            ("codex", self._extract_codex_validation_snippet()),
        ):
            with self.subTest(job=label):
                res = self._run_validation_in_repo(setup, snippet=snippet)
                self.assertEqual(res.returncode, 3, msg=res.stdout + res.stderr)
                self.assertIn("Disallowed staged mode:", res.stderr)
                self.assertIn("symlink changes are not allowed", res.stdout + res.stderr)

    def test_validation_rejects_regular_to_symlink_in_both_jobs(self):
        def setup(repo: Path):
            (repo / "README.md").unlink()
            (repo / "README.md").symlink_to("/etc/hosts")
            subprocess.run(["git", "add", "README.md"], cwd=repo, check=True)

        for label, snippet in (
            ("publish", self._extract_validation_snippet()),
            ("codex", self._extract_codex_validation_snippet()),
        ):
            with self.subTest(job=label):
                res = self._run_validation_in_repo(setup, snippet=snippet)
                self.assertEqual(res.returncode, 3, msg=res.stdout + res.stderr)
                self.assertIn("Disallowed staged mode:", res.stderr)
                self.assertIn("symlink changes are not allowed", res.stdout + res.stderr)

    def test_validation_allows_regular_to_regular_modification_in_both_jobs(self):
        def setup(repo: Path):
            (repo / "README.md").write_text("# Updated regular file\n", encoding="utf-8")
            subprocess.run(["git", "add", "README.md"], cwd=repo, check=True)

        for label, snippet in (
            ("publish", self._extract_validation_snippet()),
            ("codex", self._extract_codex_validation_snippet()),
        ):
            with self.subTest(job=label):
                res = self._run_validation_in_repo(setup, snippet=snippet)
                self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)

    def test_large_valid_staged_diff_over_100kib_passes_without_sigpipe_false_positive(self):
        def setup(repo: Path):
            docs_dir = repo / "docs"
            docs_dir.mkdir(parents=True, exist_ok=True)
            for idx in range(1500):
                (docs_dir / f"ok_{idx:04d}_padding_for_raw_diff_size.md").write_text(
                    f"# OK {idx}\n", encoding="utf-8"
                )
            subprocess.run(["git", "add", "docs"], cwd=repo, check=True)
            raw = subprocess.run(
                ["git", "diff", "--cached", "--raw", "--no-renames"],
                cwd=repo,
                capture_output=True,
                text=True,
                check=True,
            ).stdout
            self.assertGreater(len(raw.encode("utf-8")), 100 * 1024)

        for label, snippet in (
            ("publish", self._extract_validation_snippet()),
            ("codex", self._extract_codex_validation_snippet()),
        ):
            with self.subTest(job=label):
                res = self._run_validation_in_repo(setup, snippet=snippet)
                self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)


if __name__ == "__main__":
    unittest.main()
