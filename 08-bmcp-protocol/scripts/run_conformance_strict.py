#!/usr/bin/env python3
"""Fail-closed unittest runner for BMCP conformance gates (Issue #3323 / PG1-01).

Prevents silent CI green-lights on `Ran 0 tests` or skipped tests (`--fail-on-skip`).
"""
from __future__ import annotations

import argparse
import sys
import unittest
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--start-dir",
        type=Path,
        default=Path("08-bmcp-protocol/tests/conformance"),
        help="Directory to discover unittest suites from.",
    )
    parser.add_argument(
        "--pattern",
        default="test_*.py",
        help="Test file glob pattern.",
    )
    parser.add_argument(
        "--extra-test",
        action="append",
        default=[],
        help="Additional test file paths to include.",
    )
    parser.add_argument(
        "--fail-on-skip",
        action="store_true",
        help="Treat any skipped test as a hard failure.",
    )
    parser.add_argument(
        "--min-tests",
        type=int,
        default=1,
        help="Minimum number of executed tests required (default: 1).",
    )
    args = parser.parse_args(argv)

    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    discovered = loader.discover(
        start_dir=str(args.start_dir),
        pattern=args.pattern,
    )
    suite.addTests(discovered)

    for extra in args.extra_test:
        extra_path = Path(extra)
        suite.addTests(
            loader.discover(
                start_dir=str(extra_path.parent),
                pattern=extra_path.name,
            )
        )

    runner = unittest.TextTestRunner(verbosity=1)
    result = runner.run(suite)

    print(
        f"CONFORMANCE_SUMMARY: ran={result.testsRun} "
        f"failures={len(result.failures)} errors={len(result.errors)} "
        f"skipped={len(result.skipped)}"
    )

    if result.testsRun < args.min_tests:
        print(
            f"ERROR: executed {result.testsRun} tests, below required minimum {args.min_tests} (zero-test pass blocked)",
            file=sys.stderr,
        )
        return 1

    if args.fail_on_skip and result.skipped:
        print(
            f"ERROR: --fail-on-skip active and {len(result.skipped)} test(s) were skipped",
            file=sys.stderr,
        )
        return 1

    if not result.wasSuccessful():
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
