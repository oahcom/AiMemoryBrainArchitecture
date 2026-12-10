import builtins
import importlib.util
import pathlib
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
CANDIDATE_PATH = REPO_ROOT / "scripts" / "governance" / "merge_group" / "candidate.py"
DM_CHECK_PATH = REPO_ROOT / "scripts" / "check_document_management.py"


def _load_module(name: str, path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec is not None and spec.loader is not None
    spec.loader.exec_module(module)
    return module


class TestCandidateIsolationFailClosed(unittest.TestCase):
    def test_runner_type_error_returns_exit_code_2(self):
        candidate = _load_module("candidate_under_test", CANDIDATE_PATH)

        def bad_runner(cmd=None):
            raise TypeError("simulated signature/type mismatch")

        fake_ci = types.SimpleNamespace(run_isolated_candidate=bad_runner)
        with mock.patch.dict(sys.modules, {"candidate_isolation": fake_ci}):
            rc = candidate._exec_members("echo hi", [{"number": 1, "body": "test"}], repo_dir=pathlib.Path("."), base_sha="base123", head_sha="head456")

        self.assertEqual(rc, 2)

    def test_unimportable_runner_with_working_unshare_returns_exit_code_2(self):
        candidate = _load_module("candidate_under_test", CANDIDATE_PATH)
        real_import = builtins.__import__

        def block_ci_import(name, globals=None, locals=None, fromlist=(), level=0):
            if name == "candidate_isolation" or (
                fromlist and "candidate_isolation" in fromlist
            ):
                raise ImportError("blocked for test")
            return real_import(name, globals, locals, fromlist, level)

        probe_ok = subprocess.CompletedProcess(
            args=["unshare", "--net", "true"], returncode=0, stdout="", stderr=""
        )

        with (
            mock.patch.object(builtins, "__import__", side_effect=block_ci_import),
            mock.patch("shutil.which", return_value="/usr/bin/unshare"),
            mock.patch("subprocess.run", return_value=probe_ok) as run_mock,
        ):
            rc = candidate._exec_members("echo hi", [{"number": 1, "body": "test"}], repo_dir=pathlib.Path("."), base_sha="base123", head_sha="head456")

        self.assertEqual(rc, 2)
        for call in run_mock.call_args_list:
            self.assertEqual(call.args[0], ["unshare", "--net", "true"])

    def test_exec_members_passes_argv_and_env_to_real_run_isolated_candidate(self):
        import importlib
        import shutil
        import subprocess
        import tempfile
        from pathlib import Path
        from unittest import mock

        try:
            from scripts.governance.merge_group import candidate, candidate_isolation
        except ImportError:
            candidate = importlib.import_module("candidate")
            candidate_isolation = importlib.import_module("candidate_isolation")

        captured_exec: list[tuple[tuple, dict]] = []

        def fake_export(repo_dir, sha, dest_dir=None, *args, **kwargs):
            target = Path(dest_dir) if dest_dir is not None else Path(repo_dir) / ".fake_export"
            target.mkdir(parents=True, exist_ok=True)
            return target

        def fake_exec_runner(*args, **kwargs):
            captured_exec.append((args, kwargs))
            command = args[0]
            config_path = pathlib.Path(command[command.index("-c") + 2])
            config = __import__("json").loads(config_path.read_text(encoding="utf-8"))
            pathlib.Path(config["ready_marker"]).write_text("READY\n", encoding="utf-8")

            class _FakePopen:
                returncode = 0
                stdout = None
                stderr = None

                def communicate(self, timeout=None):
                    return ("", "")

            return _FakePopen()

        with tempfile.TemporaryDirectory() as tmpdir:
            repo_dir = Path(tmpdir)
            with (
                mock.patch.object(
                    candidate_isolation, "export_readonly_source", side_effect=fake_export
                ),
                mock.patch.object(
                    subprocess, "Popen", side_effect=fake_exec_runner
                ),
                mock.patch.object(
                    candidate_isolation,
                    "run_isolated_candidate",
                    wraps=candidate_isolation.run_isolated_candidate,
                ) as spy_run,
                mock.patch.object(
                    shutil,
                    "which",
                    side_effect=lambda cmd: (
                        "/usr/bin/unshare" if cmd == "unshare" else None
                    ),
                ),
            ):
                rc = candidate._exec_members(
                    "echo hi",
                    [{"number": 1, "body": "ok"}],
                    repo_dir=repo_dir,
                    base_sha="base123",
                    head_sha="head456",
                )

        self.assertEqual(rc, 0)
        spy_run.assert_called_once_with(
            repo_dir=repo_dir,
            base_sha="base123",
            head_sha="head456",
            command=["echo", "hi"],
            source_env={"PR_NUMBER": "1", "PR_BODY": "ok"},
        )
        self.assertEqual(len(captured_exec), 1)
        call_args, call_kwargs = captured_exec[0]
        flat_cmd = list(
            call_args[0]
            if call_args
            else call_kwargs.get("args", call_kwargs.get("command", []))
        )
        self.assertIn("echo", flat_cmd)
        self.assertIn("hi", flat_cmd)
        passed_env = call_kwargs.get("env", {})
        self.assertEqual(passed_env.get("PR_NUMBER"), "1")
        self.assertEqual(passed_env.get("PR_BODY"), "ok")


class TestDocumentManagementDM14SkipOrder(unittest.TestCase):
    def test_dm14_ignores_skipped_dir_and_catches_active_dir_collision(self):
        mod = _load_module("check_document_management_under_test", DM_CHECK_PATH)

        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            gov_dir = root / "00-governance"
            skipped = gov_dir / "ignored_dir"
            skipped.mkdir(parents=True)
            (skipped / "Readme.md").write_text("a", encoding="utf-8")
            (skipped / "readme.md").write_text("b", encoding="utf-8")

            _, problems_skipped_only = mod.scan_root(
                root, "00-governance", skip=("00-governance/ignored_dir",)
            )
            self.assertEqual(
                [p for p in problems_skipped_only if "DM-14" in str(p)], []
            )

            active = gov_dir / "active_dir"
            active.mkdir(parents=True)
            (active / "Note.md").write_text("a", encoding="utf-8")
            (active / "note.md").write_text("b", encoding="utf-8")

            _, problems_with_active = mod.scan_root(
                root, "00-governance", skip=("00-governance/ignored_dir",)
            )
            self.assertTrue(
                any("DM-14" in str(p) for p in problems_with_active),
                f"Expected DM-14 collision in active_dir, got: {problems_with_active}",
            )


if __name__ == "__main__":
    unittest.main()
