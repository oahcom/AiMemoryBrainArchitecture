---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "Implementation behavior and local test measurements are coordinator-reported. The session identifier is supplied, but original platform-transmitted prompt bytes and prompt provenance are not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-902 — Session evidence

## 1. Session role / use case

Authoring and arbitration of a single governance repair: the four
non-resolvable `review.evidence_refs` entries in
`14-ai-development/work-items/AID-2026-517/manifest.yaml`.

## 2. Executing AI session

- Authoring / arbitration session (ChatGPT): `6b0ec96f-cb28-83e9-8c96-92a1c928b3bd`
- Operator that applied the patch, ran the local gate and recorded results:
  delegated operator (`USER-PRINCIPAL-DELEGATED`).
- Prompt provenance: NOT_VERIFIED. The prompt snapshot is
  `prompt-v1.md` in this directory; its SHA-256 and Git blob identity are
  pinned in `manifest.yaml`.

## 3. Actual AI input

The real CI annotation and log excerpt supplied to the session:

```
##[error]review contract regression: '14-ai-development/work-items/AID-2026-517/manifest.yaml': REVIEW_EVIDENCE_REFS_INVALID
review_contract_baseline_entries=1095
review_contract_base_findings=1113
review_contract_head_findings=1
review_contract_new_findings=1
```

Per-reference resolution measured with `git cat-file -e HEAD:<ref>`:

```
OK    14-ai-development/work-items/AID-2026-517/prompt-v1.md
MISS  git diff 07b7ddba4 74bed70d5 -- crates/bmcp-protocol
MISS  PR #1854 deterministic check-run conclusions at 74bed70d5
MISS  cargo test -p bmcp-protocol --test engineering_memory: 16 passed, 0 failed at 74bed70d5
MISS  Independent review verdict APPROVE; AC1-AC4 PASS
```

The relevant part of the enforcing scanner
(`scripts/ci/check_repository_hygiene.py`) was supplied verbatim, including
`REVIEW_EVIDENCE_URL_RE` and the `_review_findings` evidence-resolution loop.

## 4. AI-visible output

The session's verdict: the root cause is four prose/command strings stored in
a field that the scanner resolves as repository paths or in-repository GitHub
URLs. The prescribed minimal repair: replace those four entries with the
sibling `session-evidence.md`, the merged pull request
`https://github.com/oahcom/AiMemoryBrainArchitecture/pull/1854` and the merged
commit
`https://github.com/oahcom/AiMemoryBrainArchitecture/commit/74bed70d506b86aad8c32c5c639863f1183865d6`,
keeping `review.status`, both reviewed SHAs and all historical claims intact.

## 5. Operator execution record

1. Applied the four-entry replacement to
   `14-ai-development/work-items/AID-2026-517/manifest.yaml`.
2. Ran
   `python -X utf8 scripts/ci/check_repository_hygiene.py --base 0a8d3a597fde21478772107cafc04c729f47b290 --head <candidate>`:
   exit 0, `review_contract_violation_count=0`,
   `review_contract_new_findings=0`.
3. Recorded this work item, its prompt snapshot and this evidence file;
   updated `INDEX.md`.

## 6. Scope boundary

No checker, workflow, `on:` declaration, job name, branch protection,
ruleset, required-context inventory or baseline file was changed. No failing
required context was reclassified as exempt, skipped or passing. No
independent review or Owner acceptance is claimed.
