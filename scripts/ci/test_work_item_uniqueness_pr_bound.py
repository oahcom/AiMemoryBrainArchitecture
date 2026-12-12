from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import check_work_item_uniqueness as checker


AID = "AID-2026-465"
EVENT_ID = "20261130T133045Z-9f2c1a7b40de"
CLAIM_SHA = "1" * 40


class GitRemote:
    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "remote.git")

        self.work = tempfile.TemporaryDirectory()
        self.cwd = self.work.name

        # Establish cwd before invoking git; both repositories are initialized
        # from the temporary working directory.
        self.git("init", "--bare", "-q", self.path)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "test")

    def git(self, *args):
        result = subprocess.run(
            ["git", *args],
            cwd=self.cwd,
            capture_output=True,
            text=True,
        )
        if result.returncode:
            raise AssertionError(
                f"git {' '.join(args)} failed:\n{result.stderr}"
            )
        return result.stdout.strip()

    def write(self, path, content):
        target = os.path.join(self.cwd, path)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(content)

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
        return self.git("rev-parse", "HEAD")

    def publish(self, ref, sha):
        self.git("update-ref", ref, sha)
        self.git("push", "-q", self.path, f"{ref}:{ref}")

    def close(self):
        self.work.cleanup()
        self.tmp.cleanup()


def yaml_text(value):
    return yaml.safe_dump(value, sort_keys=False)


ABSENT = object()


def publish_event(remote, event):
    path = (
        f"scripts/ci/aid-claims/events/{event['work_item_id']}/"
        f"{event['event_id']}.yaml"
    )
    remote.write(path, yaml_text(event))
    sha = remote.commit(f"event {event['event_id']}")
    remote.publish(
        f"refs/heads/aid-claim-events/{event['work_item_id']}/{event['event_id']}",
        sha,
    )
    return sha


def build_claim(remote, aid, claim_fields):
    record = {
        "schema_version": 1,
        "work_item_id": aid,
        "status": "CLAIMED",
        "claim": dict(claim_fields),
    }
    remote.write(f"scripts/ci/aid-claims/records/{aid}.yaml", yaml_text(record))
    sha = remote.commit("claim")
    remote.publish(f"refs/heads/aid-claims/{aid}", sha)
    return sha


def read_events(remote, claim_sha, aid=AID):
    refs = checker.list_aid_event_refs(remote.path)
    checker.fetch_aid_event_refs(remote.path, refs)
    return checker.read_aid_claim_events(refs, {aid: claim_sha})


