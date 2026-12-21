# Supersedes reconciliation: #4023 (b3b798357d858baa1d05f9961b33a19e7ad7c5ab) and #4187 (265266496c461481f61311c3674238dc8a89ff3c)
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
        self.compare_response = None
        self.compare_calls = []
        self.pulls_by_sha = None
        self.commits_between_response = None
        self.commits_between_calls = []
        self.label_ops = []
    def get_issue(self, n):
        return self.issues.get(n)
    def list_labels(self, n):
        return sorted(self.labels[n])
    def list_comments(self, n):
        return list(self.comments[n])
    def add_comment(self, n, body):
        self.comments[n].append(body)
    def add_label(self, n, label):
        self.label_ops.append(("add", n, label))
        self.labels[n].add(label)
    def remove_label(self, n, label):
        self.label_ops.append(("remove", n, label))
        self.labels[n].discard(label)
    def pulls_for_commit(self, sha):
        if self.pulls_by_sha is not None:
            return list(self.pulls_by_sha.get(sha, []))
        return list(self.pull_requests)
    def compare_commits(self, base, head):
        self.compare_calls.append((base, head))
        if self.compare_response is None:
            return {"status": "ahead", "total_commits": 0, "commits": []}
        return dict(self.compare_response)
    def list_commits_between(self, base, head, max_pages=lc.COMMITS_FALLBACK_MAX_PAGES, expected_count=None):
        self.commits_between_calls.append((base, head, max_pages))
        if self.commits_between_response is None:
            raise lc.ValidationError(f"fallback could not reach {base} from {head}")
        if isinstance(self.commits_between_response, Exception):
            raise self.commits_between_response
        return list(self.commits_between_response)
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
        for conflict_body, conflict_labels in (("Refs #42", ["no-issue-required"]), ("Closes #12, #13", ["NO-ISSUE-REQUIRED"])):
            with self.assertRaisesRegex(lc.ValidationError, "Conflicting PR-Issue metadata"):
                lc.validate_pr_issue_links(conflict_body, conflict_labels)
            with self.assertRaisesRegex(lc.ValidationError, "Conflicting PR-Issue metadata"):
                lc.event_from_payload({"action": "opened", "pull_request": _pr(conflict_body, labels=[{"name": l} for l in conflict_labels])})
            self.assertEqual(run_main({"action": "opened", "pull_request": _pr(conflict_body, labels=[{"name": l} for l in conflict_labels])}, {"GITHUB_TOKEN": "", "GH_TOKEN": "", "GITHUB_REPOSITORY": ""}, argv=("--validate-only", "--repo", REPO)), 1)
        conflict_pc = FakeIssueClient()
        conflict_pc.pull_requests = [_pr("Closes #9", "release/2026-12-09", True, [{"name": "no-issue-required"}], num=199, merge_sha=SHA)]
        self.assertEqual(run_main({"ref": "refs/heads/release/2026-12-09", "commits": [{"id": SHA}], "head_commit": {"id": SHA}, "after": SHA}, {"GITHUB_EVENT_NAME": "push", "GITHUB_TOKEN": "t", "GITHUB_REPOSITORY": REPO}, conflict_pc), 1)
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
        import re
        wf_dir = Path(__file__).resolve().parents[2] / ".github/workflows"
        wf = (wf_dir / "pr-issue-lifecycle.yml").read_text()
        pr_gate = (wf_dir / "pr-gate.yml").read_text()
        for needle in (
            "permissions: {contents: read}",
            "pull_request:",
            "github.event.pull_request.head.repo.full_name == github.repository",
            "github.event.pull_request.base.sha",
        ):
            self.assertIn(needle, wf)
        self.assertNotIn("pull_request_target:", wf)
        self.assertNotIn("if: github.event_name == 'pull_request'", wf)
        self.assertIn("_trusted_base/scripts/ci/pr_issue_lifecycle.py", pr_gate)
        self.assertRegex(wf, r"(?m)^\s+stage:.*required:\s*true\b")
        # Stdlib-only verification of concurrency, pr-gate fail-closed validator, token isolation, and checkout persist-credentials: false.
        conc_match = re.search(r"(?ms)^concurrency:\n((?:[ \t]+.*\n)+)", wf)
        self.assertIsNotNone(conc_match)
        conc_block = conc_match.group(1)
        self.assertRegex(conc_block, r"(?m)^\s+cancel-in-progress:\s*false\s*$")
        self.assertIn("github.event.pull_request.number", conc_block)
        self.assertIn("inputs.pr_number", conc_block)
        val_step_match = re.search(
            r"(?ms)^[ \t]+- name: Validate PR-Issue linkage\n(.*?)(?=^[ \t]+- name:|\Z)",
            pr_gate,
        )
        self.assertIsNotNone(val_step_match)
        val_step_block = val_step_match.group(1)
        self.assertRegex(val_step_block, r"GITHUB_TOKEN:\s*\$\{\{\s*secrets\.GITHUB_TOKEN\s*\}\}")
        # Fail-closed: when GITHUB_TOKEN is present in pull_request context, never fall back to untrusted PR head code.
        self.assertRegex(val_step_block, r'if \[ ! -f "\$validator" \]; then[\s\S]*?exit 1[\s\S]*?fi')
        self.assertNotIn("validator=scripts/ci/pr_issue_lifecycle.py", val_step_block)
        self.assertNotIn("falling back", val_step_block)
        self.assertNotIn("first-merge bootstrap", val_step_block)
        self.assertNotIn("test_pr_issue_lifecycle.py", val_step_block)
        unit_step_match = re.search(
            r"(?ms)^[ \t]+- name: Run PR-Issue linkage and remediation unit tests\n(.*?)(?=^[ \t]+- name:|\Z)",
            pr_gate,
        )
        self.assertIsNotNone(unit_step_match)
        unit_step_block = unit_step_match.group(1)
        self.assertIn("python3 -m unittest scripts/ci/test_pr_issue_lifecycle.py", unit_step_block)
        self.assertNotIn("GITHUB_TOKEN", unit_step_block)
        step_blocks = re.findall(
            r"(?ms)^([ \t]+- (?:name|uses):.*?)(?=^[ \t]+- (?:name|uses):|\n  [a-zA-Z0-9_-]+:|\Z)",
            wf,
        )
        checkout_blocks = [blk for blk in step_blocks if re.search(r"uses:\s*actions/checkout@", blk)]
        self.assertEqual(len(checkout_blocks), 1)
        for blk in checkout_blocks:
            self.assertRegex(blk, r"persist-credentials:\s*false\b")
        for repo in ("attacker/fork", None):
            with self.assertRaisesRegex(lc.ValidationError, "head repository must match"):
                lc.require_same_repo_head({"pull_request": {"head": {"repo": {"full_name": repo} if repo else None}}}, REPO)
        with mock.patch("scripts.ci.pr_issue_lifecycle.GitHubIssueClient") as api:
            for ev_name in ("pull_request", "pull_request_target"):
                self.assertEqual(run_main({"pull_request": {"head": {"repo": {"full_name": "attacker/fork"}}}}, {"GITHUB_EVENT_NAME": ev_name, "GITHUB_REPOSITORY": REPO}), 1)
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

    def test_backticked_issue_numbers_in_markdown_table_and_fenced_exclusion(self):
        pr3945_table = (
            "| PR | Umbrella Issue | Reviewed `head_sha` |\n"
            "| :--- | :--- | :--- |\n"
            "| `#3909` | Closes `#3908` | `d6d5199fe4d8d337dc92726c4bbc02aebc74dcbb` |\n"
            "| `#3899` | Closes `#3898` | `cceea842f38291b8ec89c40ed1fad1da2c6bd633` |\n"
            "| `#3887` | Closes `#3886` | `4623b0f059bd68093eda6c77cd2b263ed1afa0eb` |\n"
            "| `#3905` | Closes `#3904` | `51bcaf6cb0a8187cd364cdb73e0d1e32a18e8e27` |\n"
            "```md\nCloses `#999`\n```\n"
            "<!-- Closes `#888` -->\n"
            "`Closes #777`\n"
        )
        self.assertEqual(lc.parse_issue_references(pr3945_table), (3908, 3898, 3886, 3904))
        self.assertEqual(
            lc.parse_issue_reference_details("Refs `#12`, `#13`; Fixes `#14`"),
            ((12, False), (13, False), (14, True)),
        )

    def test_html_comment_and_inline_backtick_cross_boundary_lexical_precedence(self):
        # Stray backticks inside HTML comments must not swallow real refs outside comments.
        body_stray_ticks = (
            "<!-- note with ` stray backtick -->\n"
            "Closes #123\n"
            "<!-- another ` backtick and Closes #999 -->\n"
            "Refs `#456`\n"
        )
        self.assertEqual(lc.parse_issue_references(body_stray_ticks), (123, 456))

        # HTML comment delimiters inside inline code spans must not swallow real refs.
        body_comment_in_code = "`<!--` Closes #201 `-->` and `` `<!--` `` Fixes `#202` `` --> ``"
        self.assertEqual(lc.parse_issue_references(body_comment_in_code), (201, 202))

        # Multiline HTML comments containing backticks and issue refs must be stripped completely.
        body_multiline = (
            "<!--\n"
            "line with `unmatched backtick\n"
            "Closes #888\n"
            "Refs `#889`\n"
            "-->\n"
            "Resolves `#303`\n"
        )
        self.assertEqual(lc.parse_issue_references(body_multiline), (303,))

        # Unclosed HTML comment fails closed to EOF (no injected ref leakage).
        body_unclosed = "Closes #401\n<!-- unclosed `comment` Closes #999\nFixes `#998`"
        self.assertEqual(lc.parse_issue_references(body_unclosed), (401,))

        # Commented-out backticked ref remains suppressed while outer refs survive.
        body_commented_backtick = "<!-- Closes `#701` -->\nCloses `#702`\n<!-- `Closes #703` -->"
        self.assertEqual(lc.parse_issue_references(body_commented_backtick), (702,))

    def test_push_batch_continues_valid_prs_and_fails_closed_on_invalid_pr(self):
        pc = FakeIssueClient()
        pc.pull_requests = [
            _pr("No issue reference here", "release/2026-12-12", True, num=201, merge_sha=SHA),
            _pr("Closes #2", "release/2026-12-12", True, num=202, merge_sha=SHA),
        ]
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            rc = run_main({"ref": "refs/heads/release/2026-12-12", "commits": [{"id": SHA}], "head_commit": {"id": SHA}, "after": SHA}, {"GITHUB_EVENT_NAME": "push", "GITHUB_TOKEN": "t", "GITHUB_REPOSITORY": REPO}, pc)
        self.assertEqual(rc, 1)
        self.assertEqual((len(pc.comments[2]), pc.labels[2]), (1, {lc.STAGE_LABELS["integrated_daily_branch"]}))
        self.assertIn("PR #201:", stderr.getvalue())

    def test_push_batch_continues_valid_prs_after_github_api_error(self):
        class FlakyIssueClient(FakeIssueClient):
            def get_issue(self, number):
                if number == 1:
                    raise lc.GitHubAPIError("transient 502 on issue #1")
                return super().get_issue(number)

        pc = FlakyIssueClient()
        pc.pull_requests = [
            _pr("Closes #1", "release/2026-12-12", True, num=201, merge_sha=SHA),
            _pr("Closes #2", "release/2026-12-12", True, num=202, merge_sha=SHA),
        ]
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            rc = run_main({"ref": "refs/heads/release/2026-12-12", "commits": [{"id": SHA}], "head_commit": {"id": SHA}, "after": SHA}, {"GITHUB_EVENT_NAME": "push", "GITHUB_TOKEN": "t", "GITHUB_REPOSITORY": REPO}, pc)
        self.assertEqual(rc, 1)
        self.assertEqual((len(pc.comments[2]), pc.labels[2]), (1, {lc.STAGE_LABELS["integrated_daily_branch"]}))
        self.assertIn("PR #201:", stderr.getvalue())
        self.assertIn("transient 502 on issue #1", stderr.getvalue())
    def test_add_before_remove_label_transition_and_no_silent_swallow(self):
        c = FakeIssueClient()
        c.labels[1].add("issue-sync:in-review")
        lc.LifecycleSyncEngine(c).sync(make_event("integrated_daily_branch"))
        self.assertEqual(c.labels[1], {"issue-sync:integrated"})
        self.assertEqual(
            c.label_ops,
            [("add", 1, "issue-sync:integrated"), ("remove", 1, "issue-sync:in-review")],
        )

        class FailingAddClient(FakeIssueClient):
            def add_label(self, n, label):
                raise lc.GitHubAPIError("simulated 500 on add_label")

        fc = FailingAddClient()
        fc.labels[1].add("issue-sync:in-review")
        with self.assertRaisesRegex(lc.GitHubAPIError, "simulated 500"):
            lc.LifecycleSyncEngine(fc).sync(make_event("integrated_daily_branch"))
        self.assertEqual(fc.labels[1], {"issue-sync:in-review"})

        class FailingCommentClient(FakeIssueClient):
            def __init__(self):
                super().__init__()
                self.fail_comment = True
            def add_comment(self, n, body):
                if self.fail_comment:
                    raise lc.GitHubAPIError("simulated 502 on add_comment")
                super().add_comment(n, body)

        fcc = FailingCommentClient()
        fcc.labels[1].add("issue-sync:in-review")
        with self.assertRaisesRegex(lc.GitHubAPIError, "simulated 502"):
            lc.LifecycleSyncEngine(fcc).sync(make_event("integrated_daily_branch"))
        self.assertIn("issue-sync:in-review", fcc.labels[1])
        self.assertIn("issue-sync:integrated", fcc.labels[1])
        self.assertEqual(len(fcc.comments[1]), 0)

        # Recovery retry must converge idempotently to a single label with no duplicate comments.
        fcc.fail_comment = False
        lc.LifecycleSyncEngine(fcc).sync(make_event("integrated_daily_branch"))
        self.assertEqual(fcc.labels[1], {"issue-sync:integrated"})
        self.assertEqual(len(fcc.comments[1]), 1)
        lc.LifecycleSyncEngine(fcc).sync(make_event("integrated_daily_branch"))
        self.assertEqual(fcc.labels[1], {"issue-sync:integrated"})
        self.assertEqual(len(fcc.comments[1]), 1)

        # Concurrent promotion during add_label must roll back target label and skip stale comment.
        class SupersedingOnAddLabelClient(FakeIssueClient):
            def add_label(self, n, label):
                super().add_label(n, label)
                self.labels[n].add("issue-sync:released")
        sc = SupersedingOnAddLabelClient()
        lc.LifecycleSyncEngine(sc).sync(make_event("linked_in_review"))
        self.assertEqual(sc.labels[1], {"issue-sync:released"})
        self.assertEqual(sc.comments[1], [])

    def test_sync_push_compare_api_over_20_commits_and_boundaries(self):
        before_sha = "1" * 40
        shas = [f"{i:040x}" for i in range(1, 26)]
        after_sha = shas[-1]
        pc = FakeIssueClient()
        pc.compare_response = {
            "status": "ahead",
            "total_commits": 25,
            "commits": [{"sha": s} for s in shas],
        }
        pc.pulls_by_sha = {shas[23]: [_pr("Closes #2", "release/2026-12-12", True, num=205, merge_sha=shas[23])]}
        payload = {
            "ref": "refs/heads/release/2026-12-12",
            "before": before_sha,
            "after": after_sha,
            "forced": False,
            "commits": [{"id": s} for s in shas[:20]],
            "head_commit": {"id": after_sha},
        }
        rc = run_main(payload, {"GITHUB_EVENT_NAME": "push", "GITHUB_TOKEN": "t", "GITHUB_REPOSITORY": REPO}, pc)
        self.assertEqual(rc, 0)
        self.assertEqual(pc.compare_calls, [(before_sha, after_sha)])
        self.assertEqual(pc.labels[2], {lc.STAGE_LABELS["integrated_daily_branch"]})
        self.assertEqual(len(pc.comments[2]), 1)

        # Truncated compare response must fail closed.
        pc_trunc = FakeIssueClient()
        pc_trunc.compare_response = {"status": "ahead", "total_commits": 300, "commits": [{"sha": s} for s in shas]}
        self.assertEqual(run_main(payload, {"GITHUB_EVENT_NAME": "push", "GITHUB_TOKEN": "t", "GITHUB_REPOSITORY": REPO}, pc_trunc), 1)

        # Force-push must fail closed.
        forced_payload = dict(payload, forced=True)
        self.assertEqual(run_main(forced_payload, {"GITHUB_EVENT_NAME": "push", "GITHUB_TOKEN": "t", "GITHUB_REPOSITORY": REPO}, pc), 1)

        # Diverged compare status must fail closed.
        pc_div = FakeIssueClient()
        pc_div.compare_response = {"status": "diverged", "total_commits": 1, "commits": [{"sha": after_sha}]}
        self.assertEqual(run_main(payload, {"GITHUB_EVENT_NAME": "push", "GITHUB_TOKEN": "t", "GITHUB_REPOSITORY": REPO}, pc_div), 1)

        # Deleted branch (after == ZERO_SHA) must fail closed.
        del_payload = dict(payload, after=lc.ZERO_SHA)
        self.assertEqual(run_main(del_payload, {"GITHUB_EVENT_NAME": "push", "GITHUB_TOKEN": "t", "GITHUB_REPOSITORY": REPO}, pc), 1)

        # Initial branch push hitting 20-commit webhook cap without base SHA must fail closed.
        init_cap_payload = dict(payload, before=lc.ZERO_SHA)
        self.assertEqual(run_main(init_cap_payload, {"GITHUB_EVENT_NAME": "push", "GITHUB_TOKEN": "t", "GITHUB_REPOSITORY": REPO}, pc), 1)

    def test_github_client_compare_commits_paginates(self):
        page1 = json.dumps({"status": "ahead", "total_commits": 105, "commits": [{"sha": f"{i:040x}"} for i in range(100)]}).encode()
        page2 = json.dumps({"status": "ahead", "total_commits": 105, "commits": [{"sha": f"{i:040x}"} for i in range(100, 105)]}).encode()
        r1, r2 = mock.MagicMock(), mock.MagicMock()
        r1.__enter__.return_value.read.return_value = page1
        r2.__enter__.return_value.read.return_value = page2
        with mock.patch("scripts.ci.pr_issue_lifecycle.urlreq.urlopen", side_effect=[r1, r2]) as u:
            res = lc.GitHubIssueClient(REPO, token="tok").compare_commits("1" * 40, "2" * 40)
            self.assertEqual(u.call_count, 2)
            self.assertEqual(res["total_commits"], 105)
            self.assertEqual(len(res["commits"]), 105)

    def test_github_client_pulls_for_commit_paginates(self):
        page1 = json.dumps([{"number": i} for i in range(1, 101)]).encode()
        page2 = json.dumps([{"number": 101}, {"number": 102}]).encode()
        r1, r2 = mock.MagicMock(), mock.MagicMock()
        r1.__enter__.return_value.read.return_value = page1
        r2.__enter__.return_value.read.return_value = page2
        with mock.patch("scripts.ci.pr_issue_lifecycle.urlreq.urlopen", side_effect=[r1, r2]) as u:
            pulls = lc.GitHubIssueClient(REPO, token="tok").pulls_for_commit(SHA)
            self.assertEqual(u.call_count, 2)
            self.assertEqual(len(pulls), 102)
            self.assertEqual(pulls[-1]["number"], 102)
            self.assertIn("page=2", u.call_args_list[1].args[0].full_url)

    def test_compare_api_250_truncation_commits_fallback_and_budget_fail_closed(self):
        before_sha = "1" * 40
        shas = [f"{i:040x}" for i in range(1, 261)]
        after_sha = shas[-1]

        # 1) End-to-end _sync_push fallback when Compare API truncates at 250 commits.
        pc = FakeIssueClient()
        pc.compare_response = {
            "status": "ahead",
            "total_commits": 260,
            "commits": [{"sha": s} for s in shas[:250]],
        }
        pc.commits_between_response = list(reversed(shas))
        pc.pulls_by_sha = {shas[255]: [_pr("Closes #2", "release/2026-12-12", True, num=260, merge_sha=shas[255])]}
        payload = {
            "ref": "refs/heads/release/2026-12-12",
            "before": before_sha,
            "after": after_sha,
            "forced": False,
            "commits": [{"id": s} for s in shas[:20]],
            "head_commit": {"id": after_sha},
        }
        rc = run_main(payload, {"GITHUB_EVENT_NAME": "push", "GITHUB_TOKEN": "t", "GITHUB_REPOSITORY": REPO}, pc)
        self.assertEqual(rc, 0)
        self.assertEqual(pc.commits_between_calls, [(before_sha, after_sha, lc.COMMITS_FALLBACK_MAX_PAGES)])
        self.assertEqual(pc.labels[2], {lc.STAGE_LABELS["integrated_daily_branch"]})
        self.assertEqual(len(pc.comments[2]), 1)

        # 2) Direct GitHubIssueClient.list_commits_between paginated walk succeeds on page 3.
        rev = list(reversed(shas))
        rev_nodes = [
            {"sha": rev[i], "parents": [{"sha": rev[i + 1] if i + 1 < len(rev) else before_sha}]}
            for i in range(len(rev))
        ]
        p1 = json.dumps(rev_nodes[:100]).encode()
        p2 = json.dumps(rev_nodes[100:200]).encode()
        p3 = json.dumps(rev_nodes[200:] + [{"sha": before_sha, "parents": [{"sha": "9" * 40}]}, {"sha": "9" * 40, "parents": []}]).encode()
        resps = []
        for raw in (p1, p2, p3):
            m = mock.MagicMock()
            m.__enter__.return_value.read.return_value = raw
            resps.append(m)
        with mock.patch("scripts.ci.pr_issue_lifecycle.urlreq.urlopen", side_effect=resps) as u:
            walked = lc.GitHubIssueClient(REPO, token="tok").list_commits_between(before_sha, after_sha, max_pages=5)
            self.assertEqual(u.call_count, 3)
            self.assertEqual(walked, rev)

        # 3) Over-budget fallback (base not reached within max_pages) must fail closed with ValidationError.
        over_shas = [after_sha] + [f"{i:040x}" for i in range(1000, 1199)]
        over_nodes = [{"sha": over_shas[i], "parents": [{"sha": over_shas[i + 1] if i + 1 < len(over_shas) else "8" * 40}]} for i in range(len(over_shas))]
        m_over1, m_over2 = mock.MagicMock(), mock.MagicMock()
        m_over1.__enter__.return_value.read.return_value = json.dumps(over_nodes[:100]).encode()
        m_over2.__enter__.return_value.read.return_value = json.dumps(over_nodes[100:]).encode()
        with mock.patch("scripts.ci.pr_issue_lifecycle.urlreq.urlopen", side_effect=[m_over1, m_over2]):
            with self.assertRaisesRegex(lc.ValidationError, "could not close frontier"):
                lc.GitHubIssueClient(REPO, token="tok").list_commits_between(before_sha, after_sha, max_pages=2)

    def test_list_commits_between_nonlinear_merge_timestamp_inversion_and_incomplete_fail_closed(self):
        base_a = "a" * 40
        base_b = "b" * 40
        m1 = "1" * 40
        m2 = "2" * 40

        # Timestamp-inverted order: [M2 (parents=[B, M1]), B (base), M1 (parents=[B])] must NOT drop M1.
        inverted_page = json.dumps([
            {"sha": m2, "parents": [{"sha": base_b}, {"sha": m1}]},
            {"sha": base_b, "parents": [{"sha": base_a}]},
            {"sha": m1, "parents": [{"sha": base_b}]},
        ]).encode()
        r_inv = mock.MagicMock()
        r_inv.__enter__.return_value.read.return_value = inverted_page
        with mock.patch("scripts.ci.pr_issue_lifecycle.urlreq.urlopen", return_value=r_inv):
            walked = lc.GitHubIssueClient(REPO, token="tok").list_commits_between(base_b, m2, max_pages=5)
            self.assertEqual(walked, [m2, m1])

        # Unclosed frontier (M1 missing after B is seen) must fail closed.
        unclosed_page = json.dumps([
            {"sha": m2, "parents": [{"sha": base_b}, {"sha": m1}]},
            {"sha": base_b, "parents": [{"sha": base_a}]},
        ]).encode()
        r_unclosed = mock.MagicMock()
        r_unclosed.__enter__.return_value.read.return_value = unclosed_page
        with mock.patch("scripts.ci.pr_issue_lifecycle.urlreq.urlopen", return_value=r_unclosed):
            with self.assertRaisesRegex(lc.ValidationError, "could not close frontier"):
                lc.GitHubIssueClient(REPO, token="tok").list_commits_between(base_b, m2, max_pages=5)

        # _sync_push must fail closed if fallback returns fewer commits than total_commits.
        pc_short = FakeIssueClient()
        pc_short.compare_response = {"status": "ahead", "total_commits": 260, "commits": [{"sha": m2}]}
        pc_short.commits_between_response = [m2, m1]
        payload = {
            "ref": "refs/heads/release/2026-12-12",
            "before": base_b,
            "after": m2,
            "forced": False,
            "commits": [{"id": m2}],
            "head_commit": {"id": m2},
        }
        rc = run_main(payload, {"GITHUB_EVENT_NAME": "push", "GITHUB_TOKEN": "t", "GITHUB_REPOSITORY": REPO}, pc_short)
        self.assertEqual(rc, 1)

        # _sync_push must also fail closed if fallback returns MORE commits than total_commits.
        pc_excess = FakeIssueClient()
        pc_excess.compare_response = {"status": "ahead", "total_commits": 2, "commits": [{"sha": m2}]}
        pc_excess.commits_between_response = [m2, m1, base_a]
        rc_excess = run_main(payload, {"GITHUB_EVENT_NAME": "push", "GITHUB_TOKEN": "t", "GITHUB_REPOSITORY": REPO}, pc_excess)
        self.assertEqual(rc_excess, 1)

    def test_list_commits_between_multihop_out_of_order_dag_and_malformed_sha_fail_closed(self):
        # DAG: B -> X -> A -> A0, S -> A, M -> [B, S]
        # Arriving in order [M, S, B, A, X, A0] must return exact [M, S] without leaking A or A0.
        a0 = "0" * 40
        a = "a" * 40
        x = "e" * 40
        b = "b" * 40
        s = "5" * 40
        m = "f" * 40
        page_data = json.dumps([
            {"sha": m, "parents": [{"sha": b}, {"sha": s}]},
            {"sha": s, "parents": [{"sha": a}]},
            {"sha": b, "parents": [{"sha": x}]},
            {"sha": a, "parents": [{"sha": a0}]},
            {"sha": x, "parents": [{"sha": a}]},
            {"sha": a0, "parents": []},
        ]).encode()
        resp = mock.MagicMock()
        resp.__enter__.return_value.read.return_value = page_data
        with mock.patch("scripts.ci.pr_issue_lifecycle.urlreq.urlopen", return_value=resp):
            walked = lc.GitHubIssueClient(REPO, token="tok").list_commits_between(b, m, max_pages=5)
            self.assertEqual(walked, [m, s])

        # Malformed non-40-hex SHA must raise GitHubAPIError fail-closed (not silently skipped).
        bad_page = json.dumps([{"sha": "not-a-valid-sha", "parents": []}]).encode()
        bad_resp = mock.MagicMock()
        bad_resp.__enter__.return_value.read.return_value = bad_page
        with mock.patch("scripts.ci.pr_issue_lifecycle.urlreq.urlopen", return_value=bad_resp):
            with self.assertRaisesRegex(lc.GitHubAPIError, "malformed commit sha"):
                lc.GitHubIssueClient(REPO, token="tok").list_commits_between(b, m, max_pages=5)

    def test_sync_push_fails_closed_when_compare_over_returns_commits(self):
        base_sha = "0" * 39 + "1"
        c1 = "1" * 40
        c2 = "2" * 40
        c3 = "3" * 40
        payload = {
            "ref": "refs/heads/release/2026-12-12",
            "before": base_sha,
            "after": c3,
            "forced": False,
            "commits": [{"id": c3}],
            "head_commit": {"id": c3},
        }
        pc = FakeIssueClient()
        pc.compare_response = {
            "status": "ahead",
            "total_commits": 2,
            "commits": [{"sha": c1}, {"sha": c2}, {"sha": c3}],
        }
        with mock.patch.object(pc, "pulls_for_commit", wraps=pc.pulls_for_commit) as spy_pulls:
            with self.assertRaisesRegex(lc.ValidationError, "exceeding total_commits=2"):
                lc._sync_push(pc, payload, "release/2026-12-12", "test")
            rc = run_main(
                payload,
                {"GITHUB_EVENT_NAME": "push", "GITHUB_TOKEN": "t", "GITHUB_REPOSITORY": REPO},
                pc,
            )
            self.assertEqual(rc, 1)
            spy_pulls.assert_not_called()

    def test_in_train_supersedes_linked_in_review(self) -> None:
        self.assertTrue(
            lc.LifecycleSyncEngine._is_superseded({"issue-sync:in-train"}, "linked_in_review")
        )
        self.assertFalse(
            lc.LifecycleSyncEngine._is_superseded({"issue-sync:in-train"}, "integrated_daily_branch")
        )
        self.assertFalse(
            lc.LifecycleSyncEngine._is_superseded({"issue-sync:in-train"}, "released_to_main")
        )

    def test_fast_track_train_verify_concurrency_cancel_in_progress(self) -> None:
        import re

        wf_dir = Path(__file__).resolve().parents[2] / ".github/workflows"
        ft_text = (wf_dir / "fast-track-train-verify.yml").read_text(encoding="utf-8")
        self.assertNotIn("pull_request_target", ft_text)
        ft_on_match = re.search(r"(?m)^on:\n((?:[ \t]+.*\n)+)", ft_text)
        self.assertIsNotNone(ft_on_match)
        self.assertRegex(ft_on_match.group(1), r"(?m)^\s+pull_request:\s*$")
        ft_conc_match = re.search(r"(?m)^concurrency:\n((?:[ \t]+.*\n)+)", ft_text)
        self.assertIsNotNone(ft_conc_match)
        ft_conc_block = ft_conc_match.group(1)
        self.assertRegex(ft_conc_block, r"(?m)^\s+cancel-in-progress:\s*true\s*$")
        ft_group_match = re.search(r"(?m)^\s+group:\s*(.+)$", ft_conc_block)
        self.assertIsNotNone(ft_group_match)
        ft_group = ft_group_match.group(1)
        self.assertIn("github.workflow", ft_group)
        self.assertIn("github.event.pull_request.number", ft_group)

        # Lock down current release/2026-12-14 contract for pr-issue-lifecycle.yml
        # (historical commit 27cfd2cf2da0's cancel-in-progress: true change was already reverted).
        lc_text = (wf_dir / "pr-issue-lifecycle.yml").read_text(encoding="utf-8")
        self.assertNotIn("pull_request_target", lc_text)
        lc_on_match = re.search(r"(?m)^on:\n((?:[ \t]+.*\n)+)", lc_text)
        self.assertIsNotNone(lc_on_match)
        self.assertRegex(lc_on_match.group(1), r"(?m)^\s+pull_request:")
        lc_conc_match = re.search(r"(?m)^concurrency:\n((?:[ \t]+.*\n)+)", lc_text)
        self.assertIsNotNone(lc_conc_match)
        lc_conc_block = lc_conc_match.group(1)
        self.assertRegex(lc_conc_block, r"(?m)^\s+cancel-in-progress:\s*false\s*$")

    def test_pr_gate_and_lifecycle_privilege_and_concurrency_isolation(self) -> None:
        import yaml

        wf_dir = Path(__file__).resolve().parents[2] / ".github/workflows"
        lifecycle_doc = yaml.safe_load((wf_dir / "pr-issue-lifecycle.yml").read_text(encoding="utf-8"))
        self.assertEqual(set(lifecycle_doc["jobs"].keys()), {"sync-issue-lifecycle"})
        pr_cfg = lifecycle_doc[True]["pull_request"] if True in lifecycle_doc else lifecycle_doc["on"]["pull_request"]
        self.assertEqual(
            set(pr_cfg["types"]),
            {"opened", "edited", "synchronize", "reopened", "labeled", "unlabeled", "closed"},
        )
        self.assertFalse(lifecycle_doc["concurrency"]["cancel-in-progress"])
        sync_job = lifecycle_doc["jobs"]["sync-issue-lifecycle"]
        self.assertEqual(sync_job["permissions"], {"contents": "read", "issues": "write", "pull-requests": "read"})

        pr_gate_doc = yaml.safe_load((wf_dir / "pr-gate.yml").read_text(encoding="utf-8"))
        self.assertEqual(
            set(pr_gate_doc["jobs"].keys()),
            {"fast-pass-gate", "gov-doc-001", "bmcp-conformance", "test-reachability"},
        )
        tr_job = pr_gate_doc["jobs"]["test-reachability"]
        self.assertEqual(tr_job["permissions"]["issues"], "read")
        steps = tr_job["steps"]
        self.assertIsNone(next((s for s in steps if s.get("id") == "sync_issue_lifecycle"), None))
        lifecycle_test_steps = [s for s in steps if "test_pr_issue_lifecycle.py" in str(s.get("run", ""))]
        self.assertEqual([s.get("id") for s in lifecycle_test_steps], ["pr_issue_linkage_unit_tests"])
        agg_step = next(s for s in steps if str(s.get("name", "")).startswith("Aggregate Test reachability"))
        self.assertIn("aggregator=_trusted_base/scripts/ci/aggregate_test_reachability_verdict.sh", agg_step["run"])
        self.assertIn("aggregator=scripts/ci/aggregate_test_reachability_verdict.sh", agg_step["run"])
        self.assertIn('if [ ! -f "$aggregator" ]; then', agg_step["run"])
        self.assertIn('bash "$aggregator"', agg_step["run"])
        self.assertEqual(agg_step["env"]["OUT_PR_ISSUE_LINKAGE_UNIT_TESTS"], "${{ steps.pr_issue_linkage_unit_tests.outcome }}")
        verdict_script = (Path(__file__).resolve().parents[2] / "scripts/ci/aggregate_test_reachability_verdict.sh").read_text(encoding="utf-8")
        self.assertIn("PR-Issue linkage unit tests=${OUT_PR_ISSUE_LINKAGE_UNIT_TESTS:-}", verdict_script)
        self.assertNotIn("sync_issue_lifecycle", verdict_script)

    def test_pr_gate_concurrency_preserves_inflight_checks_on_metadata_events(self) -> None:
        import yaml

        wf_dir = Path(__file__).resolve().parents[2] / ".github/workflows"
        pr_gate_doc = yaml.safe_load((wf_dir / "pr-gate.yml").read_text(encoding="utf-8"))
        on_cfg = pr_gate_doc[True] if True in pr_gate_doc else pr_gate_doc["on"]
        pr_types = set(on_cfg["pull_request"]["types"])
        for required_type in ("opened", "synchronize", "reopened", "edited", "labeled", "unlabeled", "ready_for_review"):
            self.assertIn(required_type, pr_types)
        conc = pr_gate_doc["concurrency"]
        self.assertEqual(conc["group"], "pr-gate-${{ github.event.pull_request.number || github.ref }}")
        self.assertEqual(
            conc["cancel-in-progress"],
            "${{ github.event_name == 'pull_request' && github.event.action == 'synchronize' }}",
        )
        # Verify the expression semantics across PR actions and non-PR events.
        def eval_cancel(event_name: str, action: str | None) -> bool:
            return event_name == "pull_request" and action == "synchronize"

        self.assertTrue(eval_cancel("pull_request", "synchronize"))
        for non_cancelling in ("opened", "reopened", "edited", "labeled", "unlabeled", "ready_for_review"):
            self.assertFalse(eval_cancel("pull_request", non_cancelling))
        for other_event in ("merge_group", "push", "workflow_dispatch"):
            self.assertFalse(eval_cancel(other_event, None))

    def test_cached_sess_verifier_distinguishes_none_from_empty_sha(self) -> None:
        from types import SimpleNamespace
        import scripts.ci.remediation_net_diff as rnd
        import scripts.ci.same_issue_remediation_gate as gate
        import scripts.ci.unverified_index as uidx

        def _capture_verifier(raw_fn):
            captured = {}

            def _fake_eval(**kwargs):
                captured["fn"] = kwargs["session_verifier"]
                return SimpleNamespace(
                    sqlite_verified=True,
                    cleared_prs=(),
                    uncleared_reasons={},
                    remediation_base_sha=None,
                    net_diff_sha256=None,
                )

            payload = {
                "pull_request": {
                    "number": 4466,
                    "body": "",
                    "base": {"ref": "release/2026-12-14", "sha": "a" * 40},
                    "head": {"sha": "b" * 40},
                    "comments": [],
                }
            }
            with (
                mock.patch.object(uidx, "load_unverified_index", return_value=SimpleNamespace(entries=())),
                mock.patch.object(rnd, "build_sqlite_session_verifier", return_value=raw_fn),
                mock.patch.object(gate, "evaluate_remediation_clearance", side_effect=_fake_eval),
            ):
                lc._run_remediation_clearance_in_process(
                    payload,
                    (123,),
                    index_path="/tmp/fake-index.json",
                    session_provenance_db="/tmp/fake.db",
                )
            return captured["fn"]

        def _make_raw_verifier(calls: list[dict[str, str]]):
            def _raw(ev, cand_head: str) -> tuple[bool, str]:
                calls.append(dict(ev))
                for role in ("reviewer_1", "reviewer_2"):
                    val = ev.get(f"{role}_reply_sha256")
                    if val is not None and val == "":
                        return False, f"{role}_reply_sha256 must not be empty"
                return True, f"ok:{cand_head}"

            return _raw

        base_ev = {
            "worker_session": "w1",
            "reviewer_1": "r1",
            "reviewer_2": "r2",
            "reviewer_1_reply": "reply1",
            "reviewer_2_reply": "reply2",
        }
        # Order 1: valid None first, repeated valid None hits cache, then invalid "" must fail.
        calls_1: list[dict[str, str]] = []
        v1 = _capture_verifier(_make_raw_verifier(calls_1))
        self.assertEqual(v1(dict(base_ev), "b" * 40), (True, f"ok:{'b' * 40}"))
        self.assertEqual(v1(dict(base_ev), "b" * 40), (True, f"ok:{'b' * 40}"))
        self.assertEqual(len(calls_1), 1)
        bad_r1 = {**base_ev, "reviewer_1_reply_sha256": ""}
        ok_bad_r1, msg_bad_r1 = v1(bad_r1, "b" * 40)
        self.assertFalse(ok_bad_r1)
        self.assertIn("reviewer_1_reply_sha256", msg_bad_r1)
        self.assertEqual(len(calls_1), 2)

        # Order 2: invalid "" first, then valid None must pass and repeated None hits cache.
        calls_2: list[dict[str, str]] = []
        v2 = _capture_verifier(_make_raw_verifier(calls_2))
        bad_r2 = {**base_ev, "reviewer_2_reply_sha256": ""}
        ok_bad_r2, msg_bad_r2 = v2(bad_r2, "b" * 40)
        self.assertFalse(ok_bad_r2)
        self.assertIn("reviewer_2_reply_sha256", msg_bad_r2)
        self.assertEqual(len(calls_2), 1)
        self.assertEqual(v2(dict(base_ev), "b" * 40), (True, f"ok:{'b' * 40}"))
        self.assertEqual(v2(dict(base_ev), "b" * 40), (True, f"ok:{'b' * 40}"))
        self.assertEqual(len(calls_2), 2)


if __name__ == "__main__":
    unittest.main()
# Wave 2 Batch 1 supersedes reconciliation: #4139, #4147, #4150, #4153
