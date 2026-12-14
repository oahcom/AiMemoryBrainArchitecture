"""Parser, field rules, canonical resolver, and repository-wide rules self-checks."""

from __future__ import annotations

import ast
import errno
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from .common import (
    ALLOWED_SKIPS,
    APPROVED,
    BASE,
    CANONICAL,
    ENFORCED_ROOTS,
    EXPECTED_AGGREGATE,
    FILE,
    GOVERNED_FILES,
    NO_AUTHORITATIVE_SOURCE,
    ParseError,
    REGISTRY_VERSION,
    REPO_ROOT,
    RESULTS,
    RESULTS_BY_NAME,
    SCRIPTS_DIR,
    SKIPPED,
    SUITE_DIR,
    UNEXPECTED_SKIPS,
    _create_symlink_or_skip,
    _git,
    _is_symlink_unavailable_error,
    _repo,
    body_hash,
    capture_gate,
    check_document,
    doc,
    evidence_yaml,
    expect,
    expect_gate,
    gate_main,
    gate_roots,
    governed_files,
    parse_yaml_subset,
    prompt_snapshot,
    read_metadata,
    record,
    registry_text,
    rel_path,
    resolve_canonical,
    run_gate,
    skip,
    steward_baseline_errors,
)

# --------------------------------------------------------------------------
# 1. Parser: anything outside the subset must fail (P0-1)
# --------------------------------------------------------------------------

PARSER_REJECTS = {
    "line with no colon": BASE + "\n  this is not valid mapping syntax",
    "duplicate key": BASE + "\n  role: reference",
    "block scalar": BASE + "\n  description: |\n    two lines",
    "flow sequence with content": BASE + "\n  tags: [a, b]",
    "anchor": BASE + "\n  role: &anchor design-specification",
    "tab indentation": BASE.replace("  role:", "\trole:"),
    "sequence item inside mapping": BASE + "\n  - orphan",
    "mapping inside sequence": """
  domain: architecture
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
    usage_status: Active
    modification_status: Unchanged
    evidence_reference:
      - reason: nope
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
""",
    "unterminated double quote": BASE.replace(
        "role: design-specification", 'role: "design-specification'
    ),
    "dedent inside the block": BASE + "\nlower_indent: true",
    "metadata as scalar": "---\ndocument_metadata: nope\n---\n\n# T\n",
    "empty block": "---\ndocument_metadata:\n---\n\n# T\n",
    "unclosed frontmatter": "---\ndocument_metadata:\n" + BASE + "\n# T\n",
    "unescaped single quote": BASE.replace(
        "role: design-specification", "role: 'Architecture's governance'"
    ),
    "no space after colon": BASE.replace(
        "role: design-specification", "role:design-specification"
    ),
    "unknown key under supersession": BASE.replace(
        "    approval:\n      decision_status: Draft",
        "    supersession:\n      supersedes: []\n      unauthorized_field: true\n"
        "    approval:\n      decision_status: Draft",
    ),
    "lifecycle is a string": BASE.replace(
        "  lifecycle:\n    approval:\n      decision_status: Draft\n"
        "    evidence_verification:\n      verification_status: Unverified\n"
        "    usage_status: Active\n    modification_status: Unchanged",
        "  lifecycle: unexpected-string",
    ),
}


def run_parser() -> None:
    print("parser (fail-closed)")
    for name, text in PARSER_REJECTS.items():
        expect(f"rejects {name}",
               text if text.startswith("---") else doc(text),
               "DM-02" if "unknown key" in name else "DM-01")
    quoted = BASE.replace(
        "role: design-specification",
        'role: design-specification\n  evidence: "a \\"quoted\\" # not a comment"',
    )
    meta = read_metadata(doc(quoted))
    record(
        'quoted "#" survives comment stripping',
        (meta or {}).get("evidence") == 'a "quoted" # not a comment',
        f"  got {(meta or {}).get('evidence')!r}",
    )
    expect("baseline conforms", doc(BASE), expect_clean=True)
    try:
        parse_yaml_subset("- a\n- b\n")
    except ParseError as exc:
        record(
            "T90 parse_yaml_subset rejects a top-level sequence",
            str(exc) == "top level must be a mapping",
            f"unexpected ParseError message: {exc}",
        )
    except Exception as exc:
        record(
            "T90 parse_yaml_subset rejects a top-level sequence",
            False,
            f"expected ParseError, got {type(exc).__name__}: {exc}",
        )
    else:
        record(
            "T90 parse_yaml_subset rejects a top-level sequence",
            False,
            "expected ParseError for a top-level sequence, but parser returned",
        )


