"""GOV-DOC-002 relations implementation."""

from __future__ import annotations

def check_scope_and_relations(root: Path, docs: dict[str, dict]) -> list[str]:
    """DM-07 uniqueness, DM-11 resolution integrity, DM-12 mirror, DM-13 graph."""
    errors: list[str] = []
    scopes: dict[str, list[str]] = {}
    for rel, meta in docs.items():
        scope_id = dig(meta, "authority", "canonical_scope_id")
        if scope_id:
            scopes.setdefault(str(scope_id), []).append(rel)

    for scope_id, owners in sorted(scopes.items()):
        canonical = [
            rel for rel in owners
            if dig(docs[rel], "authority", "canonical_status") == "Canonical"
        ]
        if len(canonical) > 1:
            errors.append(
                f"DM-07 scope {scope_id!r} has {len(canonical)} Canonical documents: "
                + ", ".join(sorted(canonical))
            )
        resolutions = [
            (rel, dig(docs[rel], "authority", "canonical_conflict_resolution"))
            for rel in owners
            if isinstance(dig(docs[rel], "authority", "canonical_conflict_resolution"), dict)
        ]
        if resolutions:
            if len(resolutions) > 1:
                errors.append(
                    f"DM-11 scope {scope_id!r} has {len(resolutions)} resolution "
                    "records: " + ", ".join(sorted(rel for rel, _ in resolutions))
                )
            selected = dig(resolutions[0][1], "selected_document")
            if selected:
                selected = rel_path(
                    selected, f"scope {scope_id!r} resolution selected_document", errors
                )
                if selected is None:
                    pass
                elif selected not in owners:
                    errors.append(
                        f"DM-11 scope {scope_id!r} resolution selects {selected!r}, "
                        "which does not declare this scope"
                    )
                elif canonical != [selected]:
                    errors.append(
                        f"DM-11 scope {scope_id!r} resolution selects {selected!r}, "
                        f"which is not the unique Canonical document "
                        f"({canonical or 'none holds Canonical'})"
                    )

        # Canonical authority visibility (non-fatal diagnostic).
        # A scope without an authoritative source is reported for visibility.
        # This is intentionally not added to `errors`: incomplete canonical
        # adoption is tracked by the adoption backlog and does not, by itself,
        # fail this document-management gate.
        if resolve_canonical(docs, scope_id) == NO_AUTHORITATIVE_SOURCE:
            conflicted = [
                rel for rel in owners
                if dig(docs[rel], "authority", "canonical_conflict_status")
                in ("Under-Review", "Resolved")
            ]
            if conflicted:
                print(f"  conflict: scope {scope_id!r} has no authoritative source")

    # DM-12 bilingual counterpart: existence, classification, language,
    # same-source membership, metadata parity, and complete group closure.
    #
    # A normal group has one authoritative source. Its en / zh-CN fields
    # name the primary language mirrors; `mirrors` names additional mirrors.
    # Every mirror names the same source, and the source must list every
    # mirror that names it.
    #
    # A source-less group is explicit, not implicit: every member declares
    # NO_AUTHORITATIVE_SOURCE, supplies the same non-empty reason, and links
    # to every other member. A singleton or incomplete group is an error.
    lang_prefix = {
        "en": "docs/en/",
        "zh-CN": "docs/zh-CN/",
    }
    mirror_prefixes = tuple(lang_prefix.values())

    def source_of(meta: dict, rel: str) -> str | None:
        node = meta.get("bilingual_counterpart")
        if not isinstance(node, dict):
            return None
        source = node.get("source")
        if source == NO_AUTHORITATIVE_SOURCE:
            return NO_AUTHORITATIVE_SOURCE
        if source is None:
            return None
        return rel_path(
            source,
            f"{rel}: bilingual_counterpart.source",
            errors,
        )

    def absence_reason_of(meta: dict):
        node = meta.get("bilingual_counterpart")
        if not isinstance(node, dict):
            return None
        return node.get("source_absence_reason")

    def counterpart_targets(meta: dict, rel: str) -> list[str]:
        """Resolve all declared mirror targets, failing closed on bad shape."""
        node = meta.get("bilingual_counterpart")
        if not isinstance(node, dict):
            return []

        targets: list[str] = []
        seen: set[str] = set()

        def add_target(field: str, value, expected_prefix: str | None) -> None:
            if value is None:
                return

            target_rel = rel_path(
                value,
                f"{rel}: bilingual_counterpart.{field}",
                errors,
            )
            if target_rel is None:
                return

            if target_rel == rel:
                errors.append(
                    f"DM-12 {rel}: bilingual_counterpart.{field} points to itself"
                )
                return

            if target_rel in seen:
                errors.append(
                    f"DM-12 {rel}: counterpart {target_rel} is declared more "
                    "than once"
                )
                return
            seen.add(target_rel)

            if expected_prefix is not None:
                if not target_rel.startswith(expected_prefix):
                    errors.append(
                        f"DM-12 {rel}: bilingual_counterpart.{field} must point "
                        f"under {expected_prefix}, got {target_rel}"
                    )
            elif not target_rel.startswith(mirror_prefixes):
                errors.append(
                    f"DM-12 {rel}: bilingual_counterpart.mirrors entry must "
                    f"point under docs/en/ or docs/zh-CN/, got {target_rel}"
                )

            target_path = root / target_rel
            if target_path.is_symlink() or not target_path.is_file():
                errors.append(
                    f"DM-12 {rel}: counterpart {target_rel} is not a regular "
                    "repository file"
                )
                return

            # Do not let a file reached through a symlinked parent become a
            # classified mirror by following the link.
            parent = target_path.parent
            unsafe_parent = False
            while parent != root and root in parent.parents:
                if parent.is_symlink():
                    unsafe_parent = True
                    break
                parent = parent.parent
            if unsafe_parent:
                errors.append(
                    f"DM-12 {rel}: counterpart {target_rel} is reached through "
                    "a symlinked parent"
                )
                return

            other = docs.get(target_rel)
            if other is None:
                errors.append(
                    f"DM-12 {rel}: counterpart {target_rel} exists but carries "
                    "no document_metadata, so parity cannot be verified"
                )
                return

            targets.append(target_rel)

        for lang, expected_prefix in lang_prefix.items():
            add_target(lang, node.get(lang), expected_prefix)

        mirrors = node.get("mirrors", [])
        if not isinstance(mirrors, list):
            errors.append(
                f"DM-12 {rel}: bilingual_counterpart.mirrors must be a list"
            )
        else:
            for index, value in enumerate(mirrors):
                add_target(f"mirrors[{index}]", value, None)

        return targets

    # Resolve every outgoing counterpart declaration once. The same resolved
    # set is used for pairwise validation, reverse closure, and source-less
    # group closure; no second interpretation of the fields is permitted.
    targets_by_document: dict[str, set[str]] = {}
    listed_by_source: dict[str, set[str]] = defaultdict(set)

    for rel, meta in docs.items():
        counterpart = meta.get("bilingual_counterpart")
        if not isinstance(counterpart, dict):
            targets_by_document[rel] = set()
            continue

        own_source = source_of(meta, rel)
        absence_reason = absence_reason_of(meta)

        if own_source == NO_AUTHORITATIVE_SOURCE:
            if not isinstance(absence_reason, str) or not absence_reason.strip():
                errors.append(
                    f"DM-12 {rel}: source is NO_AUTHORITATIVE_SOURCE but "
                    "source_absence_reason is missing or empty"
                )
            if not rel.startswith(mirror_prefixes):
                errors.append(
                    f"DM-12 {rel}: NO_AUTHORITATIVE_SOURCE is valid only for "
                    "a document under docs/en/ or docs/zh-CN/"
                )
        elif absence_reason is not None:
            errors.append(
                f"DM-12 {rel}: source_absence_reason is only valid when "
                "source is NO_AUTHORITATIVE_SOURCE"
            )

        if (
            own_source
            and own_source != NO_AUTHORITATIVE_SOURCE
            and own_source.startswith(mirror_prefixes)
        ):
            errors.append(
                f"DM-12 {rel}: source must be the authoritative file, not a "
                f"mirror ({own_source})"
            )

        targets = counterpart_targets(meta, rel)
        targets_by_document[rel] = set(targets)
        listed_by_source[rel].update(targets)

        for target_rel in targets:
            other = docs[target_rel]
            others_source = source_of(other, target_rel)
            other_reason = absence_reason_of(other)

            # Every member of a source-less group must declare the same
            # explicit absence state. It cannot point into a normal group.
            if own_source == NO_AUTHORITATIVE_SOURCE:
                if others_source != NO_AUTHORITATIVE_SOURCE:
                    errors.append(
                        f"DM-12 {rel} -> {target_rel}: source-less group member "
                        "does not declare NO_AUTHORITATIVE_SOURCE"
                    )
                if other_reason != absence_reason:
                    errors.append(
                        f"DM-12 {rel} -> {target_rel}: "
                        "source_absence_reason disagrees"
                    )

            # A normal mirror may link to its source or to a sibling mirror
            # that declares that same source. A source document has no source
            # of its own; its mirrors must name it.
            elif own_source:
                if (
                    target_rel != own_source
                    and others_source != own_source
                ):
                    errors.append(
                        f"DM-12 {rel} -> {target_rel}: neither its source "
                        f"({own_source}) nor a sibling mirror of it "
                        f"({others_source!r})"
                    )
            elif others_source != rel:
                errors.append(
                    f"DM-12 {rel} <-> {target_rel}: the counterpart does not "
                    f"name {rel} as its source"
                )

            for field in (
                ("domain",),
                ("role",),
                ("authority", "normative_status"),
            ):
                mine = dig(meta, *field)
                theirs = dig(other, *field)
                if mine != theirs:
                    errors.append(
                        f"DM-12 {rel}: {'.'.join(field)} {mine!r} disagrees "
                        f"with {target_rel} ({theirs!r})"
                    )

            # Only one carrier of canonical authority; a mirror is a copy.
            if (
                dig(other, "authority", "canonical_status") == "Canonical"
                and dig(meta, "authority", "canonical_status") == "Canonical"
            ):
                errors.append(
                    f"DM-12 {rel}: both a document and its mirror claim "
                    f"Canonical ({target_rel})"
                )

    # Every normal mirror must appear in its source's list. The source's
    # reverse-closure set includes en, zh-CN, and every additional mirror.
    for rel, meta in docs.items():
        in_mirror_root = rel.startswith(mirror_prefixes)
        source_rel = source_of(meta, rel)

        if in_mirror_root and not source_rel:
            errors.append(
                f"DM-12 {rel}: lives under a language mirror root but declares "
                "no bilingual_counterpart.source, so it belongs to no group"
            )

        if not source_rel or source_rel == NO_AUTHORITATIVE_SOURCE:
            continue

        if source_rel not in docs:
            errors.append(
                f"DM-12 {rel}: names {source_rel} as its source, but that file "
                "is not a classified governed document"
            )
            continue

        if rel not in listed_by_source[source_rel]:
            errors.append(
                f"DM-12 {rel}: names {source_rel} as its source, but "
                f"{source_rel} does not list this mirror"
            )

    # A source-less group is a closed, fully connected group, not a collection
    # of documents that happen to use the sentinel. Every member must name
    # every other member, and no member may point outside the group.
    source_less_members = {
        rel
        for rel, meta in docs.items()
        if source_of(meta, rel) == NO_AUTHORITATIVE_SOURCE
    }

    unseen = set(source_less_members)
    while unseen:
        seed = unseen.pop()
        group = {seed}
        pending = [seed]

        while pending:
            current = pending.pop()
            for target_rel in targets_by_document.get(current, set()):
                if target_rel in source_less_members and target_rel not in group:
                    group.add(target_rel)
                    unseen.discard(target_rel)
                    pending.append(target_rel)

        if len(group) < 2:
            errors.append(
                f"DM-12 {seed}: isolated NO_AUTHORITATIVE_SOURCE member; "
                "a source-less group must contain at least two linked members"
            )
            continue

        for rel in sorted(group):
            declared = targets_by_document.get(rel, set())
            expected = group - {rel}
            if declared != expected:
                missing = sorted(expected - declared)
                extra = sorted(declared - expected)
                errors.append(
                    f"DM-12 {rel}: source-less group must list every other "
                    f"member; missing={missing}, outside_group={extra}"
                )


    # DM-13 supersession graph.
    graph: dict[str, list[str]] = {}
    for rel, meta in docs.items():
        targets = dig(meta, "lifecycle", "supersession", "supersedes")
        if not targets:
            continue
        if not isinstance(targets, list):
            errors.append(f"DM-13 {rel}: supersedes must be a list")
            continue
        resolved: list[str] = []
        for target in targets:
            target_rel = rel_path(
                target, f"DM-13 {rel}: supersedes", errors
            )
            if target_rel is None:
                continue
            if target_rel == rel:
                errors.append(f"DM-13 {rel}: a document cannot supersede itself")
                continue
            if not (root / target_rel).is_file():
                errors.append(
                    f"DM-13 {rel}: supersedes target does not exist: {target_rel}"
                )
                continue
            resolved.append(target_rel)
        graph[rel] = resolved

    def visit(node: str, path: list[str]) -> None:
        for target in graph.get(node, []):
            if target in path:
                errors.append(
                    "DM-13 supersession cycle: " + " -> ".join(path + [target])
                )
                return
            visit(target, path + [target])

    for node in graph:
        visit(node, [node])

    return errors
