"""GOV-DOC-002 registry scan implementation."""

from __future__ import annotations

def registry(root: Path) -> dict:
    """The scope registry, parsed once per content. Fail-closed on absence.

    Governed roots come from NORMATIVE_ROOTS; *backlog* roots come from here.
    A backlog directory is scanned and counted as unclassified, so "27 documents
    are not yet migrated" is a number the gate produces rather than a claim the
    registry makes. It is keyed on content for the same reason schema() is.
    """
    path = root / SCOPE_REGISTRY
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise SystemExit(f"cannot read scope registry {SCOPE_REGISTRY}: {exc}")
    key = hashlib.sha256(text.encode("utf-8")).hexdigest()
    if key not in _REGISTRY:
        try:
            loaded = parse_yaml_subset(text)
        except ParseError as exc:
            raise SystemExit(f"cannot read scope registry {SCOPE_REGISTRY}: {exc}")
        _REGISTRY[key] = loaded
    return _REGISTRY[key]


def backlog_roots(root: Path) -> tuple[str, ...]:
    """Directories declared as backlog: scanned, counted, expected to shrink.

    A malformed registry yields no backlog roots instead of stopping the run.
    `governed_files()` is called before `check_scope_registry()` and has no
    error channel; raising here would replace DM-14's diagnostic with a
    traceback-free exit that names no rule. The registry check runs next and
    reports the parse failure properly, so nothing is silently tolerated.
    """
    try:
        node = registry(root).get("backlog")
    except SystemExit:
        return ()
    if not isinstance(node, dict):
        return ()
    return tuple(sorted(str(name).strip("/") for name in node))


def _count(value) -> int | None:
    """A non-negative integer declared as a YAML scalar.

    The subset reader has no numeric type: `documents: 27` arrives as "27".
    Accepting a digit string keeps the reader honest about what it can prove --
    it does not pretend to parse numbers -- while still rejecting `documents:
    many` or `documents: -1` as the registry errors they are.
    """
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if value >= 0 else None
    if isinstance(value, str) and value.isdigit():
        return int(value)
    return None


def governed_prefixes() -> tuple[str, ...]:
    """Paths that are governed regardless of which root they sit under.

    docs/ is backlog, but docs/en, docs/zh-CN and the gap record inside it are
    governed. The same list has to be used by the counter and the scanner, or
    they disagree about what they are counting -- which is exactly the defect
    the tenth review found.
    """
    return tuple(NORMATIVE_ROOTS) + GOVERNED_FILES


def scan_root(root: Path, name: str, skip: tuple[str, ...] = ()) -> tuple[list[Path], list[str]]:
    """Walk one root, returning (markdown files, problems).

    There is deliberately one walk, not two. `backlog_counts()` and
    `governed_files()` used to traverse the tree separately with different skip
    rules, and the tenth review showed what that costs: a symlinked `docs/` was
    skipped by the counter (so the declared count was compared to nothing) and
    skipped by the scanner (so the run reported `0 governed documents` and exit
    0). Two traversals can disagree; one cannot.

    `skip` holds prefixes this root must not descend into, because they are
    governed by another root.

    A symlink is *reported*, never silently dropped. Dropping it is what made
    the failure silent: a link is either a mistake or content the gate cannot
    verify, and both deserve a diagnostic rather than a shorter file list.
    """
    files: list[Path] = []
    problems: list[str] = []
    _seen_casefold: dict[str, str] = {}
    base = root / name
    if base.is_symlink():
        problems.append(
            f"DM-14 {name} is a symbolic link; a governed or backlog root must be "
            f"a real directory inside the repository, not a pointer to one"
        )
        return files, problems
    if not base.is_dir():
        return files, problems

    # `os.walk` swallows errors by default: an unreadable directory is skipped
    # and the walk continues, so a permission problem would shrink the scanned
    # set with no diagnostic -- the same silent-shortening failure the tenth
    # review found in the two-walk version, arriving by a different route.
    def on_error(exc: OSError) -> None:
        where = getattr(exc, "filename", None) or name
        problems.append(f"DM-14 cannot read {where}: {exc.strerror or exc}")

    for dirpath, dirnames, filenames in os.walk(
        base, followlinks=False, onerror=on_error,
    ):
        here = Path(dirpath)
        rel_dir = here.relative_to(root).as_posix()
        # Prune symlinked directories and governed subtrees before descending,
        # so a link cannot pull files from outside into the count.
        kept = []
        for d in sorted(dirnames):
            child = here / d
            rel_child = (rel_dir + "/" + d) if rel_dir != "." else d
            if child.is_symlink():
                problems.append(
                    f"DM-14 {rel_child} is a symbolic link; the gate does not "
                    f"follow links, and a linked directory would make the scanned "
                    f"set depend on a target outside the repository"
                )
                continue
            if any(rel_child == s or rel_child.startswith(s + "/") for s in skip):
                continue
            kept.append(d)
        dirnames[:] = kept
        for f in sorted(filenames):
            if not f.lower().endswith(".md"):
                continue
            path = here / f
            rel = path.relative_to(root).as_posix()
            if any(rel == s or rel.startswith(s + "/") for s in skip):
                continue
            _rel_posix = rel
            _folded = _rel_posix.casefold()
            if _folded in _seen_casefold:
                problems.append(f"DM-14: case-insensitive duplicate relative path {_rel_posix!r} collides with {_seen_casefold[_folded]!r}")
            else:
                _seen_casefold[_folded] = _rel_posix
            if path.is_symlink():
                problems.append(
                    f"DM-14 {rel} is a symbolic link; a governed document must be "
                    f"a regular file inside the repository"
                )
                continue
            files.append(path)
    return files, problems


