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

HEAD_SHA = "a" * 40
ALT_SHA = "b" * 40
BASE_SHA = "c" * 40
BASE_BRANCH = "release/2026-12-12"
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
            "base": {"sha": BASE_SHA, "ref": BASE_BRANCH},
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
        ack_body = _make_ack_comment_body(
            owner="I",
            owner_login="oahcom",
            owner_session_id=UUID_OWNER_I,
            owner_role="chief-steward",
        )
        payload = {
            "repo": REPO,
            "pr_number": PR_NUMBER,
            "base_branch": BASE_BRANCH,
            "head_sha": HEAD_SHA,
            "head_commit_timestamp": HEAD_TS,
            "pr_author": "oahcom",
            "pr_labels": ["fast-track"],
            "changed_files": [{"filename": "00-governance/prompts/x.md"}],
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

    def test_r2_p1_6_graphql_enrichment_fail_closed_paths(self) -> None:
        ack_body = _make_ack_comment_body(
            owner="A",
            owner_login="oahcom",
            owner_session_id=UUID_OWNER_A,
        )
        base_routes = [
            ("/commits/", _commit_payload(), ""),
            ("contents/.governance/session-ratchet.yaml", f"worker_session_id: {UUID_WORKER}\n", ""),
            (f"/pulls/{PR_NUMBER}/files?per_page=100", json.dumps([{"filename": "00-governance/a.md"}]), ""),
            (f"/pulls/{PR_NUMBER}/reviews?per_page=100", "[]", ""),
            (f"/pulls/{PR_NUMBER}", _pr_payload(1), ""),
        ]
        # 1. GraphQL non-empty errors fails closed.
        routes_err = [
            *base_routes[:-1],
            (
                f"/issues/{PR_NUMBER}/comments?per_page=100",
                json.dumps([{"node_id": "IC_1", "user": {"login": "oahcom"}, "created_at": ACK_TS, "body": ack_body}]),
                "",
            ),
            ("/graphql", json.dumps({"data": {"nodes": []}, "errors": [{"message": "forbidden"}]}), ""),
            base_routes[-1],
        ]
        with mock.patch(
            "scripts.ci.fast_track.owner_ack_validator.urllib.request.urlopen",
            side_effect=_fake_urlopen(routes_err),
        ):
            with self.assertRaises(GitHubContextError) as exc_err:
                _load_context_from_github(REPO, PR_NUMBER, "token")
        self.assertIn("graphql_comment_minimized_lookup_failed", str(exc_err.exception))

        # 2. GraphQL missing node (null entry) fails closed.
        routes_missing_node = [
            *base_routes[:-1],
            (
                f"/issues/{PR_NUMBER}/comments?per_page=100",
                json.dumps([{"node_id": "IC_1", "user": {"login": "oahcom"}, "created_at": ACK_TS, "body": ack_body}]),
                "",
            ),
            ("/graphql", json.dumps({"data": {"nodes": [None]}}), ""),
            base_routes[-1],
        ]
        with mock.patch(
            "scripts.ci.fast_track.owner_ack_validator.urllib.request.urlopen",
            side_effect=_fake_urlopen(routes_missing_node),
        ):
            with self.assertRaises(GitHubContextError) as exc_node:
                _load_context_from_github(REPO, PR_NUMBER, "token")
        self.assertIn("graphql_comment_minimized_missing_node:IC_1", str(exc_node.exception))

        # 3. Comment missing node_id fails closed.
        routes_no_id = [
            *base_routes[:-1],
            (
                f"/issues/{PR_NUMBER}/comments?per_page=100",
                json.dumps([{"user": {"login": "oahcom"}, "created_at": ACK_TS, "body": ack_body}]),
                "",
            ),
            base_routes[-1],
        ]
        with mock.patch(
            "scripts.ci.fast_track.owner_ack_validator.urllib.request.urlopen",
            side_effect=_fake_urlopen(routes_no_id),
        ):
            with self.assertRaises(GitHubContextError) as exc_no_id:
                _load_context_from_github(REPO, PR_NUMBER, "token")
        self.assertIn("node_id", str(exc_no_id.exception))

    def test_r2_p1_3_context_error_uses_resolved_pr_num_and_path_failure_clears_fast_track_eligible(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            event_path = os.path.join(tmpdir, "event.json")
            with open(event_path, "w", encoding="utf-8") as fh:
                json.dump({"pull_request": {"number": PR_NUMBER}}, fh)
            out_err = os.path.join(tmpdir, "ctx_err.json")
            with mock.patch.dict(
                os.environ,
                {"GITHUB_TOKEN": "tok", "GITHUB_REPOSITORY": REPO, "GITHUB_EVENT_PATH": event_path},
                clear=False,
            ), mock.patch(
                "scripts.ci.fast_track.owner_ack_validator._load_context_from_github",
                side_effect=GitHubContextError("boom"),
            ):
                rc = cli_main(["--strict", "--output-json", out_err])
            self.assertEqual(rc, 1)
            with open(out_err, "r", encoding="utf-8") as fh:
                v_err = json.load(fh)
            self.assertEqual(v_err["pr_number"], PR_NUMBER)

            # Unmapped path must set both eligible=False and fast_track_eligible=False.
            in_path = os.path.join(tmpdir, "unmapped.json")
            out_path = os.path.join(tmpdir, "unmapped_out.json")
            payload = {
                "repo": REPO,
                "pr_number": PR_NUMBER,
                "base_branch": BASE_BRANCH,
                "head_sha": HEAD_SHA,
                "head_commit_timestamp": HEAD_TS,
                "pr_author": "oahcom",
                "pr_labels": ["fast-track"],
                "changed_files": [{"filename": "README.md"}],
                "reviews": [],
                "comments": [],
                "ratchet_context": {"worker_session_id": UUID_WORKER},
            }
            with open(in_path, "w", encoding="utf-8") as fh:
                json.dump(payload, fh)
            rc_path = cli_main(["--input-json", in_path, "--output-json", out_path, "--strict"])
            self.assertEqual(rc_path, 1)
            with open(out_path, "r", encoding="utf-8") as fh:
                v_path = json.load(fh)
            self.assertFalse(v_path["eligible"])
            self.assertFalse(v_path["fast_track_eligible"])

    def test_r3_p1_1_and_p2_3_base_sha_bound_and_timeout_or_context_error_always_exit_1(self) -> None:
        ack_body = _make_ack_comment_body(
            owner="A",
            owner_login="oahcom",
            owner_session_id=UUID_OWNER_A,
        )
        verdict = validate_owner_acks(
            repo=REPO,
            pr_number=PR_NUMBER,
            base_branch=BASE_BRANCH,
            base_sha=BASE_SHA,
            head_sha=HEAD_SHA,
            head_commit_timestamp=HEAD_TS,
            pr_author="oahcom",
            required_owners=["A"],
            reviews=[],
            comments=[{"author_login": "oahcom", "created_at": ACK_TS, "is_minimized": False, "body": ack_body}],
            ratchet_context=_base_ratchet_ctx(),
            now=EVAL_NOW,
        )
        self.assertEqual(verdict["base_sha"], BASE_SHA)

        with tempfile.TemporaryDirectory() as tmpdir:
            # GitHubContextError exits 1 even WITHOUT --strict.
            out_ctx = os.path.join(tmpdir, "ctx_no_strict.json")
            with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "tok"}, clear=False), mock.patch(
                "scripts.ci.fast_track.owner_ack_validator._load_context_from_github",
                side_effect=GitHubContextError("missing_governed_session_ratchet_on_base"),
            ):
                rc_ctx = cli_main(["--repo", REPO, "--pr-number", str(PR_NUMBER), "--output-json", out_ctx])
            self.assertEqual(rc_ctx, 1)

            # TimeoutError exits 1 and writes fallback verdict JSON.
            out_to = os.path.join(tmpdir, "timeout.json")
            with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "tok"}, clear=False), mock.patch(
                "scripts.ci.fast_track.owner_ack_validator._load_context_from_github",
                side_effect=TimeoutError("read timed out"),
            ):
                rc_to = cli_main(["--repo", REPO, "--pr-number", str(PR_NUMBER), "--output-json", out_to])
            self.assertEqual(rc_to, 1)
            with open(out_to, "r", encoding="utf-8") as fh:
                v_to = json.load(fh)
            self.assertEqual(v_to["fast_track_status"], STATUS_FALLBACK)
            self.assertTrue(any("github_transport_error:TimeoutError" in f for f in v_to["failures"]))

    def test_p1_9_cli_strict_missing_args_and_http_url_errors_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            out_json = os.path.join(tmpdir, "verdict.json")
            with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "", "GITHUB_REPOSITORY": ""}, clear=False):
                rc = cli_main(["--strict", "--output-json", out_json])
            self.assertEqual(rc, 1)
            with open(out_json, "r", encoding="utf-8") as fh:
                verdict = json.load(fh)
            self.assertFalse(verdict["eligible"])
            self.assertIn("missing_github_context_or_input_json", verdict["failures"])

            # HTTPError emits fail-closed fallback verdict and exits non-zero.
            out_http = os.path.join(tmpdir, "http_verdict.json")
            with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "tok"}, clear=False), mock.patch(
                "scripts.ci.fast_track.owner_ack_validator._load_context_from_github",
                side_effect=urllib.error.HTTPError("https://api.github.com", 502, "Bad Gateway", None, None),
            ):
                rc_http = cli_main(["--repo", REPO, "--pr-number", str(PR_NUMBER), "--output-json", out_http])
            self.assertEqual(rc_http, 1)
            with open(out_http, "r", encoding="utf-8") as fh:
                v_http = json.load(fh)
            self.assertEqual(v_http["fast_track_status"], STATUS_FALLBACK)
            self.assertIn("github_http_error:HTTP_502", v_http["failures"])

            # URLError emits fail-closed fallback verdict and exits non-zero.
            out_url = os.path.join(tmpdir, "url_verdict.json")
            with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "tok"}, clear=False), mock.patch(
                "scripts.ci.fast_track.owner_ack_validator._load_context_from_github",
                side_effect=urllib.error.URLError("connection refused"),
            ):
                rc_url = cli_main(["--repo", REPO, "--pr-number", str(PR_NUMBER), "--output-json", out_url])
            self.assertEqual(rc_url, 1)
            with open(out_url, "r", encoding="utf-8") as fh:
                v_url = json.load(fh)
            self.assertEqual(v_url["fast_track_status"], STATUS_FALLBACK)
            self.assertIn("github_url_error:connection refused", v_url["failures"])


    def test_p1_10_dismissed_after_approved_revokes_owner_approval(self) -> None:
        ack_body = _make_ack_comment_body(
            owner="A",
            owner_session_id=UUID_OWNER_A,
            owner_login="owner-a",
        )
        verdict = validate_owner_acks(
            repo=REPO,
            pr_number=PR_NUMBER,
            base_branch=BASE_BRANCH,
            base_sha=BASE_SHA,
            head_sha=HEAD_SHA,
            head_commit_timestamp=HEAD_TS,
            pr_author="oahcom",
            required_owners=["A"],
            reviews=[
                {
                    "author_login": "owner-a",
                    "state": "APPROVED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": "2026-12-10T11:00:00Z",
                    "body": ack_body,
                },
                {
                    "author_login": "owner-a",
                    "state": "DISMISSED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": "2026-12-10T11:10:00Z",
                    "body": "Dismissed stale approval",
                },
            ],
            comments=[],
            ratchet_context=_base_ratchet_ctx(),
            now=EVAL_NOW,
        )
        self.assertFalse(verdict["eligible"])
        self.assertEqual(verdict["fast_track_status"], STATUS_FALLBACK)
        self.assertNotIn("owner:A", verdict["approved_owners"])
        self.assertIn("owner:A", verdict["missing_owners"])

    def test_p1_11_dismissed_after_changes_requested_clears_veto_without_approving(self) -> None:
        # Case 1: Single reviewer CHANGES_REQUESTED -> DISMISSED clears veto, does not approve.
        verdict_no_approval = validate_owner_acks(
            repo=REPO,
            pr_number=PR_NUMBER,
            base_branch=BASE_BRANCH,
            base_sha=BASE_SHA,
            head_sha=HEAD_SHA,
            head_commit_timestamp=HEAD_TS,
            pr_author="oahcom",
            required_owners=["A"],
            reviews=[
                {
                    "author_login": "owner-a",
                    "state": "CHANGES_REQUESTED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": "2026-12-10T10:30:00Z",
                    "body": "Needs fixes",
                },
                {
                    "author_login": "owner-a",
                    "state": "DISMISSED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": "2026-12-10T10:40:00Z",
                    "body": "Dismissed",
                },
            ],
            comments=[],
            ratchet_context=_base_ratchet_ctx(),
            now=EVAL_NOW,
        )
        self.assertFalse(verdict_no_approval["eligible"])
        self.assertEqual(verdict_no_approval["fast_track_status"], STATUS_FALLBACK)
        self.assertFalse(
            any(f.startswith("unresolved_changes_requested_veto:") for f in verdict_no_approval["failures"])
        )
        self.assertIn("owner:A", verdict_no_approval["missing_owners"])

        # Case 2: Another reviewer's dismissed CHANGES_REQUESTED no longer vetoes valid approval.
        ack_body = _make_ack_comment_body(
            owner="A",
            owner_session_id=UUID_OWNER_A,
            owner_login="owner-a",
        )
        verdict_unblocked = validate_owner_acks(
            repo=REPO,
            pr_number=PR_NUMBER,
            base_branch=BASE_BRANCH,
            base_sha=BASE_SHA,
            head_sha=HEAD_SHA,
            head_commit_timestamp=HEAD_TS,
            pr_author="oahcom",
            required_owners=["A"],
            reviews=[
                {
                    "author_login": "veto-reviewer",
                    "state": "CHANGES_REQUESTED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": "2026-12-10T10:30:00Z",
                    "body": "Blocking issue",
                },
                {
                    "author_login": "veto-reviewer",
                    "state": "DISMISSED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": "2026-12-10T10:40:00Z",
                    "body": "Veto dismissed",
                },
                {
                    "author_login": "owner-a",
                    "state": "APPROVED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": "2026-12-10T11:00:00Z",
                    "body": ack_body,
                },
            ],
            comments=[],
            ratchet_context=_base_ratchet_ctx(),
            now=EVAL_NOW,
        )
        self.assertTrue(verdict_unblocked["eligible"])
        self.assertEqual(verdict_unblocked["fast_track_status"], STATUS_ELIGIBLE)
        self.assertEqual(verdict_unblocked["approved_owners"], ["owner:A"])

    def test_p1_12_commented_after_approved_preserves_owner_approval(self) -> None:
        ack_body = _make_ack_comment_body(
            owner="A",
            owner_session_id=UUID_OWNER_A,
            owner_login="owner-a",
        )
        verdict = validate_owner_acks(
            repo=REPO,
            pr_number=PR_NUMBER,
            base_branch=BASE_BRANCH,
            base_sha=BASE_SHA,
            head_sha=HEAD_SHA,
            head_commit_timestamp=HEAD_TS,
            pr_author="oahcom",
            required_owners=["A"],
            reviews=[
                {
                    "author_login": "owner-a",
                    "state": "APPROVED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": "2026-12-10T11:00:00Z",
                    "body": ack_body,
                },
                {
                    "author_login": "owner-a",
                    "state": "COMMENTED",
                    "commit_id": HEAD_SHA,
                    "submitted_at": "2026-12-10T11:15:00Z",
                    "body": "Follow-up non-blocking note",
                },
            ],
            comments=[],
            ratchet_context=_base_ratchet_ctx(),
            now=EVAL_NOW,
        )
        self.assertTrue(verdict["eligible"])
        self.assertEqual(verdict["fast_track_status"], STATUS_ELIGIBLE)
        self.assertEqual(verdict["approved_owners"], ["owner:A"])