# --------------------------------------------------------------------------
# 2. Field rules
# --------------------------------------------------------------------------

def run_fields() -> None:
    print("field rules")
    expect("bad domain rejected", doc(BASE.replace("architecture", "misc")), "DM-02")
    # P0-01: a non-scalar must be an error, not an unhashable-type crash.
    expect(
        "list-valued domain is a DM-01 error",
        doc(BASE.replace(
            "  domain: architecture", "  domain: []"
        )),
        msg="DM-01 domain must be a scalar, got list",
    )
    expect(
        "approval as a scalar is a DM-01 error",
        doc(BASE.replace(
            "    approval:\n      decision_status: Draft\n", "    approval: 5\n"
        )),
        msg="DM-01 lifecycle.approval must be a mapping, got str",
    )
    # P1-01: an empty shell must not pass just because the keys are present.
    expect("empty lifecycle/authority shell rejected", doc("""
  domain: architecture
  role: design-specification
  lifecycle:
    approval:
  authority:
"""), "DM-01")
    expect("unknown key rejected", doc(BASE + "\n  lifecycle_status: Active"), "unknown key")
    expect("Approved without version rejected", doc(APPROVED.replace(
        '      approved_version:\n        scheme: git\n        value: "deadbeef"\n', ""
    )), "DM-03")
    expect("narrow approval scope rejected", doc(APPROVED.replace(
        "type: Full-document", "type: Selected-sections"
    )), "DM-03")
    expect(
        "Approved without approval_applicability rejected",
        doc(APPROVED.replace(
            "      approval_applicability: Applicable-To-Current-Version\n",
            "",
        )),
        msg="DM-03 Approved requires approval.approval_applicability",
    )
    expect(
        "Approved without approval_scope.type rejected",
        doc(APPROVED.replace(
            "        type: Full-document\n",
            "",
        )),
        msg="DM-03 Approved requires approval.approval_scope.type",
    )
    expect(
        "Canonical without canonical_scope rejected",
        doc(CANONICAL.replace(
            '    canonical_scope: "Architecture: data model design"\n',
            "",
        )),
        msg="DM-06 Canonical requires authority.canonical_scope",
    )
    expect("Revoked without decision id rejected", doc(BASE.replace(
        "decision_status: Draft", "decision_status: Revoked\n      revocation: null"
    )), "DM-04")
    expect("Archived without reason rejected", doc(BASE.replace(
        "usage_status: Active",
        'usage_status: Archived\n    archival:\n      archived_date: "2026-01-01"',
    )), "DM-05")
    expect("unnormalized scope id rejected", doc(CANONICAL.replace(
        "architecture/data-model-design", "Architecture Data Model"
    )), "DM-06")
    expect("scope prefix must equal domain", doc(CANONICAL.replace(
        "architecture/data-model-design", "protocol/data-model-design"
    )), "DM-06")
    expect("Canonical without keywords rejected", doc(CANONICAL.replace(
        "    canonical_scope_keywords:\n      - data-model\n      - entity\n", ""
    )), "DM-06")
    expect("nested hand-written superseded_by rejected", doc(BASE.replace(
        "    approval:\n      decision_status: Draft",
        "    supersession:\n      superseded_by:\n        - docs/x.md\n"
        "    approval:\n      decision_status: Draft",
    )), "DM-08")
    expect("conflict state must not be Canonical", doc(CANONICAL.replace(
        "canonical_conflict_status: None", "canonical_conflict_status: Under-Review"
    )), "DM-11")
    expect("Resolved requires a record", doc(CANONICAL.replace(
        "canonical_conflict_status: None", "canonical_conflict_status: Resolved"
    )), "DM-11")
    expect("generated artifact must not be Normative", (
        "---\ndocument_metadata:" + CANONICAL + "---\n\n"
        "<!-- GENERATED FILE - DO NOT EDIT -->\n# Inventory\n"
    ), "DM-09")
    expect("Canonical conforms", doc(CANONICAL), expect_clean=True)


# --------------------------------------------------------------------------
# 3. A2 resolver: never guesses
# --------------------------------------------------------------------------

