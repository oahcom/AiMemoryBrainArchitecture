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
            "base": {"ref": "release/2026-12-12", "sha": "b" * 40},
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
                REPO,
                "token",
                head_sha=HEAD_SHA,
                base_sha="b" * 40,
                changed_files=[],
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
                base_sha="b" * 40,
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
            with mock.patch.dict(
                os.environ,
                {"FAST_TRACK_HMAC_SECRET": "unit-test-fast-track-hmac-secret"},
                clear=False,
            ):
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



    def test_p1_ratchet_fetches_governed_yaml_from_trusted_base_sha(self) -> None:
        base_sha = "b" * 40
        requested_urls: list[str] = []

        def fake_get_text(url: str, token: str, accept: str) -> str:
            requested_urls.append(url)
            return f"worker_session_id: {UUID_WORKER}\n"

        with mock.patch(
            "scripts.ci.fast_track.owner_ack_validator._github_api_get_text",
            side_effect=fake_get_text,
        ):
            ctx = _load_ratchet_context_from_github(
                REPO,
                "token",
                head_sha=HEAD_SHA,
                base_sha=base_sha,
                changed_files=[],
            )
        self.assertEqual(ctx["worker_session_id"], UUID_WORKER)
        self.assertEqual(len(requested_urls), 1)
        self.assertIn(f"ref={base_sha}", requested_urls[0])
        self.assertNotIn(f"ref={HEAD_SHA}", requested_urls[0])

    def test_p2_ratchet_fails_closed_when_base_sha_missing_or_blank(self) -> None:
        for bad_base_sha in (None, "", "   "):
            with mock.patch(
                "scripts.ci.fast_track.owner_ack_validator._github_api_get_text"
            ) as mock_get:
                with self.assertRaises(GitHubContextError) as ctx:
                    _load_ratchet_context_from_github(
                        REPO,
                        "token",
                        head_sha=HEAD_SHA,
                        base_sha=bad_base_sha,
                        changed_files=[],
                    )
                self.assertIn("missing_pr_base_sha", str(ctx.exception))
                mock_get.assert_not_called()

    def test_p1_cli_fails_closed_when_hmac_secret_missing(self) -> None:
        payload = {
            "repo": REPO,
            "pr_number": PR_NUMBER,
            "head_sha": HEAD_SHA,
            "base_sha": "b" * 40,
            "base_branch": "release/2026-12-12",
            "head_commit_timestamp": HEAD_TS,
            "pr_author": "pr-author",
            "pr_labels": ["fast-track"],
            "changed_files": [{"filename": "06-memory-context/spec.md"}],
            "reviews": [],
            "comments": [],
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            in_path = os.path.join(tmpdir, "input.json")
            out_json = os.path.join(tmpdir, "verdict.json")
            with open(in_path, "w", encoding="utf-8") as fh:
                json.dump(payload, fh)
            clean_env = {
                k: v for k, v in os.environ.items()
                if k not in ("FAST_TRACK_HMAC_SECRET", "FAST_TRACK_RECEIPT_HMAC_SECRET")
            }
            with mock.patch.dict(os.environ, clean_env, clear=True):
                exit_code = cli_main(["--input-json", in_path, "--output-json", out_json])
            self.assertEqual(exit_code, 2)
            self.assertFalse(os.path.exists(out_json))

    def test_p1_cli_signs_verdict_envelope_from_env_secret(self) -> None:
        from scripts.ci.fast_track.owner_ack_models import (
            VERDICT_PROVENANCE_ALGORITHM,
            VERDICT_PROVENANCE_ISSUER,
            compute_verdict_hmac,
        )

        secret = "cli-integration-hmac-secret-value"
        payload = {
            "repo": REPO,
            "pr_number": PR_NUMBER,
            "head_sha": HEAD_SHA,
            "base_sha": "b" * 40,
            "base_branch": "release/2026-12-12",
            "head_commit_timestamp": HEAD_TS,
            "pr_author": "pr-author",
            "pr_labels": ["fast-track"],
            "changed_files": [{"filename": "06-memory-context/spec.md"}],
            "reviews": [],
            "comments": [],
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            in_path = os.path.join(tmpdir, "input.json")
            out_json = os.path.join(tmpdir, "verdict.json")
            with open(in_path, "w", encoding="utf-8") as fh:
                json.dump(payload, fh)
            with mock.patch.dict(os.environ, {"FAST_TRACK_HMAC_SECRET": secret}, clear=False):
                exit_code = cli_main(["--input-json", in_path, "--output-json", out_json])
            self.assertEqual(exit_code, 0)
            with open(out_json, "r", encoding="utf-8") as fh:
                verdict = json.load(fh)
        prov = verdict["verdict_provenance"]
        self.assertEqual(prov["algorithm"], VERDICT_PROVENANCE_ALGORITHM)
        self.assertEqual(prov["issuer"], VERDICT_PROVENANCE_ISSUER)
        expected = compute_verdict_hmac(
            verdict,
            secret,
            algorithm=prov["algorithm"],
            issuer=prov["issuer"],
            signed_at=prov["signed_at"],
        )
        self.assertEqual(prov["signature"], expected)


    def test_compute_and_sign_verdict_rejects_whitespace_only_secret(self) -> None:
        from scripts.ci.fast_track.owner_ack_models import compute_verdict_hmac, sign_verdict

        verdict = {"eligible": True, "pr_number": 3949}
        for bad_secret in ("", "   ", "\t\n", b"", b"   ", b"\r\n"):
            with self.assertRaises(ValueError):
                compute_verdict_hmac(
                    verdict,
                    bad_secret,
                    signed_at="2026-12-12T00:00:00Z",
                )
            with self.assertRaises(ValueError):
                sign_verdict(verdict, bad_secret, signed_at="2026-12-12T00:00:00Z")

    def test_cli_rejects_whitespace_only_hmac_secret(self) -> None:
        import os
        import tempfile
        from unittest import mock
        from scripts.ci.fast_track.owner_ack_validator import main as cli_main

        payload = {
            "repo": "oahcom/AiMemoryBrainArchitecture",
            "pr_number": 3949,
            "head_sha": HEAD_SHA,
            "base_sha": "b" * 40,
            "base_branch": "release/2026-12-12",
            "head_commit_timestamp": HEAD_TS,
            "pr_author": "pr-author",
            "pr_labels": ["fast-track"],
            "changed_files": [{"filename": "06-memory-context/spec.md"}],
            "reviews": [],
            "comments": [],
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            in_path = os.path.join(tmpdir, "input.json")
            out_json = os.path.join(tmpdir, "verdict.json")
            with open(in_path, "w", encoding="utf-8") as fh:
                json.dump(payload, fh)
            with mock.patch.dict(
                os.environ,
                {"FAST_TRACK_HMAC_SECRET": "   \t\n ", "FAST_TRACK_RECEIPT_HMAC_SECRET": ""},
                clear=False,
            ):
                exit_code = cli_main(["--input-json", in_path, "--output-json", out_json])
            self.assertEqual(exit_code, 2)
            self.assertFalse(os.path.exists(out_json))

    def test_compute_verdict_hmac_matches_fixed_test_vector(self) -> None:
        from scripts.ci.fast_track.owner_ack_models import (
            VERDICT_PROVENANCE_ALGORITHM,
            VERDICT_PROVENANCE_ISSUER,
            compute_verdict_hmac,
        )

        verdict = {
            "base_branch": "release/2026-12-12",
            "eligible": True,
            "pr_number": 3949,
            "repo": "oahcom/AiMemoryBrainArchitecture",
        }
        actual = compute_verdict_hmac(
            verdict,
            "aimba-fixed-vector-secret-v1",
            algorithm=VERDICT_PROVENANCE_ALGORITHM,
            issuer=VERDICT_PROVENANCE_ISSUER,
            signed_at="2026-12-12T00:00:00Z",
        )
        self.assertEqual(actual, "9726c45598446a08501c3b5ce26585abdda2994b023cb54a558e2db014c4d3fb")

if __name__ == "__main__":
    unittest.main()