class TestOwnerAckBaseShaToctouFailClosed(unittest.TestCase):
    """Regression tests for trust-chain base_sha TOCTOU fail-closed enforcement."""

    def test_load_context_rejects_base_sha_drift(self) -> None:
        from unittest import mock
        from scripts.ci.fast_track import owner_ack_validator as validator

        b0 = "a" * 40
        b1 = "b" * 40
        fake_pr = {
            "labels": [{"name": "fast-track"}],
            "changed_files": 0,
            "base": {"sha": b1, "ref": "release/2026-12-14"},
            "head": {"sha": "c" * 40},
            "user": {"login": "alice"},
        }
        with (
            mock.patch.object(validator, "_github_api_request", return_value=fake_pr),
            mock.patch.object(validator, "_github_api_paginate", return_value=[]),
        ):
            with self.assertRaises(validator.GitHubContextError) as ctx:
                validator._load_context_from_github(
                    "oahcom/AiMemoryBrainArchitecture",
                    4022,
                    "tok",
                    expected_base_sha=b0,
                )
        self.assertIn("base_sha_mismatch", str(ctx.exception))
        self.assertIn(b0, str(ctx.exception))
        self.assertIn(b1, str(ctx.exception))

    def test_load_context_rejects_invalid_expected_base_sha(self) -> None:
        from unittest import mock
        from scripts.ci.fast_track import owner_ack_validator as validator

        fake_pr = {
            "labels": [{"name": "fast-track"}],
            "changed_files": 0,
            "base": {"sha": "b" * 40, "ref": "release/2026-12-14"},
            "head": {"sha": "c" * 40},
            "user": {"login": "alice"},
        }
        with (
            mock.patch.object(validator, "_github_api_request", return_value=fake_pr),
            mock.patch.object(validator, "_github_api_paginate", return_value=[]),
        ):
            with self.assertRaises(validator.GitHubContextError) as ctx:
                validator._load_context_from_github(
                    "oahcom/AiMemoryBrainArchitecture",
                    4022,
                    "tok",
                    expected_base_sha="not-a-sha",
                )
        self.assertIn("invalid_expected_base_sha", str(ctx.exception))

    def test_cli_fails_closed_on_expected_base_sha_drift(self) -> None:
        import json, os, tempfile
        from pathlib import Path
        from unittest import mock
        from scripts.ci.fast_track import owner_ack_validator as validator

        b0 = "a" * 40
        b1 = "b" * 40
        fake_pr = {
            "labels": [{"name": "fast-track"}],
            "changed_files": 0,
            "base": {"sha": b1, "ref": "release/2026-12-14"},
            "head": {"sha": "c" * 40},
            "user": {"login": "alice"},
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            out_json = Path(tmpdir) / "verdict.json"
            with (
                mock.patch.dict(os.environ, {"GITHUB_TOKEN": "tok"}),
                mock.patch.object(validator, "_github_api_request", return_value=fake_pr),
                mock.patch.object(validator, "_github_api_paginate", return_value=[]),
            ):
                rc = validator.main([
                    "--repo", "oahcom/AiMemoryBrainArchitecture",
                    "--pr-number", "4022",
                    "--expected-base-sha", b0,
                    "--output-json", str(out_json),
                ])
            self.assertEqual(rc, 1)
            verdict = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertFalse(verdict["eligible"])
            self.assertFalse(verdict["fast_track_eligible"])
            self.assertTrue(any("base_sha_mismatch" in f for f in verdict["failures"]))

    def test_workflow_passes_expected_base_sha_to_validator(self) -> None:
        from pathlib import Path

        repo_root = Path(__file__).resolve().parents[3]
        wf = (repo_root / ".github/workflows/fast-track-owner-ack.yml").read_text(encoding="utf-8")
        self.assertIn("EXPECTED_BASE_SHA: ${{ steps.pr_meta.outputs.base_sha }}", wf)
        self.assertIn('--expected-base-sha "${EXPECTED_BASE_SHA}"', wf)


if __name__ == "__main__":
    unittest.main()
