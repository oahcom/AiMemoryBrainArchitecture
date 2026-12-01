#!/usr/bin/env python3
"""Update test references after Pillar C workflow consolidation."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]

REPLACEMENTS = {
    "tests/session_evidence/test_validate.py": (
        ".github/workflows/session-evidence.yml",
        ".github/workflows/architecture-consistency.yml",
    ),
    "scripts/check_session_evidence_workflow_shape.py": (
        ".github/workflows/session-evidence.yml",
        ".github/workflows/architecture-consistency.yml",
    ),
    "scripts/test_check_session_evidence_workflow_shape.py": (
        ".github/workflows/session-evidence.yml",
        ".github/workflows/architecture-consistency.yml",
    ),
    "scripts/ci/test_claim_work_item_id.py": (
        ".github/workflows/work-item-id-claim.yml",
        ".github/workflows/architecture-consistency.yml",
    ),
}

WORKFLOW = ".github/workflows/architecture-consistency.yml"
EFFECTIVE_AT = '  AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC: "2026-12-01T00:00:00Z"'


def update_references():
    for filename, (old, new) in REPLACEMENTS.items():
        path = ROOT / filename
        if not path.is_file():
            continue
        content = path.read_text(encoding="utf-8")
        updated = content.replace(old, new)
        if updated != content:
            path.write_text(updated, encoding="utf-8")
            print(f"Updated references: {filename}")


def update_workflow():
    path = ROOT / WORKFLOW
    content = path.read_text(encoding="utf-8")
    if "AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC:" not in content:
        content = content.replace(
            "permissions:\n  contents: read\n",
            f"permissions:\n  contents: read\n\nenv:\n{EFFECTIVE_AT}\n",
            1,
        )
    if "check_work_item_claims.py" not in content:
        content = content.replace(
            "          python3 scripts/ci/test_claim_work_item_id.py\n",
            "          python3 scripts/ci/test_claim_work_item_id.py\n"
            "          git fetch origin '+refs/heads/aid-claims/*:refs/remotes/origin/aid-claims/*'\n"
            "          python3 scripts/ci/check_work_item_claims.py --base-ref \"refs/remotes/origin/${GITHUB_BASE_REF:-main}\" --head-ref \"${GITHUB_SHA}\" --pull-request \"${PR_NUMBER:-0}\" --repository \"${GITHUB_REPOSITORY}\"\n",
            1,
        )
    path.write_text(content, encoding="utf-8")
    print(f"Updated workflow: {WORKFLOW}")


def main():
    update_references()
    update_workflow()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
