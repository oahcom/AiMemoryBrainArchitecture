from __future__ import annotations

from typing import Callable


def reject_candidate_in_tree_ledger(
    base: str,
    head: str,
    registry: str,
    blob_at_fn: Callable[[str, str], str | None],
    incomplete_exc: type[Exception],
) -> None:
    """Fail closed when a candidate introduces an in-tree claim ledger.

    ``origin/work-item-claims`` (``--registry-ref``) is the sole long-term
    out-of-tree authoritative projection ledger; one-time in-tree ledger bootstrap
    is formally retired (Issue #2025).
    """
    if blob_at_fn(base, registry) is None and blob_at_fn(head, registry) is not None:
        raise incomplete_exc(
            f"registry {registry} is absent from the target tree {base} "
            "but present in the candidate; in-tree ledger bootstrap is "
            "retired — origin/work-item-claims (--registry-ref) is the sole "
            "authoritative out-of-tree ledger"
        )