def run_resolver() -> None:
    print("resolve_canonical")

    scope_id = "architecture/data-model-design"

    def fresh() -> dict:
        return read_metadata(doc(CANONICAL))

    def resolved_meta(selected: str = "a.md") -> dict:
        meta = fresh()
        authority = meta["authority"]
        authority["canonical_conflict_status"] = "Resolved"
        authority["canonical_conflict_resolution"] = {
            "resolution_decision_id": "GOV-CONF-2026-002",
            "resolved_date": "2026-05-10",
            "selected_document": selected,
            # Empty on purpose: this is the policy's own section 5.1 example.
            "resolution_evidence": [],
        }
        return meta

    def resolves_to_nothing(docs: dict, target_scope: str) -> bool:
        try:
            return (
                resolve_canonical(docs, target_scope)
                == NO_AUTHORITATIVE_SOURCE
            )
        except Exception:
            return False

    # 1. No conflict record: the unique Canonical resolves.
    one = {"a.md": fresh()}
    record(
        "unique Canonical without conflict resolves",
        resolve_canonical(one, scope_id) == "a.md",
    )

    # 2. Resolved record selecting the unique Canonical: resolves.
    record(
        "Resolved conflict selecting the unique Canonical resolves",
        resolve_canonical(
            {"a.md": resolved_meta()},
            scope_id,
        ) == "a.md",
    )

    # 3. A selected document outside this scope must fail closed.
    record(
        "Resolved selection outside scope resolves to nothing",
        resolve_canonical(
            {"a.md": resolved_meta("outside.md")},
            scope_id,
        ) == NO_AUTHORITATIVE_SOURCE,
    )

    # 4. A selected member that is not Canonical must fail closed.
    canonical_selecting_candidate = resolved_meta(selected="b.md")

    noncanonical = fresh()
    noncanonical["authority"]["canonical_status"] = "Candidate"

    record(
        "Resolved record selecting an in-scope non-Canonical member resolves to nothing",
        resolves_to_nothing(
            {
                "a.md": canonical_selecting_candidate,
                "b.md": noncanonical,
            },
            scope_id,
        ),
    )

    # 5. Resolved without the resolution block must fail closed.
    missing_block = fresh()
    missing_block["authority"]["canonical_conflict_status"] = "Resolved"
    missing_block["authority"].pop("canonical_conflict_resolution", None)
    record(
        "Resolved without a resolution block resolves to nothing",
        resolves_to_nothing(
            {"a.md": missing_block},
            scope_id,
        ),
    )

    # 6. Under-Review remains unresolved.
    under_review = fresh()
    under_review["authority"]["canonical_conflict_status"] = "Under-Review"
    record(
        "Under-Review resolves to nothing",
        resolve_canonical(
            {"a.md": under_review},
            scope_id,
        ) == NO_AUTHORITATIVE_SOURCE,
    )

    under_review_with_valid_resolution = resolved_meta()
    under_review_with_valid_resolution["authority"][
        "canonical_conflict_status"
    ] = "Under-Review"

    record(
        "Under-Review with a valid resolution block resolves to nothing",
        resolve_canonical(
            {"a.md": under_review_with_valid_resolution},
            scope_id,
        ) == NO_AUTHORITATIVE_SOURCE,
    )

    # 7. Unknown states fail closed. This is a pure resolver test;
    # it intentionally bypasses DM-01 frontmatter enum validation.
    unknown = fresh()
    unknown["authority"]["canonical_conflict_status"] = "Disputed"
    record(
        "unknown conflict state resolves to nothing",
        resolve_canonical(
            {"a.md": unknown},
            scope_id,
        ) == NO_AUTHORITATIVE_SOURCE,
    )

    # 8. No Canonical member must fail closed.
    no_canonical = fresh()
    no_canonical["authority"]["canonical_status"] = "Candidate"

    record(
        "zero Canonical documents resolve to nothing",
        resolves_to_nothing(
            {"a.md": no_canonical},
            scope_id,
        ),
    )

    # 9. Multiple Canonical members must fail closed.
    second_canonical = fresh()

    record(
        "multiple Canonical documents resolve to nothing",
        resolves_to_nothing(
            {"a.md": fresh(), "b.md": second_canonical},
            scope_id,
        ),
    )

    # 10. The policy's own section 5.1 example: a Resolved record carrying
    # `resolution_evidence: []` and selecting the sole Canonical must resolve.
    # Record completeness is DM-11's rule; the resolver only resolves authority.
    record(
        "Resolved with empty evidence selecting the sole Canonical resolves",
        resolve_canonical(
            {"a.md": resolved_meta()},
            scope_id,
        ) == "a.md",
    )

    # 11. A Resolved record cannot make a second Canonical legitimate.
    record(
        "two Canonical members with a Resolved record resolve to nothing",
        resolve_canonical(
            {"a.md": resolved_meta(), "b.md": fresh()},
            scope_id,
        ) == NO_AUTHORITATIVE_SOURCE,
    )

    # 12. A resolution block that is not a mapping must fail closed.
    invalid_resolution = fresh()
    invalid_resolution["authority"]["canonical_conflict_status"] = "Resolved"
    invalid_resolution["authority"]["canonical_conflict_resolution"] = None

    record(
        "Resolved with a non-mapping resolution block resolves to nothing",
        resolves_to_nothing(
            {"a.md": invalid_resolution},
            scope_id,
        ),
    )

    # 13. A resolution naming no document must fail closed.
    missing_selected = resolved_meta()
    missing_selected["authority"]["canonical_conflict_resolution"].pop(
        "selected_document"
    )
    record(
        "Resolved without selected_document resolves to nothing",
        resolve_canonical(
            {"a.md": missing_selected},
            scope_id,
        ) == NO_AUTHORITATIVE_SOURCE,
    )

    # 14. The original unknown-scope guard remains covered.
    record(
        "unknown scope resolves to nothing",
        resolves_to_nothing(one, "architecture/unknown-scope"),
    )


