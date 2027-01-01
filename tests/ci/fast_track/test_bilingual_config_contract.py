"""Contract unit tests for scripts/bilingual_config.py."""
from __future__ import annotations

from contextlib import contextmanager, redirect_stderr
import importlib.util
import io
import pathlib
import re
import shutil
import sys
import tempfile
import types
import unittest
from typing import Iterator

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import bilingual_config as cfg  # noqa: E402


HEX40_RE = re.compile(r"^[0-9a-f]{40}$")


def _write_file(root: pathlib.Path, rel_path: str, content: str = "x\n") -> pathlib.Path:
    target = root / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return target


@contextmanager
def _with_facade(**attrs: object) -> Iterator[None]:
    token = cfg._ACTIVE_FACADE.set(types.SimpleNamespace(**attrs))
    try:
        yield
    finally:
        cfg._ACTIVE_FACADE.reset(token)


class BilingualConfigConstantsAndFacadeTests(unittest.TestCase):
    def _load_isolated_config(
        self,
        tmp_root: pathlib.Path,
        *,
        include_staged: bool,
        omit_required: str | None = None,
    ) -> types.ModuleType:
        script_dst = tmp_root / "scripts" / "bilingual_config.py"
        script_dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPO_ROOT / "scripts" / "bilingual_config.py", script_dst)
        for root_name in cfg._REQUIRED_NORMATIVE_ROOTS:
            if root_name != omit_required:
                (tmp_root / root_name).mkdir(parents=True, exist_ok=True)
        if include_staged:
            for root_name in cfg._STAGED_NORMATIVE_ROOTS:
                (tmp_root / root_name).mkdir(parents=True, exist_ok=True)
        for rel_path in cfg.EMBEDDED_BILINGUAL_SOURCES:
            _write_file(tmp_root, rel_path, "# stub\n")
        spec = importlib.util.spec_from_file_location("_isolated_bilingual_config", script_dst)
        assert spec is not None and spec.loader is not None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def test_staged_normative_roots_present_absent_and_required_fail_closed(self) -> None:
        self.assertEqual(len(cfg._REQUIRED_NORMATIVE_ROOTS), 13)
        self.assertEqual(cfg._STAGED_NORMATIVE_ROOTS, ("12-testing-and-acceptance",))

        with tempfile.TemporaryDirectory() as tmp:
            mod = self._load_isolated_config(pathlib.Path(tmp), include_staged=True)
            self.assertEqual(len(mod.NORMATIVE_ROOTS), 14)
            self.assertIn("12-testing-and-acceptance", mod.NORMATIVE_ROOTS)
            self.assertEqual(mod._missing_roots, [])

        with tempfile.TemporaryDirectory() as tmp:
            mod = self._load_isolated_config(pathlib.Path(tmp), include_staged=False)
            self.assertEqual(len(mod.NORMATIVE_ROOTS), 13)
            self.assertNotIn("12-testing-and-acceptance", mod.NORMATIVE_ROOTS)
            self.assertEqual(mod.NORMATIVE_ROOTS, set(mod._REQUIRED_NORMATIVE_ROOTS))
            self.assertEqual(mod._missing_roots, [])

        with tempfile.TemporaryDirectory() as tmp:
            stderr_buf = io.StringIO()
            with redirect_stderr(stderr_buf), self.assertRaises(SystemExit) as ctx:
                self._load_isolated_config(
                    pathlib.Path(tmp),
                    include_staged=False,
                    omit_required="03-memory-brain",
                )
            self.assertEqual(ctx.exception.code, 2)
            self.assertIn(
                "NORMATIVE_ROOTS references non-existent directories: 03-memory-brain",
                stderr_buf.getvalue(),
            )

    def test_normative_roots_and_baseline_paths_match_repo_layout(self) -> None:
        self.assertEqual(len(cfg.NORMATIVE_ROOTS), 14)
        self.assertEqual(cfg._missing_roots, [])
        for root_name in cfg.NORMATIVE_ROOTS:
            with self.subTest(root_name=root_name):
                self.assertTrue((cfg.ROOT / root_name).is_dir())

        self.assertEqual(cfg.ROOT, REPO_ROOT)
        self.assertEqual(cfg.BASELINE_PATH, REPO_ROOT / "scripts" / "bilingual-baseline.txt")
        self.assertEqual(
            cfg.CI_BASELINE_PATH,
            REPO_ROOT / "scripts" / "ci" / "baselines" / "bilingual-docs.txt",
        )
        self.assertEqual(
            cfg.PAIR_EXEMPT_PREFIXES,
            (
                "14-ai-development/work-items/",
                "14-ai-development/prompts/",
                "14-ai-development/adr/",
            ),
        )
        self.assertEqual(cfg.PAIR_ENFORCED_SUFFIXES, {".md"})
        self.assertEqual(cfg.EXEMPT_SUFFIXES, {".png", ".jpg", ".jpeg", ".svg", ".drawio"})
        self.assertIsInstance(cfg.PARTIAL_SIDE_BY_SIDE_PAIRS, set)

    def test_embedded_sources_and_legacy_registrations_satisfy_invariants(self) -> None:
        self.assertGreater(len(cfg.EMBEDDED_BILINGUAL_SOURCES), 0)
        for rel_path, reason in cfg.EMBEDDED_BILINGUAL_SOURCES.items():
            with self.subTest(rel_path=rel_path):
                self.assertTrue((cfg.ROOT / rel_path).is_file())
                self.assertGreater(len(reason.strip()), 10)

        self.assertEqual(len(cfg.SELF_REGISTERED_AT_CREATION), 3)
        for rel_path, sha in cfg.SELF_REGISTERED_AT_CREATION.items():
            with self.subTest(rel_path=rel_path):
                self.assertIn(rel_path, cfg.EMBEDDED_BILINGUAL_SOURCES)
                self.assertRegex(sha, HEX40_RE)

        for rel_path, reasons in cfg.OUTSIDE_ROOT_EXCLUSIONS.items():
            with self.subTest(rel_path=rel_path):
                self.assertEqual(len(reasons), 2)
                self.assertTrue(all(isinstance(r, str) and r.strip() for r in reasons))

    def test_facade_lookup_uses_active_facade_and_falls_back_to_default(self) -> None:
        self.assertIsNone(cfg._ACTIVE_FACADE.get())
        self.assertEqual(cfg._g("ROOT", "fallback-root"), "fallback-root")

        with _with_facade(ROOT="override-root"):
            self.assertEqual(cfg._g("ROOT", "fallback-root"), "override-root")
            self.assertEqual(cfg._g("MISSING_ATTR", "fallback-val"), "fallback-val")

        self.assertIsNone(cfg._ACTIVE_FACADE.get())
        self.assertEqual(cfg._g("ROOT", "fallback-root"), "fallback-root")


