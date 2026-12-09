"""GOV-DOC-002 git scope implementation."""

from __future__ import annotations

def resolve_canonical(docs: dict[str, dict], scope_id: str) -> str:
    """Resolve one authoritative document for a canonical scope.

    A Resolved conflict is historical evidence, not an active veto: it resolves
    to the sole Canonical member. Completeness of a resolution record is DM-11's
    rule, not this one -- policy section 5 says this function resolves authority
    without certifying that the set is complete or valid. Naming a document
    other than the sole Canonical is the only way a resolution can contradict
    the metadata.
    """
    scope = [
        rel for rel, meta in docs.items()
        if dig(meta, "authority", "canonical_scope_id") == scope_id
    ]
    canonical = [
        rel for rel in scope
        if dig(docs[rel], "authority", "canonical_status") == "Canonical"
    ]
    # An empty scope produces zero Canonical members and is rejected below.
    if len(canonical) != 1:
        return NO_AUTHORITATIVE_SOURCE
    selected_canonical = canonical[0]

    for rel in scope:
        authority = docs[rel].get("authority") or {}
        status = authority.get("canonical_conflict_status")
        if status in (None, "None"):
            continue
        if status != "Resolved":
            return NO_AUTHORITATIVE_SOURCE
        resolution = authority.get("canonical_conflict_resolution")
        if not isinstance(resolution, dict):
            return NO_AUTHORITATIVE_SOURCE
        if resolution.get("selected_document") != selected_canonical:
            return NO_AUTHORITATIVE_SOURCE

    return selected_canonical


def git(root: Path, *args: str, nul: bool = False, raw: bool = False) -> str | None:
    """Run git, returning stdout or None when unavailable/failing.

    nul=True reads a NUL-separated path list, so filenames containing spaces
    are not split into fragments. raw=True returns stdout untouched: stripping
    a `git show` result would be a second, undeclared normalisation applied
    before the body hash ever sees the text.

    stdout is captured as bytes and decoded as UTF-8 by decode_git_output().
    `subprocess(text=True)` decoded with the console's *locale* codec instead:
    on a GBK console a UTF-8 document raised UnicodeDecodeError, `stdout`
    arrived as None, and DM-10 asserted the file "did not exist at
    approved_version" -- a claim about history that was never read. An
    undecodable read raises GitOutputDecodeError, which says "decode" and is
    reported as INCOMPLETE (exit 2), never as a content verdict.
    """
    try:
        out = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True, check=False,
        )
    except OSError:
        return None
    if out.returncode != 0:
        return None
    text = decode_git_output(out.stdout, "git " + " ".join(args))
    return text if (nul or raw) else text.strip()


def _git_history_is_shallow(root: Path) -> bool:
    """Whether this clone holds truncated history. Fails closed if unknowable.

    Shallow history is not itself a defect: a clone deep enough to contain
    every approval pin answers DM-10 correctly. It only matters once a pin
    fails to resolve, because then "absent here" and "never existed" become
    indistinguishable. This is probed once at startup; the per-pin decision
    in check_approval_binding needs no further git call.
    """
    if git(root, "rev-parse", "--git-dir") is None:
        # No work tree at all: DM-10 already reports binding NOT VERIFIED.
        return False
    answer = git(root, "rev-parse", "--is-shallow-repository", raw=True)
    shallow = (answer or "").strip().lower()
    if shallow == "true":
        return True
    if shallow == "false":
        return False
    raise RuntimeError(
        "Unable to determine whether the Git repository has complete history: "
        f"unexpected rev-parse output {answer!r}"
    )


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


def changed_paths(root: Path, ref: str) -> tuple[set[str], set[str]]:
    """Two changed-path sets, answering two different questions.

    Returns `(all_changed, requirable)`. They are deliberately not one set:
    collapsing them conflated "the diff was empty" with "nothing in the diff
    needed classifying", so a deletion-only pull request -- a real increment --
    was reported NOT_APPLICABLE and failed CI on every such PR forever.

    `all_changed` is every path any diff status touched, plus untracked paths.
    It answers the emptiness test. If it is empty the increment genuinely did
    not happen (a same-HEAD ref) and no verdict is possible.

    `requirable` is the subset this gate can require metadata on: added,
    modified, renamed, type-changed and copied. Deletions are excluded from it
    because a removed file has nothing to classify -- but they stay in
    `all_changed`, so their presence still proves the increment ran.

    NUL-separated, so a filename containing spaces stays one path. Splitting on
    whitespace would let `00-governance/new policy.md` dodge the requirement.

    T (type change) is included: replacing a regular file with a symlink, or a
    symlink with a regular file, changes what the gate reads without changing
    the path. `--diff-filter=AMR` skipped exactly that, so the increment could
    report PASS while a governed path had become a link to somewhere else.
    Copies are included: with `diff.renames=copies` a new path can arrive as C,
    and a copied governed document is still a governed document.
    """
    # A ref must identify a commit, not a pathspec. Without this check,
    # `git diff <ref>` can interpret a directory such as "docs" as a path
    # filter after the three-dot diff fails, producing a false empty result.
    resolved = git(
        root, "rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}"
    )
    if resolved is None:
        raise ValueError(f"{ref!r} does not resolve to a commit")
    def names(*extra: str) -> set[str]:
        diff = git(
            root, "diff", "--name-only", "-z", *extra,
            f"{resolved}...HEAD", nul=True,
        )
        if diff is None:
            # Do not fall back to a two-dot diff: it answers a different
            # question, and a wrong answer about the changed set is worse
            # than no answer.
            raise ValueError(
                f"cannot compute {resolved}...HEAD; refusing a semantically different diff"
            )
        return {p for p in diff.split("\0") if p}

    # Every status, including D: this is the emptiness test.
    all_changed = names()
    # Only the statuses that leave a file in place to classify.
    requirable = names("--diff-filter=AMRTC")
    untracked = git(
        root, "ls-files", "-z", "--others", "--exclude-standard", nul=True
    )
    if untracked is None:
        raise ValueError("cannot enumerate untracked paths")
    new_untracked = {p for p in untracked.split("\0") if p}
    # An untracked path is an addition: it counts in both sets.
    all_changed.update(new_untracked)
    requirable.update(new_untracked)
    return all_changed, requirable


def added_paths(root: Path, ref: str) -> set[str]:
    """Paths introduced by this increment (including copies and untracked files)."""
    resolved = git(
        root, "rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}"
    )
    if resolved is None:
        raise ValueError(f"{ref!r} does not resolve to a commit")
    diff = git(
        root, "diff", "--name-only", "-z", "--diff-filter=AC",
        f"{resolved}...HEAD", nul=True,
    )
    if diff is None:
        raise ValueError(f"cannot compute added paths for {resolved}...HEAD")
    added = {p for p in diff.split("\0") if p}
    untracked = git(
        root, "ls-files", "-z", "--others", "--exclude-standard", nul=True
    )
    if untracked is None:
        raise ValueError("cannot enumerate untracked paths")
    added.update(p for p in untracked.split("\0") if p)
    return added
