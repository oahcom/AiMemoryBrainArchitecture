"""Automated acceptance and adversarial tests for the Session Evidence Gate."""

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


class SessionEvidenceValidatorTests(unittest.TestCase):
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

    def test_valid_single_issue_single_session(self):
        self.make_valid_world()
        self.assertEqual(run_validator(), 0)

    def test_blob_content_wrapped_by_the_api_still_decodes(self):
        # The REST API returns base64 wrapped at 60 characters. The fixtures
        # did not, so a validator that rejected the newlines passed every test
        # and failed on the first real pull request. This test is the only one
        # that hands the validator the payload shape the API actually sends.
        world = make_valid_world()
        raw_api = world["api"]

        def wrapped(path):
            payload = raw_api(path)
            content = payload.get("content")
            if not content:
                return payload
            return {
                **payload,
                "content": "\n".join(
                    content[at:at + 60]
                    for at in range(0, len(content), 60)
                ) + "\n",
            }

        self.patch_validate("gh_api", wrapped)
        self.patch_validate("gh_tree", world["tree"])
        self.patch_validate("gh_blob_text", world["blob_text"])
        self.assertEqual(run_validator(), 0)

    def test_multiple_sessions_same_issue(self):
        entries = [make_entry(101, "a"), make_entry(101, "b")]
        refs = [EVIDENCE_A, EVIDENCE_B]
        body = make_pr_body(refs=refs, issue_refs=refs)
        world = make_valid_world(entries=entries, pr_body=body)
        self.install_world(world)
        self.assertEqual(run_validator(), 0)

    def test_multiple_issues_and_multiple_sessions(self):
        entries = [make_entry(101, "a"), make_entry(102, "b")]
        body = f"""- Work Item ID: AID-2026-001

## Related issue(s)

#101, #102

## AI-assisted work

YES

## Session evidence reference(s)

{EVIDENCE_A}
{EVIDENCE_B}

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
| --- | --- | --- |
| {issue_url(101)} | YES | {EVIDENCE_A} |
| {issue_url(102)} | YES | {EVIDENCE_B} |
"""
        world = make_valid_world(entries=entries, pr_body=body)
        original_api = world["api"]

        def api(path):
            if path == f"/repos/{REPOSITORY}/issues/102":
                return {
                    "number": 102,
                    "html_url": issue_url(102),
                    "created_at": "2031-01-02T00:00:00Z",
                    "body": f"""AI-assisted work: YES

Session evidence reference(s):
{EVIDENCE_B}
""",
                }
            return original_api(path)

        self.install_world(world)
        self.patch_validate("gh_api", api)
        self.assertEqual(run_validator(), 0)

    def test_multi_line_related_issues_are_all_parsed(self):
        body = f"""## Related issue(s)

{issue_url(101)}
{issue_url(102)}
"""
        self.assertEqual(
            validate.parse_related_issues(body, REPOSITORY),
            [101, 102],
        )

    def test_related_field_with_unresolved_issues_raises_the_precondition(self):
        # Issue #1076: the defence that was supposed to protect the #1003
        # guard compared parse_related_issues(ctx.body) against ctx.issues,
        # and both come from the identical pr["body"] string, so it was
        # X != X and could not fire. This pins a precondition that compares
        # a fact the body carries (a non-empty Related field) against a
        # fact the loader resolved (an empty Issue map). No black-box input
        # reaches it -- _load_context either fills the map or raises -- so
        # it is exercised here the way check_06 is: handed the context
        # directly. Deleting the precondition makes exactly this test red.
        ctx = make_context(self.make_valid_world())
        self.assertIsNotNone(
            validate._extract_field(ctx.body, "Related issue(s)")
        )
        ctx.issues.clear()
        with self.assertRaises(validate.ValidationError) as caught:
            validate._run_checks(ctx)
        self.assertIn(
            "declared Related issue(s) were not resolved",
            str(caught.exception),
        )

    def test_a_second_evidence_path_is_not_silently_dropped(self):
        # Every reference has to be validated one by one. While the field
        # value was its first line only, the second path never reached a
        # check, so a declared file that does not exist passed the gate.
        missing = "14-ai-development/work-items/AID-2026-099/does-not-exist.md"
        body = f"""- Work Item ID: AID-2026-001

## Related issue(s)

#101

## AI-assisted work

YES

## Session evidence reference(s)

{EVIDENCE_A}
{missing}

## Per-Issue AI session evidence

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
| --- | --- | --- |
| {issue_url(101)} | YES | {EVIDENCE_A} |
"""
        world = make_valid_world(pr_body=body)
        self.install_world(world)
        result, output = self.capture_validator()
        self.assertEqual(result, 1, output)
        self.assertIn(missing, output)

    def test_multi_line_status_field_is_rejected(self):
        with self.assertRaises(validate.ValidationError):
            validate._parse_status(
                validate._extract_field(
                    "## AI-assisted work\n\nYES\nNO\n",
                    "AI-assisted work",
                ),
                "test",
            )

    def test_an_empty_field_does_not_absorb_the_next_bullet_field(self):
        # The template stacks its fields as consecutive bullets with no
        # heading between them. An empty field must stop at the next label,
        # or it would read an Issue URL out of a field the author filled in
        # for another purpose and link an Issue this slot never declared.
        body = "\n".join(
            [
                "- Related issue(s):",
                "- AI-assisted work: NO",
                f"- Related PR(s): {issue_url(101)}",
            ]
        )
        with self.assertRaises(validate.ValidationError):
            validate.parse_related_issues(body, REPOSITORY)

    def test_rejects_noncanonical_paths(self):
        # Retain the original traversal and malformed-path coverage.
        paths = [
            "../escape.md",
            "14-ai-development/../escape.md",
            "14-ai-development//evidence.md",
            "14-ai-development/./evidence.md",
            "14-ai-development//work-items/a.md",
            "javascript:alert(1)",
        ]
        for path in paths:
            with self.subTest(path=path):
                with self.assertRaises(validate.ValidationError):
                    validate.validate_canonical_evidence_path(
                        path, "test path"
                    )

        # Assert the specific guard responsible for each of these cases.
        cases = [
            ("/absolute/evidence.md", "absolute path is forbidden"),
            ("//absolute/evidence.md", "absolute path is forbidden"),
            (
                r"14-ai-development\work-items\evidence.md",
                "backslash is forbidden",
            ),
            (
                "https://example.com/evidence.md",
                "URL scheme is forbidden",
            ),
            ("%2e%2e/escape.md", "percent encoding is forbidden"),
            ("  leading-space.md", "surrounding whitespace"),
        ]
        for path, reason in cases:
            with self.subTest(path=path, expected_reason=reason):
                with self.assertRaises(validate.ValidationError) as caught:
                    validate.validate_canonical_evidence_path(
                        path, "test path"
                    )
                self.assertIn(reason, str(caught.exception))

    def test_rejects_case_mismatched_path(self):
        world = make_valid_world()
        body = make_pr_body(
            refs=[
                "14-ai-development/work-items/AID-2026-001/"
                "evidence/SESSION-A.md"
            ]
        )
        world["pr"]["body"] = body
        world["issue"]["body"] = ISSUE_BODY_YES
        self.install_world(world)
        self.assertNotEqual(run_validator(), 0)

    def test_rejects_directory_symlink_and_submodule(self):
        for mode, kind, reason in (
            ("040000", "tree", "target is not a Git blob"),
            ("120000", "blob", "target is not a regular file"),
            ("160000", "commit", "target is not a Git blob"),
        ):
            with self.subTest(mode=mode, kind=kind):
                world = make_valid_world()
                item = next(
                    item for item in world["git_tree"]
                    if item["path"] == EVIDENCE_A
                )
                item["mode"] = mode
                item["type"] = kind
                self.install_world(world)
                result, output = self.capture_validator()
                self.assertNotEqual(result, 0)
                self.assertIn(reason, output)

    def test_rejects_empty_file(self):
        world = make_valid_world()
        item = next(
            item for item in world["git_tree"]
            if item["path"] == EVIDENCE_A
        )
        item["size"] = 0
        self.install_world(world)
        self.assertNotEqual(run_validator(), 0)

    def test_rejects_nonexistent_issue(self):
        world = make_valid_world()
        original_api = world["api"]

        def api(path):
            if path == f"/repos/{REPOSITORY}/issues/101":
                raise validate.ValidationError("HTTP 404 Not Found")
            return original_api(path)

        self.install_world(world)
        self.patch_validate("gh_api", api)
        self.assertNotEqual(run_validator(), 0)

    def test_rejects_missing_pr_fields(self):
        world = make_valid_world(pr_body="Related issue(s): #101")
        self.install_world(world)
        self.assertNotEqual(run_validator(), 0)

    def test_rejects_missing_post_policy_issue_declaration(self):
        world = make_valid_world(issue_body=ISSUE_BODY_UNDECLARED)
        self.install_world(world)
        result, output = self.capture_validator()
        self.assertNotEqual(result, 0)
        self.assertIn("MISSING:", output)
        self.assertIn("Issue #101", output)

    def test_historical_issue_outputs_not_applicable_and_success(self):
        world = make_valid_world(
            issue_created="2020-01-01T00:00:00Z",
            issue_body=ISSUE_BODY_UNDECLARED,
            pr_body="""## Related issue(s)

#101

## AI-assisted work

NO

## Session evidence reference(s)

N/A

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
| --- | --- | --- |
| https://github.com/oahcom/AiMemoryBrainArchitecture/issues/101 | LEGACY_UNDECLARED | N/A |
""",
        )
        self.install_world(world)
        summary = os.path.join(self.temporary_directory(), "summary.md")
        with mock.patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": summary}):
            result, output = self.capture_validator()
        expected = (
            f"AI-SESSION-EVIDENCE: NOT_APPLICABLE "
            f"(linked issue #101 predates {EFFECTIVE_AT})"
        )
        self.assertEqual(result, 0)
        self.assertIn(expected, output)
        with open(summary, encoding="utf-8") as summary_file:
            # The verdict remains the first line; NOT_APPLICABLE carries no
            # additional boundary note.
            self.assertEqual(summary_file.read().splitlines()[0], expected)
        self.assertNotIn("skipped", output.lower())
        self.assertNotIn("neutral", output.lower())

    def test_entry_may_attribute_evidence_to_a_legacy_undeclared_issue(self):
        # A pre-policy Issue has no declaration by definition, so its row is
        # LEGACY_UNDECLARED. Naming it in issue_refs says which Issue this
        # session's work belongs to, not that AI was used on that Issue --
        # the specification keeps those two facts independent.
        body = f"""- Work Item ID: AID-2026-001

## Related issue(s)

#101

## AI-assisted work

YES

## Session evidence reference(s)

{EVIDENCE_A}

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
| --- | --- | --- |
| {issue_url(101)} | LEGACY_UNDECLARED | N/A |
"""
        world = make_valid_world(
            issue_created="2020-01-01T00:00:00Z",
            issue_body=ISSUE_BODY_UNDECLARED,
            pr_body=body,
        )
        self.install_world(world)
        self.assertEqual(run_validator(), 0)

    def test_pre_effective_undeclared_pr_fails(self):
        # #1026 exempted a silent pre-effective PR. That exemption was the
        # fail-open hole: a body carrying neither field was read as "no AI
        # work". #1275, #1266 and #1220 passed that way.
        world = make_valid_world(
            issue_created="2020-01-01T00:00:00Z",
            issue_body=ISSUE_BODY_UNDECLARED,
            pr_body="Related issue(s): #101\n",
        )
        self.install_world(world)
        result, output = self.capture_validator()
        self.assertEqual(result, 1)
        self.assertIn("PR: missing AI-assisted work declaration", output)
        self.assertNotIn("NOT_APPLICABLE", output)

    def test_pr_opened_before_the_effective_time_without_a_declaration_fails(
        self,
    ):
        # The PR's own opening date no longer buys silence. It used to:
        # this world returned NOT_APPLICABLE with exit 0.
        world = make_valid_world(
            pr_created="2020-06-01T00:00:00Z",
            issue_created="2020-01-01T00:00:00Z",
            issue_body=ISSUE_BODY_UNDECLARED,
            pr_body="Related issue(s): #101\n",
        )
        self.install_world(world)
        result, output = self.capture_validator()
        self.assertEqual(result, 1)
        self.assertIn("PR: missing AI-assisted work declaration", output)

    def test_declared_no_with_na_references_passes(self):
        # NO is a declaration, not silence: it passes with N/A references.
        world = make_valid_world(
            pr_created="2020-06-01T00:00:00Z",
            issue_created="2020-01-01T00:00:00Z",
            issue_body=ISSUE_BODY_UNDECLARED,
            pr_body=make_pr_body(
                status="NO",
                refs=[],
                issue_status="LEGACY_UNDECLARED",
                issue_refs=[],
            ),
        )
        self.install_world(world)
        result, output = self.capture_validator()
        self.assertEqual(result, 0, output)

    def test_declared_yes_with_a_real_path_passes(self):
        world = make_valid_world()
        self.install_world(world)
        result, output = self.capture_validator()
        self.assertEqual(result, 0, output)

    def test_pr_opened_after_the_effective_time_without_a_declaration_fails(
        self,
    ):
        # Same silent body, same historical Issue, but the PR itself was
        # opened after the effective time. Without the Pr-date conjunct
        # this world returns NOT_APPLICABLE and the declaration
        # requirement becomes opt-in by silence.
        world = make_valid_world(
            pr_created="2100-01-01T00:00:00Z",
            issue_created="2020-01-01T00:00:00Z",
            issue_body=ISSUE_BODY_UNDECLARED,
            pr_body="Related issue(s): #101\n",
        )
        self.install_world(world)
        result, output = self.capture_validator()
        self.assertEqual(result, 1)
        self.assertNotIn("NOT_APPLICABLE", output)
        self.assertIn("PR: missing AI-assisted work declaration", output)

    def test_pre_effective_pr_with_post_effective_issue_requires_declaration(
        self,
    ):
        # One linked Issue postdates the effective time, so the exemption
        # does not apply and the missing declaration must still fail. This
        # is what stops the #1026 fix from becoming a blanket skip.
        entries = [make_entry(101, "a"), make_entry(102, "b")]
        world = make_valid_world(
            entries=entries,
            issue_created="2020-01-01T00:00:00Z",
            issue_body=ISSUE_BODY_UNDECLARED,
            pr_body="Related issue(s): #101, #102\n",
        )
        original_api = world["api"]

        def api(path):
            if path == f"/repos/{REPOSITORY}/issues/102":
                return {
                    "number": 102,
                    "html_url": issue_url(102),
                    "created_at": "2100-01-01T00:00:00Z",
                    "body": ISSUE_BODY_UNDECLARED,
                }
            return original_api(path)

        self.install_world(world)
        self.patch_validate("gh_api", api)
        result, output = self.capture_validator()
        self.assertEqual(result, 1)
        self.assertIn(
            "PR: missing AI-assisted work declaration",
            output,
        )

    def test_pre_effective_pr_volunteered_yes_with_missing_evidence_fails(
        self,
    ):
        # A pre-effective PR that volunteers a YES declaration is not
        # exempt: it must still prove the reference exists. Skipping the
        # body checks for every pre-effective PR would let this pass.
        # The Issue is historical and undeclared, so the guard is True and
        # an unconditional early exit would return 0 here.
        missing = (
            "14-ai-development/work-items/AID-2026-001/"
            "evidence/session-missing.md"
        )
        body = f"""## Work Item ID

AID-2026-001

## Related issue(s)

#101

## AI-assisted work

YES

## Session evidence reference(s)

{missing}

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
| --- | --- | --- |
| {issue_url(101)} | LEGACY_UNDECLARED | N/A |
"""
        world = make_valid_world(
            issue_created="2020-01-01T00:00:00Z",
            issue_body=ISSUE_BODY_UNDECLARED,
            pr_body=body,
        )
        self.install_world(world)
        result, output = self.capture_validator()
        self.assertEqual(result, 1)
        self.assertIn(
            "path does not exist in PR Head Git tree",
            output,
        )

    def test_pre_effective_pr_volunteered_yes_with_valid_evidence_is_not_applicable(
        self,
    ):
        # The declared case must keep its old behaviour: the declaration is
        # still validated, then the historical verdict is returned. The
        # verdict string is pinned here; the sibling test above pins only
        # the exit code for the same world.
        body = f"""## Work Item ID

AID-2026-001

## Related issue(s)

#101

## AI-assisted work

YES

## Session evidence reference(s)

{EVIDENCE_A}

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
| --- | --- | --- |
| {issue_url(101)} | LEGACY_UNDECLARED | N/A |
"""
        world = make_valid_world(
            issue_created="2020-01-01T00:00:00Z",
            issue_body=ISSUE_BODY_UNDECLARED,
            pr_body=body,
        )
        self.install_world(world)
        result, output = self.capture_validator()
        self.assertEqual(result, 0)
        self.assertIn("AI-SESSION-EVIDENCE: NOT_APPLICABLE", output)

    def test_entry_cannot_attribute_evidence_to_an_issue_that_declares_no(
        self,
    ):
        body = f"""- Work Item ID: AID-2026-001

## Related issue(s)

#101

## AI-assisted work

YES

## Session evidence reference(s)

{EVIDENCE_A}

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
| --- | --- | --- |
| {issue_url(101)} | NO | N/A |
"""
        world = make_valid_world(
            pr_body=body,
            issue_body=ISSUE_BODY_NO,
        )
        self.install_world(world)
        result, output = self.capture_validator()
        self.assertNotEqual(result, 0)
        self.assertIn("Issue #101", output)
        self.assertIn("maps to NO", output)
        self.assertIn("declares YES", output)


    def test_post_policy_missing_declaration_is_missing_and_failed(self):
        world = make_valid_world(issue_body=ISSUE_BODY_UNDECLARED)
        self.install_world(world)
        result, output = self.capture_validator()
        self.assertNotEqual(result, 0)
        self.assertIn("MISSING:", output)
        self.assertIn("Issue #101", output)

    def test_yes_requires_refs(self):
        # The PR declaration is the only defect: with this guard removed
        # the validator reports PRESENT, so no other clause can satisfy
        # this test.
        body = make_pr_body(
            status="YES",
            refs=[],
            issue_status="YES",
            issue_refs=[EVIDENCE_A],
        )
        self.make_valid_world(pr_body=body)
        result, output = self.capture_validator()
        self.assertEqual(result, 1)
        self.assertIn("PR: YES requires evidence references", output)

    def test_missing_pr_declaration_is_reported(self):
        body = make_pr_body().replace(
            "## AI-assisted work\n\nYES\n\n", ""
        )
        self.assertNotIn("## AI-assisted work", body)
        world = make_valid_world(pr_body=body)
        self.install_world(world)
        result, output = self.capture_validator()
        self.assertEqual(result, 1)
        self.assertIn(
            "PR: missing AI-assisted work declaration",
            output,
        )

    def test_invalid_pr_declaration_value_is_reported(self):
        world = make_valid_world(
            pr_body=make_pr_body(status="MAYBE"),
        )
        self.install_world(world)
        result, output = self.capture_validator()
        self.assertEqual(result, 1)
        self.assertIn("PR: AI-assisted work must be YES or NO", output)

    def test_no_requires_na(self):
        # This world also violates the Issue-mapping rule, so a bare
        # nonzero-exit assertion stayed green when the PR-scope guard was
        # deleted. Pin the message to the guard under test.
        body = make_pr_body(
            status="NO", refs=[EVIDENCE_A],
            issue_status="NO", issue_refs=[]
        )
        world = make_valid_world(pr_body=body)
        self.install_world(world)
        result, output = self.capture_validator()
        self.assertEqual(result, 1)
        self.assertIn("PR: NO requires N/A", output)

    def test_pr_mapping_cannot_rewrite_issue_declaration(self):
        # The Issue declares NO/N/A; the PR table claims YES with evidence.
        # Without this rule a PR body can overwrite its own Issue's
        # declaration and the gate still reports PRESENT.
        body = make_pr_body(
            status="YES",
            refs=[EVIDENCE_A],
            issue_status="YES",
            issue_refs=[EVIDENCE_A],
        )
        world = make_valid_world(
            pr_body=body,
            issue_body=ISSUE_BODY_NO,
        )
        self.install_world(world)
        result, output = self.capture_validator()
        self.assertNotEqual(result, 0)
        self.assertIn(
            "PR mapping status differs from Issue declaration",
            output,
        )

    def test_issue_no_requires_na(self):
        body = make_pr_body(
            status="YES",
            refs=[EVIDENCE_A],
            issue_status="NO",
            issue_refs=[],
        )
        world = make_valid_world(
            pr_body=body,
            issue_body=ISSUE_BODY_NO,
        )
        _install_manifest_text(world, _legacy_manifest_text())
        world["pr"]["base"] = {"sha": "b" * 40}
        self.install_world(world)
        self.patch_validate(
            "gh_pr_files_paths",
            lambda repo, pr_number: set(),
        )
        self.assertEqual(run_validator(), 0)

    def test_legacy_undeclared_is_only_for_historical_issue(self):
        body = make_pr_body(
            status="NO",
            refs=[],
            issue_status="LEGACY_UNDECLARED",
            issue_refs=[],
        )
        world = make_valid_world(
            issue_created="2020-01-01T00:00:00Z",
            issue_body=ISSUE_BODY_UNDECLARED,
            pr_body=body,
        )
        self.install_world(world)
        self.assertEqual(run_validator(), 0)

    def test_rejects_legacy_undeclared_for_post_policy_issue(self):
        body = make_pr_body(
            status="NO",
            refs=[],
            issue_status="LEGACY_UNDECLARED",
            issue_refs=[],
        )
        world = make_valid_world(
            issue_created="2100-01-01T00:00:00Z",
            pr_body=body,
        )
        self.install_world(world)
        self.assertNotEqual(run_validator(), 0)

    def test_single_value_fields_reject_joined_values(self):
        values = [
            "session-a,session-b",
            "session-a;session-b",
            "session-a+session-b",
            "session-a session-b",
            "session-a\nsession-b",
        ]
        for value in values:
            with self.subTest(value=value):
                self.assertTrue(validate._contains_joined_values(value))

    def test_single_value_fields_accept_single_values(self):
        values = [
            "session-a",
            "14-ai-development/evidence/prompt.md",
            "a" * 64,
            "VERIFIED",
        ]
        for value in values:
            with self.subTest(value=value):
                self.assertFalse(validate._contains_joined_values(value))

    def test_joined_session_identifier_is_not_split(self):
        world = make_valid_world()
        manifest = world["manifest"].replace(
            'implementing_ai_session: "session-a"',
            'implementing_ai_session: "session-a,session-b"',
        )
        _install_manifest_text(world, manifest)
        self.install_world(world)
        result, output = self.capture_validator()
        self.assertNotEqual(result, 0)
        self.assertIn("joined multi-value", output)
        self.assertNotIn("session-a,session-b", output)

    def test_prompt_sha256_matches_original_bytes(self):
        self.make_valid_world()
        self.assertEqual(run_validator(), 0)

    def test_prompt_sha256_mismatch_fails(self):
        world = make_valid_world()
        manifest = world["manifest"].replace(
            hashlib.sha256(PROMPT_BYTES_A).hexdigest(),
            "0" * 64,
        )
        _install_manifest_text(world, manifest)
        self.install_world(world)
        result, output = self.capture_validator()
        self.assertNotEqual(result, 0)
        self.assertIn("executed_prompt_sha256 mismatch", output)

    def test_prompt_byte_count_mismatch_fails(self):
        world = make_valid_world()
        manifest = world["manifest"].replace(
            f"executed_prompt_bytes: {len(PROMPT_BYTES_A)}",
            "executed_prompt_bytes: 999",
        )
        _install_manifest_text(world, manifest)
        self.install_world(world)
        result, output = self.capture_validator()
        self.assertNotEqual(result, 0)
        self.assertIn("executed_prompt_bytes mismatch", output)

    def test_manifest_requires_all_seven_legacy_fields(self):
        manifest = """session_evidence:
  - role: IMPLEMENTER
    issue_refs:
      - "#101"
    implementing_ai_session: "session-a"
"""
        with self.assertRaises(validate.ValidationError):
            validate.parse_manifest_session_entries(manifest, MANIFEST)

    def test_manifest_rejects_simultaneous_legacy_and_entries(self):
        manifest = """implementing_ai_session: "legacy-session"
executed_prompt_snapshot_file: "prompt.md"
executed_prompt_sha256: "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
executed_prompt_bytes: 1
executed_prompt_provenance: "VERIFIED"
session_reference_status: "RECORDED"
session_evidence_ref: "evidence.md"
session_evidence:
  - role: IMPLEMENTER
"""
        with self.assertRaises(validate.ValidationError):
            validate.parse_manifest_session_entries(manifest, MANIFEST)

    def test_manifest_rejects_invalid_provenance(self):
        world = make_valid_world()
        manifest = world["manifest"].replace(
            'executed_prompt_provenance: "VERIFIED"',
            'executed_prompt_provenance: "UNKNOWN"',
        )
        _install_manifest_text(world, manifest)
        self.install_world(world)
        self.assertNotEqual(run_validator(), 0)

    def test_manifest_rejects_unlinked_issue_reference(self):
        world = make_valid_world()
        manifest = world["manifest"].replace(
            issue_url(101),
            issue_url(999),
        )
        _install_manifest_text(world, manifest)
        self.install_world(world)
        self.assertNotEqual(run_validator(), 0)

    def test_evidence_requires_actual_input_and_output_sections(self):
        with self.assertRaises(validate.ValidationError):
            validate._parse_evidence_region(
                "# Summary\nOnly a retrospective summary.",
                "Actual AI input",
                "test.md",
            )
        with self.assertRaises(validate.ValidationError):
            validate._parse_evidence_region(
                "# Actual AI-visible output\n",
                "AI-visible output",
                "test.md",
            )

    def test_evidence_document_requires_session_role_section(self):
        # Everything else is legal; only the role heading is missing. The
        # gate exists to prove a session role was recorded, so this guard
        # must fail closed on its own.
        world = make_valid_world()
        _install_evidence_text(
            world,
            """# Actual AI input

The actual prompt supplied to the AI:
Review the implementation requirements and produce the requested work.

# AI-visible output

The actual output returned by the AI:
The implementation was completed and the validation results were reported.
""",
        )
        self.install_world(world)
        result, output = self.capture_validator()
        self.assertNotEqual(result, 0)
        self.assertIn("missing Session role / use case", output)

    def test_evidence_document_accepts_numbered_required_headings(self):
        # Issue #1779: explicitly supported numeric prefixes such as
        # "## 1. Session role / use case", "## 3. Actual AI input", and
        # "## 4.1. AI-visible output" normalize to the exact required heading.
        cases = [
            (
                "single_level_dotted",
                """## 1. Session role / use case

IMPLEMENTER — repository implementation.

## 3. Actual AI input

The actual prompt supplied to the AI:
Review the implementation requirements and produce the requested work.

## 4. AI-visible output

The actual output returned by the AI:
The implementation was completed and the validation results were reported.
""",
            ),
            (
                "multi_level_dotted",
                """### 1.1 Session role

IMPLEMENTER — repository implementation.

### 2.3. Actual AI input

The actual prompt supplied to the AI:
Review the implementation requirements and produce the requested work.

### 2.4 AI-visible output

The actual output returned by the AI:
The implementation was completed and the validation results were reported.
""",
            ),
            (
                "numbered_role_and_emphasis",
                """## 1. Role

IMPLEMENTER — repository implementation.

## **3. Actual AI input**

The actual prompt supplied to the AI:
Review the implementation requirements and produce the requested work.

## 4. **AI-visible output**

The actual output returned by the AI:
The implementation was completed and the validation results were reported.
""",
            ),
        ]
        for label, evidence_text in cases:
            with self.subTest(case=label):
                world = make_valid_world()
                _install_evidence_text(world, evidence_text)
                self.install_world(world)
                result, output = self.capture_validator()
                self.assertEqual(result, 0, output)

    def test_evidence_document_negative_control_aid_2026_435_missing_input(self):
        # Issue #1779 negative control (PR #1728 / AID-2026-435): a document
        # that omits the required "Actual AI input" section must remain
        # rejected by the real validator entry point.
        world = make_valid_world()
        _install_evidence_text(
            world,
            """# Session role / use case

Documentation-only branch-protection fact synchronization.

## Work-item identity

| Field | Value |
| --- | --- |
| Work item ID | AID-2026-435 |

## AI-visible output

Returned OLD/NEW replacement blocks for the specified source lines.

## Execution and evidence status

All details recorded.
""",
        )
        self.install_world(world)
        result, output = self.capture_validator()
        self.assertNotEqual(result, 0)
        self.assertIn("missing required section Actual AI input", output)

    def test_evidence_document_rejects_unsupported_numbering_and_similar_headings(self):
        # Issue #1779: unsupported punctuation, non-numeric prefixes, body
        # text, level-7 headings, and partial/approximate titles must fail.
        rejected_inputs = [
            ("paren_prefix", "## 3) Actual AI input\n\nPrompt text.\n"),
            ("colon_prefix", "## 3: Actual AI input\n\nPrompt text.\n"),
            ("dash_prefix", "## 3 - Actual AI input\n\nPrompt text.\n"),
            ("bare_integer", "## 3 Actual AI input\n\nPrompt text.\n"),
            ("roman_prefix", "## III. Actual AI input\n\nPrompt text.\n"),
            ("similar_title", "## 3. Actual AI input notes\n\nPrompt text.\n"),
            ("body_text_only", "3. Actual AI input\n\nPrompt text.\n"),
            ("level_7_heading", "####### 3. Actual AI input\n\nPrompt text.\n"),
        ]
        for label, bad_section in rejected_inputs:
            with self.subTest(case=label):
                world = make_valid_world()
                _install_evidence_text(
                    world,
                    f"""# 1. Session role / use case

IMPLEMENTER — repository implementation.

{bad_section}
## 4. AI-visible output

The actual output returned by the AI:
The implementation was completed and the validation results were reported.
""",
                )
                self.install_world(world)
                result, output = self.capture_validator()
                self.assertNotEqual(result, 0, output)
                self.assertIn("missing required section Actual AI input", output)

    def test_case_mismatched_path_is_rejected_with_every_other_rule_satisfied(self):
        # Manifest, Issue declaration and both PR scopes all name the same
        # wrong-case path; the tree holds only the lowercase one. A
        # lowercase fallback in lookup would silently accept it.
        wrong = EVIDENCE_A.replace("/evidence/", "/Evidence/")
        self.assertNotEqual(wrong, EVIDENCE_A)
        entry = make_entry(101)
        entry["session_evidence_ref"] = wrong
        issue_body = f"""## AI-assisted work

YES

## Session evidence reference(s)

{wrong}
"""
        world = make_valid_world(entries=[entry], issue_body=issue_body)
        self.install_world(world)
        result, output = self.capture_validator()
        self.assertNotEqual(result, 0)
        self.assertIn(wrong, output)

    def test_evidence_state_semantics(self):
        cases = [
            ("NOT_AVAILABLE", "", False),
            ("NOT_RECORDED", "", False),
            ("REDACTED", "Reason: credentials removed.", True),
            ("REDACTED", "", False),
        ]
        for state, explanation, valid in cases:
            with self.subTest(state=state, explanation=explanation):
                text = f"# Actual AI input\n{state}\n{explanation}\n"
                if valid:
                    validate._parse_evidence_region(
                        text, "Actual AI input", "test.md"
                    )
                else:
                    with self.assertRaises(validate.ValidationError):
                        validate._parse_evidence_region(
                            text, "Actual AI input", "test.md"
                        )

    def test_each_evidence_state_requires_a_named_explanation(self):
        # The three states are three different claims -- the platform does
        # not provide the content, the author did not record it, or the copy
        # was redacted -- and silence is not one of them. A bare state word
        # must fail, and the failure must name the state it rejected.
        for state in ("NOT_AVAILABLE", "NOT_RECORDED", "REDACTED"):
            with self.subTest(state=state, case="explained"):
                text = (
                    "# Actual AI input\n"
                    f"{state}\n"
                    "Reason: not obtainable for this session.\n"
                )
                validate._parse_evidence_region(
                    text, "Actual AI input", "test.md"
                )

            with self.subTest(state=state, case="bare"):
                text = f"# Actual AI input\n{state}\n"
                with self.assertRaises(validate.ValidationError) as caught:
                    validate._parse_evidence_region(
                        text, "Actual AI input", "test.md"
                    )
                self.assertIn(state, str(caught.exception))

    def test_rejects_duplicate_related_issues(self):
        with self.assertRaises(validate.ValidationError):
            validate.parse_related_issues(
                "Related issue(s): #101, #101",
                REPOSITORY,
            )

    def test_accepts_the_owning_issue_url_spelling(self):
        # The template used to ask for "Owning Issue URL"; the gate read only
        # "Owning Issue". Both spellings name the same field.
        body = f"Owning Issue URL: {issue_url(101)}"
        self.assertEqual(
            validate._extract_field(body, "Related issue(s)"),
            issue_url(101),
        )
        self.assertEqual(
            validate.parse_related_issues(body, REPOSITORY),
            [101],
        )

    def test_missing_issue_field_names_the_field_it_wanted(self):
        with self.assertRaises(validate.ValidationError) as raised:
            validate.parse_related_issues("Work Item ID: AID-2026-001", REPOSITORY)
        message = str(raised.exception)
        self.assertTrue(
            message.startswith("PR description: missing Related issue(s)")
        )
        # The failure also names the exact labels to add, so the author does
        # not have to read the validator to fix the body.
        self.assertIn("Required PR fields:", message)
        self.assertIn("- Related issue(s)", message)

    def test_accepts_markdown_list_markers_on_every_read_field(self):
        # Every field in .github/PULL_REQUEST_TEMPLATE.md is a "- Label: value"
        # bullet; the list marker is presentation, not part of the label.
        body = "\n".join(
            [
                "- Related issue(s): #101",
                "- AI-assisted work: NO",
                "- Session evidence reference(s): N/A",
            ]
        )
        self.assertEqual(validate._extract_field(body, "AI-assisted work"), "NO")
        self.assertEqual(
            validate._extract_field(body, "Session evidence reference(s)"),
            "N/A",
        )
        self.assertEqual(validate.parse_related_issues(body, REPOSITORY), [101])

    def test_declared_work_item_id_binds_over_a_prose_mention(self):
        # The manifest used to be chosen by the first AID-YYYY-NNN anywhere
        # in the body, so a sentence above the field outranked the
        # declaration. Only AID-2026-055 has a manifest here; AID-2026-003
        # has nothing in the tree, so resolving the prose mention fails.
        declared = "AID-2026-055"
        body = f"""This supersedes AID-2026-003.

- Work Item ID: {declared}
- Related issue(s): #101
- AI-assisted work: YES
- Session evidence reference(s): {EVIDENCE_A}

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
| --- | --- | --- |
| {issue_url(101)} | YES | {EVIDENCE_A} |
"""
        self.assertEqual(
            validate._manifest_path_from_pr(body),
            f"14-ai-development/work-items/{declared}/manifest.yaml",
        )

        world = make_valid_world(pr_body=body)
        blob = make_blob(
            f"14-ai-development/work-items/{declared}/manifest.yaml",
            world["manifest"],
        )
        world["git_tree"].remove(
            next(
                item
                for item in world["git_tree"]
                if item["path"] == MANIFEST
            )
        )
        world["git_tree"].append(
            {key: value for key, value in blob.items() if key != "_raw"}
        )
        world["raw_by_sha"][blob["sha"]] = blob["_raw"]
        previous = world["blob_text"]
        world["blob_text"] = lambda repo, sha, path: (
            world["manifest"]
            if path == blob["path"]
            else previous(repo, sha, path)
        )
        self.install_world(world)
        result, output = self.capture_validator()
        self.assertEqual(result, 0, output)

    def test_declared_four_digit_work_item_id_is_accepted(self):
        identifier = "AID-2026-1007"
        body = f"- Work Item ID: {identifier}\n"

        self.assertEqual(
            validate._manifest_path_from_pr(body),
            f"14-ai-development/work-items/{identifier}/manifest.yaml",
        )

    def test_declared_three_digit_work_item_id_remains_accepted(self):
        identifier = "AID-2026-001"
        body = f"- Work Item ID: {identifier}\n"

        self.assertEqual(
            validate._manifest_path_from_pr(body),
            f"14-ai-development/work-items/{identifier}/manifest.yaml",
        )

    def test_declared_work_item_id_rejects_invalid_suffix_widths(self):
        for identifier in ("AID-2026-12", "AID-2026-10000"):
            with self.subTest(identifier=identifier):
                with self.assertRaises(validate.ValidationError):
                    validate._manifest_path_from_pr(
                        f"- Work Item ID: {identifier}\n"
                    )

    def test_four_digit_work_item_id_is_found_by_legacy_body_fallback(self):
        identifier = "AID-2026-1007"
        body = f"Work was tracked under {identifier}.\n"

        self.assertEqual(
            validate._manifest_path_from_pr(body),
            f"14-ai-development/work-items/{identifier}/manifest.yaml",
        )

    def test_work_item_id_none_with_no_declaration_passes_and_says_the_manifest_was_skipped(
        self,
    ):
        body = f"""- Work Item ID: NONE
- Related issue(s): #101
- AI-assisted work: NO
- Session evidence reference(s): N/A

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
| --- | --- | --- |
| {issue_url(101)} | NO | N/A |
"""
        world = make_valid_world(pr_body=body, issue_body=ISSUE_BODY_NO)
        self.install_world(world)
        result, output = self.capture_validator()
        self.assertEqual(result, 0, output)
        self.assertIn("AI-SESSION-EVIDENCE: PRESENT", output)
        self.assertIn(
            "manifest and session-evidence entry checks not applicable",
            output,
        )

    def test_work_item_id_none_with_no_related_issues_fails(self):
        body = """- Work Item ID: NONE
- Related issue(s): NONE
- AI-assisted work: NO
- Session evidence reference(s): N/A

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
| --- | --- | --- |
"""
        world = make_valid_world(pr_body=body)
        self.install_world(world)
        result, output = self.capture_validator()
        self.assertEqual(result, 1, output)
        self.assertIn(
            "Work Item ID NONE requires at least one related Issue",
            output,
        )

    def test_work_item_id_none_with_ai_assisted_work_yes_fails(self):
        # NONE must not become an escape hatch from the manifest: a YES
        # declaration owes a canonical session_evidence entry, and the
        # manifest is where that entry is validated.
        body = f"""- Work Item ID: NONE
- Related issue(s): #101
- AI-assisted work: YES
- Session evidence reference(s): {EVIDENCE_A}

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
| --- | --- | --- |
| {issue_url(101)} | YES | {EVIDENCE_A} |
"""
        world = make_valid_world(pr_body=body)
        self.install_world(world)
        result, output = self.capture_validator()
        self.assertEqual(result, 1, output)
        self.assertIn("AI-assisted work", output)
        self.assertIn("must name a work item", output)

    def test_absent_work_item_field_falls_back_to_the_body_and_announces_it(self):
        # PR #1072's shape: no Work Item ID field, AI-assisted work YES, and
        # the only AID-YYYY-NNN anywhere in the body is inside an evidence
        # path. The old resolver found it; a mandatory field would break
        # every body like this -- 15 of 30 sampled merged pull requests.
        # Absence must be announced, not refused.
        body = f"""- Related issue(s): #101
- AI-assisted work: YES
- Session evidence reference(s): {EVIDENCE_A}

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
| --- | --- | --- |
| {issue_url(101)} | YES | {EVIDENCE_A} |
"""
        self.assertIsNone(validate._extract_field(body, "Work Item ID"))
        world = make_valid_world(pr_body=body)
        self.install_world(world)
        result, output = self.capture_validator()
        self.assertEqual(result, 0, output)
        self.assertIn("::notice::", output)
        self.assertIn("missing Work Item ID field", output)

    def test_absent_work_item_field_with_no_identifier_anywhere_still_fails(self):
        # Absence is tolerated only when the body still carries an
        # identifier. With none anywhere, there is no manifest to validate,
        # and the message must name the missing field -- not claim an id is
        # required when the real complaint is that nothing was declared.
        evidence = "14-ai-development/notes/session-no-work-item.md"
        body = f"""- Related issue(s): #101
- AI-assisted work: YES
- Session evidence reference(s): {evidence}

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
| --- | --- | --- |
| {issue_url(101)} | YES | {evidence} |
"""
        self.assertNotIn("AID-", body)
        world = make_valid_world(
            pr_body=body,
            extra_tree=[make_blob(evidence, EVIDENCE_TEXT_A)],
        )
        self.install_world(world)
        result, output = self.capture_validator()
        self.assertEqual(result, 1, output)
        self.assertIn("missing Work Item ID field", output)
        self.assertNotIn("is required", output)

    def test_preexisting_manifest_entry_does_not_require_linking_its_issue(self):
        # A cumulative manifest: entry #1 was written by an earlier session
        # and names an Issue this pull request does not link. Its evidence
        # document is untouched here, so it is not this author's to answer
        # for. The changed entry still names its own linked Issue.
        old = make_entry(101, "a")
        old["issue_refs"] = [issue_url(999)]
        new = make_entry(101, "b")
        body = make_pr_body(
            refs=[EVIDENCE_B],
            issue_refs=[EVIDENCE_B],
            related=[101],
        )
        world = make_valid_world(entries=[old, new], pr_body=body)
        world["pr"]["base"] = {"sha": "b" * 40}
        self.install_world(world)
        self.patch_validate(
            "gh_pr_files_paths",
            lambda repo, pr_number: {MANIFEST, EVIDENCE_B},
        )
        result, output = self.capture_validator()
        self.assertEqual(result, 0, output)
        self.assertIn("AI-SESSION-EVIDENCE: PRESENT", output)

    def test_changed_entry_still_requires_linking_its_issue(self):
        # The relaxation is scoped: the entry this pull request wrote must
        # still attribute only to Issues this pull request links. Without
        # this fence the gate would be a hole, not a scoped exemption.
        old = make_entry(101, "a")
        old["issue_refs"] = [issue_url(999)]
        new = make_entry(101, "b")
        new["issue_refs"] = [issue_url(998)]
        body = make_pr_body(
            refs=[EVIDENCE_B],
            issue_refs=[EVIDENCE_B],
            related=[101],
        )
        world = make_valid_world(entries=[old, new], pr_body=body)
        world["pr"]["base"] = {"sha": "b" * 40}
        self.install_world(world)
        self.patch_validate(
            "gh_pr_files_paths",
            lambda repo, pr_number: {MANIFEST, EVIDENCE_B},
        )
        result, output = self.capture_validator()
        self.assertEqual(result, 1, output)
        self.assertIn("unlinked Issue #998", output)

    def test_cited_preexisting_entry_still_requires_linking_its_issue(self):
        # Write-keying alone left this open: a pull request can name
        # another session's evidence document at PR level without writing
        # it. OD-A3 then forces that document to be a manifest entry, so
        # the pull request adopts a session about #999 as its own evidence
        # while linking only #101. Citing is a claim, so it is in scope.
        old = make_entry(101, "a")
        old["issue_refs"] = [issue_url(999)]
        new = make_entry(101, "b")
        body = make_pr_body(
            refs=[EVIDENCE_A, EVIDENCE_B],
            issue_refs=[EVIDENCE_B],
            related=[101],
        )
        world = make_valid_world(entries=[old, new], pr_body=body)
        world["pr"]["base"] = {"sha": "b" * 40}
        self.install_world(world)
        self.patch_validate(
            "gh_pr_files_paths",
            lambda repo, pr_number: {MANIFEST, EVIDENCE_B},
        )
        result, output = self.capture_validator()
        self.assertEqual(result, 1, output)
        self.assertIn("unlinked Issue #999", output)

    def test_cited_entry_that_is_linked_passes(self):
        # Citing an entry is not by itself a violation: the same shape as
        # above passes once the pull request links the Issue the entry is
        # attributed to. Without this, a cite-keyed rule could pass by
        # treating every citation as a breach.
        old = make_entry(101, "a")
        old["issue_refs"] = [issue_url(999)]
        new = make_entry(101, "b")
        body = f"""- Work Item ID: AID-2026-001

## Related issue(s)

#101, #999

## AI-assisted work

YES

## Session evidence reference(s)

{EVIDENCE_A}
{EVIDENCE_B}

## Per-Issue AI session evidence

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
| --- | --- | --- |
| {issue_url(101)} | YES | {EVIDENCE_B} |
| {issue_url(999)} | YES | {EVIDENCE_A} |
"""
        world = make_valid_world(entries=[old, new], pr_body=body)
        world["pr"]["base"] = {"sha": "b" * 40}
        original_api = world["api"]

        def api(path):
            if path == f"/repos/{REPOSITORY}/issues/999":
                return {
                    "number": 999,
                    "html_url": issue_url(999),
                    "created_at": "2031-01-03T00:00:00Z",
                    "body": f"""AI-assisted work: YES

Session evidence reference(s):
{EVIDENCE_A}
""",
                }
            return original_api(path)

        self.install_world(world)
        self.patch_validate("gh_api", api)
        self.patch_validate(
            "gh_pr_files_paths",
            lambda repo, pr_number: {MANIFEST, EVIDENCE_B},
        )
        result, output = self.capture_validator()
        self.assertEqual(result, 0, output)
        self.assertIn("AI-SESSION-EVIDENCE: PRESENT", output)

    def test_missing_work_item_field_is_named_as_a_missing_field(self):
        # The issue's row 2: no declaration at all, but some other id in
        # prose. The message must name the missing field instead of
        # claiming an id is required when one was supplied. The prose id is
        # now used, so the run fails only because AID-2026-055 has no
        # manifest in the tree -- not because the field was absent.
        body = f"""See AID-2026-055 for the schema.

- Related issue(s): #101
- AI-assisted work: YES
- Session evidence reference(s): {EVIDENCE_A}

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
| --- | --- | --- |
| {issue_url(101)} | YES | {EVIDENCE_A} |
"""
        world = make_valid_world(pr_body=body)
        self.install_world(world)
        result, output = self.capture_validator()
        self.assertEqual(result, 1, output)
        self.assertIn("missing Work Item ID field", output)
        self.assertNotIn("is required", output)
        self.assertIn("AID-2026-055", output)
        self.assertIn("does not exist in PR Head Git tree", output)

    def test_repository_pull_request_template_is_accepted(self):
        # The whole point: a PR body filled in exactly as the repository's own
        # template asks must pass. If the template and the gate ever drift
        # apart again, this test names the field that drifted.
        body = fill_pull_request_template(101, [EVIDENCE_A])
        world = make_valid_world(pr_body=body)
        self.install_world(world)
        result, output = self.capture_validator()
        self.assertEqual(result, 0, output)
        self.assertIn("AI-SESSION-EVIDENCE: PRESENT", output)

    def test_repository_issue_template_carries_a_parseable_declaration(self):
        # The Issue side needs a distribution channel too: without one, every
        # post-policy Issue linked by a PR fails check_03 for lack of a field
        # nobody asked it to carry.
        with open(ISSUE_TEMPLATE_PATH, encoding="utf-8") as handle:
            text = handle.read()

        body = text.replace("YES | NO", "YES", 1).replace(
            "`path/to/session/evidence.md` — or `N/A` when the line above is `NO`",
            f"`{EVIDENCE_A}`",
            1,
        )

        self.assertEqual(
            validate._parse_issue_declaration(body, 101),
            ("YES", [EVIDENCE_A]),
        )
        self.assertIn("not a hard gate", body)

    def test_rejects_external_issue_url(self):
        with self.assertRaises(validate.ValidationError):
            validate._normalise_issue_reference(
                "https://example.com/issues/101",
                REPOSITORY,
            )

    def test_rejects_wrong_repository_issue_url(self):
        with self.assertRaises(validate.ValidationError):
            validate._normalise_issue_reference(
                "https://github.com/another/repository/issues/101",
                REPOSITORY,
            )

    def test_effective_time_must_be_utc(self):
        with self.assertRaises(validate.ValidationError):
            validate.parse_utc_timestamp("2099-01-01T00:00:00+08:00")

    def test_effective_time_must_be_valid(self):
        with self.assertRaises(validate.ValidationError):
            validate.parse_utc_timestamp("2099-99-99T00:00:00Z")

    def test_issue_and_pr_declarations_are_independent(self):
        body = make_pr_body(
            status="NO",
            refs=[],
            issue_status="YES",
            issue_refs=[EVIDENCE_A],
        )
        world = make_valid_world(
            pr_body=body,
            issue_body=ISSUE_BODY_YES,
        )
        self.install_world(world)
        self.assertEqual(run_validator(), 0)

    def test_issue_yes_without_matching_manifest_mapping_fails(self):
        body = make_pr_body(
            status="YES",
            refs=[EVIDENCE_A],
            issue_status="YES",
            issue_refs=[EVIDENCE_A],
        )
        world = make_valid_world(pr_body=body)
        manifest = world["manifest"].replace(
            issue_url(101),
            issue_url(999),
        )
        _install_manifest_text(world, manifest)
        self.install_world(world)
        self.assertNotEqual(run_validator(), 0)

    def test_pr_evidence_path_must_be_in_head_tree(self):
        path = (
            "14-ai-development/work-items/AID-2026-001/"
            "evidence/not-in-tree.md"
        )
        body = make_pr_body(refs=[path], issue_refs=[path])
        world = make_valid_world(pr_body=body)
        self.install_world(world)
        self.assertNotEqual(run_validator(), 0)

    def test_rejects_duplicate_evidence_reference_within_one_scope(self):
        # The same path twice in one Issue row is a duplicate in that
        # declaration scope. _parse_reference_lines is the only reachable
        # implementation of the rule: check_06 and check_07 are handed lists
        # this parser has already deduplicated, so they never see the pair.
        # This test fails if the parser's duplicate check is removed.
        body = make_pr_body(
            refs=[EVIDENCE_A],
            issue_refs=[EVIDENCE_A, EVIDENCE_A],
        )
        world = make_valid_world(pr_body=body)
        self.install_world(world)
        result, output = self.capture_validator()
        self.assertNotEqual(result, 0)
        self.assertIn("duplicate evidence references", output)

    def test_check_06_rejects_duplicates_if_handed_them(self):
        # In production _parse_reference_lines rejects a duplicate pair before
        # check_06 runs, so no black-box input reaches this branch. It is kept
        # as the per-scope check and is called directly here; deleting the
        # branch makes this test fail, which is the point.
        ctx = make_context(make_valid_world())
        with self.assertRaises(validate.ValidationError):
            validate.check_06_all_references_individually(
                ctx,
                [EVIDENCE_A, EVIDENCE_A],
            )

    def test_declared_path_missing_from_head_tree(self):
        world = make_valid_world()
        absent_path = (
            "14-ai-development/work-items/AID-2026-001/"
            "evidence/absent.md"
        )
        world["pr"]["body"] = make_pr_body(refs=[absent_path])
        self.install_world(world)
        result, output = self.capture_validator()
        self.assertNotEqual(result, 0)
        self.assertIn(
            "does not exist in PR Head Git tree",
            output,
        )

    def test_manifest_and_evidence_are_read_from_head_sha(self):
        world = make_valid_world()
        calls = []
        original_tree = world["tree"]

        def tree(repo, sha):
            calls.append((repo, sha))
            return original_tree(repo, sha)

        world["tree"] = tree
        self.install_world(world)
        self.assertEqual(run_validator(), 0)
        self.assertEqual(calls, [(REPOSITORY, HEAD_SHA)])

    def test_pr_issue_table_must_have_one_row_per_related_issue(self):
        body = """| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
| --- | --- | --- |
| https://github.com/oahcom/AiMemoryBrainArchitecture/issues/101 | YES | evidence.md |
"""
        parsed = validate.parse_pr_issue_table(body, REPOSITORY)
        self.assertEqual(parsed[101][0], "YES")

    def test_missing_issue_table_is_rejected(self):
        with self.assertRaises(validate.ValidationError):
            validate.parse_pr_issue_table("No mapping table", REPOSITORY)

    def test_no_evidence_refs_cannot_be_implicitly_assigned_to_no_issue(self):
        body = """## Related issue(s)

#101

## AI-assisted work

YES

## Session evidence reference(s)

evidence.md

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
| --- | --- | --- |
| https://github.com/oahcom/AiMemoryBrainArchitecture/issues/101 | NO | N/A |
"""
        parsed = validate.parse_pr_issue_table(body, REPOSITORY)
        self.assertEqual(parsed[101], ("NO", []))

    def test_tree_index_is_case_sensitive(self):
        tree = [
            {
                "path": "Evidence/Session.md",
                "mode": "100644",
                "type": "blob",
                "sha": "a" * 40,
                "size": 10,
            }
        ]
        index = validate._tree_index(tree)
        self.assertIn("Evidence/Session.md", index)
        self.assertNotIn("evidence/session.md", index)

    def test_tree_index_rejects_duplicate_paths(self):
        item = {
            "path": "evidence.md",
            "mode": "100644",
            "type": "blob",
            "sha": "a" * 40,
            "size": 10,
        }
        with self.assertRaises(validate.ValidationError):
            validate._tree_index([item, dict(item)])

    def test_missing_api_token_fails(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("GITHUB_TOKEN", None)
            with self.assertRaises(validate.ValidationError):
                validate._request_json("/repos/example/repo/issues/1")

    def test_job_summary_has_present_verdict(self):
        self.make_valid_world()
        summary = os.path.join(self.temporary_directory(), "summary.md")
        with mock.patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": summary}):
            self.assertEqual(run_validator(), 0)
        with open(summary, encoding="utf-8") as summary_file:
            self.assertEqual(
                summary_file.read().splitlines()[0],
                "AI-SESSION-EVIDENCE: PRESENT",
            )

    def test_job_summary_states_the_structure_only_boundary(self):
        self.make_valid_world()
        summary = os.path.join(self.temporary_directory(), "summary.md")
        with mock.patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": summary}):
            self.assertEqual(run_validator(), 0)
        with open(summary, encoding="utf-8") as summary_file:
            lines = summary_file.read().splitlines()
        self.assertEqual(lines[0], "AI-SESSION-EVIDENCE: PRESENT")
        self.assertIn("bytes are unchanged", lines[1])
        self.assertFalse(
            any(
                line.startswith("AI-SESSION-EVIDENCE: ")
                for line in lines[1:]
            ),
            "only the first line may look like a verdict",
        )

    def test_present_summary_carries_the_structure_only_boundary(self):
        # The note is the only place a reviewer learns that PRESENT means "the
        # declared files exist and their bytes are unchanged" -- without it the
        # verdict reads as an endorsement of the evidence itself. Only the note
        # says so, and nothing but this test pins the sentence, so it could be
        # deleted with the suite staying green.
        self.make_valid_world()
        summary = os.path.join(self.temporary_directory(), "summary.md")
        with mock.patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": summary}):
            self.assertEqual(run_validator(), 0)
        with open(summary, encoding="utf-8") as summary_file:
            lines = summary_file.read().splitlines()

        self.assertTrue(
            lines[0].startswith("AI-SESSION-EVIDENCE: PRESENT"),
            "the verdict stays the first line the workflow greps for",
        )
        self.assertIn("does not prove", lines[1])
        self.assertIn("authentic", lines[1])
        self.assertEqual(
            [
                line
                for line in lines
                if line.startswith("AI-SESSION-EVIDENCE:")
            ],
            [lines[0]],
            "exactly one line may look like a verdict",
        )
        self.assertNotEqual(lines[0], lines[1])

    def test_failure_summary_has_missing_verdict(self):
        world = make_valid_world(pr_body="incomplete")
        self.install_world(world)
        summary = os.path.join(self.temporary_directory(), "summary.md")
        with mock.patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": summary}):
            self.assertNotEqual(run_validator(), 0)
        with open(summary, encoding="utf-8") as summary_file:
            self.assertEqual(
                summary_file.read().splitlines()[0],
                "AI-SESSION-EVIDENCE: MISSING",
            )

    def test_main_accepts_argv(self):
        self.make_valid_world()
        self.assertEqual(validate.main([]), 0)

    # -----------------------------------------------------------------------
    # Direct tests of GitHub API response handling
    # -----------------------------------------------------------------------

    def test_gh_pr_files_paths_rejects_invalid_input_and_responses(self):
        endpoint = (
            f"/repos/{REPOSITORY}/pulls/101/files?per_page=100"
        )

        for invalid_number in (0, -1, True, "101"):
            with self.subTest(pr_number=invalid_number):
                with self.assertRaises(validate.ValidationError):
                    validate.gh_pr_files_paths(
                        REPOSITORY,
                        invalid_number,
                    )

        invalid_responses = (
            None,
            "not a response",
            {"items": "not a list"},
            {"items": [{}]},
            {"items": [{"filename": ""}]},
            {
                "items": [
                    {
                        "filename": "new-name.md",
                        "status": "renamed",
                    }
                ]
            },
            {
                "items": [],
                "truncated": True,
            },
        )

        for response in invalid_responses:
            with self.subTest(response=response):
                with mock.patch.object(
                    validate,
                    "gh_api",
                    return_value=response,
                ) as api:
                    with self.assertRaises(
                        validate.ValidationError
                    ):
                        validate.gh_pr_files_paths(
                            REPOSITORY,
                            101,
                        )

                    api.assert_called_once_with(endpoint)

    def test_gh_pr_files_paths_rejects_file_limit(self):
        files = [
            {
                "filename": f"f{i}.md",
                "status": "modified",
            }
            for i in range(3000)
        ]

        self.patch_validate(
            "gh_api",
            lambda path: {"items": files},
        )

        with self.assertRaises(validate.ValidationError) as caught:
            validate.gh_pr_files_paths(REPOSITORY, 101)

        self.assertIn("3000", str(caught.exception))
        self.assertIn("truncated", str(caught.exception))

    def test_gh_pr_files_paths_returns_changed_and_renamed_paths(self):
        endpoint = (
            f"/repos/{REPOSITORY}/pulls/101/files?per_page=100"
        )

        files = [
            {
                "filename": "14-ai-development/x.md",
                "status": "modified",
            },
            {
                "filename": "docs/new-name.md",
                "previous_filename": "docs/old-name.md",
                "status": "renamed",
            },
            {
                "filename": "scripts/y.py",
                "status": "added",
            },
        ]

        with mock.patch.object(
            validate,
            "gh_api",
            return_value={"items": files},
        ) as api:
            self.assertEqual(
                validate.gh_pr_files_paths(REPOSITORY, 101),
                {
                    "14-ai-development/x.md",
                    "docs/new-name.md",
                    "docs/old-name.md",
                    "scripts/y.py",
                },
            )

        api.assert_called_once_with(endpoint)

    def test_gh_tree_rejects_truncated_tree(self):
        self.patch_validate(
            "gh_api",
            lambda path: {
                "truncated": True,
                "tree": [],
            },
        )
        with self.assertRaises(validate.ValidationError) as caught:
            validate.gh_tree(REPOSITORY, "a" * 40)
        self.assertIn("truncated", str(caught.exception))

    # -----------------------------------------------------------------------
    # OD-A3-r5 regression tests
    # -----------------------------------------------------------------------

    def test_changed_manifest_rejects_issue_refs_to_no_issue(self):
        body = make_pr_body(
            status="YES",
            refs=[EVIDENCE_A],
            issue_status="NO",
            issue_refs=[],
        )
        world = make_valid_world(
            pr_body=body,
            issue_body=ISSUE_BODY_NO,
        )
        self.install_world(world)
        self.patch_validate(
            "gh_pr_files_paths",
            lambda repo, pr_number: {MANIFEST},
        )
        result, output = self.capture_validator()
        self.assertNotEqual(result, 0)
        self.assertIn("MISSING:", output)
        self.assertIn("Issue #101", output)
        self.assertIn("maps to NO", output)

    def test_unchanged_manifest_still_requires_issue_refs_mapping(self):
        body = make_pr_body(
            status="YES",
            refs=[EVIDENCE_A],
            issue_status="NO",
            issue_refs=[],
        )
        world = make_valid_world(
            pr_body=body,
            issue_body=ISSUE_BODY_NO,
        )
        self.install_world(world)
        self.patch_validate(
            "gh_pr_files_paths",
            lambda repo, pr_number: set(),
        )
        result, output = self.capture_validator()
        self.assertNotEqual(result, 0)
        self.assertIn("MISSING:", output)
        self.assertIn("Issue #101", output)
        self.assertIn("maps to NO", output)

    def test_changed_legacy_manifest_must_migrate(self):
        world = make_valid_world()
        _install_manifest_text(world, _legacy_manifest_text())
        self.install_world(world)
        self.patch_validate(
            "gh_pr_files_paths",
            lambda repo, pr_number: {MANIFEST},
        )
        result, output = self.capture_validator()
        self.assertNotEqual(result, 0)
        self.assertIn("MISSING:", output)
        self.assertIn(
            f"{MANIFEST}: updated manifest must use the canonical "
            "session_evidence entries",
            output,
        )

    def test_unchanged_legacy_manifest_is_exempt_from_issue_mapping(self):
        world = make_valid_world()
        _install_manifest_text(world, _legacy_manifest_text())
        _install_evidence_text(world, EVIDENCE_TEXT_A)
        world["pr"]["base"] = {"sha": "b" * 40}
        self.install_world(world)
        self.patch_validate(
            "gh_pr_files_paths",
            lambda repo, pr_number: set(),
        )
        self.assertEqual(run_validator(), 0)

    def test_pr_files_failure_fails_closed(self):
        world = make_valid_world()
        world["pr"]["base"] = {"sha": "b" * 40}
        self.install_world(world)

        def unavailable_pr_files(repo, pr_number):
            raise validate.ValidationError(
                "unable to determine changed paths: "
                "GitHub pull request files result reached the 3000-file limit and may be truncated"
            )

        self.patch_validate("gh_pr_files_paths", unavailable_pr_files)
        result, output = self.capture_validator()
        self.assertNotEqual(result, 0)
        self.assertIn("MISSING:", output)
        self.assertIn("unable to determine changed paths", output)


REPO_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
WORKFLOW_PATH = os.path.join(
    REPO_ROOT, ".github", "workflows", "session-evidence.yml"
)

# The production policy boundary. Nothing in this suite read the workflow's
# value before #1063, so rewriting it to 1999-01-01T00:00:00Z left the whole
# suite green while the gate silently started demanding evidence from PRs
# opened decades earlier.
PINNED_EFFECTIVE_AT = "2026-12-01T00:00:00Z"

# Regex over raw text, like scripts/check_session_evidence_workflow_shape.py:
# no YAML parser is installable in this tree, and none is added here (#1063 AC4).
EFFECTIVE_TIME_KEY_RE = re.compile(
    r"^\s*AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC:\s*"
    r"\"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)\"\s*$",
    re.MULTILINE,
)


def read_production_effective_time():
    """The workflow's AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC, as written."""
    with open(WORKFLOW_PATH, encoding="utf-8") as handle:
        found = EFFECTIVE_TIME_KEY_RE.findall(handle.read())
    if len(found) != 1:
        raise AssertionError(
            f"expected exactly one AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC in "
            f"{WORKFLOW_PATH}, found {len(found)}"
        )
    return found[0]


class TemporalDeclarationTests(unittest.TestCase):
    def test_new_pr_fails_closed_when_user_content_edit_is_after_cross_reference(
        self,
    ):
        reference_at = "2026-12-02T10:00:00Z"
        edited_at = "2026-12-02T10:05:00Z"

        timeline = {
            "items": [
                {
                    "event": "cross-referenced",
                    "created_at": reference_at,
                    "source": {
                        "issue": {
                            "number": 101,
                            "pull_request": {
                                "url": (
                                    "https://api.github.com/repos/"
                                    f"{REPOSITORY}/pulls/101"
                                )
                            },
                        }
                    },
                }
            ]
        }

        graphql_data = {
            "repository": {
                "issue": {
                    "userContentEdits": {
                        "totalCount": 1,
                        "nodes": [
                            {
                                "editedAt": edited_at,
                            }
                        ],
                        "pageInfo": {
                            "hasNextPage": False,
                            "endCursor": None,
                        },
                    }
                }
            }
        }

        def fake_api(path):
            expected = (
                f"/repos/{REPOSITORY}/issues/101/timeline?per_page=100"
            )
            if path == expected:
                return timeline
            raise AssertionError(f"Unexpected REST endpoint: {path}")

        with (
            mock.patch.object(validate, "gh_api", side_effect=fake_api),
            mock.patch.object(
                validate,
                "gh_graphql",
                return_value=graphql_data,
            ),
        ):
            resolved_reference, post_reference_edit = (
                validate._load_issue_temporal_metadata(
                    REPOSITORY,
                    101,
                    101,
                )
            )

        self.assertEqual(
            resolved_reference,
            validate._parse_api_timestamp(
                reference_at,
                "reference_at",
            ),
        )
        self.assertEqual(
            post_reference_edit,
            validate._parse_api_timestamp(
                edited_at,
                "edited_at",
            ),
        )

        issue = validate.IssueRecord(
            number=101,
            url=f"https://github.com/{REPOSITORY}/issues/101",
            created_at=validate.parse_utc_timestamp(
                "2026-01-01T00:00:00Z"
            ),
            body=ISSUE_BODY_YES,
            is_historical=True,
            reference_at=resolved_reference,
            post_reference_edit_at=post_reference_edit,
            temporal_check_complete=True,
            temporal_check_source=(
                "github_timeline_and_graphql_user_content_edits"
            ),
        )

        context = validate.ValidationContext(
            repo=REPOSITORY,
            pr_number=101,
            pr={
                "number": 101,
                "created_at": "2026-12-02T09:00:00Z",
            },
            body="",
            head_sha="a" * 40,
            tree=[],
            tree_by_path={},
            effective_at=validate.parse_utc_timestamp(
                "2026-12-01T00:00:00Z"
            ),
            issues={101: issue},
            pr_created_at=validate.parse_utc_timestamp(
                "2026-12-02T09:00:00Z"
            ),
        )

        with self.assertRaises(
            validate.IncompleteValidationError
        ) as caught:
            validate.check_03_issue_policy_declarations(
                context,
                {
                    101: ("YES", [EVIDENCE_A]),
                },
            )

        message = str(caught.exception)
        self.assertIn("cannot be established", message)
        self.assertIn("PR=#101", message)
        self.assertIn("reference_at=", message)
        self.assertIn("edited_at=", message)
        self.assertIn(
            "github_timeline_and_graphql_user_content_edits",
            message,
        )

    def test_new_pr_accepts_current_issue_body_when_all_edits_precede_reference(
        self,
    ):
        reference_at = "2026-12-02T10:00:00Z"
        edited_at = "2026-12-02T09:00:00Z"

        timeline = {
            "items": [
                {
                    "event": "cross-referenced",
                    "created_at": reference_at,
                    "source": {
                        "issue": {
                            "number": 101,
                            "pull_request": {
                                "url": (
                                    "https://api.github.com/repos/"
                                    f"{REPOSITORY}/pulls/101"
                                )
                            },
                        }
                    },
                }
            ]
        }

        graphql_data = {
            "repository": {
                "issue": {
                    "userContentEdits": {
                        "totalCount": 1,
                        "nodes": [
                            {
                                "editedAt": edited_at,
                            }
                        ],
                        "pageInfo": {
                            "hasNextPage": False,
                            "endCursor": None,
                        },
                    }
                }
            }
        }

        def fake_api(path):
            expected = (
                f"/repos/{REPOSITORY}/issues/101/timeline?per_page=100"
            )
            if path == expected:
                return timeline
            raise AssertionError(f"Unexpected REST endpoint: {path}")

        with (
            mock.patch.object(validate, "gh_api", side_effect=fake_api),
            mock.patch.object(
                validate,
                "gh_graphql",
                return_value=graphql_data,
            ),
        ):
            resolved_reference, post_reference_edit = (
                validate._load_issue_temporal_metadata(
                    REPOSITORY,
                    101,
                    101,
                )
            )

        self.assertIsNone(post_reference_edit)

        issue = validate.IssueRecord(
            number=101,
            url=f"https://github.com/{REPOSITORY}/issues/101",
            created_at=validate.parse_utc_timestamp(
                "2026-01-01T00:00:00Z"
            ),
            body=ISSUE_BODY_YES,
            is_historical=True,
            reference_at=resolved_reference,
            post_reference_edit_at=None,
            temporal_check_complete=True,
            temporal_check_source=(
                "github_timeline_and_graphql_user_content_edits"
            ),
        )

        context = validate.ValidationContext(
            repo=REPOSITORY,
            pr_number=101,
            pr={
                "number": 101,
                "created_at": "2026-12-02T09:00:00Z",
            },
            body="",
            head_sha="a" * 40,
            tree=[],
            tree_by_path={},
            effective_at=validate.parse_utc_timestamp(
                "2026-12-01T00:00:00Z"
            ),
            issues={101: issue},
            pr_created_at=validate.parse_utc_timestamp(
                "2026-12-02T09:00:00Z"
            ),
        )

        self.assertIsNone(issue.post_reference_edit_at)

        validate.check_03_issue_policy_declarations(
            context,
            {
                101: ("YES", [EVIDENCE_A]),
            },
        )

    def test_pre_policy_pr_keeps_legacy_issue_declaration_path(self):
        issue = validate.IssueRecord(
            number=101,
            url=f"https://github.com/{REPOSITORY}/issues/101",
            created_at=validate.parse_utc_timestamp(
                "2025-01-01T00:00:00Z"
            ),
            body=ISSUE_BODY_UNDECLARED,
            is_historical=True,
        )

        context = validate.ValidationContext(
            repo=REPOSITORY,
            pr_number=101,
            pr={
                "number": 101,
                "created_at": "2025-11-30T00:00:00Z",
            },
            body="",
            head_sha="a" * 40,
            tree=[],
            tree_by_path={},
            effective_at=validate.parse_utc_timestamp(
                "2026-12-01T00:00:00Z"
            ),
            issues={101: issue},
            pr_created_at=validate.parse_utc_timestamp(
                "2025-11-30T00:00:00Z"
            ),
        )

        with mock.patch.object(
            validate,
            "_load_issue_temporal_metadata",
            side_effect=AssertionError(
                "pre-policy PR must not request new temporal metadata"
            ),
        ):
            validate.check_03_issue_policy_declarations(
                context,
                {
                    101: ("LEGACY_UNDECLARED", []),
                },
            )

    def test_user_content_edits_pagination_count_mismatch_fails_closed(self):
        graphql_data = {
            "repository": {
                "issue": {
                    "userContentEdits": {
                        "totalCount": 2,
                        "nodes": [
                            {
                                "editedAt": "2026-12-02T09:00:00Z",
                            }
                        ],
                        "pageInfo": {
                            "hasNextPage": False,
                            "endCursor": None,
                        },
                    }
                }
            }
        }

        with mock.patch.object(
            validate,
            "gh_graphql",
            return_value=graphql_data,
        ):
            with self.assertRaises(
                validate.IncompleteValidationError
            ) as caught:
                validate._issue_user_content_edit_times(
                    REPOSITORY,
                    101,
                )

        self.assertIn("incomplete", str(caught.exception))
        self.assertIn("expected 2", str(caught.exception))
        self.assertIn("received 1", str(caught.exception))

    def test_graphql_user_content_edits_error_fails_closed(self):
        with mock.patch.object(
            validate,
            "gh_graphql",
            side_effect=validate.IncompleteValidationError(
                "GitHub GraphQL query failed: Resource not accessible"
            ),
        ):
            with self.assertRaises(
                validate.IncompleteValidationError
            ) as caught:
                validate._issue_user_content_edit_times(
                    REPOSITORY,
                    101,
                )

        self.assertIn(
            "Resource not accessible",
            str(caught.exception),
        )


class ProductionEffectiveTimeBoundaryTests(unittest.TestCase):
    def test_workflow_effective_time_matches_the_pinned_policy_boundary(self):
        found = read_production_effective_time()
        self.assertEqual(
            found,
            PINNED_EFFECTIVE_AT,
            msg=(
                "AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC is "
                f"{found!r}, not the pinned {PINNED_EFFECTIVE_AT!r}. That "
                "literal decides which PRs must declare and the wording of "
                "the exemption notice, so moving it inverts the verdict for a "
                "whole class of PRs and fails in the silent-pass direction "
                "(#1063)"
            ),
        )
        # A literal the validator cannot parse would fail the gate closed on
        # every PR, so pin the shape too.
        validate.parse_utc_timestamp(found)

    def test_silent_pr_fails_on_both_sides_of_the_production_effective_time(
        self,
    ):
        # Worlds are anchored on the pinned boundary, not on whatever the
        # workflow currently says. Before the fail-open hole was closed the
        # day-before world was exempt; it is not any more, because the
        # declaration is required unconditionally. What the literal still
        # decides is the Issue-side historical status, so the test keeps
        # pinning the boundary while asserting the new verdict.
        boundary = validate.parse_utc_timestamp(PINNED_EFFECTIVE_AT)
        before = (boundary - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        after = (boundary + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        undeclared_pr = "## Related issue(s)\n\n#101\n"

        def run_at(stamp):
            world = make_valid_world(
                issue_created=stamp,
                pr_created=stamp,
                issue_body=ISSUE_BODY_UNDECLARED,
                pr_body=undeclared_pr,
            )
            for name, value in (
                ("gh_api", world["api"]),
                ("gh_tree", world["tree"]),
                ("gh_blob_text", world["blob_text"]),
            ):
                patcher = mock.patch.object(validate, name, value)
                patcher.start()
                self.addCleanup(patcher.stop)
            output = io.StringIO()
            with mock.patch.dict(
                os.environ,
                {
                    "AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC":
                        read_production_effective_time(),
                    "GITHUB_REPOSITORY": REPOSITORY,
                    "PR_NUMBER": "101",
                    "GITHUB_TOKEN": "offline-test-token",
                },
            ), contextlib.redirect_stdout(output):
                result = validate.main([])
            return result, output.getvalue()

        result, output = run_at(before)
        self.assertEqual(
            result,
            1,
            msg=(
                f"a silent PR opened {before} must now fail: the declaration "
                "is required on both sides of the boundary; verdict was "
                f"{output.strip()!r}"
            ),
        )
        self.assertIn("PR: missing AI-assisted work declaration", output)
        self.assertNotIn("NOT_APPLICABLE", output)

        result, output = run_at(after)
        self.assertNotEqual(
            result,
            0,
            msg=(
                f"a PR opened {after} is after the effective time and must "
                "declare, but AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC is "
                f"{read_production_effective_time()!r} (pinned to "
                f"{PINNED_EFFECTIVE_AT!r})"
            ),
        )
class ReferenceLineNormalizationOrderTests(unittest.TestCase):
    def test_inline_backticks_bullet_backticks_and_bare_bullet_match(self):
        path = support.EVIDENCE_A
        values = (
            f"`{path}`",
            f"- `{path}`",
            f"- {path}",
        )

        for value in values:
            with self.subTest(value=value):
                self.assertEqual(
                    validate._parse_reference_lines(value, "test"),
                    [path],
                )

    def test_na_single_line_still_returns_empty_list(self):
        self.assertEqual(
            validate._parse_reference_lines("N/A", "test"),
            [],
        )
        self.assertEqual(
            validate._parse_reference_lines("- `N/A`", "test"),
            [],
        )

    def test_na_cannot_be_combined_with_a_path(self):
        with self.assertRaisesRegex(
            validate.ValidationError,
            "N/A cannot be combined with evidence paths",
        ):
            validate._parse_reference_lines(
                f"N/A\n- `{support.EVIDENCE_A}`",
                "test",
            )

    def test_empty_input_still_reports_no_evidence_references(self):
        with self.assertRaisesRegex(
            validate.ValidationError,
            "no evidence references",
        ):
            validate._parse_reference_lines(" \n", "test")
class ExtractFieldMarkdownCodeTests(unittest.TestCase):
    def test_fenced_issue_example_is_not_a_field_declaration(self):
        bodies = (
            "```text\n"
            "Session evidence reference(s):\n"
            f"{support.EVIDENCE_A}\n"
            "```\n",
            "~~~markdown\n"
            "Session evidence reference(s):\n"
            f"{support.EVIDENCE_A}\n"
            "~~~\n",
        )

        for body in bodies:
            with self.subTest(body=body):
                self.assertIsNone(
                    validate._extract_field(
                        body,
                        "Session evidence reference(s)",
                    )
                )

    def test_field_immediately_after_fence_is_still_recognised(self):
        body = (
            "```text\n"
            "Session evidence reference(s):\n"
            "example-only\n"
            "```\n"
            "Session evidence reference(s): "
            f"{support.EVIDENCE_A}\n"
        )

        self.assertEqual(
            validate._extract_field(
                body,
                "Session evidence reference(s)",
            ),
            support.EVIDENCE_A,
        )

    def test_inline_code_label_is_not_a_field_declaration(self):
        body = (
            "The example label is "
            "`Session evidence reference(s):` "
            "and is not a declaration.\n"
        )

        self.assertIsNone(
            validate._extract_field(
                body,
                "Session evidence reference(s)",
            )
        )

    def test_unclosed_fence_does_not_hide_prior_declaration(self):
        body = (
            "Session evidence reference(s): "
            f"{support.EVIDENCE_A}\n"
            "\n"
            "```text\n"
            "Session evidence reference(s):\n"
            "example-only"
        )

        self.assertEqual(
            validate._extract_field(
                body,
                "Session evidence reference(s)",
            ),
            support.EVIDENCE_A,
        )

    def test_unclosed_fence_hides_declarations_after_its_opening(self):
        body = (
            "```text\n"
            "example-only\n"
            "Session evidence reference(s):\n"
            f"{support.EVIDENCE_A}\n"
        )

        self.assertIsNone(
            validate._extract_field(
                body,
                "Session evidence reference(s)",
            )
        )


class SessionEvidenceBlockerRegressionTests(unittest.TestCase):
    """Regressions for the 2026-11-30 Session Evidence blocker triage.

    Each test pins one accepted ruling: `issue_refs: []` is legal, Markdown
    emphasis around a label is presentation only, and `Session evidence` is an
    exact alias of `Session evidence reference(s)`. None of these widen the
    value requirements.
    """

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
        self.patch_validate("gh_tree", world["tree"])
        self.patch_validate("gh_blob_text", world["blob_text"])
        return world

    def make_valid_world(self, **kwargs):
        return self.install_world(support.make_valid_world(**kwargs))

    def capture_validator(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = run_validator()
        return result, output.getvalue()

    @staticmethod
    def _manifest_with_inline_empty_issue_refs(entry):
        text = support.make_manifest([entry])
        return text.replace(
            '    issue_refs:\n      - "%s"\n' % entry["issue_refs"][0],
            "    issue_refs: []\n",
        )

    # --- A: `issue_refs: []` is a legal spelling -------------------------

    def test_manifest_accepts_inline_empty_issue_refs(self):
        entry = support.make_entry(101)
        entries = validate.parse_manifest_session_entries(
            self._manifest_with_inline_empty_issue_refs(entry),
            MANIFEST,
        )
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["issue_refs"], [])

    def test_manifest_accepts_empty_block_issue_refs(self):
        entry = support.make_entry(101)
        text = support.make_manifest([entry]).replace(
            '    issue_refs:\n      - "%s"\n' % entry["issue_refs"][0],
            "    issue_refs:\n",
        )
        entries = validate.parse_manifest_session_entries(text, MANIFEST)
        self.assertEqual(entries[0]["issue_refs"], [])

    def test_manifest_accepts_non_empty_block_issue_refs(self):
        entry = support.make_entry(101)
        entries = validate.parse_manifest_session_entries(
            support.make_manifest([entry]),
            MANIFEST,
        )
        self.assertEqual(entries[0]["issue_refs"], [entry["issue_refs"][0]])

    def test_manifest_rejects_duplicate_issue_refs_declarations(self):
        entry = support.make_entry(101)
        text = support.make_manifest([entry]).replace(
            '    issue_refs:\n      - "%s"\n' % entry["issue_refs"][0],
            "    issue_refs: []\n"
            "    issue_refs:\n"
            '      - "%s"\n' % entry["issue_refs"][0],
        )
        with self.assertRaises(validate.ValidationError) as raised:
            validate.parse_manifest_session_entries(text, MANIFEST)
        self.assertIn("duplicate field issue_refs", str(raised.exception))

    def test_manifest_rejects_inline_then_block_issue_refs(self):
        entry = support.make_entry(101)
        text = support.make_manifest([entry]).replace(
            '    issue_refs:\n      - "%s"\n' % entry["issue_refs"][0],
            "    issue_refs:\n"
            '      - "%s"\n'
            "    issue_refs: []\n" % entry["issue_refs"][0],
        )
        with self.assertRaises(validate.ValidationError) as raised:
            validate.parse_manifest_session_entries(text, MANIFEST)
        self.assertIn("duplicate field issue_refs", str(raised.exception))

    def test_inline_empty_issue_refs_keeps_mapping_consistency(self):
        # A pre-policy Issue with no declaration: the manifest entry carries
        # no issue_refs and the PR row is LEGACY_UNDECLARED/N/A. The historical
        # path must still resolve, which proves the empty list did not disable
        # the OD-A2/OD-A3 mapping checks.
        entry = support.make_entry(101)
        world = self.make_valid_world(
            entries=[entry],
            issue_created="2031-01-01T00:00:00Z",
            issue_body=ISSUE_BODY_UNDECLARED,
            pr_body=support.make_pr_body(
                number=101,
                refs=[EVIDENCE_A],
                issue_status="LEGACY_UNDECLARED",
                issue_refs=[],
            ),
        )
        _install_text(
            world,
            MANIFEST,
            self._manifest_with_inline_empty_issue_refs(entry),
        )
        result, output = self.capture_validator()
        self.assertEqual(result, 0, output)
        self.assertIn("AI-SESSION-EVIDENCE: NOT_APPLICABLE", output)

    # --- B: Markdown emphasis around a label -----------------------------

    def test_bold_label_inline_field_is_recognised(self):
        body = "- **AI-assisted work:** YES"
        self.assertEqual(
            validate._extract_field(body, "AI-assisted work"),
            "YES",
        )

    def test_underscore_label_inline_field_is_recognised(self):
        body = "- __AI-assisted work__: NO"
        self.assertEqual(
            validate._extract_field(body, "AI-assisted work"),
            "NO",
        )

    def test_bold_label_heading_field_is_recognised(self):
        body = "## **AI-assisted work**\n\nYES\n"
        self.assertEqual(
            validate._extract_field(body, "AI-assisted work"),
            "YES",
        )

    def test_bold_label_does_not_hide_an_unknown_field(self):
        body = "- **Made-up field:** YES"
        self.assertIsNone(validate._extract_field(body, "AI-assisted work"))

    def test_bold_value_still_fails_the_yes_no_enumeration(self):
        body = "- **AI-assisted work:** MAYBE"
        with self.assertRaises(validate.ValidationError) as raised:
            validate._parse_status(
                validate._extract_field(body, "AI-assisted work"),
                "PR",
            )
        self.assertIn("AI-assisted work must be YES or NO", str(raised.exception))

    def test_bold_label_full_run_still_requires_evidence(self):
        world = self.make_valid_world()
        world["pr"]["body"] = world["pr"]["body"].replace(
            "## AI-assisted work\n\nYES",
            "- **AI-assisted work:** YES",
        )
        result, output = self.capture_validator()
        self.assertEqual(result, 0, output)

    # --- C: exact `Session evidence` alias --------------------------------

    def test_short_session_evidence_alias_is_read(self):
        body = f"- **Session evidence:** {EVIDENCE_A}"
        self.assertEqual(
            validate._extract_field(body, "Session evidence reference(s)"),
            EVIDENCE_A,
        )

    def test_long_session_evidence_name_still_works(self):
        body = f"- Session evidence reference(s): {EVIDENCE_A}"
        self.assertEqual(
            validate._extract_field(body, "Session evidence reference(s)"),
            EVIDENCE_A,
        )

    def test_alias_is_one_field_not_two(self):
        # Both spellings resolve through the same canonical label, so a value
        # written under the short form is the value the long form reads.
        body = f"- Session evidence: {EVIDENCE_A}"
        self.assertEqual(
            validate._extract_field(body, "Session evidence reference(s)"),
            validate._extract_field(body, "Session evidence"),
        )

    def test_session_evidence_section_heading_is_not_the_field(self):
        # A prose section titled "Session evidence" must not be captured as
        # the reference list; only the inline bullet declares the field.
        body = (
            "- **Session evidence:** "
            f"{EVIDENCE_A}\n"
            "\n"
            "## Session Evidence\n"
            "\n"
            "This section explains the evidence in prose.\n"
        )
        self.assertEqual(
            validate._extract_field(body, "Session evidence reference(s)"),
            EVIDENCE_A,
        )

    def test_alias_with_empty_value_fails(self):
        body = "- Session evidence:\n- AI-assisted work: YES"
        with self.assertRaises(validate.ValidationError) as raised:
            validate._parse_reference_lines(
                validate._extract_field(body, "Session evidence reference(s)"),
                "PR",
            )
        self.assertIn("no evidence references", str(raised.exception))

    def test_alias_yes_with_na_still_fails(self):
        world = self.make_valid_world()
        world["pr"]["body"] = world["pr"]["body"].replace(
            f"## Session evidence reference(s)\n\n{EVIDENCE_A}",
            "## Session evidence reference(s)\n\nN/A",
        )
        result, output = self.capture_validator()
        self.assertNotEqual(result, 0, output)
        self.assertIn("PR: YES requires evidence references", output)

    def test_alias_yes_with_missing_path_still_fails(self):
        missing = "14-ai-development/work-items/AID-2026-001/evidence/absent.md"
        world = self.make_valid_world()
        world["pr"]["body"] = world["pr"]["body"].replace(
            f"## Session evidence reference(s)\n\n{EVIDENCE_A}",
            f"## Session evidence reference(s)\n\n{missing}",
        )
        result, output = self.capture_validator()
        self.assertNotEqual(result, 0, output)
        self.assertIn("path does not exist in PR Head Git tree", output)


class NoRelatedIssueDeclarationTests(unittest.TestCase):
    def test_exact_none_is_accepted(self):
        body = (
            "## Related issue(s)\n"
            "NONE\n"
        )
        self.assertEqual(
            validate.parse_related_issues(body, REPOSITORY),
            [],
        )

    def test_empty_related_issue_field_is_rejected(self):
        body = "## Related issue(s)\n\n"
        with self.assertRaisesRegex(
            validate.ValidationError,
            "no parseable Related Issues",
        ):
            validate.parse_related_issues(body, REPOSITORY)

    def test_malformed_none_values_are_rejected(self):
        for value in (
            "none",
            "NONE.",
            "NONE, #101",
            "NONE —no related Issue",
            "NONE #101",
        ):
            with self.subTest(value=value):
                body = f"Related issue(s): {value}\n"
                with self.assertRaises(validate.ValidationError):
                    validate.parse_related_issues(body, REPOSITORY)

    def test_owning_issue_alias_cannot_declare_none(self):
        body = "Owning Issue: NONE\n"
        with self.assertRaisesRegex(
            validate.ValidationError,
            "canonical Related issue",
        ):
            validate.parse_related_issues(body, REPOSITORY)

    def test_none_and_a_second_heading_field_are_ambiguous(self):
        body = (
            "Related issue(s): NONE\n"
            "## Related issue(s)\n"
            "#101\n"
        )
        with self.assertRaises(validate.ValidationError):
            validate.parse_related_issues(body, REPOSITORY)

    def test_empty_mapping_table_is_accepted_only_with_none(self):
        body = (
            "Related issue(s): NONE\n\n"
            "| Related Issue | Issue AI-assisted work | "
            "Evidence refs for this Issue |\n"
            "| --- | --- | --- |\n"
        )
        self.assertEqual(
            validate.parse_pr_issue_table(body, REPOSITORY),
            {},
        )

    def test_empty_mapping_table_without_none_is_rejected(self):
        body = (
            "Related issue(s): #101\n\n"
            "| Related Issue | Issue AI-assisted work | "
            "Evidence refs for this Issue |\n"
            "| --- | --- | --- |\n"
        )
        with self.assertRaisesRegex(
            validate.ValidationError,
            "no Issue rows",
        ):
            validate.parse_pr_issue_table(body, REPOSITORY)

    def test_none_with_mapping_data_row_is_rejected(self):
        body = (
            "Related issue(s): NONE\n\n"
            "| Related Issue | Issue AI-assisted work | "
            "Evidence refs for this Issue |\n"
            "| --- | --- | --- |\n"
            "| #101 | LEGACY_UNDECLARED | N/A |\n"
        )
        with self.assertRaisesRegex(
            validate.ValidationError,
            "cannot be combined",
        ):
            validate.parse_pr_issue_table(body, REPOSITORY)

    def test_none_with_empty_mapping_table_and_following_two_column_tables(self):
        body = (
            "## Related issue(s)\n\n"
            "NONE\n\n"
            "## AI-assisted work\n\n"
            "NO\n\n"
            "## Session evidence reference(s)\n\n"
            "N/A\n\n"
            "| Related Issue | Issue AI-assisted work | "
            "Evidence refs for this Issue |\n"
            "| --- | --- | --- |\n"
            "\n"
            "## Verification\n\n"
            "| Command | Result |\n"
            "| --- | --- |\n"
            "| pytest | pass |\n\n"
            "| State | APPROVED_TOOLS_CATALOG_SHA256 |\n"
            "| --- | --- |\n"
            "| APPROVED | deadbeef |\n"
        )
        self.assertEqual(
            validate.parse_pr_issue_table(body, REPOSITORY),
            {},
        )

    def test_mapping_table_with_three_column_data_row_is_accepted(self):
        body = (
            "| Related Issue | Issue AI-assisted work | "
            "Evidence refs for this Issue |\n"
            "| --- | --- | --- |\n"
            "| https://github.com/oahcom/"
            "AiMemoryBrainArchitecture/issues/101 | "
            "YES | evidence.md |\n"
        )
        self.assertEqual(
            validate.parse_pr_issue_table(body, REPOSITORY),
            {101: ("YES", ["evidence.md"])},
        )

    def test_mapping_table_rejects_two_column_data_row(self):
        body = (
            "| Related Issue | Issue AI-assisted work | "
            "Evidence refs for this Issue |\n"
            "| --- | --- | --- |\n"
            "| https://github.com/oahcom/"
            "AiMemoryBrainArchitecture/issues/101 | "
            "YES | evidence.md |\n"
            "| Command | Result |\n"
        )
        with self.assertRaisesRegex(
            validate.ValidationError,
            "each row must have exactly three columns",
        ):
            validate.parse_pr_issue_table(body, REPOSITORY)

    def test_none_with_empty_mapping_table_and_following_prose_is_accepted(self):
        body = (
            "Related issue(s): NONE\n\n"
            "| Related Issue | Issue AI-assisted work | "
            "Evidence refs for this Issue |\n"
            "| --- | --- | --- |\n"
            "\n"
            "Some prose paragraph after the table.\n"
        )
        self.assertEqual(
            validate.parse_pr_issue_table(body, REPOSITORY),
            {},
        )


if __name__ == "__main__":
    unittest.main()

class MarkdownSessionEvidenceRegressionTests(unittest.TestCase):

    def test_inline_code_mask_uses_real_backreference(self):
        line = "The example is `Session evidence reference(s):` here"
        masked = validate._mask_inline_code_spans(line)
        self.assertEqual(len(masked), len(line))
        self.assertNotIn("Session evidence reference(s)", masked)

    def test_inline_code_label_is_not_a_field_declaration(self):
        body = (
            "## Session evidence reference(s)\n"
            "- <P>\n"
            "- `AI-assisted work`: YES\n"
        )
        self.assertEqual(
            validate._extract_field(
                body,
                "Session evidence reference(s)",
            ),
            "- <P>",
        )
        self.assertIsNone(
            validate._extract_field(body, "AI-assisted work")
        )

    def test_bold_field_terminates_previous_field(self):
        body = (
            "## Session evidence reference(s)\n"
            "- <P>\n"
            "**AI-assisted work:** YES\n"
        )
        self.assertEqual(
            validate._extract_field(
                body,
                "Session evidence reference(s)",
            ),
            "- <P>",
        )
        self.assertEqual(
            validate._extract_field(body, "AI-assisted work"),
            "YES",
        )

    def test_backtick_wrapped_field_is_not_a_declaration(self):
        body = (
            "## Session evidence reference(s)\n"
            "- <P>\n"
            "- `AI-assisted work`: YES\n"
        )
        self.assertIsNone(
            validate._extract_field(body, "AI-assisted work")
        )

    def test_four_space_indented_code_does_not_declare_field(self):
        body = (
            "Example:\n"
            "\n"
            "    AI-assisted work: YES\n"
        )
        self.assertIsNone(
            validate._extract_field(body, "AI-assisted work")
        )

    def test_indented_fence_inside_list_is_ignored(self):
        body = (
            "## Session evidence reference(s)\n"
            "- real-path\n"
            "\n"
            "    ```text\n"
            "    AI-assisted work: YES\n"
            "    ```\n"
        )
        self.assertEqual(
            validate._extract_field(
                body,
                "Session evidence reference(s)",
            ),
            "- real-path",
        )

    def test_list_continuation_is_not_indented_code(self):
        body = (
            "## Session evidence reference(s)\n"
            "- first-path\n"
            "    continuation text\n"
        )
        self.assertEqual(
            validate._extract_field(
                body,
                "Session evidence reference(s)",
            ),
            "- first-path\n    continuation text",
        )

    def test_fenced_mapping_example_does_not_win(self):
        body = (
            "```markdown\n"
            "| Related Issue | Issue AI-assisted work | "
            "Evidence refs for this Issue |\n"
            "| --- | --- | --- |\n"
            "| #9999 | YES | fake-path |\n"
            "```\n"
            "\n"
            "| Related Issue | Issue AI-assisted work | "
            "Evidence refs for this Issue |\n"
            "| --- | --- | --- |\n"
            "| #1700 | YES | real-path |\n"
        )
        self.assertEqual(
            validate.parse_pr_issue_table(body, REPOSITORY),
            {1700: ("YES", ["real-path"])},
        )

    def test_inline_code_issue_reference_is_ignored(self):
        body = (
            "## Related issue(s)\n"
            "- #1700 (see `#1` doc)\n"
        )
        self.assertEqual(
            validate.parse_related_issues(body, REPOSITORY),
            [1700],
        )

    def test_escaped_issue_hash_is_not_a_reference(self):
        body = "## Related issue(s)\n- \\#123\n"
        with self.assertRaisesRegex(
            validate.ValidationError,
            "no parseable Related Issues",
        ):
            validate.parse_related_issues(body, REPOSITORY)

    def test_reference_line_normalization(self):
        cases = (
            ("- `P`", ["P"]),
            ("- **`P`**", ["P"]),
            ("- `P`.", ["P"]),
            ("+ `P`", ["P"]),
            ("- [P](https://example.invalid)", ["P"]),
            ("- <code>P</code>", ["P"]),
        )
        for source, expected in cases:
            with self.subTest(source=source):
                self.assertEqual(
                    validate._parse_reference_lines(source, "test"),
                    expected,
                )

    def test_reference_with_trailing_comment_is_rejected(self):
        with self.assertRaises(validate.ValidationError):
            validate._parse_reference_lines(
                "- `P` (round 2)",
                "test",
            )

    def test_inline_code_none_is_not_no_issue_declaration(self):
        body = "## Related issue(s)\n- `NONE`\n"
        with self.assertRaises(validate.ValidationError):
            validate.parse_related_issues(body, REPOSITORY)

    def test_duplicate_real_none_declarations_still_fail(self):
        body = (
            "Related issue(s): NONE\n"
            "## Related issue(s)\n"
            "NONE\n"
        )
        with self.assertRaises(validate.ValidationError):
            validate.parse_related_issues(body, REPOSITORY)

    def test_manifest_issue_refs_inline_empty_list_is_accepted(self):
        entry = support.make_entry(1700)
        manifest = support.make_manifest([entry])
        manifest = manifest.replace(
            "    issue_refs:\n"
            f'      - "{validate._canonical_issue_url(1700, REPOSITORY)}"\n',
            "    issue_refs: []\n",
        )
        result = validate.parse_manifest_session_entries(
            manifest,
            "manifest.yaml",
        )
        self.assertEqual(result[0]["issue_refs"], [])

    def test_manifest_issue_refs_eight_space_items_are_preserved(self):
        entry = support.make_entry(1700)
        manifest = support.make_manifest([entry])
        manifest = manifest.replace(
            "      - ",
            "        - ",
        )
        result = validate.parse_manifest_session_entries(
            manifest,
            "manifest.yaml",
        )
        self.assertEqual(
            result[0]["issue_refs"],
            [validate._canonical_issue_url(1700, REPOSITORY)],
        )

    def test_manifest_duplicate_issue_refs_declaration_is_rejected(self):
        entry = support.make_entry(1700)
        manifest = support.make_manifest([entry])
        manifest = manifest.replace(
            "    issue_refs:\n",
            "    issue_refs: []\n    issue_refs:\n",
            1,
        )
        with self.assertRaises(validate.ValidationError):
            validate.parse_manifest_session_entries(
                manifest,
                "manifest.yaml",
            )

    def test_fenced_role_heading_does_not_satisfy_evidence_role_requirement(self):
        evidence_doc = (
            "# Session Evidence\n\n"
            "```markdown\n"
            "## Session role / use case\n"
            "Example inside fenced code block\n"
            "```\n\n"
            "## Actual AI input\n"
            "Prompt text.\n\n"
            "## AI-visible output\n"
            "Output text.\n"
        )
        with self.assertRaisesRegex(
            validate.ValidationError,
            "missing Session role / use case",
        ):
            validate._validate_evidence_document(
                evidence_doc,
                "evidence.md",
            )

    def test_tilde_fenced_role_heading_does_not_satisfy_evidence_role_requirement(self):
        evidence_doc = (
            "# Session Evidence\n\n"
            "~~~markdown\n"
            "## 1. Session role / use case\n"
            "Example inside tilde fenced code block\n"
            "~~~\n\n"
            "## Actual AI input\n"
            "Prompt text.\n\n"
            "## AI-visible output\n"
            "Output text.\n"
        )
        with self.assertRaisesRegex(
            validate.ValidationError,
            "missing Session role / use case",
        ):
            validate._validate_evidence_document(
                evidence_doc,
                "evidence.md",
            )

    def test_approximate_role_headings_are_rejected(self):
        for bad_heading in (
            "## Session role / use case notes",
            "## 1. Session role / use case notes",
            "## Role playing",
            "## Session role: extra context",
            "## Role summary",
        ):
            with self.subTest(bad_heading=bad_heading):
                evidence_doc = (
                    "# Session Evidence\n\n"
                    f"{bad_heading}\n"
                    "Not an exact role heading.\n\n"
                    "## Actual AI input\n"
                    "Prompt text.\n\n"
                    "## AI-visible output\n"
                    "Output text.\n"
                )
                with self.assertRaisesRegex(
                    validate.ValidationError,
                    "missing Session role / use case",
                ):
                    validate._validate_evidence_document(
                        evidence_doc,
                        "evidence.md",
                    )
