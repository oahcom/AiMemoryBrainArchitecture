#!/usr/bin/env python3
"""Git history provenance, bilingual gap scanning, and baseline consistency."""
from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from bilingual_config import (  # noqa: E402
    BASELINE_PATH,
    CI_BASELINE_PATH,
    EMBEDDED_BILINGUAL_SOURCES,
    EXEMPT_SUFFIXES,
    NORMATIVE_ROOTS,
    PAIR_ENFORCED_SUFFIXES,
    PAIR_EXEMPT_PREFIXES,
    PARTIAL_SIDE_BY_SIDE_PAIRS,
    ROOT,
    SELF_REGISTERED_AT_CREATION,
    side_by_side_partner,
)

_FACADE = None


def _set_facade(mod) -> None:
    global _FACADE
    _FACADE = mod


def _g(name: str, default):
    return getattr(_FACADE, name, default) if _FACADE is not None else default

GIT_TEXT_ENCODING = "utf-8"


class GitOutputDecodeError(RuntimeError):
    """Git output that is not valid UTF-8, so no verdict can be read from it.

    `subprocess(text=True)` decodes with the *locale* codec: UTF-8 on CI, GBK on
    a default Windows console. The same bytes that decode on CI raised
    UnicodeDecodeError on GBK, the reader thread died, `stdout` arrived as None,
    and the caller read "I could not decode this" as "this file does not exist"
    (DM-10 asserted a file absent from an approved version it had never read;
    AID-173 crashed outright on `git show`). Decoding is therefore always
    explicit UTF-8, and a failure raises this exception, whose message says
    "decode" and nothing that sounds like a content finding.
    """


def decode_git_output(raw: bytes, what: str) -> str:
    """Decode Git's stdout as UTF-8, never through the console's locale codec."""
    try:
        return raw.decode(GIT_TEXT_ENCODING)
    except UnicodeDecodeError as exc:
        raise GitOutputDecodeError(
            f"git output decode failed ({GIT_TEXT_ENCODING}) while reading "
            f"{what}: {exc}"
        ) from None


def _git_log_output(*args: str) -> str:
    """Read repository history for registration provenance checks.

    The bytes are decoded by decode_git_output(), so a non-UTF-8 object raises
    GitOutputDecodeError instead of arriving as None or as a crash.
    """
    result = subprocess.run(
        ["git", *args], cwd=_g("ROOT", ROOT), check=True, capture_output=True
    )
    return decode_git_output(result.stdout, "git " + " ".join(args)).strip()


SHALLOW_HISTORY_ERROR = (
    "cannot verify registration provenance on a shallow clone; "
    "run git fetch --unshallow"
)


class ShallowRepositoryError(RuntimeError):
    """Raised when provenance cannot be established from incomplete history."""


def _require_full_git_history() -> None:
    """Fail closed before deriving provenance from a potentially shallow log."""
    result = subprocess.run(
        ["git", "rev-parse", "--is-shallow-repository"],
        cwd=_g("ROOT", ROOT),
        check=True,
        capture_output=True,
        encoding=GIT_TEXT_ENCODING,
        errors="replace",
    )
    shallow = result.stdout.strip().lower()
    if shallow == "true":
        raise ShallowRepositoryError(SHALLOW_HISTORY_ERROR)
    if shallow != "false":
        raise RuntimeError(
            "Unable to determine whether the Git repository has complete history: "
            f"unexpected rev-parse output {result.stdout!r}"
        )


def _file_add_commit(source: str) -> str | None:
    """Return the newest commit that added this path (full history required)."""
    _require_full_git_history()
    commits = _git_log_output(
        "log", "--diff-filter=A", "--format=%H", "-1", "HEAD", "--", source
    )
    return commits or None