def run_repository_rules() -> None:
    print("repository rules")
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        for name in ("a.md", "b.md"):
            (root / "00-governance" / name).write_text(doc(CANONICAL), encoding="utf-8")
        expect_gate("DM-07 duplicate Canonical scope fails", root, 1)

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / "00-governance" / "a.md").write_text(doc(CANONICAL), encoding="utf-8")
        (root / "00-governance" / "b.md").write_text(
            doc(BASE.replace(
                "canonical_status: Non-Canonical",
                "canonical_status: Non-Canonical\n    bilingual_counterpart:\n"
                '      en: "00-governance/missing.md"',
            )), encoding="utf-8")
        expect_gate("DM-12 missing counterpart fails", root, 1)

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / "00-governance" / "a.md").write_text(doc(BASE.replace(
            "    approval:\n      decision_status: Draft",
            "    supersession:\n      supersedes:\n        - 00-governance/gone.md\n"
            "    approval:\n      decision_status: Draft",
        )), encoding="utf-8")
        expect_gate(
            "DM-13 missing supersedes target fails",
            root,
            1,
            msg=(
                "DM-13 00-governance/a.md: "
                "supersedes target does not exist: 00-governance/gone.md"
            ),
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        for name, other in (("a.md", "b.md"), ("b.md", "a.md")):
            (root / "00-governance" / name).write_text(doc(BASE.replace(
                "    approval:\n      decision_status: Draft",
                f"    supersession:\n      supersedes:\n        - 00-governance/{other}\n"
                "    approval:\n      decision_status: Draft",
            )), encoding="utf-8")
        expect_gate("DM-13 cycle fails", root, 1)

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / "00-governance" / "a.md").write_text(doc(BASE.replace(
            "    approval:\n      decision_status: Draft",
            "    supersession:\n      supersedes: 00-governance/b.md\n"
            "    approval:\n      decision_status: Draft",
        )), encoding="utf-8")
        # A string supersedes is also caught by the schema typing pass
        # (`must be sequence, got str`), so `want=1` alone would pass with this
        # diagnostic deleted. The `msg=` prefix is the binding.
        expect_gate(
            "DM-13 a supersedes value that is a string is refused",
            root, 1,
            msg="DM-13 00-governance/a.md: supersedes must be a list",
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / "00-governance" / "a.md").write_text(doc(BASE), encoding="utf-8")
        (root / "00-governance" / "b.md").write_text("# no metadata\n", encoding="utf-8")
        expect_gate(
            "unclassified is INCOMPLETE, never PASS", root, 2
        )
        expect_gate("--strict rejects unclassified", root, 1, "--strict")
        # The count must balance: every governed file is either classified or
        # backlog. A silent drop in the loop would otherwise only show up as a
        # smaller total that nobody questions.
        record(
            "T21 governed count equals classified plus unclassified",
            len(governed_files(root)) == 3 + len(GOVERNED_FILES),
            f"  governed {len(governed_files(root))}, "
            f"expected {3 + len(GOVERNED_FILES)} (2 written + 1 backlog + "
            f"{len(GOVERNED_FILES)} fixture governed files)",
        )

    # T06 / T07: a Resolved record must select the unique Canonical document.
    resolution = (
        "    canonical_conflict_status: Resolved\n"
        "    canonical_conflict_resolution:\n"
        '      resolution_decision_id: "GOV-CONF-001"\n'
        '      resolved_date: "2026-11-20"\n'
        '      selected_document: "00-governance/a.md"\n'
        "      resolution_evidence: []"
    )
    candidate = BASE.replace(
        "canonical_status: Non-Canonical",
        'canonical_status: Candidate\n'
        '    canonical_scope_id: "architecture/data-model-design"\n'
        + resolution,
    )
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / "00-governance" / "a.md").write_text(doc(candidate), encoding="utf-8")
        expect_gate("T06 Resolved without any Canonical fails", root, 1)

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / "00-governance" / "a.md").write_text(doc(candidate), encoding="utf-8")
        (root / "00-governance" / "b.md").write_text(doc(CANONICAL), encoding="utf-8")
        expect_gate("T07 Resolved selecting a non-Canonical document fails", root, 1)

    # T09 / T10: mirror parity needs a classified, correctly named group.
    def with_block(extra: str) -> str:
        return BASE + "\n  bilingual_counterpart:\n" + extra

    source_block = (
        '    en: "docs/en/a.md"\n'
        '    zh-CN: "docs/zh-CN/a.md"'
    )
    mirror_block = '    source: "00-governance/a.md"'

    def write_group(root: Path, *, source: str | None, mirrors: dict[str, str | None]):
        (root / "docs" / "en").mkdir(parents=True, exist_ok=True)
        (root / "docs" / "zh-CN").mkdir(parents=True, exist_ok=True)
        if source is not None:
            (root / "00-governance" / "a.md").write_text(
                doc(with_block(source)), encoding="utf-8")
        for lang, body in mirrors.items():
            p = root / "docs" / lang / "a.md"
            if body is None:
                p.write_text("---\ntitle: no metadata\n---\n\n# T\n", encoding="utf-8")
            else:
                p.write_text(doc(with_block(body)), encoding="utf-8")

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        write_group(root, source=source_block, mirrors={"en": None, "zh-CN": mirror_block})
        expect_gate("T09 counterpart without metadata fails", root, 1)

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        write_group(root, source=source_block,
                    mirrors={"en": "", "zh-CN": mirror_block})
        expect_gate(
            "T10 counterpart not naming its source fails",
            root,
            1,
            msg=(
                "DM-12 00-governance/a.md <-> docs/en/a.md: "
                "the counterpart does not name 00-governance/a.md as its source"
            ),
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        write_group(
            root,
            source=source_block,
            mirrors={
                "en": '    source: "00-governance/missing.md"',
                "zh-CN": mirror_block,
            },
        )
        expect_gate(
            "DM-12 source not classified as governed fails",
            root,
            1,
            msg=(
                "DM-12 docs/en/a.md: names 00-governance/missing.md "
                "as its source, but that file is not a classified governed document"
            ),
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        write_group(root, source=source_block,
                    mirrors={"en": mirror_block, "zh-CN": mirror_block})
        expect_gate("T12 symmetric source/mirror group conforms", root, 0)

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        # Source lists only en; zh-CN still claims it: a missing third party.
        write_group(root, source='    en: "docs/en/a.md"',
                    mirrors={"en": mirror_block, "zh-CN": mirror_block})
        expect_gate("T13 unlisted third mirror fails", root, 1)

    # T08: the generated marker counts anywhere in the body, not just line 1-8.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        padding = "\n".join(f"line {i}" for i in range(9))
        (root / "00-governance" / "a.md").write_text(
            "---\ndocument_metadata:" + CANONICAL + "---\n\n" + padding
            + "\n<!-- GENERATED FILE - DO NOT EDIT -->\n",
            encoding="utf-8",
        )
        expect_gate("T08 generated marker after line 8 fails", root, 1)
