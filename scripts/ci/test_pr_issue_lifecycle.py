import datetime as dt, io, json, os, re, tempfile, unittest, urllib.error
from pathlib import Path
from unittest import mock
from scripts.ci.pr_issue_lifecycle import GitHubIssueClient, LifecycleEvent, LifecycleSyncEngine, STAGE_LABELS, ValidationError, main, event_from_payload, parse_issue_reference_details, parse_issue_references, render_status_comment, validate_pr_issue_links
class FakeIssueClient:
    def __init__(self): self.issues = {1: {'state': 'open'}, 2: {'state': 'open'}}; self.labels = {1: set(), 2: set()}; self.comments = {1: [], 2: []}; self.closed_issue_calls = []; self.get_issue_calls = []
    def get_issue(self, number): self.get_issue_calls.append(number); return self.issues.get(number)
    def list_labels(self, number): return sorted(self.labels[number])
    def list_comments(self, number): return list(self.comments[number])
    def add_comment(self, number, body): self.comments[number].append(body)
    def add_label(self, number, label): self.labels[number].add(label)
    def remove_label(self, number, label): self.labels[number].discard(label)
    def close_issue(self, issue_number): self.closed_issue_calls.append(issue_number); self.issues[issue_number]['state'] = 'closed'
    def pulls_for_commit(self, _sha): return list(getattr(self, 'pull_requests', []))
SHA = '0123456789abcdef0123456789abcdef01234567'
def run_main(payload, env, client=None, argv=()):
    with tempfile.NamedTemporaryFile('w', encoding='utf-8') as f:
        json.dump(payload, f); f.flush()
        with mock.patch.dict(os.environ, env, clear=False):
            if client is None: return main(['--event-path', f.name, *argv])
            with mock.patch('scripts.ci.pr_issue_lifecycle.GitHubIssueClient', return_value=client): return main(['--event-path', f.name, *argv])
def event(stage='linked_in_review', issues=(1,), sha=SHA, closing_issues=()): return LifecycleEvent(pr_number=42, issue_numbers=issues, stage=stage, branch='feature/work', commit_sha=sha, pr_url='https://github.com/oahcom/AiMemoryBrainArchitecture/pull/42', reason='CI verified', tags=('ci', 'release-train'), timestamp=dt.datetime(2026, 12, 8, tzinfo=dt.timezone.utc), closing_issue_numbers=closing_issues)
class ParseTests(unittest.TestCase):
    def test_markdown_reference_cases(self):
        cases = [('Closes #12; Fixes #13', (12, 13)), ('rEfS #7, #8', (7, 8)), ('Resolves #1 #2, #3', (1, 2, 3)), ('Example:\n```md\nCloses #999\n```\nRefs #5', (5,)), ('Example:\n\n    Closes #123', ()), ('Example:\n\n\tFixes #456', ()), ('> Example:\n>\n>     Closes #789', ()), ('## Example\n    Closes #123', ()), ('---\n    Closes #123', ()), ('```\nexample\n```\n    Closes #123', ()), (' \tCloses #123', ()), ('- intro\n  - Refs #123', (123,)), ('> ~~~\n> Closes #999\n> ~~~\nRefs #5', (5,)), ('> > ```\n> > Closes #888\n> > ```', ()), ('> ```\n> code\nCloses #7', (7,)), ('Example:\n```md\n```not-a-closing-fence\nCloses #999\n```\nRefs #5', (5,)), ('`Closes #99` real Fixes #8', (8,))]
        for body, expected in cases:
            with self.subTest(body=body): self.assertEqual(parse_issue_references(body), expected)
    def test_html_comments_do_not_supply_issue_references(self):
        self.assertEqual(parse_issue_references('<!-- Closes #999 -->'), ())
        self.assertEqual(parse_issue_references('<!-- start hidden reference\nCloses #999\nend hidden reference -->'), ())
        self.assertEqual(parse_issue_references('<!-- Closes #999 -->\nRefs #12'), (12,))
        self.assertEqual(parse_issue_references('Refs #12\n<!--\nFixes #999\n-->'), (12,))
        with self.assertRaisesRegex(ValidationError, 'Closes #123'): validate_pr_issue_links('<!-- Closes #999 -->')
        self.assertEqual(validate_pr_issue_links('<!-- Closes #999 -->\nCloses #2829').issue_numbers, (2829,))
    def test_reference_closing_semantics(self): self.assertEqual(parse_issue_reference_details('- Closes #2829'), ((2829, True),)); self.assertEqual(parse_issue_reference_details('Closes #1; Fixes #2; Resolves #3; Refs #4'), ((1, True), (2, True), (3, True), (4, False))); self.assertEqual(parse_issue_reference_details('Refs #5; Closes #5'), ((5, True),))
    def test_validation_fails_closed(self):
        with self.assertRaisesRegex(ValidationError, 'Closes #123'): validate_pr_issue_links('No issue linked')
        with self.assertRaisesRegex(ValidationError, 'not found'): validate_pr_issue_links('Closes #404', resolver=lambda _n: None)
        with self.assertRaisesRegex(ValidationError, 'pull request'): validate_pr_issue_links('Fixes #5', resolver=lambda _n: {'pull_request': {}})
    def test_closed_issue_and_exemption(self): self.assertTrue(validate_pr_issue_links('Refs #5', resolver=lambda _n: {'state': 'closed'}).valid); result = validate_pr_issue_links('No link', ['NO-ISSUE-REQUIRED']); self.assertTrue(result.exempt); self.assertIn('EXEMPTED', result.audit)
