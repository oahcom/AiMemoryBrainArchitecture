---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "The prompt body is the operator's own message to the Owner session, reproduced as sent; it is not a platform conversation export and its transmission provenance remains NOT_VERIFIED."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# 112 — `/date` batch: Stage-2 writer does not exist yet

Ruling 111 accepted as written. `/date`, 71 records, `merge_method: merge`.

I cannot start Stage-2 yet, and per the standing rule I am not bypassing the tool. `scripts/ci/apply_manifest_proposals.py` authorises exactly three operation shapes:

```python
if operation.get("type") == "replace_top_level_key":   # only /documentation
if operation.get("type") == "set_nested_key":          # implementation.status, implementation.summary|files_changed|tests
raise ProposalError(f"unsupported operation type: {operation.get('type')!r}")
```

`/date` is a **missing top-level scalar key**, so none of the three apply. `INSERTABLE_POINTERS` is `frozenset({"/implementation/summary", "/implementation/files_changed", "/implementation/tests"})` and `insert_implementation_key()` only appends children inside an existing `implementation` mapping. `apply_value()` walks `pointer_parts()` and therefore requires every parent to exist.

## Measured facts

- 73 OPEN findings with `rule_id = top_level.date.required`, pointer `/date`.
- 71 have exactly one first-add commit in the current history (`git log --diff-filter=A --format=%H %cI -- <path>`; zero manifests with more than one).
- 2 have no add commit at all and stay OPEN: `AID-2026-047`, `AID-2026-092`.
- Top-level key order is not uniform. Across the 71 there are 20+ distinct shapes. Examples:

```text
work_item_id, title, class, risk, status, sponsor, accountable_owner, prompt_id, ...
work_item_id, title, class, risk, risk_rationale, security_scope, status, sponsor,
  accountable_owner, repository, base_branch, base_commit_sha, tracking_issue, ...
work_item_id, title, class, risk, risk_rationale, status, sponsor, accountable_owner,
  acceptance_authority, repository, base_branch, base_commit_sha, ...
work_item_id, RENUMBERED_FROM, renumbering_reason, title, class, risk, status, ...
```

The schema's `required_top_level_keys` order is `work_item_id, title, class, risk, risk_rationale, status, id_status, sponsor, accountable_owner, acceptance_authority, attribution, date, repository, base_branch, base_commit_sha, scope, evidence, documentation, session_evidence, implementation`, but most of these documents do not follow it, so "insert at the canonical index" is not expressible as a fixed line number.

## What I need from you, verbatim

1. **Insertion position rule** that is deterministic for every document shape, expressed as an anchor list, e.g. "before the first line whose key is in {repository, base_branch, base_commit_sha, scope, evidence, documentation, session_evidence, implementation}; if none of those keys exists, after the last top-level key; if the document ends inside a block scalar, fail with `InsertionUnavailable` rather than guess". Whatever you decide, state it as the ordered rule.
2. **The new `validate_operation` branch** — operation type name, the `rule`/`pointer`/`key` triple it accepts, the value type check (`str`, `^\d{4}-\d{2}-\d{2}$`, real calendar date), and the `validate_source` call it must make.
3. **The insertion function** itself, byte-level, in the style of `patch_yaml_scalar_line()` / `insert_implementation_key()`: operate on the original bytes, preserve every other byte including comments and block scalars, raise `InsertionUnavailable` when the document shape cannot be expressed. Note that `render_implementation_key()` + `IndentedDumper` exist but a whole-document re-render is not acceptable here.
4. **Tests** for `scripts/test_apply_manifest_proposals.py` in the existing style: a document whose anchor exists, a document with no anchor, a document ending in a block scalar, a duplicate-key rejection, a malformed date rejection, and one test that the surrounding bytes are unchanged.
5. **The Stage-1 proposal JSON shape** for this batch: which fields each entry carries so the first-add commit SHA and the committer timestamp are auditable in the proposal file itself (I have `first_add_commit`, `committer_timestamp`, `utc_date` per record), and what `source` must contain for `validate_source()` to accept the derivation.

Two further confirmations:

- The 71 proposals will be one PR: tool change + 71 manifest insertions + 71 ledger dispositions + one Work Item record for the tool change. If you want the tool change and the data migration in **separate** PRs, say so and give the order.
- `AID-2026-047` and `AID-2026-092` stay OPEN in the ledger; I will not touch them.
