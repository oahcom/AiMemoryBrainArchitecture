from __future__ import annotations

import copy
import hashlib
import importlib.util
import os
import subprocess
from pathlib import Path

import pytest
import yaml


SCRIPT = (
    Path(__file__).resolve().parent
    / "ci"
    / "apply_manifest_proposals.py"
)
SPEC = importlib.util.spec_from_file_location("apply_manifest_proposals", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
app = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(app)


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def schema() -> dict:
    return {
        "fields": {
            "documentation": {
                "relationship_enum": [
                    "normative",
                    "design",
                    "implementation",
                    "evidence",
                    "reference",
                    "code",
                    "schema",
                ]
            },
            "implementation": {
                "status_enum": [
                    "NOT_STARTED",
                    "IN_PROGRESS",
                    "IMPLEMENTED",
                    "BLOCKED",
                    "NOT_APPLICABLE",
                ]
            },
        }
    }


def make_manifest(root: Path, name: str, objective: str = "Implement the feature") -> tuple[Path, bytes]:
    directory = root / "14-ai-development" / "work-items" / name
    directory.mkdir(parents=True)
    path = directory / "manifest.yaml"
    original = (
        f'work_item_id: {name}\n'
        f'title: "A quoted title"\n'
        f'scope:\n'
        f'  objective: "{objective}"\n'
        f'implementation: {{}}\n'
        f'custom_metadata:\n'
        f'  preserve: "quoted value"\n'
    ).encode("utf-8")
    path.write_bytes(original)
    return path, original


def summary_entry(relative: str, objective: str) -> dict:
    value = objective
    return {
        "finding": {
            "manifest": relative,
            "rule": "implementation.required_key",
            "pointer": "/implementation/summary",
            "category": "OTHER_SCHEMA",
            "message": "implementation.summary is required",
        },
        "status": "PROPOSED",
        "proposed_value": value,
        "operation": {
            "type": "set_nested_key",
            "path": ["implementation", "summary"],
            "value": value,
        },
        "source": {
            "type": "existing_manifest_field",
            "path": "scope.objective",
        },
        "reason": "Copied from scope.objective",
    }


def make_proposal(path: Path, root: Path, entries: list[dict]) -> dict:
    original_bytes = path.read_bytes()
    original = yaml.safe_load(original_bytes)
    proposed = copy.deepcopy(original)

    authorized = {}
    for entry in entries:
        if entry["status"] != "PROPOSED":
            continue
        pointer, value = app.validate_operation(
            entry, original, root, schema()
        )
        authorized[pointer] = value

    for pointer, value in authorized.items():
        app.apply_value(proposed, pointer, value)

    after = app.render_yaml(proposed)
    relative = path.relative_to(root).as_posix()

    return {
        "manifest": relative,
        "before_sha256": digest(original_bytes),
        "proposed_sha256": digest(after),
        "findings": entries,
        # Stage-2 does not use these display-only fields.
        "diff": "",
        "reverse_diff": "",
    }


def make_proposals(root: Path, manifest_entries: list[tuple[Path, list[dict]]]) -> dict:
    return {
        "mode": "stage-1-read-only",
        "files_written": 0,
        "manifests": [
            make_proposal(path, root, entries)
            for path, entries in manifest_entries
        ],
    }


def test_hash_mismatch_fails_entire_batch_before_any_write(tmp_path: Path) -> None:
    root = tmp_path
    first, first_before = make_manifest(root, "AID-TEST-001")
    second, second_before = make_manifest(root, "AID-TEST-002")

    proposals = make_proposals(
        root,
        [
            (first, [summary_entry(first.relative_to(root).as_posix(), "Implement the feature")]),
            (second, [summary_entry(second.relative_to(root).as_posix(), "Implement the feature")]),
        ],
    )

    # Change the second manifest after Stage-1 generated its proposal.
    second.write_bytes(second_before + b"\n# changed after proposal\n")

    with pytest.raises(app.ProposalError, match="before_sha256 mismatch"):
        app.prepare_batch(root, proposals, schema())

    assert first.read_bytes() == first_before
    assert second.read_bytes() != second_before


def test_blocked_findings_are_skipped(tmp_path: Path) -> None:
    root = tmp_path
    path, before = make_manifest(root, "AID-TEST-003")
    relative = path.relative_to(root).as_posix()

    blocked = {
        "finding": {
            "manifest": relative,
            "rule": "top_level.date.required",
            "pointer": "/date",
            "category": "OTHER_SCHEMA",
            "message": "date is required",
        },
        "status": "BLOCKED",
        "proposed_value": None,
        "operation": None,
        "source": None,
        "reason": "No authoritative date source",
    }
    proposals = make_proposals(root, [(path, [blocked])])
    prepared = app.prepare_batch(root, proposals, schema())

    assert prepared[0]["blocked_findings"] == 1
    assert prepared[0]["proposed_findings"] == 0
    assert prepared[0]["changed"] is False

    # A dry-run must not write anything.
    assert path.read_bytes() == before


def test_dry_run_prepares_without_writing(tmp_path: Path) -> None:
    root = tmp_path
    path, before = make_manifest(root, "AID-TEST-004")
    relative = path.relative_to(root).as_posix()

    proposals = make_proposals(
        root,
        [(path, [summary_entry(relative, "Implement the feature")])],
    )
    prepared = app.prepare_batch(root, proposals, schema())

    assert prepared[0]["changed"] is True
    assert path.read_bytes() == before


def test_batch_failure_rolls_back_previously_written_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path
    first, first_before = make_manifest(root, "AID-TEST-005")
    second, second_before = make_manifest(root, "AID-TEST-006")

    proposals = make_proposals(
        root,
        [
            (first, [summary_entry(first.relative_to(root).as_posix(), "Implement the feature")]),
            (second, [summary_entry(second.relative_to(root).as_posix(), "Implement the feature")]),
        ],
    )
    prepared = app.prepare_batch(root, proposals, schema())

    real_write = app.write_file
    calls = 0

    def fail_on_second_write(path: Path, content: bytes) -> None:
        nonlocal calls
        calls += 1
        if calls == 2:
            raise OSError("simulated second-file write failure")
        real_write(path, content)

    monkeypatch.setattr(app, "write_file", fail_on_second_write)

    with pytest.raises(app.ProposalError, match="all written files restored"):
        app.commit_batch(prepared)

    assert first.read_bytes() == first_before
    assert second.read_bytes() == second_before


def test_rollback_failure_reports_the_unrestored_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path
    first, _ = make_manifest(root, "AID-TEST-007")
    second, _ = make_manifest(root, "AID-TEST-008")

    proposals = make_proposals(
        root,
        [
            (first, [summary_entry(first.relative_to(root).as_posix(), "Implement the feature")]),
            (second, [summary_entry(second.relative_to(root).as_posix(), "Implement the feature")]),
        ],
    )
    prepared = app.prepare_batch(root, proposals, schema())

    real_write = app.write_file
    calls = 0

    def fail_on_second_write(path: Path, content: bytes) -> None:
        nonlocal calls
        calls += 1
        if calls == 2:
            raise OSError("simulated write failure")
        real_write(path, content)

    def fail_restore(path: Path, content: bytes) -> None:
        raise OSError("simulated rollback failure")

    monkeypatch.setattr(app, "write_file", fail_on_second_write)
    monkeypatch.setattr(app, "restore_file", fail_restore)

    with pytest.raises(app.RollbackError) as captured:
        app.commit_batch(prepared)

    assert first.relative_to(root).as_posix() in str(captured.value)


def test_post_write_pointer_values_are_verified(tmp_path: Path) -> None:
    root = tmp_path
    path, before = make_manifest(root, "AID-TEST-009")
    relative = path.relative_to(root).as_posix()

    proposals = make_proposals(
        root,
        [(path, [summary_entry(relative, "Implement the feature")])],
    )
    prepared = app.prepare_batch(root, proposals, schema())

    app.commit_batch(prepared)

    committed = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert committed["implementation"]["summary"] == "Implement the feature"
    assert path.read_bytes() != before
    assert digest(path.read_bytes()) == prepared[0]["after_sha256"]


def test_yaml_format_drift_is_allowed_but_other_semantics_are_unchanged(
    tmp_path: Path,
) -> None:
    root = tmp_path
    path, before = make_manifest(root, "AID-TEST-010")
    relative = path.relative_to(root).as_posix()

    proposals = make_proposals(
        root,
        [(path, [summary_entry(relative, "Implement the feature")])],
    )
    prepared = app.prepare_batch(root, proposals, schema())
    candidate = prepared[0]["after_bytes"]

    before_document = yaml.safe_load(before)
    after_document = yaml.safe_load(candidate)

    assert before != candidate  # PyYAML may normalize quoting/formatting.
    assert app.semantic_projection(
        before_document, {"/implementation/summary"}
    ) == app.semantic_projection(
        after_document, {"/implementation/summary"}
    )
    assert app.get_pointer(
        after_document, "/implementation/summary"
    ) == "Implement the feature"

    # Preparing a proposal never changes the source file.
    assert path.read_bytes() == before


def test_conflicting_duplicate_pointer_fails_closed(tmp_path: Path) -> None:
    root = tmp_path
    path, _ = make_manifest(root, "AID-TEST-011")
    relative = path.relative_to(root).as_posix()

    original_bytes = path.read_bytes()
    before_sha256 = digest(original_bytes)

    first = summary_entry(relative, "First proposed summary")
    second = summary_entry(relative, "Conflicting proposed summary")

    # Deliberately bypass make_proposal(): its source validation correctly
    # rejects values that do not equal the current scope.objective.
    # This test targets batch-level conflict detection, which must run
    # before source-specific validation.
    proposals = {
        "mode": "stage-1-read-only",
        "files_written": 0,
        "manifests": [
            {
                "manifest": relative,
                "before_sha256": before_sha256,
                "proposed_sha256": "",
                "findings": [first, second],
                "diff": "",
                "reverse_diff": "",
            }
        ],
    }

    with pytest.raises(
        app.ProposalError,
        match="conflicting PROPOSED values",
    ):
        app.prepare_batch(root, proposals, schema())

    assert path.read_bytes() == original_bytes


def test_merged_status_mapping_is_narrowly_authorized(tmp_path: Path) -> None:
    root = tmp_path
    path, original_bytes = make_manifest(root, "AID-TEST-012")

    original = yaml.safe_load(original_bytes)
    original["implementation"]["status"] = "MERGED"
    original_bytes = app.render_yaml(original)
    path.write_bytes(original_bytes)

    relative = path.relative_to(root).as_posix()

    valid_entry = {
        "finding": {
            "manifest": relative,
            "rule": "implementation.status.enum",
            "pointer": "/implementation/status",
            "category": "OTHER_SCHEMA",
            "message": "implementation.status is outside schema enum",
        },
        "status": "PROPOSED",
        "proposed_value": "IMPLEMENTED",
        "operation": {
            "type": "set_nested_key",
            "path": ["implementation", "status"],
            "value": "IMPLEMENTED",
        },
        "source": {
            "type": "existing_manifest_value",
            "pointer": "/implementation/status",
            "value": "MERGED",
        },
        "reason": (
            "MERGED explicitly records that the implementation was merged. "
            "IMPLEMENTED is the corresponding value in the implementation.status schema enum."
        ),
    }

    # 1. Exact MERGED -> IMPLEMENTED mapping is accepted by the full
    # prepare_batch validation path.
    proposed_document = copy.deepcopy(original)
    app.apply_value(
        proposed_document,
        "/implementation/status",
        "IMPLEMENTED",
    )
    after_bytes = app.render_yaml(proposed_document)

    proposals = {
        "mode": "stage-1-read-only",
        "files_written": 0,
        "manifests": [
            {
                "manifest": relative,
                "before_sha256": digest(original_bytes),
                "proposed_sha256": digest(after_bytes),
                "findings": [valid_entry],
                "diff": "",
                "reverse_diff": "",
            }
        ],
    }

    prepared = app.prepare_batch(root, proposals, schema())

    assert prepared[0]["authorized_pointers"] == [
        "/implementation/status"
    ]
    assert prepared[0]["changed"] is True
    assert path.read_bytes() == original_bytes

    # 2. Same pointer, but a different proposed value, is rejected.
    wrong_value = copy.deepcopy(valid_entry)
    wrong_value["proposed_value"] = "BLOCKED"
    wrong_value["operation"]["value"] = "BLOCKED"

    with pytest.raises(
        app.ProposalError,
        match="unauthorized set_nested_key operation",
    ):
        app.validate_operation(
            wrong_value,
            original,
            root,
            schema(),
        )

    # 3. Same proposed value, but a different pointer and operation path,
    # is rejected.
    wrong_pointer = copy.deepcopy(valid_entry)
    wrong_pointer["finding"]["pointer"] = "/implementation/summary"
    wrong_pointer["operation"]["path"] = [
        "implementation",
        "summary",
    ]

    with pytest.raises(
        app.ProposalError,
        match="unauthorized set_nested_key operation",
    ):
        app.validate_operation(
            wrong_pointer,
            original,
            root,
            schema(),
        )

    # Validation must not modify the original manifest.
    assert path.read_bytes() == original_bytes


def make_status_proposal(
    tmp_path: Path,
    original_bytes: bytes,
    *,
    pointer: str = "/implementation/status",
    value: str = "IMPLEMENTED",
) -> tuple[Path, dict]:
    relative = "manifest.yaml"
    path = tmp_path / relative
    path.write_bytes(original_bytes)

    original = app.load_yaml_bytes(original_bytes, relative)
    proposed = copy.deepcopy(original)
    app.apply_value(proposed, "/implementation/status", value)
    canonical_bytes = app.render_yaml(proposed)

    entry = {
        "status": "PROPOSED",
        "finding": {
            "manifest": relative,
            "rule": "implementation.status.enum",
            "pointer": pointer,
            "category": "enum",
            "message": "implementation status is outside schema enum",
        },
        "proposed_value": value,
        "operation": {
            "type": "set_nested_key",
            "path": ["implementation", "status"],
            "value": value,
        },
        "source": {
            "type": "existing_manifest_value",
            "pointer": "/implementation/status",
            "value": "MERGED",
        },
        "reason": "MERGED maps to IMPLEMENTED",
    }

    item = {
        "manifest": relative,
        "before_sha256": digest(original_bytes),
        "proposed_sha256": digest(canonical_bytes),
        "findings": [entry],
    }
    return path, item


@pytest.mark.parametrize(
    ("status_line", "expected_line"),
    [
        (b"  status: MERGED\n", b"  status: IMPLEMENTED\n"),
        (b"  status: 'MERGED'\n", b"  status: 'IMPLEMENTED'\n"),
        (b'  status: "MERGED"\n', b'  status: "IMPLEMENTED"\n'),
        (
            b"  status: MERGED  # preserve this comment\n",
            b"  status: IMPLEMENTED  # preserve this comment\n",
        ),
        (
            b"  status: MERGED\r\n",
            b"  status: IMPLEMENTED\r\n",
        ),
    ],
)
def test_patch_yaml_scalar_line_preserves_all_other_bytes(
    status_line: bytes,
    expected_line: bytes,
) -> None:
    original = (
        "title: 保留中文标题\n".encode("utf-8")
        + b"implementation:\n"
        + status_line
        + b"custom_metadata:\n"
        + b'  quoted: "keep this formatting"\n'
    )

    expected = original.replace(status_line, expected_line, 1)

    actual = app.patch_yaml_scalar_line(
        original,
        "/implementation/status",
        "MERGED",
        "IMPLEMENTED",
    )

    assert actual == expected
    assert actual.replace(b"IMPLEMENTED", b"MERGED", 1) == original
    assert digest(actual) == digest(expected)


@pytest.mark.parametrize(
    "original",
    [
        (
            b"implementation:\n"
            b"  status: IN_PROGRESS\n"
            b"  status: MERGED\n"
        ),
        (
            b"implementation:\n"
            b"  status_anchor: &status MERGED\n"
            b"  status: *status\n"
        ),
        (
            b"implementation:\n"
            b"  status: |-\n"
            b"    MERGED\n"
        ),
    ],
)
def test_patch_yaml_scalar_line_rejects_ambiguous_yaml(
    original: bytes,
) -> None:
    with pytest.raises(app.ProposalError):
        app.patch_yaml_scalar_line(
            original,
            "/implementation/status",
            "MERGED",
            "IMPLEMENTED",
        )


def test_patch_yaml_scalar_line_rejects_duplicate_implementation_keys() -> None:
    original = (
        b"implementation:\n"
        b"  status: MERGED\n"
        b"implementation:\n"
        b"  status: MERGED\n"
    )

    with pytest.raises(app.ProposalError):
        app.patch_yaml_scalar_line(
            original,
            "/implementation/status",
            "MERGED",
            "IMPLEMENTED",
        )


@pytest.mark.parametrize(
    ("pointer", "expected_current", "replacement"),
    [
        ("/implementation/state", "MERGED", "IMPLEMENTED"),
        ("/implementation/status", "IN_PROGRESS", "IMPLEMENTED"),
        ("/implementation/status", "MERGED", "DONE"),
    ],
)
def test_patch_yaml_scalar_line_rejects_unauthorized_arguments(
    pointer: str,
    expected_current: str,
    replacement: str,
) -> None:
    original = (
        b"implementation:\n"
        b"  status: MERGED\n"
    )

    with pytest.raises(app.ProposalError):
        app.patch_yaml_scalar_line(
            original,
            pointer,
            expected_current,
            replacement,
        )


def test_prepare_manifest_preserves_canonical_hash_and_patches_only_status(
    tmp_path: Path,
) -> None:
    original = (
        "title: 保留中文标题\n".encode("utf-8")
        + b'custom_metadata:\n'
        + b'  quoted: "keep this formatting"\n'
        + b'implementation:\n'
        + b'  status: "MERGED"  # preserve comment\n'
        + b'  existing_note: "do not reformat"\n'
    )

    path, item = make_status_proposal(tmp_path, original)

    # The proposal hash remains the Stage-1 canonical safe_dump() hash.
    parsed_original = app.load_yaml_bytes(original, "manifest.yaml")
    canonical_candidate = copy.deepcopy(parsed_original)
    app.apply_value(
        canonical_candidate,
        "/implementation/status",
        "IMPLEMENTED",
    )
    canonical_bytes = app.render_yaml(canonical_candidate)

    assert item["proposed_sha256"] == digest(canonical_bytes)

    prepared = app.prepare_manifest(tmp_path, item, schema())

    expected = original.replace(
        b'  status: "MERGED"',
        b'  status: "IMPLEMENTED"',
        1,
    )

    assert prepared["before_bytes"] == original
    assert prepared["after_bytes"] == expected
    assert prepared["before_sha256"] == digest(original)
    assert prepared["after_sha256"] == digest(expected)
    assert prepared["after_sha256"] != item["proposed_sha256"]

    # The actual batch writer must write exactly the prepared byte sequence.
    app.commit_batch([prepared])

    written = path.read_bytes()
    assert written == expected
    assert digest(written) == prepared["after_sha256"]

    # Reversing only the authorized scalar restores the exact original bytes.
    assert (
        written.replace(
            b'  status: "IMPLEMENTED"',
            b'  status: "MERGED"',
            1,
        )
        == original
    )


def test_prepare_manifest_rejects_non_merged_current_status(
    tmp_path: Path,
) -> None:
    original = (
        b"implementation:\n"
        b"  status: IN_PROGRESS\n"
    )
    path, item = make_status_proposal(tmp_path, original)

    with pytest.raises(app.ProposalError):
        app.prepare_manifest(tmp_path, item, schema())

    assert path.read_bytes() == original


def test_prepare_manifest_rejects_wrong_pointer(
    tmp_path: Path,
) -> None:
    original = (
        b"implementation:\n"
        b"  status: MERGED\n"
    )
    path, item = make_status_proposal(
        tmp_path,
        original,
        pointer="/implementation/state",
    )

    with pytest.raises(app.ProposalError):
        app.prepare_manifest(tmp_path, item, schema())

    assert path.read_bytes() == original


def test_prepare_manifest_rejects_wrong_replacement(
    tmp_path: Path,
) -> None:
    original = (
        b"implementation:\n"
        b"  status: MERGED\n"
    )
    path, item = make_status_proposal(
        tmp_path,
        original,
        value="DONE",
    )

    with pytest.raises(app.ProposalError):
        app.prepare_manifest(tmp_path, item, schema())

    assert path.read_bytes() == original


BLOCK_MANIFEST = (
    "work_item_id: {name}\n"
    'title: "A quoted title"\n'
    "scope:\n"
    '  objective: "Implement the feature"\n'
    "  tests:\n"
    "    - python -m pytest -q\n"
    "implementation:\n"
    "  status: NOT_STARTED  # keep this comment\n"
    '  branch: "PENDING"\n'
    "\n"
    "custom_metadata:\n"
    '  preserve: "quoted value"\n'
)


def make_block_manifest(root: Path, name: str) -> tuple[Path, bytes]:
    directory = root / "14-ai-development" / "work-items" / name
    directory.mkdir(parents=True)
    path = directory / "manifest.yaml"
    original = BLOCK_MANIFEST.format(name=name).encode("utf-8")
    path.write_bytes(original)
    return path, original


def make_tests_entry(relative: str, value: list[str]) -> dict:
    return {
        "finding": {
            "manifest": relative,
            "rule": "implementation.required_key",
            "pointer": "/implementation/tests",
            "category": "OTHER_SCHEMA",
            "message": "implementation.tests is required",
        },
        "status": "PROPOSED",
        "proposed_value": value,
        "operation": {
            "type": "set_nested_key",
            "path": ["implementation", "tests"],
            "value": value,
        },
        "source": {
            "type": "existing_manifest_field",
            "path": "scope.tests",
        },
        "reason": "Copied from scope.tests",
    }


def test_insert_implementation_key_appends_after_the_last_child() -> None:
    original = BLOCK_MANIFEST.format(name="AID-TEST").encode("utf-8")

    actual = app.insert_implementation_key(
        original, "/implementation/tests", ["python -m pytest -q"],
    )

    expected = original.replace(
        b'  branch: "PENDING"\n',
        b'  branch: "PENDING"\n  tests:\n    - python -m pytest -q\n',
        1,
    )

    assert actual == expected
    assert digest(actual) == digest(expected)

    # Only the new block differs; deleting it restores the original bytes.
    assert actual.replace(
        b'  branch: "PENDING"\n  tests:\n    - python -m pytest -q\n',
        b'  branch: "PENDING"\n',
        1,
    ) == original

    parsed = yaml.safe_load(actual)
    assert parsed["implementation"]["tests"] == ["python -m pytest -q"]
    assert parsed["implementation"]["status"] == "NOT_STARTED"


def test_insert_implementation_key_preserves_crlf() -> None:
    original = (
        b"work_item_id: AID-TEST\r\n"
        b"implementation:\r\n"
        b"  status: NOT_STARTED\r\n"
    )

    actual = app.insert_implementation_key(
        original, "/implementation/summary", "Summary text",
    )

    assert actual.startswith(original)
    assert b"\r\n" not in actual[len(original):]
    assert yaml.safe_load(actual)["implementation"]["summary"] == "Summary text"


def test_insert_implementation_key_rejects_existing_key() -> None:
    original = (
        b"implementation:\n"
        b"  status: NOT_STARTED\n"
        b"  tests:\n"
        b"    - existing\n"
    )

    with pytest.raises(app.ProposalError, match="already present"):
        app.insert_implementation_key(
            original, "/implementation/tests", ["new"],
        )


@pytest.mark.parametrize(
    "pointer",
    [
        "/implementation/status",
        "/documentation",
        "/implementation/branch",
    ],
)
def test_insert_implementation_key_rejects_unauthorized_pointer(
    pointer: str,
) -> None:
    original = b"implementation:\n  status: NOT_STARTED\n"

    with pytest.raises(app.ProposalError, match="does not support pointer"):
        app.insert_implementation_key(original, pointer, "value")


@pytest.mark.parametrize(
    ("original", "message"),
    [
        (b"work_item_id: AID-TEST\n", "no implementation block"),
        (b"implementation: {}\n", "flow mapping"),
        (b"implementation:\n", "not a mapping"),
        (b"implementation: []\n", "not a mapping"),
    ],
)
def test_insert_implementation_key_reports_unavailable_shapes(
    original: bytes,
    message: str,
) -> None:
    with pytest.raises(app.InsertionUnavailable, match=message):
        app.insert_implementation_key(
            original, "/implementation/summary", "Summary text",
        )


def test_prepare_manifest_splices_required_key_without_reformatting(
    tmp_path: Path,
) -> None:
    path, original = make_block_manifest(tmp_path, "AID-TEST-001")
    relative = path.relative_to(tmp_path).as_posix()

    item = make_proposal(
        path, tmp_path, [make_tests_entry(relative, ["python -m pytest -q"])],
    )

    prepared = app.prepare_manifest(tmp_path, item, schema())

    expected = original.replace(
        b'  branch: "PENDING"\n',
        b'  branch: "PENDING"\n  tests:\n    - python -m pytest -q\n',
        1,
    )

    assert prepared["after_bytes"] == expected
    assert prepared["after_sha256"] == digest(expected)
    # The Stage-1 canonical hash still describes the proposal document.
    assert item["proposed_sha256"] == digest(
        app.render_yaml(yaml.safe_load(expected))
    )

    app.commit_batch([prepared])

    written = path.read_bytes()
    assert written == expected
    assert b"# keep this comment" in written
    assert b'preserve: "quoted value"' in written


def test_prepare_manifest_splices_two_required_keys(
    tmp_path: Path,
) -> None:
    path, original = make_block_manifest(tmp_path, "AID-TEST-002")
    relative = path.relative_to(tmp_path).as_posix()

    summary = summary_entry(relative, "Implement the feature")
    item = make_proposal(
        path, tmp_path, [summary, make_tests_entry(relative, ["python -m pytest -q"])],
    )

    prepared = app.prepare_manifest(tmp_path, item, schema())
    after = prepared["after_bytes"]

    parsed = yaml.safe_load(after)
    assert parsed["implementation"]["summary"] == "Implement the feature"
    assert parsed["implementation"]["tests"] == ["python -m pytest -q"]
    assert b"# keep this comment" in after
    assert b'preserve: "quoted value"' in after

    # Only the two new blocks differ; removing them restores the original.
    restored = after.replace(
        b'  branch: "PENDING"\n'
        b"  summary: Implement the feature\n"
        b"  tests:\n"
        b"    - python -m pytest -q\n",
        b'  branch: "PENDING"\n',
        1,
    )
    assert restored == original


def git_repository(
    root: Path,
    relative: str,
    content: bytes,
    stamp: str = "2026-11-27T12:34:56+00:00",
) -> tuple[str, str]:
    """Create a one-commit repository whose single commit added `relative`.

    Returns the commit SHA and the exact `%cI` committer timestamp Git reports,
    because that is the value Stage-1 records and Stage-2 re-verifies.
    """
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)

    environment = dict(
        os.environ,
        GIT_AUTHOR_DATE=stamp,
        GIT_COMMITTER_DATE=stamp,
        GIT_AUTHOR_NAME="test",
        GIT_AUTHOR_EMAIL="test@example.invalid",
        GIT_COMMITTER_NAME="test",
        GIT_COMMITTER_EMAIL="test@example.invalid",
    )

    subprocess.run(["git", "init", "-q", str(root)], check=True, env=environment)
    subprocess.run(
        ["git", "-C", str(root), "add", "--", relative],
        check=True,
        env=environment,
    )
    subprocess.run(
        ["git", "-C", str(root), "commit", "-q", "-m", "add the manifest"],
        check=True,
        env=environment,
    )
    completed = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        check=True,
        env=environment,
    )
    shown = subprocess.run(
        ["git", "-C", str(root), "show", "-s", "--format=%cI", "HEAD"],
        capture_output=True,
        text=True,
        check=True,
        env=environment,
    )
    return completed.stdout.strip(), shown.stdout.strip()