class EventValidationTests(unittest.TestCase):
    def setUp(self):
        self.remote = GitRemote()
        self.previous_git_cwd = getattr(checker, "_GIT_CWD", None)
        checker._GIT_CWD = self.remote.cwd

        self.remote.write("README.md", "base\n")
        self.base = self.remote.commit("base")

        self.claim_record = {
            "schema_version": 1,
            "work_item_id": AID,
            "status": "CLAIMED",
            "claim": {"pull_request_number": None},
        }
        self.remote.write(
            f"scripts/ci/aid-claims/records/{AID}.yaml",
            yaml_text(self.claim_record),
        )
        self.claim_sha = self.remote.commit("claim")
        self.remote.publish(
            f"refs/heads/aid-claims/{AID}",
            self.claim_sha,
        )

    def tearDown(self):
        checker._GIT_CWD = self.previous_git_cwd
        self.remote.close()

    def read_events(self):
        refs = checker.list_aid_event_refs(self.remote.path)
        checker.fetch_aid_event_refs(self.remote.path, refs)
        return checker.read_aid_claim_events(refs, {AID: self.claim_sha})

    def make_event(self, **changes):
        event = {
            "schema_version": 1,
            "event_type": "PR_BOUND",
            "event_id": EVENT_ID,
            "work_item_id": AID,
            "actor": "oahcom",
            "related_pr": 77,
            "claim_ref_sha": self.claim_sha,
            "reason": "legacy claim was created before PR number was known",
            "created_at": "2026-11-30T13:30:45Z",
            "repository": "oahcom/AiMemoryBrainArchitecture",
        }
        event.update(changes)

        path = (
            f"scripts/ci/aid-claims/events/{AID}/{EVENT_ID}.yaml"
        )
        self.remote.write(path, yaml_text(event))
        sha = self.remote.commit("event")
        self.remote.publish(
            f"refs/heads/aid-claim-events/{AID}/{EVENT_ID}",
            sha,
        )
        return sha

    def test_exact_matching_event_binds_claim(self):
        self.make_event()
        events, problems = self.read_events()

        self.assertEqual(problems, [])
        self.assertTrue(
            checker.event_binds_claim(events, AID, 77, self.claim_sha)
        )

    def test_wrong_pr_does_not_bind(self):
        self.make_event(related_pr=78)
        events, problems = self.read_events()

        self.assertEqual(problems, [])
        self.assertFalse(
            checker.event_binds_claim(events, AID, 77, self.claim_sha)
        )

    def test_wrong_claim_sha_does_not_bind(self):
        self.make_event(claim_ref_sha="2" * 40)
        events, problems = self.read_events()

        self.assertEqual(problems, [])
        self.assertFalse(
            checker.event_binds_claim(events, AID, 77, self.claim_sha)
        )

    def test_missing_actor_is_reported(self):
        event = {
            "schema_version": 1,
            "event_type": "PR_BOUND",
            "event_id": EVENT_ID,
            "work_item_id": AID,
            "related_pr": 77,
            "claim_ref_sha": self.claim_sha,
            "reason": "no actor",
            "created_at": "2026-11-30T13:30:45Z",
        }
        path = f"scripts/ci/aid-claims/events/{AID}/{EVENT_ID}.yaml"
        self.remote.write(path, yaml_text(event))
        sha = self.remote.commit("event without actor")
        self.remote.publish(f"refs/heads/aid-claim-events/{AID}/{EVENT_ID}", sha)

        events, problems = self.read_events()

        self.assertTrue(problems)
        self.assertFalse(
            checker.event_binds_claim(events, AID, 77, self.claim_sha)
        )

    def test_malformed_event_is_reported(self):
        self.make_event(event_type="UNKNOWN")
        _, problems = self.read_events()

        self.assertTrue(problems)

    def test_duplicate_matching_events_are_ambiguous(self):
        self.make_event()

        second_id = "20261130T133046Z-9f2c1a7b40df"
        event = {
            "schema_version": 1,
            "event_type": "PR_BOUND",
            "event_id": second_id,
            "work_item_id": AID,
            "actor": "oahcom",
            "related_pr": 77,
            "claim_ref_sha": self.claim_sha,
            "reason": "duplicate",
            "created_at": "2026-11-30T13:30:46Z",
            "repository": "oahcom/AiMemoryBrainArchitecture",
        }
        path = (
            f"scripts/ci/aid-claims/events/{AID}/{second_id}.yaml"
        )
        self.remote.write(path, yaml_text(event))
        sha = self.remote.commit("second event")
        self.remote.publish(
            f"refs/heads/aid-claim-events/{AID}/{second_id}",
            sha,
        )

        events, problems = self.read_events()

        self.assertEqual(problems, [])
        self.assertFalse(
            checker.event_binds_claim(events, AID, 77, self.claim_sha)
        )


