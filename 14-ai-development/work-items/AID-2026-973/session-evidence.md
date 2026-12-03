---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Session role / use case

Post-merge backfill authoring session for `AID-2026-973`, concerning the FTS5-ERASURE documentation and implementation-comment alignment already merged in PR #2442.

The original PR #2442 merged with `Work Item ID: NONE` and no AID attribution. This work item records the already completed change retrospectively. It is not an attribution repair for PR #2442, and it does not claim that the original PR carried this AID.

implementing_ai_session: ChatGPT session `6b10e067-d8e0-83ec-85c0-b9d15b9e29c4` (account `acct2`).

## Original PR #2442 merge facts

The following facts were measured for PR #2442:

- State: `MERGED`
- `mergedAt`: `2026-12-03T05:39:28Z`
- `mergedBy`: `oahcom`
- `headRefOid`: `308106e25f6cb4d3c3bbedc88013bdd343b6b8c8`
- `baseRefOid`: `87924de3233a5be4db89cf4563627f9bec24a9c7`
- Merge commit: `c994ac5c4961c4d801002e80456ec4af96c02713`

The merged PR body contained the following Work Item ID section:

```markdown
## Work Item ID

NONE
```

It then explained that the change corrected existing documentation statements against the measured FTS5 erasure mechanism, did not open a new work item, and did not reuse another work item's ID. The body had zero occurrences of `AID-2026-089` and zero occurrences of `AID`. The merged state was therefore unassigned, not attributed to another AID.

## Required check result at merge

Main branch protection requires four checks: `rust-workspace-test`, `BMCP conformance suite (hard gate)`, `GOV-DOC-001 structural checks`, and `Test reachability`. The measured protection settings were `enforce_admins=true` and `strict=false`.

Check status is determined by the latest completed run for each context. A `cancelled` run does not count as success.

For PR #2442 head `308106e2`, the measured results were:

- `rust-workspace-test`: latest run `144015061907`, started `2026-12-03T04:39:54Z`, conclusion `success`.
- `BMCP conformance suite (hard gate)`: latest run `144015062735`, started `2026-12-03T04:41:13Z`, conclusion `success`.
- `GOV-DOC-001 structural checks`: four runs were recorded:
  - `144015062027`, started `2026-12-03T04:39:50Z`, conclusion `failure`.
  - `144035815463`, started `2026-12-03T05:30:20Z`, conclusion `success`.
  - `144036734411`, started `2026-12-03T05:32:28Z`, conclusion `success`.
  - `144039279449`, started `2026-12-03T05:38:36Z`, conclusion `success` (latest).
- `Test reachability`: latest run `144039278974`, started `2026-12-03T05:38:55Z`, conclusion `failure`.

The earlier statement that PR #2442 bypassed `GOV-DOC-001 structural checks` through an admin override is withdrawn. The latest `GOV-DOC-001` run was `success`, so the claim that this check was bypassed is not supported. The latest `Test reachability` run was `failure`; this is recorded as measured, without inferring motive or asserting whether the merge was legal or illegal.

## Merged change inventory

The merged change contained three files with a total diff of `+58/-36`:

- `13-engineering-decisions/architecture-freeze-v3-contract.md`: `+27/-17`
- `13-engineering-decisions/architecture-freeze-v3-contract.en.md`: `+27/-16`
- `crates/memory-storage-sqlite/src/forget.rs`: `+4/-3`, comment-only

The two contract documents aligned the FTS5 erasure statements with the measured SQLite mechanism. The `forget.rs` edit corrected an implementation comment. No executable behavior or tests were changed in this merged change.

## Abandoned AID-2026-993 intermediate attempt

Before the instruction to stop creating claim refs, the execution party created two remote refs for an intermediate attempt:

- `refs/heads/aid-claims/AID-2026-993` → `eb6619395d480079c27fdaad60850cff1f55c028`
- `refs/heads/claim-carrier/AID-2026-993` → the same commit, `eb6619395d480079c27fdaad60850cff1f55c028`

The associated claim record bound `pull_request_number` to `2442` and `source_branch` to `fix/fts5-erasure-statement-alignment`.

The repository's claim refs are create-only and non-deletable. Consequently, AID-2026-993 is occupied and cannot be reused. This was an abandoned intermediate attempt; it is not the attribution, claim, or provenance of AID-2026-973. This backfill does not delete, alter, or reuse either ref.

