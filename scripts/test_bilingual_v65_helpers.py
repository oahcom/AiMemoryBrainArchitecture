from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


def _load_helpers_via_spec(helpers_path: Path):
    spec = importlib.util.spec_from_file_location("bilingual_v65_helpers_dynamic", helpers_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to create module spec for {helpers_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


HELPERS_PATH = Path(__file__).resolve().parent / "bilingual_v65_helpers.py"
helpers = _load_helpers_via_spec(HELPERS_PATH)


class TestBilingualV65Helpers(unittest.TestCase):
    def test_ensure_scripts_on_syspath_dynamic_load(self) -> None:
        scripts_dir = HELPERS_PATH.parent.resolve()
        original_sys_path = list(sys.path)
        try:
            sys.path = [p for p in sys.path if Path(p).resolve() != scripts_dir]
            injected = helpers.ensure_scripts_on_syspath()
            self.assertEqual(injected, scripts_dir)
            self.assertEqual(sys.path[0], str(scripts_dir))
            helpers.ensure_scripts_on_syspath()
            self.assertEqual(sys.path.count(str(scripts_dir)), 1)
        finally:
            sys.path = original_sys_path

    def test_body_hash_unchanged_when_front_matter_changes(self) -> None:
        doc_a = "---\ntitle: Architecture v65\nlang: en\n---\n# Chapter 1\nNormative body text.\n"
        doc_b = "---\ntitle: 架构规范 v65\nlang: zh-CN\nstatus: draft\n...\n# Chapter 1\nNormative body text.\n"
        self.assertEqual(helpers.compute_normalized_body_hash(doc_a), helpers.compute_normalized_body_hash(doc_b))

    def test_body_hash_changes_when_body_changes(self) -> None:
        doc_a = "---\ntitle: Same\n---\n# Chapter 1\nOriginal body.\n"
        doc_b = "---\ntitle: Same\n---\n# Chapter 1\nModified body.\n"
        self.assertNotEqual(helpers.compute_normalized_body_hash(doc_a), helpers.compute_normalized_body_hash(doc_b))

    def test_body_hash_normalizes_crlf_cr_lf_and_bom(self) -> None:
        lf_doc = "---\ntitle: Test\n---\nLine 1\nLine 2\n"
        crlf_doc = "\ufeff---\r\ntitle: Test\r\n---\r\nLine 1\r\nLine 2\r\n"
        cr_doc = "---\rtitle: Test\r---\rLine 1\rLine 2\r"
        expected = helpers.compute_normalized_body_hash(lf_doc)
        self.assertEqual(helpers.compute_normalized_body_hash(crlf_doc), expected)
        self.assertEqual(helpers.compute_normalized_body_hash(cr_doc), expected)

    def test_is_existing_normative_mirror_three_segment_and_nested(self) -> None:
        self.assertTrue(helpers._is_existing_normative_mirror("docs/en/README.md"))
        self.assertTrue(helpers._is_existing_normative_mirror("docs/zh-CN/README.md"))
        self.assertTrue(helpers._is_existing_normative_mirror("docs/en/ch1/spec.md"))
        self.assertFalse(helpers._is_existing_normative_mirror("README.md"))
        self.assertFalse(helpers._is_existing_normative_mirror("docs/README.md"))

    def test_current_bilingual_gaps_case_insensitive_md_and_root_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
            for rel in ("README.md", "GUIDE.MD", "Notes.Md", "docs/arch.md", "docs/en/README.md", "docs/zh-CN/README.md", "docs/en/GUIDE.MD", "notes.txt"):
                p = repo / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(f"# {rel}\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=repo, check=True, capture_output=True)
            gaps = helpers.current_bilingual_gaps(repo)
            self.assertEqual(gaps, {"GUIDE.MD": ["docs/zh-CN/GUIDE.MD"], "Notes.Md": ["docs/en/Notes.Md", "docs/zh-CN/Notes.Md"], "docs/arch.md": ["docs/en/docs/arch.md", "docs/zh-CN/docs/arch.md"]})


if __name__ == "__main__":
    unittest.main()