class IdentityBindingTests(unittest.TestCase):
    """Issue association and branch consistency, on the checker side.

    Neither field may widen authorization: they are negative checks that can
    refuse a binding, never establish one.
    """

    BRANCH = "feat/aid-pr-binding"

    def setUp(self):
        self.remote = GitRemote()
        self.previous_git_cwd = getattr(checker, "_GIT_CWD", None)
        checker._GIT_CWD = self.remote.cwd

        self.remote.write("README.md", "base\n")
        self.remote.commit("base")
        self.claim_sha = build_claim(self.remote, AID, {
            "issue_number": 12,
            "source_branch": self.BRANCH,
            "pull_request_number": None,
        })

    def tearDown(self):
        checker._GIT_CWD = self.previous_git_cwd
        self.remote.close()

    def claim(self):
        return {"issue_number": 12, "source_branch": self.BRANCH}

    def make_event(self, **changes):
        event = {
            "schema_version": 2,
            "event_type": "PR_BOUND",
            "event_id": EVENT_ID,
            "work_item_id": AID,
            "actor": "oahcom",
            "created_at": "2026-11-30T13:30:45Z",
            "reason": "bind the claim to its pull request",
            "related_pr": 77,
            "claim_ref_sha": self.claim_sha,
            "issue_number": 12,
            "source_branch": self.BRANCH,
            "repository": "oahcom/AiMemoryBrainArchitecture",
        }
        event.update(changes)
        for key in [k for k, v in event.items() if v is ABSENT]:
            del event[key]
        publish_event(self.remote, event)
        return event

    def binds(self, **changes):
        self.make_event(**changes)
        events, problems = read_events(self.remote, self.claim_sha)
        self.assertEqual(problems, [])
        return checker.event_binds_claim(
            events, AID, 77, self.claim_sha, self.claim()
        )

    def test_matching_issue_and_branch_bind(self):
        self.assertTrue(self.binds())

    def test_same_branch_with_the_wrong_issue_does_not_bind(self):
        self.assertFalse(self.binds(issue_number=13))

    def test_correct_issue_with_the_wrong_branch_does_not_bind(self):
        self.assertFalse(self.binds(source_branch="feat/some-other-branch"))

    def test_claim_with_an_issue_is_not_bound_by_a_v2_event_without_one(self):
        self.assertFalse(self.binds(issue_number=None))

    def test_claim_without_an_issue_cannot_be_given_one(self):
        claim = {"issue_number": None, "source_branch": self.BRANCH}
        self.make_event()
        events, problems = read_events(self.remote, self.claim_sha)
        self.assertEqual(problems, [])
        self.assertFalse(
            checker.event_binds_claim(events, AID, 77, self.claim_sha, claim)
        )

    def test_v2_event_without_source_branch_is_malformed(self):
        self.make_event(source_branch=ABSENT)
        _, problems = read_events(self.remote, self.claim_sha)
        self.assertTrue(problems)

    def test_v2_event_without_issue_number_is_malformed(self):
        self.make_event(issue_number=ABSENT)
        _, problems = read_events(self.remote, self.claim_sha)
        self.assertTrue(problems)

    def test_branch_equality_alone_is_not_authorization(self):
        """Right branch, wrong pull request: still no binding."""
        self.make_event(related_pr=78)
        events, problems = read_events(self.remote, self.claim_sha)
        self.assertEqual(problems, [])
        self.assertFalse(
            checker.event_binds_claim(
                events, AID, 77, self.claim_sha, self.claim()
            )
        )

    def test_authorization_path_applies_the_same_negative_checks(self):
        self.make_event(source_branch="feat/some-other-branch")
        events, _ = read_events(self.remote, self.claim_sha)
        record = {
            "work_item_id": AID,
            "status": "CLAIMED",
            "claim": self.claim(),
        }
        self.assertFalse(
            checker.a_claim_authorises(record, 77, events, self.claim_sha)
        )

    def test_authorization_path_accepts_a_fully_matching_binding(self):
        self.make_event()
        events, _ = read_events(self.remote, self.claim_sha)
        record = {
            "work_item_id": AID,
            "status": "CLAIMED",
            "claim": self.claim(),
        }
        self.assertTrue(
            checker.a_claim_authorises(record, 77, events, self.claim_sha)
        )


