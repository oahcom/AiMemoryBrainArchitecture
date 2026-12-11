"""Governed file discovery, registry loading, backlog counts, and evidence exemptions."""

from __future__ import annotations

import hashlib
import os
import re
from fnmatch import fnmatchcase
from pathlib import Path

from ._facade import get_attr  # noqa: E402
from .constants import (  # noqa: E402
    COUNT_CLAIM_RE,
    EVIDENCE_ENTRY_KEYS,
    EVIDENCE_EXEMPT_RULES,
    EVIDENCE_EXEMPTION_KINDS,
    EVIDENCE_FILE_RE,
    EVIDENCE_PIN_FIELDS,
    EVIDENCE_PREFIX,
    EXCLUSION_KINDS,
    GOVERNED_ENTRY,
    PROSE_STATUS_LINE,
    REGISTRY_VERSION,
    SCOPE_REGISTRY,
    STRUCTURAL_EXCEPTIONS,
    _WORDS,
)
from .schema_check import as_map  # noqa: E402
from .yaml_parser import ParseError, parse_yaml_subset, read_metadata, rel_path, unknown_keys  # noqa: E402

# --------------------------------------------------------------------------

def inside_repo(root: Path, rel: str) -> bool:
    """True when rel resolves to a regular file that is physically in root.

    `Path.is_symlink()` only inspects the final component: a file at
    `docs/governance/x.md` whose *parent* is a link to /outside still reads
    /outside/x.md, and nothing about `x.md` says so. Proving containment means
    resolving the whole path and comparing it to the resolved root, which also
    catches `..` and link chains in any component.
    """
    try:
        real = (root / rel).resolve(strict=True)
        real_root = root.resolve(strict=True)
    except (OSError, RuntimeError):
        return False
    if real_root not in real.parents:
        return False
    return real.is_file()


_REGISTRY: dict[str, dict] = {}

def registry(root: Path) -> dict:
    """The scope registry, parsed once per content. Fail-closed on absence.

    Governed roots come from get_attr('NORMATIVE_ROOTS'); *backlog* roots come from here.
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

# A number immediately followed by a document noun is a claim about how many
# documents there are. Only `documents:` is allowed to make that claim: prose
# that repeats the number is a second copy of a fact, and a second copy is a
# copy that can disagree. The twelfth review found `documents: 27` beside
# "26 architecture documents" in the English reason -- a number stated twice
# and true once. Checking that two statements agree is weaker than not having
# two statements, so the registry prose is now forbidden from stating a count.
#
# Coverage: digits, optional `architecture`, then a document noun -- English
# `documents`, `docs`, `files`, `Markdown`, Chinese `份`, `个`, `篇`, `文档`,
# `文件`. Spelled-out numbers are also caught (`twenty-seven documents`), because
# a spelled-out count is still a second statement of the count: the fact that a
# regex cannot parse English is not a licence to restate the number in prose.
# Numbers written as words are matched by a small explicit list of English and
# Chinese numerals.
#
# Still not caught: a noun outside the list (`27 artefacts`), and a number
# separated from its noun by something other than whitespace. Neither is
# declared acceptable -- they are simply not detected, and the guarantee that
# matters is elsewhere: the count is *checked against the disk*. This rule only
# reduces the number of places a wrong count can be written, and no test asserts
# that a gap stays a gap, because a test that protects a shortfall also blocks
# fixing it.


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
    return tuple(get_attr('NORMATIVE_ROOTS')) + get_attr('GOVERNED_FILES')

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

    for name in get_attr('NORMATIVE_ROOTS') + tuple(sorted(backlog)):
        # A backlog root must not re-scan a governed subtree inside it.
        found, issues = scan_root(root, name, skip if name in backlog else ())
        problems += issues
        for path in found:
            add(path)

    # Individually governed files. They are checked with inside_repo() -- the
    # same containment proof the registry uses -- and then enter the same set,
    # so the declared set and the scanned set cannot diverge.
    for rel in get_attr('GOVERNED_FILES'):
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

