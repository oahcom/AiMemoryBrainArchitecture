"""Schema/gate agreement and DM-14 scope registry self-checks."""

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

def run_schema_agreement() -> None:
    """T19: the published schema and the gate must accept the same shape.

    The schema file is machine-readable content, parsed with the gate's own
    parser and compared field by field. Both directions matter: a field the
    schema declares but the gate rejects is a documentation lie, and a field or
    enum value the gate accepts but the schema omits is an undocumented state.
    Substring matching would let a value mentioned only in a comment count as
    documented, which is what the previous version of this test did.
    """
    print("schema/gate agreement")
    import check_document_management as gate

    path = REPO_ROOT / gate.SCHEMA_FILE
    record("T19 schema file exists", path.is_file())
    if not path.is_file():
        return
    text = path.read_text(encoding="utf-8")
    try:
        schema = parse_yaml_subset(text)
    except ParseError as exc:
        record("T19 schema parses under the gate's own subset", False, f"  {exc}")
        return
    record("T19 schema parses under the gate's own subset", isinstance(schema, dict))

    fields = schema.get("fields")
    record("T19 schema declares a fields mapping", isinstance(fields, dict))
    if not isinstance(fields, dict):
        return

    gate_shape = {
        "": gate.TOP_KEYS,
        "lifecycle": gate.LIFECYCLE_KEYS,
        "lifecycle.approval": gate.APPROVAL_KEYS,
        "lifecycle.approval.approved_version": gate.VERSION_KEYS,
        "lifecycle.approval.approval_scope": gate.SCOPE_KEYS,
        "lifecycle.approval.revocation": gate.REVOCATION_KEYS,
        "lifecycle.evidence_verification": gate.EVIDENCE_KEYS,
        "lifecycle.supersession": gate.SUPERSESSION_KEYS,
        "lifecycle.archival": gate.ARCHIVAL_KEYS,
        "authority": gate.AUTHORITY_KEYS,
        "authority.canonical_conflict_resolution": gate.RESOLUTION_KEYS,
        "bilingual_counterpart": gate.BILINGUAL_KEYS,
    }
    # `pattern` is deliberately absent: the gate never evaluates it, so allowing
    # it would let the schema publish a constraint nothing enforces. That is the
    # exact failure this test exists to catch, so the vocabulary is the set of
    # keys the gate actually reads.
    constraint_keys = {"kind", "required", "enum", "items", "when", "fields"}
    # The closed set of value kinds. Without this, `kind: completely-unknown-kind`
    # would pass a check that only asks whether `kind` is present.
    KINDS = {"string", "nullable-string", "mapping", "nullable-mapping", "sequence", "boolean"}

    declared: set[str] = set()
    problems: list[str] = []

    def walk(node, prefix: str) -> None:
        if not isinstance(node, dict):
            problems.append(f"{prefix or '<root>'} is not a mapping")
            return
        for key, value in node.items():
            full = f"{prefix}.{key}" if prefix else key
            declared.add(full)
            allowed = gate_shape.get(prefix)
            if allowed is None:
                problems.append(f"{full}: parent {prefix!r} is not a gate node")
            elif key not in allowed:
                problems.append(f"{full}: key not accepted by the gate")
            if not isinstance(value, dict):
                problems.append(f"{full}: constraint is not a mapping")
                continue
            unknown = set(value) - constraint_keys
            if unknown:
                problems.append(f"{full}: unknown constraint keys {sorted(unknown)}")
            if "kind" not in value:
                problems.append(f"{full}: no kind declared")
            elif value["kind"] not in KINDS:
                problems.append(f"{full}: kind {value['kind']!r} is not one of {sorted(KINDS)}")
            if value.get("kind") == "sequence":
                if "items" not in value:
                    problems.append(f"{full}: sequence without items")
                elif value["items"] not in KINDS:
                    problems.append(f"{full}: items {value['items']!r} is not a kind")
            if "required" in value and not isinstance(value["required"], bool):
                problems.append(f"{full}: required is not a boolean")
            if "enum" in value and value.get("kind") != "string":
                problems.append(f"{full}: enum on a non-string kind")
            nested = value.get("fields")
            if nested is not None:
                walk(nested, full)

    walk(fields, "")
    record("T19 every declared field is a field the gate accepts", not problems,
           "  " + "; ".join(problems[:8]))

    missing: list[str] = []
    for prefix, keys in gate_shape.items():
        for key in keys:
            full = f"{prefix}.{key}" if prefix else key
            if full not in declared:
                missing.append(full)
    record("T19 every gate-accepted field is declared in the schema", not missing,
           "  undeclared: " + ", ".join(sorted(missing)[:12]))

    enums = {
        "domain": gate.DOMAINS,
        "role": gate.ROLES,
        "lifecycle.approval.decision_status": gate.DECISION_STATUSES,
        "lifecycle.approval.approved_version.scheme": gate.VERSION_SCHEMES,
        "lifecycle.approval.approval_scope.type": gate.SCOPE_TYPES,
        "lifecycle.approval.approval_applicability": gate.APPLICABILITY,
        "lifecycle.evidence_verification.verification_status": gate.VERIFICATION_STATUSES,
        "lifecycle.usage_status": gate.USAGE_STATUSES,
        "lifecycle.modification_status": gate.MODIFICATION_STATUSES,
        "authority.canonical_status": gate.CANONICAL_STATUSES,
        "authority.canonical_conflict_status": gate.CONFLICT_STATUSES,
        "authority.normative_status": gate.NORMATIVE_STATUSES,
        "bilingual_counterpart.pairing_mode": gate.PAIRING_MODES,
    }

    def node_at(dotted: str):
        """Descend a dotted metadata path through the schema's nested `fields`."""
        node = fields
        for part in dotted.split("."):
            if not isinstance(node, dict):
                return None
            if part in node:
                node = node[part]
            elif isinstance(node.get("fields"), dict) and part in node["fields"]:
                node = node["fields"][part]
            else:
                return None
        return node

    # `when` is declarative: the gate never executes it. That makes it the one
    # key in the schema that can quietly lie -- a condition naming a rule that
    # does not exist reads like enforcement and enforces nothing, which is the
    # same failure `required: true` used to be. It must name a real rule.
    policy = (REPO_ROOT
              / "00-governance/architecture-document-management-policy.md")
    rule_ids = set()
    if policy.is_file():
        rule_ids = set(re.findall(r"^\|\s*(DM-\d+)\s*\|",
                                  policy.read_text(encoding="utf-8"), re.M))
    record("T19 policy rule table is readable", len(rule_ids) >= 10,
           f"  found {sorted(rule_ids)}")

    dangling: list[str] = []
    for name in sorted(declared):
        node = node_at(name)
        when = node.get("when") if isinstance(node, dict) else None
        if when is None:
            continue
        if not isinstance(when, str):
            dangling.append(f"{name}: when is not a string")
            continue
        head = when.split()[0] if when.split() else ""
        if head not in rule_ids:
            dangling.append(f"{name}: when names {head!r}, not a policy rule")
    record("T19 every `when` names a rule that exists in the policy", not dangling,
           "  " + "; ".join(dangling[:6]))

    for where, allowed in enums.items():
        node = node_at(where)
        if not isinstance(node, dict):
            record(f"T19 enum field declared: {where}", False)
            continue
        declared_values = node.get("enum")
        if not isinstance(declared_values, list):
            record(f"T19 enum field has an enum list: {where}", False,
                   f"  got {type(declared_values).__name__}")
            continue
        got = {str(v) for v in declared_values}
        record(f"T19 {where} enum matches the gate exactly", got == set(allowed),
               f"  schema {sorted(got)} vs gate {sorted(allowed)}")

    for leaf in gate.required_fields():
        node = node_at(leaf)
        record(f"T19 required leaf declared and marked required: {leaf}",
               isinstance(node, dict) and node.get("required") is True)

    # No second hand-maintained list may exist: REQUIRED_FIELDS used to be one,
    # and it omitted approval_scope while the schema declared it required.
    record("T19 required leaves come from the schema, not a second list",
           not hasattr(gate, "REQUIRED_FIELDS"),
           "  gate still exposes a hard-coded REQUIRED_FIELDS")

    declared_required = {
        name for name in declared
        if isinstance(node_at(name), dict) and node_at(name).get("required") is True
    }
    record("T19 every required declaration is a leaf the gate checks",
           declared_required == set(gate.required_fields()),
           f"  schema-only {sorted(declared_required - set(gate.required_fields()))}, "
           f"gate-only {sorted(set(gate.required_fields()) - declared_required)}")

    forbidden = schema.get("forbidden")
    record("T19 forbidden list names superseded_by",
           isinstance(forbidden, list)
           and "lifecycle.supersession.superseded_by" in forbidden)
    tpl = (REPO_ROOT
           / "00-governance/templates/document-metadata-template.md")
    record("T19 copy-paste template exists", tpl.is_file())
    if tpl.is_file():
        tpl_text = tpl.read_text(encoding="utf-8")
        record("T19 template carries metadata", isinstance(read_metadata(tpl_text), dict))
        template_errors, _ = check_document(tpl, tpl_text)
        record("T19 template satisfies the gate", not template_errors,
               f"  {template_errors}")