class LegacyEventCompatibilityTests(unittest.TestCase):
    """The v1 PR_BOUND events already published on main must keep binding.

    Their records are reproduced from
    ``refs/heads/aid-claim-events/AID-2026-448/...``, ``.../AID-2026-465/...``
    and ``.../AID-2026-466/...``. AID-2026-466 is the case that decides the
    compatibility rule: its claim records an issue number while its v1 event
    does not, so the two cannot be compared.
    """

    def setUp(self):
        self.remote = GitRemote()
        self.previous_git_cwd = getattr(checker, "_GIT_CWD", None)
        checker._GIT_CWD = self.remote.cwd
        self.remote.write("README.md", "base\n")
        self.remote.commit("base")

    def tearDown(self):
        checker._GIT_CWD = self.previous_git_cwd
        self.remote.close()

    def assert_legacy_binding_survives(self, aid, claim, event, pull_request):
        claim_sha = build_claim(self.remote, aid, claim)
        # The recorded claim_ref_sha is the fixture's own ref object SHA; only
        # the event's shape (no issue_number, no source_branch) is under test.
        event = dict(event, claim_ref_sha=claim_sha)
        publish_event(self.remote, event)
        events, problems = read_events(self.remote, claim_sha, aid)
        self.assertEqual(problems, [])
        self.assertTrue(
            checker.event_binds_claim(
                events, aid, pull_request, claim_sha, claim
            )
        )

    def test_aid_2026_448_bound_to_pr_1795_still_binds(self):
        self.assert_legacy_binding_survives(
            "AID-2026-448",
            {
                "principal": "oahcom",
                "actor": "oahcom",
                "issue_number": None,
                "pull_request_number": None,
                "source_branch": (
                    "fix/2026-11-30-protection-fingerprint-baseline-sync"
                ),
            },
            {
                "work_item_id": "AID-2026-448",
                "event_type": "PR_BOUND",
                "actor": "oahcom",
                "created_at": "2026-11-30T15:55:22Z",
                "reason": (
                    "Bind pull request #1795 to the existing create-only A claim "
                    "so the uniqueness gate can attribute the introduction."
                ),
                "related_pr": 1795,
                "claim_ref_sha": "529edb051489a1263b390f4034d9e7c12983f1d1",
                "event_id": "20261130T155521Z-pr1795-34705b88",
            },
            1795,
        )

    def test_aid_2026_465_bound_to_pr_1844_still_binds(self):
        self.assert_legacy_binding_survives(
            "AID-2026-465",
            {
                "principal": "oahcom",
                "actor": "oahcom",
                "issue_number": None,
                "pull_request_number": None,
                "source_branch": "fix/aid-claim-pr-binding",
            },
            {
                "schema_version": 1,
                "event_type": "PR_BOUND",
                "event_id": "20261130T160429Z-7a805ac27601",
                "work_item_id": "AID-2026-465",
                "actor": "oahcom",
                "created_at": "2026-11-30T16:04:29Z",
                "reason": (
                    "Bind AID-2026-465 to PR #1844, the change that introduces "
                    "the append-only PR_BOUND binding mechanism it implements."
                ),
                "related_pr": 1844,
                "claim_ref_sha": "d31001493bc5064e2cdc2641d95e30cf0f19ab49",
                "repository": "oahcom/AiMemoryBrainArchitecture",
            },
            1844,
        )

    def test_aid_2026_466_bound_to_pr_1881_still_binds(self):
        """The legacy binding whose claim does record an issue number.

        AID-2026-466's claim records ``issue_number: 1701``, but the v1 event
        that binds it was published before ``issue_number`` existed on events.
        A v1 event asserts nothing about the issue, so the absent field must
        not be compared with the claim: doing that would revoke a binding that
        already decided the merge of #1881.
        """
        self.assert_legacy_binding_survives(
            "AID-2026-466",
            {
                "principal": "oahcom",
                "actor": "oahcom",
                "issue_number": 1701,
                "pull_request_number": None,
                "source_branch": "fix/1701-review-contract-migration",
            },
            {
                "schema_version": 1,
                "event_type": "PR_BOUND",
                "event_id": "20261130T203802Z-f6d5b3019d9b",
                "work_item_id": "AID-2026-466",
                "actor": "oahcom",
                "created_at": "2026-11-30T20:38:02Z",
                "reason": (
                    "SALVAGE carrier replaces closed #1818 for the same work "
                    "item"
                ),
                "related_pr": 1881,
                "claim_ref_sha": "0230fbeee04b2486e90987acbbdb95327f69abb9",
                "repository": "oahcom/AiMemoryBrainArchitecture",
            },
            1881,
        )



