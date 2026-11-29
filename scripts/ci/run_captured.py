
#!/usr/bin/env python3
"""Run a command, save stdout to a file, and expose failures in CI logs.

The output file retains stdout exactly, including when the child exits
non-zero. Successful stdout is not duplicated into the job log. Stderr is
forwarded on success; on failure both streams and the exit code are logged.
"""

from pathlib import Path
import subprocess
import sys


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) < 3 or argv[1] != "--":
        print(
            "usage: run_captured.py OUTPUT_FILE -- COMMAND [ARG ...]",
            file=sys.stderr,
        )
        return 2

    output_path = Path(argv[0])
    command = argv[2:]

    try:
        completed = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
    except OSError as exc:
        print(f"CAPTURED COMMAND COULD NOT START: {exc}", file=sys.stderr)
        return 127

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(completed.stdout)

    if completed.returncode == 0:
        if completed.stderr:
            sys.stderr.buffer.write(completed.stderr)
            sys.stderr.buffer.flush()
        return 0

    sys.stdout.write(
        f"CAPTURED COMMAND EXIT CODE: {completed.returncode}\n"
    )
    sys.stdout.write("----- CAPTURED COMMAND STDOUT BEGIN -----\n")
    sys.stdout.flush()
    if completed.stdout:
        sys.stdout.buffer.write(completed.stdout)
        if not completed.stdout.endswith(b"\n"):
            sys.stdout.buffer.write(b"\n")
    sys.stdout.write("----- CAPTURED COMMAND STDOUT END -----\n")
    sys.stdout.write("----- CAPTURED COMMAND STDERR BEGIN -----\n")
    sys.stdout.flush()
    if completed.stderr:
        sys.stdout.buffer.write(completed.stderr)
        if not completed.stderr.endswith(b"\n"):
            sys.stdout.buffer.write(b"\n")
    sys.stdout.write("----- CAPTURED COMMAND STDERR END -----\n")
    sys.stdout.flush()

    return completed.returncode


if __name__ == "__main__":
    raise SystemExit(main())
