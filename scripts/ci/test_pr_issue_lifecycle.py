import contextlib, datetime as dt, io, json, os, tempfile, unittest, urllib.error
from pathlib import Path
from unittest import mock
import scripts.ci.pr_issue_lifecycle as lc

SHA, REPO = "0123456789abcdef0123456789abcdef01234567", "oahcom/AiMemoryBrainArchitecture"

class FakeIssueClient:
    def __init__(self):
        self.issues, self.labels, self.comments, self.closed_issue_calls, self.pull_requests = (
            {1: {"state": "open"}, 2: {"state": "open"}}, {1: set(), 2: set()}, {1: [], 2: []}, [], []
        )
    def get_issue(self, n):
        return self.issues.get(n)
    def list_labels(self, n):
        return sorted(self.labels[n])
    def list_comments(self, n):
        return list(self.comments[n])
    def add_comment(self, n, body):
        self.comments[n].append(body)
    def add_label(self, n, label):
        self.labels[n].add(label)
    def remove_label(self, n, label):
        self.labels[n].discard(label)
    def pulls_for_commit(self, _sha):
        return list(self.pull_requests)
    def close_issue(self, n):
        self.closed_issue_calls.append(n)
        self.issues[n]["state"] = "closed"

def _pr(body="Closes #1", base="release/2026-12-09", merged=False, labels=(), num=42, merge_sha=None, head_repo=REPO):
    pr = {"number": num, "body": body, "labels": list(labels), "base": {"ref": base}, "head": {"ref": "feature/work", "sha": SHA, "repo": {"full_name": head_repo}}, "html_url": f"https://github.com/{REPO}/pull/{num}"}
    if merge_sha is not None:
        pr["merged_at"], pr["merge_commit_sha"] = ("2026-12-08T10:00:00Z" if merged else None), merge_sha
    else:
        pr["merged"] = merged
    return pr

def run_main(payload, env, client=None, argv=()):
    with tempfile.NamedTemporaryFile("w", encoding="utf-8") as fh:
        json.dump(payload, fh)
        fh.flush()
        patch_cli = mock.patch("scripts.ci.pr_issue_lifecycle.GitHubIssueClient", return_value=client) if client is not None else contextlib.nullcontext()
        with mock.patch.dict(os.environ, env, clear=False), patch_cli:
            return lc.main(["--event-path", fh.name, *argv])

def make_event(stage="linked_in_review", issues=(1,), sha=SHA, closing=()):
    return lc.LifecycleEvent(42, issues, stage, "feature/work", sha, f"https://github.com/{REPO}/pull/42", "CI verified", ("ci", "release-train"), dt.datetime(2026, 12, 8, tzinfo=dt.timezone.utc), closing)

