# Owner Decision — AID-2026-466 duplicate PR_BOUND events

**Date:** 2026-12-01  
**Work Item:** AID-2026-466

## Decision

**Maintain the existing AID-2026-466 claim record and both existing PR_BOUND events. Do not append an ABANDONED event. Do not delete, rewrite, or deduplicate either event.**

The claim record remains the authoritative direct binding to PR #1818:

- `issue_number: 1701`
- `pull_request_number: 1818`
- `source_branch: fix/1701-review-contract-migration`

PR #1881 is closed and unmerged. The two PR_BOUND events referring to #1881 do not establish a valid unique event-based binding.

## Basis

The event authorization rule is cardinality-based:

`event_binds_claim()` authorizes an event binding only when `len(matching) == 1`.

Both existing events are v1 events with:

- `related_pr: 1881`
- `claim_ref_sha: 0230fbeee04b2486e90987acbbdb95327f69abb9`

For v1 events, `event_matches_claim_identity()` returns `True` without comparing the v2 identity fields. Consequently, both events enter the matching set. The matching count is two, not one, and event-based authorization therefore fails.

This does not invalidate the direct binding already present in the A record: `claim.pull_request_number` remains `1818`. The event-based authorization path and the direct-record authorization path must not be conflated.

## Why no deduplication

The event refs are append-only historical evidence. Removing one would rewrite the audit history to make the current matching count appear valid. That would conceal the duplicate write rather than preserve the evidence of what occurred.

An ABANDONED event is also not appropriate. The existing evidence establishes duplicate event writes, not an Owner decision to abandon the work item. Adding a terminal event would introduce a new lifecycle assertion unsupported by the facts and would not repair the historical event cardinality.

## Future handling

Do not issue another PR_BOUND event for AID-2026-466.

For any future binding attempt involving this work item:

1. Inspect the A record and all event refs before invoking the writer.
2. If the A record already contains the intended direct PR binding, use that existing binding; do not append another event as a duplicate representation.
3. If event-based authorization is required, require exactly one matching event and validate its identity fields according to its schema version.
4. If a duplicate event is created, preserve all event refs, report event-based authorization as unavailable because the matching count is not exactly one, and do not delete or rewrite events to manufacture uniqueness.
5. Any future lifecycle change must use an explicitly supported, authorized state-transition mechanism; do not infer abandonment from duplicate events.

**Final disposition:** AID-2026-466 remains CLAIMED with its existing direct PR #1818 binding. Both PR_BOUND events remain immutable historical evidence. No ABANDONED event is authorized by this decision.