class HasRegisteredOutsideRootExclusionTests(unittest.TestCase):
    def test_live_repo_registered_path_allowed_but_sibling_rejected(self) -> None:
        self.assertTrue(cfg._has_registered_outside_root_exclusion(".ai/BASELINE_PROMPT.md"))
        self.assertFalse(cfg._has_registered_outside_root_exclusion(".ai/OTHER.md"))

    def test_accepts_unquoted_double_quoted_and_single_quoted_registry_keys(self) -> None:
        cases = (
            ("unquoted", "  .ai:\n    kind: not-documentation\n"),
            ("double_quoted", '  ".ai":\n    kind: not-documentation   \n'),
            ("single_quoted", "  '.ai':\n    kind: not-documentation\t\n"),
        )
        for label, entry in cases:
            with self.subTest(label=label), tempfile.TemporaryDirectory() as tmp:
                tmp_root = pathlib.Path(tmp)
                _write_file(
                    tmp_root,
                    "00-governance/document-scope-registry.yaml",
                    "governed:\n  - 00-governance\n\nexcluded:\n" + entry,
                )
                exclusions = {".ai/BASELINE_PROMPT.md": ("English reason", "Chinese reason")}
                with _with_facade(ROOT=tmp_root, OUTSIDE_ROOT_EXCLUSIONS=exclusions):
                    self.assertTrue(
                        cfg._has_registered_outside_root_exclusion(".ai/BASELINE_PROMPT.md")
                    )

    def test_rejects_unregistered_blank_or_non_string_reasons(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = pathlib.Path(tmp)
            _write_file(
                tmp_root,
                "00-governance/document-scope-registry.yaml",
                "governed:\n  - 00-governance\n\nexcluded:\n  .ai:\n    kind: not-documentation\n",
            )
            bad_exclusion_maps = (
                {},
                {"": ("English reason", "Chinese reason")},
                {".ai/BASELINE_PROMPT.md": ("English reason", "   ")},
                {".ai/BASELINE_PROMPT.md": ("", "Chinese reason")},
                {".ai/BASELINE_PROMPT.md": ("English reason", None)},
                {".ai/BASELINE_PROMPT.md": (123, "Chinese reason")},
            )
            for exclusions in bad_exclusion_maps:
                with self.subTest(exclusions=exclusions):
                    target = "" if "" in exclusions else ".ai/BASELINE_PROMPT.md"
                    with _with_facade(ROOT=tmp_root, OUTSIDE_ROOT_EXCLUSIONS=exclusions):
                        self.assertFalse(cfg._has_registered_outside_root_exclusion(target))

    def test_fails_closed_on_missing_or_non_matching_scope_registry(self) -> None:
        exclusions = {".ai/BASELINE_PROMPT.md": ("English reason", "Chinese reason")}

        # Missing registry file
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = pathlib.Path(tmp)
            with _with_facade(ROOT=tmp_root, OUTSIDE_ROOT_EXCLUSIONS=exclusions):
                self.assertFalse(
                    cfg._has_registered_outside_root_exclusion(".ai/BASELINE_PROMPT.md")
                )

        # Invalid registry contents
        bad_registries = (
            ("no_excluded_section", "governed:\n  - 00-governance\n"),
            (
                "wrong_kind",
                "governed:\n  - 00-governance\n\nexcluded:\n  .ai:\n    kind: not-yet-migrated\n",
            ),
            (
                "declared_before_excluded",
                "  .ai:\n    kind: not-documentation\n\nexcluded:\n  scripts:\n    kind: not-documentation\n",
            ),
            (
                "regex_dot_must_be_escaped",
                "governed:\n  - 00-governance\n\nexcluded:\n  Xai:\n    kind: not-documentation\n",
            ),
            (
                "wrong_indentation",
                "governed:\n  - 00-governance\n\nexcluded:\n    .ai:\n      kind: not-documentation\n",
            ),
        )
        for label, registry_text in bad_registries:
            with self.subTest(label=label), tempfile.TemporaryDirectory() as tmp:
                tmp_root = pathlib.Path(tmp)
                _write_file(
                    tmp_root,
                    "00-governance/document-scope-registry.yaml",
                    registry_text,
                )
                with _with_facade(ROOT=tmp_root, OUTSIDE_ROOT_EXCLUSIONS=exclusions):
                    self.assertFalse(
                        cfg._has_registered_outside_root_exclusion(".ai/BASELINE_PROMPT.md")
                    )


class OutsideRootMarkdownAndMirrorTests(unittest.TestCase):
    def test_outside_root_markdown_paths_filters_root_suffix_and_preserves_order(self) -> None:
        changed = {
            "": "A",
            "README.md": "M",
            "00-governance/policy.md": "A",
            "docs/en/00-governance/policy.MD": "A",
            "notes/guide.Md": "D",
            "notes/guide.mdx": "A",
            "notes/guide.txt": "A",
            ".ai/BASELINE_PROMPT.md": "A",
            "14-ai-development/README.md": "M",
        }
        result = cfg.outside_root_markdown_paths(changed, cfg.NORMATIVE_ROOTS)
        self.assertEqual(
            result,
            [
                "README.md",
                "docs/en/00-governance/policy.MD",
                "notes/guide.Md",
                ".ai/BASELINE_PROMPT.md",
            ],
        )

    def test_is_existing_normative_mirror_accepts_disk_or_added_modified_source(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = pathlib.Path(tmp)
            _write_file(tmp_root, "00-governance/sub/existing.md", "# spec\n")
            with _with_facade(ROOT=tmp_root):
                # Source exists on disk (even if untouched in changed_status)
                self.assertTrue(
                    cfg._is_existing_normative_mirror(
                        "docs/en/00-governance/sub/existing.md",
                        {"docs/en/00-governance/sub/existing.md": "A"},
                        cfg.NORMATIVE_ROOTS,
                    )
                )
                self.assertTrue(
                    cfg._is_existing_normative_mirror(
                        "docs/zh-CN/00-governance/sub/existing.md",
                        {},
                        cfg.NORMATIVE_ROOTS,
                    )
                )
                # Source not on disk, but added or modified in changed_status
                for status in ("A", "M"):
                    with self.subTest(status=status):
                        self.assertTrue(
                            cfg._is_existing_normative_mirror(
                                "docs/en/01-system-architecture/new.md",
                                {"01-system-architecture/new.md": status},
                                cfg.NORMATIVE_ROOTS,
                            )
                        )

    def test_is_existing_normative_mirror_rejects_invalid_structure_or_missing_source(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = pathlib.Path(tmp)
            # Create a directory at the source path to verify is_file() is enforced
            (tmp_root / "00-governance" / "dir-not-file.md").mkdir(parents=True)
            with _with_facade(ROOT=tmp_root):
                invalid_cases = (
                    ("too_shallow", "docs/en/00-governance", {}),
                    ("root_level_under_locale", "docs/en/README.md", {}),
                    ("wrong_top_level", "mirror/en/00-governance/doc.md", {"00-governance/doc.md": "A"}),
                    ("unsupported_locale_fr", "docs/fr/00-governance/doc.md", {"00-governance/doc.md": "A"}),
                    ("unsupported_locale_case", "docs/EN/00-governance/doc.md", {"00-governance/doc.md": "A"}),
                    ("non_normative_root", "docs/en/scripts/doc.md", {"scripts/doc.md": "A"}),
                    ("deleted_source_not_on_disk", "docs/en/00-governance/del.md", {"00-governance/del.md": "D"}),
                    ("missing_source", "docs/zh-CN/00-governance/missing.md", {}),
                    ("source_is_directory", "docs/en/00-governance/dir-not-file.md", {}),
                )
                for label, path, status_map in invalid_cases:
                    with self.subTest(label=label, path=path):
                        self.assertFalse(
                            cfg._is_existing_normative_mirror(path, status_map, cfg.NORMATIVE_ROOTS)
                        )

    def test_outside_root_additions_enforces_status_mirror_and_exclusion_rules(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = pathlib.Path(tmp)
            _write_file(tmp_root, "00-governance/disk-src.md", "# existing\n")
            _write_file(
                tmp_root,
                "00-governance/document-scope-registry.yaml",
                "governed:\n  - 00-governance\n\nexcluded:\n  .ai:\n    kind: not-documentation\n",
            )
            exclusions = {".ai/BASELINE_PROMPT.md": ("English reason", "Chinese reason")}
            changed = {
                "README.md": "M",  # modified, not added
                "OLD.md": "D",  # deleted, not added
                "NEW_TOP.md": "A",  # flagged
                "00-governance/new-src.md": "A",  # normative root, ignored
                "docs/en/00-governance/disk-src.md": "A",  # valid mirror (on disk)
                "docs/zh-CN/00-governance/new-src.md": "A",  # valid mirror (added in diff)
                "docs/en/00-governance/orphan.md": "A",  # flagged (no source)
                ".ai/BASELINE_PROMPT.md": "A",  # registered exclusion
                ".ai/unregistered.md": "A",  # flagged (exact-path only)
            }
            with _with_facade(ROOT=tmp_root, OUTSIDE_ROOT_EXCLUSIONS=exclusions):
                self.assertEqual(
                    cfg.outside_root_additions(changed, cfg.NORMATIVE_ROOTS),
                    [
                        "NEW_TOP.md",
                        "docs/en/00-governance/orphan.md",
                        ".ai/unregistered.md",
                    ],
                )

            # Removing .ai from excluded registry makes .ai/BASELINE_PROMPT.md fail-closed
            _write_file(
                tmp_root,
                "00-governance/document-scope-registry.yaml",
                "governed:\n  - 00-governance\n\nexcluded:\n  scripts:\n    kind: not-documentation\n",
            )
            with _with_facade(ROOT=tmp_root, OUTSIDE_ROOT_EXCLUSIONS=exclusions):
                self.assertEqual(
                    cfg.outside_root_additions({".ai/BASELINE_PROMPT.md": "A"}, cfg.NORMATIVE_ROOTS),
                    [".ai/BASELINE_PROMPT.md"],
                )


class PartnerResolutionTests(unittest.TestCase):
    def test_side_by_side_partner_resolution_and_precedence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = pathlib.Path(tmp)
            # Both .zh-CN.md and .md exist -> .en.md prefers .zh-CN.md
            _write_file(tmp_root, "00-governance/a.en.md")
            _write_file(tmp_root, "00-governance/a.zh-CN.md")
            _write_file(tmp_root, "00-governance/a.md")
            # Only .md exists for .en.md
            _write_file(tmp_root, "00-governance/b.en.md")
            _write_file(tmp_root, "00-governance/b.md")
            # Only .md exists for .zh-CN.md
            _write_file(tmp_root, "00-governance/c.zh-CN.md")
            _write_file(tmp_root, "00-governance/c.md")
            # Only .zh-CN.md exists for plain .md
            _write_file(tmp_root, "00-governance/d.md")
            _write_file(tmp_root, "00-governance/d.zh-CN.md")
            # Candidate is a directory, not a file
            _write_file(tmp_root, "00-governance/dir.md")
            (tmp_root / "00-governance" / "dir.en.md").mkdir(parents=True)

            with _with_facade(ROOT=tmp_root):
                self.assertEqual(cfg.side_by_side_partner("00-governance/a.en.md"), "00-governance/a.zh-CN.md")
                self.assertEqual(cfg.side_by_side_partner("00-governance/a.zh-CN.md"), "00-governance/a.en.md")
                self.assertEqual(cfg.side_by_side_partner("00-governance/a.md"), "00-governance/a.en.md")
                self.assertEqual(cfg.side_by_side_partner("00-governance/b.en.md"), "00-governance/b.md")
                self.assertEqual(cfg.side_by_side_partner("00-governance/c.zh-CN.md"), "00-governance/c.md")
                self.assertEqual(cfg.side_by_side_partner("00-governance/d.md"), "00-governance/d.zh-CN.md")
                self.assertIsNone(cfg.side_by_side_partner("00-governance/dir.md"))
                self.assertIsNone(cfg.side_by_side_partner("00-governance/alone.md"))
                self.assertIsNone(cfg.side_by_side_partner("00-governance/schema.yaml"))

    def test_mirror_partner_for_14_ai_development_and_non_14_rejection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = pathlib.Path(tmp)
            # 14-ai-development root -> docs/en mirror
            _write_file(tmp_root, "14-ai-development/doc1.md")
            _write_file(tmp_root, "docs/en/14-ai-development/doc1.md")
            _write_file(tmp_root, "docs/zh-CN/14-ai-development/doc1.md")
            # docs/en -> falls back to docs/zh-CN when root is absent
            _write_file(tmp_root, "docs/en/14-ai-development/doc2.md")
            _write_file(tmp_root, "docs/zh-CN/14-ai-development/doc2.md")
            # 14-ai-development root with ONLY docs/zh-CN mirror (not docs/en) -> None
            _write_file(tmp_root, "14-ai-development/zh_only.md")
            _write_file(tmp_root, "docs/zh-CN/14-ai-development/zh_only.md")
            # Non-14 root with mirror present -> must return None
            _write_file(tmp_root, "00-governance/other.md")
            _write_file(tmp_root, "docs/en/00-governance/other.md")
            # Directory at mirror path -> None
            _write_file(tmp_root, "14-ai-development/dir_mirror.md")
            (tmp_root / "docs" / "en" / "14-ai-development" / "dir_mirror.md").mkdir(parents=True)

            with _with_facade(ROOT=tmp_root):
                self.assertEqual(
                    cfg.mirror_partner("14-ai-development/doc1.md"),
                    "docs/en/14-ai-development/doc1.md",
                )
                # Root takes precedence over sibling locale mirror
                self.assertEqual(
                    cfg.mirror_partner("docs/en/14-ai-development/doc1.md"),
                    "14-ai-development/doc1.md",
                )
                self.assertEqual(
                    cfg.mirror_partner("docs/zh-CN/14-ai-development/doc1.md"),
                    "14-ai-development/doc1.md",
                )
                # Fallback to opposite locale mirror when root is missing
                self.assertEqual(
                    cfg.mirror_partner("docs/en/14-ai-development/doc2.md"),
                    "docs/zh-CN/14-ai-development/doc2.md",
                )
                self.assertEqual(
                    cfg.mirror_partner("docs/zh-CN/14-ai-development/doc2.md"),
                    "docs/en/14-ai-development/doc2.md",
                )
                self.assertIsNone(cfg.mirror_partner("14-ai-development/zh_only.md"))
                self.assertIsNone(cfg.mirror_partner("00-governance/other.md"))
                self.assertIsNone(cfg.mirror_partner("docs/en/00-governance/other.md"))
                self.assertIsNone(cfg.mirror_partner("14-ai-development/dir_mirror.md"))
                self.assertIsNone(cfg.mirror_partner("14-ai-development/missing.md"))

    def test_counterpart_14_prefers_side_by_side_over_mirror(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = pathlib.Path(tmp)
            _write_file(tmp_root, "14-ai-development/both.md")
            _write_file(tmp_root, "14-ai-development/both.en.md")
            _write_file(tmp_root, "docs/en/14-ai-development/both.md")

            _write_file(tmp_root, "14-ai-development/mirror_only.md")
            _write_file(tmp_root, "docs/en/14-ai-development/mirror_only.md")

            with _with_facade(ROOT=tmp_root):
                self.assertEqual(
                    cfg.counterpart_14("14-ai-development/both.md"),
                    "14-ai-development/both.en.md",
                )
                self.assertEqual(
                    cfg.counterpart_14("14-ai-development/mirror_only.md"),
                    "docs/en/14-ai-development/mirror_only.md",
                )
                self.assertIsNone(cfg.counterpart_14("14-ai-development/orphan.md"))


if __name__ == "__main__":
    unittest.main()