def _parse_embedded_sources_literal(content: str) -> set[str] | None:
    """Parse a literal EMBEDDED_BILINGUAL_SOURCES dict from Python source."""
    tree = ast.parse(content)
    for node in tree.body:
        target = None
        value = None
        if isinstance(node, ast.AnnAssign):
            target, value = node.target, node.value
        elif isinstance(node, ast.Assign) and len(node.targets) == 1:
            target, value = node.targets[0], node.value
        if isinstance(target, ast.Name) and target.id == "EMBEDDED_BILINGUAL_SOURCES":
            try:
                literal = ast.literal_eval(value)
            except (ValueError, SyntaxError):
                return None
            return set(literal)
    return None


def _embedded_sources_in_revision(revision: str, gate_path: str) -> set[str]:
    """Return keys in EMBEDDED_BILINGUAL_SOURCES at one Git revision."""
    content = _git_log_output("show", f"{revision}:{gate_path}")
    parsed = _parse_embedded_sources_literal(content)
    if parsed is not None:
        return parsed
    # When check_bilingual_docs.py delegates EMBEDDED_BILINGUAL_SOURCES to
    # scripts/bilingual_config.py, inspect the config module at the same revision.
    config_path = "scripts/bilingual_config.py"
    if gate_path != config_path:
        try:
            config_content = _git_log_output("show", f"{revision}:{config_path}")
        except subprocess.CalledProcessError:
            return set()
        config_parsed = _parse_embedded_sources_literal(config_content)
        if config_parsed is not None:
            return config_parsed
    return set()


def _registration_add_commit(source: str) -> str | None:
    """Return the registration commit; full Git history is required."""
    _require_full_git_history()
    gate_path = "scripts/check_bilingual_docs.py"
    commits = _git_log_output(
        "log", "--format=%H", "-S", f'"{source}"', "HEAD", "--", gate_path,
        "scripts/bilingual_config.py",
    )
    for commit in commits.splitlines():
        try:
            current_sources = _embedded_sources_in_revision(commit, gate_path)
            parent = _git_log_output("rev-parse", f"{commit}^")
            previous_sources = _embedded_sources_in_revision(parent, gate_path)
        except subprocess.CalledProcessError:
            previous_sources = set()
            current_sources = _embedded_sources_in_revision(commit, gate_path)
        if source in current_sources and source not in previous_sources:
            return commit
    return None


def check_embedded_registration_history() -> list[str]:
    """Require exemption registration to post-date file creation.

    The only same-commit cases accepted are the three explicitly identified
    legacy self-registrations above, pinned to their measured creation SHAs.
    """
    try:
        _require_full_git_history()
    except ShallowRepositoryError as exc:
        return [str(exc)]
    except (OSError, subprocess.CalledProcessError, RuntimeError) as exc:
        return [f"Unable to determine Git history completeness: {exc}"]

    errors: list[str] = []
    for source in sorted(_g("EMBEDDED_BILINGUAL_SOURCES", EMBEDDED_BILINGUAL_SOURCES)):
        try:
            file_commit = _file_add_commit(source)
            registration_commit = _registration_add_commit(source)
        except (OSError, subprocess.CalledProcessError) as exc:
            errors.append(
                f"Unable to verify embedded bilingual registration history for "
                f"{source}: {exc}"
            )
            continue
        if not file_commit or not registration_commit:
            errors.append(
                f"Unable to identify both file-creation and exemption-registration "
                f"commits for {source}; full Git history is required."
            )
            continue
        if file_commit == registration_commit:
            if _g("SELF_REGISTERED_AT_CREATION", SELF_REGISTERED_AT_CREATION).get(source) != file_commit:
                errors.append(
                    f"Embedded bilingual source {source} was registered in the "
                    f"same commit that added the file ({file_commit[:8]}). "
                    "Register it in a later commit with independent review."
                )
        elif source in _g("SELF_REGISTERED_AT_CREATION", SELF_REGISTERED_AT_CREATION):
            errors.append(
                f"SELF_REGISTERED_AT_CREATION record for {source} does not match "
                f"its actual same-commit creation/registration SHA ({file_commit}, "
                f"{registration_commit})."
            )
    return errors


