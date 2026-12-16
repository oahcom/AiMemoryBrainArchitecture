#!/usr/bin/env python3
"""Ratchet full GitHub branch protection, with a visible summary-endpoint fallback."""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable

try:
    from ._protection_fingerprint_core import (
        BOOLEAN_DIRECTIONS,
        BOOLEAN_FIELDS,
        DEFAULT_BRANCH,
        DEFAULT_FINGERPRINT,
        DEFAULT_REPO,
        DEFAULT_REQUIRED_CONTEXTS_CONFIG,
        ENFORCEMENT_RANK,
        FALLBACK_HTTP_STATUSES,
        FINGERPRINT_FIELDS,
        GRAPHQL_VERIFIABLE_FIELDS,
        REQUIRED_POLICY_BOOLEANS,
        SCHEMA_VERSION,
        SUMMARY_FIELDS,
        UNVERIFIABLE_FIELDS,
        ApiError,
        IncompleteError,
        _atomic_write,
        _parse_utc_timestamp,
        canonical_json,
        check_policy_invariants,
        classify_boolean,
        classify_contexts,
        classify_enforcement,
        classify_field,
        classify_reviews,
        compare,
        compare_summary,
        extract_fingerprint,
        extract_graphql_fingerprint,
        extract_summary_fingerprint,
        format_value,
        load_active_required_contexts,
        load_baseline,
        load_baseline_document,
        normalize_contexts,
        reconcile_summary_contexts,
        reconcile_with_required_contexts_config,
        report_unverifiable_fields,
        stable_baseline_bytes,
        validate_baseline,
        validate_bool,
        write_baseline,
        write_baseline_section,
    )
except ImportError:
    from _protection_fingerprint_core import (
        BOOLEAN_DIRECTIONS,
        BOOLEAN_FIELDS,
        DEFAULT_BRANCH,
        DEFAULT_FINGERPRINT,
        DEFAULT_REPO,
        DEFAULT_REQUIRED_CONTEXTS_CONFIG,
        ENFORCEMENT_RANK,
        FALLBACK_HTTP_STATUSES,
        FINGERPRINT_FIELDS,
        GRAPHQL_VERIFIABLE_FIELDS,
        REQUIRED_POLICY_BOOLEANS,
        SCHEMA_VERSION,
        SUMMARY_FIELDS,
        UNVERIFIABLE_FIELDS,
        ApiError,
        IncompleteError,
        _atomic_write,
        _parse_utc_timestamp,
        canonical_json,
        check_policy_invariants,
        classify_boolean,
        classify_contexts,
        classify_enforcement,
        classify_field,
        classify_reviews,
        compare,
        compare_summary,
        extract_fingerprint,
        extract_graphql_fingerprint,
        extract_summary_fingerprint,
        format_value,
        load_active_required_contexts,
        load_baseline,
        load_baseline_document,
        normalize_contexts,
        reconcile_summary_contexts,
        reconcile_with_required_contexts_config,
        report_unverifiable_fields,
        stable_baseline_bytes,
        validate_baseline,
        validate_bool,
        write_baseline,
        write_baseline_section,
    )


def _api_url(repo: str, branch: str, suffix: str = "") -> str:
    parts = repo.split("/", 1)
    if len(parts) != 2 or not all(parts):
        raise IncompleteError("--repo must have the form owner/repository")
    owner, name = parts
    return (
        f"https://api.github.com/repos/{owner}/{name}/branches/"
        f"{urllib.parse.quote(branch, safe='')}{suffix}"
    )


def _request_json(url: str, token: str, label: str) -> dict[str, Any]:
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "protection-fingerprint-ratchet",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read()
    except urllib.error.HTTPError as exc:
        exc.close()
        raise ApiError(
            f"GitHub {label} API HTTP {exc.code}: {exc.reason}", exc.code
        ) from exc
    except urllib.error.URLError as exc:
        raise ApiError(f"GitHub {label} API transport error: {exc.reason}") from exc
    try:
        payload = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise IncompleteError(
            f"GitHub {label} API returned invalid JSON: {exc}"
        ) from exc
    if not isinstance(payload, dict):
        raise IncompleteError(f"GitHub {label} API response must be a JSON object")
    return payload


