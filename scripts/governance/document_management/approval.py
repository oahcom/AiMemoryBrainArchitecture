"""GOV-DOC-002 approval implementation."""

from __future__ import annotations

def check_approval_binding(root: Path, rel: str, text: str, meta: dict,
                           is_git: bool,
                           shallow: bool = False) -> tuple[list[str], list[str], list[str]]:
    """DM-10: an Approved decision binds to a version, and must go stale.

    `unanswerable` is a third outcome beside errors and notes: a pin that does
    not resolve on truncated history. It is not a violation and not a pass, so
    the caller turns it into exit 2 (INCOMPLETE), never exit 1.
    """
    errors: list[str] = []
    notes: list[str] = []
    unanswerable: list[str] = []
    approval = dig(meta, "lifecycle", "approval") or {}
    if approval.get("decision_status") != "Approved":
        return errors, notes, unanswerable
    scheme = dig(approval, "approved_version", "scheme")
    value = dig(approval, "approved_version", "value")
    if not scheme or not value:
        return errors, notes, unanswerable  # DM-03 already reported it.
    current = body_hash(text)

    if scheme == "content-hash":
        recorded = str(value).strip().lower()
        stale = recorded != current
    else:
        if not is_git:
            notes.append(
                f"DM-10 {rel}: approval binding NOT VERIFIED (no git work tree); "
                "run the gate inside the repository"
            )
            return errors, notes, unanswerable
        # Pin to an immutable commit id. A branch or tag name can move, which
        # would silently re-point the approval at different content.
        if not COMMIT_RE.match(str(value).strip()):
            errors.append(
                f"DM-10 approved_version {value!r} must be a full 40-hex commit id, "
                "not a branch, tag or abbreviated reference"
            )
            return errors, notes, unanswerable
        commit = None
        try:
            commit = git(
                root, "rev-parse", "--verify", "--quiet", f"{value}^{{commit}}"
            )
        except GitOutputDecodeError as exc:
            unanswerable.append(f"DM-10 {rel}: {exc}")
            return errors, notes, unanswerable
        if not commit:
            # "Absent from this clone" and "never existed" are indistinguishable
            # on truncated history. Only the second is a policy violation, so
            # the first must never wear the second's message.
            if shallow:
                unanswerable.append(f"DM-10 {rel}: {SHALLOW_HISTORY_ERROR}")
            else:
                errors.append(
                    f"DM-10 approved_version {value!r} is not a commit in this repository"
                )
            return errors, notes, unanswerable
        historical = None
        try:
            historical = git(root, "show", f"{commit}:{rel}", raw=True)
        except GitOutputDecodeError as exc:
            unanswerable.append(f"DM-10 {rel}: {exc}")
            return errors, notes, unanswerable
        if historical is None or historical == "":
            # A read that produced nothing is not evidence that the file was
            # never there: "absent" is assertable only when the object is
            # genuinely absent from that commit. An object that exists but
            # yields no readable text is a decode/read failure, and it must
            # not wear the message a real absence wears.
            try:
                size = git(root, "cat-file", "-s", f"{commit}:{rel}")
            except GitOutputDecodeError as exc:
                unanswerable.append(f"DM-10 {rel}: {exc}")
                return errors, notes, unanswerable
            if size is None:
                if historical is None:
                    errors.append(
                        f"DM-10 {rel} did not exist at approved_version {value[:12]}; "
                        "the approval cannot be bound to that version"
                    )
                    return errors, notes, unanswerable
                unanswerable.append(
                    f"DM-10 {rel}: git show returned empty output for "
                    f"{value[:12]}:{rel} and git cat-file cannot size it; the "
                    "approved version could not be read"
                )
                return errors, notes, unanswerable
            if historical is None or size != "0":
                unanswerable.append(
                    f"DM-10 {rel}: git show produced "
                    f"{'no' if historical is None else 'empty'} output for "
                    f"{value[:12]}:{rel} although the blob exists ({size} bytes); "
                    "a decode or read failure is not evidence that the file was absent"
                )
                return errors, notes, unanswerable
            # An empty file is a real, readable version: hash its empty text.
            historical = ""
        stale = body_hash(historical) != current

    if not stale:
        if approval.get("approval_applicability") == "Not-Applicable-To-Current-Version":
            notes.append(
                f"DM-10 {rel}: text is unchanged since approved_version, but "
                "approval_applicability says otherwise (conservative, allowed)"
            )
        return errors, notes, unanswerable

    if dig(meta, "lifecycle", "modification_status") != "Pending-Reapproval":        errors.append(
            "DM-10 content changed after approved_version: "
            "modification_status MUST be Pending-Reapproval"
        )
    if approval.get("approval_applicability") != "Not-Applicable-To-Current-Version":
        errors.append(
            "DM-10 content changed after approved_version: approval_applicability "
            "MUST be Not-Applicable-To-Current-Version (a stale approval MUST NOT "
            "be presented as current)"
        )
    return errors, notes, unanswerable