def _carries_chinese(source: str) -> bool:
    """Return True when a source contains at least 100 CJK Unified Ideographs."""
    path = _g("ROOT", ROOT) / source
    if not path.is_file():
        return False
    text = path.read_text(encoding="utf-8", errors="replace")
    return sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff") >= 100


def _has_any_chinese(source: str) -> bool:
    """Return True when a source contains at least one CJK Unified Ideograph."""
    path = _g("ROOT", ROOT) / source
    if not path.is_file():
        return False
    text = path.read_text(encoding="utf-8", errors="replace")
    return any(1 for ch in text if "\u4e00" <= ch <= "\u9fff")


def _chinese_side(source: str, partner: str) -> str | None:
    """Return the member of a pair that is designated to hold the Chinese text.

    A `.zh-CN.md` member is the Chinese side wherever it appears. When neither
    member carries a language suffix, the plain `.md` root file is the Chinese
    side: that is the Shape 3 arrangement, where the root document holds the
    Chinese original and the `.en.md` sibling holds the English rendering.
    """
    for candidate in (source, partner):
        if candidate.endswith(".zh-CN.md"):
            return candidate
    for candidate in (source, partner):
        if candidate.endswith(".md") and not candidate.endswith(".en.md"):
            return candidate
    return None


def _side_by_side_bilingual(source: str) -> bool:
    """True when the pair's Chinese-designated file actually carries Chinese.

    One CJK character in that file is enough: a short but genuine translation
    must not be rejected for being brief. The >=100 threshold in
    _carries_chinese() stays for the embedded-bilingual shape only.

    Only the designated side is read. Checking "either file" let an English
    source with a stray CJK character vouch for a partner that was never
    translated, so a copy of the English text under a `.zh-CN.md` name passed
    the gate. The English side is expected to hold no CJK; it never counts.
    """
    partner = side_by_side_partner(source)
    if partner is None:
        return False
    chinese_side = _chinese_side(source, partner)
    if chinese_side is None:
        return False
    return _has_any_chinese(chinese_side)


def current_bilingual_gaps() -> set[str]:
    """Return non-exempt normative Markdown sources missing either language mirror.

    Git's index is the sole enumeration authority. Files merely present on disk,
    including ignored caches and untracked Markdown files, are not candidates.
    """
    result = subprocess.run(
        ["git", "ls-files", "-z", "--", "*.md"],
        cwd=_g("ROOT", ROOT),
        check=True,
        capture_output=True,
    )
    tracked_paths = {
        os.fsdecode(raw_path)
        for raw_path in result.stdout.split(b"\0")
        if raw_path
    }

    normative_paths = sorted(
        source
        for source in tracked_paths
        if source.endswith(".md")
        and any(source.startswith(root_name + "/") for root_name in NORMATIVE_ROOTS)
    )

    gaps: set[str] = set()
    for source in normative_paths:
        if source in _g("EMBEDDED_BILINGUAL_SOURCES", EMBEDDED_BILINGUAL_SOURCES):
            continue
        # Inventory and changed-path gates must share prefixes or pair-exempt paths become permanent gaps.
        if source.startswith(PAIR_EXEMPT_PREFIXES):
            continue
        english = _g("ROOT", ROOT) / "docs" / "en" / source
        chinese = _g("ROOT", ROOT) / "docs" / "zh-CN" / source
        mirrored = english.is_file() and chinese.is_file()
        side_by_side = side_by_side_partner(source)
        partial_side_by_side = (
            side_by_side is not None
            and frozenset((source, side_by_side)) in _g("PARTIAL_SIDE_BY_SIDE_PAIRS", PARTIAL_SIDE_BY_SIDE_PAIRS)
        )
        # Structural pairing is not enough: a side-by-side pair must carry Chinese text.
        # A pair registered as partially translated is not a pairing at all.
        paired = mirrored or (_side_by_side_bilingual(source) and not partial_side_by_side)
        if not paired and source.startswith("14-ai-development/"):
            # Shape 3: the root file IS the Chinese source and docs/en holds
            # the English side. It must be earned by actually carrying Chinese.
            paired = english.is_file() and _carries_chinese(source)
        if not paired:
            gaps.add(source)
    return gaps


