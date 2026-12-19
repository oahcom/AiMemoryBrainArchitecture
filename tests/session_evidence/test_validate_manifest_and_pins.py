"""Manifest entry, head tree, summary, and GitHub helper tests."""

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


class SessionEvidenceManifestAndPinsTests(SessionEvidenceValidatorTestBase):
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
