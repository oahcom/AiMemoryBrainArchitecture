"""Small cohesive helpers shared by the traceability checker.

Kept separate from the CLI and rule engine so the checker facade remains
below the repository's single-file size limit.
"""
from __future__ import annotations

import json
import re
import stat
from pathlib import Path
from typing import Dict, List, Optional, Tuple


LEGACY_AID_KEY_IDS = {
    "AID-2026-014",
    "AID-2026-023",
    "AID-2026-026",
}


def reject_symlink_path(path, label: str) -> None:
    """Reject a symlink itself (including dangling links) before I/O."""
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:
        return
    if stat.S_ISLNK(mode):
        raise ValueError("refusing symlink {}: {}".format(label, path))


def safe_work_item_manifest_path(
    repository_root: Path, relative_to_work_items: str
) -> Optional[Path]:
    """Resolve an INDEX target within work-items, rejecting symlink components."""
    work_items_root = repository_root / "14-ai-development/work-items"
    if not isinstance(relative_to_work_items, str) or not relative_to_work_items:
        return None

    relative = Path(relative_to_work_items)
    if relative.is_absolute() or ".." in relative.parts:
        return None

    current = work_items_root
    try:
        if stat.S_ISLNK(work_items_root.lstat().st_mode):
            raise ValueError("refusing symlink work-items directory")
    except FileNotFoundError:
        return None

    for part in relative.parts:
        current = current / part
        try:
            if stat.S_ISLNK(current.lstat().st_mode):
                raise ValueError("refusing symlink INDEX target {}".format(relative))
        except FileNotFoundError:
            continue

    resolved_root = work_items_root.resolve()
    resolved = (work_items_root / relative).resolve()
    try:
        resolved.relative_to(resolved_root)
    except ValueError:
        return None
    return resolved

def sanitize_index_text(text: str) -> str:
    """Remove HTML comments and fenced code while preserving line positions."""
    lines = text.splitlines(keepends=True)
    sanitized = []
    in_html_comment = False
    in_fence = False

    for line in lines:
        body = line.rstrip("\r\n")
        ending = line[len(body):]

        if in_fence:
            if re.match(r"^[ \t]{0,3}```", body):
                in_fence = False
            sanitized.append(" " * len(body) + ending)
            continue

        if not in_html_comment and re.match(r"^[ \t]{0,3}```", body):
            in_fence = True
            sanitized.append(" " * len(body) + ending)
            continue

        result = []
        position = 0

        while position < len(body):
            if in_html_comment:
                end = body.find("-->", position)
                if end == -1:
                    result.extend(" " * (len(body) - position))
                    position = len(body)
                else:
                    result.extend(" " * (end + 3 - position))
                    position = end + 3
                    in_html_comment = False
                continue

            start = body.find("<!--", position)
            if start == -1:
                result.append(body[position:])
                position = len(body)
            else:
                result.append(body[position:start])
                result.append(" " * 4)
                position = start + 4
                in_html_comment = True

        sanitized.append("".join(result) + ending)

    return "".join(sanitized)



def verdict(reporter: Reporter) -> Tuple[str, int]:
    """Map the measured state to one word and one exit code.

    The word and the code are derived from the same predicate so the text
    cannot contradict the exit status.
    """
    if reporter.errors:
        return "FAIL", 1

    if reporter.indeterminate:
        return "INCOMPLETE", 2

    return "PASS", 0


def summarize(
    reporter: Reporter,
    requirement_count: int,
    work_item_count: int,
) -> int:
    word, code = verdict(reporter)

    reporter.warning_stream.write(
        "{} TRACEABILITY: {} requirements / {} work items / {} errors / "
        "{} warnings\n".format(
            word,
            requirement_count,
            work_item_count,
            reporter.errors,
            reporter.warnings,
        )
    )

    return code


def stage0_identity_error(aid: str, fields: Dict[str, Optional[str]]) -> Optional[str]:
    """Validate the two historical Stage 0 identity layouts."""
    top_id = fields.get("work_item_id")
    nested_id = fields.get("work_item.proposed_id")
    if top_id and nested_id and top_id != nested_id:
        return "conflicting work_item_id {!r} and work_item.proposed_id {!r}".format(
            top_id, nested_id
        )
    manifest_id = top_id or nested_id
    title = fields.get("title") or fields.get("work_item.title")
    required = {
        "work_item_id/work_item.proposed_id": manifest_id,
        "title/work_item.title": title,
        "registration_status": fields.get("registration_status"),
        "date": fields.get("date"),
    }
    missing = [key for key, value in required.items() if not value]
    if missing:
        return "missing required identity fields: {}".format(", ".join(missing))
    if manifest_id != aid:
        return "identity {!r} does not match directory".format(manifest_id)
    return None


