"""Shared helpers and base TestCase for Session Evidence Gate tests."""

import contextlib
import hashlib
import io
import os
import re
import tempfile
import unittest
from datetime import timedelta
from unittest import mock

from scripts.governance.session_evidence import validate
from tests.session_evidence import support
from tests.session_evidence.support import (
    EFFECTIVE_AT,
    EVIDENCE_A,
    EVIDENCE_B,
    EVIDENCE_TEXT_A,
    HEAD_SHA,
    ISSUE_BODY_NO,
    ISSUE_BODY_UNDECLARED,
    ISSUE_BODY_YES,
    MANIFEST,
    PROMPT_A,
    PROMPT_B,
    PROMPT_BYTES_A,
    PROMPT_BYTES_B,
    REPOSITORY,
    issue_url,
    make_blob,
    make_entry,
    make_manifest,
    make_pr_body,
    make_valid_world,
)

def run_validator():
    return validate.main([])


def assert_missing(test_case, output):
    test_case.assertTrue(
        output.startswith("MISSING:") or "MISSING:" in output
    )


TEMPLATE_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    ".github",
    "PULL_REQUEST_TEMPLATE.md",
)

ISSUE_TEMPLATE_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    ".github",
    "ISSUE_TEMPLATE",
    "session-evidence.md",
)


def fill_pull_request_template(number, refs):
    """Fill the repository's own PR template, adding nothing to it.

    Every value replaces the text the template already leaves after its own
    label, and the per-Issue row replaces the template's placeholder row.
    """
    with open(TEMPLATE_PATH, encoding="utf-8") as handle:
        lines = handle.read().splitlines()

    values = {
        "Work Item ID": "AID-2026-001",
        "Related issue(s)": f"#{number}",
        "AI-assisted work": "YES",
        "Session evidence reference(s)": refs[0],
    }

    for index, line in enumerate(lines):
        match = re.match(r"- ([^:]+):", line)
        if match and match.group(1).strip() in values:
            label = match.group(1).strip()
            lines[index] = f"- {label}: {values[label]}"
            continue

        if line.strip().startswith("| #NNN |"):
            lines[index] = f"| #{number} | YES | {refs[0]} |"

    return "\n".join(lines) + "\n"


def make_context(world):
    pr = world["pr"]
    issue = world["issue"]
    tree = world["git_tree"]

    issue_created_at = validate._parse_api_timestamp(
        issue["created_at"],
        f"Issue #{issue['number']}",
    )

    return validate.ValidationContext(
        repo=REPOSITORY,
        pr_number=101,
        pr=pr,
        body=pr["body"],
        head_sha=HEAD_SHA,
        tree=tree,
        tree_by_path=validate._tree_index(tree),
        effective_at=validate.parse_utc_timestamp(EFFECTIVE_AT),
        issues={
            issue["number"]: validate.IssueRecord(
                number=issue["number"],
                url=issue["html_url"],
                created_at=issue_created_at,
                body=issue["body"],
                is_historical=(
                    issue_created_at
                    < validate.parse_utc_timestamp(EFFECTIVE_AT)
                ),
            )
        },
        pr_created_at=validate._parse_api_timestamp(
            pr["created_at"],
            "PR #101",
        ),
    )


def _install_text(world, path, text):
    blob = make_blob(path, text)
    world["git_tree"] = [
        item for item in world["git_tree"] if item["path"] != path
    ] + [
        {key: value for key, value in blob.items() if key != "_raw"}
    ]
    world["raw_by_sha"][blob["sha"]] = blob["_raw"]
    previous = world["blob_text"]
    world["blob_text"] = lambda repo, sha, p: (
        text if p == path else previous(repo, sha, p)
    )


def _install_manifest_text(world, manifest_text):
    _install_text(world, MANIFEST, manifest_text)


def _install_evidence_text(world, evidence_text):
    _install_text(world, EVIDENCE_A, evidence_text)


def _legacy_manifest_text():
    return f"""implementing_ai_session: "session-a"
executed_prompt_snapshot_file: "{PROMPT_A}"
executed_prompt_sha256: "{hashlib.sha256(PROMPT_BYTES_A).hexdigest()}"
executed_prompt_bytes: {len(PROMPT_BYTES_A)}
executed_prompt_provenance: "VERIFIED"
session_reference_status: "RECORDED"
session_evidence_ref: "{EVIDENCE_A}"
"""


class SessionEvidenceValidatorTestBase(unittest.TestCase):
    def setUp(self):
        self.environment = mock.patch.dict(
            os.environ,
            {
                "AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC": EFFECTIVE_AT,
                "GITHUB_TOKEN": "offline-test-token",
                "GITHUB_REPOSITORY": REPOSITORY,
                "PR_NUMBER": "101",
            },
            clear=False,
        )
        self.environment.start()
        self.addCleanup(self.environment.stop)
        os.environ.pop("GITHUB_STEP_SUMMARY", None)

    def patch_validate(self, name, value):
        patcher = mock.patch.object(validate, name, value)
        patcher.start()
        self.addCleanup(patcher.stop)

    def install_world(self, world):
        self.patch_validate("gh_api", world["api"])
        self.patch_validate("gh_graphql", world["graphql"])
        self.patch_validate("gh_tree", world["tree"])
        self.patch_validate("gh_blob_text", world["blob_text"])
        return world

    def make_valid_world(self, **kwargs):
        world = make_valid_world(**kwargs)
        self.install_world(world)
        return world

    def capture_validator(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = run_validator()
        return result, output.getvalue()

    def temporary_directory(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        return directory.name