def date_entry(
    relative: str,
    value: str,
    first_add: str,
    timestamp: str = "2026-11-27T12:34:56+00:00",
    utc_date: str | None = None,
) -> dict:
    return {
        "finding": {
            "manifest": relative,
            "rule": "top_level.date.required",
            "pointer": "/date",
            "category": "OTHER_SCHEMA",
            "message": "date is required",
        },
        "status": "PROPOSED",
        "proposed_value": value,
        "operation": {
            "type": "insert_top_level_key",
            "key": "date",
            "value": value,
        },
        "source": {
            "type": "git_first_add_commit",
            "path": relative,
            "first_add_commit": first_add,
            "committer_timestamp": timestamp,
            "utc_date": value if utc_date is None else utc_date,
        },
        "reason": "Derived from the unique first-add commit's committer timestamp.",
    }


def test_insert_top_level_date_uses_first_available_anchor() -> None:
    original = (
        b"work_item_id: AID-TEST-001\n"
        b"title: Test\n"
        b"status: MERGED\n"
        b"repository: oahcom/example\n"
        b"scope:\n"
        b"  objective: keep\n"
    )

    actual = app.insert_top_level_date(original, "2026-11-27")

    assert actual == (
        b"work_item_id: AID-TEST-001\n"
        b"title: Test\n"
        b"status: MERGED\n"
        b'date: "2026-11-27"\n'
        b"repository: oahcom/example\n"
        b"scope:\n"
        b"  objective: keep\n"
    )


