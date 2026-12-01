#!/usr/bin/env python3
"""Update CI workflow references and repair the workflow wiring test."""

from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]


def update(path, replacements):
    file = ROOT / path
    text = file.read_text(encoding="utf-8")
    updated = text
    for old, new in replacements:
        updated = updated.replace(old, new)
    if updated != text:
        file.write_text(updated, encoding="utf-8")
        print(f"Updated {path}")


def update_required_wiring_test():
    path = ROOT / "scripts/ci/test_claim_work_item_id.py"
    text = path.read_text(encoding="utf-8")

    pattern = re.compile(
        r"(?m)^    def test_required_wiring\(self\):\n"
        r".*?(?=^    (?:def |async def )|^class |\Z)",
        re.S,
    )
    replacement = '''    def test_required_wiring(self):
        workflow = (
            Path(__file__).resolve().parents[2]
            / ".github/workflows/architecture-consistency.yml"
        )
        text = workflow.read_text(encoding="utf-8")
        data = yaml.safe_load(text)
        job = data["jobs"]["architecture-consistency"]

        self.assertEqual(job["name"], "Architecture consistency")
        self.assertEqual(job["steps"][0]["with"]["fetch-depth"], 0)
        self.assertIn("refs/heads/aid-claims/*", text)
        self.assertIn("check_work_item_claims.py", text)
        self.assertNotIn("continue-on-error", text)

        triggers = data.get("on", data.get(True, {}))
        self.assertIn("pull_request", triggers)
        self.assertIn("merge_group", triggers)

'''
    updated, count = pattern.subn(replacement, text, count=1)
    if count != 1:
        raise RuntimeError(f"Could not locate WorkflowTests.test_required_wiring in {path}")
    if updated != text:
        path.write_text(updated, encoding="utf-8")
        print("Updated scripts/ci/test_claim_work_item_id.py")


def main():
    update(
        "tests/session_evidence/test_validate.py",
        [('"session-evidence.yml"', '"architecture-consistency.yml"')],
    )
    update(
        "scripts/ci/test_claim_work_item_id.py",
        [('"work-item-id-claim.yml"', '"architecture-consistency.yml"')],
    )
    update_required_wiring_test()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise
