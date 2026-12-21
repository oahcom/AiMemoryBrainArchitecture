"""Static security tests for fast-track GitHub Actions workflows (100% stdlib-only)."""

from __future__ import annotations

from pathlib import Path
import re
import unittest

REPO_ROOT = Path(__file__).resolve().parents[3]
OWNER_ACK_WF = REPO_ROOT / ".github" / "workflows" / "fast-track-owner-ack.yml"
AUTOMERGE_WF = REPO_ROOT / ".github" / "workflows" / "fast-track-automerge.yml"
TRAIN_VERIFY_WF = REPO_ROOT / ".github" / "workflows" / "fast-track-train-verify.yml"

_UNSAFE_RUN_EXPR_RE = re.compile(
    r"\$\{\{\s*(?:inputs\.|github\.(?:head_ref|base_ref|event\.)|vars\.)"
)
_KV_RE = re.compile(r"^([A-Za-z0-9_.-]+)\s*:(?:\s*(.*))?$")
_BLOCK_SCALAR_HEADER_RE = re.compile(r"^[|>][+-]?(?:\s+#.*)?$")


def _parse_scalar(raw: str) -> object:
    val = raw.strip()
    if not val:
        return ""
    if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
        return val[1:-1]
    lower = val.lower()
    if lower == "true":
        return True
    if lower == "false":
        return False
    return val