class ValidateOnlyCLITests(unittest.TestCase):
    def invoke(self, issue_response, token=""):
        payload = {'action': 'opened', 'pull_request': {'number': 42, 'body': 'Closes #999', 'labels': [], 'base': {'ref': 'release/2026-12-09'}, 'head': {'ref': 'feature/test', 'sha': SHA}, 'html_url': 'https://github.com/oahcom/AiMemoryBrainArchitecture/pull/42'}}
        with tempfile.NamedTemporaryFile('w', encoding='utf-8') as event_file:
            json.dump(payload, event_file)
            event_file.flush()
            with mock.patch.dict(os.environ, {'GITHUB_TOKEN': token, 'GH_TOKEN': '', 'GITHUB_REPOSITORY': ''}, clear=False):
                with mock.patch('scripts.ci.pr_issue_lifecycle.GitHubIssueClient') as client_type: client_type.return_value.get_issue.return_value = issue_response; result = main(['--validate-only', '--repo', 'oahcom/AiMemoryBrainArchitecture', '--event-path', event_file.name])
        client_type.assert_called_once_with('oahcom/AiMemoryBrainArchitecture', token=token or None)
        client_type.return_value.get_issue.assert_called_once_with(999)
        return result
    def test_validate_only_resolves_issue_without_token(self): self.assertEqual(self.invoke({'state': 'open'}), 0)
    def test_validate_only_passes_available_token(self): self.assertEqual(self.invoke({'state': 'open'}, 'test-token'), 0)
    def test_validate_only_fails_closed_for_missing_issue(self): self.assertEqual(self.invoke(None), 1)
    def test_validate_only_fails_closed_for_pr_masquerading_as_issue(self): self.assertEqual(self.invoke({'state': 'open', 'pull_request': {}}), 1)
    def test_unauthenticated_issue_client_omits_authorization_header(self):
        client = GitHubIssueClient('oahcom/AiMemoryBrainArchitecture', token=None)
        with mock.patch('scripts.ci.pr_issue_lifecycle.urllib.request.urlopen') as urlopen: response = mock.MagicMock(); response.__enter__.return_value.read.return_value = b'{"state":"open"}'; urlopen.return_value = response; self.assertEqual(client.get_issue(12), {'state': 'open'}); request = urlopen.call_args.args[0]; self.assertIsNone(request.get_header('Authorization')); self.assertEqual(request.get_header('User-agent'), 'AiMemoryBrainArchitecture-pr-issue-lifecycle')
    def test_authenticated_issue_client_sends_auth_and_user_agent(self):
        client = GitHubIssueClient('oahcom/AiMemoryBrainArchitecture', token='test-token')
        with mock.patch('scripts.ci.pr_issue_lifecycle.urllib.request.urlopen') as urlopen: response = mock.MagicMock(); response.__enter__.return_value.read.return_value = b'{"state":"open"}'; urlopen.return_value = response; client.get_issue(12); request = urlopen.call_args.args[0]; self.assertEqual(request.get_header('Authorization'), 'Bearer test-token'); self.assertEqual(request.get_header('User-agent'), 'AiMemoryBrainArchitecture-pr-issue-lifecycle')
