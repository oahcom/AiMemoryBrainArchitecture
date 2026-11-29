# Claim events

Append-only audit records. One event per ref:
`refs/heads/aid-claim-events/<work_item_id>/<event_id>` pointing to an
immutable commit that contains
`scripts/ci/aid-claims/events/<work_item_id>/<event_id>.yaml`.

Required fields: `work_item_id`, `event_type`, `actor`, `created_at`, `reason`,
`related_pr`, `claim_ref_sha`.

Allowed `event_type` values: `RENEWED`, `PR_BOUND`, `ABANDONED`, `EXPIRED`.

An event never rewrites the initial claim record. Status is derived from the
initial claim, the events, and GitHub-verifiable state (see
`scripts/ci/aid-claims/schema.yaml`).