def write_baseline() -> int:
    """Write the frozen inventory only from a clean working tree."""
    temporary_path: str | None = None
    try:
        status_result = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=all"],
            cwd=_g("ROOT", ROOT),
            check=True,
            capture_output=True,
            encoding=GIT_TEXT_ENCODING,
            errors="replace",
        )
        dirty_status = status_result.stdout
        if dirty_status:
            print(
                "baseline write refused: working tree is not clean; "
                "git status --porcelain --untracked-files=all:\n"
                + dirty_status.rstrip("\n"),
                file=sys.stderr,
            )
            return 2

        gaps = sorted(_g("current_bilingual_gaps", current_bilingual_gaps)())
        # "This baseline may only shrink; entries must never be added." used to
        # be a header comment with nothing behind it, so regenerating after a
        # regression raised the baseline and the gate went green over new gaps.
        # The assertion is the reason the write exists; without the old set it
        # cannot be evaluated, so a missing baseline refuses the write.
        previous = read_baseline_entries(_g("BASELINE_PATH", BASELINE_PATH))
        if previous is None:
            print(
                "baseline write refused: cannot prove the new baseline only "
                "shrinks because the current baseline is missing: "
                f"{_g("BASELINE_PATH", BASELINE_PATH).relative_to(_g("ROOT", ROOT))}",
                file=sys.stderr,
            )
            return 2
        added = sorted(set(gaps) - previous)
        if added:
            print(
                "baseline write refused: the regenerated baseline would add "
                f"{len(added)} entr{'y' if len(added) == 1 else 'ies'}; "
                "this baseline may only shrink:",
                file=sys.stderr,
            )
            for path in added:
                print(f"  + {path}", file=sys.stderr)
            return 2
        header = (
            "# Frozen inventory of pre-existing bilingual documentation gaps.\n"
            "# This baseline may only shrink; entries must never be added.\n"
            "# Regenerate only when explicitly adopting a new baseline.\n"
        )
        content = header + "\n".join(gaps) + "\n"

        _g("BASELINE_PATH", BASELINE_PATH).parent.mkdir(parents=True, exist_ok=True)

        # The temporary file MUST be in the baseline directory: os.replace()
        # must stay on the same filesystem/volume, including on Windows, where
        # a temporary file in a system-wide tmp directory may be cross-volume.
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=_g("BASELINE_PATH", BASELINE_PATH).parent,
            prefix=f".{_g("BASELINE_PATH", BASELINE_PATH).name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary_file:
            temporary_path = temporary_file.name
            temporary_file.write(content)
            temporary_file.flush()
            os.fsync(temporary_file.fileno())

        os.replace(temporary_path, _g("BASELINE_PATH", BASELINE_PATH))
        temporary_path = None
        print(f"baseline written: {len(gaps)} entries")
        return 0

    except (OSError, subprocess.CalledProcessError, RuntimeError) as exc:
        detail = str(exc)
        if isinstance(exc, subprocess.CalledProcessError):
            stdout = exc.stdout or ""
            stderr = exc.stderr or ""
            detail = (
                f"{exc}; stdout={stdout!r}; stderr={stderr!r}"
            )
        print(f"baseline write refused: {detail}", file=sys.stderr)
        return 2
    finally:
        if temporary_path is not None:
            try:
                os.unlink(temporary_path)
            except FileNotFoundError:
                pass
            except OSError as cleanup_error:
                print(
                    f"baseline write refused: unable to remove temporary file "
                    f"{temporary_path}: {cleanup_error}",
                    file=sys.stderr,
                )


