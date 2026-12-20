"""Tests for the create-only claim tool, the claim checker and the workflow."""
from __future__ import annotations

import base64
import contextlib
import hashlib
import http.client
import io
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest import mock
from pathlib import Path

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import check_work_item_claims as checker  # noqa: E402
import claim_work_item_id as claim_tool  # noqa: E402
from claim_work_item_id_test_fixtures import (  # noqa: E402
    CountingApi,
    FakeApi,
    GitFixture,
    REPO_ROOT,
    WORKFLOW,
    manifest,
    quarantine_for,
    record_for,
    stage0_manifest,
)

class HistoricalClaimTests(unittest.TestCase):
    """2026-12-01 semantic correction: history versus a contested id.

    ``refs/heads/aid-claims/*`` is protected so that no ref can be deleted
    (ruleset 28372909). A ref whose pull request has already merged therefore
    stays on the remote forever and used to fail every later pull request that
    touched the same work item (AID-2026-442 on #1830, CLAIM_TREE_MISMATCH on
    #1704). Such a ref is history, not a claim.

    The exemption is deliberately narrow: it is keyed on the merge state of the
    pull request the claim names, never on the base tree alone. An open holder
    keeps the check red, and an id that is absent from the base tree keeps the
    original rule untouched, so re-grabbing a merged number still fails.
    """

    AID = "AID-2026-382"
    ITEM = "14-ai-development/work-items"

    def setUp(self):
        self.fixture = GitFixture()
        self.fixture.write("README.md", "base\n")
        self.base = self.fixture.commit("base")

    def tearDown(self):
        self.fixture.close()

    def row(self, suffix: str = "") -> str:
        return f"| [{self.AID}]({self.AID}/manifest.yaml) | t{suffix} |\n"

    def base_owns_the_id(self, claim: dict) -> str:
        """Base tree already carries the id; the candidate re-registers its row."""
        self.fixture.write(f"{self.ITEM}/{self.AID}/manifest.yaml", manifest(self.AID))
        self.fixture.write(f"{self.ITEM}/INDEX.md", self.row())
        self.base = self.fixture.commit("base owns the id")
        self.fixture.claim(self.AID, record_for(self.AID, claim=claim))
        self.fixture.write(f"{self.ITEM}/INDEX.md", self.row(" merged"))
        return self.fixture.commit("re-register the merged id")

    def introduces_the_id(self, claim: dict) -> str:
        """The id is new; the claim was created by somebody else."""
        self.fixture.claim(self.AID, record_for(self.AID, claim=claim))
        self.fixture.write(f"{self.ITEM}/{self.AID}/manifest.yaml", manifest(self.AID))
        return self.fixture.commit("introduce the id")

    def check(self, head, **overrides):
        kwargs = dict(
            base_ref=self.base,
            head_ref=head,
            remote=self.fixture.path,
            pull_request=None,
            verify_all=False,
            repo=self.fixture.path,
        )
        kwargs.update(overrides)
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = checker.check(**kwargs)
        return code, buffer.getvalue()

    def test_merged_claim_on_a_base_owned_id_is_history(self):
        head = self.base_owns_the_id({"pull_request_number": 42})
        code, output = self.check(head, pull_request=99, pr_states={42: "MERGED"})
        self.assertEqual(code, 0, output)
        self.assertIn("HISTORICAL_CLAIM 1", output)
        self.assertNotIn("CLAIM_TREE_MISMATCH", output)

    def test_legacy_record_without_a_pr_number_resolves_its_source_branch(self):
        """AID-2026-442 shape: pull_request_number is null, the branch decides."""
        head = self.base_owns_the_id(
            {"pull_request_number": None, "source_branch": "work/x"}
        )
        code, output = self.check(
            head, pull_request=99, branch_prs={"work/x": 1778}, pr_states={1778: "MERGED"}
        )
        self.assertEqual(code, 0, output)
        self.assertIn("HISTORICAL_CLAIM 1", output)

    def test_claim_still_held_by_another_open_pull_request_is_rejected(self):
        head = self.base_owns_the_id({"pull_request_number": 41})
        code, output = self.check(head, pull_request=42, pr_states={41: "OPEN"})
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_TREE_MISMATCH", output)
        self.assertIn("pull request #41 still holds it", output)

    def test_modifying_existing_manifest_without_index_edit_checks_open_claim(self):
        self.fixture.write(
            f"{self.ITEM}/{self.AID}/manifest.yaml",
            manifest(self.AID),
        )
        self.fixture.write(f"{self.ITEM}/INDEX.md", self.row())
        self.base = self.fixture.commit("base owns the id")
        self.fixture.claim(
            self.AID,
            record_for(
                self.AID,
                claim={"pull_request_number": 41},
            ),
        )

        self.fixture.write(
            f"{self.ITEM}/{self.AID}/manifest.yaml",
            manifest(self.AID) + "note: updated\n",
        )
        head = self.fixture.commit("modify existing manifest without INDEX edit")

        code, output = self.check(
            head,
            pull_request=42,
            pr_states={41: "OPEN"},
        )
        self.assertEqual(code, 1)
        self.assertIn("CLAIM_TREE_MISMATCH", output)
        self.assertIn("pull request #41 still holds it", output)

        code, output = self.check(
            head,
            pull_request=42,
            pr_states={41: "MERGED"},
        )
        self.assertEqual(code, 0)
        self.assertIn("HISTORICAL_CLAIM 1", output)

    def test_this_pull_request_cannot_reclaim_a_base_owned_id(self):
        head = self.base_owns_the_id({"pull_request_number": 42})
        code, output = self.check(head, pull_request=42, pr_states={42: "OPEN"})
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_TREE_MISMATCH", output)
        self.assertIn("this change still holds it", output)

    def test_id_absent_from_the_base_tree_has_no_historical_exemption(self):
        """A merged claim does not excuse an id the base tree never owned."""
        head = self.introduces_the_id({"pull_request_number": 41})
        code, output = self.check(head, pull_request=42, pr_states={41: "MERGED"})
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_INVALID", output)
        self.assertIn("bound to pull request 41", output)

    def test_one_id_declared_by_the_current_and_another_open_pull_request(self):
        head = self.introduces_the_id({"pull_request_number": 41})
        code, output = self.check(head, pull_request=42, pr_states={41: "OPEN"})
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_INVALID", output)
        self.assertIn("41", output)
        # The holder itself is not in a contest; only the second declaration is.
        code, output = self.check(head, pull_request=41, pr_states={41: "OPEN"})
        self.assertEqual(code, 0, output)

    def test_unreadable_claim_pull_request_fails_closed(self):
        head = self.base_owns_the_id(
            {"pull_request_number": None, "source_branch": "work/gone"}
        )
        code, output = self.check(head, pull_request=99)
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_UNVERIFIED", output)

