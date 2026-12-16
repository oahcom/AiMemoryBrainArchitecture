"""Automated acceptance and adversarial tests for the Session Evidence Gate."""

from tests.session_evidence.validate_test_helpers import (
    EFFECTIVE_AT,
    EVIDENCE_A,
    EVIDENCE_B,
    EVIDENCE_TEXT_A,
    HEAD_SHA,
    ISSUE_BODY_NO,
    ISSUE_BODY_UNDECLARED,
    ISSUE_BODY_YES,
    ISSUE_TEMPLATE_PATH,
    MANIFEST,
    PROMPT_A,
    PROMPT_B,
    PROMPT_BYTES_A,
    PROMPT_BYTES_B,
    REPOSITORY,
    TEMPLATE_PATH,
    SessionEvidenceValidatorTestBase,
    _install_evidence_text,
    _install_manifest_text,
    _install_text,
    _legacy_manifest_text,
    assert_missing,
    fill_pull_request_template,
    issue_url,
    make_blob,
    make_context,
    make_entry,
    make_manifest,
    make_pr_body,
    make_valid_world,
    mock,
    os,
    re,
    run_validator,
    support,
    tempfile,
    timedelta,
    unittest,
    validate,
    hashlib,
    io,
    contextlib,
)


class SessionEvidenceValidatorTests(SessionEvidenceValidatorTestBase):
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