def test_insert_top_level_date_appends_after_last_top_level_key() -> None:
    original = (
        b"work_item_id: AID-TEST-002\n"
        b"title: Test\n"
        b"custom_field: preserve\n"
    )

    actual = app.insert_top_level_date(original, "2026-11-27")

    assert actual == original + b'date: "2026-11-27"\n'


def test_insert_top_level_date_terminates_a_file_without_a_trailing_newline() -> None:
    original = b"work_item_id: AID-TEST-002\ntitle: Test"

    actual = app.insert_top_level_date(original, "2026-11-27")

    assert actual == original + b'\ndate: "2026-11-27"\n'


def test_insert_top_level_date_rejects_terminal_block_scalar() -> None:
    original = (
        b"work_item_id: AID-TEST-003\n"
        b"title: Test\n"
        b"custom_note: |-\n"
        b"  preserve this block\n"
    )

    with pytest.raises(app.InsertionUnavailable):
        app.insert_top_level_date(original, "2026-11-27")


def test_insert_top_level_date_rejects_duplicate_top_level_key() -> None:
    original = (
        b"work_item_id: AID-TEST-004\n"
        b"title: First\n"
        b"title: Second\n"
        b"repository: oahcom/example\n"
    )

    with pytest.raises(app.ProposalError, match="duplicate top-level"):
        app.insert_top_level_date(original, "2026-11-27")


