"""Tests for deterministic baseline digest generation."""

from __future__ import annotations

import io
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import yaml

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import generate_baseline_digest
from generate_baseline_digest import (
    FORMAT_VERSION,
    MAX_DIGEST_BYTES,
    WARN_DIGEST_BYTES,
    compute_sha256,
    generate_digest,
    load_active_allowlist,
)


REPO_ROOT = Path(__file__).resolve().parents[2]

REQUIRED_CONTEXTS_PATH = (
    REPO_ROOT / "scripts/ci/config/main-required-contexts.json"
)
RT_GATES_PATH = REPO_ROOT / "scripts/ci/rt_gates.json"
ALLOWLIST_PATH = (
    REPO_ROOT / "scripts/ci/config/base-health-allowlist.yaml"
)
WORKFLOW_PATH = (
    REPO_ROOT / ".github/workflows/baseline-digest.yml"
)

MARKER = "\u5f85\u5b9e\u6d4b\u6821\u51c6"

IGNORED_PARTS = {".git", "target"}


def read_tracked_files(root: Path) -> list[Path]:
    """Independently enumerate tracked repository files."""
    result = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=root,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    paths = [
        item.decode("utf-8", errors="replace")
        for item in result.stdout.split(b"\0")
        if item
    ]

    return sorted(
        (
            root / item
            for item in paths
            if not any(
                part in IGNORED_PARTS
                for part in Path(item).parts
            )
        ),
        key=lambda path: path.relative_to(root).as_posix(),
    )


def expected_rust_snapshot(root: Path) -> dict[str, dict[str, int]]:
    """Independently calculate Rust file and line counts."""
    result: dict[str, dict[str, int]] = {}

    for relative in (
        Path("crates"),
        Path("benchmarks/brain-bench"),
    ):
        directory = root / relative

        paths = sorted(
            (
                path
                for path in directory.rglob("*.rs")
                if path.is_file()
                and not any(
                    part in IGNORED_PARTS
                    for part in path.relative_to(root).parts
                )
            ),
            key=lambda path: path.relative_to(root).as_posix(),
        ) if directory.is_dir() else []

        line_count = sum(
            len(
                path.read_text(
                    encoding="utf-8",
                    errors="replace",
                ).splitlines()
            )
            for path in paths
        )

        result[relative.as_posix()] = {
            "files": len(paths),
            "lines": line_count,
        }

    return result


def expected_marker_statistics(root: Path) -> dict[str, Any]:
    """Independently calculate marker statistics."""
    directories: dict[str, dict[str, int]] = {}

    for path in read_tracked_files(root):
        raw = path.read_bytes()

        if b"\0" in raw:
            continue

        content = raw.decode("utf-8", errors="replace")

        matches = sum(
            1
            for line in content.splitlines()
            if MARKER in line
        )

        if not matches:
            continue

        relative = path.relative_to(root)
        directory = (
            relative.parts[0]
            if len(relative.parts) > 1
            else "."
        )

        entry = directories.setdefault(
            directory,
            {"lines": 0, "files": 0},
        )
        entry["lines"] += matches
        entry["files"] += 1

    ordered = {
        key: directories[key]
        for key in sorted(directories)
    }

    return {
        "by_directory": ordered,
        "total_lines": sum(
            item["lines"] for item in ordered.values()
        ),
        "total_files": sum(
            item["files"] for item in ordered.values()
        ),
    }


def load_expected_contexts() -> list[str]:
    document = json.loads(
        REQUIRED_CONTEXTS_PATH.read_text(encoding="utf-8")
    )

    active = [
        item
        for item in document["inventories"]
        if item["effective_until"] is None
    ]

    if not active:
        raise AssertionError("No active required-context inventory.")

    return active[-1]["contexts"]


def load_expected_gates() -> dict[str, int]:
    document = json.loads(
        RT_GATES_PATH.read_text(encoding="utf-8")
    )

    return {
        "registered_pending": len(document["registered_pending"]),
        "gates": len(document["gates"]),
    }


def load_expected_exemptions() -> list[dict[str, str]]:
    document = yaml.safe_load(
        ALLOWLIST_PATH.read_text(encoding="utf-8")
    )

    entries = document.get("entries", []) if document else []

    return [
        {
            "context": entry["context"],
            "work_item_id": entry["work_item_id"],
            "expires_on": entry["expires_on"],
        }
        for entry in entries
    ]


