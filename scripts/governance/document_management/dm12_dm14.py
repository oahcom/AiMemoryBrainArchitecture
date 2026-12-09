"""GOV-DOC-002 dm12 dm14 implementation."""

from __future__ import annotations

def historical_archive_path(rel: str) -> bool:
    """Whether a repository-relative path belongs to historical-archive v1.

    Membership is a path predicate, not a snapshot of the current directory.
    New work-item directories and their evidence therefore enter the scope
    without requiring a registry rewrite.
    """
    return (
        rel.endswith(".md")
        and not rel.startswith(("docs/en/", "docs/zh-CN/"))
        and any(
            fnmatchcase(rel, pattern)
            for pattern in HISTORICAL_ARCHIVE_INCLUDE
        )
    )


def historical_archive_members(
    root: Path, targets: list[Path] | None = None,
) -> tuple[set[str], list[str]]:
    """Return validated historical-archive members for the DM-01 decision.

    The returned set is empty unless the complete historical-archive registry
    declaration is valid. Passing the already collected targets avoids a
    second governed-tree walk in main().
    """
    errors: list[str] = []
    where = f"{CATEGORIZED_KEY} {HISTORICAL_ARCHIVE_SCOPE!r}"

    try:
        loaded = registry(root)
    except SystemExit as exc:
        return set(), [f"DM-14 cannot validate {where}: {exc}"]

    if not isinstance(loaded, dict):
        return set(), [
            f"DM-14 scope registry must be a mapping to validate {where}"
        ]

    scopes = loaded.get(CATEGORIZED_KEY)
    if scopes is None:
        return set(), []
    if not isinstance(scopes, dict):
        return set(), [
            f"DM-14 {CATEGORIZED_KEY} must be a mapping to validate {where}"
        ]

    node = scopes.get(HISTORICAL_ARCHIVE_SCOPE)
    if node is None:
        return set(), []
    if not isinstance(node, dict):
        return set(), [f"DM-14 {where} must be a mapping"]

    for key in sorted(node):
        if key not in SCOPE_FIELDS:
            errors.append(
                f"DM-14 {where}: unknown key {key!r} (allowed: "
                f"{', '.join(sorted(SCOPE_FIELDS))})"
            )

    recorded = scope_baseline(node)
    if recorded is None:
        errors.append(
            f"DM-14 {where} must declare a valid predicate/version "
            f"`baseline`, got {node.get('baseline')!r}"
        )
        baseline_kind = None
        baseline_value = None
    else:
        baseline_kind, baseline_value = recorded
        if baseline_kind != "predicate":
            errors.append(
                f"DM-14 {where} baseline must be a predicate mapping, "
                f"not an enumerated path list"
            )

    include = node.get("include")
    exclude = node.get("exclude")
    if exclude is None:
        exclude = []

    if not isinstance(include, list) or not include:
        errors.append(
            f"DM-14 {where} must declare a non-empty `include` sequence"
        )
        include = []
    if not isinstance(exclude, list):
        errors.append(f"DM-14 {where} `exclude` must be a sequence")
        exclude = []

    patterns = [str(p) for p in list(include) + list(exclude)]
    if any(p.startswith("/") or ".." in p.split("/") for p in patterns):
        errors.append(
            f"DM-14 {where} patterns must be repository-relative POSIX "
            f"globs: {patterns}"
        )

    if any(
        str(p).startswith(("docs/en/", "docs/zh-CN/"))
        for p in include
    ):
        errors.append(
            f"DM-14 {where} include must not name a bilingual mirror; "
            f"mirrors stay governed and uncategorized"
        )

    for field in ("reason", "reason_zh"):
        prose = str(node.get(field) or "").strip()
        if not prose:
            errors.append(f"DM-14 {where} has no {field}")
        said = COUNT_CLAIM_RE.findall(prose)
        if said:
            errors.append(
                f"DM-14 {where} {field} restates a document count {said}; "
                f"a scope declares no count, so the prose cannot disagree "
                f"with one"
            )

    implementation = None
    predicate = None
    version = None
    if baseline_kind == "predicate":
        predicate = baseline_value.get("predicate")
        version = baseline_value.get("version")
        definition = SCOPE_PREDICATES.get(predicate)
        if definition is None:
            errors.append(
                f"DM-14 {where} declares unknown predicate {predicate!r}"
            )
        else:
            implementation = definition.get(version)
            if implementation is None:
                errors.append(
                    f"DM-14 {where} declares unsupported predicate version "
                    f"{predicate!r}@{version}; update the gate implementation "
                    f"before adopting this version"
                )

        if predicate != HISTORICAL_ARCHIVE_SCOPE:
            errors.append(
                f"DM-14 {where} predicate identifier is not the registered "
                f"historical-archive predicate"
            )

    if implementation is not None:
        if list(include) != list(implementation["include"]):
            errors.append(
                f"DM-14 {where} include differs from predicate "
                f"{predicate}@{version}"
            )
        if list(exclude) != list(implementation["exclude"]):
            errors.append(
                f"DM-14 {where} exclude differs from predicate "
                f"{predicate}@{version}"
            )

    # Fail closed: no partially validated declaration may exempt DM-01.
    if errors:
        return set(), errors

    if targets is None:
        targets, _ = collect_governed(root)

    members: set[str] = set()
    for path in targets:
        try:
            rel = path.relative_to(root).as_posix()
        except ValueError:
            continue
        if (
            path.is_file()
            and historical_archive_path(rel)
            and not any(fnmatchcase(rel, str(p)) for p in exclude)
            and not rel.startswith(("docs/en/", "docs/zh-CN/"))
        ):
            members.add(rel)

    return members, []