The measured maxima are claim refs maximum `999`, origin/main work-item tree maximum `997`, and open PRs in flight maximum `998`; `max(999, 997, 998) + 1 = 1000`. However, `scripts/render_work_item_index.py` recognizes only three-digit AID sequence numbers, so `AID-2026-1000` cannot be represented in the repository index and cannot pass the repository's index checks. The measured three-digit identifiers `974` through `999` are all occupied across the checked sources. Identifiers `969` through `973` are free; this backfill therefore selects the highest available three-digit identifier, `AID-2026-973`.

The earlier intermediate attempt for `AID-2026-993` remains occupied under the repository's create-only, non-deletable claim-ref rule. `AID-2026-994` was subsequently claimed by PR #2491 through `refs/heads/aid-claims/AID-2026-994`, pointing to commit `c2347a02c3d6157805ac93968a23f54c4ea4d45b`, created at `2026-12-03T06:38:23Z`, with `pull_request_number: 2491` and `source_branch: fix/compile-principal-threading-v2`. Neither occupied identifier is available for this backfill.

The previously selected `AID-2026-994` was occupied after this backfill's initial selection and before its PR was opened. The create-only claim ref `refs/heads/aid-claims/AID-2026-994` points to commit `c2347a02c3d6157805ac93968a23f54c4ea4d45b`, created at `2026-12-03T06:38:23Z`, with `pull_request_number: 2491` and `source_branch: fix/compile-principal-threading-v2`. Because claim refs are create-only and cannot be deleted, `AID-2026-994` is permanently occupied and cannot be used for this backfill. This work item therefore uses `AID-2026-973`; it has no ownership or attribution relationship to the claim for PR #2491.

## Session delivery history

The authoring history belongs to ChatGPT session `6b10e067-d8e0-83ec-85c0-b9d15b9e29c4`, account `acct2`.

The following delivery receipts are reproduced verbatim:

- `SEND fts5-erasure-prompt.md -> 200 respLen=18568630 in 121s`
- `SEND fts5-erasure-prbody-fix.md -> 200 respLen=1567321 in 30s`
- `SEND fts5-erasure-prbody-v3.md -> 200 respLen=1038943 in 20s`
- `SEND fts5-erasure-prbody-v4.md -> 200 respLen=3981363 in 28s`
- `SEND fts5-erasure-wi-none.md -> 200 respLen=60313 in 8s`
- `SEND fts5-erasure-aid991.md -> 200 respLen=5361657 in 68s`
- `SEND fts5-erasure-aid991-fix.md -> 200 respLen=217377 in 12s`

The rounds served these purposes:

1. `fts5-erasure-prompt.md`: initial FTS5-ERASURE task prompt, establishing the contract-versus-measured-mechanism alignment task and the supplied repository facts.
2. `fts5-erasure-prbody-fix.md`: first PR-body correction round.
3. `fts5-erasure-prbody-v3.md`: subsequent PR-body revision incorporating the measured mechanical precheck requirements.
4. `fts5-erasure-prbody-v4.md`: further PR-body revision after the preceding correction round.
5. `fts5-erasure-wi-none.md`: attempted PR-body correction using `NONE`, later superseded when the measured precheck and Session Evidence validator behavior was reported.
6. `fts5-erasure-aid991.md`: attempted creation of a new work-item carrier for PR #2442 using AID-2026-991.
7. `fts5-erasure-aid991-fix.md`: correction round for that carrier attempt after the prompt snapshot's committed-blob byte count and hashes were measured.

These receipts document delivery and response lengths. They do not establish that the corresponding PR body or work-item registration passed repository gates.

`14-ai-development/work-items/AID-2026-973/prompt-v1.md` is the request text authored for this post-merge backfill. It is not the original execution prompt used for PR #2442 and must not be represented as such.

The committed Git blob for `prompt-v1.md` has been measured as:
- Bytes: `5062`
- SHA-256: `5d7a3b0c4459fefee427f12342c0985017e0a0db7495ead83bd32c7fc01b6e12`
- Git blob: `a987424374ea0c420b8996814f81987ad7d16871`

The manifest records the measured SHA-256 and byte count so that its prompt snapshot fields match the referenced committed blob. `executed_prompt_provenance` remains `NOT_VERIFIED` because this file is the current backfill request text, not the original execution prompt for PR #2442. These measurements verify the identity and size of the backfill request file only; they do not establish or imply the provenance, contents, or recovery of PR #2442's original execution prompt.

## Backfill boundary

This backfill does not create a claim ref for `AID-2026-973`. If a machine gate requires a claim ref, that is an Owner-side action; this record does not perform it or claim that it has been satisfied.

This work item is a retrospective record only. It does not change any content already merged by PR #2442, repair that PR's Work Item ID declaration, change code or tests, change any gate threshold, baseline, allowed set, allowlist, or exemption, change an Owner ruling, or promote the FTS5 canonical or verification status.
