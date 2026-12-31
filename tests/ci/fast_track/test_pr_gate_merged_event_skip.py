"""Contract: every pr-gate job must skip already-merged pull_request events.

Keep this branch-shape agnostic: main has the three consolidated jobs while a
release branch can also carry the fast-pass job. Every job present must carry
the merged-event guard, and the three required check names must remain.
"""

from pathlib import Path
import re
import unittest

REPO_ROOT = Path(__file__).resolve().parents[3]
PR_GATE = REPO_ROOT / ".github" / "workflows" / "pr-gate.yml"
MERGED_GUARD = (
    "!(github.event_name == 'pull_request' && "
    "github.event.pull_request.merged == true)"
)
REQUIRED_CHECK_NAMES = {
    "GOV-DOC-001 structural checks",
    "BMCP conformance suite (hard gate)",
    "Test reachability",
}
JOB_HEADER_RE = re.compile(r"(?m)^  (?P<job>[A-Za-z0-9_-]+):[ \t]*$")


def _jobs(text: str) -> dict[str, str]:
    match = re.search(r"(?m)^jobs:[ \t]*$", text)
    if not match:
        raise AssertionError("pr-gate.yml has no jobs: section")
    body = text[match.end():]
    headers = list(JOB_HEADER_RE.finditer(body))
    if not headers:
        raise AssertionError("pr-gate.yml defines no jobs")
    jobs: dict[str, str] = {}
    for index, header in enumerate(headers):
        end = headers[index + 1].start() if index + 1 < len(headers) else len(body)
        jobs[header.group("job")] = body[header.end():end]
    return jobs


class PrGateMergedEventSkipTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.text = PR_GATE.read_text(encoding="utf-8")
        cls.jobs = _jobs(cls.text)

    def test_every_job_skips_already_merged_pull_request_events(self) -> None:
        for job_id, block in self.jobs.items():
            job_if = re.search(r"(?m)^    if:[ \t]*(.+?)[ \t]*$", block)
            self.assertIsNotNone(job_if, msg=f"{job_id} has no job-level if")
            condition = job_if.group(1)
            self.assertIn(MERGED_GUARD, condition, msg=f"{job_id} job.if={condition!r}")
            self.assertNotEqual(condition.strip(), "false", msg=f"{job_id} is disabled")

    def test_required_check_names_remain_present(self) -> None:
        display_names = set()
        for job_id, block in self.jobs.items():
            name = re.search(r"(?m)^    name:[ \t]*(.+?)[ \t]*$", block)
            self.assertIsNotNone(name, msg=f"{job_id} has no display name")
            display_names.add(name.group(1))
        self.assertTrue(
            REQUIRED_CHECK_NAMES.issubset(display_names),
            msg=f"missing required checks: {sorted(REQUIRED_CHECK_NAMES - display_names)}",
        )


if __name__ == "__main__":
    unittest.main()
