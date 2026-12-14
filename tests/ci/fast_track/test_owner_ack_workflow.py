"""Security and reliability regression tests for fast-track-owner-ack.yml (100% stdlib-only)."""

from __future__ import annotations

import pathlib
import re
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
WORKFLOW_PATH = REPO_ROOT / ".github" / "workflows" / "fast-track-owner-ack.yml"
GHA_EXPR_RE = re.compile(r"\$\{\{.*?\}\}")
_KV_RE = re.compile(r"^([A-Za-z0-9_.-]+)\s*:(?:\s*(.*))?$")
_BLOCK_SCALAR_HEADER_RE = re.compile(r"^[|>][+-]?(?:\s+#.*)?$")


def _indent_of(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _parse_scalar(raw: str) -> object:
    val = raw.strip()
    if not val:
        return ""
    if (val.startswith('"') and val.endswith('"')) or (
        val.startswith("'") and val.endswith("'")
    ):
        return val[1:-1]
    lower = val.lower()
    if lower == "true":
        return True
    if lower == "false":
        return False
    if re.fullmatch(r"-?\d+", val):
        return int(val)
    return val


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


def _parse_job(raw_text: str, job_name: str) -> dict | None:
    lines = raw_text.splitlines()
    i = 0
    while i < len(lines):
        if lines[i].strip() == "jobs:":
            jobs_indent = _indent_of(lines[i])
            i += 1
            while i < len(lines):
                line = lines[i]
                stripped = line.strip()
                if not stripped or stripped.startswith("#"):
                    i += 1
                    continue
                ind = _indent_of(line)
                if ind <= jobs_indent:
                    return None
                if stripped == f"{job_name}:":
                    job_indent = ind
                    job: dict = {"steps": []}
                    i += 1
                    while i < len(lines):
                        jline = lines[i]
                        jstripped = jline.strip()
                        if not jstripped or jstripped.startswith("#"):
                            i += 1
                            continue
                        jind = _indent_of(jline)
                        if jind <= job_indent:
                            break
                        if jstripped == "steps:":
                            steps_indent = jind
                            i += 1
                            while i < len(lines):
                                cur = lines[i]
                                cur_stripped = cur.strip()
                                if not cur_stripped or cur_stripped.startswith("#"):
                                    i += 1
                                    continue
                                sind = _indent_of(cur)
                                if sind <= steps_indent:
                                    break
                                if not cur_stripped.startswith("- "):
                                    i += 1
                                    continue
                                step_indent = sind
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
                                                    ntext, i = _collect_block_scalar(
                                                        lines, i, nind
                                                    )
                                                    nested[nk] = ntext
                                                else:
                                                    nested[nk] = _parse_scalar(nv)
                                        step[key] = nested
                                    else:
                                        step[key] = _parse_scalar(val)
                                job["steps"].append(step)
                            continue
                        m_job = _KV_RE.match(jstripped)
                        i += 1
                        if m_job:
                            jk = m_job.group(1)
                            jv = (m_job.group(2) or "").strip()
                            if _BLOCK_SCALAR_HEADER_RE.match(jv):
                                jtext, i = _collect_block_scalar(lines, i, jind)
                                job[jk] = jtext
                            else:
                                job[jk] = _parse_scalar(jv)
                    return job
                i += 1
        i += 1
    return None


class FastTrackOwnerAckWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.raw = WORKFLOW_PATH.read_text(encoding="utf-8")
        cls.job = _parse_job(cls.raw, "validate-fast-track-owner-ack")

    def test_workflow_parses_and_defines_job(self) -> None:
        self.assertIsNotNone(self.job)

    def test_job_declares_bounded_timeout(self) -> None:
        assert self.job is not None
        timeout = self.job.get("timeout-minutes")
        self.assertIsInstance(timeout, int)
        self.assertGreater(timeout, 0)
        self.assertLessEqual(timeout, 30)

    def test_all_checkout_steps_disable_persist_credentials(self) -> None:
        assert self.job is not None
        steps = self.job["steps"]
        checkout_steps = [
            step for step in steps if str(step.get("uses", "")).startswith("actions/checkout@")
        ]
        self.assertEqual(len(checkout_steps), 1)
        for step in checkout_steps:
            with_cfg = step.get("with") or {}
            self.assertIs(
                with_cfg.get("persist-credentials"),
                False,
                f"Checkout step {step.get('name')!r} must set persist-credentials: false",
            )

    def test_workflow_never_checks_out_or_executes_untrusted_pr_head(self) -> None:
        assert self.job is not None
        steps = self.job["steps"]
        for step in steps:
            uses = str(step.get("uses", ""))
            with_cfg = step.get("with") or {}
            if uses.startswith("actions/checkout@"):
                ref = str(with_cfg.get("ref", ""))
                path = str(with_cfg.get("path", ""))
                self.assertNotIn("head_sha", ref)
                self.assertNotIn("pull_request.head", ref)
                self.assertNotIn("_pr_head_workflow_test", path)
                self.assertNotIn("_bootstrap_head", path)
                self.assertIn("base_sha", ref)
            wd = str(step.get("working-directory", ""))
            self.assertNotIn("_pr_head_workflow_test", wd)
            self.assertNotIn("_bootstrap_head", wd)
        self.assertNotIn("_pr_head_workflow_test", self.raw)
        self.assertNotIn("_bootstrap_head", self.raw)

    def test_no_run_step_interpolates_gha_expressions_or_masks_errors(self) -> None:
        assert self.job is not None
        steps = self.job["steps"]
        for step in steps:
            run_script = step.get("run")
            if not isinstance(run_script, str):
                continue
            self.assertIsNone(
                GHA_EXPR_RE.search(run_script),
                f"Step {step.get('name')!r} must not interpolate ${{{{ ... }}}} directly in run:",
            )
            self.assertNotIn(
                "|| true",
                run_script,
                f"Step {step.get('name')!r} must not mask command failures with '|| true'",
            )

    def test_validator_step_passes_pr_number_via_env(self) -> None:
        assert self.job is not None
        steps = self.job["steps"]
        validator_steps = [
            step
            for step in steps
            if "python3 -m scripts.ci.fast_track.owner_ack_validator" in str(step.get("run", ""))
        ]
        self.assertEqual(len(validator_steps), 1)
        step = validator_steps[0]
        env_cfg = step.get("env") or {}
        self.assertEqual(
            env_cfg.get("PR_NUMBER"),
            "${{ steps.pr_meta.outputs.pr_number }}",
        )
        self.assertIn('--pr-number "${PR_NUMBER}"', step["run"])

    def test_pyyaml_installed_before_workflow_unit_tests(self) -> None:
        assert self.job is not None
        steps = self.job["steps"]
        pyyaml_idx = None
        test_idx = None
        for idx, step in enumerate(steps):
            run_script = str(step.get("run", ""))
            if "PyYAML==" in run_script and "pip install" in run_script:
                pyyaml_idx = idx
            if "tests.ci.fast_track.test_owner_ack_workflow" in run_script:
                test_idx = idx
        self.assertIsNotNone(
            pyyaml_idx,
            "Workflow must install pinned PyYAML before running test_owner_ack_workflow",
        )
        self.assertIsNotNone(test_idx)
        self.assertLess(pyyaml_idx, test_idx)


if __name__ == "__main__":
    unittest.main()
