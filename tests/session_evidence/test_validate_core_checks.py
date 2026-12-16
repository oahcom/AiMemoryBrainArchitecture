"""Core Session Evidence Gate policy and field validation tests."""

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


class SessionEvidenceCoreChecksTests(SessionEvidenceValidatorTestBase):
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
