from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path

_NORMATIVE_LANGS = frozenset({"en", "zh-CN"})


def ensure_scripts_on_syspath(scripts_dir: Path | str | None = None) -> Path:
    if scripts_dir is not None:
        target = Path(scripts_dir).resolve()
    else:
        here = Path(__file__).resolve().parent
        if here.name == "scripts":
            target = here
        elif (here / "scripts").is_dir():
            target = (here / "scripts").resolve()
        elif (here.parent / "scripts").is_dir():
            target = (here.parent / "scripts").resolve()
        else:
            target = (Path.cwd() / "scripts").resolve()
    target_str = str(target)
    if target_str not in sys.path:
        sys.path.insert(0, target_str)
    return target


def _is_existing_normative_mirror(rel_path: str) -> bool:
    normalized = rel_path.replace("\\", "/").strip()
    parts = [part for part in normalized.split("/") if part and part != "."]
    if len(parts) < 3 or any(part == ".." for part in parts):
        return False
    return parts[0] == "docs" and parts[1] in _NORMATIVE_LANGS


def current_bilingual_gaps(root: Path) -> dict[str, list[str]]:
    repo_root = Path(root).resolve()
    proc = subprocess.run(["git", "ls-files", "-z"], cwd=repo_root, capture_output=True, check=True)
    tracked_paths = [entry.decode("utf-8", errors="surrogateescape").replace("\\", "/") for entry in proc.stdout.split(b"\x00") if entry]
    md_files = [rel for rel in tracked_paths if Path(rel).suffix.lower() == ".md"]
    tracked_md_set = set(md_files)
    governed_files = sorted(rel for rel in md_files if not _is_existing_normative_mirror(rel))
    gaps: dict[str, list[str]] = {}
    for rel in governed_files:
        missing = [m for m in (f"docs/en/{rel}", f"docs/zh-CN/{rel}") if m not in tracked_md_set]
        if missing:
            gaps[rel] = missing
    return gaps


def _strip_first_yaml_front_matter(normalized_text: str) -> str:
    lines = normalized_text.split("\n")
    if not lines or lines[0].rstrip(" \t") != "---":
        return normalized_text
    for idx in range(1, len(lines)):
        if lines[idx].rstrip(" \t") in ("---", "..."):
            return "\n".join(lines[idx + 1 :])
    return normalized_text


def compute_normalized_body_hash(text: str) -> str:
    if text.startswith("\ufeff"):
        text = text[1:]
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    body = _strip_first_yaml_front_matter(normalized)
    return hashlib.sha256(body.encode("utf-8")).hexdigest()
