"""GOV-DOC-002 evidence implementation."""

from __future__ import annotations

def _hex(value, length: int) -> bool:
    """A lowercase hex digest of exactly `length` characters."""
    return isinstance(value, str) and re.fullmatch(rf"[0-9a-f]{{{length}}}", value) is not None


def _rule_code(error: str) -> str:
    """The rule id an error message is tagged with, or ''.

    Anchored and two digits wide, so a rule id *mentioned* inside a message
    ("DM-15b ... DM-01") is never mistaken for the message's own rule.
    """
    match = re.match(r"^(DM-\d{2})\b", error)
    return match.group(1) if match else ""


def _manifest_pin(text: str, field: str, *, any_indent: bool = False) -> str | None:
    """One `field: value` line from a work-item manifest.

    Deliberately not a YAML parse. Manifests use block scalars, which the
    registry's subset parser refuses, and this gate is not the manifest's
    reader: `scripts/ci/check_manifest_blob_pins.py` parses them, compares the
    bytes, and is where a malformed manifest is already a failure. Here the only
    question is whether the pin this exemption leans on is *declared*, so a
    scalar on its own line is the whole contract. `any_indent` exists for the
    byte count, which some work items declare only inside the `session_evidence`
    record (`executed_prompt_bytes`) and never at the top level.
    """
    prefix = r"^[ \t]*" if any_indent else r"^"
    match = re.search(
        rf"{prefix}{re.escape(field)}:[ \t]*(\S.*?)[ \t]*$", text, re.MULTILINE
    )
    if not match:
        return None
    value = match.group(1).strip()
    if len(value) > 1 and value[0] == value[-1] and value[0] in ("'", '"'):
        value = value[1:-1]
    return value


