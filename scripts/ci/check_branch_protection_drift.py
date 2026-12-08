#!/usr/bin/env python3
"""Fail-closed branch protection drift checker (AID-2026-2857 / Issue #1946).

Reuses ``scripts/ci/check_protection_fingerprint.py`` abstractions for REST,
GraphQL, and baseline parsing, while closing the tightened-drift gap:

- On both REST and GraphQL full paths, ANY difference from the recorded
  baseline (``changed > 0`` — loosened OR tightened) exits ``1``.
- Emits deterministic per-context diff lines (``ONLY_BASE``, ``ONLY_LIVE``,
  ``BASE_COUNT``, ``LIVE_COUNT``) and a final ``RESULT: PASS|FAIL`` line.
- Preserves fail-closed ``exit 2`` on HTTP 401/403/404/429 summary-only
  degradation, missing credentials, malformed baselines, or unexpected errors.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Any, Callable

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import check_protection_fingerprint as cpf  # noqa: E402


def compute_context_diff(
    recorded_contexts: list[str], live_contexts: list[str]
) -> tuple[list[str], list[str]]:
    """Return sorted ``(only_base, only_live)`` context lists."""
    base_set = set(recorded_contexts)
    live_set = set(live_contexts)
    return sorted(base_set - live_set), sorted(live_set - base_set)


def print_context_diff(
    recorded_contexts: list[str], live_contexts: list[str]
) -> tuple[list[str], list[str]]:
    """Print deterministic context diff diagnostics and return ``(only_base, only_live)``."""
    only_base, only_live = compute_context_diff(recorded_contexts, live_contexts)
    print(
        f"ONLY_BASE ({len(only_base)}): "
        f"{', '.join(only_base) if only_base else '(none)'}"
    )
    print(
        f"ONLY_LIVE ({len(only_live)}): "
        f"{', '.join(only_live) if only_live else '(none)'}"
    )
    print(
        f"BASE_COUNT: {len(recorded_contexts)} / LIVE_COUNT: {len(live_contexts)}"
    )
    return only_base, only_live


def _graphql_reviews_incomplete(
    baseline_fp: dict[str, Any], graphql_source: bool
) -> bool:
    """Return True when GraphQL cannot verify full PR review settings (e.g. approval count)."""
    return graphql_source and isinstance(
        baseline_fp.get("required_pull_request_reviews"), dict
    )


def evaluate_drift(
    baseline_fp: dict[str, Any],
    live_fp: dict[str, Any],
    unverifiable: frozenset[str] = frozenset(),
    inventory_contexts: list[str] | None = None,
    *,
    graphql_source: bool = False,
) -> tuple[int, int, int, list[str]]:
    """Compare baseline vs live fingerprint and enforce fail-closed any-change policy.

    Returns ``(changed, loosened, tightened, violations)``.
    """
    changed, loosened, tightened = cpf.compare(baseline_fp, live_fp, unverifiable)
    print_context_diff(
        list(baseline_fp.get("contexts", [])),
        list(live_fp.get("contexts", [])),
    )
    violations = cpf.check_policy_invariants(
        baseline_fp, live_fp, inventory_contexts
    )
    for violation in violations:
        print(violation)
    failed = changed > 0 or bool(violations)
    reviews_incomplete = _graphql_reviews_incomplete(baseline_fp, graphql_source)
    incomplete = bool(unverifiable) or reviews_incomplete
    if failed:
        print("RESULT: FAIL")
    elif incomplete:
        if unverifiable:
            print(
                "INCOMPLETE: unverifiable field(s) prevent full verification: "
                + ", ".join(sorted(unverifiable))
            )
        if reviews_incomplete:
            print(
                "INCOMPLETE: GraphQL fallback cannot verify exact "
                "required_pull_request_reviews details (e.g. approval count)"
            )
        print("RESULT: INCOMPLETE")
    else:
        print("RESULT: PASS")
    return changed, loosened, tightened, violations


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Fail-closed branch protection drift checker: fails on any drift "
            "(loosened or tightened) on both REST and GraphQL paths."
        )
    )
    parser.add_argument(
        "--repo",
        default=cpf.DEFAULT_REPO,
        help=f"GitHub repository owner/name (default: {cpf.DEFAULT_REPO})",
    )
    parser.add_argument(
        "--branch",
        default=cpf.DEFAULT_BRANCH,
        help=f"Protected branch name (default: {cpf.DEFAULT_BRANCH})",
    )
    parser.add_argument(
        "--fingerprint",
        default=str(cpf.DEFAULT_FINGERPRINT),
        help=f"Path to protection-fingerprint.json (default: {cpf.DEFAULT_FINGERPRINT})",
    )
    parser.add_argument(
        "--endpoint",
        choices=("auto", "full", "summary"),
        default="auto",
        help="Endpoint selection mode (default: auto)",
    )
    parser.add_argument(
        "--required-contexts",
        default=None,
        help="Optional path to required-contexts config for inventory reconciliation",
    )
    return parser


def main(
    argv: list[str] | None = None,
    *,
    payload_fetcher: Callable[[str, str, str], dict[str, Any]] = cpf.fetch_payload,
    environ: dict[str, str] | None = None,
    summary_payload_fetcher: Callable[
        [str, str, str], dict[str, Any]
    ] = cpf.fetch_summary_payload,
    graphql_payload_fetcher: Callable[
        [str, str, str], dict[str, Any]
    ] = cpf.fetch_graphql_payload,
) -> int:
    args = build_parser().parse_args(argv)
    env = os.environ if environ is None else environ
    token = env.get("GITHUB_TOKEN", "").strip()

    try:
        endpoint = args.endpoint
        degraded = False
        live_full: dict[str, Any] | None = None
        live_summary: dict[str, Any] | None = None
        selected_endpoint: str
        graphql_source = False

        if endpoint == "full":
            if not token:
                raise cpf.ApiError("GITHUB_TOKEN is required for --endpoint full")
            full_payload = payload_fetcher(args.repo, args.branch, token)
            live_full = cpf.extract_fingerprint(full_payload)
            selected_endpoint = "full"
        elif endpoint == "summary":
            summary_payload = summary_payload_fetcher(args.repo, args.branch, token)
            live_summary = cpf.extract_summary_fingerprint(summary_payload)
            selected_endpoint = "summary"
        else:
            if not token:
                raise cpf.ApiError("GITHUB_TOKEN is required for --endpoint auto")
            try:
                full_payload = payload_fetcher(args.repo, args.branch, token)
            except cpf.ApiError as exc:
                if exc.status not in cpf.FALLBACK_HTTP_STATUSES:
                    raise
                degraded = True
                if exc.status in (403, 429):
                    print(
                        f"REST_QUOTA_EXHAUSTED: /protection returned HTTP {exc.status}"
                    )
                else:
                    print(f"REST_DEGRADED: /protection returned HTTP {exc.status}")
                print(
                    f"DEGRADED: /protection returned HTTP {exc.status}; "
                    "attempting GraphQL before the branch summary endpoint."
                )
                try:
                    graphql_node = graphql_payload_fetcher(
                        args.repo, args.branch, token
                    )
                    live_full = cpf.extract_graphql_fingerprint(graphql_node)
                    graphql_source = True
                    selected_endpoint = "full"
                    print("PROTECTION SOURCE: GraphQL branchProtectionRules")
                except (cpf.ApiError, cpf.IncompleteError) as graphql_exc:
                    print(
                        f"GRAPHQL_DEGRADED: {graphql_exc}; "
                        "using the branch summary endpoint."
                    )
                    summary_payload = summary_payload_fetcher(
                        args.repo, args.branch, token
                    )
                    live_summary = cpf.extract_summary_fingerprint(summary_payload)
                    selected_endpoint = "summary"
            else:
                live_full = cpf.extract_fingerprint(full_payload)
                selected_endpoint = "full"

        baseline = cpf.load_baseline_document(args.fingerprint)

        if selected_endpoint == "full":
            assert live_full is not None
            inventory_contexts = None
            if args.required_contexts is not None:
                inventory_contexts = cpf.load_active_required_contexts(
                    args.required_contexts
                )
            unverifiable = (
                frozenset(
                    set(cpf.FINGERPRINT_FIELDS) - set(cpf.GRAPHQL_VERIFIABLE_FIELDS)
                )
                if graphql_source
                else frozenset()
            )
            changed, _, _, violations = evaluate_drift(
                baseline["fingerprint"],
                live_full,
                unverifiable=unverifiable,
                inventory_contexts=inventory_contexts,
                graphql_source=graphql_source,
            )
            if changed > 0 or violations:
                return 1
            if unverifiable or _graphql_reviews_incomplete(
                baseline["fingerprint"], graphql_source
            ):
                return 2
            return 0

        assert live_summary is not None
        summary_changed, _, _ = cpf.compare_summary(
            baseline["summary_fingerprint"], live_summary, degraded
        )
        print_context_diff(
            list(baseline["summary_fingerprint"].get("contexts", [])),
            list(live_summary.get("contexts", [])),
        )
        if summary_changed > 0:
            print("RESULT: FAIL")
            return 1
        print("RESULT: INCOMPLETE")
        return 2

    except cpf.ApiError as exc:
        print(f"INCOMPLETE: {exc}", file=sys.stderr)
        cpf.report_unverifiable_fields(cpf.FINGERPRINT_FIELDS)
        return 2
    except cpf.IncompleteError as exc:
        print(f"INCOMPLETE: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"INCOMPLETE: unexpected checker error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
