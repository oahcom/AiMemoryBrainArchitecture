"""GOV-DOC-002 categorized scopes implementation."""

from __future__ import annotations

def categorized_scopes(root: Path) -> dict[str, dict]:
    """The registered classification scopes, or {} when none are declared.

    A malformed registry yields {} instead of stopping the run, for the reason
    `backlog_roots()` gives: this is called before the registry's own check has
    reported the parse failure, and raising here would replace that diagnostic
    with an exit that names no rule.
    """
    try:
        node = registry(root).get(CATEGORIZED_KEY)
    except SystemExit:
        return {}
    return node if isinstance(node, dict) else {}


def scope_baseline(node: dict):
    """Return a legacy path list or a versioned predicate mapping."""
    value = node.get("baseline")

    if isinstance(value, list) and all(
        isinstance(item, str) for item in value
    ):
        return ("paths", value)

    if isinstance(value, dict):
        predicate = value.get("predicate")
        version = value.get("version")
        if (
            isinstance(predicate, str)
            and isinstance(version, str)
        ):
            return ("predicate", {
                "predicate": predicate,
                "version": version,
            })

    return None


def check_categorized_scopes(
    root: Path,
    unclassified: list[str],
    archive_validation: tuple[set[str], list[str]] | None = None,
) -> tuple[dict[str, list[str]], list[str]]:
    """Attribute unclassified documents to registered scopes, and verify it.

    Returns (scope -> matched paths, errors). Matching is restricted to files
    that are already governed and lack metadata, so a scope can never shrink the
    governed set, never claim a classified document, and never claim a bilingual
    mirror: mirrors stay governed (DM-14) and stay uncategorized, which is what
    keeps 89 mirror documents visible as debt rather than filed away.

    Legacy scopes are compared set-for-set against the `baseline` list, never as
    a count. `historical-archive` instead declares a versioned predicate: the
    registry names the rule, the gate implements it, and the declared
    include/exclude must agree with that implementation. Membership is then the
    result of applying the predicate to the current tree, so a new work-item
    directory neither stales the baseline nor needs a re-pin. The predicate does
    not relax the content freeze -- that is checked against the Git diff.
    When main() supplies archive_validation, the historical-archive predicate
    has already been fully validated before the DM-01 pass. This function then
    reuses its member set and does not repeat predicate validation errors.
    """
    errors: list[str] = []
    scopes = categorized_scopes(root)
    if not scopes:
        return {}, errors
    matched: dict[str, list[str]] = {}
    owner: dict[str, str] = {}
    for name, node in sorted(scopes.items()):
        where = f"{CATEGORIZED_KEY} {name!r}"
        if (
            name == HISTORICAL_ARCHIVE_SCOPE
            and archive_validation is not None
        ):
            # main() already validated the complete predicate declaration
            # before DM-01. Reuse that exact membership result here, while
            # preserving the cross-scope ownership check.
            archive_members, _archive_errors = archive_validation
            hits = sorted(
                rel for rel in unclassified if rel in archive_members
            )
            for rel in hits:
                if rel.startswith(("docs/en/", "docs/zh-CN/")):
                    errors.append(
                        f"DM-14 {where} matched the bilingual mirror {rel}; "
                        f"mirrors are never categorized"
                    )
                elif rel in owner:
                    errors.append(
                        f"DM-14 {rel} is claimed by both "
                        f"{owner[rel]!r} and {name!r}"
                    )
                else:
                    owner[rel] = name
            matched[name] = hits
            continue
        if not isinstance(node, dict):
            errors.append(f"DM-14 {where} must be a mapping with a count")
            continue
        for key in sorted(node):
            if key not in SCOPE_FIELDS:
                errors.append(
                    f"DM-14 {where}: unknown key {key!r} (allowed: "
                    f"{', '.join(sorted(SCOPE_FIELDS))})"
                )
        recorded = scope_baseline(node)
        if recorded is None:
            errors.append(
                f"DM-14 {where} must declare a valid `baseline` (a path list "
                f"or a predicate/version mapping), got {node.get('baseline')!r}"
            )
        include = node.get("include")
        exclude = node.get("exclude")
        if exclude is None:
            exclude = []
        if not isinstance(include, list) or not include:
            errors.append(f"DM-14 {where} must declare a non-empty `include` sequence")
            continue
        if not isinstance(exclude, list):
            errors.append(f"DM-14 {where} `exclude` must be a sequence")
            continue
        patterns = [str(p) for p in list(include) + list(exclude)]
        if any(p.startswith("/") or ".." in p.split("/") for p in patterns):
            errors.append(
                f"DM-14 {where} patterns must be repository-relative POSIX "
                f"globs: {patterns}"
            )
            continue
        if any(str(p).startswith(("docs/en/", "docs/zh-CN/")) for p in include):
            errors.append(
                f"DM-14 {where} include must not name a bilingual mirror; "
                f"mirrors stay governed and uncategorized"
            )
            continue
        for field in ("reason", "reason_zh"):
            if not str(node.get(field) or "").strip():
                errors.append(f"DM-14 {where} has no {field}")
            said = COUNT_CLAIM_RE.findall(str(node.get(field) or ""))
            if said:
                errors.append(
                    f"DM-14 {where} {field} restates a document count {said}; "
                    f"a scope declares no count, so the prose cannot disagree "
                    f"with one"
                )
        hits = sorted(
            rel for rel in unclassified
            if any(fnmatchcase(rel, str(p)) for p in include)
            and not any(fnmatchcase(rel, str(p)) for p in exclude)
        )
        for rel in hits:
            if rel.startswith(("docs/en/", "docs/zh-CN/")):
                errors.append(
                    f"DM-14 {where} matched the bilingual mirror {rel}; "
                    f"mirrors are never categorized"
                )
            elif rel in owner:
                errors.append(
                    f"DM-14 {rel} is claimed by both {owner[rel]!r} and {name!r}"
                )
            else:
                owner[rel] = name
        matched[name] = hits
        if recorded is None:
            continue
        baseline_kind, baseline_value = recorded
        if name == HISTORICAL_ARCHIVE_SCOPE:
            if baseline_kind != "predicate":
                errors.append(
                    f"DM-14 {where} baseline must be a predicate mapping, "
                    f"not an enumerated path list"
                )
                continue
            predicate = baseline_value["predicate"]
            version = baseline_value["version"]
            definition = SCOPE_PREDICATES.get(predicate)
            if definition is None:
                errors.append(
                    f"DM-14 {where} declares unknown predicate {predicate!r}"
                )
                continue
            implementation = definition.get(version)
            if implementation is None:
                errors.append(
                    f"DM-14 {where} declares unsupported predicate version "
                    f"{predicate!r}@{version}; update the gate implementation "
                    f"before adopting this version"
                )
                continue
            if predicate != HISTORICAL_ARCHIVE_SCOPE:
                errors.append(
                    f"DM-14 {where} predicate identifier is not the registered "
                    f"historical-archive predicate"
                )
                continue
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
            # No member-list comparison here: membership is the result of
            # applying the verified predicate to the current tree, so a new
            # record enters the scope without editing this registry.
            continue
        # All other scopes preserve the v5 path-list contract.
        if baseline_kind != "paths":
            errors.append(f"DM-14 {where} must use a path-list baseline")
            continue
        paths = baseline_value
        if len(paths) != len(set(paths)):
            errors.append(f"DM-14 {where} baseline pins the same path twice")
        added = sorted(set(hits) - set(paths))
        gone = sorted(set(paths) - set(hits))
        if added or gone:
            # Both halves are spelled out. "4 documents appeared" is not a
            # finding anyone can act on; the names are the finding.
            errors.append(
                f"DM-14 {where} baseline is stale: {len(added)} document(s) "
                f"now match ({', '.join(added) or 'none'}); {len(gone)} pinned "
                f"path(s) no longer match ({', '.join(gone) or 'none'}). "
                f"Re-pin the membership in this change with `--pin`."
            )
    return matched, errors


