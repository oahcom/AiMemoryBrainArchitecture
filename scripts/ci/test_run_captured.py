
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
RUNNER = REPOSITORY_ROOT / "scripts" / "ci" / "run_captured.py"


class RunCapturedTests(unittest.TestCase):
    def test_nonzero_exit_logs_both_streams_and_preserves_stdout_file(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_path = Path(temporary_directory) / "captured.json"
            child = (
                "import sys; "
                "sys.stdout.write('RATCHET NEW_FINDINGS:AID-2026-350:NO_TRACE\\n'); "
                "sys.stderr.write('checker stderr diagnostic\\n'); "
                "sys.exit(1)"
            )

            result = subprocess.run(
                [
                    sys.executable,
                    str(RUNNER),
                    str(output_path),
                    "--",
                    sys.executable,
                    "-c",
                    child,
                ],
                cwd=REPOSITORY_ROOT,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 1)
            self.assertIn(
                "RATCHET NEW_FINDINGS:AID-2026-350:NO_TRACE",
                result.stdout,
            )
            self.assertIn("checker stderr diagnostic", result.stdout)
            self.assertIn("CAPTURED COMMAND EXIT CODE: 1", result.stdout)
            self.assertEqual(
                output_path.read_text(encoding="utf-8"),
                "RATCHET NEW_FINDINGS:AID-2026-350:NO_TRACE\n",
            )

    def test_zero_exit_saves_stdout_and_forwards_stderr(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_path = Path(temporary_directory) / "captured.json"
            child = (
                "import sys; "
                "sys.stdout.write('{\\\"ok\\\": true}\\n'); "
                "sys.stderr.write('non-fatal diagnostic\\n')"
            )

            result = subprocess.run(
                [
                    sys.executable,
                    str(RUNNER),
                    str(output_path),
                    "--",
                    sys.executable,
                    "-c",
                    child,
                ],
                cwd=REPOSITORY_ROOT,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")
            self.assertIn("non-fatal diagnostic", result.stderr)
            self.assertEqual(
                output_path.read_text(encoding="utf-8"),
                '{"ok": true}\n',
            )


if __name__ == "__main__":
    unittest.main()