def _is_machine_approval_retirement(root: Path, merge_base: str, rel: str) -> bool:
    return _dm_historical_remediation._is_machine_approval_retirement(
        root, merge_base, rel,
        checker=SimpleNamespace(git=git, check_document=check_document, _lf=_lf, SCHEMA_FILE=SCHEMA_FILE),
    )


def _is_metadata_defect_remediation(root: Path, merge_base: str, rel: str) -> bool:
    return _dm_historical_remediation._is_metadata_defect_remediation(
        root, merge_base, rel,
        checker=SimpleNamespace(git=git, check_document=check_document, _lf=_lf, SCHEMA_FILE=SCHEMA_FILE),
    )


def historical_archive_change_errors(root: Path, base_ref: str) -> list[str]:
    """DM-14 content integrity for historical-archive.

    Existing archive records cannot be edited, removed, renamed or have their
    file type changed in an increment. New records are allowed.

    The three-dot diff compares the PR's merge-base tree with its final HEAD
    tree, so merge commits do not hide changes made on either side. A rename is
    judged by its *old* path: moving a frozen record out of the archive would
    otherwise be an edit that never names the file it edited.
    """
    base = git(
        root,
        "rev-parse", "--verify", "--end-of-options",
        f"{base_ref}^{{commit}}",
    )
    if base is None:
        raise ValueError(
            f"cannot resolve historical-archive base {base_ref!r}"
        )
    merge_base = git(root, "merge-base", base, "HEAD")
    if merge_base is None:
        raise ValueError(
            f"cannot compute merge-base for historical-archive: {base_ref}"
        )
    raw = git(
        root,
        "diff", "--name-status", "-z", "-M",
        f"{merge_base}...HEAD",
        nul=True,
    )
    if raw is None:
        raise ValueError(
            "cannot compute historical-archive content diff; "
            "refusing an unverifiable freeze check"
        )
    fields = raw.split("\0")
    if fields and fields[-1] == "":
        fields.pop()
    errors = []
    index = 0
    while index < len(fields):
        status = fields[index]
        index += 1
        if status.startswith(("R", "C")):
            if index + 1 >= len(fields):
                raise ValueError(
                    "malformed NUL-delimited historical-archive rename diff"
                )
            old_path, new_path = fields[index:index + 2]
            index += 2
            # A copy does not modify the source. A rename does.
            if status.startswith("R") and historical_archive_path(old_path):
                errors.append(
                    "DM-14 historical-archive content is frozen: "
                    f"{old_path} was renamed to {new_path}"
                )
            continue
        if index >= len(fields):
            raise ValueError(
                "malformed NUL-delimited historical-archive diff"
            )
        rel = fields[index]
        index += 1
        if status.startswith(("M", "D", "T")):
            if rel == GENERATED_WORK_ITEM_INDEX and status.startswith("M"):
                # Rendered content; its consistency is the required
                # `render_work_item_index.py --check` step above, and the
                # membership relation is enforced by repository hygiene.
                continue
            if historical_archive_path(rel):
                if status.startswith("M") and _is_machine_approval_retirement(root, merge_base, rel):
                    continue
                if status.startswith("M") and _is_metadata_defect_remediation(root, merge_base, rel):
                    continue
                errors.append(
                    "DM-14 historical-archive content is frozen: "
                    f"{rel} has Git status {status}"
                )
    return errors
