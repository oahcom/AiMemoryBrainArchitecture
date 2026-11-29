# Claim records

One immutable file per claimed work-item id: `<work_item_id>.yaml`.

The file is created inside the commit that `refs/heads/aid-claims/<work_item_id>`
points to, and that commit is never amended. Nothing in this directory on `main`
is authoritative: a record here is a copy only if a migration commit put it
there. Read the record from the claim ref, never from `main`.

Record schema and field constraints: `scripts/ci/aid-claims/schema.yaml`.
