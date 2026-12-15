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

if __name__ == "__main__":
    unittest.main()