def test_insert_top_level_date_rejects_an_existing_date() -> None:
    original = (
        b"work_item_id: AID-TEST-004\n"
        b'date: "2026-01-01"\n'
        b"repository: oahcom/example\n"
    )

    with pytest.raises(app.ProposalError, match="already exists"):
        app.insert_top_level_date(original, "2026-11-27")


@pytest.mark.parametrize("value", [
    "2026-02-29",
    "2026-13-01",
    "2026-1-01",
    "not-a-date",
])
def test_insert_top_level_date_rejects_malformed_date(value: str) -> None:
    with pytest.raises(app.ProposalError):
        app.insert_top_level_date(
            b"work_item_id: AID-TEST-005\nrepository: x\n",
            value,
        )


def test_insert_top_level_date_preserves_surrounding_bytes() -> None:
    original = (
        "# keep comment\n"
        "work_item_id: AID-TEST-006\n"
        'title: "保留中文"\n'
        "custom_note: >-\n"
        "  this block scalar is not at EOF\n"
        "  and must remain untouched\n"
        "repository: oahcom/example\n"
        "custom_metadata:\n"
        '  quoted: "preserve this"\n'
    ).encode("utf-8")

    actual = app.insert_top_level_date(original, "2026-11-27")

    inserted = b'date: "2026-11-27"\n'
    assert actual.count(inserted) == 1
    assert actual.replace(inserted, b"", 1) == original


def test_insert_top_level_date_preserves_crlf() -> None:
    original = (
        b"work_item_id: AID-TEST-007\r\n"
        b"title: Test\r\n"
        b"repository: oahcom/example\r\n"
    )

    actual = app.insert_top_level_date(original, "2026-11-27")

    assert actual == (
        b"work_item_id: AID-TEST-007\r\n"
        b"title: Test\r\n"
        b'date: "2026-11-27"\r\n'
        b"repository: oahcom/example\r\n"
    )


def test_insert_top_level_date_places_the_line_after_non_ascii_bytes() -> None:
    original = (
        "work_item_id: AID-TEST-008\n"
        'title: "中文标题，用于验证字节偏移"\n'
        "repository: oahcom/example\n"
    ).encode("utf-8")

    actual = app.insert_top_level_date(original, "2026-11-27")

    assert actual.decode("utf-8") == (
        "work_item_id: AID-TEST-008\n"
        'title: "中文标题，用于验证字节偏移"\n'
        'date: "2026-11-27"\n'
        "repository: oahcom/example\n"
    )


def test_insert_top_level_date_rejects_a_flow_mapping_root() -> None:
    with pytest.raises(app.InsertionUnavailable):
        app.insert_top_level_date(
            b"{work_item_id: AID-TEST-009, title: Test}\n",
            "2026-11-27",
        )