class LifecycleTestSuite(unittest.TestCase):
    def test_parsing_and_validation(self):
        for body, expected in (("Closes #12; Fixes #13", (12, 13)), ("rEfS #7, #8", (7, 8)), ("Resolves #1 #2, #3", (1, 2, 3)), ("Example:\n```md\nCloses #999\n```\nRefs #5", (5,)), ("Example:\n\n    Closes #123", ()), ("Example:\n\n\tFixes #456", ()), ("> Example:\n>\n>     Closes #789", ()), ("## Example\n    Closes #123", ()), ("---\n    Closes #123", ()), ("```\nexample\n```\n    Closes #123", ()), (" \tCloses #123", ()), ("- intro\n  - Refs #123", (123,)), ("> ~~~\n> Closes #999\n> ~~~\nRefs #5", (5,)), ("> > ```\n> > Closes #888\n> > ```", ()), ("> ```\n> code\nCloses #7", (7,)), ("Example:\n```md\n```not-closing\nCloses #999\n```\nRefs #5", (5,)), ("`Closes #99` Fixes #8", (8,)), ("<!-- Closes #999 -->", ()), ("<!-- a\nCloses #999\nb -->", ()), ("<!-- Closes #999 -->\nRefs #12", (12,))):
            self.assertEqual(lc.parse_issue_references(body), expected)
        self.assertEqual(lc.parse_issue_reference_details("Closes #1; Fixes #2; Resolves #3; Refs #4; Refs #5; Closes #5"), ((1, True), (2, True), (3, True), (4, False), (5, True)))
        for body, res, pat in (("<!-- Closes #999 -->", None, "Closes #123"), ("Closes #404", lambda _n: None, "not found"), ("Fixes #5", lambda _n: {"pull_request": {}}, "pull request")):
            with self.assertRaisesRegex(lc.ValidationError, pat):
                lc.validate_pr_issue_links(body, resolver=res)
        self.assertTrue(lc.validate_pr_issue_links("Refs #5", resolver=lambda _n: {"state": "closed"}).valid)
        self.assertTrue(lc.validate_pr_issue_links("No link", ["NO-ISSUE-REQUIRED"]).exempt)
        for resp, tok, rc in (({"state": "open"}, "", 0), ({"state": "open"}, "tok", 0), (None, "", 1), ({"state": "open", "pull_request": {}}, "", 1)):
            with mock.patch("scripts.ci.pr_issue_lifecycle.GitHubIssueClient") as cls:
                cls.return_value.get_issue.return_value = resp
                self.assertEqual(run_main({"action": "opened", "pull_request": _pr("Closes #999")}, {"GITHUB_TOKEN": tok, "GH_TOKEN": "", "GITHUB_REPOSITORY": ""}, argv=("--validate-only", "--repo", REPO)), rc)
                cls.assert_called_once_with(REPO, token=tok or None)

    def test_client_headers_and_422_label_race(self):
        for tok, expected_auth in ((None, None), ("test-token", "Bearer test-token")):
            with mock.patch("scripts.ci.pr_issue_lifecycle.urlreq.urlopen") as u:
                u.return_value.__enter__.return_value.read.return_value = b'{"state":"open"}'
                lc.GitHubIssueClient(REPO, token=tok).get_issue(12)
                self.assertEqual(u.call_args.args[0].get_header("Authorization"), expected_auth)
        ok = mock.MagicMock()
        ok.__enter__.return_value.read.return_value = b"[]"
        with urllib.error.HTTPError("u", 422, "Unprocessable", {}, io.BytesIO(b'{"errors":[{"code":"already_exists"}]}')) as e422, mock.patch("scripts.ci.pr_issue_lifecycle.urlreq.urlopen", side_effect=[e422, ok]) as u:
            lc.GitHubIssueClient(REPO, token="t").add_label(1, "issue-sync:in-review")
            self.assertEqual(u.call_count, 2)

    def test_stages_monotonicity_closing_and_push_sync(self):
        self.assertEqual(len(set(lc.STAGE_LABELS.values())), 5)
        for stage, label in lc.STAGE_LABELS.items():
            c = FakeIssueClient()
            lc.LifecycleSyncEngine(c).sync(make_event(stage))
            self.assertEqual(c.labels[1], {label})
        c = FakeIssueClient()
        for ev in (make_event(issues=(1, 2)), make_event(issues=(1, 2)), make_event(sha="f" * 40)):
            lc.LifecycleSyncEngine(c).sync(ev)
        self.assertEqual((len(c.comments[1]), len(c.comments[2])), (2, 1))
        for start, stage, expected, count in (("issue-sync:released", "linked_in_review", "issue-sync:released", 0), ("issue-sync:integrated", "linked_in_review", "issue-sync:integrated", 0), ("issue-sync:integrated", "released_to_main", "issue-sync:released", 1)):
            mc = FakeIssueClient()
            mc.labels[1].add(start)
            lc.LifecycleSyncEngine(mc).sync(make_event(stage))
            self.assertEqual((mc.labels[1], len(mc.comments[1])), ({expected}, count))
        self.assertIn("<!-- aimba-issue-sync:pr=42:stage=linked_in_review:sha=0123456789ab -->", lc.render_status_comment(make_event()))
        for kw, expect_closed in (("Closes", [1]), ("Fixes", [1]), ("Resolves", [1]), ("Refs", [])):
            cc = FakeIssueClient()
            lc.LifecycleSyncEngine(cc).sync(lc.event_from_payload({"action": "closed", "pull_request": _pr(f"{kw} #1", "main", True)}, "released_to_main"))
            self.assertEqual(cc.closed_issue_calls, expect_closed)
        for action, merged, base, labels, expected in (("opened", False, "release/2026-12-09", [], "linked_in_review"), ("labeled", False, "release/2026-12-09", [{"name": "release-train"}], "in_release_train"), ("unlabeled", False, "release/2026-12-09", [{"name": "owner-blocked"}], "returned_blocked"), ("closed", False, "release/2026-12-09", [], "returned_blocked"), ("closed", True, "release/2026-12-09", [], "integrated_daily_branch"), ("closed", True, "main", [], "released_to_main")):
            self.assertEqual(lc.event_from_payload({"action": action, "pull_request": _pr("Closes #1", base, merged, labels)}).stage, expected)
        for st, merged, base in (("released_to_main", False, "main"), ("released_to_main", True, "release/2026-12-09"), ("integrated_daily_branch", False, "release/2026-12-09"), ("integrated_daily_branch", True, "main")):
            with self.assertRaises(lc.ValidationError):
                lc.event_from_payload({"action": "workflow_dispatch", "pull_request": _pr("Closes #1", base, merged)}, st)
        pc = FakeIssueClient()
        pc.pull_requests = [_pr("Closes #1", "release/2026-12-09", False, num=101, merge_sha=SHA), _pr("Closes #1", "release/2026-12-08", True, num=102, merge_sha=SHA), _pr("Closes #1", "release/2026-12-09", True, num=103, merge_sha="b" * 40), _pr("No link", "release/2026-12-09", True, [{"name": "no-issue-required"}], num=104, merge_sha=SHA), _pr("Closes #2", "release/2026-12-09", True, num=105, merge_sha=SHA)]
        self.assertEqual(run_main({"ref": "refs/heads/release/2026-12-09", "commits": [{"id": SHA}], "head_commit": {"id": SHA}, "after": SHA}, {"GITHUB_EVENT_NAME": "push", "GITHUB_TOKEN": "t", "GITHUB_REPOSITORY": REPO}, pc), 0)
        self.assertEqual((pc.comments[1], len(pc.comments[2]), pc.labels[2]), ([], 1, {lc.STAGE_LABELS["integrated_daily_branch"]}))

    def test_workflow_security_bootstrap_and_fork_rejection(self):
        import yaml
        wf_dir = Path(__file__).resolve().parents[2] / ".github/workflows"
        wf = (wf_dir / "pr-issue-lifecycle.yml").read_text()
        pr_gate = (wf_dir / "pr-gate.yml").read_text()
        for needle in ("permissions: {contents: read}", "validator=.trusted-base/scripts/ci/pr_issue_lifecycle.py", "refusing to execute untrusted PR code"):
            self.assertIn(needle, wf)
        self.assertNotIn("validator=scripts/ci/pr_issue_lifecycle.py", wf)
        self.assertNotIn("pull_request_target:", wf)
        self.assertIn("_trusted_base/scripts/ci/pr_issue_lifecycle.py", pr_gate)
        self.assertNotIn("validator=scripts/ci/pr_issue_lifecycle.py", pr_gate)
        pg_doc = yaml.safe_load(pr_gate)
        tr_steps = pg_doc["jobs"]["test-reachability"]["steps"]
        test_step = next(s for s in tr_steps if s.get("id") == "test_pr_issue_lifecycle")
        self.assertIn("test_pr_issue_lifecycle.py", str(test_step.get("run", "")))
        self.assertNotIn("GITHUB_TOKEN", test_step.get("env") or {})
        link_step = next(s for s in tr_steps if s.get("id") == "pr_issue_linkage")
        self.assertNotIn("test_pr_issue_lifecycle.py", str(link_step.get("run", "")))
        self.assertIn("GITHUB_TOKEN", link_step.get("env") or {})
        self.assertRegex(wf, r"(?m)^\s+stage:.*required:\s*true\b")
        doc = yaml.safe_load(wf)
        conc = doc.get("concurrency")
        self.assertIsInstance(conc, dict)
        self.assertIs(conc.get("cancel-in-progress"), False)
        self.assertIn("github.event.pull_request.number", str(conc.get("group", "")))
        self.assertIn("inputs.pr_number", str(conc.get("group", "")))
        test_job = doc["jobs"]["test-pr-issue-lifecycle"]
        self.assertEqual(test_job.get("permissions"), {})
        self.assertTrue(any("test_pr_issue_lifecycle.py" in str(s.get("run", "")) for s in test_job["steps"]))
        self.assertFalse(any("GITHUB_TOKEN" in (s.get("env") or {}) for s in test_job["steps"]))
        validate_job = doc["jobs"]["validate-pr-issue-link"]
        validate_if = str(validate_job.get("if", ""))
        self.assertIn("github.event_name == 'pull_request'", validate_if)
        self.assertNotIn("github.event_name == 'pull_request_target'", validate_if)
        self.assertEqual(validate_job.get("permissions"), {"contents": "read", "issues": "read"})
        validate_steps = validate_job["steps"]
        self.assertFalse(any("test_pr_issue_lifecycle.py" in str(s.get("run", "")) for s in validate_steps))
        checkout_steps = [s for s in validate_steps if str(s.get("uses", "")).startswith("actions/checkout@")]
        self.assertEqual(len(checkout_steps), 1)
        self.assertEqual((checkout_steps[0].get("with") or {}).get("ref"), "${{ github.event.pull_request.base.sha }}")
        trusted_step = next(
            (s for s in validate_steps if s.get("name") == "Validate PR-Issue linkage with trusted validator"),
            None,
        )
        self.assertIsNotNone(trusted_step)
        self.assertEqual(
            (trusted_step.get("env") or {}).get("GITHUB_TOKEN"),
            "${{ secrets.GITHUB_TOKEN }}",
        )
        pr_gate_doc = yaml.safe_load(pr_gate)
        reach_job = pr_gate_doc["jobs"]["test-reachability"]
        self.assertEqual((reach_job.get("permissions") or {}).get("issues"), "read")
        gate_step = next(
            (s for s in reach_job["steps"] if s.get("id") == "pr_issue_linkage" or s.get("name") == "Validate PR-Issue linkage"),
            None,
        )
        self.assertIsNotNone(gate_step)
        self.assertEqual(
            (gate_step.get("env") or {}).get("GITHUB_TOKEN"),
            "${{ secrets.GITHUB_TOKEN }}",
        )
        for repo in ("attacker/fork", None):
            with self.assertRaisesRegex(lc.ValidationError, "head repository must match"):
                lc.require_same_repo_head({"pull_request": {"head": {"repo": {"full_name": repo} if repo else None}}}, REPO)
        with mock.patch("scripts.ci.pr_issue_lifecycle.GitHubIssueClient") as api:
            self.assertEqual(run_main({"pull_request": {"head": {"repo": {"full_name": "attacker/fork"}}}}, {"GITHUB_EVENT_NAME": "pull_request_target", "GITHUB_REPOSITORY": REPO}), 1)
            self.assertEqual(run_main({}, {"GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_TOKEN": "t", "GITHUB_REPOSITORY": REPO}, argv=("--pr-number", "42", "--stage", "   ")), 1)
            api.assert_not_called()

    def test_interleaved_lifecycle_transitions_preserve_single_stage_label(self):
        class InterleavingClient(FakeIssueClient):
            def __init__(self, on_comment):
                super().__init__()
                self._on_comment = on_comment
                self._fired = False
            def add_comment(self, n, body):
                super().add_comment(n, body)
                if not self._fired:
                    self._fired = True
                    self._on_comment(self)

        # Interleaving peer stages: linked_in_review vs in_release_train must not leave 2 labels.
        c1 = InterleavingClient(lambda cli: lc.LifecycleSyncEngine(cli).sync(make_event("in_release_train")))
        lc.LifecycleSyncEngine(c1).sync(make_event("linked_in_review"))
        self.assertEqual(len(c1.labels[1] & lc.STATUS_LABELS), 1)

        # Interleaving with terminal stage: released_to_main must win and leave only issue-sync:released.
        c2 = InterleavingClient(lambda cli: lc.LifecycleSyncEngine(cli).sync(make_event("released_to_main")))
        lc.LifecycleSyncEngine(c2).sync(make_event("linked_in_review"))
        self.assertEqual(c2.labels[1] & lc.STATUS_LABELS, {lc.STAGE_LABELS["released_to_main"]})

if __name__ == "__main__":
    unittest.main()