def _indent_of(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _collect_block_scalar(lines: list[str], start_idx: int, parent_indent: int) -> tuple[str, int]:
    collected: list[str] = []
    idx = start_idx
    block_indent: int | None = None
    while idx < len(lines):
        line = lines[idx]
        if not line.strip():
            collected.append("")
            idx += 1
            continue
        ind = _indent_of(line)
        if ind <= parent_indent:
            break
        if block_indent is None:
            block_indent = ind
        collected.append(line[min(ind, block_indent) :])
        idx += 1
    return "\n".join(collected), idx


def _parse_workflow_dispatch_inputs(raw_text: str) -> set[str]:
    lines = raw_text.splitlines()
    inputs: set[str] = set()
    i = 0
    while i < len(lines):
        stripped = lines[i].strip()
        if stripped == "workflow_dispatch:":
            wd_indent = _indent_of(lines[i])
            i += 1
            while i < len(lines):
                line = lines[i]
                if not line.strip() or line.lstrip().startswith("#"):
                    i += 1
                    continue
                ind = _indent_of(line)
                if ind <= wd_indent:
                    break
                if line.strip() == "inputs:":
                    inputs_indent = ind
                    i += 1
                    child_indent: int | None = None
                    while i < len(lines):
                        ln = lines[i]
                        if not ln.strip() or ln.lstrip().startswith("#"):
                            i += 1
                            continue
                        cind = _indent_of(ln)
                        if cind <= inputs_indent:
                            break
                        if child_indent is None:
                            child_indent = cind
                        if cind == child_indent:
                            m = _KV_RE.match(ln.strip())
                            if m:
                                inputs.add(m.group(1))
                        i += 1
                    return inputs
                i += 1
        i += 1
    return inputs


def _parse_workflow_steps(raw_text: str) -> list[dict]:
    lines = raw_text.splitlines()
    steps: list[dict] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if stripped != "steps:":
            i += 1
            continue
        steps_indent = _indent_of(line)
        i += 1
        while i < len(lines):
            cur = lines[i]
            cur_stripped = cur.strip()
            if not cur_stripped or cur_stripped.startswith("#"):
                i += 1
                continue
            ind = _indent_of(cur)
            if ind <= steps_indent:
                break
            if not cur_stripped.startswith("- "):
                i += 1
                continue

            step_indent = ind
            step: dict = {}
            first_kv = cur_stripped[2:].strip()
            m = _KV_RE.match(first_kv)
            i += 1
            if m:
                k, v = m.group(1), (m.group(2) or "").strip()
                if _BLOCK_SCALAR_HEADER_RE.match(v):
                    text, i = _collect_block_scalar(lines, i, step_indent + 1)
                    step[k] = text
                else:
                    step[k] = _parse_scalar(v)

            while i < len(lines):
                sub = lines[i]
                sub_stripped = sub.strip()
                if not sub_stripped or sub_stripped.startswith("#"):
                    i += 1
                    continue
                sub_ind = _indent_of(sub)
                if sub_ind <= step_indent:
                    break
                m_sub = _KV_RE.match(sub_stripped)
                if not m_sub:
                    i += 1
                    continue
                key = m_sub.group(1)
                val = (m_sub.group(2) or "").strip()
                i += 1
                if _BLOCK_SCALAR_HEADER_RE.match(val):
                    text, i = _collect_block_scalar(lines, i, sub_ind)
                    step[key] = text
                elif val == "" and key in ("with", "env"):
                    nested: dict = {}
                    while i < len(lines):
                        nline = lines[i]
                        nstripped = nline.strip()
                        if not nstripped or nstripped.startswith("#"):
                            i += 1
                            continue
                        nind = _indent_of(nline)
                        if nind <= sub_ind:
                            break
                        nm = _KV_RE.match(nstripped)
                        i += 1
                        if nm:
                            nk = nm.group(1)
                            nv = (nm.group(2) or "").strip()
                            if _BLOCK_SCALAR_HEADER_RE.match(nv):
                                ntext, i = _collect_block_scalar(lines, i, nind)
                                nested[nk] = ntext
                            else:
                                nested[nk] = _parse_scalar(nv)
                    step[key] = nested
                else:
                    step[key] = _parse_scalar(val)
            steps.append(step)
    return steps


class TestFastTrackWorkflowsSecurity(unittest.TestCase):
    def test_no_shell_interpolation_and_no_persisted_credentials(self) -> None:
        for wf_path in (OWNER_ACK_WF, AUTOMERGE_WF, TRAIN_VERIFY_WF):
            raw = wf_path.read_text(encoding="utf-8")
            steps = _parse_workflow_steps(raw)
            self.assertGreater(len(steps), 0, msg=f"{wf_path.name} parsed 0 steps")
            checkout_count = 0
            for step in steps:
                uses = str(step.get("uses") or "")
                if uses.startswith("actions/checkout@"):
                    checkout_count += 1
                    with_cfg = step.get("with") or {}
                    self.assertIs(
                        with_cfg.get("persist-credentials"),
                        False,
                        msg=f"{wf_path.name} checkout step {step.get('name')!r} must set persist-credentials: false",
                    )
                run_block = step.get("run")
                if isinstance(run_block, str):
                    self.assertIsNone(
                        _UNSAFE_RUN_EXPR_RE.search(run_block),
                        msg=f"{wf_path.name} step {step.get('name')!r} expands untrusted expression directly in run:",
                    )
            self.assertGreaterEqual(checkout_count, 1, msg=f"{wf_path.name} missing checkout step")

    def test_automerge_workflow_locks_ref_validates_repo_and_downloads_verdict_artifact(self) -> None:
        raw = AUTOMERGE_WF.read_text(encoding="utf-8")
        inputs = _parse_workflow_dispatch_inputs(raw)
        self.assertIn("ack_run_id", inputs)
        self.assertNotIn("verdict_path", inputs)

        # P1 workflow trust-chain: bind job to protected environment and protected trusted dispatch ref.
        self.assertIn("environment: fast-track-automerge", raw)
        self.assertIn(
            "if: github.ref_protected == true && (github.ref == 'refs/heads/main' || github.ref == format('refs/heads/{0}', inputs.base_branch))",
            raw,
        )

        steps = _parse_workflow_steps(raw)
        # P2-1: first step validates protected dispatch ref, INPUT_REPO format and equality to github.repository via env.
        first_step = steps[0]
        first_env = first_step.get("env") or {}
        self.assertEqual(first_env.get("GITHUB_REF"), "${{ github.ref }}")
        self.assertEqual(first_env.get("GITHUB_REF_PROTECTED"), "${{ github.ref_protected }}")
        self.assertEqual(first_env.get("INPUT_REPO"), "${{ inputs.repo }}")
        self.assertEqual(first_env.get("CURRENT_REPO"), "${{ github.repository }}")
        first_run = str(first_step.get("run") or "")
        self.assertIn('"$GITHUB_REF_PROTECTED" != "true"', first_run)
        self.assertIn('"$GITHUB_REF" != "refs/heads/main"', first_run)
        self.assertIn("^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$", first_run)
        self.assertIn('"$INPUT_REPO" != "$CURRENT_REPO"', first_run)
        # P1-2: calendar date, CST (UTC+8) upper bound, and remote active branch existence check.
        self.assertEqual(first_env.get("GITHUB_TOKEN"), "${{ secrets.GITHUB_TOKEN }}")
        self.assertIn("date.fromisoformat", first_run)
        self.assertIn("timedelta(hours=8)", first_run)
        self.assertIn("/git/ref/heads/", first_run)

        # P1-3: all third-party actions in write-privileged automerge workflow must be pinned to 40-char SHAs.
        sha_pin_re = re.compile(r"^[^@\s]+@[0-9a-f]{40}(?:\s+#.*)?$")
        uses_steps = [s for s in steps if s.get("uses")]
        self.assertGreaterEqual(len(uses_steps), 4)
        for step in uses_steps:
            uses_val = str(step["uses"])
            self.assertRegex(
                uses_val,
                sha_pin_re,
                msg=f"fast-track-automerge.yml step {step.get('name')!r} must pin action to 40-char commit SHA: {uses_val!r}",
            )

        checkout_steps = [s for s in steps if str(s.get("uses") or "").startswith("actions/checkout@")]
        self.assertEqual(len(checkout_steps), 1)
        self.assertEqual(checkout_steps[0]["with"].get("ref"), "${{ steps.validate_inputs.outputs.base_sha }}")

        download_steps = [s for s in steps if str(s.get("uses") or "").startswith("actions/download-artifact@")]
        self.assertEqual(len(download_steps), 1)
        self.assertEqual(download_steps[0]["with"].get("name"), "fast-track-owner-ack-verdict")
        self.assertEqual(download_steps[0]["with"].get("run-id"), "${{ inputs.ack_run_id }}")

        # P0-1 & P1-1: workflow run metadata (event whitelist) verified before artifact download,
        # and verdict strongly bound to verified run metadata after download and before engine execution.
        verify_indices = [
            idx
            for idx, s in enumerate(steps)
            if s.get("name") == "Verify Owner ACK workflow run metadata"
        ]
        download_indices = [
            idx
            for idx, s in enumerate(steps)
            if str(s.get("uses") or "").startswith("actions/download-artifact@")
        ]
        binding_indices = [
            idx
            for idx, s in enumerate(steps)
            if s.get("name") == "Verify verdict strong binding to Owner ACK run"
        ]
        engine_indices = [
            idx
            for idx, s in enumerate(steps)
            if s.get("name") == "Execute serial automerge engine"
        ]
        self.assertEqual(len(verify_indices), 1)
        self.assertEqual(len(binding_indices), 1)
        self.assertEqual(len(engine_indices), 1)
        self.assertLess(verify_indices[0], download_indices[0])
        self.assertLess(download_indices[0], binding_indices[0])
        self.assertLess(binding_indices[0], engine_indices[0])
        verify_run = str(steps[verify_indices[0]].get("run") or "")
        self.assertIn("/actions/runs/", verify_run)
        self.assertIn(".github/workflows/fast-track-owner-ack.yml", verify_run)
        self.assertIn('"pull_request"', verify_run)
        self.assertIn('"pull_request_review"', verify_run)
        self.assertIn('"issue_comment"', verify_run)
        self.assertIn('"completed"', verify_run)
        self.assertIn('"success"', verify_run)
        self.assertIn("repository", verify_run)
        self.assertIn("GITHUB_OUTPUT", verify_run)
        self.assertIn("run_event=", verify_run)
        self.assertIn("run_head_sha=", verify_run)
        self.assertIn("run_pr_numbers=", verify_run)

        binding_step = steps[binding_indices[0]]
        binding_env = binding_step.get("env") or {}
        self.assertEqual(binding_env.get("RUN_EVENT"), "${{ steps.verify_ack_run.outputs.run_event }}")
        self.assertEqual(binding_env.get("RUN_HEAD_SHA"), "${{ steps.verify_ack_run.outputs.run_head_sha }}")
        self.assertEqual(binding_env.get("RUN_PR_NUMBERS"), "${{ steps.verify_ack_run.outputs.run_pr_numbers }}")
        self.assertEqual(binding_env.get("INPUT_PR_NUMBER"), "${{ inputs.pr_number }}")
        binding_run = str(binding_step.get("run") or "")
        self.assertIn("RUN_HEAD_SHA", binding_run)
        self.assertIn('verdict["head_sha"]', binding_run)
        self.assertIn('verdict["pr_number"]', binding_run)
        self.assertIn("RUN_PR_NUMBERS", binding_run)

    def test_block_scalar_parser_handles_trailing_comments(self) -> None:
        sample = (
            "jobs:\n"
            "  demo:\n"
            "    steps:\n"
            "      - name: Commented block scalar\n"
            "        run: | # inline trailing comment\n"
            "          echo \"hello\"\n"
            "      - name: Folded commented block scalar\n"
            "        run: >- # another comment\n"
            "          echo \"world\"\n"
        )
        steps = _parse_workflow_steps(sample)
        self.assertEqual(len(steps), 2)
        self.assertIn('echo "hello"', str(steps[0].get("run") or ""))
        self.assertIn('echo "world"', str(steps[1].get("run") or ""))

    def test_train_verify_workflow_fail_closed_fetch_bootstrap_and_gate(self) -> None:
        raw = TRAIN_VERIFY_WF.read_text(encoding="utf-8")
        self.assertNotIn("|| true", raw)
        self.assertIn("ls-remote --exit-code", raw)
        self.assertIn("verifier_on_base", raw)
        self.assertIn("train_gate_bootstrap", raw)
        # P2-1: git auth passed via GIT_CONFIG_COUNT env vars, not CLI -c.
        self.assertIn("GIT_CONFIG_COUNT", raw)
        self.assertNotIn("git -c http.https://github.com/.extraheader=", raw)
        # P1-2 & P2-4: explicit fetch of base, head, and exact HEAD_SHA.
        self.assertIn("refs/remotes/origin/${BASE_REF}", raw)
        self.assertIn("refs/remotes/origin/${HEAD_REF}", raw)
        self.assertIn('"${HEAD_SHA}"', raw)

        steps = _parse_workflow_steps(raw)
        fetch_steps = [s for s in steps if s.get("name") == "Fetch fast-track receipt refs"]
        self.assertEqual(len(fetch_steps), 1)
        self.assertEqual(
            (fetch_steps[0].get("env") or {}).get("HEAD_SHA"),
            "${{ github.event.pull_request.head.sha }}",
        )

        gate_steps = [s for s in steps if s.get("id") == "train_gate"]
        self.assertEqual(len(gate_steps), 1)
        self.assertEqual(
            (gate_steps[0].get("env") or {}).get("HEAD_SHA"),
            "${{ github.event.pull_request.head.sha }}",
        )
        self.assertIn('--head-ref "$HEAD_SHA"', gate_steps[0].get("run", ""))
        self.assertIn("--fail-on-strict", gate_steps[0].get("run", ""))

        bootstrap_steps = [s for s in steps if s.get("id") == "train_gate_bootstrap"]
        self.assertEqual(len(bootstrap_steps), 1)
        self.assertIn("exit 1", bootstrap_steps[0].get("run", ""))

        upload_steps = [
            s for s in steps if str(s.get("uses") or "").startswith("actions/upload-artifact@")
        ]
        self.assertEqual(len(upload_steps), 2)
        for upload_step in upload_steps:
            self.assertIn("!cancelled()", str(upload_step.get("if") or ""))




    def test_train_verify_workflow_pins_all_actions_to_40_char_sha(self) -> None:
        workflow_path = (
            Path(__file__).resolve().parents[3]
            / ".github"
            / "workflows"
            / "fast-track-train-verify.yml"
        )
        content = workflow_path.read_text(encoding="utf-8")
        uses_refs = re.findall(r"uses:\s*([^\s#]+)", content)
        self.assertTrue(uses_refs, "Expected at least one action in fast-track-train-verify.yml")
        for ref in uses_refs:
            self.assertRegex(
                ref,
                r"@[0-9a-f]{40}$",
                f"Unpinned action ref in fast-track-train-verify.yml: {ref}",
            )




    def test_owner_ack_workflow_pins_all_actions_to_40_char_sha(self) -> None:
        workflow_path = (
            Path(__file__).resolve().parents[3]
            / ".github"
            / "workflows"
            / "fast-track-owner-ack.yml"
        )
        content = workflow_path.read_text(encoding="utf-8")
        uses_refs = re.findall(r"uses:\s*([^\s#]+)", content)
        self.assertTrue(uses_refs, "Expected at least one action in fast-track-owner-ack.yml")
        for ref in uses_refs:
            self.assertRegex(
                ref,
                r"@[0-9a-f]{40}$",
                f"Unpinned action ref in fast-track-owner-ack.yml: {ref}",
            )

    def test_automerge_review_state_filter_blocks_commented_veto_bypass_and_preserves_approval(self) -> None:
        import textwrap

        raw = AUTOMERGE_WF.read_text(encoding="utf-8")
        steps = _parse_workflow_steps(raw)
        binding_steps = [
            s for s in steps if s.get("name") == "Verify verdict strong binding to Owner ACK run"
        ]
        self.assertEqual(len(binding_steps), 1)
        run_script = str(binding_steps[0].get("run") or "")

        start_marker = 'decision_review_states = {"APPROVED", "CHANGES_REQUESTED", "DISMISSED"}'
        end_marker = 'veto_users = sorted('
        self.assertIn(start_marker, run_script)
        self.assertIn(end_marker, run_script)

        start_idx = run_script.index(start_marker)
        end_line_idx = run_script.index("\n", run_script.index(end_marker))
        snippet = textwrap.dedent(run_script[start_idx : end_line_idx + 1])

        head_sha = "a" * 40
        # Case 1: CHANGES_REQUESTED followed by COMMENTED must NOT bypass veto.
        ns_veto = {
            "reviews": [
                {"state": "CHANGES_REQUESTED", "user": {"login": "Alice"}, "commit_id": head_sha},
                {"state": "COMMENTED", "user": {"login": "Alice"}, "commit_id": head_sha},
                {"state": "PENDING", "user": {"login": "Alice"}, "commit_id": head_sha},
            ],
            "live_head_sha": head_sha,
        }
        exec(snippet, {}, ns_veto)
        self.assertEqual(ns_veto["veto_users"], ["alice"])
        self.assertEqual(ns_veto["latest_review_by_user"].get("alice"), "CHANGES_REQUESTED")

        # Case 2: APPROVED on live_head_sha followed by COMMENTED must remain valid.
        ns_approve = {
            "reviews": [
                {"state": "APPROVED", "user": {"login": "Bob"}, "commit_id": head_sha},
                {"state": "COMMENTED", "user": {"login": "Bob"}, "commit_id": head_sha},
            ],
            "live_head_sha": head_sha,
        }
        exec(snippet, {}, ns_approve)
        self.assertEqual(ns_approve["veto_users"], [])
        self.assertIn("bob", ns_approve["active_approved_on_head"])
        self.assertEqual(ns_approve["latest_review_by_user"].get("bob"), "APPROVED")

        # Case 3: APPROVED followed by DISMISSED must revoke approval.
        ns_dismiss = {
            "reviews": [
                {"state": "APPROVED", "user": {"login": "Bob"}, "commit_id": head_sha},
                {"state": "DISMISSED", "user": {"login": "Bob"}, "commit_id": head_sha},
            ],
            "live_head_sha": head_sha,
        }
        exec(snippet, {}, ns_dismiss)
        self.assertEqual(ns_dismiss["veto_users"], [])
        self.assertNotIn("bob", ns_dismiss["active_approved_on_head"])
        self.assertEqual(ns_dismiss["latest_review_by_user"].get("bob"), "DISMISSED")


if __name__ == "__main__":
    unittest.main()