class BindingTransferTests(unittest.TestCase):
    """A binding moves only from a verified closed-unmerged predecessor.

    The claim record is create-only, so a salvaged work item can never rewrite
    its ``pull_request_number``. The append-only ``PR_BOUND`` event family is the
    only way the binding moves, and these fixtures pin what it may and may not
    authorise: a merged predecessor, a still-open predecessor, a duplicate event
    and unverifiable evidence all stay red, and only a closed-unmerged
    predecessor hands the binding on.
    """

    AID = "AID-2026-466"
    OLD = 1818
    NEW = 1881
    ITEM = "14-ai-development/work-items"

    def setUp(self):
        self.fixture = GitFixture()
        self.fixture.write("README.md", "base\n")
        self.base = self.fixture.commit("base")

    def tearDown(self):
        self.fixture.close()

    def make_event(
        self, event_id: str, related_pr: int, event_type: str = "PR_BOUND"
    ) -> dict:
        pfx = event_id.split("-", 1)[0]
        created_at = (
            f"{pfx[0:4]}-{pfx[4:6]}-{pfx[6:8]}T{pfx[9:11]}:{pfx[11:13]}:{pfx[13:15]}Z"
            if len(pfx) == 16 and pfx[8] == "T" and pfx[15] == "Z"
            else "2026-11-30T20:38:02Z"
        )
        event = {
            "schema_version": 2 if event_type == "CLAIM_RELEASED" else 1,
            "event_type": event_type,
            "event_id": event_id,
            "work_item_id": self.AID,
            "actor": "oahcom",
            "created_at": created_at,
            "reason": "SALVAGE carrier replaces the closed predecessor",
            "related_pr": related_pr,
            "claim_ref_sha": self.claim_sha,
            "repository": "oahcom/AiMemoryBrainArchitecture",
        }
        if event_type == "CLAIM_RELEASED":
            event["issue_number"] = 1
            event["source_branch"] = "work/x"
        return event

    def bind(self, event_id: str, related_pr: int) -> str:
        return self.fixture.write_event(
            self.AID, event_id, self.make_event(event_id, related_pr)
        )

    def head(self, bound: int) -> str:
        self.claim_sha = self.fixture.claim(
            self.AID, record_for(self.AID, claim={"pull_request_number": bound})
        )
        self.fixture.write(f"{self.ITEM}/{self.AID}/manifest.yaml", manifest(self.AID))
        return self.fixture.commit("add manifest")

    def check(self, head: str, pull_request: int, **kwargs):
        kwargs.setdefault("repository", "oahcom/AiMemoryBrainArchitecture")
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = checker.check(
                base_ref=self.base,
                head_ref=head,
                remote=self.fixture.path,
                pull_request=pull_request,
                verify_all=False,
                repo=self.fixture.path,
                **kwargs,
            )
        return code, buffer.getvalue()

    def test_closed_unmerged_predecessor_hands_the_binding_on(self):
        head = self.head(self.OLD)
        event_id = "20261130T203802Z-aaaaaaaaaaaa"
        sha = self.bind(event_id, self.NEW)

        code, output = self.check(head, self.NEW, pr_states={self.OLD: "CLOSED"})

        self.assertEqual(code, 0, output)
        self.assertIn("PASS", output)
        # The claim record is create-only, so the transferred binding can only
        # come from the event ref. Read it back rather than trusting the PASS
        # line: the event must carry the new PR, not the closed predecessor.
        written = yaml.safe_load(self.fixture.git(
            "show",
            f"{sha}:scripts/ci/aid-claims/events/{self.AID}/{event_id}.yaml",
        ))
        self.assertEqual(written["event_type"], "PR_BOUND")
        self.assertEqual(written["related_pr"], self.NEW)
        self.assertNotEqual(written["related_pr"], self.OLD)

    def test_merged_predecessor_may_not_hand_the_binding_on(self):
        head = self.head(self.OLD)
        self.bind("20261130T203802Z-bbbbbbbbbbbb", self.NEW)

        code, output = self.check(head, self.NEW, pr_states={self.OLD: "MERGED"})

        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_INVALID", output)
        self.assertIn("binding transfer", output)
        self.assertIn("MERGED", output)
        self.assertIn(
            "only a closed, unmerged pull request may hand the binding on", output
        )

    def test_open_predecessor_may_not_hand_the_binding_on(self):
        head = self.head(self.OLD)
        self.bind("20261130T203802Z-cccccccccccc", self.NEW)

        code, output = self.check(head, self.NEW, pr_states={self.OLD: "OPEN"})

        self.assertEqual(code, 1, output)
        self.assertIn("OPEN", output)

    def test_two_events_binding_one_claim_ref_are_ambiguous(self):
        head = self.head(self.OLD)
        self.bind("20261130T203802Z-dddddddddddd", self.NEW)
        self.bind("20261201T061232Z-eeeeeeeeeeee", self.NEW)

        code, output = self.check(head, self.NEW, pr_states={self.OLD: "CLOSED"})

        self.assertEqual(code, 1, output)
        self.assertIn("2 PR_BOUND events", output)
        self.assertIn("ambiguous", output)

    def test_unverifiable_predecessor_state_fails_incomplete(self):
        head = self.head(self.OLD)
        self.bind("20261130T203802Z-ffffffffffff", self.NEW)

        # No injected state and no token: the state cannot be read at all.
        with mock.patch.dict(os.environ, {"GH_TOKEN": "", "GITHUB_TOKEN": ""}):
            code, output = self.check(head, self.NEW, pr_states={})

        self.assertEqual(code, 2, output)
        self.assertIn("INCOMPLETE", output)

    def test_v2_event_matching_claim_identity_binds(self):
        head = self.head(self.OLD)
        event = self.make_event("20261201T080000Z-111111111111", self.NEW)
        event.update(
            {"schema_version": 2, "issue_number": 1, "source_branch": "work/x"}
        )
        self.fixture.write_event(self.AID, event["event_id"], event)

        code, output = self.check(head, self.NEW, pr_states={self.OLD: "CLOSED"})

        self.assertEqual(code, 0, output)

    def test_v2_event_contradicting_claim_identity_does_not_bind(self):
        head = self.head(self.OLD)
        event = self.make_event("20261201T080000Z-222222222222", self.NEW)
        event.update(
            {"schema_version": 2, "issue_number": 999, "source_branch": "other/x"}
        )
        self.fixture.write_event(self.AID, event["event_id"], event)

        code, output = self.check(head, self.NEW, pr_states={self.OLD: "CLOSED"})

        # The event is not evidence, so the record's own binding still decides.
        self.assertEqual(code, 1, output)
        self.assertIn(f"bound to pull request {self.OLD}", output)

    def test_v2_event_without_identity_fields_is_malformed(self):
        head = self.head(self.OLD)
        event = self.make_event("20261201T080000Z-333333333333", self.NEW)
        event["schema_version"] = 2
        self.fixture.write_event(self.AID, event["event_id"], event)

        code, output = self.check(head, self.NEW, pr_states={self.OLD: "CLOSED"})

        self.assertEqual(code, 1, output)
        self.assertIn("violates the event contract", output)

    def test_claim_released_without_pr_bound_rejects_unrelated_pr(self):
        head = self.head(self.OLD)
        event = self.make_event(
            "20261201T080000Z-444444444444",
            self.OLD,
            event_type="CLAIM_RELEASED",
        )
        self.fixture.write_event(self.AID, event["event_id"], event)
        code, output = self.check(head, self.NEW, pr_states={self.OLD: "CLOSED"})
        self.assertEqual(code, 1, output)
        self.assertIn("CLAIM_RELEASED", output)
        self.assertIn("PR_BOUND", output)

    def test_claim_released_on_open_or_merged_pr_fails_closed(self):
        head = self.head(self.OLD)
        event = self.make_event(
            "20261201T080000Z-555555555555",
            self.OLD,
            event_type="CLAIM_RELEASED",
        )
        self.fixture.write_event(self.AID, event["event_id"], event)

        for state in ("OPEN", "MERGED"):
            with self.subTest(state=state):
                code, output = self.check(
                    head, self.NEW, pr_states={self.OLD: state}
                )
                self.assertEqual(code, 1, output)
                self.assertIn("CLAIM_RELEASED", output)

    def test_pr_bound_after_claim_released_still_binds_new_pr(self):
        head = self.head(self.OLD)
        released = self.make_event(
            "20261201T080000Z-666666666666",
            self.OLD,
            event_type="CLAIM_RELEASED",
        )
        self.fixture.write_event(
            self.AID, released["event_id"], released
        )
        bound = self.make_event(
            "20261201T080001Z-777777777777", self.NEW
        )
        self.fixture.write_event(self.AID, bound["event_id"], bound)

        code, output = self.check(
            head, self.NEW, pr_states={self.OLD: "CLOSED"}
        )

        self.assertEqual(code, 0, output)


