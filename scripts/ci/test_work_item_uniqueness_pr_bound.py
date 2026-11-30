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


if __name__ == "__main__":
    unittest.main()