def read_baseline_entries(path: Path) -> set[str] | None:
    """Read one frozen-entry file; comments and blanks are not entries."""
    if not path.is_file():
        return None
    return {
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    }


def read_baseline() -> set[str] | None:
    entries = read_baseline_entries(_g("BASELINE_PATH", BASELINE_PATH))
    if entries is None:
        print(f"::error::Required bilingual baseline is missing: {_g("BASELINE_PATH", BASELINE_PATH).relative_to(_g("ROOT", ROOT))}")
    return entries


# --- Copies of the frozen inventory -------------------------------------------
#
# The frozen inventory has exactly one authority: `scripts/ci/baselines/
# bilingual-docs.txt`, the file the `bilingual` ratchet in
# .github/workflows/gates.yml feeds to scripts/ci/gate_ratchet.py. Every other
# file in the tree that carries the same list is a copy. A copy nobody compares
# silently becomes a second pass condition -- AID-2026-172 gated only two of the
# files that carried the list, and by the time this check was widened one review
# snapshot had already drifted to 81 entries (8 absent from the authority, 4
# authority entries absent from it) with nothing red anywhere.
#
# So every copy is declared here with the rule it must satisfy:
#
#   authority   the single gate input
#   live        must hold exactly the authority's entries
#   superset    a register that must contain every authority entry
#   snapshot    a dated record of one revision; must declare that revision
#   historical  must carry BASELINE_COPY_MARKER -- it is not a gate input
#
# A file that carries the inventory and is not declared fails closed unless it
# carries the marker, so a new copy cannot appear without a decision about what
# it is. A declared copy that is not present in the tree is skipped: a file that
# does not exist cannot disagree with anything, and this keeps the check usable
# on fixture trees that carry only the two baselines.
BASELINE_COPY_MARKER = "HISTORICAL — not a gate input"

# The shapes a copy takes in this repository: one path per line, a numbered
# table row, a quoted JSON-string line, or a bulleted item.
BASELINE_COPY_ENTRY_SHAPES = (
    re.compile(r"^(?P<entry>[0-9]{2}-[A-Za-z0-9._/-]+\.[A-Za-z0-9]+)$"),
    re.compile(r"^\|\s*[0-9]{1,3}\s*\|\s*`(?P<entry>[^`]+)`\s*\|"),
    re.compile(r'^"(?P<entry>[^"]+)",?$'),
    re.compile(r"^[-*]\s+`(?P<entry>[^`]+)`$"),
    re.compile(r"^[-*]\s+(?P<entry>[0-9]{2}-[A-Za-z0-9._/-]+\.[A-Za-z0-9]+)$"),
    re.compile(r"^[0-9]{1,3}[.)]\s+`?(?P<entry>[0-9]{2}-[A-Za-z0-9._/-]+\.[A-Za-z0-9]+)`?$"),
)

# A dated scan record declares the revision it was taken at; that declaration is
# what makes it a snapshot rather than a list that someone will later trust.
BASELINE_COPY_SNAPSHOT_DECLARATION = re.compile(
    r"^-\s*(Source revision[\s\S]{0,40}?|扫描源 Commit[\s\S]{0,20}?:)\s*`[0-9a-f]{40}`",
    re.MULTILINE,
)