def test_validate_source_rejects_a_short_sha(tmp_path: Path) -> None:
    relative = "14-ai-development/work-items/AID-TEST-010/manifest.yaml"
    content = b"work_item_id: AID-TEST-010\n"
    sha, _stamp = git_repository(tmp_path, relative, content)

    entry = date_entry(relative, "2026-11-27", sha[:8])

    with pytest.raises(app.ProposalError, match="full 40-hex SHA"):
        app.validate_operation(
            entry, yaml.safe_load(content), tmp_path, schema(),
        )


def test_validate_source_rejects_a_forged_first_add_commit(tmp_path: Path) -> None:
    relative = "14-ai-development/work-items/AID-TEST-011/manifest.yaml"
    content = b"work_item_id: AID-TEST-011\n"
    git_repository(tmp_path, relative, content)

    entry = date_entry(relative, "2026-11-27", "f" * 40)

    with pytest.raises(app.ProposalError, match="does not match the commit"):
        app.validate_operation(
            entry, yaml.safe_load(content), tmp_path, schema(),
        )


def test_validate_source_rejects_a_forged_timestamp(tmp_path: Path) -> None:
    relative = "14-ai-development/work-items/AID-TEST-012/manifest.yaml"
    content = b"work_item_id: AID-TEST-012\n"
    sha, _stamp = git_repository(tmp_path, relative, content)

    entry = date_entry(
        relative,
        "2026-11-27",
        sha,
        timestamp="2026-11-28T00:00:00+00:00",
    )

    with pytest.raises(app.ProposalError, match="committer_timestamp"):
        app.validate_operation(
            entry, yaml.safe_load(content), tmp_path, schema(),
        )