def run_scope_registry() -> None:
    """DM-14: the scan set is the declared set, and nothing is left out.

    The accounting identity proves no file was dropped inside the scan. It is
    silent about a directory the scan never entered, which is the reviewer's
    `15-new-architecture/` counterexample. These cases pin the fix.
    """
    print("DM-14 scope registry")
    governed = ENFORCED_ROOTS

    # A new top-level directory with a governed-looking document must fail:
    # this is the exact counterexample, and the old gate passed it.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / "15-new-architecture").mkdir()
        (root / "15-new-architecture" / "critical-policy.md").write_text(
            doc(BASE), encoding="utf-8"
        )
        expect_gate(
            "T22 unregistered top-level directory fails even when it is empty of rules",
            root, 1,
        )

    # Excluded without a reason is not an exclusion.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / "00-governance" / "document-scope-registry.yaml").write_text(
            registry_text(governed, excluded=("tools",)).replace(
                '  tools:\n    kind: not-documentation\n    reason: "not documentation"\n',
                "  tools:\n    kind: not-documentation\n",
            ),
            encoding="utf-8",
        )
        expect_gate("T23 exclusion without a reason is an error", root, 1)

    # T23a/T23b: the two DM-14 registry-shape sites no case observed (#827 AC-A).
    #
    # Both are shape errors in the registry itself, so each fixture writes one
    # malformed registry and asserts the site's own wording. `want=1` alone
    # would not do: an empty governed list also trips "scope registry and
    # NORMATIVE_ROOTS disagree", and a non-mapping excluded also trips "top-level
    # directories not accounted for", so the run is red either way.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / "00-governance" / "document-scope-registry.yaml").write_text(
            registry_text([]), encoding="utf-8"
        )
        expect_gate(
            "T23a a registry with an empty governed list is refused",
            root, 1,
            msg="DM-14 00-governance/document-scope-registry.yaml must declare a non-empty governed list",
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        base = registry_text(governed)
        # `excluded:` with a sequence value is valid YAML that the gate parses,
        # so the shape check is reached rather than the parser.
        (root / "00-governance" / "document-scope-registry.yaml").write_text(
            re.sub(r"^excluded:\n(?:  .*\n|\n)*", "excluded:\n  - tools\n", base, flags=re.M),
            encoding="utf-8",
        )
        expect_gate(
            "T23b an excluded block that is not a mapping is refused",
            root, 1,
            msg="DM-14 00-governance/document-scope-registry.yaml excluded must be a mapping",
        )

    # Declared scope must equal enforced scope, in both directions.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / "00-governance" / "document-scope-registry.yaml").write_text(
            registry_text(governed + ["16-phantom"]), encoding="utf-8"
        )
        expect_gate(
            "T24 registry naming a root the gate does not scan fails",
            root,
            1,
            msg=(
                "DM-14 00-governance/document-scope-registry.yaml "
                "names directories that do not exist: ['16-phantom']"
            ),
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / "00-governance" / "document-scope-registry.yaml").write_text(
            registry_text(governed[1:]), encoding="utf-8"
        )
        expect_gate("T25 registry omitting a scanned root fails", root, 1)

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        shutil.rmtree(root / "docs" / "en")
        expect_gate(
            "DM-14 missing English mirror directory fails",
            root,
            1,
            msg="DM-14 bilingual mirror directory docs/en is missing",
        )

    # A directory cannot be both governed and excluded.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / "00-governance" / "document-scope-registry.yaml").write_text(
            registry_text(governed, excluded=("tools", "00-governance")),
            encoding="utf-8",
        )
        expect_gate("T26 governed and excluded at once is an error", root, 1)

    # An individually governed file must sit in an excluded directory, and
    # must exist. Otherwise the list is either dead weight or a hidden scope
    # expansion nobody declared.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        for rel in GOVERNED_FILES:
            (root / rel).unlink()
        expect_gate(
            "T38 governed file that does not exist is an error",
            root,
            1,
            msg=(
                f"DM-14 collect_governed: governed file {GOVERNED_FILES[0]} "
                "is not a regular file inside the repository"
            ),
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        # Point the individual entry at a governed root instead.
        import check_document_management as gate_mod
        original = gate_mod.GOVERNED_FILES
        gate_mod.GOVERNED_FILES = ("00-governance/extra.md",)
        (root / "00-governance" / "extra.md").write_text(doc(BASE), encoding="utf-8")
        try:
            expect_gate(
                "T39 governed file inside an already-governed root is an error",
                root,
                1,
                msg=(
                    "DM-14 governed file 00-governance/extra.md "
                    "is already covered by root 00-governance; drop the individual entry"
                ),
            )
        finally:
            gate_mod.GOVERNED_FILES = original

    # The registry's governed_files must equal the gate's, or one of them is a
    # claim the other does not honour.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        (root / "00-governance" / "document-scope-registry.yaml").write_text(
            registry_text(governed, files=()), encoding="utf-8"
        )
        expect_gate("T40 registry omitting a governed file is an error", root, 1)

    from tempfile import TemporaryDirectory

    with TemporaryDirectory() as tmp:
        root = _repo(tmp)
        registry_path = (
            root / "00-governance" / "document-scope-registry.yaml"
        )
        registry_path.write_text("- a\n- b\n", encoding="utf-8")

        expect_gate(
            "T91 top-level sequence scope registry is rejected by parser",
            root,
            1,
            msg=(
                "DM-14 cannot read scope registry "
                "00-governance/document-scope-registry.yaml: "
                "top level must be a mapping"
            ),
        )

    # C1: `categorized_scopes` is a third accounting bucket, not an exemption.
    # Each case below is one way the mechanism could become a place to file
    # documents away: a wrong count, a mirror, a double claim, a field nothing
    # reads, or a reason that restates the number. All of them must be red for
    # their own reason -- asserting the exit code alone would stay green if the
    # diagnostic moved to an unrelated rule.
    def archived(root: Path, count: int = 2) -> None:
        directory = root / "00-governance" / "archived"
        directory.mkdir(exist_ok=True)
        for index in range(count):
            (directory / f"record-{index}.md").write_text(
                "# archived record, deliberately without metadata\n",
                encoding="utf-8",
            )

    def scope(baseline: list[str], **overrides) -> dict:
        node = {
            "baseline": list(baseline),
            "include": ["00-governance/archived/**"],
            "exclude": [],
            "reason": "immutable historical record",
            "reason_zh": "不可变的历史记录",
        }
        node.update(overrides)
        return {"archive": node}

    two = ["00-governance/archived/record-0.md", "00-governance/archived/record-1.md"]

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        archived(root)
        registry_path = root / "00-governance" / "document-scope-registry.yaml"
        registry_path.write_text(
            registry_text(governed, scopes=scope(two)), encoding="utf-8"
        )
        code, output = capture_gate(root)
        # 2 fixture documents + 2 archived records: categorized takes them out
        # of `unclassified`, and the identity still balances.
        record(
            "C1a a registered scope accounts for its documents in the identity",
            code == 0
            and "GOV-DOC-002: 4 governed documents, 2 classified, 2 categorized, "
                "0 unclassified" in output,
            f"  exit {code}, output {output!r}",
        )
        record(
            "C1b the categorized count is printed per scope, not only as a total",
            "categorized archive: 2 document(s)" in output,
            f"  output {output!r}",
        )
        # The bucket is not a waiver: strict still requires real metadata.
        expect_gate(
            "C1c --strict still demands metadata for categorized documents",
            root, 1, "--strict",
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        archived(root)
        (root / "00-governance" / "document-scope-registry.yaml").write_text(
            registry_text(governed, scopes=scope([two[0]])), encoding="utf-8"
        )
        expect_gate(
            "C1d a baseline that is one path behind the disk fails and names it",
            root, 1,
            msg="DM-14 categorized_scopes 'archive' baseline is stale: 1 "
                "document(s) now match (00-governance/archived/record-1.md)",
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        archived(root)
        (root / "00-governance" / "document-scope-registry.yaml").write_text(
            registry_text(governed, scopes=scope([], include=["docs/en/**"])),
            encoding="utf-8",
        )
        expect_gate(
            "C1e a scope may not claim a bilingual mirror",
            root, 1,
            msg="DM-14 categorized_scopes 'archive' include must not name a "
                "bilingual mirror",
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        archived(root)
        scopes = scope(two)
        scopes["everything"] = {
            "baseline": list(two),
            "include": ["00-governance/**"],
            "exclude": [],
            "reason": "second claim",
            "reason_zh": "第二次声明",
        }
        (root / "00-governance" / "document-scope-registry.yaml").write_text(
            registry_text(governed, scopes=scopes), encoding="utf-8"
        )
        expect_gate(
            "C1f two scopes claiming one document is an error naming the path",
            root, 1,
            msg="DM-14 00-governance/archived/record-0.md is claimed by both "
                "'archive' and 'everything'",
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        archived(root)
        (root / "00-governance" / "document-scope-registry.yaml").write_text(
            registry_text(governed, scopes=scope(two)).replace(
                "  archive:\n", "  archive:\n    owner: nobody\n", 1,
            ),
            encoding="utf-8",
        )
        expect_gate(
            "C1g a scope field the gate does not read is refused",
            root, 1,
            msg="DM-14 categorized_scopes 'archive': unknown key 'owner'",
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        archived(root)
        (root / "00-governance" / "document-scope-registry.yaml").write_text(
            registry_text(
                governed, scopes=scope(two, reason="2 documents archived"),
            ),
            encoding="utf-8",
        )
        expect_gate(
            "C1h a scope reason may not restate the count",
            root, 1,
            msg="DM-14 categorized_scopes 'archive' reason restates a document count",
        )

    # C1i/C1j are the two directions of the same mutation. A baseline that
    # cannot be wrong in either direction is not a baseline: it would be a
    # constant. Both assert the *path*, because "1 document differs" is not a
    # finding anyone can act on.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        archived(root)
        (root / "00-governance" / "document-scope-registry.yaml").write_text(
            registry_text(governed, scopes=scope([two[0]])), encoding="utf-8"
        )
        expect_gate(
            "C1i dropping a pinned path reports it as newly matched",
            root, 1,
            msg="DM-14 categorized_scopes 'archive' baseline is stale: 1 "
                "document(s) now match "
                "(00-governance/archived/record-1.md); 0 pinned path(s) no "
                "longer match",
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        archived(root)
        (root / "00-governance" / "document-scope-registry.yaml").write_text(
            registry_text(
                governed, scopes=scope(two + ["00-governance/archived/gone.md"]),
            ),
            encoding="utf-8",
        )
        expect_gate(
            "C1j pinning a path that does not exist reports it as gone",
            root, 1,
            msg="DM-14 categorized_scopes 'archive' baseline is stale: 0 "
                "document(s) now match (none); 1 pinned path(s) no longer "
                "match (00-governance/archived/gone.md)",
        )

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        archived(root)
        registry = root / "00-governance" / "document-scope-registry.yaml"
        registry.write_text(
            registry_text(governed, scopes=scope([two[0]])), encoding="utf-8"
        )
        capture_gate(root, "--pin")
        code, output = capture_gate(root)
        record(
            "C1k --pin re-pins the membership, and the next run is clean",
            code == 0 and "DM-14" not in output
            and "immutable historical record" in registry.read_text(encoding="utf-8"),
            f"  exit {code}, output {output!r}",
        )
