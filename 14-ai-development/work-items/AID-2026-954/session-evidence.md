# Session evidence — AID-2026-954

## What this work item is

A registration-only follow-up to the merged repair of `AID-2026-830`.

`AID-2026-830` (the shipped `render_work_item_index.py --prune` work item) carried a
`session_evidence[0]` entry with `implementing_ai_session: NOT_RECORDED` but no
`session_reference_status`, which `scripts/ci/check_session_identity.py` treats as a
required field. Pull request #2265 added that single field and was squash-merged into
`main` as `4511b527453ea776beb8a1bce2c3f14975709044` at `2026-12-02T11:51:29Z`; the
fix is on `main` and is **not** reverted or re-applied here.

## Why a second AID exists

Owner ruling (verdict A, `D:\code\chatgpt-session-ops\scripts\accounts\acct3\replies\reply-6b0ce1c9-194403.md`):
every subsequent repair pull request takes a new AID, because a claim record is
create-only and manifest ownership binds to the pull request that created the claim.
Reusing the merged `AID-2026-830` therefore cannot satisfy this pull request's own
claim ownership, and its violations cannot be excused as base debt.

## Disposition of the original claim

`refs/heads/aid-claims/AID-2026-830` and its `work-item-claims` ledger row are
**preserved**. They are not migrated, not re-pointed, not overwritten and not deleted
by this work item. `AID-2026-954` is an independent create-only claim on its own ref.

## Scope of this pull request

- `14-ai-development/work-items/AID-2026-954/manifest.yaml` (new)
- `14-ai-development/work-items/AID-2026-954/session-evidence.md` (new, this file)
- `14-ai-development/work-items/AID-2026-954/prompt-v1.md` (new)
- `14-ai-development/work-items/INDEX.md` (one appended row)

No `crates/` change, no `scripts/` change, no edit to `AID-2026-830`, no edit to
`AID-2026-930`, no merge and no force push.

## Session identity

implementing_ai_session: NOT_RECORDED

The executing session's platform identifier was not exposed to this subagent, so the
manifest pairs the `NOT_RECORDED` sentinel with `session_reference_status: NOT_RECORDED`.
`session_evidence_ref` points back at this file, which is inside the work-item
directory, as the identity ratchet requires for a recorded identity.

## Verification

- `python -X utf8 scripts/ci/check_session_identity.py` — see the pull request body for
  the exit code recorded on this head; `AID-2026-954` declares
  `session_reference_status: NOT_RECORDED` with the matching sentinel, so the entry is
  well formed.
- `python -X utf8 scripts/render_work_item_index.py --check` — exit 0 after `--write`
  appended this AID's row.
- `python -X utf8 scripts/ci/check_line_endings.py` — exit 0.
- `python -X utf8 scripts/ci/claim_work_item.py --id AID-2026-954 --pull-request <PR>`
  — claim recorded; the exact exit code and the ledger disposition are reported in the
  pull request body.
