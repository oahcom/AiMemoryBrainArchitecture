#!/usr/bin/env python3
"""Regression tests for lazy facade initialization on direct submodule import."""

from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "scripts"



class DocumentManagementFacadeTest(unittest.TestCase):
    def test_direct_submodule_import_via_scripts_path_initializes_facade(self) -> None:
        code = (
            "import sys\n"
            "from pathlib import Path\n"
            f"sys.path.insert(0, {str(SCRIPTS_DIR)!r})\n"
            "from document_management.collection import governed_files\n"
            "from document_management._facade import get_attr\n"
            "roots = get_attr('NORMATIVE_ROOTS')\n"
            "assert isinstance(roots, tuple) and len(roots) > 0\n"
            "files = governed_files(Path('.'))\n"
            "assert isinstance(files, list)\n"
        )
        proc = subprocess.run(
            [sys.executable, "-c", code],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, proc.stderr or proc.stdout


    def test_direct_submodule_import_via_package_path_initializes_facade(self) -> None:
        code = (
            "from pathlib import Path\n"
            "from scripts.document_management.collection import governed_files\n"
            "from scripts.document_management._facade import get_attr\n"
            "roots = get_attr('NORMATIVE_ROOTS')\n"
            "assert isinstance(roots, tuple) and len(roots) > 0\n"
            "files = governed_files(Path('.'))\n"
            "assert isinstance(files, list)\n"
        )
        proc = subprocess.run(
            [sys.executable, "-c", code],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, proc.stderr or proc.stdout


    def test_unknown_attr_still_raises_key_error_after_lazy_init(self) -> None:
        code = (
            "import sys\n"
            f"sys.path.insert(0, {str(SCRIPTS_DIR)!r})\n"
            "from document_management._facade import get_attr\n"
            "try:\n"
            "    get_attr('DEFINITELY_NONEXISTENT_ATTR_XYZ')\n"
            "except KeyError:\n"
            "    pass\n"
            "else:\n"
            "    raise AssertionError('Expected KeyError for unknown attribute')\n"
        )
        proc = subprocess.run(
            [sys.executable, "-c", code],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, proc.stderr or proc.stdout


class BilingualDocsFacadeTest(unittest.TestCase):
    def test_direct_submodule_import_via_scripts_path_initializes_facade(self) -> None:
        code = (
            "import sys\n"
            "from pathlib import Path\n"
            f"sys.path.insert(0, {str(SCRIPTS_DIR)!r})\n"
            "from bilingual_docs.pairing import check_prompt_library\n"
            "from bilingual_docs.baseline import _has_registered_outside_root_exclusion\n"
            "from bilingual_docs._facade import get_attr\n"
            "root = get_attr('ROOT')\n"
            "assert isinstance(root, Path) and root.is_dir()\n"
            "errors = check_prompt_library()\n"
            "assert isinstance(errors, list)\n"
            "assert _has_registered_outside_root_exclusion('.ai/BASELINE_PROMPT.md') is True\n"
        )
        proc = subprocess.run(
            [sys.executable, "-c", code],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, proc.stderr or proc.stdout

    def test_direct_submodule_import_via_package_path_initializes_facade(self) -> None:
        code = (
            "from scripts.bilingual_docs.declarations import _is_normative_root_path\n"
            "from scripts.bilingual_docs._facade import get_attr\n"
            "roots = get_attr('NORMATIVE_ROOTS')\n"
            "assert isinstance(roots, set) and '00-governance' in roots\n"
            "assert _is_normative_root_path('00-governance/example.md') is True\n"
            "assert _is_normative_root_path('nonexistent-root/example.md') is False\n"
        )
        proc = subprocess.run(
            [sys.executable, "-c", code],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, proc.stderr or proc.stdout

    def test_normal_import_monkeypatch_propagates_to_submodules(self) -> None:
        code = (
            "import sys\n"
            f"sys.path.insert(0, {str(SCRIPTS_DIR)!r})\n"
            "import check_bilingual_docs\n"
            "from bilingual_docs.declarations import _is_normative_root_path\n"
            "orig = check_bilingual_docs.NORMATIVE_ROOTS\n"
            "try:\n"
            "    check_bilingual_docs.NORMATIVE_ROOTS = {'custom-root'}\n"
            "    assert _is_normative_root_path('custom-root/doc.md') is True\n"
            "    assert _is_normative_root_path('00-governance/doc.md') is False\n"
            "finally:\n"
            "    check_bilingual_docs.NORMATIVE_ROOTS = orig\n"
        )
        proc = subprocess.run(
            [sys.executable, "-c", code],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, proc.stderr or proc.stdout

    def test_unknown_attr_raises_key_error_or_returns_explicit_default(self) -> None:
        code = (
            "import sys\n"
            f"sys.path.insert(0, {str(SCRIPTS_DIR)!r})\n"
            "from bilingual_docs._facade import get_attr\n"
            "assert get_attr('DEFINITELY_NONEXISTENT_ATTR_XYZ', 'fallback') == 'fallback'\n"
            "try:\n"
            "    get_attr('DEFINITELY_NONEXISTENT_ATTR_XYZ')\n"
            "except KeyError:\n"
            "    pass\n"
            "else:\n"
            "    raise AssertionError('Expected KeyError for unknown attribute')\n"
        )
        proc = subprocess.run(
            [sys.executable, "-c", code],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, proc.stderr or proc.stdout


if __name__ == "__main__":
    unittest.main()