class AClaimLivenessAndReleaseTests(unittest.TestCase):
    """CLAIM_RELEASED and ordered single-PR claim binding state machine tests."""

    WORK_ITEM_ID = "AID-2026-465"
    CLAIM_REF_SHA = "1" * 40

    def make_record(self, pull_request_number: int | None = 42) -> dict:
        return {
            "work_item_id": self.WORK_ITEM_ID,
            "status": "CLAIMED",
            "claim": {
                "principal": "oahcom",
                "actor": "oahcom",
                "issue_number": 1765,
                "pull_request_number": pull_request_number,
                "source_branch": "fix/issue-1765-claim-liveness-uniqueness",
            },
        }

    def make_event(
        self,
        pull_request: int,
        claim_ref_sha: str | None = None,
        event_type: str = "PR_BOUND",
        work_item_id: str | None = None,
        created_at: str | None = None,
    ) -> dict:
        event = {
            "event_type": event_type,
            "work_item_id": work_item_id or self.WORK_ITEM_ID,
            "related_pr": pull_request,
            "claim_ref_sha": claim_ref_sha or self.CLAIM_REF_SHA,
        }
        if created_at is not None:
            event["created_at"] = created_at
        return event

    def test_claim_released_revokes_recorded_pr_binding(self):
        record = self.make_record(pull_request_number=42)
        events = {
            self.WORK_ITEM_ID: [
                self.make_event(pull_request=42, event_type="CLAIM_RELEASED"),
            ],
        }
        self.assertFalse(
            checker.a_claim_authorises(
                record,
                42,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
                pr_state_fn=lambda _pr, _repo: "CLOSED",
            )
        )

    def test_claim_released_then_pr_bound_authorises_replacement_only(self):
        record = self.make_record(pull_request_number=42)
        events = {
            self.WORK_ITEM_ID: [
                self.make_event(
                    pull_request=42,
                    event_type="CLAIM_RELEASED",
                    created_at="2026-12-12T01:00:00Z",
                ),
                self.make_event(
                    pull_request=99,
                    event_type="PR_BOUND",
                    created_at="2026-12-12T02:00:00Z",
                ),
            ],
        }
        closed_lookup = lambda _pr, _repo: "CLOSED"
        self.assertFalse(
            checker.a_claim_authorises(
                record,
                42,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
                pr_state_fn=closed_lookup,
            )
        )
        self.assertTrue(
            checker.a_claim_authorises(
                record,
                99,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
                pr_state_fn=closed_lookup,
            )
        )

    def test_claim_released_for_other_sha_ignored_but_mismatched_pr_fails_closed(self):
        """Unrelated claim_ref_sha is ignored; contradictory PR on same ref fails closed."""
        record = self.make_record(pull_request_number=42)
        events_other_sha = {
            self.WORK_ITEM_ID: [
                self.make_event(
                    pull_request=42,
                    claim_ref_sha="2" * 40,
                    event_type="CLAIM_RELEASED",
                ),
            ],
        }
        events_other_pr = {
            self.WORK_ITEM_ID: [
                self.make_event(pull_request=41, event_type="CLAIM_RELEASED"),
            ],
        }
        self.assertTrue(
            checker.a_claim_authorises(
                record,
                42,
                events=events_other_sha,
                claim_ref_sha=self.CLAIM_REF_SHA,
            )
        )
        self.assertFalse(
            checker.a_claim_authorises(
                record,
                42,
                events=events_other_pr,
                claim_ref_sha=self.CLAIM_REF_SHA,
            )
        )

    def test_claim_released_when_already_unbound_fails_closed(self):
        record = self.make_record(pull_request_number=42)
        events = {
            self.WORK_ITEM_ID: [
                self.make_event(
                    pull_request=42,
                    event_type="CLAIM_RELEASED",
                    created_at="2026-12-12T01:00:00Z",
                ),
                self.make_event(
                    pull_request=42,
                    event_type="CLAIM_RELEASED",
                    created_at="2026-12-12T02:00:00Z",
                ),
                self.make_event(
                    pull_request=99,
                    event_type="PR_BOUND",
                    created_at="2026-12-12T03:00:00Z",
                ),
            ],
        }
        self.assertFalse(
            checker.a_claim_authorises(
                record,
                99,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
            )
        )

    def test_read_aid_claim_events_accepts_claim_released(self):
        from unittest import mock

        event_yaml = (
            f"work_item_id: {self.WORK_ITEM_ID}\n"
            "event_type: CLAIM_RELEASED\n"
            "actor: oahcom\n"
            "created_at: '2026-12-12T00:00:00Z'\n"
            "reason: 'PR #42 closed unmerged'\n"
            "related_pr: 42\n"
            f"claim_ref_sha: '{self.CLAIM_REF_SHA}'\n"
        )
        fake_proc = subprocess.CompletedProcess(
            args=["git", "show"],
            returncode=0,
            stdout=event_yaml.encode("utf-8"),
            stderr=b"",
        )
        with mock.patch.object(checker, "run_git", return_value=fake_proc):
            parsed, problems = checker.read_aid_claim_events(
                {self.WORK_ITEM_ID: {"20261212T000000Z-rel001": "a" * 40}},
                {self.WORK_ITEM_ID: self.CLAIM_REF_SHA},
            )
        self.assertEqual(problems, [])
        self.assertEqual(len(parsed[self.WORK_ITEM_ID]), 1)
        self.assertEqual(parsed[self.WORK_ITEM_ID][0]["event_type"], "CLAIM_RELEASED")

    def test_pr_bound_transfer_revokes_reopened_predecessor_without_release(self):
        """A PR_BOUND transfer to #99 revokes #42 even if #42 is later reopened."""
        record = self.make_record(pull_request_number=42)
        events = {
            self.WORK_ITEM_ID: [
                self.make_event(
                    pull_request=99,
                    event_type="PR_BOUND",
                    created_at="2026-12-12T01:00:00Z",
                ),
            ],
        }
        closed_lookup = lambda _pr, _repo: "CLOSED"
        self.assertFalse(
            checker.a_claim_authorises(
                record,
                42,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
                pr_state_fn=closed_lookup,
            )
        )
        self.assertTrue(
            checker.a_claim_authorises(
                record,
                99,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
                pr_state_fn=closed_lookup,
            )
        )

    def test_claim_released_after_pr_bound_revokes_event_bound_pr(self):
        """A CLAIM_RELEASED after PR_BOUND(99) revokes #99 even if list is unordered."""
        record = self.make_record(pull_request_number=42)
        events = {
            self.WORK_ITEM_ID: [
                self.make_event(
                    pull_request=99,
                    event_type="CLAIM_RELEASED",
                    created_at="2026-12-12T02:00:00Z",
                ),
                self.make_event(
                    pull_request=99,
                    event_type="PR_BOUND",
                    created_at="2026-12-12T01:00:00Z",
                ),
            ],
        }
        closed_lookup = lambda _pr, _repo: "CLOSED"
        self.assertFalse(
            checker.a_claim_authorises(
                record,
                99,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
                pr_state_fn=closed_lookup,
            )
        )
        self.assertFalse(
            checker.a_claim_authorises(
                record,
                42,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
                pr_state_fn=closed_lookup,
            )
        )

    def test_competing_pr_bound_events_without_release_fail_closed(self):
        """Two PR_BOUND events without an intervening CLAIM_RELEASED fail closed."""
        record = self.make_record(pull_request_number=42)
        events = {
            self.WORK_ITEM_ID: [
                self.make_event(
                    pull_request=99,
                    event_type="PR_BOUND",
                    created_at="2026-12-12T01:00:00Z",
                ),
                self.make_event(
                    pull_request=100,
                    event_type="PR_BOUND",
                    created_at="2026-12-12T02:00:00Z",
                ),
            ],
        }
        for candidate in (42, 99, 100):
            self.assertFalse(
                checker.a_claim_authorises(
                    record,
                    candidate,
                    events=events,
                    claim_ref_sha=self.CLAIM_REF_SHA,
                )
            )



