"""GOV-DOC-002 steward implementation."""

from __future__ import annotations

def steward_baseline_errors(root: Path, missing: list[str]) -> list[str]:
    """DM-15b: the committed census must match the measured missing set.

    Compared on every run. The earlier revision compared only when the recorded
    `pin` equalled `HEAD^1`, which is true for the refresh commit and for
    nothing else: at any later commit a drifted census was accepted without a
    word. It had drifted -- the committed file recorded 566 steward-less
    classified documents while the tree held 529, a 37-path divergence that no
    run reported (issue #266 AC3). A census that is verified only at the moment
    it is written records what the writer saw; it does not gate anything.

    `pin` stays in the file as provenance and is not a comparison key.
    """
    path = root / STEWARD_BASELINE
    if not path.is_file():
        return []  # Bootstrap commit: the first Actions census creates this file.
    try:
        baseline = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return [f"DM-15b cannot read steward adoption baseline: {exc}"]
    recorded = baseline.get("missing") if isinstance(baseline, dict) else None
    if not isinstance(recorded, list) or any(not isinstance(item, str) for item in recorded):
        return ["DM-15b baseline missing must be a string array"]
    if sorted(recorded) != sorted(missing):
        added = sorted(set(missing) - set(recorded))
        fixed = sorted(set(recorded) - set(missing))
        drift = []
        if added:
            drift.append(
                f"{len(added)} path(s) newly missing a steward, e.g. "
                + ", ".join(added[:3])
            )
        if fixed:
            drift.append(
                f"{len(fixed)} recorded path(s) now carry one, e.g. "
                + ", ".join(fixed[:3])
            )
        return [
            "DM-15b steward adoption baseline is stale: "
            f"recorded {len(recorded)} missing path(s), measured {len(missing)}; "
            + "; ".join(drift)
            + ". Refresh it in this change with "
            "`python scripts/check_document_management.py --list-missing --json`."
        ]
    return []
