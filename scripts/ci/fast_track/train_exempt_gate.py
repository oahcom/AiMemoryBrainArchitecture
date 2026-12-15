from __future__ import annotations

import argparse
from collections import OrderedDict
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
from typing import Any, Sequence

if __package__ in (None, ""):
    _REPO_ROOT = Path(__file__).resolve().parents[3]
    if str(_REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(_REPO_ROOT))

from scripts.ci.fast_track.train_commit_verifier import (
    CommitVerificationResult,
    DEFAULT_CONTROLLED_AUTOMERGE_ACTOR_ID,
    REASON_VERIFIED,
    SubprocessGitClient,
    TrainCommitVerifier,
    TrainVerificationIncompleteError,
)

DECISION_SKIP = "TRAIN_OWNER_REVIEW_SKIPPED"
DECISION_STRICT = "TRAIN_STRICT_OWNER_REVIEW_REQUIRED"


@dataclass(frozen=True)
class PullRequestGateDecision:
    pr_number: int | None
    commit_shas: tuple[str, ...]
    decision: str
    reason_code: str
    detail: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "pr_number": self.pr_number,
            "commit_shas": list(self.commit_shas),
            "decision": self.decision,
            "reason_code": self.reason_code,
            "detail": self.detail,
        }


@dataclass(frozen=True)
class ReleaseTrainFastTrackManifest:
    base_ref: str
    head_ref: str
    target_branch: str
    generated_at: str
    total_commits: int
    total_prs: int
    skipped_pr_count: int
    strict_pr_count: int
    requires_strict_owner_review: bool
    pr_decisions: tuple[PullRequestGateDecision, ...]
    commit_results: tuple[CommitVerificationResult, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "base_ref": self.base_ref,
            "head_ref": self.head_ref,
            "target_branch": self.target_branch,
            "generated_at": self.generated_at,
            "total_commits": self.total_commits,
            "total_prs": self.total_prs,
            "skipped_pr_count": self.skipped_pr_count,
            "strict_pr_count": self.strict_pr_count,
            "requires_strict_owner_review": self.requires_strict_owner_review,
            "pr_decisions": [d.to_dict() for d in self.pr_decisions],
            "commit_results": [c.to_dict() for c in self.commit_results],
        }

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)


def build_release_train_manifest(
    base_ref: str,
    head_ref: str,
    target_branch: str,
    commit_results: Sequence[CommitVerificationResult],
    generated_at: str | None = None,
) -> ReleaseTrainFastTrackManifest:
    grouped_by_pr: OrderedDict[int, list[CommitVerificationResult]] = OrderedDict()
    unbound_commits: list[CommitVerificationResult] = []

    for result in commit_results:
        if result.pr_number is None:
            unbound_commits.append(result)
        else:
            grouped_by_pr.setdefault(result.pr_number, []).append(result)

    decisions: list[PullRequestGateDecision] = []

    for pr_number, results in grouped_by_pr.items():
        commit_shas = tuple(r.commit_sha for r in results)
        failing = [r for r in results if not r.verified]
        if not failing:
            decisions.append(
                PullRequestGateDecision(
                    pr_number=pr_number,
                    commit_shas=commit_shas,
                    decision=DECISION_SKIP,
                    reason_code=REASON_VERIFIED,
                    detail=results[0].detail,
                )
            )
        else:
            first_failure = failing[0]
            decisions.append(
                PullRequestGateDecision(
                    pr_number=pr_number,
                    commit_shas=commit_shas,
                    decision=DECISION_STRICT,
                    reason_code=first_failure.reason_code,
                    detail=first_failure.detail,
                )
            )

    for unbound in unbound_commits:
        decisions.append(
            PullRequestGateDecision(
                pr_number=None,
                commit_shas=(unbound.commit_sha,),
                decision=DECISION_STRICT,
                reason_code=unbound.reason_code,
                detail=unbound.detail,
            )
        )

    skipped_count = sum(1 for d in decisions if d.decision == DECISION_SKIP)
    strict_count = sum(1 for d in decisions if d.decision == DECISION_STRICT)
    timestamp = generated_at or datetime.now(timezone.utc).isoformat()

    return ReleaseTrainFastTrackManifest(
        base_ref=base_ref,
        head_ref=head_ref,
        target_branch=target_branch,
        generated_at=timestamp,
        total_commits=len(commit_results),
        total_prs=len(grouped_by_pr),
        skipped_pr_count=skipped_count,
        strict_pr_count=strict_count,
        requires_strict_owner_review=strict_count > 0,
        pr_decisions=tuple(decisions),
        commit_results=tuple(commit_results),
    )