def test_validate_source_rejects_a_forged_utc_date(tmp_path: Path) -> None:
    relative = "14-ai-development/work-items/AID-TEST-013/manifest.yaml"
    content = b"work_item_id: AID-TEST-013\n"
    sha, stamp = git_repository(tmp_path, relative, content)

    entry = date_entry(
        relative, "2026-11-27", sha, stamp, utc_date="2026-11-26",
    )

    with pytest.raises(app.ProposalError, match="utc_date"):
        app.validate_operation(
            entry, yaml.safe_load(content), tmp_path, schema(),
        )


def test_validate_source_rejects_a_manifest_without_an_add_commit(
    tmp_path: Path,
) -> None:
    relative = "14-ai-development/work-items/AID-TEST-014/manifest.yaml"
    git_repository(
        tmp_path,
        "14-ai-development/work-items/AID-TEST-OTHER/manifest.yaml",
        b"work_item_id: AID-TEST-OTHER\n",
    )
    content = b"work_item_id: AID-TEST-014\n"

    entry = date_entry(relative, "2026-11-27", "0" * 40)

    with pytest.raises(app.ProposalError):
        app.validate_operation(
            entry, yaml.safe_load(content), tmp_path, schema(),
        )


def test_validate_source_rejects_a_path_that_differs_from_the_finding(
    tmp_path: Path,
) -> None:
    relative = "14-ai-development/work-items/AID-TEST-015/manifest.yaml"
    content = b"work_item_id: AID-TEST-015\n"
    sha, stamp = git_repository(tmp_path, relative, content)

    entry = date_entry(relative, "2026-11-27", sha, stamp)
    entry["source"]["path"] = "14-ai-development/work-items/OTHER/manifest.yaml"

    with pytest.raises(app.ProposalError, match="source.path"):
        app.validate_operation(
            entry, yaml.safe_load(content), tmp_path, schema(),
        )