BASELINE_COPIES: tuple[tuple[str, str, str], ...] = (
    (
        "scripts/ci/baselines/bilingual-docs.txt",
        "authority",
        "the only gate input; read by the `bilingual` ratchet in gates.yml",
    ),
    (
        "scripts/bilingual-baseline.txt",
        "live",
        "read by this gate's frozen-baseline comparison",
    ),
    (
        "14-ai-development/governance-register/evidence/main-paths.json",
        "superset",
        "the governance register of main-branch paths: all 803 of them, of which "
        "the 77 frozen entries are a subset; it is a register, not a list copy",
    ),
    (
        "00-governance/reports/gov-doc-001-full-scan-2026-11-20.md",
        "snapshot",
        "83 findings at source revision 568b847c, dated 2026-11-20; a scan "
        "record, not a gate input",
    ),
    (
        "reviews/bmcp-architecture-followup/BMCP-ARCH-001.en.md",
        "historical",
        "81 findings at frozen base c58878f, measured 2026-11-22; marked, not a "
        "gate input",
    ),
    (
        "reviews/bmcp-architecture-followup/BMCP-ARCH-001.zh-CN.md",
        "historical",
        "the zh-CN side of the same 81-finding snapshot at c58878f; marked, not "
        "a gate input",
    ),
)

# Files larger than this are not inventory copies worth reading on every run.
BASELINE_COPY_MAX_BYTES = 1_500_000


def _display_path(path: Path) -> str:
    """Repository-relative name for a message; the path itself when it is outside ROOT.

    Fixture tests replace ROOT with a temporary directory while the module
    constants keep pointing at this checkout, so a message must never raise
    merely because the two disagree.
    """
    try:
        return path.relative_to(_g("ROOT", ROOT)).as_posix()
    except ValueError:
        return path.as_posix()


def _copy_location(relative: str) -> Path:
    """Resolve one declared copy, honouring the module constants under test.

    A fixture may replace ROOT with a temporary directory and leave the two
    baseline constants pointing at this checkout; the constants still name the
    declared copies, so they are matched by suffix before the ROOT-relative
    fallback is tried.
    """
    candidates = (_g("CI_BASELINE_PATH", CI_BASELINE_PATH), _g("BASELINE_PATH", BASELINE_PATH))
    for candidate in candidates:
        try:
            if candidate.relative_to(_g("ROOT", ROOT)).as_posix() == relative:
                return candidate
        except ValueError:
            continue
    for candidate in candidates:
        if "/" + relative in candidate.as_posix():
            return candidate
    return _g("ROOT", ROOT) / relative


def _copy_text(relative: str) -> str | None:
    """Read one copy; None when the file is not present in this tree."""
    path = _copy_location(relative)
    if not path.is_file():
        return None
    return path.read_text(encoding="utf-8")


def inventory_entries_in(text: str) -> set[str]:
    """Read the entries a copy lists: bare lines, table rows, JSON strings, bullets."""
    entries: set[str] = set()
    for line in text.splitlines():
        stripped = line.strip()
        for shape in BASELINE_COPY_ENTRY_SHAPES:
            match = shape.match(stripped)
            if match:
                entries.add(match.group("entry"))
                break
    return entries


def _tracked_paths() -> list[str]:
    """Tracked paths, or none when this tree is not a Git checkout (fixtures)."""
    try:
        completed = subprocess.run(
            ["git", "ls-files", "-z"], cwd=_g("ROOT", ROOT), check=True, capture_output=True
        )
    except (OSError, subprocess.CalledProcessError):
        return []
    return [
        chunk.decode("utf-8", "surrogateescape")
        for chunk in completed.stdout.split(b"\0")
        if chunk
    ]