class LifecycleTests(unittest.TestCase):
    def test_all_five_stages_have_exclusive_standard_labels(self): self.assertEqual(set(STAGE_LABELS), {'linked_in_review', 'integrated_daily_branch', 'in_release_train', 'released_to_main', 'returned_blocked'}); self.assertEqual(len(set(STAGE_LABELS.values())), 5)
    def test_each_stage_updates_comment_and_label(self):
        for stage, label in STAGE_LABELS.items():
            with self.subTest(stage=stage): client = FakeIssueClient(); LifecycleSyncEngine(client).sync(event(stage)); self.assertEqual(client.labels[1], {label}); self.assertIn(f'stage={stage}', client.comments[1][0])
    def test_same_node_and_sha_is_deduplicated(self): client = FakeIssueClient(); engine = LifecycleSyncEngine(client); engine.sync(event()); engine.sync(event()); self.assertEqual(len(client.comments[1]), 1)
    def test_new_sha_creates_a_new_comment(self): client = FakeIssueClient(); engine = LifecycleSyncEngine(client); engine.sync(event()); engine.sync(event(sha='f' * 40)); self.assertEqual(len(client.comments[1]), 2)
    def test_multi_issue_fanout(self): client = FakeIssueClient(); self.assertEqual(LifecycleSyncEngine(client).sync(event(issues=(1, 2))), (1, 2)); self.assertEqual(len(client.comments[1]), 1); self.assertEqual(len(client.comments[2]), 1)
    def test_returned_blocked_then_reboarded(self): client = FakeIssueClient(); engine = LifecycleSyncEngine(client); engine.sync(event('returned_blocked')); engine.sync(event('in_release_train')); self.assertEqual(client.labels[1], {'issue-sync:in-train'}); self.assertEqual(len(client.comments[1]), 2)
    def test_monotonicity_refuses_downgrades_and_allows_forward_progression(self): cases = (('issue-sync:released', 'linked_in_review', 'issue-sync:released', 0), ('issue-sync:integrated', 'linked_in_review', 'issue-sync:integrated', 0), ('issue-sync:released', 'integrated_daily_branch', 'issue-sync:released', 0), ('issue-sync:integrated', 'released_to_main', 'issue-sync:released', 1)); observed = [(lambda c: (LifecycleSyncEngine(c).sync(event(stage)), c.labels[1], len(c.comments[1])))((lambda c: (c.labels[1].add(label), c)[1])(FakeIssueClient())) for label, stage, _, _ in cases]; self.assertEqual(observed, [((1,), {expected}, comments) for _, _, expected, comments in cases])
    def test_comment_contains_required_audit_fields(self): rendered = render_status_comment(event()); self.assertTrue(all(expected in rendered for expected in ('<!-- aimba-issue-sync:pr=42:stage=linked_in_review:sha=0123456789ab -->', 'https://github.com/oahcom/AiMemoryBrainArchitecture/pull/42', 'feature/work', SHA, '2026-12-08T00:00:00Z', 'CI verified', 'ci, release-train')))
    def test_released_to_main_closes_closes_fixes_and_resolves_issues(self):
        for keyword in ('Closes', 'Fixes', 'Resolves'):
            with self.subTest(keyword=keyword): payload = {'action': 'closed', 'pull_request': {'number': 42, 'body': f'{keyword} #1', 'labels': [], 'merged': True, 'base': {'ref': 'main'}, 'head': {'ref': 'feature/work', 'sha': SHA}, 'html_url': 'https://github.com/oahcom/AiMemoryBrainArchitecture/pull/42'}}; lifecycle_event = event_from_payload(payload, 'released_to_main'); client = FakeIssueClient(); LifecycleSyncEngine(client).sync(lifecycle_event); self.assertEqual(client.issues[1]['state'], 'closed'); self.assertEqual(client.closed_issue_calls, [1])
    def test_explicit_released_to_main_rejects_unmerged_or_non_main_pr(self):
        unmerged_payload = {'action': 'workflow_dispatch', 'pull_request': {'number': 42, 'body': 'Closes #1', 'labels': [], 'merged': False, 'base': {'ref': 'main'}, 'head': {'ref': 'feature/work', 'sha': SHA}, 'html_url': 'https://github.com/oahcom/AiMemoryBrainArchitecture/pull/42'}}
        with self.assertRaisesRegex(ValidationError, 'requires a merged pull request'): event_from_payload(unmerged_payload, 'released_to_main')
        wrong_base_payload = {'action': 'workflow_dispatch', 'pull_request': {'number': 42, 'body': 'Closes #1', 'labels': [], 'merged': True, 'base': {'ref': 'release/2026-12-09'}, 'head': {'ref': 'feature/work', 'sha': SHA}, 'html_url': 'https://github.com/oahcom/AiMemoryBrainArchitecture/pull/42'}}
        with self.assertRaisesRegex(ValidationError, "requires base branch 'main'"): event_from_payload(wrong_base_payload, 'released_to_main')
    def test_explicit_integrated_daily_branch_rejects_unmerged_or_non_release_pr(self):
        unmerged = {'action': 'workflow_dispatch', 'pull_request': {'number': 42, 'body': 'Closes #1', 'labels': [], 'merged': False, 'base': {'ref': 'release/2026-12-09'}, 'head': {'ref': 'feature/work', 'sha': SHA}, 'html_url': 'https://github.com/oahcom/AiMemoryBrainArchitecture/pull/42'}}
        with self.assertRaisesRegex(ValidationError, 'requires a merged pull request'): event_from_payload(unmerged, 'integrated_daily_branch')
        non_release = {'action': 'workflow_dispatch', 'pull_request': {'number': 42, 'body': 'Closes #1', 'labels': [], 'merged': True, 'base': {'ref': 'main'}, 'head': {'ref': 'feature/work', 'sha': SHA}, 'html_url': 'https://github.com/oahcom/AiMemoryBrainArchitecture/pull/42'}}
        with self.assertRaisesRegex(ValidationError, "requires a 'release/\\*' base branch"): event_from_payload(non_release, 'integrated_daily_branch')
    def test_release_push_filters_open_wrong_base_and_foreign_merge_prs(self):
        other_sha = 'b' * 40
        open_pr = {'number': 101, 'body': 'Closes #1', 'labels': [], 'merged_at': None, 'base': {'ref': 'release/2026-12-09'}, 'head': {'ref': 'feat/open', 'sha': SHA}, 'merge_commit_sha': SHA, 'html_url': 'https://github.com/oahcom/AiMemoryBrainArchitecture/pull/101'}
        wrong_base_pr = {'number': 102, 'body': 'Closes #1', 'labels': [], 'merged_at': '2026-12-08T10:00:00Z', 'base': {'ref': 'release/2026-12-08'}, 'head': {'ref': 'feat/old', 'sha': SHA}, 'merge_commit_sha': SHA, 'html_url': 'https://github.com/oahcom/AiMemoryBrainArchitecture/pull/102'}
        foreign_merge_pr = {'number': 103, 'body': 'Closes #1', 'labels': [], 'merged_at': '2026-12-08T10:00:00Z', 'base': {'ref': 'release/2026-12-09'}, 'head': {'ref': 'feat/foreign', 'sha': SHA}, 'merge_commit_sha': other_sha, 'html_url': 'https://github.com/oahcom/AiMemoryBrainArchitecture/pull/103'}
        qualifying_pr = {'number': 104, 'body': 'Closes #2', 'labels': [], 'merged_at': '2026-12-08T11:00:00Z', 'base': {'ref': 'release/2026-12-09'}, 'head': {'ref': 'feat/valid', 'sha': SHA}, 'merge_commit_sha': SHA, 'html_url': 'https://github.com/oahcom/AiMemoryBrainArchitecture/pull/104'}
        client = FakeIssueClient(); client.pull_requests = [open_pr, wrong_base_pr, foreign_merge_pr, qualifying_pr]
        push_payload = {'ref': 'refs/heads/release/2026-12-09', 'commits': [{'id': SHA}], 'head_commit': {'id': SHA}, 'after': SHA}
        self.assertEqual(run_main(push_payload, {'GITHUB_EVENT_NAME': 'push', 'GITHUB_TOKEN': 'test-token', 'GITHUB_REPOSITORY': 'oahcom/AiMemoryBrainArchitecture'}, client), 0)
        self.assertEqual((client.comments[1], client.labels[1], len(client.comments[2]), client.labels[2], client.get_issue_calls), ([], set(), 1, {STAGE_LABELS['integrated_daily_branch']}, [2]))
    def test_release_push_isolates_exempted_empty_and_all_exempt_batches(self):
        exempt_pr = {'number': 201, 'body': 'No link', 'labels': [{'name': 'no-issue-required'}], 'merged_at': '2026-12-08T10:00:00Z', 'base': {'ref': 'release/2026-12-09'}, 'head': {'ref': 'feat/exempt', 'sha': SHA}, 'merge_commit_sha': SHA, 'html_url': 'https://github.com/oahcom/AiMemoryBrainArchitecture/pull/201'}
        valid_pr = {'number': 202, 'body': 'Closes #2', 'labels': [], 'merged_at': '2026-12-08T11:00:00Z', 'base': {'ref': 'release/2026-12-09'}, 'head': {'ref': 'feat/valid', 'sha': SHA}, 'merge_commit_sha': SHA, 'html_url': 'https://github.com/oahcom/AiMemoryBrainArchitecture/pull/202'}
        push_payload = {'ref': 'refs/heads/release/2026-12-09', 'commits': [{'id': SHA}], 'head_commit': {'id': SHA}, 'after': SHA}
        for batch, expect_synced in (([exempt_pr, valid_pr], True), ([], False), ([exempt_pr], False)):
            client = FakeIssueClient(); client.pull_requests = batch
            self.assertEqual(run_main(push_payload, {'GITHUB_EVENT_NAME': 'push', 'GITHUB_TOKEN': 't', 'GITHUB_REPOSITORY': 'oahcom/AiMemoryBrainArchitecture'}, client), 0)
            self.assertEqual(bool(client.comments[2]), expect_synced)
    def test_add_label_ignores_concurrent_422_already_exists(self):
        client = GitHubIssueClient('oahcom/AiMemoryBrainArchitecture', token='t')
        err404 = urllib.error.HTTPError('u', 404, 'Not Found', {}, io.BytesIO(b'{}'))
        err422 = urllib.error.HTTPError('u', 422, 'Unprocessable', {}, io.BytesIO(b'{"errors":[{"code":"already_exists"}]}'))
        ok_resp = mock.MagicMock(); ok_resp.__enter__.return_value.read.return_value = b'[]'
        with mock.patch('scripts.ci.pr_issue_lifecycle.urllib.request.urlopen', side_effect=[err404, err422, ok_resp]) as u: client.add_label(1, 'issue-sync:in-review'); self.assertEqual(u.call_count, 3)
    def test_released_to_main_does_not_close_refs_issue(self): payload = {'action': 'closed', 'pull_request': {'number': 42, 'body': 'Refs #1', 'labels': [], 'merged': True, 'base': {'ref': 'main'}, 'head': {'ref': 'feature/work', 'sha': SHA}, 'html_url': 'https://github.com/oahcom/AiMemoryBrainArchitecture/pull/42'}}; lifecycle_event = event_from_payload(payload, 'released_to_main'); client = FakeIssueClient(); LifecycleSyncEngine(client).sync(lifecycle_event); self.assertEqual(client.issues[1]['state'], 'open'); self.assertEqual(client.closed_issue_calls, [])
    def test_released_to_main_skips_already_closed_issue(self): client = FakeIssueClient(); client.issues[1]['state'] = 'closed'; LifecycleSyncEngine(client).sync(event('released_to_main', closing_issues=(1,))); self.assertEqual(client.closed_issue_calls, [])
    def test_rejects_malformed_sha(self):
        with self.assertRaisesRegex(ValueError, '40 hexadecimal'): event(sha='bad')
    def test_pull_request_target_maps_all_five_lifecycle_transitions(self):
        cases = (('opened', False, 'release/2026-12-09', [], 'linked_in_review'), ('edited', False, 'release/2026-12-09', [], 'linked_in_review'), ('synchronize', False, 'release/2026-12-09', [], 'linked_in_review'), ('reopened', False, 'release/2026-12-09', [], 'linked_in_review'), ('labeled', False, 'release/2026-12-09', [{'name': 'release-train'}], 'in_release_train'), ('unlabeled', False, 'release/2026-12-09', [{'name': 'owner-blocked'}], 'returned_blocked'), ('closed', False, 'release/2026-12-09', [], 'returned_blocked'), ('closed', False, 'release/2026-12-09', [{'name': 'release-train'}], 'returned_blocked'), ('closed', True, 'release/2026-12-09', [], 'integrated_daily_branch'), ('closed', True, 'main', [], 'released_to_main'))
        for action, merged, base, labels, expected in cases:
            with self.subTest(action=action, base=base, labels=labels):
                payload = {'action': action, 'pull_request': {'number': 42, 'body': 'Closes #1', 'labels': labels, 'merged': merged, 'base': {'ref': base}, 'head': {'ref': 'feature/work', 'sha': SHA}, 'html_url': 'https://github.com/oahcom/AiMemoryBrainArchitecture/pull/42'}}
                with mock.patch.dict(os.environ, {'GITHUB_EVENT_NAME': 'pull_request_target'}): lifecycle_event = event_from_payload(payload)
                self.assertEqual(lifecycle_event.stage, expected)
    def test_pull_request_target_merged_close_is_idempotent_with_main_push(self):
        pull_request = {'number': 42, 'body': 'Closes #1', 'labels': [], 'merged': True, 'base': {'ref': 'main'}, 'head': {'ref': 'feature/work', 'sha': SHA, 'repo': {'full_name': 'oahcom/AiMemoryBrainArchitecture'}}, 'html_url': 'https://github.com/oahcom/AiMemoryBrainArchitecture/pull/42'}
        client = FakeIssueClient()
        client.pull_requests = [pull_request]
        env = {'GITHUB_TOKEN': 'test-token', 'GITHUB_REPOSITORY': 'oahcom/AiMemoryBrainArchitecture'}
        self.assertEqual(run_main({'action': 'closed', 'pull_request': pull_request}, {**env, 'GITHUB_EVENT_NAME': 'pull_request_target'}, client), 0)
        self.assertEqual(run_main({'ref': 'refs/heads/main', 'commits': [{'id': SHA}], 'head_commit': {'id': SHA}, 'after': SHA}, {**env, 'GITHUB_EVENT_NAME': 'push'}, client), 0)
        self.assertEqual(len(client.comments[1]), 1)
        self.assertEqual(client.labels[1], {STAGE_LABELS['released_to_main']})
        self.assertEqual(client.closed_issue_calls, [1]); self.assertEqual(client.get_issue_calls, [1, 1])
class WorkflowSecurityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.workflow = (Path(__file__).resolve().parents[2] / '.github/workflows/pr-issue-lifecycle.yml').read_text()
    def job(self, name): return re.search(rf'(?ms)^  {re.escape(name)}:\n(.*?)(?=^  [A-Za-z0-9_-]+:\n|\Z)', self.workflow).group(1)
    def test_read_only_validation_and_trusted_base(self):
        job = self.job('validate-pr-issue-link')
        self.assertIn('permissions: {contents: read}', self.workflow); self.assertNotIn('issues: write', job); self.assertNotIn('GITHUB_TOKEN', job); self.assertNotIn('closed', re.search(r'(?m)^  pull_request:.*', self.workflow).group(0))
        self.assertIn('workflow_dispatch', job); self.assertIn('github.event.pull_request.base.sha', job); self.assertIn('path: .trusted-base', job)
        self.assertIn('validator=.trusted-base/scripts/ci/pr_issue_lifecycle.py', job); self.assertIn('exit 1', job); self.assertNotIn('validator=scripts/ci/', job); self.assertLess(job.index('Run lifecycle unit tests'), job.index('Checkout trusted base validator'))
    def test_write_job_is_same_repo_only_and_uses_trusted_code(self):
        job = self.job('sync-issue-lifecycle')
        self.assertIn('github.event.pull_request.head.repo.full_name == github.repository', job)
        self.assertIn('issues: write', job); self.assertIn('pull-requests: read', job); self.assertIn('GITHUB_TOKEN', job)
        self.assertIn('github.event.pull_request.base.sha', job); self.assertIn('persist-credentials: false', job)
        self.assertNotIn('github.event.pull_request.title', job); self.assertNotIn('github.event.pull_request.body', job); self.assertIn('--reason="$LIFECYCLE_REASON"', job)
    def test_fork_pull_request_target_is_rejected_before_issue_writes(self):
        from scripts.ci.pr_issue_lifecycle import require_same_repo_head
        for repo in ('attacker/fork', None):
            payload = {'pull_request': {'head': {'repo': {'full_name': repo} if repo else None}}}
            with self.assertRaisesRegex(ValidationError, 'head repository must match'): require_same_repo_head(payload, 'oahcom/AiMemoryBrainArchitecture')
        require_same_repo_head({'pull_request': {'head': {'repo': {'full_name': 'oahcom/AiMemoryBrainArchitecture'}}}}, 'oahcom/AiMemoryBrainArchitecture')
        with mock.patch('scripts.ci.pr_issue_lifecycle.GitHubIssueClient') as api:
            self.assertEqual(run_main({'pull_request': {'head': {'repo': {'full_name': 'attacker/fork'}}}}, {'GITHUB_EVENT_NAME': 'pull_request_target', 'GITHUB_REPOSITORY': 'oahcom/AiMemoryBrainArchitecture'}), 1); api.assert_not_called()
    def test_workflow_dispatch_requires_explicit_non_blank_stage(self):
        self.assertRegex(self.workflow, r"(?m)^\s+stage:.*required:\s*true\b"); payload = {'action': 'workflow_dispatch', 'pull_request': {'number': 42, 'body': 'Closes #1', 'labels': [], 'merged': True, 'base': {'ref': 'main'}, 'head': {'ref': 'feature/work', 'sha': SHA}, 'html_url': 'https://github.com/oahcom/AiMemoryBrainArchitecture/pull/42'}}
        for bad in (None, '', '   '):
            with self.assertRaises(ValidationError): event_from_payload(payload, bad)
            with mock.patch('scripts.ci.pr_issue_lifecycle.GitHubIssueClient') as api: self.assertEqual(run_main({}, {'GITHUB_EVENT_NAME': 'workflow_dispatch', 'GITHUB_TOKEN': 't', 'GITHUB_REPOSITORY': 'oahcom/AiMemoryBrainArchitecture'}, argv=('--pr-number', '42', *(('--stage', bad) if bad is not None else ()))), 1); api.assert_not_called()
if __name__ == '__main__': unittest.main()