def pin_categorized_scopes(root: Path, matched: dict[str, list[str]]) -> int:
    """Rewrite each measured scope's pinned membership (DM-14).

    Surgical and line based: the registry is a commented document, so the
    `baseline:` block of a measured scope is replaced where it lives and every
    other byte -- comments, reasons, the other scopes -- is left alone. Returns
    how many scopes were rewritten.
    """
    path = root / SCOPE_REGISTRY
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    try:
        head = next(
            index for index, line in enumerate(lines)
            if line.rstrip() == f"{CATEGORIZED_KEY}:"
        )
    except StopIteration:
        return 0
    end = next(
        (
            index for index in range(head + 1, len(lines))
            if lines[index] and not lines[index].startswith((" ", "#"))
        ),
        len(lines),
    )
    headers = [
        (index, lines[index].strip()[:-1])
        for index in range(head + 1, end)
        if re.fullmatch(r"  [A-Za-z0-9_-]+:\s*", lines[index])
    ]
    rewritten = 0
    for index, name in reversed(headers):
        if name not in matched:
            continue
        stop = next(
            (other for other, _ in headers if other > index), end
        )
        # A predicate baseline names a rule, not a measured set. There is no
        # disk measurement that can produce it, so --pin leaves it untouched
        # instead of overwriting the declaration with a path list.
        predicate_baseline = next(
            (
                candidate.strip()
                for candidate in lines[index + 2:stop]
                if candidate.strip()
            ),
            "",
        )
        if (
            any(line.rstrip() == "    baseline:" for line in lines[index + 1:stop])
            and predicate_baseline.startswith("predicate:")
        ):
            continue
        kept: list[str] = []
        skipping = False
        for line in lines[index + 1:stop]:
            if _BASELINE_HEAD.match(line):
                skipping = True
                continue
            if skipping and _BASELINE_ITEM.match(line):
                continue
            skipping = False
            kept.append(line)
        block = ["    baseline:"] + [
            f'      - "{rel}"' for rel in sorted(matched[name])
        ]
        if kept and kept[0].strip():
            block.append("")
        lines[index + 1:stop] = block + kept
        rewritten += 1
    if rewritten:
        path.write_text(
            "\n".join(lines) + ("\n" if text.endswith("\n") else ""),
            encoding="utf-8",
            newline="",
        )
    return rewritten