def _undeclared_copies(authority: set[str], declared: set[str]) -> list[tuple[str, int]]:
    """Every other tracked file that carries most of the frozen inventory."""
    threshold = max(1, (len(authority) + 1) // 2)
    found: list[tuple[str, int]] = []
    for relative in sorted(_tracked_paths()):
        if relative in declared:
            continue
        path = _g("ROOT", ROOT) / relative
        try:
            if not path.is_file() or path.stat().st_size > BASELINE_COPY_MAX_BYTES:
                continue
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        matched = len(inventory_entries_in(text) & authority)
        if matched >= threshold:
            found.append((relative, matched))
    return found


def check_baseline_copies_agree() -> list[str]:
    """Fail when any copy of the frozen inventory diverges from the authority.

    `scripts/ci/baselines/bilingual-docs.txt` is the single authority. Every
    other file that carries the same list is compared against it by the role
    declared in BASELINE_COPIES:

    * `live` copies must hold exactly the authority's entries. Each entry that
      is on one side and not the other is reported on its own.
    * `superset` registers must contain every authority entry.
    * `snapshot` records must still declare the revision they were taken at.
    * `historical` snapshots must carry BASELINE_COPY_MARKER; their measured
      drift against the authority is printed as a notice, not as an error,
      because they are not gate inputs.
    * any undeclared file that carries the inventory fails closed unless it
      carries the marker, so a new copy cannot appear without a decision.

    This adds no new pass condition to any existing gate: the authority and the
    live copy are equal on main, so the outcome is exactly what it was before.
    It refuses to let a copy disagree, and refuses to let a copy exist that the
    tree has not declared.
    """
    authority = read_baseline_entries(_g("CI_BASELINE_PATH", CI_BASELINE_PATH))
    if authority is None:
        return [
            "Required bilingual ratchet baseline is missing: "
            f"{_display_path(_g("CI_BASELINE_PATH", CI_BASELINE_PATH))}"
        ]
    authority_label = _display_path(_g("CI_BASELINE_PATH", CI_BASELINE_PATH))

    errors: list[str] = []
    declared = {relative for relative, _role, _reason in BASELINE_COPIES}
    for relative, role, _reason in BASELINE_COPIES:
        if role == "authority":
            continue
        if role == "live":
            entries = read_baseline_entries(_copy_location(relative))
            if entries is None:
                errors.append(f"Required bilingual baseline is missing: {relative}")
                continue
            for path in sorted(entries - authority):
                errors.append(
                    "Bilingual baseline copies disagree; present only in "
                    f"{relative}: {path}"
                )
            for path in sorted(authority - entries):
                errors.append(
                    "Bilingual baseline copies disagree; present only in "
                    f"{authority_label}: {path}"
                )
            continue

        text = _copy_text(relative)
        if text is None:
            continue
        entries = inventory_entries_in(text)
        if role == "superset":
            for path in sorted(authority - entries):
                errors.append(
                    f"Frozen inventory entry absent from this register: "
                    f"{relative}: {path}"
                )
        elif role == "snapshot":
            if not BASELINE_COPY_SNAPSHOT_DECLARATION.search(text):
                errors.append(
                    f"{relative} carries the frozen inventory but no longer "
                    "declares the source revision it was taken at; a scan "
                    "record without its revision is a list someone will trust"
                )
        elif role == "historical":
            if BASELINE_COPY_MARKER not in text:
                errors.append(
                    f"{relative} carries the frozen inventory but is not marked "
                    f"'{BASELINE_COPY_MARKER}'"
                )
                continue
            print(
                f"::notice::{relative}: '{BASELINE_COPY_MARKER}'; lists "
                f"{len(entries)} inventory-shaped entries file-wide, "
                f"{len(entries - authority)} of them absent from "
                f"{authority_label}, and "
                f"{len(authority - entries)} authority entries absent here -- "
                "informational only, never a pass condition"
            )

    for relative, matched in _undeclared_copies(authority, declared):
        text = (_g("ROOT", ROOT) / relative).read_text(encoding="utf-8")
        if BASELINE_COPY_MARKER in text:
            print(
                f"::notice::{relative}: undeclared snapshot marked "
                f"'{BASELINE_COPY_MARKER}'; {matched} entries -- informational only"
            )
            continue
        errors.append(
            f"{relative} carries {matched} of the {len(authority)} frozen "
            f"inventory entries but is not a declared copy; make it match "
            f"{authority_label} or mark it '{BASELINE_COPY_MARKER}'"
        )
    return errors