def backlog_counts(root: Path) -> tuple[dict[str, int], list[str]]:
    """Actual Markdown count per backlog root, and anything the walk refused.

    Returns problems as well as counts: a root that could not be walked has no
    trustworthy count, and reporting zero for it would be a lie the registry
    comparison would then accept.
    """
    skip = governed_prefixes()
    counts: dict[str, int] = {}
    problems: list[str] = []
    for name in backlog_roots(root):
        found, issues = scan_root(root, name, skip)
        problems += issues
        if not issues:
            counts[name] = len(found)
    return counts, problems


def collect_governed(root: Path) -> tuple[list[Path], list[str]]:
    """The governed set, built once, with every problem the walk found.

    Three sources feed this set -- normative roots, backlog roots, and
    individually governed files -- and the eleventh review was right that
    concatenating them at the call site was not a unified scan. Two defects
    followed from that shape and both are fixed here:

      * the problems from `scan_root()` were discarded (`found, _ = ...`), so a
        symlinked subdirectory inside a *normative* root produced no diagnostic
        at all -- only backlog problems reached DM-14 (R11-05);
      * nothing enforced uniqueness, so a path reachable both as a governed
        file and through a root could be classified twice, inflating the counts
        that DM-14's accounting identity is supposed to make trustworthy
        (R11-01).

    The set is therefore returned as a set-like list: one entry per resolved
    path, and the problems travel with it instead of being dropped.
    """
    problems: list[str] = []
    backlog = set(backlog_roots(root))
    skip = governed_prefixes()
    seen: dict[str, Path] = {}

    def add(path: Path) -> None:
        # Keyed on the resolved path: two spellings of one file are one file.
        # A symlink never reaches here -- scan_root() reports it instead -- so
        # this cannot silently collapse a link into its target.
        try:
            key = path.resolve(strict=True).as_posix()
        except (OSError, RuntimeError) as exc:
            # Falling back to the unresolved spelling would let one file enter
            # the set twice under two names -- the duplication this function
            # exists to prevent. An unresolvable path is a problem, not a key.
            problems.append(f"DM-01 cannot resolve {path}: {exc}")
            return
        seen.setdefault(key, path)

    for name in NORMATIVE_ROOTS + tuple(sorted(backlog)):
        # A backlog root must not re-scan a governed subtree inside it.
        found, issues = scan_root(root, name, skip if name in backlog else ())
        problems += issues
        for path in found:
            add(path)

    # Individually governed files. They are checked with inside_repo() -- the
    # same containment proof the registry uses -- and then enter the same set,
    # so the declared set and the scanned set cannot diverge.
    for rel in GOVERNED_FILES:
        if inside_repo(root, rel):
            add(root / rel)
        else:
            problems.append(
                f"DM-14 collect_governed: governed file {rel} is not a "
                f"regular file inside the repository "
                f"(missing, a symlink, or reached through one)"
            )

    return list(seen.values()), problems


def governed_files(root: Path) -> list[Path]:
    """The governed set alone. **Diagnostics only -- never a verdict.**

    This function discards the walk's problems, so a caller that decides
    pass/fail from it is deciding on a possibly-truncated list. That is not a
    style preference: the tenth review's blocker was exactly this shape, a scan
    that reported `0 governed documents` and exit 0.

    `main()` therefore uses `collect_governed()`, and T67 asserts that
    `governed_files()` has no other production caller -- a grep over the
    scripts, not a comment promising good behaviour.
    """
    files, _ = collect_governed(root)
    return files


def prose_only_status(paths: list[Path]) -> tuple[int, dict[str, int]]:
    """Documents whose status is prose-only (issue #481).

    "Prose-only" is precise: the file has at least one body `- Status:` line
    and no metadata block at all, so DM-02 has nothing to read. A file that
    carries both is no longer prose-only -- its status is machine-readable, and
    the body line is then a human record, which the policy does not forbid.

    The population is the gate's own governed set (`collect_governed`), not a
    second hard-coded root. The defect is "DM-02 cannot see this file", and the
    files DM-02 is applied to are exactly the governed set; a narrower root
    under-reported the class by six files, three of them with no metadata block
    at all (adr/ and the 14-ai-development top level).

    Returns (file count, value -> occurrence count). Never a verdict.
    """
    files = 0
    values: dict[str, int] = {}
    for path in paths:
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            # Unreadable is the walk's problem, reported there. A census that
            # guessed would be worse than one that undercounts.
            continue
        found = PROSE_STATUS_LINE.findall(text)
        if not found:
            continue
        try:
            metadata = read_metadata(text)
        except ParseError:
            # The authoritative document scan reports malformed front matter
            # as DM-01. This advisory census must not replace that diagnostic
            # with an uncaught traceback.
            continue
        if metadata is not None:
            continue
        files += 1
        for value in found:
            values[value] = values.get(value, 0) + 1
    return files, values
