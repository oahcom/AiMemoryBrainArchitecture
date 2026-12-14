import unittest
from pathlib import Path

import yaml


REPO_ROOT = Path(__file__).resolve().parents[2]
WORKFLOW_PATH = REPO_ROOT / ".github" / "workflows" / "gates.yml"
JOB_ID = "work-item-manifest-schema"
JOB_NAME = "Work Item manifest schema (read-only baseline)"


def load_workflow(source):
    document = yaml.load(source, Loader=yaml.BaseLoader)
    if not isinstance(document, dict):
        raise AssertionError("workflow root must be a mapping")
    return document


def validate_workflow(source):
    workflow = load_workflow(source)

    events = workflow.get("on")
    if not isinstance(events, dict):
        raise AssertionError("workflow must declare an on mapping")

    for event_name, event_config in events.items():
        if isinstance(event_config, dict) and (
            "paths" in event_config or "paths-ignore" in event_config
        ):
            raise AssertionError(
                f"{event_name} must not use paths or paths-ignore"
            )

    pull_request = events.get("pull_request")
    if not isinstance(pull_request, dict):
        raise AssertionError("pull_request event is required")
    if "main" not in (pull_request.get("branches") or []):
        raise AssertionError("pull_request must target main")

    merge_group = events.get("merge_group")
    if not isinstance(merge_group, dict):
        raise AssertionError("merge_group event is required")
    if merge_group.get("types") != ["checks_requested"]:
        raise AssertionError(
            "merge_group must subscribe to checks_requested exactly"
        )

    push = events.get("push")
    if not isinstance(push, dict):
        raise AssertionError("push event is required")
    if "main" not in (push.get("branches") or []):
        raise AssertionError("push must target main")

    jobs = workflow.get("jobs")
    if not isinstance(jobs, dict):
        raise AssertionError("workflow jobs mapping is missing")

    job = jobs.get(JOB_ID)
    if not isinstance(job, dict):
        raise AssertionError(
            f"required job {JOB_ID!r} is missing from gates.yml"
        )

    if job.get("name") != JOB_NAME:
        raise AssertionError(
            f"display name must remain exactly {JOB_NAME!r}"
        )

    if "paths" in job or "paths-ignore" in job:
        raise AssertionError("schema job must not have path filters")

    steps = job.get("steps")
    if not isinstance(steps, list):
        raise AssertionError("schema job steps must be a sequence")

    names = [
        step.get("name")
        for step in steps
        if isinstance(step, dict)
    ]

    before = "Test the stage-2 proposal applier"
    after = "Enforce manifest schema and legacy ratchet"

    if names.count(before) != 1:
        raise AssertionError(f"expected exactly one step named {before!r}")
    if names.count(after) != 1:
        raise AssertionError(f"expected exactly one step named {after!r}")

    if names.index(before) >= names.index(after):
        raise AssertionError("proposal applier must precede schema enforcement")


class TestWorkItemManifestSchemaWorkflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        gates_doc = load_workflow(WORKFLOW_PATH.read_text(encoding="utf-8"))
        pr_gate_doc = load_workflow((REPO_ROOT / ".github" / "workflows" / "pr-gate.yml").read_text(encoding="utf-8"))
        # Active pull_request/merge_group/push triggers are consolidated in pr-gate.yml.
        gates_doc["on"] = pr_gate_doc["on"]
        cls.source = yaml.safe_dump(gates_doc, sort_keys=False)

    def test_current_workflow_is_valid(self):
        validate_workflow(self.source)

    def test_job_removal_is_rejected(self):
        mutated = self.source.replace(
            "  work-item-manifest-schema:\n",
            "  removed-schema-job:\n",
            1,
        )
        with self.assertRaises(AssertionError):
            validate_workflow(mutated)

    def test_job_id_rename_is_rejected(self):
        mutated = self.source.replace(
            "  work-item-manifest-schema:\n",
            "  renamed-schema-job:\n",
            1,
        )
        with self.assertRaises(AssertionError):
            validate_workflow(mutated)

    def test_display_name_change_is_rejected(self):
        mutated = self.source.replace(
            JOB_NAME,
            "Work Item manifest schema",
            1,
        )
        with self.assertRaises(AssertionError):
            validate_workflow(mutated)

    def test_missing_merge_group_is_rejected(self):
        without_mg = load_workflow(self.source)
        del without_mg["on"]["merge_group"]
        mutated = yaml.safe_dump(without_mg, sort_keys=False)
        with self.assertRaises(AssertionError):
            validate_workflow(mutated)

    def test_missing_push_main_is_rejected(self):
        without_push = load_workflow(self.source)
        del without_push["on"]["push"]

        without_push_source = yaml.safe_dump(
            without_push,
            sort_keys=False,
        )

        push_without_main = load_workflow(self.source)
        push_without_main["on"]["push"]["branches"] = ["release/*"]

        push_without_main_source = yaml.safe_dump(
            push_without_main,
            sort_keys=False,
        )

        with self.subTest("missing push event"):
            with self.assertRaises(AssertionError):
                validate_workflow(without_push_source)

        with self.subTest("push does not target main"):
            with self.assertRaises(AssertionError):
                validate_workflow(push_without_main_source)

    def test_workflow_path_filter_is_rejected(self):
        with_paths = load_workflow(self.source)
        with_paths["on"]["pull_request"]["paths"] = ["scripts/**"]
        mutated = yaml.safe_dump(with_paths, sort_keys=False)
        with self.assertRaises(AssertionError):
            validate_workflow(mutated)

    def test_job_path_filter_is_rejected(self):
        mutated = self.source.replace(
            "  work-item-manifest-schema:\n"
            "    name: Work Item manifest schema (read-only baseline)\n",
            "  work-item-manifest-schema:\n"
            "    name: Work Item manifest schema (read-only baseline)\n"
            "    paths: ['14-ai-development/**']\n",
            1,
        )
        with self.assertRaises(AssertionError):
            validate_workflow(mutated)

    def test_job_moved_out_of_gates_is_rejected(self):
        mutated = self.source.replace(
            "  work-item-manifest-schema:\n",
            "  work-item-manifest-schema-moved:\n",
            1,
        )
        with self.assertRaises(AssertionError):
            validate_workflow(mutated)


if __name__ == "__main__":
    unittest.main()
