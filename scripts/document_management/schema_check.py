"""Document metadata schema validation."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

from .constants import (  # noqa: E402
    APPLICABILITY,
    APPROVAL_KEYS,
    ARCHIVAL_KEYS,
    AUTHORITY_KEYS,
    BILINGUAL_KEYS,
    CANONICAL_STATUSES,
    COMMIT_RE,
    CONFLICT_STATUSES,
    DECISION_STATUSES,
    DIMENSIONS,
    DOMAINS,
    EVIDENCE_KEYS,
    GENERATED_MARKER,
    GOVERNED_ENTRY,
    KEY_RE,
    LIFECYCLE_KEYS,
    MODIFICATION_STATUSES,
    NORMATIVE_STATUSES,
    PAIRING_MODES,
    RESOLUTION_KEYS,
    REVOCATION_KEYS,
    ROLES,
    SCHEMA_FILE,
    SCHEMA_VERSION,
    SCOPE_ID_RE,
    SCOPE_KEYS,
    SCOPE_TYPES,
    SEQ_MAPPING_RE,
    SUPERSESSION_KEYS,
    TOP_KEYS,
    USAGE_STATUSES,
    VERIFICATION_STATUSES,
    VERSION_KEYS,
    VERSION_SCHEMES,
)
from .yaml_parser import (  # noqa: E402
    ParseError,
    _enum,
    body_text,
    dig,
    parse_yaml_subset,
    read_metadata,
    rel_path,
    unknown_keys,
    walk_keys,
    walk_paths,
)


def _required_in(spec: dict) -> tuple[str, ...]:
    out: list[str] = []
    def walk(node: dict, prefix: str) -> None:
        for name, sub in (node.get("fields") or {}).items():
            if not isinstance(sub, dict):
                continue
            path = f"{prefix}{name}"
            if sub.get("required") is True:
                out.append(path)
            if isinstance(sub.get("fields"), dict):
                walk(sub, path + ".")
    walk(spec, "")
    return tuple(out)


def required_fields(root: Path | None = None) -> tuple[str, ...]:
    """Every leaf path the schema marks required, in document order."""
    return _required_in(schema(root))


KINDS = {
    "string", "nullable-string", "mapping", "nullable-mapping",
    "sequence", "boolean",
}

def _kind_ok(value, kind: str) -> bool:
    if kind == "string":
        # bool is not a string here: YAML `true` parses to bool, and accepting
        # it as a string is how `evidence_reference: [true]` slipped through.
        return isinstance(value, str)
    if kind == "nullable-string":
        return value is None or isinstance(value, str)
    if kind == "mapping":
        return isinstance(value, dict)
    if kind == "nullable-mapping":
        return value is None or isinstance(value, dict)
    if kind == "sequence":
        return isinstance(value, list)
    if kind == "boolean":
        return isinstance(value, bool)
    raise AssertionError(f"unreachable kind {kind!r}")

_SCHEMA: dict[str, dict] = {}

def schema(root: Path | None = None) -> dict:
    """The published metadata contract, parsed by this gate's own reader.

    Loaded from `root`, not from the script's own directory: the contract
    belongs to the repository being checked. Reading it from the script's
    location meant `--root elsewhere` silently validated against this
    repository's schema, so a repository could not ship its own contract and a
    test could not substitute a broken one.

    Fail-closed at three levels, because each one alone is a silent no-op:
      * a missing or unparseable file stops the run;
      * a `fields` node that is not a mapping stops the run;
      * a `fields` node that has lost the four dimensions, or marks fewer than
        five leaves required, stops the run.

    The third check exists because `fields: {}` parses, is a dict, and leaves
    check_kinds() with nothing to check -- every type and required rule would
    quietly pass. A schema that declares nothing must not read as "no rules".
    """
    global _SCHEMA
    base = root if root is not None else Path(__file__).resolve().parents[2]
    path = base / SCHEMA_FILE
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise SystemExit(f"cannot load {SCHEMA_FILE}: {exc}")
    # Keyed on content, not on path. A path key meant the first parse of a root
    # won for the whole process: rewrite that root's schema and every later call
    # still validated against the old contract, so a run could report PASS while
    # proving the previous schema. Content keying also makes the cache correct
    # rather than merely harmless -- the same bytes reuse one parse, changed
    # bytes always reparse.
    key = hashlib.sha256(text.encode("utf-8")).hexdigest()
    if key not in _SCHEMA:
        try:
            loaded = parse_yaml_subset(text)
        except ParseError as exc:
            raise SystemExit(f"cannot load {SCHEMA_FILE}: {exc}")
        # The version is the only statement that gate and contract are the same
        # generation. It was published and never compared, so a schema written
        # for a different rule set loaded silently.
        declared_version = loaded.get("schema_version")
        if str(declared_version) != SCHEMA_VERSION:
            raise SystemExit(
                f"{SCHEMA_FILE} declares schema_version {declared_version!r} "
                f"but this gate implements {SCHEMA_VERSION!r}"
            )
        fields = loaded.get("fields")
        if not isinstance(fields, dict) or not fields:
            raise SystemExit(f"{SCHEMA_FILE} declares no fields mapping")
        missing = DIMENSIONS - set(fields)
        if missing:
            raise SystemExit(
                f"{SCHEMA_FILE} no longer declares {sorted(missing)}; a schema "
                f"without the four dimensions cannot describe a classification"
            )
        unread = check_schema_keys(loaded)
        if unread:
            raise SystemExit(f"{SCHEMA_FILE}: " + "; ".join(unread))
        if len(_required_in(loaded)) < 5:
            raise SystemExit(
                f"{SCHEMA_FILE} marks fewer than 5 leaves required; "
                f"a classification needs at least the four dimensions' states"
            )
        _SCHEMA[key] = loaded
    return _SCHEMA[key]

def check_schema_keys(loaded: dict) -> list[str]:
    """Validate the schema against itself: keys, types, and combinations.

    The eleventh review was right that rejecting unknown key *names* is not the
    same as enforcing the contract. `required: "false"` is a string, and
    `is True` is False for it, so the field was silently optional; `enum:
    architecture` is a string, and iterating it yields characters, so the
    enumeration check compared against letters; `items` on a non-sequence
    describes a constraint nothing applies. All of these use only known keys.

    So every key is typed here, and combinations that cannot mean anything are
    refused. This is the schema-of-schema: the contract has to satisfy its own
    kind of rigour before it can impose any.
    """
    allowed = {"kind", "required", "enum", "items", "fields"}
    problems: list[str] = []

    def walk(node, prefix: str) -> None:
        if not isinstance(node, dict):
            problems.append(f"schema node {prefix or '<root>'} is not a mapping")
            return
        for name, sub in node.items():
            here = f"{prefix}{name}"
            if not isinstance(sub, dict):
                problems.append(f"schema field {here} is not a mapping")
                continue
            unknown = set(sub) - allowed
            if unknown:
                problems.append(
                    f"schema field {here} declares key(s) the gate does not "
                    f"read: {sorted(unknown)}; remove them or implement them"
                )
                continue
            nested = sub.get("fields")
            kind = sub.get("kind")

            # A node with children is a mapping, and saying so is consistent:
            # `kind: mapping` + `fields:` states the same thing twice, which is
            # harmless. `kind: string` + `fields:` is a contradiction -- the
            # node claims to be a scalar while the walk descends into its
            # children -- and the twelfth review's counterexample passed the
            # previous version unchanged because only key names were checked.
            if nested is not None and kind is not None and kind not in (
                "mapping", "nullable-mapping",
            ):
                problems.append(
                    f"schema field {here} declares fields but kind {kind!r}; a "
                    f"node with children can only be a mapping"
                )
                continue

            if nested is not None:
                if not isinstance(nested, dict) or not nested:
                    problems.append(
                        f"schema field {here} declares an empty or non-mapping "
                        f"fields node; a structure must declare its children"
                    )
                else:
                    walk(nested, f"{here}.")

            if kind is not None and kind not in KINDS:
                problems.append(
                    f"schema field {here} declares unknown kind {kind!r}; "
                    f"legal kinds are {sorted(KINDS)}"
                )
                continue

            # `required` must be a real boolean. `required: "false"` is a string,
            # `is True` is False, and the field silently became optional -- the
            # exact class of defect this function exists to stop.
            if "required" in sub and not isinstance(sub["required"], bool):
                problems.append(
                    f"schema field {here} declares required: {sub['required']!r}, "
                    f"which is {type(sub['required']).__name__}, not a boolean"
                )

            # `enum` must be a list of scalars. A bare string iterates as
            # characters, so every value would fail -- loudly but for the wrong
            # reason -- and a mapping is not an enumeration at all.
            if "enum" in sub:
                values = sub["enum"]
                if not isinstance(values, list) or not values:
                    problems.append(
                        f"schema field {here} declares enum as "
                        f"{type(values).__name__}; it must be a non-empty sequence"
                    )
                elif any(isinstance(v, (dict, list)) for v in values):
                    problems.append(
                        f"schema field {here} declares a non-scalar enum value"
                    )
                if kind not in ("string", "nullable-string", "sequence"):
                    problems.append(
                        f"schema field {here} declares enum on kind {kind!r}, "
                        f"which cannot hold an enumerated value"
                    )

            # `items` only means something for a sequence.
            if "items" in sub:
                if kind != "sequence":
                    problems.append(
                        f"schema field {here} declares items on kind {kind!r}; "
                        f"only a sequence has items"
                    )
                elif not isinstance(sub["items"], str):
                    problems.append(
                        f"schema field {here} declares items as "
                        f"{type(sub['items']).__name__}, not a kind name"
                    )
                elif sub["items"] not in KINDS:
                    problems.append(
                        f"schema field {here} declares items: {sub['items']!r}, "
                        f"which is not a kind"
                    )

            # A leaf must say what it is. A node with `fields` is structural and
            # needs no kind; a node without one must have a kind, or the gate
            # has nothing to type-check it against.
            if nested is None and kind is None:
                problems.append(
                    f"schema field {here} declares no kind and no fields; the "
                    f"gate cannot type-check it"
                )

    walk(loaded.get("fields"), "")
    return problems

def check_kinds(
    node, spec: dict, errors: list[str], where: str = "",
    deferred_required: frozenset[str] = frozenset(),
) -> None:
    """Enforce the schema's declared kind for every present field.

    Without this, the schema is a description of the gate rather than a
    constraint on it: two files can agree with each other while the gate
    accepts a type the schema forbids (a null where `mapping` is declared, a
    bool inside a `sequence` of strings). Presence is DM-01's job and enum
    membership is DM-02's; this function only checks types.
    """
    if not isinstance(node, dict):
        return
    for name, sub in (spec.get("fields") or {}).items():
        if not isinstance(sub, dict):
            errors.append(f"DM-01 schema field {where}{name} is not a mapping")
            continue
        kind = sub.get("kind")
        if kind not in KINDS:
            errors.append(f"DM-01 schema field {where}{name} declares unknown kind {kind!r}")
            continue
        if name not in node:
            # `required` is a constraint, not a comment. Skipping absent fields
            # made `approval_scope: required true` unenforceable while
            # REQUIRED_FIELDS never listed it -- the schema and the gate
            # disagreed and neither noticed.
            if sub.get("required") is True and f"{where}{name}" not in deferred_required:
                errors.append(f"DM-01 missing required field: {where}{name}")
            continue
        path = f"{where}{name}"
        value = node[name]
        if not _kind_ok(value, kind):
            errors.append(
                f"DM-01 {path} must be {kind}, got {type(value).__name__}"
            )
            continue
        if isinstance(value, dict):
            check_kinds(value, sub, errors, path + ".", deferred_required)
        elif isinstance(value, list):
            item_kind = sub.get("items")
            if item_kind is not None:
                if item_kind not in KINDS:
                    errors.append(
                        f"DM-01 schema field {path} declares unknown items kind {item_kind!r}"
                    )
                    continue
                for index, item in enumerate(value):
                    if not _kind_ok(item, item_kind):
                        errors.append(
                            f"DM-01 {path}[{index}] must be {item_kind}, "
                            f"got {type(item).__name__}"
                        )

def as_map(node, where: str, errors: list[str]) -> dict:
    """Return node as a mapping, or record a DM-01 type error and return {}.

    Every nested read goes through here so a wrong node type is a diagnosable
    gate error rather than an AttributeError traceback.
    """
    if node is None:
        return {}
    if not isinstance(node, dict):
        errors.append(
            f"DM-01 {where} must be a mapping, got {type(node).__name__}"
        )
        return {}
    return node


def check_document(path: Path, text: str, root: Path | None = None) -> tuple[list[str], dict | None]:
    """Return (errors, metadata). Empty errors means the file conforms.

    `root` selects which repository's schema applies. Callers that pass a
    document from a temp repo must pass that repo's root, otherwise the
    contract checked is this repository's, not the one under test.
    """
    try:
        meta = read_metadata(text)
    except ParseError as exc:
        return [f"DM-01 frontmatter unparseable: {exc}"], None

    if meta is None:
        # Not yet classified. The caller decides whether that is an error
        # (changed file or --strict) or an adoption gap (policy 8).
        return [], None

    errors: list[str] = []

    # DM-01 structure. Presence is checked leaf by leaf: `lifecycle: {approval:
    # {}}` would otherwise satisfy "the dimension exists" while declaring no
    # lifecycle state at all.
    errors += unknown_keys(meta, TOP_KEYS, GOVERNED_ENTRY)
    # Type and presence contract, both from the schema. A null where the schema
    # declares `mapping` is a type error, not merely a missing leaf that DM-03
    # happens to tolerate; an absent field the schema marks required is equally
    # an error, not an optional omission.
    # Steward is schema-required for new/changed documents, while DM-15b tracks
    # the grandfathered classified corpus against its committed census.
    check_kinds(meta, schema(root), errors, deferred_required=frozenset({"steward"}))
    lifecycle = as_map(meta.get("lifecycle"), "lifecycle", errors)
    authority = as_map(meta.get("authority"), "authority", errors)
    errors += unknown_keys(lifecycle, LIFECYCLE_KEYS, "lifecycle")
    errors += unknown_keys(authority, AUTHORITY_KEYS, "authority")
    if "bilingual_counterpart" in meta and meta["bilingual_counterpart"] is not None:
        counterpart_node = as_map(
            meta["bilingual_counterpart"], "bilingual_counterpart", errors
        )
        errors += unknown_keys(counterpart_node, BILINGUAL_KEYS, "bilingual_counterpart")
        if "pairing_mode" in counterpart_node:
            _enum(
                errors,
                counterpart_node.get("pairing_mode"),
                PAIRING_MODES,
                "bilingual_counterpart.pairing_mode",
            )

    # DM-02 closed enumerations.
    domain, role = meta.get("domain"), meta.get("role")
    _enum(errors, domain, DOMAINS, "domain")
    _enum(errors, role, ROLES, "role")
    approval = as_map(lifecycle.get("approval"), "lifecycle.approval", errors)
    errors += unknown_keys(approval, APPROVAL_KEYS, "lifecycle.approval")
    decision = approval.get("decision_status")
    _enum(errors, decision, DECISION_STATUSES, "decision_status")
    usage = lifecycle.get("usage_status")
    _enum(errors, usage, USAGE_STATUSES, "usage_status")
    modification = lifecycle.get("modification_status")
    _enum(errors, modification, MODIFICATION_STATUSES, "modification_status")
    applicability = approval.get("approval_applicability")
    _enum(errors, applicability, APPLICABILITY, "approval_applicability")
    verification_block = as_map(
        lifecycle.get("evidence_verification"), "lifecycle.evidence_verification", errors
    )
    errors += unknown_keys(
        verification_block, EVIDENCE_KEYS, "lifecycle.evidence_verification"
    )
    verification = verification_block.get("verification_status")
    _enum(errors, verification, VERIFICATION_STATUSES, "verification_status")
    canonical = authority.get("canonical_status")
    _enum(errors, canonical, CANONICAL_STATUSES, "canonical_status")
    normative = authority.get("normative_status")
    _enum(errors, normative, NORMATIVE_STATUSES, "normative_status")
    conflict = authority.get("canonical_conflict_status")
    _enum(errors, conflict, CONFLICT_STATUSES, "canonical_conflict_status")
    supersession_block = as_map(
        lifecycle.get("supersession"), "lifecycle.supersession", errors
    )
    errors += unknown_keys(supersession_block, SUPERSESSION_KEYS, "lifecycle.supersession")

    # DM-03 Approved must bind a version and a scope.
    version = as_map(approval.get("approved_version"), "approved_version", errors)
    scope = as_map(approval.get("approval_scope"), "approval_scope", errors)
    errors += unknown_keys(version, VERSION_KEYS, "approved_version")
    _enum(errors, version.get("scheme"), VERSION_SCHEMES, "approved_version.scheme")
    errors += unknown_keys(scope, SCOPE_KEYS, "approval_scope")
    scope_type = scope.get("type")
    if scope_type in {"Selected-sections", "Selected-assets"}:
        # Both were declarable until #833 and neither was ever read: DM-10
        # compares the whole body, so an edit outside the "selected" part still
        # failed (no wider than declared) and a selectable scope was silently a
        # whole-document one (narrower than declared). A value that cannot be
        # honoured is refused by name instead of being reinterpreted.
        errors.append(
            f"DM-03 approval_scope.type {scope_type!r} is not implemented: "
            "DM-10 compares the whole body, so this approval would be silently "
            "narrower than the gate checks. Only 'Full-document' is honoured"
        )
    else:
        _enum(errors, scope_type, SCOPE_TYPES, "approval_scope.type")
    if decision == "Approved":
        if not version.get("value"):
            errors.append("DM-03 Approved requires approval.approved_version.value")
        if not scope_type:
            errors.append("DM-03 Approved requires approval.approval_scope.type")
        if not applicability:
            errors.append("DM-03 Approved requires approval.approval_applicability")

    # DM-04 Revoked must carry a unique revocation decision id.
    revocation = approval.get("revocation")
    if revocation is not None:
        revocation = as_map(revocation, "revocation", errors)
        errors += unknown_keys(revocation, REVOCATION_KEYS, "revocation")
    if decision == "Revoked":
        if not revocation:
            errors.append("DM-04 Revoked requires a revocation block")
        else:
            if not revocation.get("revocation_decision_id"):
                errors.append(
                    "DM-04 Revoked requires revocation.revocation_decision_id"
                )
            if not revocation.get("revoked_date"):
                errors.append("DM-04 Revoked requires revocation.revoked_date")
            if not revocation.get("revocation_reason"):
                errors.append("DM-04 Revoked requires revocation.revocation_reason")

    # DM-05 Archived must record when and why.
    archival = as_map(lifecycle.get("archival"), "archival", errors)
    errors += unknown_keys(archival, ARCHIVAL_KEYS, "archival")
    if usage == "Archived":
        if not archival.get("archived_date"):
            errors.append("DM-05 Archived requires archival.archived_date")
        if not archival.get("archival_reason"):
            errors.append("DM-05 Archived requires archival.archival_reason")

    # DM-06 Canonical must declare a normalised scope consistent with domain.
    if canonical in ("Canonical", "Candidate"):
        scope_id = authority.get("canonical_scope_id")
        if not scope_id:
            errors.append("DM-06 Canonical requires authority.canonical_scope_id")
        elif not SCOPE_ID_RE.match(str(scope_id)):
            errors.append(
                f"DM-06 canonical_scope_id not normalized "
                f"(expect '<domain>/<kebab-case>'): {scope_id!r}"
            )
        elif domain is not None and str(scope_id).split("/")[0] != domain:
            errors.append(
                f"DM-06 canonical_scope_id prefix {str(scope_id).split('/')[0]!r} "
                f"must equal the declared domain {domain!r}"
            )
    if canonical == "Canonical":
        if not authority.get("canonical_scope"):
            errors.append("DM-06 Canonical requires authority.canonical_scope")
        keywords = authority.get("canonical_scope_keywords")
        if not keywords or not isinstance(keywords, list):
            errors.append("DM-06 Canonical requires non-empty canonical_scope_keywords")
        elif any(not isinstance(k, str) or not k.strip() for k in keywords):
            errors.append("DM-06 canonical_scope_keywords entries must be non-empty strings")

    # DM-08 Reverse relation is CI-derived, never hand-written (anywhere).
    # The list comes from the schema's `forbidden:`, which the gate reads. A
    # second hard-coded key here would be a rule declared twice and enforced
    # once: the schema would name one forbidden path and DM-08 would check a
    # different one, and neither would notice.
    for forbidden_path in schema(root).get("forbidden") or []:
        if not isinstance(forbidden_path, str):
            continue
        # The whole path, not its last segment. Matching on the leaf name was a
        # real misreport: `authority.superseded_by` was flagged as
        # `lifecycle.supersession.superseded_by`, so the gate named a location
        # the author had not written. It also merged two declarations that
        # happened to share a leaf, turning a path rule into a global name rule
        # -- a different contract from the one the schema states.
        for where in walk_paths(meta, forbidden_path.split(".")):
            errors.append(
                f"DM-08 {where} is {forbidden_path}: CI-derived, MUST NOT be "
                f"hand-written"
            )

    # DM-11 Conflict state must not double as authority.
    if canonical == "Canonical" and conflict in ("Under-Review",):
        errors.append(
            "DM-11 a document under canonical conflict MUST NOT be Canonical; "
            "set canonical_status: Candidate until the conflict is resolved"
        )
    resolution = authority.get("canonical_conflict_resolution")
    if resolution is not None:
        errors += unknown_keys(resolution, RESOLUTION_KEYS, "canonical_conflict_resolution")
        if not dig(resolution, "resolution_decision_id"):
            errors.append("DM-11 resolution requires resolution_decision_id")
        if not dig(resolution, "selected_document"):
            errors.append("DM-11 resolution requires selected_document")
        if not dig(resolution, "resolved_date"):
            errors.append("DM-11 resolution requires resolved_date")
    if conflict == "Resolved" and not isinstance(resolution, dict):
        errors.append("DM-11 canonical_conflict_status: Resolved requires a resolution block")

    # DM-09 Generated artifacts must not claim authority. Scan the whole body:
    # a marker on line 9 is still a marker.
    if GENERATED_MARKER.search(body_text(text)):
        if normative == "Normative" or canonical == "Canonical":
            errors.append(
                "DM-09 a generated artifact MUST NOT be Normative or Canonical; "
                "the Markdown source is the authority (policy 7)"
            )

    return errors, meta


# A generated artifact MUST carry this HTML comment anywhere in its body. The
# comment form is the protocol: prose that merely says "generated artifacts"