def evidence_exemptions(root: Path) -> tuple[dict[str, dict], list[str]]:
    """Registered immutable-prompt-evidence exemptions, and every problem.

    Fail-closed in four directions, because each one is a way an exemption list
    turns into a hiding place: an entry the gate cannot validate is an error; an
    entry that names no file is an error; an entry whose sibling manifest does
    not pin that exact path is an error; an unreadable registry is an error, not
    an empty exemption list.

    Returns the granted set only. Nothing is granted by a prefix, a glob or a
    directory -- GAP-27 section 3 measured what a prefix exemption costs.
    """
    path = root / SCOPE_REGISTRY
    try:
        registry = parse_yaml_subset(path.read_text(encoding="utf-8"))
    except (OSError, ParseError) as exc:
        return {}, [f"DM-14 cannot read scope registry {SCOPE_REGISTRY}: {exc}"]

    declared = registry.get("evidence_exemptions")
    if declared is None:
        return {}, []
    if not isinstance(declared, dict):
        return {}, ["DM-14 evidence_exemptions must be a mapping keyed by exact path"]

    granted: dict[str, dict] = {}
    errors: list[str] = []
    for rel, entry in declared.items():
        where = f"evidence_exemptions {rel!r}"
        if not isinstance(entry, dict):
            errors.append(f"DM-14 {where} must be a mapping")
            continue
        unknown = sorted(set(entry) - EVIDENCE_ENTRY_KEYS)
        if unknown:
            # Not ignored: an unknown key is a claim this gate cannot read, and
            # `all_rules: true` must not pass because nobody implemented it.
            errors.append(f"DM-14 {where} declares unknown key(s) {unknown}")
            continue

        rel = str(rel).strip()
        if "\\" in rel or rel.startswith("/") or ".." in rel.split("/"):
            errors.append(
                f"DM-14 {where} must be a normalised repository-relative path"
            )
            continue
        if not rel.startswith(EVIDENCE_PREFIX):
            errors.append(f"DM-14 {where} must sit under {EVIDENCE_PREFIX}")
            continue
        if not EVIDENCE_FILE_RE.match(rel.rsplit("/", 1)[-1]):
            errors.append(
                f"DM-14 {where} must name a prompt-v<N>.md snapshot, not a prefix "
                f"or a glob: one entry, one exact file"
            )
            continue

        kind = entry.get("exemption_kind")
        if kind not in EVIDENCE_EXEMPTION_KINDS:
            errors.append(
                f"DM-14 {where}.exemption_kind must be one of "
                f"{sorted(EVIDENCE_EXEMPTION_KINDS)}, got {kind!r}"
            )
            continue
        codes = entry.get("exempt_rule_codes")
        if not isinstance(codes, list) or set(map(str, codes)) != EVIDENCE_EXEMPT_RULES:
            errors.append(
                f"DM-14 {where}.exempt_rule_codes must be exactly "
                f"{sorted(EVIDENCE_EXEMPT_RULES)}, got {codes!r}"
            )
            continue
        pinned = entry.get("pinned_by")
        if not isinstance(pinned, list) or set(map(str, pinned)) != set(EVIDENCE_PIN_FIELDS):
            errors.append(
                f"DM-14 {where}.pinned_by must be exactly "
                f"{list(EVIDENCE_PIN_FIELDS)}, got {pinned!r}"
            )
            continue
        missing_reason = [
            field for field in ("reason", "reason_zh")
            if not str(entry.get(field) or "").strip()
        ]
        if missing_reason:
            errors.append(
                f"DM-14 {where} has no {missing_reason[0]} (GOV-DOC-001)"
            )
            continue

        target = root / rel
        if not inside_repo(root, rel) or not target.is_file():
            errors.append(
                f"DM-14 {where}.path {rel!r} is not a regular file inside the "
                f"repository (missing, a symlink, or reached through one)"
            )
            continue

        manifest = target.parent / "manifest.yaml"
        try:
            pin_text = manifest.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            errors.append(
                f"DM-14 {where} has no readable sibling manifest.yaml: {exc}"
            )
            continue
        if _manifest_pin(pin_text, "prompt_file") != rel:
            errors.append(
                f"DM-14 {where} sibling manifest does not declare "
                f"prompt_file: {rel!r}; an unpinned snapshot is not evidence"
            )
            continue
        if not _hex(_manifest_pin(pin_text, "prompt_sha256"), 64):
            errors.append(
                f"DM-14 {where} sibling manifest has no valid prompt_sha256"
            )
            continue
        size = _manifest_pin(pin_text, "prompt_bytes")
        if size is None:
            size = _manifest_pin(pin_text, "executed_prompt_bytes", any_indent=True)
        if size is None or not size.isdigit():
            errors.append(
                f"DM-14 {where} sibling manifest has no integer prompt byte count"
            )
            continue
        if not _hex(_manifest_pin(pin_text, "prompt_file_blob_sha"), 40):
            errors.append(
                f"DM-14 {where} sibling manifest has no valid prompt_file_blob_sha"
            )
            continue

        granted[rel] = entry

    return granted, errors