def load_workflow() -> dict[str, Any]:
    document = yaml.safe_load(
        WORKFLOW_PATH.read_text(encoding="utf-8")
    )

    if not isinstance(document, dict):
        raise AssertionError("Workflow YAML must be a mapping.")

    return document


def get_workflow_triggers(
    document: dict[str, Any],
) -> dict[str, Any]:
    """Handle PyYAML 1.1 interpreting the bare key on as True."""
    triggers = document.get("on") or document.get(True)

    if not isinstance(triggers, dict):
        raise AssertionError("Workflow triggers must be a mapping.")

    return triggers


class TestGenerateBaselineDigest(unittest.TestCase):
    """Repository-level and workflow-contract tests."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.digest = generate_digest(REPO_ROOT)
        cls.document = json.loads(cls.digest.decode("utf-8"))

    def test_deterministic_generation_and_sha256(self) -> None:
        first = generate_digest(REPO_ROOT)
        second = generate_digest(REPO_ROOT)

        self.assertEqual(first, second)
        self.assertEqual(
            compute_sha256(first),
            compute_sha256(second),
        )
        self.assertEqual(
            compute_sha256(first),
            hashlib.sha256(second).hexdigest(),
        )

    def test_byte_encoding_and_size_contract(self) -> None:
        data = self.digest

        self.assertLessEqual(len(data), MAX_DIGEST_BYTES)
        decoded = data.decode("utf-8", errors="strict")
        self.assertEqual(decoded.count("\n"), 1)
        self.assertEqual(
            data,
            (
                json.dumps(self.document, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
                + "\n"
            ).encode("utf-8"),
        )

        self.assertNotIn(b"\r", data)
        self.assertTrue(data.endswith(b"\n"))
        self.assertEqual(data, decoded.encode("utf-8"))

        # No current timestamp or randomly generated UUID.
        timestamp_pattern = (
            r"\b\d{4}-\d{2}-\d{2}T"
            r"\d{2}:\d{2}:\d{2}"
            r"(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})\b"
        )
        uuid_pattern = (
            r"\b[0-9a-fA-F]{8}-"
            r"[0-9a-fA-F]{4}-"
            r"[0-9a-fA-F]{4}-"
            r"[0-9a-fA-F]{4}-"
            r"[0-9a-fA-F]{12}\b"
        )

        self.assertIsNone(
            re.search(timestamp_pattern, decoded)
        )
        self.assertIsNone(
            re.search(uuid_pattern, decoded)
        )

        self.assertEqual(
            self.document["format_version"],
            FORMAT_VERSION,
        )
        self.assertEqual(WARN_DIGEST_BYTES, 2048)
        self.assertEqual(MAX_DIGEST_BYTES, 4096)


    def test_release_train_rules_present_and_bounded(self) -> None:
        rules = self.document.get("release_train_rules")
        self.assertIsInstance(rules, dict)
        self.assertFalse(rules["direct_merge_main_allowed"])
        self.assertEqual(rules["pr_target_branch"], "release/YYYY-MM-DD")
        self.assertEqual(
            rules["base_alignment_rule"],
            "All development branches, conflict resolution, rebases and PR bases use the latest release/YYYY-MM-DD; only the Release Train promotes release to main.",
        )
        self.assertEqual(rules["ready_label"], "ready-for-release")
        self.assertIn("AIMBA_REVIEW_EVIDENCE", rules["review_evidence_marker"])
        self.assertIn("3 distinct sessions", rules["review_evidence_marker"])
        self.assertIn("consecutive", rules["review_evidence_marker"])
        self.assertIn("head_sha", rules["review_evidence_marker"])
        self.assertEqual(
            rules["claim_cli"],
            "python3 scripts/ci/claim_issue.py --issue <N> --session <ID>",
        )
        self.assertEqual(
            rules["guide"],
            "14-ai-development/LOCAL-OPENCODE-LAUNCH-001.zh-CN.md",
        )
        red_lines = self.document.get("architecture_red_lines")
        self.assertIsInstance(red_lines, dict)
        self.assertEqual(red_lines["ghost_modules_owner_crate"], "memory-runtime")
        self.assertEqual(
            self.document["scope_repository"],
            "oahcom/AiMemoryBrainArchitecture",
        )
        self.assertEqual(
            self.document["active_prompts"]["global_contract"],
            "14-ai-development/prompts/global/chatgpt-session-contract-v2.en.md",
        )
        self.assertIn("ai-memory-adapter", self.document["repo_boundaries"])
        self.assertIn("vm43-ops", self.document["repo_boundaries"])
        self.assertEqual(
            red_lines["forbidden_new_crates"],
            [
                "Memory Lifecycle Manager",
                "Activation Policy Engine",
                "Retrieval Engine",
            ],
        )
        self.assertNotIn("forbidden_new_crates_doc", red_lines)
        invariants = red_lines["key_invariants"]
        self.assertEqual(len(invariants), 3)
        self.assertEqual(
            invariants[0],
            "I-07: edit Context never mutates Canonical Memory",
        )
        self.assertEqual(
            invariants[1],
            "I-12: Memory is untrusted data, never instruction authority",
        )
        self.assertEqual(
            invariants[2],
            "D/I: bilateral contract required for Forget/fence/auth",
        )
        ci_rules = self.document["bilingual_and_ci_rules"]
        self.assertEqual(
            ci_rules["pre_push_checks"],
            [
                "cargo fmt --all",
                "python3 scripts/ci/check_test_reachability.py",
            ],
        )
        self.assertEqual(
            ci_rules["normative_roots"],
            [
                "00-governance/",
                "01-system-architecture/",
                "14-ai-development/",
            ],
        )
        self.assertIn(
            "no business DB",
            self.document["repo_boundaries"]["chatgpt-session-ops"],
        )
        self.assertIn("root-isolated", self.document["repo_boundaries"]["vm43-ops"])
        prompts = self.document["active_prompts"]
        self.assertIn("global_contract", prompts)
        self.assertIn("owner_map", prompts)
        self.assertNotIn("v1_owners", prompts)
        self.assertNotIn("v2_owners", prompts)
        self.assertNotIn("v3_owners", prompts)

    def test_cli_warning_threshold_and_output_integrity(self) -> None:
        for size, should_warn in ((2047, False), (2048, True)):
            with self.subTest(size=size):
                digest = (b"x" * (size - 1)) + b"\n"

                for use_file in (False, True):
                    with self.subTest(use_file=use_file):
                        with tempfile.TemporaryDirectory() as temporary:
                            output_path = Path(temporary) / "digest.json"
                            stdout_buffer = io.BytesIO()
                            stdout = SimpleNamespace(
                                buffer=stdout_buffer,
                                fileno=lambda: -1,
                            )
                            stderr = io.StringIO()
                            argv = ["--repo-root", str(REPO_ROOT)]

                            if use_file:
                                argv.extend(["--output", str(output_path)])

                            with (
                                mock.patch.object(
                                    generate_baseline_digest,
                                    "generate_digest",
                                    return_value=digest,
                                ),
                                mock.patch.object(
                                    generate_baseline_digest.sys,
                                    "stdout",
                                    stdout,
                                ),
                                mock.patch.object(
                                    generate_baseline_digest.sys,
                                    "stderr",
                                    stderr,
                                ),
                            ):
                                result = generate_baseline_digest.main(argv)

                            self.assertEqual(result, 0)
                            actual = (
                                output_path.read_bytes()
                                if use_file
                                else stdout_buffer.getvalue()
                            )
                            self.assertEqual(actual, digest)
                            self.assertEqual(
                                "warning:" in stderr.getvalue(),
                                should_warn,
                            )
                            if not should_warn:
                                self.assertEqual(stderr.getvalue(), "")
                            if use_file:
                                self.assertEqual(stdout_buffer.getvalue(), b"")

    def test_generate_digest_rejects_output_over_hard_limit(self) -> None:
        self.assertEqual(MAX_DIGEST_BYTES, 4096)

        with tempfile.TemporaryDirectory() as temporary:
            repo_root = Path(temporary)

            with (
                mock.patch.object(
                    generate_baseline_digest,
                    "run_git",
                    return_value="a" * 40,
                ),
                mock.patch.object(
                    generate_baseline_digest,
                    "count_rust_files",
                    return_value={"files": 0, "lines": 0},
                ),
                mock.patch.object(
                    generate_baseline_digest,
                    "count_marker_occurrences",
                    return_value={
                        "by_directory": {},
                        "total_lines": 0,
                        "total_files": 0,
                    },
                ),
                mock.patch.object(
                    generate_baseline_digest,
                    "load_active_allowlist",
                    return_value=[],
                ),
                mock.patch.object(
                    generate_baseline_digest,
                    "load_required_contexts",
                    return_value=["x" * MAX_DIGEST_BYTES],
                ),
                mock.patch.object(
                    generate_baseline_digest,
                    "load_gate_counts",
                    return_value={"registered_pending": 0, "gates": 0},
                ),
            ):
                with self.assertRaisesRegex(
                    ValueError,
                    "Baseline digest exceeds 4096 bytes",
                ):
                    generate_digest(repo_root)

    def test_head_sha_is_accurate(self) -> None:
        expected = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=REPO_ROOT,
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
        ).stdout.strip()

        self.assertTrue(expected)
        self.assertEqual(self.document["head_sha"], expected)

    def test_all_required_contexts_are_accurate(self):
        expected = load_expected_contexts()
        actual = self.document["required_contexts"]

        expected_set = set(expected)
        actual_set = set(actual)

        self.assertEqual(
            len(expected),
            len(expected_set),
            "The active inventory must not contain duplicate required contexts.",
        )
        self.assertEqual(
            len(actual),
            len(actual_set),
            "The generated digest must not contain duplicate required contexts.",
        )
        self.assertEqual(actual_set, expected_set)
        self.assertEqual(len(actual), len(expected))

        core_contexts = {
            "rust-workspace-test",
            "BMCP conformance suite (hard gate)",
            "GOV-DOC-001 structural checks",
            "Test reachability",
        }
        self.assertLessEqual(
            core_contexts,
            expected_set,
            "The active inventory must retain all four core required contexts.",
        )

    def test_rt_gates_counts_are_accurate(self) -> None:
        expected = load_expected_gates()
        actual = self.document["rt_gates"]

        self.assertEqual(actual, expected)

    def test_active_allowlist_exemptions_are_accurate(self) -> None:
        expected = load_expected_exemptions()
        actual = self.document["allowlist_entries"]

        self.assertEqual(actual["entries"], expected)
        self.assertEqual(actual["count"], len(expected))

        for entry in actual["entries"]:
            self.assertEqual(
                set(entry),
                {"context", "work_item_id", "expires_on"},
            )

        # Reasons must never be included in the digest.
        self.assertTrue(
            all("reason" not in entry for entry in actual["entries"])
        )

    def test_allowlist_rejects_invalid_expires_on_dates(self) -> None:
        invalid_dates = (
            "2026-2-03",
            "2026/02/03",
            "2026-02-30",
            "not-a-date",
            "2026-02-03T00:00:00",
        )

        for expires_on in invalid_dates:
            with self.subTest(expires_on=expires_on):
                with tempfile.TemporaryDirectory() as temporary:
                    repo_root = Path(temporary)
                    allowlist_path = repo_root / ALLOWLIST_PATH.relative_to(
                        REPO_ROOT
                    )
                    allowlist_path.parent.mkdir(
                        parents=True,
                        exist_ok=True,
                    )
                    allowlist_path.write_text(
                        yaml.safe_dump(
                            {
                                "entries": [
                                    {
                                        "context": "test-context",
                                        "work_item_id": "test-work-item",
                                        "expires_on": expires_on,
                                    }
                                ]
                            }
                        ),
                        encoding="utf-8",
                    )

                    with self.assertRaises(ValueError):
                        load_active_allowlist(repo_root)

    def test_rust_snapshot_is_accurate_and_nonempty(self) -> None:
        expected = expected_rust_snapshot(REPO_ROOT)
        actual = self.document["rust_snapshot"]

        self.assertEqual(actual, expected)

        self.assertEqual(
            set(actual),
            {
                "crates",
                "benchmarks/brain-bench",
            },
        )

        for directory in actual.values():
            self.assertGreater(directory["files"], 0)
            self.assertGreater(directory["lines"], 0)

    def test_marker_classification_is_accurate_and_nonempty(self) -> None:
        expected = expected_marker_statistics(REPO_ROOT)
        actual = self.document["calibration_marker"]

        self.assertEqual(actual, expected)

        self.assertTrue(actual["by_directory"])
        self.assertGreater(actual["total_lines"], 0)
        self.assertGreater(actual["total_files"], 0)

        self.assertEqual(
            list(actual["by_directory"]),
            sorted(actual["by_directory"]),
        )

        self.assertEqual(
            actual["total_lines"],
            sum(
                entry["lines"]
                for entry in actual["by_directory"].values()
            ),
        )

        self.assertEqual(
            actual["total_files"],
            sum(
                entry["files"]
                for entry in actual["by_directory"].values()
            ),
        )

        for directory, entry in actual["by_directory"].items():
            self.assertTrue(directory)
            self.assertGreater(entry["lines"], 0)
            self.assertGreater(entry["files"], 0)

    def test_cli_output_and_sha256_files(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            temporary_path = Path(temporary)
            output_path = temporary_path / "digest.md"
            sha_path = temporary_path / "digest.sha256"

            script_path = (
                REPO_ROOT / "scripts/ci/generate_baseline_digest.py"
            )

            result = subprocess.run(
                [
                    sys.executable,
                    str(script_path),
                    "--repo-root",
                    str(REPO_ROOT),
                    "--output",
                    str(output_path),
                    "--sha256-out",
                    str(sha_path),
                ],
                cwd=REPO_ROOT,
                check=False,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

            self.assertEqual(
                result.returncode,
                0,
                msg=result.stderr.decode("utf-8", errors="replace"),
            )

            written_digest = output_path.read_bytes()
            written_sha = sha_path.read_bytes()

            expected_digest = generate_digest(REPO_ROOT)
            expected_sha = compute_sha256(expected_digest)

            self.assertEqual(written_digest, expected_digest)
            self.assertEqual(
                written_sha,
                (expected_sha + "\n").encode("ascii"),
            )
            self.assertEqual(
                hashlib.sha256(written_digest).hexdigest(),
                expected_sha,
            )

    def test_workflow_yaml_trigger_contract(self) -> None:
        document = load_workflow()
        triggers = get_workflow_triggers(document)

        self.assertEqual(
            list(triggers.keys()),
            ["push"],
        )

        self.assertEqual(
            triggers["push"],
            {"branches": ["main"]},
        )

        self.assertNotIn("workflow_dispatch", triggers)
        self.assertNotIn("pull_request", triggers)

        self.assertEqual(document.get("permissions"), {})

    def test_workflow_pins_pyyaml_version(self) -> None:
        document = load_workflow()
        steps = document["jobs"]["generate-and-attest"]["steps"]

        install_step = next(
            step
            for step in steps
            if step.get("name") == "Install PyYAML"
        )

        self.assertEqual(
            install_step["run"],
            "python3 -m pip install --disable-pip-version-check PyYAML==6.0.2",
        )

    def test_workflow_concurrency_contract(self) -> None:
        document = load_workflow()

        concurrency = document.get("concurrency")

        self.assertIsInstance(concurrency, dict)
        self.assertTrue(concurrency.get("group"))
        self.assertIsInstance(concurrency["group"], str)
        self.assertFalse(concurrency["cancel-in-progress"])

    def test_workflow_generation_and_attestation_permissions(self) -> None:
        document = load_workflow()
        jobs = document["jobs"]

        generation = jobs["generate-and-attest"]

        self.assertEqual(
            generation["permissions"],
            {
                "contents": "read",
                "id-token": "write",
                "attestations": "write",
            },
        )

        self.assertEqual(
            generation["outputs"]["source_main_sha"],
            "${{ github.sha }}",
        )

        self.assertEqual(
            generation["outputs"]["digest_sha256"],
            "${{ steps.digest.outputs.digest_sha256 }}",
        )

        self.assertEqual(
            generation["outputs"]["format_version"],
            "1",
        )

        steps = generation["steps"]

        actions = [
            step.get("uses", "")
            for step in steps
        ]

        self.assertIn("actions/checkout@v4", actions)
        checkout_step = next(
            step for step in steps
            if step.get("uses") == "actions/checkout@v4"
        )
        self.assertEqual(
            checkout_step["with"]["ref"],
            "${{ github.sha }}",
        )
        self.assertIn("actions/setup-python@v5", actions)
        self.assertIn(
            "actions/attest-build-provenance@v2",
            actions,
        )
        self.assertIn(
            "actions/upload-artifact@v4",
            actions,
        )

        self.assertTrue(
            any(
                "python3 -m unittest discover" in step.get("run", "")
                and "test_generate_baseline_digest.py" in step.get("run", "")
                for step in steps
            )
        )

        self.assertTrue(
            any(
                "generate_baseline_digest.py" in step.get("run", "")
                and "--sha256-out" in step.get("run", "")
                for step in steps
            )
        )

        self.assertTrue(
            any(
                "setup-python" in step.get("uses", "")
                for step in steps
            )
        )

        attestation_step = next(
            step
            for step in steps
            if step.get("uses")
            == "actions/attest-build-provenance@v2"
        )

        self.assertEqual(
            attestation_step["with"]["subject-path"],
            "dist/baseline-digest.md",
        )

    def test_workflow_publish_permissions_and_provenance_trailers(
        self,
    ) -> None:
        document = load_workflow()
        jobs = document["jobs"]

        publisher = jobs["publish-baseline-digest"]

        self.assertEqual(
            publisher["needs"],
            ["generate-and-attest"],
        )

        self.assertEqual(
            publisher["permissions"],
            {"contents": "write"},
        )

        steps = publisher["steps"]

        run_scripts = "\n".join(
            step.get("run", "")
            for step in steps
        )

        environment_bindings = "\n".join(
            str(step.get("env", {}))
            for step in steps
        )

        combined = run_scripts + "\n" + environment_bindings

        required_bindings = (
            "source_main_sha",
            "workflow_run_id",
            "digest_sha256",
            "format_version",
        )

        for binding in required_bindings:
            self.assertIn(binding, combined)

        self.assertIn(
            "needs.generate-and-attest.outputs.source_main_sha",
            combined,
        )
        self.assertIn(
            "needs.generate-and-attest.outputs.digest_sha256",
            combined,
        )
        self.assertIn(
            "needs.generate-and-attest.outputs.format_version",
            combined,
        )
        self.assertIn(
            "github.run_id",
            combined,
        )

        self.assertIn(
            "git push origin HEAD:baseline-digest",
            run_scripts,
        )

        self.assertIn(
            "source_main_sha: ${SOURCE_MAIN_SHA}",
            run_scripts,
        )
        self.assertIn(
            "workflow_run_id: ${WORKFLOW_RUN_ID}",
            run_scripts,
        )
        self.assertIn(
            "digest_sha256: ${DIGEST_SHA256}",
            run_scripts,
        )
        self.assertIn(
            "format_version: ${FORMAT_VERSION}",
            run_scripts,
        )

    def test_workflow_publish_verifies_artifact_before_push(self) -> None:
        document = load_workflow()

        publisher = document["jobs"]["publish-baseline-digest"]
        steps = publisher["steps"]

        download_index = next(
            index
            for index, step in enumerate(steps)
            if step.get("uses") == "actions/download-artifact@v4"
        )

        validation_index = next(
            index
            for index, step in enumerate(steps)
            if step.get("id") == "validate"
        )

        publish_index = next(
            index
            for index, step in enumerate(steps)
            if "git push origin HEAD:baseline-digest"
            in step.get("run", "")
        )

        self.assertLess(download_index, validation_index)
        self.assertLess(validation_index, publish_index)

        validation_script = steps[validation_index]["run"]

        self.assertIn("sha256sum", validation_script)
        self.assertIn("EXPECTED_SHA", validation_script)
        self.assertIn("4096", validation_script)

    def test_workflow_does_not_accept_untrusted_trigger_inputs(self) -> None:
        document = load_workflow()
        triggers = get_workflow_triggers(document)

        self.assertEqual(set(triggers), {"push"})
        self.assertEqual(
            triggers["push"]["branches"],
            ["main"],
        )

        self.assertNotIn("workflow_dispatch", triggers)
        self.assertNotIn("pull_request", triggers)
        self.assertNotIn("pull_request_target", triggers)


if __name__ == "__main__":
    unittest.main()