def fetch_payload(repo: str, branch: str, token: str) -> dict[str, Any]:
    return _request_json(_api_url(repo, branch, "/protection"), token, "protection")


def fetch_summary_payload(repo: str, branch: str, token: str) -> dict[str, Any]:
    return _request_json(_api_url(repo, branch), token, "branch summary")


def fetch_graphql_payload(repo: str, branch: str, token: str) -> dict[str, Any]:
    parts = repo.split("/", 1)
    if len(parts) != 2 or not all(parts):
        raise IncompleteError("--repo must have the form owner/repository")
    if not token:
        raise IncompleteError("GITHUB_TOKEN is required for the GraphQL fallback")

    owner, name = parts
    query = """
query($owner: String!, $name: String!, $branch: String!) {
  repository(owner: $owner, name: $name) {
    ref(qualifiedName: $branch) {
      name
    }
    branchProtectionRules(first: 10) {
      nodes {
        pattern
        isAdminEnforced
        requiresStrictStatusChecks
        requiresStatusChecks
        requiresApprovingReviews
        requiresConversationResolution
        requiredStatusCheckContexts
      }
    }
  }
}
"""
    body = json.dumps(
        {
            "query": query,
            "variables": {
                "owner": owner,
                "name": name,
                "branch": branch,
            },
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "Authorization": f"bearer {token}",
            "User-Agent": "protection-fingerprint-ratchet",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            raw = response.read()
    except urllib.error.HTTPError as exc:
        exc.close()
        raise ApiError(
            f"GitHub GraphQL API HTTP {exc.code}: {exc.reason}", exc.code
        ) from exc
    except urllib.error.URLError as exc:
        raise ApiError(
            f"GitHub GraphQL API transport error: {exc.reason}"
        ) from exc

    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise IncompleteError(
            f"GitHub GraphQL API returned invalid JSON: {exc}"
        ) from exc
    if not isinstance(payload, dict):
        raise IncompleteError("GitHub GraphQL response must be a JSON object")
    errors = payload.get("errors")
    if errors:
        raise IncompleteError(f"GitHub GraphQL returned errors: {errors!r}")

    data = payload.get("data")
    if not isinstance(data, dict):
        raise IncompleteError("GitHub GraphQL data must be an object")
    repository = data.get("repository")
    if not isinstance(repository, dict):
        raise IncompleteError("GitHub GraphQL repository was not found")
    protection = repository.get("branchProtectionRules")
    if not isinstance(protection, dict):
        raise IncompleteError("GitHub GraphQL branchProtectionRules is missing")
    nodes = protection.get("nodes")
    if not isinstance(nodes, list):
        raise IncompleteError("GitHub GraphQL branchProtectionRules.nodes is invalid")

    matches = [
        node for node in nodes
        if isinstance(node, dict) and node.get("pattern") == branch
    ]
    if len(matches) != 1:
        raise IncompleteError(
            f"GraphQL branch protection rule for exact pattern {branch!r} "
            f"must resolve exactly once; found {len(matches)}"
        )
    return matches[0]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=DEFAULT_REPO)
    parser.add_argument("--branch", default=DEFAULT_BRANCH)
    parser.add_argument("--fingerprint", default=DEFAULT_FINGERPRINT)
    parser.add_argument(
        "--required-contexts",
        default=None,
        help=(
            "Required-context inventory path. In check mode it is compared against "
            "the baseline and the live endpoints; in --write mode the baseline write "
            "is refused when its contexts disagree with the active inventory."
        ),
    )
    parser.add_argument(
        "--endpoint", choices=("auto", "full", "summary"), default="auto"
    )
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--experiment-pr")
    parser.add_argument("--experiment-head")
    parser.add_argument("--experiment-run")
    parser.add_argument("--experiment-date")
    return parser


def _write_live_baseline(
    path: str | Path,
    endpoint: str,
    live: dict[str, Any],
    experiment: dict[str, str],
    repo: str,
    branch: str,
    token: str,
    summary_payload_fetcher: Callable[[str, str, str], dict[str, Any]],
    payload_fetcher: Callable[[str, str, str], dict[str, Any]],
    required_contexts_config: str | Path | None = None,
) -> None:
    """Write a section, creating a complete v4 baseline when the file is absent."""
    destination = Path(path)
    if destination.exists():
        section = "fingerprint" if endpoint == "full" else "summary_fingerprint"
        write_baseline_section(
            path, section, live, experiment, required_contexts_config
        )
        return

    # A schema-v4 baseline requires both independently sourced sections.
    # Never invent or infer the section not returned by the selected endpoint.
    if endpoint == "full":
        summary_payload = summary_payload_fetcher(repo, branch, token)
        summary_live = extract_summary_fingerprint(summary_payload)
        write_baseline(
            path, live, experiment, summary_live, required_contexts_config
        )
        return

    if not token:
        raise IncompleteError(
            "cannot create a complete schema-v4 baseline from the summary endpoint "
            "without a token that can read /protection"
        )
    full_payload = payload_fetcher(repo, branch, token)
    full_live = extract_fingerprint(full_payload)
    write_baseline(path, full_live, experiment, live, required_contexts_config)


def main(
    argv: list[str] | None = None,
    payload_fetcher: Callable[[str, str, str], dict[str, Any]] = fetch_payload,
    environ: dict[str, str] | None = None,
    summary_payload_fetcher: Callable[
        [str, str, str], dict[str, Any]
    ] = fetch_summary_payload,
    graphql_payload_fetcher: Callable[
        [str, str, str], dict[str, Any]
    ] = fetch_graphql_payload,
) -> int:
    args = build_parser().parse_args(argv)
    env = os.environ if environ is None else environ
    token = env.get("GITHUB_TOKEN", "").strip()

    experiment = {
        "pr": args.experiment_pr,
        "head": args.experiment_head,
        "run": args.experiment_run,
        "date": args.experiment_date,
    }
    if args.write and any(
        not isinstance(value, str) or not value.strip()
        for value in experiment.values()
    ):
        print(
            "INCOMPLETE: --write requires --experiment-pr, --experiment-head, "
            "--experiment-run, and --experiment-date",
            file=sys.stderr,
        )
        return 2

    try:
        # Resolve the requested endpoint and fetch/validate its live payload before
        # touching the baseline. This keeps HTTP status semantics observable even
        # when the baseline path is absent or unreadable.
        endpoint = args.endpoint
        degraded = False
        live_full: dict[str, Any] | None = None
        live_summary: dict[str, Any] | None = None
        selected_endpoint: str
        graphql_source = False

        if endpoint == "full":
            if not token:
                raise ApiError("GITHUB_TOKEN is required for --endpoint full")
            full_payload = payload_fetcher(args.repo, args.branch, token)
            live_full = extract_fingerprint(full_payload)
            selected_endpoint = "full"

        elif endpoint == "summary":
            summary_payload = summary_payload_fetcher(args.repo, args.branch, token)
            live_summary = extract_summary_fingerprint(summary_payload)
            selected_endpoint = "summary"

        else:
            # auto: try the complete endpoint first; auth/visibility errors degrade.
            # HTTP 429 also degrades: REST quota is exhausted, while GraphQL uses
            # an independent rate-limit bucket.
            try:
                full_payload = payload_fetcher(args.repo, args.branch, token)
            except ApiError as exc:
                if exc.status not in FALLBACK_HTTP_STATUSES:
                    raise
                degraded = True
                if exc.status in (403, 429):
                    print(
                        f"REST_QUOTA_EXHAUSTED: /protection returned HTTP {exc.status}"
                    )
                else:
                    print(
                        f"REST_DEGRADED: /protection returned HTTP {exc.status}"
                    )
                print(
                    f"DEGRADED: /protection returned HTTP {exc.status}; "
                    "attempting GraphQL before the branch summary endpoint."
                )
                try:
                    graphql_node = graphql_payload_fetcher(
                        args.repo, args.branch, token
                    )
                    live_full = extract_graphql_fingerprint(graphql_node)
                    graphql_source = True
                    selected_endpoint = "full"
                    print("PROTECTION SOURCE: GraphQL branchProtectionRules")
                except (ApiError, IncompleteError) as graphql_exc:
                    print(
                        f"GRAPHQL_DEGRADED: {graphql_exc}; "
                        "using the branch summary endpoint."
                    )
                    summary_payload = summary_payload_fetcher(
                        args.repo, args.branch, token
                    )
                    live_summary = extract_summary_fingerprint(summary_payload)
                    selected_endpoint = "summary"
            else:
                live_full = extract_fingerprint(full_payload)
                selected_endpoint = "full"

        # A write to a missing path is allowed. The first baseline still must be
        # schema v4 complete: both endpoint sections must have been observed.
        if args.write:
            if selected_endpoint != "full" or graphql_source:
                report_unverifiable_fields()
                print(
                    "INCOMPLETE: refusing to write a partial baseline "
                    "without a successful full /protection response.",
                    file=sys.stderr,
                )
                return 2

            _write_live_baseline(
                args.fingerprint,
                selected_endpoint,
                live_full,
                experiment,
                args.repo,
                args.branch,
                token,
                summary_payload_fetcher,
                payload_fetcher,
                # Write-time cross-file gate: the baseline mirror must agree with
                # the config that owns the list. Absent config is INCOMPLETE.
                args.required_contexts or DEFAULT_REQUIRED_CONTEXTS_CONFIG,
            )
            if selected_endpoint == "full":
                print(
                    f"PROTECTION FINGERPRINT: full baseline written ({args.fingerprint})"
                )
            elif degraded:
                print(
                    f"PROTECTION FINGERPRINT: degraded summary baseline written ({args.fingerprint})"
                )
            else:
                print(
                    f"PROTECTION FINGERPRINT: summary baseline written ({args.fingerprint})"
                )
            return 0

        # Comparisons require the complete, validated v4 baseline. Read it only
        # after the live endpoint has been resolved and its payload validated.
        baseline = load_baseline_document(args.fingerprint)

        if selected_endpoint == "full":
            assert live_full is not None
            inventory_contexts = None
            if args.required_contexts is not None:
                inventory_contexts = load_active_required_contexts(
                    args.required_contexts
                )
            if graphql_source:
                unverifiable = frozenset(
                    set(FINGERPRINT_FIELDS) - set(GRAPHQL_VERIFIABLE_FIELDS)
                )
                _, loosened, _ = compare(
                    baseline["fingerprint"], live_full, unverifiable
                )
            else:
                _, loosened, _ = compare(baseline["fingerprint"], live_full)
            violations = check_policy_invariants(
                baseline["fingerprint"], live_full, inventory_contexts
            )
            for violation in violations:
                print(violation)
            return 1 if loosened or violations else 0

        assert live_summary is not None
        compare_summary(
            baseline["summary_fingerprint"], live_summary, degraded
        )
        return 2

    except ApiError as exc:
        print(f"INCOMPLETE: {exc}", file=sys.stderr)
        report_unverifiable_fields(FINGERPRINT_FIELDS)
        return 2
    except IncompleteError as exc:
        print(f"INCOMPLETE: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"INCOMPLETE: unexpected checker error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
