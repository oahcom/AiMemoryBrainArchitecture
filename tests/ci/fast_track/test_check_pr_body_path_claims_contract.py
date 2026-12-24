"""Contract and boundary tests for scripts/ci/check_pr_body_path_claims.py (stdlib-only)."""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT_PATH = REPO_ROOT / "scripts" / "ci" / "check_pr_body_path_claims.py"


def _load_module():
    spec = importlib.util.spec_from_file_location(
        "check_pr_body_path_claims_contract_target",
        SCRIPT_PATH,
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module spec from {SCRIPT_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


MOD = _load_module()


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=repo,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=30,
        check=True,
    )
    return proc.stdout


def _create_fixture_repo(root: Path) -> tuple[str, str]:
    """Create a real Git repo with fixture files and return (head_sha, blob_sha)."""
    _git(root, "init", "-q")
    (root / "docs" / "sub").mkdir(parents=True)
    (root / "scripts" / "ci").mkdir(parents=True)
    (root / ".github" / "workflows").mkdir(parents=True)
    (root / "00-governance").mkdir(parents=True)

    (root / "docs" / "guide.md").write_text(
        "# 1 Overview\n"
        "  indented line   \n"
        "NFKC target: ﬁle ²  \n"
        "   ## 1.2. Architecture\n"
        "###### 1.2.3 Deep Heading\n"
        "####### 1.2.4 Too Many Hashes\n"
        "## 1.20 Prefix Trap\n"
        "## A Appendix\n",
        encoding="utf-8",
    )
    (root / "docs" / "empty.md").write_text("", encoding="utf-8")
    (root / "docs" / "{token}.md").write_text("# 1 Literal Braces\n", encoding="utf-8")
    (root / "docs" / "invalid_utf8.txt").write_bytes(b"\xff\xfe\x00not-utf8\n")
    (root / "scripts" / "ci" / "sample.py").write_text("print('ok')\n", encoding="utf-8")
    (root / ".github" / "workflows" / "ci.yml").write_text("name: ci\n", encoding="utf-8")
    (root / "00-governance" / "policy.yaml").write_text("version: 2\n", encoding="utf-8")

    _git(root, "-c", "user.email=test@example.com", "-c", "user.name=Test", "add", ".")
    _git(
        root,
        "-c",
        "user.email=test@example.com",
        "-c",
        "user.name=Test",
        "commit",
        "-q",
        "-m",
        "fixture",
    )
    head_sha = _git(root, "rev-parse", "HEAD").strip()
    blob_sha = _git(root, "rev-parse", "HEAD:docs/guide.md").strip()
    return head_sha, blob_sha


class TestNormalizationAndFenceStripping(unittest.TestCase):
    def test_normalize_line_applies_nfkc_and_rstrip_preserving_indentation(self) -> None:
        self.assertEqual(
            MOD.normalize_line("  ﬁle\u00a0ＡＢ² \t\r"),
            "  file AB2",
        )
        self.assertEqual(MOD.normalize_line("   "), "")
        self.assertNotEqual(
            MOD.normalize_line("  indented"),
            MOD.normalize_line("indented"),
        )

    def test_strip_fenced_blocks_respects_delimiters_indentation_and_eof(self) -> None:
        body = (
            "before docs/a.md\n"
            "  ```markdown\n"
            "  docs/in_backtick.md\n"
            "  ~~~\n"
            "  docs/still_in_backtick.md\n"
            "  ```\n"
            "between docs/b.md\n"
            "~~~yaml\n"
            "docs/in_tilde.md\n"
            "```\n"
            "docs/still_in_tilde.md\n"
            "~~~\n"
            "after docs/c.md\n"
            "```text\n"
            "docs/unterminated.md\n"
        )
        self.assertEqual(
            MOD.strip_fenced_blocks(body),
            ["before docs/a.md", "between docs/b.md", "after docs/c.md"],
        )


class TestClaimExtractionAndSyntaxContracts(unittest.TestCase):
    def test_top_level_tree_extension_and_lookbehind_boundaries(self) -> None:
        body = (
            "Valid: .github/workflows/ci.yml, 00-governance/policy.yaml, "
            "crates/core/lib.rs, docs/app.ts, docs/config.toml, "
            "scripts/run.sh, tests/t.py.\n"
            "Ignored roots: src/main.rs, foo/bar.py.\n"
            "Ignored ext: docs/diagram.png, scripts/ci/bin.exe.\n"
            "Ignored prefixed/URL: https://example.com/docs/guide.md, "
            "other/docs/guide.md, my-docs/guide.md, x_docs/guide.md.\n"
        )
        claims, violations = MOD.extract_claims_and_syntax_violations(body)
        self.assertEqual(violations, [])
        self.assertEqual(
            [c.path for c in claims],
            [
                ".github/workflows/ci.yml",
                "00-governance/policy.yaml",
                "crates/core/lib.rs",
                "docs/app.ts",
                "docs/config.toml",
                "scripts/run.sh",
                "tests/t.py",
            ],
        )

    def test_line_range_quotes_separators_and_section_precedence(self) -> None:
        body = (
            "`docs/guide.md:2` - `  indented line`\n"
            "`docs/guide.md:2-4` — `  indented line`\n"
            "`docs/guide.md:3`: `NFKC target: file 2`\n"
            "`docs/guide.md:3` – `NFKC target: file 2`\n"
            "`docs/guide.md:3` prose between `not a quote`\n"
            "`docs/guide.md:3` §1.2\n"
            "`docs/guide.md` §1.2.3\n"
            "`docs/guide.md` §A\n"
            "`docs/guide.md` §AB\n"
            "`docs/guide.md` §1a\n"
            "`docs/guide.md` §1_2\n"
            "`docs/guide.md:3`<BR />`not a quote after br`\n"
            "`docs/guide.md`<br>§A\n"
        )
        claims = MOD.extract_claims(body)
        self.assertEqual(len(claims), 13)

        self.assertEqual(claims[0], MOD.Claim("docs/guide.md", 2, None, "  indented line", None))
        self.assertEqual(claims[1], MOD.Claim("docs/guide.md", 2, 4, "  indented line", None))
        self.assertEqual(claims[2], MOD.Claim("docs/guide.md", 3, None, "NFKC target: file 2", None))
        self.assertEqual(claims[3], MOD.Claim("docs/guide.md", 3, None, "NFKC target: file 2", None))
        self.assertEqual(claims[4], MOD.Claim("docs/guide.md", 3, None, None, None))
        # path:line takes precedence over §section
        self.assertEqual(claims[5], MOD.Claim("docs/guide.md", 3, None, None, None))
        self.assertEqual(claims[6], MOD.Claim("docs/guide.md", None, None, None, "1.2.3"))
        self.assertEqual(claims[7], MOD.Claim("docs/guide.md", None, None, None, "A"))
        # Invalid section suffixes rejected by negative lookahead
        self.assertIsNone(claims[8].section)
        self.assertIsNone(claims[9].section)
        self.assertIsNone(claims[10].section)
        # <br> splits prevent quote or section bleed across cells
        self.assertIsNone(claims[11].quote)
        self.assertIsNone(claims[12].section)

    def test_brace_expressions_trimming_and_deduplication(self) -> None:
        self.assertEqual(MOD._trim_outer_punctuation("docs/{a,b}.md.,"), "docs/{a,b}.md")
        self.assertEqual(MOD._trim_outer_punctuation("docs/{a.md."), "docs/{a.md.")
        self.assertFalse(MOD._is_unsupported_brace_expression("docs/{token}.md"))
        self.assertFalse(MOD._is_unsupported_brace_expression("{docs/guide.md}"))
        for bad in (
            "docs/{a.md,b.md}",
            "{docs/a.md,docs/b.md}",
            "docs/item-{1..5}.md",
            "docs/item-{a..z}.md",
            "docs/item-{01..10..2}.md",
            "docs/item-{-2..2..1}.md",
            "docs/{}.md",
            "docs/{a,{b,c}}.md",
            "docs/{open.md",
            "docs/close}.md",
        ):
            with self.subTest(expr=bad):
                self.assertTrue(MOD._is_unsupported_brace_expression(bad))

        body = (
            "Bad dup: docs/{a.md,b.md}. and docs/{a.md,b.md},\n"
            "Good literal: `docs/{token}.md` and `{docs/guide.md}`.\n"
        )
        claims, violations = MOD.extract_claims_and_syntax_violations(body)
        self.assertEqual([c.path for c in claims], ["docs/{token}.md", "docs/guide.md"])
        self.assertEqual(len(violations), 1)
        self.assertEqual(violations[0].code, "CLAIM_BRACE_EXPANSION_UNSUPPORTED")
        self.assertEqual(violations[0].path, "docs/{a.md,b.md}")


class TestGitTreeAndCheckClaimsContracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if shutil.which("git") is None:
            raise unittest.SkipTest("git is not available on PATH")
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.tmp.name)
        cls.head_sha, cls.blob_sha = _create_fixture_repo(cls.root)
        cls.addClassCleanup(cls.tmp.cleanup)

    def test_validate_head_and_read_claimed_file_fail_closed(self) -> None:
        MOD.validate_head(self.root, self.head_sha)
        with self.assertRaisesRegex(MOD.InputError, "not an available commit"):
            MOD.validate_head(self.root, "0" * 40)
        with self.assertRaisesRegex(MOD.InputError, "not an available commit"):
            MOD.validate_head(self.root, self.blob_sha)

        lines = MOD.read_claimed_file(self.root, self.head_sha, "docs/guide.md")
        self.assertIsNotNone(lines)
        self.assertEqual(len(lines or []), 8)
        self.assertIsNone(MOD.read_claimed_file(self.root, self.head_sha, "docs/absent.md"))
        with self.assertRaisesRegex(MOD.InputError, "not valid UTF-8"):
            MOD.read_claimed_file(self.root, self.head_sha, "docs/invalid_utf8.txt")

    def test_evaluates_head_tree_not_dirty_working_tree(self) -> None:
        uncommitted = self.root / "docs" / "uncommitted.md"
        uncommitted.write_text("# uncommitted\n", encoding="utf-8")
        guide = self.root / "docs" / "guide.md"
        original_guide = guide.read_text(encoding="utf-8")
        try:
            guide.unlink()
            claims = [
                MOD.Claim("docs/uncommitted.md", None, None, None, None),
                MOD.Claim("docs/guide.md", 1, None, "# 1 Overview", None),
            ]
            verified, violations = MOD.check_claims(self.root, self.head_sha, claims)
            self.assertEqual(verified, 1)
            self.assertEqual(len(violations), 1)
            self.assertEqual(violations[0].code, "CLAIM_PATH_MISSING")
            self.assertEqual(violations[0].path, "docs/uncommitted.md")
        finally:
            if uncommitted.exists():
                uncommitted.unlink()
            guide.write_text(original_guide, encoding="utf-8")

    def test_section_line_range_quote_and_dedup_sort_contracts(self) -> None:
        claims = [
            # Valid section claims (# .. ###### with leading spaces and exact boundary)
            MOD.Claim("docs/guide.md", None, None, None, "1"),
            MOD.Claim("docs/guide.md", None, None, None, "1.2"),
            MOD.Claim("docs/guide.md", None, None, None, "1.2.3"),
            MOD.Claim("docs/guide.md", None, None, None, "A"),
            # Invalid section claims: 7 hashes, prefix-only 1.20 != 1.200
            MOD.Claim("docs/guide.md", None, None, None, "1.2.4"),
            MOD.Claim("docs/guide.md", None, None, None, "1.200"),
            # Valid quotes with NFKC + trailing whitespace normalization
            MOD.Claim("docs/guide.md", 2, None, "  indented line", None),
            MOD.Claim("docs/guide.md", 3, None, "NFKC target: file 2   ", None),
            # Leading whitespace mismatch fails
            MOD.Claim("docs/guide.md", 2, None, "indented line", None),
            # Duplicate violation should deduplicate
            MOD.Claim("docs/guide.md", 2, None, "indented line", None),
            # Out of range: line 0, > len, and line 1 on empty file
            MOD.Claim("docs/guide.md", 0, None, None, None),
            MOD.Claim("docs/guide.md", 9, None, None, None),
            MOD.Claim("docs/empty.md", 1, None, None, None),
            # Missing path with line preserves line in violation
            MOD.Claim("docs/missing.md", 7, None, None, None),
        ]
        verified, violations = MOD.check_claims(self.root, self.head_sha, claims)
        self.assertEqual(verified, 6)
        keys = [(v.code, v.path, v.line, v.claimed) for v in violations]
        self.assertEqual(
            keys,
            [
                ("CLAIM_LINE_OUT_OF_RANGE", "docs/empty.md", 1, None),
                ("CLAIM_LINE_OUT_OF_RANGE", "docs/guide.md", 0, None),
                ("CLAIM_LINE_OUT_OF_RANGE", "docs/guide.md", 9, None),
                ("CLAIM_PATH_MISSING", "docs/missing.md", 7, None),
                ("CLAIM_QUOTE_MISMATCH", "docs/guide.md", 2, "indented line"),
                ("CLAIM_SECTION_MISSING", "docs/guide.md", 0, None),
            ],
        )
        # Note: both 1.2.4 and 1.200 share violation_key (CLAIM_SECTION_MISSING, docs/guide.md, 0, "")
        self.assertEqual(len(violations), 6)


class TestCliSubprocessContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if shutil.which("git") is None:
            raise unittest.SkipTest("git is not available on PATH")
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.tmp.name)
        cls.head_sha, cls.blob_sha = _create_fixture_repo(cls.root)
        cls.addClassCleanup(cls.tmp.cleanup)

    def _run_cli(
        self,
        args: list[str],
        *,
        env_overrides: dict[str, str | None] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        env = {k: v for k, v in os.environ.items() if k not in ("HEAD_SHA", "PR_BODY")}
        if env_overrides:
            for key, value in env_overrides.items():
                if value is None:
                    env.pop(key, None)
                else:
                    env[key] = value
        return subprocess.run(
            [sys.executable, "-S", str(SCRIPT_PATH), *args],
            cwd=self.root,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=30,
            check=False,
        )

    def test_cli_exit_0_for_valid_mixed_claims_and_no_claims_body(self) -> None:
        body = (
            "Verified `scripts/ci/sample.py`, `docs/{token}.md`, `{docs/guide.md}`.\n"
            "Line: `docs/guide.md:3` — `NFKC target: file 2`.\n"
            "Range: `docs/guide.md:2-3`.\n"
            "Section: `docs/guide.md` §1.2 and `.github/workflows/ci.yml`.\n"
            "```bash\n"
            "docs/not_checked_in_fence.md\n"
            "docs/{a,b}.md\n"
            "```\n"
        )
        proc = self._run_cli(["--root", str(self.root), "--head", self.head_sha, "--body", body])
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        self.assertEqual(proc.stderr, "")
        self.assertIn(
            "PR body path claims: 7/7 claims verified (4 bare path, 2 path:line, 1 section), 0 violations",
            proc.stdout,
        )

        no_claims = self._run_cli(
            ["--root", str(self.root), "--head", self.head_sha, "--body", "No repository paths here."]
        )
        self.assertEqual(no_claims.returncode, 0, no_claims.stderr)
        self.assertIn(
            "PR body path claims: 0/0 claims verified (0 bare path, 0 path:line, 0 section), 0 violations",
            no_claims.stdout,
        )

    def test_cli_env_body_file_and_cli_override_precedence(self) -> None:
        env_proc = self._run_cli(
            ["--root", str(self.root)],
            env_overrides={"HEAD_SHA": self.head_sha, "PR_BODY": "See 00-governance/policy.yaml."},
        )
        self.assertEqual(env_proc.returncode, 0, env_proc.stderr + env_proc.stdout)
        self.assertIn("1/1 claims verified", env_proc.stdout)

        body_file = self.root / "pr_body.txt"
        body_file.write_text("See `docs/guide.md` §A.\n", encoding="utf-8")
        try:
            file_proc = self._run_cli(
                ["--root", str(self.root), "--head", self.head_sha, "--body-file", str(body_file)],
                env_overrides={"HEAD_SHA": "invalid", "PR_BODY": ""},
            )
            self.assertEqual(file_proc.returncode, 0, file_proc.stderr + file_proc.stdout)
            self.assertIn("1/1 claims verified (0 bare path, 0 path:line, 1 section)", file_proc.stdout)
        finally:
            if body_file.exists():
                body_file.unlink()

        override_proc = self._run_cli(
            ["--root", str(self.root), "--head", self.head_sha, "--body", "See scripts/ci/sample.py"],
            env_overrides={"HEAD_SHA": "not-a-sha", "PR_BODY": "docs/missing.md"},
        )
        self.assertEqual(override_proc.returncode, 0, override_proc.stderr + override_proc.stdout)
        self.assertIn("1/1 claims verified", override_proc.stdout)

    def test_cli_exit_1_for_empty_body_and_combined_sorted_violations(self) -> None:
        ws_proc = self._run_cli(
            ["--root", str(self.root), "--head", self.head_sha, "--body", "   \n\t  "]
        )
        self.assertEqual(ws_proc.returncode, 1)
        self.assertIn("PR_BODY_EMPTY", ws_proc.stdout)
        self.assertIn("0/0 claims verified (0 bare path, 0 path:line, 0 section), 1 violations", ws_proc.stdout)

        body = (
            "Bad brace: `docs/{a.md,b.md}`.\n"
            "Good: `scripts/ci/sample.py`.\n"
            "Missing: `docs/missing.md`.\n"
            "Range: `docs/guide.md:99`.\n"
            "Quote: `docs/guide.md:1` `# 1 Wrong`.\n"
            "Section: `docs/guide.md` §9.9.\n"
        )
        proc = self._run_cli(["--root", str(self.root), "--head", self.head_sha, "--body", body])
        self.assertEqual(proc.returncode, 1, proc.stderr)
        lines = proc.stdout.splitlines()
        self.assertEqual(lines[0].split()[0], "CLAIM_BRACE_EXPANSION_UNSUPPORTED")
        self.assertEqual(lines[1], "CLAIM_LINE_OUT_OF_RANGE docs/guide.md:99 (file has 8 lines)")
        self.assertEqual(lines[2], "CLAIM_PATH_MISSING docs/missing.md")
        self.assertEqual(lines[3], "CLAIM_QUOTE_MISMATCH docs/guide.md:1")
        self.assertEqual(lines[4], "  claimed: # 1 Wrong")
        self.assertEqual(lines[5], "  actual:  # 1 Overview")
        self.assertEqual(lines[6], "CLAIM_SECTION_MISSING docs/guide.md §9.9")
        self.assertEqual(
            lines[7],
            "PR body path claims: 1/5 claims verified (2 bare path, 2 path:line, 1 section), 5 violations",
        )

    def test_cli_exit_2_fail_closed_for_invalid_inputs_and_git_errors(self) -> None:
        # Missing/invalid HEAD_SHA values
        for bad_sha in ("", "a" * 39, "z" * 40, "a" * 65):
            with self.subTest(bad_sha=bad_sha):
                proc = self._run_cli(["--root", str(self.root), "--head", bad_sha, "--body", "ok"])
                self.assertEqual(proc.returncode, 2)
                self.assertIn("HEAD_SHA is absent or invalid", proc.stderr)

        # Valid 64-char SHA-256 hex format passes regex and fails closed in validate_head
        sha256_missing = self._run_cli(
            ["--root", str(self.root), "--head", "a" * 64, "--body", "ok"]
        )
        self.assertEqual(sha256_missing.returncode, 2)
        self.assertIn("HEAD_SHA is not an available commit", sha256_missing.stderr)

        # Blob SHA instead of commit SHA
        blob_proc = self._run_cli(
            ["--root", str(self.root), "--head", self.blob_sha, "--body", "ok"]
        )
        self.assertEqual(blob_proc.returncode, 2)
        self.assertIn("HEAD_SHA is not an available commit", blob_proc.stderr)

        # PR_BODY unset when neither --body nor --body-file given
        unset_body = self._run_cli(["--root", str(self.root), "--head", self.head_sha])
        self.assertEqual(unset_body.returncode, 2)
        self.assertIn("PR_BODY is unset", unset_body.stderr)

        # Mutually exclusive --body and --body-file
        mutex_proc = self._run_cli(
            ["--root", str(self.root), "--head", self.head_sha, "--body", "x", "--body-file", "y"]
        )
        self.assertEqual(mutex_proc.returncode, 2)

        # Missing --body-file and non-UTF-8 --body-file
        missing_file = self._run_cli(
            ["--root", str(self.root), "--head", self.head_sha, "--body-file", str(self.root / "nope.txt")]
        )
        self.assertEqual(missing_file.returncode, 2)
        self.assertIn("cannot read body file", missing_file.stderr)

        bad_body_file = self.root / "bad_body.bin"
        bad_body_file.write_bytes(b"\xff\xfe\x00")
        try:
            bad_utf8_body = self._run_cli(
                ["--root", str(self.root), "--head", self.head_sha, "--body-file", str(bad_body_file)]
            )
            self.assertEqual(bad_utf8_body.returncode, 2)
            self.assertIn("cannot read body file", bad_utf8_body.stderr)
        finally:
            if bad_body_file.exists():
                bad_body_file.unlink()

        # Non-directory --root
        bad_root = self._run_cli(
            ["--root", str(self.root / "docs" / "guide.md"), "--head", self.head_sha, "--body", "ok"]
        )
        self.assertEqual(bad_root.returncode, 2)
        self.assertIn("repository root is not a directory", bad_root.stderr)

        # Claimed non-UTF-8 file in commit fails closed with exit 2
        bad_blob = self._run_cli(
            ["--root", str(self.root), "--head", self.head_sha, "--body", "See docs/invalid_utf8.txt."]
        )
        self.assertEqual(bad_blob.returncode, 2)
        self.assertIn("file is not valid UTF-8", bad_blob.stderr)


if __name__ == "__main__":
    unittest.main()
