"""Unit tests for scripts.ci.fast_track.owner_ack_validator (stdlib unittest)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
import os
import subprocess
import tempfile
import unittest
import urllib.error
from unittest import mock

from scripts.ci.fast_track.owner_ack_validator import (
    ACK_TTL_HOURS,
    IDEMPOTENT_COMMENT_MARKER,
    STATUS_ELIGIBLE,
    STATUS_FALLBACK,
    GitHubContextError,
    SessionIdentityRatchetContext,
    _load_context_from_github,
    _load_ratchet_context_from_github,
    _local_git_diff_text,
    _parse_session_ratchet_yaml,
    _reconstruct_diff_from_files,
    compute_semantic_patch_hash,
    detect_semantic_diff_drift,
    main as cli_main,
    render_status_markdown,
    validate_owner_acks,
)
from tests.ci.fast_track.test_owner_ack_validator import (
    _base_ratchet_ctx,
    _make_ack_comment_body,
)

HEAD_SHA = "a" * 40
ALT_SHA = "b" * 40
REPO = "oahcom/AiMemoryBrainArchitecture"
PR_NUMBER = 3857
HEAD_TS = "2026-12-10T10:00:00Z"
ACK_TS = "2026-12-10T11:00:00Z"
EVAL_NOW = datetime(2026, 12, 10, 12, 0, 0, tzinfo=timezone.utc)

UUID_WORKER = "11111111-1111-4111-8111-111111111111"
UUID_AUTHOR = "22222222-2222-4222-8222-222222222222"
UUID_COMMITTER = "33333333-3333-4333-8333-333333333333"
UUID_OWNER_A = "44444444-4444-4444-8444-444444444444"
UUID_OWNER_D = "55555555-5555-4555-8555-555555555555"
UUID_OWNER_I = "66666666-6666-4666-8666-666666666666"
UUID_RETIRED = "99999999-9999-4999-8999-999999999999"

class _FakeHttpResponse:
    def __init__(self, body: str, link: str = "") -> None:
        self._body = body.encode("utf-8")
        self.headers = {"Link": link}

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "_FakeHttpResponse":
        return self

    def __exit__(self, *exc: object) -> bool:
        return False


def _fake_urlopen(routes: list[tuple[str, str, str]]):
    """routes: ordered (url_substring, body, link_header) triples."""

    def _open(req, timeout=30):  # noqa: ANN001 - mirrors urlopen signature.
        url = req.full_url
        for needle, body, link in routes:
            if needle in url:
                return _FakeHttpResponse(body, link)
        raise AssertionError(f"unexpected GitHub URL: {url}")

    return _open


def _pr_payload(changed_files: int) -> str:
    return json.dumps(
        {
            "number": PR_NUMBER,
            "changed_files": changed_files,
            "user": {"login": "oahcom"},
            "head": {"sha": HEAD_SHA},
            "labels": [{"name": "fast-track"}],
        }
    )


def _commit_payload() -> str:
    return json.dumps(
        {
            "commit": {"committer": {"date": HEAD_TS}},
            "author": {"login": "worker-bot"},
            "committer": {"login": "committer-bot"},
        }
    )


class TestOwnerAckValidatorP1Fixes(unittest.TestCase):
    def test_p1_2_pagination_follows_link_rel_next(self) -> None:
        files_page1 = [{"filename": f"docs/en/00-governance/f{i}.md"} for i in range(100)]
        files_page2 = [{"filename": "docs/en/00-governance/owner.md"}]
        next_link = (
            '<https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/pulls/'
            f'{PR_NUMBER}/files?per_page=100&page=2>; rel="next"'
        )
        routes = [
            ("/commits/", _commit_payload(), ""),
            (
                "contents/.governance/session-ratchet.yaml",
                f"worker_session_id: {UUID_WORKER}\n",
                "",
            ),
            (
                f"/pulls/{PR_NUMBER}/files?per_page=100&page=2",
                json.dumps(files_page2),
                "",
            ),
            (f"/pulls/{PR_NUMBER}/files?per_page=100", json.dumps(files_page1), next_link),
            (f"/pulls/{PR_NUMBER}/reviews?per_page=100", "[]", ""),
            (f"/issues/{PR_NUMBER}/comments?per_page=100", "[]", ""),
            (f"/pulls/{PR_NUMBER}", _pr_payload(101), ""),
        ]
        with mock.patch(
            "scripts.ci.fast_track.owner_ack_validator.urllib.request.urlopen",
            side_effect=_fake_urlopen(routes),
        ):
            data = _load_context_from_github(REPO, PR_NUMBER, "token")

        self.assertEqual(len(data["changed_files"]), 101)
        self.assertEqual(
            data["changed_files"][-1]["filename"], "docs/en/00-governance/owner.md"
        )
        self.assertEqual(data["pr_author"], "oahcom")
        self.assertEqual(data["ratchet_context"]["worker_login"], "worker-bot")
        self.assertEqual(data["ratchet_context"]["committer_login"], "committer-bot")

    def test_p1_2_truncated_files_fail_closed(self) -> None:
        routes = [
            ("/commits/", _commit_payload(), ""),
            (
                f"/pulls/{PR_NUMBER}/files?per_page=100",
                json.dumps([{"filename": "docs/en/00-governance/f.md"}]),
                "",
            ),
            (f"/pulls/{PR_NUMBER}/reviews?per_page=100", "[]", ""),
            (f"/issues/{PR_NUMBER}/comments?per_page=100", "[]", ""),
            # PR claims 150 changed files but pagination yields 1: truncated.
            (f"/pulls/{PR_NUMBER}", _pr_payload(150), ""),
        ]
        with mock.patch(
            "scripts.ci.fast_track.owner_ack_validator.urllib.request.urlopen",
            side_effect=_fake_urlopen(routes),
        ):
            with self.assertRaises(GitHubContextError) as raised:
                _load_context_from_github(REPO, PR_NUMBER, "token")
        self.assertIn("changed_files_count_mismatch", str(raised.exception))

    def test_p1_2_files_beyond_github_cap_fail_closed(self) -> None:
        from scripts.ci.fast_track import owner_ack_validator as module

        files = [{"filename": "docs/en/00-governance/f.md"}] * module.PR_FILES_MAX
        routes = [
            ("/commits/", _commit_payload(), ""),
            (f"/pulls/{PR_NUMBER}/files?per_page=100", json.dumps(files), ""),
            (f"/pulls/{PR_NUMBER}/reviews?per_page=100", "[]", ""),
            (f"/issues/{PR_NUMBER}/comments?per_page=100", "[]", ""),
            (f"/pulls/{PR_NUMBER}", _pr_payload(module.PR_FILES_MAX + 1), ""),
        ]
        with mock.patch(
            "scripts.ci.fast_track.owner_ack_validator.urllib.request.urlopen",
            side_effect=_fake_urlopen(routes),
        ):
            with self.assertRaises(GitHubContextError) as raised:
                _load_context_from_github(REPO, PR_NUMBER, "token")
        self.assertIn("changed_files_exceed_github_pr_files_cap", str(raised.exception))

    def test_p1_3_governed_session_ratchet_yaml_is_loaded(self) -> None:
        governed = (
            "# governed ratchet\n"
            f"worker_session_id: {UUID_WORKER}\n"
            f"author_session_id: {UUID_AUTHOR}\n"
            f"committer_session_id: {UUID_COMMITTER}\n"
            "worker_login: worker-bot\n"
            f"retired_session_ids: [{UUID_RETIRED}]\n"
            "allowed_roles_by_owner:\n"
            "  I: [owner:I, architect]\n"
        )
        with mock.patch(
            "scripts.ci.fast_track.owner_ack_validator._github_api_get_text",
            return_value=governed,
        ):
            ctx = _load_ratchet_context_from_github(
                REPO, "token", head_sha=HEAD_SHA, changed_files=[]
            )
        self.assertEqual(ctx["worker_session_id"], UUID_WORKER)
        self.assertEqual(ctx["author_session_id"], UUID_AUTHOR)
        self.assertEqual(ctx["committer_session_id"], UUID_COMMITTER)
        self.assertEqual(ctx["worker_login"], "worker-bot")
        self.assertEqual(ctx["retired_session_ids"], [UUID_RETIRED])
        self.assertEqual(ctx["allowed_roles_by_owner"], {"I": ["owner:I", "architect"]})

        parsed = _parse_session_ratchet_yaml(governed)
        self.assertEqual(parsed["allowed_roles_by_owner"]["I"], ["owner:I", "architect"])

    def test_p1_3_evidence_fallback_provides_producer_sessions(self) -> None:
        evidence = (
            f"implementing_ai_session: {UUID_WORKER}\n"
            f"implementing_ai_session: {UUID_AUTHOR}\n"
        )
        with mock.patch(
            "scripts.ci.fast_track.owner_ack_validator._github_api_get_text",
            side_effect=[
                urllib.error.HTTPError("u", 404, "Not Found", None, None),
                evidence,
            ],
        ):
            ctx = _load_ratchet_context_from_github(
                REPO,
                "token",
                head_sha=HEAD_SHA,
                changed_files=[
                    {"filename": "14-ai-development/work-items/AID-2027-501/session-evidence.md"}
                ],
            )
        self.assertEqual(ctx["worker_session_id"], UUID_WORKER)
        self.assertEqual(ctx["author_session_id"], UUID_AUTHOR)
        self.assertIsNone(ctx["committer_session_id"])
        self.assertEqual(ctx["allowed_roles_by_owner"], {})

    def test_p1_3_cli_passes_allowed_roles_by_owner(self) -> None:
        ack_body = _make_ack_comment_body(
            owner="I",
            owner_login="oahcom",
            owner_session_id=UUID_OWNER_I,
            owner_role="chief-steward",
        )
        payload = {
            "repo": REPO,
            "pr_number": PR_NUMBER,
            "head_sha": HEAD_SHA,
            "head_commit_timestamp": HEAD_TS,
            "pr_author": "oahcom",
            "pr_labels": ["fast-track"],
            "changed_files": [{"filename": "14-ai-development/prompts/x.md"}],
            "reviews": [],
            "comments": [
                {
                    "author_login": "oahcom",
                    "created_at": ACK_TS,
                    "is_minimized": False,
                    "body": ack_body,
                }
            ],
            "ratchet_context": {
                "worker_session_id": UUID_WORKER,
                "allowed_roles_by_owner": {"I": ["chief-steward"]},
            },
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            in_path = os.path.join(tmpdir, "input.json")
            out_json = os.path.join(tmpdir, "verdict.json")
            with open(in_path, "w", encoding="utf-8") as fh:
                json.dump(payload, fh)
            exit_code = cli_main(
                ["--input-json", in_path, "--output-json", out_json, "--strict"]
            )
            self.assertEqual(exit_code, 0)
            with open(out_json, "r", encoding="utf-8") as fh:
                verdict = json.load(fh)
        self.assertTrue(verdict["eligible"], msg=verdict["failures"])
        self.assertEqual(verdict["approved_owners"], ["owner:I"])

    def test_p1_4_malformed_owner_ack_payload_diagnostics(self) -> None:
        cases = {
            "missing_owner": '<!-- AIMBA_OWNER_ACK {"repo": "%s"} -->' % REPO,
            "unknown_keys": (
                '<!-- AIMBA_OWNER_ACK {"repo": "%s", "owner_id": "I"} -->' % REPO
            ),
            "invalid_json": '<!-- AIMBA_OWNER_ACK {"repo": } -->',
        }
        verdicts: dict[str, dict] = {}
        for label, body in cases.items():
            verdict = validate_owner_acks(
                repo=REPO,
                pr_number=PR_NUMBER,
                head_sha=HEAD_SHA,
                head_commit_timestamp=HEAD_TS,
                pr_author="oahcom",
                required_owners=["I"],
                reviews=[],
                comments=[
                    {
                        "author_login": "oahcom",
                        "created_at": ACK_TS,
                        "is_minimized": False,
                        "body": body,
                    }
                ],
                ratchet_context=_base_ratchet_ctx(),
                now=EVAL_NOW,
            )
            verdicts[label] = verdict
            self.assertFalse(verdict["eligible"], msg=label)
            self.assertTrue(
                any(
                    failure.startswith("malformed_owner_ack_payload")
                    for failure in verdict["failures"]
                ),
                msg=f"{label}: {verdict['failures']}",
            )
        self.assertIn(
            "malformed_owner_ack_payload:unknown_keys:owner_id",
            verdicts["unknown_keys"]["failures"],
        )
        self.assertIn(
            "malformed_owner_ack_payload:invalid_json",
            verdicts["invalid_json"]["failures"],
        )

    def test_p1_5_ack_timestamp_in_future_blocked(self) -> None:
        future_ack = (EVAL_NOW + timedelta(minutes=6)).isoformat()
        verdict = validate_owner_acks(
            repo=REPO,
            pr_number=PR_NUMBER,
            head_sha=HEAD_SHA,
            head_commit_timestamp=HEAD_TS,
            pr_author="oahcom",
            required_owners=["I"],
            reviews=[],
            comments=[
                {
                    "author_login": "oahcom",
                    "created_at": ACK_TS,
                    "is_minimized": False,
                    "body": _make_ack_comment_body(
                        owner="I",
                        owner_login="oahcom",
                        owner_session_id=UUID_OWNER_I,
                        ack_timestamp=future_ack,
                    ),
                }
            ],
            ratchet_context=_base_ratchet_ctx(),
            now=EVAL_NOW,
        )
        self.assertFalse(verdict["eligible"])
        self.assertIn("owner:I:ack_timestamp_in_future", verdict["failures"])

        within_skew = validate_owner_acks(
            repo=REPO,
            pr_number=PR_NUMBER,
            head_sha=HEAD_SHA,
            head_commit_timestamp=HEAD_TS,
            pr_author="oahcom",
            required_owners=["I"],
            reviews=[],
            comments=[
                {
                    "author_login": "oahcom",
                    "created_at": ACK_TS,
                    "is_minimized": False,
                    "body": _make_ack_comment_body(
                        owner="I",
                        owner_login="oahcom",
                        owner_session_id=UUID_OWNER_I,
                        ack_timestamp=(EVAL_NOW + timedelta(minutes=4)).isoformat(),
                    ),
                }
            ],
            ratchet_context=_base_ratchet_ctx(),
            now=EVAL_NOW,
        )
        self.assertTrue(within_skew["eligible"], msg=within_skew["failures"])


class TestDiffFallbackHelpers(unittest.TestCase):
    def test_local_git_diff_rejects_invalid_shas(self) -> None:
        self.assertIsNone(_local_git_diff_text(None, HEAD_SHA))
        self.assertIsNone(_local_git_diff_text("not-a-sha", HEAD_SHA))
        self.assertIsNone(_local_git_diff_text(ALT_SHA, "short"))

    def test_local_git_diff_fetches_missing_base_and_head_shas(self) -> None:
        calls: list[list[str]] = []

        def fake_run(cmd, **kwargs):  # noqa: ANN001, ANN003
            calls.append(list(cmd))
            if cmd[:3] == ["git", "cat-file", "-e"]:
                raise subprocess.CalledProcessError(1, cmd)
            if cmd[:2] == ["git", "fetch"]:
                return subprocess.CompletedProcess(cmd, 0)
            if cmd[:2] == ["git", "diff"]:
                return subprocess.CompletedProcess(
                    cmd, 0, stdout=b"diff --git a/f.py b/f.py\n+ok\n", stderr=b""
                )
            raise AssertionError(f"unexpected subprocess command: {cmd}")

        with mock.patch("scripts.ci.fast_track.owner_ack_validator.subprocess.run", side_effect=fake_run):
            diff = _local_git_diff_text(ALT_SHA, HEAD_SHA)

        self.assertEqual(diff, "diff --git a/f.py b/f.py\n+ok\n")
        self.assertIn(["git", "fetch", "--no-tags", "--depth=1", "origin", ALT_SHA], calls)
        self.assertIn(["git", "fetch", "--no-tags", "--depth=1", "origin", HEAD_SHA], calls)

    def test_local_git_diff_skips_fetch_when_commits_present(self) -> None:
        calls: list[list[str]] = []

        def fake_run(cmd, **kwargs):  # noqa: ANN001, ANN003
            calls.append(list(cmd))
            if cmd[:3] == ["git", "cat-file", "-e"]:
                return subprocess.CompletedProcess(cmd, 0)
            if cmd[:2] == ["git", "diff"]:
                return subprocess.CompletedProcess(cmd, 0, stdout=b"diff-ok", stderr=b"")
            raise AssertionError(f"unexpected subprocess command: {cmd}")

        with mock.patch("scripts.ci.fast_track.owner_ack_validator.subprocess.run", side_effect=fake_run):
            diff = _local_git_diff_text(ALT_SHA, HEAD_SHA)

        self.assertEqual(diff, "diff-ok")
        self.assertFalse(any(cmd[:2] == ["git", "fetch"] for cmd in calls))

    def test_local_git_diff_returns_none_on_diff_error(self) -> None:
        def fake_run(cmd, **kwargs):  # noqa: ANN001, ANN003
            if cmd[:3] == ["git", "cat-file", "-e"]:
                return subprocess.CompletedProcess(cmd, 0)
            raise subprocess.CalledProcessError(128, cmd)

        with mock.patch("scripts.ci.fast_track.owner_ack_validator.subprocess.run", side_effect=fake_run):
            self.assertIsNone(_local_git_diff_text(ALT_SHA, HEAD_SHA))

    def test_reconstruct_diff_from_files_handles_modified_renamed_and_empty(self) -> None:
        files = [
            {"filename": "a.py", "patch": "@@ -1 +1 @@\n-old\n+new", "changes": 2},
            {
                "filename": "new.py",
                "previous_filename": "old.py",
                "patch": "@@ -1 +1 @@\n-a\n+b",
                "changes": 2,
            },
            {"filename": "empty.txt", "patch": None, "changes": 0},
        ]
        diff = _reconstruct_diff_from_files(files)
        assert diff is not None
        self.assertIn("diff --git a/a.py b/a.py", diff)
        self.assertIn("diff --git a/old.py b/new.py", diff)
        self.assertNotIn("empty.txt", diff)

    def test_reconstruct_diff_from_files_fails_closed_when_patch_missing(self) -> None:
        files = [
            {"filename": "large.bin", "patch": None, "changes": 50},
        ]
        self.assertIsNone(_reconstruct_diff_from_files(files))
        self.assertIsNone(_reconstruct_diff_from_files([]))


if __name__ == "__main__":
    unittest.main()