class TreeFallbackTests(unittest.TestCase):
    """The REST tree read truncates at ~1MB in practice; local git finishes it.

    Live failure (2026-12-02): ``GET /git/trees/{sha}?recursive=1`` raised
    ``http.client.IncompleteRead: IncompleteRead(981463 bytes read, 28940 more
    expected)`` 6/6 times with quota to spare. A truncated listing must never
    become a partial tree, so the read falls back to the local object database.
    """

    manifest_path = "14-ai-development/work-items/AID-2026-833/manifest.yaml"

    def setUp(self):
        self.fixture = GitFixture()
        self.fixture.write("README.md", "base\n")
        self.fixture.write(self.manifest_path, "work_item_id: AID-2026-833\n")
        self.base = self.fixture.commit("base")

    def tearDown(self):
        self.fixture.close()

    def entries(self, api):
        return claim_tool.base_tree_entries(
            api, self.base, repo_root=self.fixture.path
        )

    def test_unreadable_rest_tree_falls_back_to_a_complete_local_tree(self):
        class UnreadableCommitApi(FakeApi):
            def call(self, method, path, body=None):
                if "/git/commits/" in path:
                    return 502, {"message": "Bad Gateway"}
                return super().call(method, path, body)

        for api in (
            FakeApi({"refs/heads/main": "base"}, truncated=True),
            UnreadableCommitApi({"refs/heads/main": "base"}),
        ):
            with self.subTest(api=type(api).__name__):
                entries = self.entries(api)
                self.assertEqual(
                    sorted(entries), sorted(["README.md", self.manifest_path])
                )
                self.assertEqual(
                    entries[self.manifest_path],
                    self.fixture.git(
                        "rev-parse", f"{self.base}:{self.manifest_path}"
                    ),
                )

    def test_a_body_that_stops_mid_read_is_an_error_not_a_tree(self):
        class TruncatedResponse:
            status = 200

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def read(self):
                raise http.client.IncompleteRead(b"x" * 100, 28940)

        original = claim_tool.urllib.request.urlopen
        claim_tool.urllib.request.urlopen = lambda *a, **k: TruncatedResponse()
        try:
            with self.assertRaises(claim_tool.ApiError) as caught:
                claim_tool.GitHub("https://api.invalid", "o/r", "t").call(
                    "GET", "/repos/o/r/git/trees/tree-base?recursive=1"
                )
        finally:
            claim_tool.urllib.request.urlopen = original

        self.assertIn("IncompleteRead", str(caught.exception))

    def test_missing_local_object_fails_instead_of_returning_an_empty_tree(self):
        absent = "0" * 40
        api = FakeApi({"refs/heads/main": "base"}, truncated=True)

        with self.assertRaises(claim_tool.ApiError) as caught:
            claim_tool.base_tree_entries(api, absent, repo_root=self.fixture.path)

        self.assertIn("not present in the local repository", str(caught.exception))

    def test_blob_content_is_never_accepted_as_a_partial_body(self):
        missing_deadbeef = "0" * 32 + "deadbeef"
        missing_cafe = "0" * 36 + "cafe"

        class UnencodedBlobApi:
            def repo_path(self, suffix):
                return "/repos/o/r" + suffix

            def call(self, method, path, body=None):
                if path.endswith("/" + missing_deadbeef):
                    return 200, {
                        "sha": missing_deadbeef,
                        "encoding": "none",
                        "content": "",
                    }
                return 200, {
                    "sha": missing_cafe,
                    "encoding": "base64",
                    "content": "@@@@",
                }

        with self.assertRaises(claim_tool.ApiError):
            claim_tool._blob_text(
                UnencodedBlobApi(), missing_deadbeef, repo_root=self.fixture.path
            )
        with self.assertRaises(claim_tool.ApiError):
            claim_tool._blob_text(
                UnencodedBlobApi(), missing_cafe, repo_root=self.fixture.path
            )