def check_scope_registry(root: Path) -> list[str]:
    """Prove the scan set is the declared set, and that nothing was left out.

    The accounting identity in main() only proves no file was dropped *inside*
    the scan. It is silent about a top-level directory the scan never entered:
    add `15-new-architecture/` with a policy document in it, and
    classified + unclassified == governed still holds while the gate reports a
    clean tree. This function closes that hole by requiring every top-level
    directory to be either governed or excluded with a reason, and by requiring
    the declared governed list to equal the enforced one.

    Three independent comparisons, so no single edit can satisfy it by accident:
      registry.governed  ==  NORMATIVE_ROOTS   (declared == enforced)
      on-disk dirs       ==  governed + excluded (nothing unaccounted for)
      docs/en, docs/zh-CN  governed            (mirrors are always in scope)
    """
    errors: list[str] = []
    path = root / SCOPE_REGISTRY
    try:
        registry = parse_yaml_subset(path.read_text(encoding="utf-8"))
    except (OSError, ParseError) as exc:
        return [f"DM-14 cannot read scope registry {SCOPE_REGISTRY}: {exc}"]

    # A published version that nothing compares is decoration. If the registry
    # is written for another generation, its `backlog:`/`excluded:` semantics
    # may differ, and reading it as current would be a silent misreading.
    declared_registry_version = registry.get("registry_version")
    if str(declared_registry_version) != REGISTRY_VERSION:
        errors.append(
            f"DM-14 {SCOPE_REGISTRY} declares registry_version "
            f"{declared_registry_version!r} but this gate implements "
            f"{REGISTRY_VERSION!r}"
        )

    declared = registry.get("governed")
    if not isinstance(declared, list) or not declared:
        errors.append(f"DM-14 {SCOPE_REGISTRY} must declare a non-empty governed list")
        declared = []
    declared = [str(x).strip("/") for x in declared]

    excluded = registry.get("excluded")
    if excluded is None:
        excluded = {}
    if not isinstance(excluded, dict):
        errors.append(f"DM-14 {SCOPE_REGISTRY} excluded must be a mapping")
        excluded = {}

    backlog = registry.get("backlog")
    if backlog is None:
        backlog = {}
    if not isinstance(backlog, dict):
        errors.append(f"DM-14 {SCOPE_REGISTRY} backlog must be a mapping")
        backlog = {}

    for name, node in backlog.items():
        if not isinstance(node, dict):
            errors.append(f"DM-14 backlog {name!r} must be a mapping with a count")
            continue
        declared_count = _count(node.get("documents"))
        if declared_count is None:
            errors.append(
                f"DM-14 backlog {name!r} must declare `documents` as a "
                f"non-negative integer, got {node.get('documents')!r}"
            )
        if not str(node.get("reason") or "").strip():
            errors.append(f"DM-14 backlog {name!r} has no reason")
        if not str(node.get("reason_zh") or "").strip():
            errors.append(f"DM-14 backlog {name!r} has no reason_zh (GOV-DOC-001)")
        # The count is a machine field; the prose explains, it does not count.
        # Requiring the two to agree would still leave two numbers to keep in
        # step, so the prose is simply not allowed to state one.
        for field in ("reason", "reason_zh"):
            said = COUNT_CLAIM_RE.findall(str(node.get(field) or ""))
            if said:
                errors.append(
                    f"DM-14 backlog {name!r} {field} restates a document count "
                    f"{said}; `documents:` is the only place a count may be "
                    f"stated, so the prose cannot drift from it"
                )

    for name, node in excluded.items():
        if not isinstance(node, dict):
            errors.append(f"DM-14 excluded {name!r} must be a mapping with a reason")
            continue
        kind = node.get("kind")
        if kind not in EXCLUSION_KINDS:
            errors.append(
                f"DM-14 excluded {name!r} must declare kind one of "
                f"{sorted(EXCLUSION_KINDS)}, got {kind!r}"
            )
        if not str(node.get("reason") or "").strip():
            errors.append(f"DM-14 excluded {name!r} has no reason")
        if not str(node.get("reason_zh") or "").strip():
            errors.append(f"DM-14 excluded {name!r} has no reason_zh (GOV-DOC-001)")

    overlap = sorted((set(declared) | set(backlog)) & set(excluded))
    if overlap:
        errors.append(f"DM-14 {overlap} are both governed-or-backlog and excluded")
    both = sorted(set(declared) & set(backlog))
    if both:
        errors.append(f"DM-14 {both} are both governed and backlog; pick one")

    # (1) declared == enforced
    enforced = set(NORMATIVE_ROOTS) - {"docs/en", "docs/zh-CN"}
    if set(declared) != enforced:
        only_declared = sorted(set(declared) - enforced)
        only_enforced = sorted(enforced - set(declared))
        errors.append(
            f"DM-14 scope registry and NORMATIVE_ROOTS disagree; "
            f"declared-only {only_declared}, enforced-only {only_enforced}"
        )

    # (2) every top-level directory is accounted for
    #
    # Hidden directories are included. Excluding them meant `.new-architecture/`
    # was not on disk as far as this check was concerned: not governed, not
    # excluded, not reported, not scanned. A dot is not an exemption.
    #
    # Two structural exceptions, and they are structural rather than declared:
    # `.git` is the version-control store and `target/` is Rust build output.
    # Both exist in some working copies and not others, so a registry entry
    # would assert something about a machine instead of about the repository --
    # a fresh clone would then fail for naming a directory it does not have.
    accounted = set(declared) | set(backlog) | set(excluded) | {"docs/en", "docs/zh-CN"}
    # `Path.is_dir()` follows links, so a symlink to a directory satisfied both
    # "is a directory" and "is a symlink" and was subtracted from the unknown
    # list twice: once as accounted, once as a link. It then also satisfied the
    # `missing` check below, which asks whether every *declared* directory
    # exists -- so pointing `docs` at /tmp/elsewhere made a registry entry true
    # that was false. Enumeration is by `is_dir() and not is_symlink()`: a link
    # is never a directory, for either purpose.
    links = sorted(p.name for p in root.iterdir() if p.is_symlink())
    if links:
        errors.append(
            f"DM-14 symbolic links at the repository root are not governed roots: {links}. "
            f"A symlink makes the governed set depend on a target outside the repository"
        )
    on_disk = {
        p.name for p in root.iterdir()
        if p.is_dir() and not p.is_symlink()
    } - STRUCTURAL_EXCEPTIONS
    unknown = sorted(on_disk - accounted)
    if unknown:
        errors.append(
            f"DM-14 top-level directories not accounted for: {unknown}. "
            f"Add each to {SCOPE_REGISTRY} as governed or excluded-with-reason"
        )
    missing = sorted((set(declared) | set(backlog) | set(excluded)) - on_disk)
    if missing:
        errors.append(
            f"DM-14 {SCOPE_REGISTRY} names directories that do not exist: {missing}"
        )

    # (3) the bilingual mirrors are always governed
    for mirror in ("docs/en", "docs/zh-CN"):
        # `is_dir()` follows links, so a symlinked mirror looked present while
        # the scanner refused to descend into it: the registry would assert the
        # mirror exists and the run would classify nothing from it.
        target = root / mirror
        if target.is_symlink():
            errors.append(
                f"DM-14 bilingual mirror directory {mirror} is a symbolic link; "
                f"a mirror must be real content of this repository"
            )
        elif not target.is_dir():
            errors.append(f"DM-14 bilingual mirror directory {mirror} is missing")

    # (4) individually governed files must exist and sit in an excluded dir:
    # otherwise GOVERNED_FILES is dead weight or a hidden scope expansion.
    registry_files = registry.get("governed_files")
    if registry_files is None:
        registry_files = []
    if not isinstance(registry_files, list):
        errors.append(f"DM-14 {SCOPE_REGISTRY} governed_files must be a sequence")
        registry_files = []
    registry_files = [str(x).lstrip("/") for x in registry_files]
    if set(registry_files) != set(GOVERNED_FILES):
        errors.append(
            f"DM-14 governed_files disagrees with the gate; "
            f"registry-only {sorted(set(registry_files) - set(GOVERNED_FILES))}, "
            f"gate-only {sorted(set(GOVERNED_FILES) - set(registry_files))}"
        )

    # (5) a declared backlog count must equal the count on disk. Without this,
    # `documents: 27` is a sentence rather than a claim: the number could drift
    # as files are added or migrated and nobody would notice. With it, the
    # registry either states the truth or the gate fails.
    actual, walk_problems = backlog_counts(root)
    errors += walk_problems
    for name, node in backlog.items():
        if not isinstance(node, dict):
            continue
        declared_count = _count(node.get("documents"))
        if declared_count is None or name not in actual:
            continue
        if declared_count != actual[name]:
            errors.append(
                f"DM-14 backlog {name!r} declares {declared_count} documents "
                f"but {actual[name]} are on disk; update the registry"
            )

    for rel in GOVERNED_FILES:
        # The same containment test the scanner uses. `is_file()` follows
        # symlinks, so a symlinked entry passed the registry while the scanner
        # skipped it: the declared set and the scanned set disagreed, which is
        # exactly what this function exists to prevent. A parent-directory link
        # is caught too, because containment is proven on the resolved path.
        if not inside_repo(root, rel):
            errors.append(
                f"DM-14 governed file {rel} is not a regular file inside the "
                f"repository (missing, a symlink, or reached through one)"
            )
            continue
        top = rel.split("/")[0]
        if top in declared:
            errors.append(
                f"DM-14 governed file {rel} is already covered by root {top}; "
                f"drop the individual entry"
            )
        elif top not in excluded and top not in backlog:
            errors.append(
                f"DM-14 governed file {rel} sits in {top}, which is neither "
                f"governed, backlog nor excluded: declare the directory's status first"
            )

    return errors
