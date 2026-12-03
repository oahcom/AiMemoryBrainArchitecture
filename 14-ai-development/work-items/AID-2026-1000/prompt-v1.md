# Request: retrospective work-item backfill for merged PR #2442

## Repository and purpose

Repository: `oahcom/AiMemoryBrainArchitecture`

This request is to create a retrospective work-item record for the FTS5-ERASURE documentation and implementation-comment alignment already merged in PR #2442.

PR #2442 has already merged. Its merged body declared `Work Item ID: NONE`; it did not identify an AID and did not attribute the change to another work item. The purpose of this request is to create a separate, accurate historical record for that completed change without rewriting the history of the original PR.

The selected work-item identifier is `AID-2026-1000`.

## Historical change being recorded

PR #2442 merged with these measured facts:

- State: `MERGED`
- `mergedAt`: `2026-12-03T05:39:28Z`
- `mergedBy`: `oahcom`
- `headRefOid`: `308106e25f6cb4d3c3bbedc88013bdd343b6b8c8`
- `baseRefOid`: `87924de3233a5be4db89cf4563627f9bec24a9c7`
- Merge commit: `c994ac5c4961c4d801002e80456ec4af96c02713`
- Source branch: `fix/fts5-erasure-statement-alignment`

The merged PR changed three files, with a total diff of `+58/-36`:

1. `13-engineering-decisions/architecture-freeze-v3-contract.md` (`+27/-17`)
2. `13-engineering-decisions/architecture-freeze-v3-contract.en.md` (`+27/-16`)
3. `crates/memory-storage-sqlite/src/forget.rs` (`+4/-3`, comments only)

The two contract files aligned the normative FTS5 erasure statements with the measured SQLite mechanism. The `forget.rs` change corrected an inaccurate implementation comment. No executable Rust behavior or tests were changed by the merged PR.

At the merged head, `GOV-DOC-001 structural checks` was `FAILURE`. The measured cause was an installation-level GitHub API 403 quota failure, unrelated to the PR's content. The merge party merged PR #2442 despite that required check being in `FAILURE`. This record must state that fact plainly and must not describe the check as passed.

## Required disclosure: abandoned AID-2026-993 attempt

Before the instruction to stop creating claim refs, an intermediate attempt created these two remote refs:

- `refs/heads/aid-claims/AID-2026-993` → `eb6619395d480079c27fdaad60850cff1f55c028`
- `refs/heads/claim-carrier/AID-2026-993` → the same commit

The associated claim record bound `pull_request_number` to `2442` and `source_branch` to `fix/fts5-erasure-statement-alignment`.

Under the repository's create-only, non-deletable claim-ref rule, AID-2026-993 is occupied and cannot be reused. Those refs belong to the abandoned intermediate attempt. They are not the claim, attribution, or provenance of this backfill. Do not delete them, reuse them, or imply that AID-2026-993 is the work item being registered here.

## Scope

The requested output is a retrospective record under:

`14-ai-development/work-items/AID-2026-1000/`

Create the manifest, this request snapshot, and the session evidence record. Record the supplied merge facts, original PR attribution state, failed required check and its measured cause, three-file diff, and AID-2026-993 disclosure.

Use the supplied date `2026-12-03`, repository `oahcom/AiMemoryBrainArchitecture`, base branch `main`, and backfill base commit `d35d47bf53784a91292239d6aa83e6f5c42f10f6`.

## Explicit non-goals

- Do not modify any content already merged by PR #2442.
- Do not modify code, tests, or contract document bodies.
- Do not create a claim ref for AID-2026-1000.
- Do not repair or rewrite PR #2442's merged Work Item ID declaration.
- Do not retroactively claim that PR #2442 carried AID-2026-1000.
- Do not reuse AID-2026-993.
- Do not delete, move, or rewrite the existing AID-2026-993 refs.
- Do not change any gate threshold, baseline, allowed set, allowlist, or exemption.
- Do not change an Owner ruling or promote the FTS5 canonical/verification status.
- Do not claim that the original PR #2442 had an executed prompt snapshot represented by this file.

## Claim-ref and gate boundary

This backfill does not create a claim ref. If a machine gate requires a claim ref for this retrospective record, that requirement is an Owner-side action. Do not silently create a ref, infer that one exists, or report the claim requirement as satisfied.

The file `prompt-v1.md` is the request text for this retrospective backfill. It is not the original prompt executed for PR #2442. The original executed prompt provenance is `NOT_VERIFIED`; its executed prompt byte count is recorded as `0` rather than inventing a snapshot or hash.

## Required record posture

Use `AID-2026-1000` only for this post-merge backfill. State that PR #2442 merged with `Work Item ID: NONE` and therefore was unassigned at merge time. Keep the historical record separate from the original PR's attribution. Disclose the AID-2026-993 intermediate attempt without treating it as this work item's provenance.

Do not represent an unsuccessful or bypassed check as passing. Do not claim that this backfill changes the merged implementation, restores the historical gate result, or retroactively legitimizes the original merge.
