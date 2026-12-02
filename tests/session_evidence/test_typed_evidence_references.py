"""Acceptance tests for typed session-evidence references (paths + ids).

Owner ruling recorded on #2347: a session record or a CI run is not a
repository file, so `Session evidence reference(s)` accepts typed identifiers
next to paths. The type is what keeps the field machine-checkable: a bare
string, an unregistered prefix, or a `commit:` SHA the repository does not
hold must still fail.
"""

import contextlib
import io
import os
import unittest
from unittest import mock

from scripts.governance.session_evidence import validate

from tests.session_evidence.support import (
    EFFECTIVE_AT,
    EVIDENCE_A,
    ISSUE_BODY_YES,
    REPOSITORY,
    make_pr_body,
    make_valid_world,
)

CONVERSATION = "conversation:6b1015a0-1234-8000-9abc-0123456789ab"
COMMIT = "commit:73c5123b78"
CI_RUN = "ci-run:46881866206"


def run_validator():
    return validate.main([])


class TypedEvidenceReferenceTests(unittest.TestCase):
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

    def install_world(self, world, commit_exists=True):
        self.patch_validate("gh_tree", world["tree"])
        self.patch_validate("gh_blob_text", world["blob_text"])
        self.patch_validate("gh_graphql", world["graphql"])

        def api(path, allow_missing=False):
            if path.startswith(f"/repos/{REPOSITORY}/commits/"):
                if commit_exists:
                    return {"sha": path.rsplit("/", 1)[-1]}
                if allow_missing:
                    raise validate.ApiObjectMissing(path)
                raise AssertionError("commit lookup must allow_missing")
            return world["api"](path)

        self.patch_validate("gh_api", api)
        return world

    def capture(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = run_validator()
        return result, output.getvalue()

    def body(self, refs):
        return make_pr_body(refs=refs, issue_refs=refs)

    # A. The old, path-only declaration still passes unchanged.
    def test_a_path_only_declaration_still_passes(self):
        self.install_world(make_valid_world())
        result, output = self.capture()
        self.assertEqual(result, 0, output)
        self.assertIn("AI-SESSION-EVIDENCE: PRESENT", output)

    # B. A typed identifier is evidence without a repository file.
    def test_b_conversation_identifier_passes(self):
        world = make_valid_world(
            pr_body=self.body([CONVERSATION]),
            issue_body=ISSUE_BODY_YES.replace(EVIDENCE_A, CONVERSATION),
        )
        self.install_world(world)
        result, output = self.capture()
        self.assertEqual(result, 0, output)

    # E. Paths and every identifier kind mix on one comma-separated line.
    def test_e_mixed_declaration_passes(self):
        refs = [
            ", ".join([EVIDENCE_A, CONVERSATION, COMMIT, CI_RUN])
        ]
        world = make_valid_world(pr_body=self.body(refs))
        self.install_world(world)
        result, output = self.capture()
        self.assertEqual(result, 0, output)

    # C1. An empty field is not evidence.
    def test_c1_empty_value_fails(self):
        world = make_valid_world(
            pr_body=make_pr_body(refs=[""], issue_refs=[""], status="YES")
        )
        self.install_world(world)
        result, output = self.capture()
        self.assertEqual(result, 1, output)
        self.assertIn("no evidence references", output)

    # C2. A bare word is not a path and not an identifier.
    def test_c2_bare_word_fails(self):
        world = make_valid_world(pr_body=self.body(["conversation"]))
        self.install_world(world)
        result, output = self.capture()
        self.assertEqual(result, 1, output)
        self.assertIn(
            "does not exist in PR Head Git tree: conversation",
            output,
        )

    # C3. An unregistered prefix is refused, not read as a path.
    def test_c3_unknown_prefix_fails(self):
        world = make_valid_world(pr_body=self.body(["foo:bar"]))
        self.install_world(world)
        result, output = self.capture()
        self.assertEqual(result, 1, output)
        self.assertIn("unsupported evidence reference prefix: foo:", output)

    # C4. Prose is not a reference.
    def test_c4_prose_fails(self):
        world = make_valid_world(
            pr_body=self.body(["see the session transcript"])
        )
        self.install_world(world)
        result, output = self.capture()
        self.assertEqual(result, 1, output)
        self.assertIn("malformed evidence reference", output)

    # C5. A typed prefix with an empty or malformed value is not a wildcard.
    def test_c5_malformed_typed_value_fails(self):
        for reference, expected in (
            ("conversation:", "malformed conversation evidence reference"),
            ("commit:zzz", "malformed commit evidence reference"),
            ("ci-run:46a", "malformed ci-run evidence reference"),
        ):
            with self.subTest(reference=reference):
                validate._COMMIT_REFERENCE_CACHE.clear()
                world = make_valid_world(pr_body=self.body([reference]))
                self.install_world(world)
                result, output = self.capture()
                self.assertEqual(result, 1, output)
                self.assertIn(expected, output)

    # D. A well-formed SHA the repository does not hold is a violation,
    #    not incomplete evidence: the declaration is wrong.
    def test_d_missing_commit_object_fails(self):
        world = make_valid_world(pr_body=self.body([COMMIT]))
        self.install_world(world, commit_exists=False)
        result, output = self.capture()
        self.assertEqual(result, 1, output)
        self.assertIn(
            "commit evidence object does not exist: 73c5123b78",
            output,
        )

    # F. Hex case is presentation; the same identifier twice is a duplicate.
    def test_f_case_variant_duplicate_fails(self):
        upper = "conversation:6B1015A0-1234-8000-9ABC-0123456789AB"
        world = make_valid_world(
            pr_body=self.body([CONVERSATION, upper])
        )
        self.install_world(world)
        result, output = self.capture()
        self.assertEqual(result, 1, output)
        self.assertIn("duplicate evidence references", output)


if __name__ == "__main__":
    unittest.main()