def test_validate_source_rejects_an_unauthorized_operation_shape(
    tmp_path: Path,
) -> None:
    relative = "14-ai-development/work-items/AID-TEST-016/manifest.yaml"
    content = b"work_item_id: AID-TEST-016\n"
    sha, stamp = git_repository(tmp_path, relative, content)

    entry = date_entry(relative, "2026-11-27", sha, stamp)
    entry["operation"]["key"] = "evidence"

    with pytest.raises(app.ProposalError, match="unauthorized insert_top_level_key"):
        app.validate_operation(
            entry, yaml.safe_load(content), tmp_path, schema(),
        )


def test_prepare_manifest_splices_date_without_reformatting(
    tmp_path: Path,
) -> None:
    relative = "14-ai-development/work-items/AID-TEST-020/manifest.yaml"
    original = (
        b"# keep this comment\n"
        b"work_item_id: AID-TEST-020\n"
        b"title: Test\n"
        b"repository: oahcom/example\n"
        b"scope:\n"
        b"  objective: keep\n"
    )
    sha, stamp = git_repository(tmp_path, relative, original)

    item = make_proposal(
        tmp_path / relative,
        tmp_path,
        [date_entry(relative, "2026-11-27", sha, stamp)],
    )
    prepared = app.prepare_manifest(tmp_path, item, schema())

    expected = original.replace(
        b"repository: oahcom/example\n",
        b'date: "2026-11-27"\nrepository: oahcom/example\n',
        1,
    )

    assert prepared["after_bytes"] == expected
    assert prepared["after_sha256"] == digest(expected)

    # The Stage-1 canonical hash still describes the proposal document, where
    # `date` is the last key; the splice puts it at the anchor line.
    canonical = yaml.safe_load(original)
    canonical["date"] = "2026-11-27"
    assert item["proposed_sha256"] == digest(app.render_yaml(canonical))

    app.commit_batch([prepared])

    assert (tmp_path / relative).read_bytes() == expected


def test_prepare_manifest_rejects_date_mixed_with_another_operation(
    tmp_path: Path,
) -> None:
    relative = "14-ai-development/work-items/AID-TEST-021/manifest.yaml"
    original = (
        b"work_item_id: AID-TEST-021\n"
        b"title: Test\n"
        b"repository: oahcom/example\n"
        b"scope:\n"
        b"  objective: Implement the feature\n"
        b"implementation: {}\n"
    )
    sha, stamp = git_repository(tmp_path, relative, original)

    item = make_proposal(
        tmp_path / relative,
        tmp_path,
        [
            date_entry(relative, "2026-11-27", sha, stamp),
            summary_entry(relative, "Implement the feature"),
        ],
    )

    with pytest.raises(app.ProposalError, match="must be the only operation"):
        app.prepare_manifest(tmp_path, item, schema())