class LocalBlobTests(unittest.TestCase):
    """Blob reads come from the local object database; REST is the fallback.

    Live failure (2026-12-02): a claim reads every matching manifest plus
    INDEX.md at the base commit, ~350-400 blobs per claim, 8 at a time. Those
    reads raised ``http.client.IncompleteRead(510885 bytes read, 5297 more
    expected)`` and ``RemoteDisconnected``, and burned the 5000/hour REST core.
    Git blobs are content-addressed, so the local object is the same bytes.
    """

    def setUp(self):
        self.fixture = GitFixture()
        self.fixture.write("README.md", "base\n")
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-833/manifest.yaml",
            "work_item_id: AID-2026-833\n",
        )
        self.base = self.fixture.commit("base")

    def tearDown(self):
        self.fixture.close()

    def blob_sha(self, relative: str) -> str:
        return self.fixture.git("rev-parse", f"{self.base}:{relative}")

    def test_present_local_blob_is_read_without_any_http_call(self):
        sha = self.blob_sha("README.md")
        api = CountingApi({"refs/heads/main": self.base})

        text = claim_tool._blob_text(api, sha, repo_root=self.fixture.path)

        self.assertEqual(text, "base\n")
        self.assertEqual(
            text, self.fixture.git("cat-file", "blob", sha) + "\n"
        )
        self.assertEqual(api.calls, 0)

    def test_absent_local_blob_falls_back_to_the_remote_exactly_once(self):
        api = CountingApi({"refs/heads/main": self.base})
        text = "remote only\n"
        sha = api._blob_sha(text)

        self.assertEqual(
            claim_tool._blob_text(api, sha, repo_root=self.fixture.path), text
        )
        self.assertEqual(api.calls, 1)

    def test_remote_blob_must_still_be_base64(self):
        class UnencodedBlobApi:
            def repo_path(self, suffix):
                return "/repos/o/r" + suffix

            def call(self, method, path, body=None):
                return 200, {"sha": "cafe", "encoding": "none", "content": ""}

        with self.assertRaises(claim_tool.ApiError) as caught:
            claim_tool._blob_text(
                UnencodedBlobApi(), "c" * 40, repo_root=self.fixture.path
            )

        self.assertIn("base64", str(caught.exception))

    def test_non_ascii_local_blob_decodes_as_utf8(self):
        text = "标题：本地对象 🚀\n第二行：中文\n"
        self.fixture.write("notes/zh.md", text)
        base = self.fixture.commit("zh")
        sha = self.fixture.git("rev-parse", f"{base}:notes/zh.md")
        api = CountingApi({"refs/heads/main": base})

        self.assertEqual(
            claim_tool._blob_text(api, sha, repo_root=self.fixture.path), text
        )
        self.assertEqual(api.calls, 0)

    def test_occupancy_verdict_survives_with_zero_http_blob_reads(self):
        self.fixture.write(
            "14-ai-development/work-items/AID-2026-834/manifest.yaml",
            "work_item_id: AID-2026-899\n",
        )
        self.fixture.write(
            "14-ai-development/work-items/INDEX.md",
            "# Index\n\n- [AID-2026-898](AID-2026-898/manifest.yaml)\n",
        )
        base = self.fixture.commit("occupancy fixtures")

        class OfflineApi:
            """Every REST read fails; only the local object database answers."""

            def __init__(self):
                self.calls = 0

            def repo_path(self, suffix):
                return "/repos/o/r" + suffix

            def call(self, method, path, body=None):
                self.calls += 1
                raise claim_tool.ApiError("offline")

        cases = {
            "AID-2026-833": "canonical manifest",
            "AID-2026-899": "declared by",
            "AID-2026-898": "registered in",
        }
        for work_item_id, reason in cases.items():
            with self.subTest(work_item_id=work_item_id):
                api = OfflineApi()
                with self.assertRaises(claim_tool.IdAlreadyPresentInTree) as caught:
                    claim_tool.check_id_absent_from_tree(
                        api,
                        base_sha=base,
                        work_item_id=work_item_id,
                        repo_root=self.fixture.path,
                    )
                self.assertIn(reason, str(caught.exception))
                # Only the tree listing tried REST; every blob was local.
                self.assertEqual(api.calls, 1)