class TrainExemptGate:
    """Produces the release train fast-track audit manifest with fail-closed fallback."""

    def __init__(self, verifier: TrainCommitVerifier) -> None:
        self.verifier = verifier

    def evaluate_train(
        self, base_ref: str, head_ref: str, target_branch: str
    ) -> ReleaseTrainFastTrackManifest:
        commit_results = self.verifier.verify_train(base_ref, head_ref, target_branch)
        return build_release_train_manifest(
            base_ref=base_ref,
            head_ref=head_ref,
            target_branch=target_branch,
            commit_results=commit_results,
        )


def _write_github_output(path: str, manifest: ReleaseTrainFastTrackManifest) -> None:
    lines = [
        f"total_commits={manifest.total_commits}",
        f"total_prs={manifest.total_prs}",
        f"skipped_pr_count={manifest.skipped_pr_count}",
        f"strict_pr_count={manifest.strict_pr_count}",
        f"requires_strict_owner_review={'true' if manifest.requires_strict_owner_review else 'false'}",
    ]
    with open(path, "a", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Verify release train commits and emit ReleaseTrainFastTrackManifest."
    )
    parser.add_argument("--base-ref", default="origin/main", help="Base git ref (default: origin/main)")
    parser.add_argument("--head-ref", required=True, help="Head git ref of the release train")
    parser.add_argument(
        "--target-branch",
        default="",
        help="Logical release branch name (e.g. release/2026-12-11). Defaults to --head-ref.",
    )
    parser.add_argument("--repo-dir", default=".", help="Git repository root directory")
    parser.add_argument(
        "--github-repo",
        default=os.environ.get("GITHUB_REPOSITORY", ""),
        help="GitHub repository slug (owner/name)",
    )
    parser.add_argument(
        "--actor-id",
        default=DEFAULT_CONTROLLED_AUTOMERGE_ACTOR_ID,
        help="Expected CONTROLLED_AUTOMERGE_ACTOR_ID",
    )
    parser.add_argument("--output-json", default="", help="Optional path to write manifest JSON")
    parser.add_argument(
        "--github-output",
        default=os.environ.get("GITHUB_OUTPUT", ""),
        help="Optional GITHUB_OUTPUT file path",
    )
    parser.add_argument(
        "--fail-on-strict",
        action="store_true",
        help="Explicitly fail closed (exit non-zero) if any PR requires strict owner review (default behavior).",
    )
    parser.add_argument(
        "--report-only",
        action="store_true",
        help="Emit manifest and exit 0 even when strict owner review is required.",
    )

    args = parser.parse_args(argv)
    if args.fail_on_strict and args.report_only:
        parser.error("--fail-on-strict and --report-only are mutually exclusive.")
    target_branch = args.target_branch or args.head_ref
    if target_branch.startswith("origin/"):
        target_branch = target_branch[len("origin/") :]

    hmac_secret = os.environ.get("FAST_TRACK_HMAC_SECRET", "")
    git_client = SubprocessGitClient(repo_dir=args.repo_dir, github_repo=args.github_repo)
    verifier = TrainCommitVerifier(
        git_client=git_client,
        hmac_secret=hmac_secret,
        controlled_automerge_actor_id=args.actor_id,
        expected_repo=args.github_repo,
    )
    gate = TrainExemptGate(verifier=verifier)
    try:
        manifest = gate.evaluate_train(
            base_ref=args.base_ref,
            head_ref=args.head_ref,
            target_branch=target_branch,
        )
    except TrainVerificationIncompleteError as exc:
        print(
            json.dumps(
                {
                    "status": "INCOMPLETE",
                    "code": exc.code,
                    "error": str(exc),
                },
                sort_keys=True,
            ),
            file=sys.stderr,
        )
        return 2

    manifest_json = manifest.to_json()
    if args.output_json:
        out_path = Path(args.output_json)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(manifest_json + "\n", encoding="utf-8")

    if args.github_output:
        _write_github_output(args.github_output, manifest)

    print(manifest_json)
    if manifest.requires_strict_owner_review and not args.report_only:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