class CrossSystemClaimLivenessParityTests(unittest.TestCase):
    """System A (work_item_claim_events) and System B (work_item_claim_liveness) parity."""

    WORK_ITEM_ID = "AID-2026-465"
    CLAIM_REF_SHA = "1" * 40

    def make_record(self, pull_request_number: int | None = 42) -> dict:
        return {
            "work_item_id": self.WORK_ITEM_ID,
            "status": "CLAIMED",
            "claim": {
                "pull_request_number": pull_request_number,
                "issue_number": 1765,
                "source_branch": "work/aid-465",
            },
        }

    def make_event(
        self,
        pull_request: int,
        *,
        event_type: str = "PR_BOUND",
        created_at: str = "2026-12-12T00:00:00Z",
        event_id: str | None = None,
    ) -> dict:
        return {
            "work_item_id": self.WORK_ITEM_ID,
            "event_type": event_type,
            "related_pr": pull_request,
            "claim_ref_sha": self.CLAIM_REF_SHA,
            "schema_version": 2,
            "issue_number": 1765,
            "source_branch": "work/aid-465",
            "created_at": created_at,
            "event_id": event_id or f"{created_at}-{event_type}-{pull_request}",
        }

    def test_contradictory_claim_released_fails_closed_in_both_systems(self):
        from scripts.ci import work_item_claim_events as sys_a
        from scripts.ci import work_item_claim_liveness as sys_b

        record = self.make_record(pull_request_number=42)
        ev = self.make_event(41, event_type="CLAIM_RELEASED")
        eff_a, probs_a = sys_a.resolve_binding(
            record,
            work_item_id=self.WORK_ITEM_ID,
            claim_ref_sha=self.CLAIM_REF_SHA,
            events=[ev],
            repository="oahcom/AiMemoryBrainArchitecture",
            pr_state_fn=lambda pr, repo: "CLOSED",
        )
        eff_b = sys_b.resolve_effective_bound_pr(
            record,
            events={self.WORK_ITEM_ID: [ev]},
            claim_ref_sha=self.CLAIM_REF_SHA,
        )
        self.assertIsNone(eff_a)
        self.assertTrue(probs_a)
        self.assertIsNone(eff_b)

    def test_pr_bound_then_claim_released_revokes_event_bound_pr_in_both_systems(self):
        from scripts.ci import work_item_claim_events as sys_a
        from scripts.ci import work_item_claim_liveness as sys_b

        record = self.make_record(pull_request_number=42)
        # Intentionally unordered input list: release happens after PR_BOUND(99)
        events = [
            self.make_event(
                99,
                event_type="CLAIM_RELEASED",
                created_at="2026-12-12T02:00:00Z",
            ),
            self.make_event(
                99,
                event_type="PR_BOUND",
                created_at="2026-12-12T01:00:00Z",
            ),
        ]
        eff_a, probs_a = sys_a.resolve_binding(
            record,
            work_item_id=self.WORK_ITEM_ID,
            claim_ref_sha=self.CLAIM_REF_SHA,
            events=events,
            repository="oahcom/AiMemoryBrainArchitecture",
            pr_state_fn=lambda pr, repo: "CLOSED",
        )
        eff_b = sys_b.resolve_effective_bound_pr(
            record,
            events={self.WORK_ITEM_ID: events},
            claim_ref_sha=self.CLAIM_REF_SHA,
        )
        self.assertEqual(eff_a, -1, probs_a)
        self.assertEqual(probs_a, [])
        self.assertIsNone(eff_b)

    def test_reopened_predecessor_never_restores_authority_and_fails_closed(self):
        from scripts.ci import work_item_claim_events as sys_a
        from scripts.ci import work_item_claim_liveness as sys_b

        record = self.make_record(pull_request_number=42)
        ev = self.make_event(99, event_type="PR_BOUND")
        # Predecessor #42 reopened (state=OPEN): System A fails closed (authorizes neither),
        # System B revokes #42 (never restores predecessor authority).
        eff_a, probs_a = sys_a.resolve_binding(
            record,
            work_item_id=self.WORK_ITEM_ID,
            claim_ref_sha=self.CLAIM_REF_SHA,
            events=[ev],
            repository="oahcom/AiMemoryBrainArchitecture",
            pr_state_fn=lambda pr, repo: "OPEN" if pr == 42 else "OPEN",
        )
        self.assertIsNone(eff_a)
        self.assertTrue(probs_a)
        self.assertFalse(
            checker.a_claim_authorises(
                record,
                42,
                events={self.WORK_ITEM_ID: [ev]},
                claim_ref_sha=self.CLAIM_REF_SHA,
                pr_state_fn=lambda pr, repo: "OPEN",
            )
        )
        self.assertFalse(
            checker.a_claim_authorises(
                record,
                99,
                events={self.WORK_ITEM_ID: [ev]},
                claim_ref_sha=self.CLAIM_REF_SHA,
                pr_state_fn=lambda pr, repo: "OPEN",
            )
        )

    def test_system_b_pr_bound_transfer_enforces_closed_unmerged_predecessor(self):
        """P1-2: System B PR_BOUND transfer fails closed for OPEN, MERGED, or unavailable predecessor."""
        record = self.make_record(pull_request_number=42)
        ev = self.make_event(99, event_type="PR_BOUND", created_at="2026-12-12T01:00:00Z")
        events = {self.WORK_ITEM_ID: [ev]}

        for state in ("OPEN", "MERGED"):
            with self.subTest(predecessor_state=state):
                lookup = lambda _pr, _repo, _s=state: _s
                self.assertFalse(
                    checker.a_claim_authorises(
                        record, 99, events=events, claim_ref_sha=self.CLAIM_REF_SHA, pr_state_fn=lookup
                    )
                )
                self.assertFalse(
                    checker.a_claim_authorises(
                        record, 42, events=events, claim_ref_sha=self.CLAIM_REF_SHA, pr_state_fn=lookup
                    )
                )

        # Unavailable PR state lookup (None or raising) fails closed.
        self.assertFalse(
            checker.a_claim_authorises(
                record, 99, events=events, claim_ref_sha=self.CLAIM_REF_SHA, pr_state_fn=None
            )
        )
        def failing_lookup(_pr, _repo):
            raise RuntimeError("GitHub API unavailable")
        self.assertFalse(
            checker.a_claim_authorises(
                record, 99, events=events, claim_ref_sha=self.CLAIM_REF_SHA, pr_state_fn=failing_lookup
            )
        )

        # Only CLOSED (unmerged) predecessor allows transfer to #99.
        self.assertTrue(
            checker.a_claim_authorises(
                record,
                99,
                events=events,
                claim_ref_sha=self.CLAIM_REF_SHA,
                pr_state_fn=lambda _pr, _repo: "CLOSED",
            )
        )

    def test_system_a_and_b_full_transition_chain_parity(self):
        """P1-1: System A and System B return identical authorization across full lifecycle chains."""
        from scripts.ci import work_item_claim_events as sys_a
        from scripts.ci import work_item_claim_liveness as sys_b

        record = self.make_record(pull_request_number=42)
        scenarios = [
            (
                "chained_transfer_via_release_closed",
                [
                    self.make_event(99, event_type="PR_BOUND", created_at="2026-12-12T01:00:00Z"),
                    self.make_event(99, event_type="CLAIM_RELEASED", created_at="2026-12-12T02:00:00Z"),
                    self.make_event(100, event_type="PR_BOUND", created_at="2026-12-12T03:00:00Z"),
                ],
                {42: "CLOSED", 99: "CLOSED"},
                100,
            ),
            (
                "chained_transfer_open_event_bound_release_rejected",
                [
                    self.make_event(99, event_type="PR_BOUND", created_at="2026-12-12T01:00:00Z"),
                    self.make_event(99, event_type="CLAIM_RELEASED", created_at="2026-12-12T02:00:00Z"),
                    self.make_event(100, event_type="PR_BOUND", created_at="2026-12-12T03:00:00Z"),
                ],
                {42: "CLOSED", 99: "OPEN"},
                None,
            ),
            (
                "direct_transfer_merged_predecessor_rejected",
                [self.make_event(99, event_type="PR_BOUND", created_at="2026-12-12T01:00:00Z")],
                {42: "MERGED"},
                None,
            ),
        ]
        for name, ev_list, states, expected_pr in scenarios:
            with self.subTest(scenario=name):
                lookup = lambda pr, _repo, _st=states: _st[pr]
                eff_a, probs_a = sys_a.resolve_binding(
                    record,
                    work_item_id=self.WORK_ITEM_ID,
                    claim_ref_sha=self.CLAIM_REF_SHA,
                    events=ev_list,
                    repository="oahcom/AiMemoryBrainArchitecture",
                    pr_state_fn=lookup,
                )
                auth_a = eff_a if (not probs_a and isinstance(eff_a, int) and eff_a > 0) else None
                auth_b = sys_b.resolve_effective_bound_pr(
                    record,
                    events={self.WORK_ITEM_ID: ev_list},
                    claim_ref_sha=self.CLAIM_REF_SHA,
                    pr_state_fn=lookup,
                    repository="oahcom/AiMemoryBrainArchitecture",
                )
                self.assertEqual(auth_a, expected_pr)
                self.assertEqual(auth_b, expected_pr)


if __name__ == "__main__":
    unittest.main()
