"""Unit tests for scripts.ci.fast_track.owner_ack_validator (stdlib unittest)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
import os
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
    _parse_session_ratchet_yaml,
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

from tests.ci.fast_track._owner_ack_test_helpers import (
    ACK_TS,
    ALT_SHA,
    BASE_BRANCH,
    BASE_SHA,
    EVAL_NOW,
    HEAD_SHA,
    HEAD_TS,
    PR_NUMBER,
    REPO,
    UUID_AUTHOR,
    UUID_COMMITTER,
    UUID_OWNER_A,
    UUID_OWNER_D,
    UUID_OWNER_I,
    UUID_RETIRED,
    UUID_WORKER,
    _FakeHttpResponse,
    _commit_payload,
    _fake_urlopen,
    _pr_payload,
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
            ("/git/trees/", json.dumps({"truncated": False, "tree": [{"path": f"docs/en/00-governance/f{i}.md", "mode": "100644"} for i in range(100)] + [{"path": "docs/en/00-governance/owner.md", "mode": "100644"}]}), ""),
            (
                "contents/scripts/ci/config/release-owners.json",
                json.dumps({"owners": {"A": {"trusted_logins": ["oahcom"]}, "I": {"trusted_logins": ["oahcom"]}}}),
                "",
            ),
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
        def _gov_side_effect(url: str, token: str, accept: str = "") -> str:
            if "release-owners.json" in url:
                return json.dumps({"owners": {"I": {"trusted_logins": ["oahcom"]}}})
            return governed

        with mock.patch(
            "scripts.ci.fast_track.owner_ack_validator._github_api_get_text",
            side_effect=_gov_side_effect,
        ) as mocked_get:
            ctx = _load_ratchet_context_from_github(
                REPO, "token", base_sha=BASE_SHA, head_sha=HEAD_SHA, changed_files=[]
            )
        called_url = mocked_get.call_args[0][0]
        self.assertIn(f"ref={BASE_SHA}", called_url)
        self.assertNotIn(f"ref={HEAD_SHA}", called_url)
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
                json.dumps({"owners": {"I": {"trusted_logins": ["oahcom"]}}}),
                urllib.error.HTTPError("u", 404, "Not Found", None, None),
                evidence,
            ],
        ) as mocked_get:
            ctx = _load_ratchet_context_from_github(
                REPO,
                "token",
                base_sha=BASE_SHA,
                head_sha=HEAD_SHA,
                changed_files=[
                    {"filename": "14-ai-development/work-items/AID-2027-501/session-evidence.md"}
                ],
            )
        self.assertEqual(mocked_get.call_count, 3)
        for call in mocked_get.call_args_list:
            self.assertIn(f"ref={BASE_SHA}", call[0][0])
            self.assertNotIn(f"ref={HEAD_SHA}", call[0][0])
        self.assertEqual(ctx["worker_session_id"], UUID_WORKER)
        self.assertEqual(ctx["author_session_id"], UUID_AUTHOR)
        self.assertIsNone(ctx["committer_session_id"])
        self.assertEqual(ctx["allowed_roles_by_owner"], {})

    def test_r2_p1_1_missing_ratchet_and_base_evidence_fails_closed(self) -> None:
        with mock.patch(
            "scripts.ci.fast_track.owner_ack_validator._github_api_get_text",
            side_effect=urllib.error.HTTPError("u", 404, "Not Found", None, None),
        ) as mocked_get:
            with self.assertRaises(GitHubContextError) as exc_ctx:
                _load_ratchet_context_from_github(
                    REPO,
                    "token",
                    base_sha=BASE_SHA,
                    head_sha=HEAD_SHA,
                    changed_files=[
                        {"filename": "14-ai-development/work-items/AID-2027-501/session-evidence.md"}
                    ],
                )
        self.assertIn("missing_governed_session_ratchet_on_base", str(exc_ctx.exception))
        for call in mocked_get.call_args_list:
            self.assertIn(f"ref={BASE_SHA}", call[0][0])
            self.assertNotIn(f"ref={HEAD_SHA}", call[0][0])

    def test_p1_3_cli_passes_allowed_roles_by_owner(self) -> None:
        now_utc = datetime.now(timezone.utc).replace(microsecond=0)
        head_ts = (now_utc - timedelta(hours=2)).isoformat().replace("+00:00", "Z")
        ack_ts = (now_utc - timedelta(hours=1)).isoformat().replace("+00:00", "Z")
        ack_body = _make_ack_comment_body(
            owner="I",
            owner_login="oahcom",
            owner_session_id=UUID_OWNER_I,
            owner_role="chief-steward",
            ack_timestamp=ack_ts,
        )
        payload = {
            "repo": REPO,
            "pr_number": PR_NUMBER,
            "base_branch": BASE_BRANCH,
            "head_sha": HEAD_SHA,
            "head_commit_timestamp": head_ts,
            "pr_author": "oahcom",
            "pr_labels": ["fast-track"],
            "changed_files": [{"filename": "00-governance/prompts/x.md"}],
            "reviews": [],
            "comments": [
                {
                    "author_login": "oahcom",
                    "created_at": ack_ts,
                    "is_minimized": False,
                    "body": ack_body,
                }
            ],
            "ratchet_context": {
                "worker_session_id": UUID_WORKER,
                "trusted_logins_by_owner": {"I": ["oahcom"]},
                "trusted_session_ids_by_owner": {"I": [UUID_OWNER_I]},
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
        self.assertEqual(verdict["base_branch"], BASE_BRANCH)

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

    def test_p0_1_ratchet_rejects_missing_or_invalid_base_sha(self) -> None:
        with self.assertRaises(GitHubContextError):
            _load_ratchet_context_from_github(
                REPO, "token", base_sha="", head_sha=HEAD_SHA, changed_files=[]
            )
        with self.assertRaises(GitHubContextError):
            _load_ratchet_context_from_github(
                REPO, "token", base_sha="not-a-sha", head_sha=HEAD_SHA, changed_files=[]
            )

    def test_p0_2_commented_and_pending_reviews_do_not_clear_veto_or_approval(self) -> None:
        ack_body = _make_ack_comment_body(
            owner="A",
            owner_login="owner-a",
            owner_session_id=UUID_OWNER_A,
        )
        verdict_veto_kept = validate_owner_acks(
            repo=REPO,
            pr_number=PR_NUMBER,
            base_branch=BASE_BRANCH,
            head_sha=HEAD_SHA,
            head_commit_timestamp=HEAD_TS,
            pr_author="pr-author",
            required_owners=["A"],
            reviews=[
                {
                    "author_login": "owner-a",
                    "state": "APPROVED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": ACK_TS,
                    "body": ack_body,
                },
                {
                    "author_login": "sec-reviewer",
                    "state": "CHANGES_REQUESTED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": "2026-12-10T11:10:00Z",
                    "body": "Fix issue",
                },
                {
                    "author_login": "sec-reviewer",
                    "state": "COMMENTED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": "2026-12-10T11:20:00Z",
                    "body": "Just a note",
                },
                {
                    "author_login": "sec-reviewer",
                    "state": "PENDING",
                    "commit_id": HEAD_SHA,
                    "submitted_at": "2026-12-10T11:30:00Z",
                    "body": "Draft",
                },
            ],
            comments=[],
            ratchet_context=_base_ratchet_ctx(),
            now=EVAL_NOW,
        )
        self.assertFalse(verdict_veto_kept["eligible"])
        self.assertEqual(verdict_veto_kept["vetoed_by_changes_requested"], ["sec-reviewer"])

        verdict_approval_kept = validate_owner_acks(
            repo=REPO,
            pr_number=PR_NUMBER,
            base_branch=BASE_BRANCH,
            head_sha=HEAD_SHA,
            head_commit_timestamp=HEAD_TS,
            pr_author="pr-author",
            required_owners=["A"],
            reviews=[
                {
                    "author_login": "owner-a",
                    "state": "APPROVED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": ACK_TS,
                    "body": ack_body,
                },
                {
                    "author_login": "owner-a",
                    "state": "COMMENTED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": "2026-12-10T11:25:00Z",
                    "body": "Follow-up remark",
                },
            ],
            comments=[],
            ratchet_context=_base_ratchet_ctx(),
            now=EVAL_NOW,
        )
        self.assertTrue(verdict_approval_kept["eligible"], msg=verdict_approval_kept["failures"])
        self.assertEqual(verdict_approval_kept["base_branch"], BASE_BRANCH)

    def test_p1_6_graphql_is_minimized_and_unknown_status_fail_closed(self) -> None:
        ack_body = _make_ack_comment_body(
            owner="A",
            owner_login="oahcom",
            owner_session_id=UUID_OWNER_A,
        )
        # GraphQL camelCase isMinimized=True must be ignored.
        verdict_min = validate_owner_acks(
            repo=REPO,
            pr_number=PR_NUMBER,
            base_branch=BASE_BRANCH,
            head_sha=HEAD_SHA,
            head_commit_timestamp=HEAD_TS,
            pr_author="oahcom",
            required_owners=["A"],
            reviews=[],
            comments=[{"author_login": "oahcom", "created_at": ACK_TS, "isMinimized": True, "body": ack_body}],
            ratchet_context=_base_ratchet_ctx(),
            now=EVAL_NOW,
        )
        self.assertFalse(verdict_min["eligible"])

        # Missing both is_minimized and isMinimized must fail closed.
        verdict_unknown = validate_owner_acks(
            repo=REPO,
            pr_number=PR_NUMBER,
            base_branch=BASE_BRANCH,
            head_sha=HEAD_SHA,
            head_commit_timestamp=HEAD_TS,
            pr_author="oahcom",
            required_owners=["A"],
            reviews=[],
            comments=[{"author_login": "oahcom", "created_at": ACK_TS, "body": ack_body}],
            ratchet_context=_base_ratchet_ctx(),
            now=EVAL_NOW,
        )
        self.assertFalse(verdict_unknown["eligible"])
        self.assertIn("comment_minimized_status_unknown:oahcom", verdict_unknown["failures"])

        # GraphQL enrichment in _load_context_from_github populates isMinimized.
        routes = [
            ("/commits/", _commit_payload(), ""),
            ("/git/trees/", json.dumps({"truncated": False, "tree": [{"path": "00-governance/a.md", "mode": "100644"}]}), ""),
            (
                "contents/scripts/ci/config/release-owners.json",
                json.dumps({"owners": {"A": {"trusted_logins": ["oahcom"]}, "I": {"trusted_logins": ["oahcom"]}}}),
                "",
            ),
            ("contents/.governance/session-ratchet.yaml", f"worker_session_id: {UUID_WORKER}\n", ""),
            (f"/pulls/{PR_NUMBER}/files?per_page=100", json.dumps([{"filename": "00-governance/a.md"}]), ""),
            (f"/pulls/{PR_NUMBER}/reviews?per_page=100", "[]", ""),
            (
                f"/issues/{PR_NUMBER}/comments?per_page=100",
                json.dumps([{"node_id": "IC_1", "user": {"login": "oahcom"}, "created_at": ACK_TS, "body": ack_body}]),
                "",
            ),
            (
                "/graphql",
                json.dumps({"data": {"nodes": [{"id": "IC_1", "isMinimized": True}]}}),
                "",
            ),
            (f"/pulls/{PR_NUMBER}", _pr_payload(1), ""),
        ]
        with mock.patch(
            "scripts.ci.fast_track.owner_ack_validator.urllib.request.urlopen",
            side_effect=_fake_urlopen(routes),
        ):
            ctx = _load_context_from_github(REPO, PR_NUMBER, "token")
        self.assertEqual(ctx["base_branch"], BASE_BRANCH)
        self.assertTrue(ctx["comments"][0]["is_minimized"])
        self.assertNotIn("isMinimized", ctx["comments"][0])