def manifest_identity_error(
    aid: str, fields: Dict[str, Optional[str]]
) -> Optional[str]:
    """Shared fail-closed identity policy for renderer and traceability."""
    if fields.get("record_type") == "STAGE_0_WORK_ITEM_REGISTRATION":
        return stage0_identity_error(aid, fields)

    has_work_item_id = "work_item_id" in fields
    has_aid = "aid" in fields
    if has_work_item_id and has_aid:
        return "contains both work_item_id and aid"
    if has_work_item_id:
        manifest_id = fields.get("work_item_id")
        if manifest_id != aid:
            return "work_item_id={!r} does not match directory".format(manifest_id)
        return None
    if has_aid:
        if aid not in LEGACY_AID_KEY_IDS:
            return "uses non-normative aid key outside the explicit legacy compatibility list"
        if fields.get("aid") != aid:
            return "aid={!r} does not match directory".format(fields.get("aid"))
        return None
    return "has no recognized identity key (work_item_id required)"


def stage0_nested_scalars(lines: List[str]) -> Dict[str, Optional[str]]:
    """Read the two identity scalars in the historical nested Stage 0 shape."""
    found: Dict[str, Optional[str]] = {}
    in_work_item = False
    for line in lines:
        if not line or line.lstrip().startswith("#"):
            continue
        if line.startswith("work_item:") and line[10:].strip() in ("", "{}"):
            in_work_item = True
            continue
        if not line[0].isspace():
            in_work_item = False
        elif in_work_item:
            match = re.match(r"^\s{2}(proposed_id|title):\s*(.*?)\s*$", line)
            if match:
                key, value = "work_item." + match.group(1), match.group(2)
                if key in found:
                    raise ValueError("duplicate nested Stage 0 key %s" % key)
                if value.startswith('"'):
                    value = json.loads(value)
                elif value.startswith("'") and value.endswith("'"):
                    value = value[1:-1].replace("''", "'")
                else:
                    value = re.split(r"\s+#", value, maxsplit=1)[0].strip()
                found[key] = value or None
    return found


def validate_linked_work_item(
    root, work_item_id, requirement_id, index_text, reporter,
    parse_manifest, validate_identity, check_failure_type,
) -> None:
    """Validate a registry link against a manifest first, then legacy INDEX."""
    try:
        aid_directory = safe_work_item_manifest_path(root, work_item_id)
        if aid_directory is None:
            reporter.error("T-03 {} has unsafe Work Item directory {}".format(
                requirement_id, work_item_id
            ))
            return
        if aid_directory.is_dir():
            manifest_path = safe_work_item_manifest_path(
                root, work_item_id + "/manifest.yaml"
            )
            if manifest_path is None:
                reporter.error("T-03 {} has unsafe manifest path for {}".format(
                    requirement_id, work_item_id
                ))
                return
            if manifest_path.exists():
                if not manifest_path.is_file():
                    reporter.error("T-03 {} manifest for {} is not a regular file".format(
                        requirement_id, work_item_id
                    ))
                    return
                try:
                    fields = parse_manifest(manifest_path)
                except check_failure_type as exc:
                    reporter.error("T-03 {} has invalid manifest for {}: {}".format(
                        requirement_id, work_item_id, exc
                    ))
                    return
                if not validate_identity(
                    work_item_id, fields, manifest_path, reporter, root
                ):
                    reporter.error(
                        "T-03 {} links {} with an invalid manifest identity".format(
                            requirement_id, work_item_id
                        )
                    )
                return

        index_match = re.search(
            r"\[\s*" + re.escape(work_item_id) + r"\s*\]\(([^)]+)\)",
            index_text or "",
        )
        if not index_match:
            reporter.error("T-03 {} links {} but it has neither a valid manifest "
                           "nor an INDEX.md entry".format(requirement_id, work_item_id))
            return

        index_target = index_match.group(1).strip()
        target_path = safe_work_item_manifest_path(root, index_target)
        if target_path is None:
            reporter.error("T-03 {} has unsafe INDEX path for {}: {}".format(
                requirement_id, work_item_id, index_target
            ))
            return
        target_parts = Path(index_target).parts
        if not target_parts or target_parts[0] != work_item_id:
            reporter.error("T-03 {} INDEX target for {} does not match its AID path: {}".format(
                requirement_id, work_item_id, index_target
            ))
            return
        if not target_path.exists():
            reporter.error("T-03 {} INDEX target for {} does not exist: {}".format(
                requirement_id, work_item_id, index_target
            ))
    except ValueError as exc:
        reporter.error("T-03 {} unsafe Work Item registration for {}: {}".format(
            requirement_id, work_item_id, exc
        ))
