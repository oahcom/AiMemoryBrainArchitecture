# Executed task prompt — AID-2027-098

Date: 2026-12-09
Repository: oahcom/AiMemoryBrainArchitecture
Pull request: #3183 (`docs/issue-3120-phase1-event-store-contract`)

## Objective

Apply the three confirmed P1 corrections to the bilingual Phase 1 Event Store contract:

1. Remove all concrete SQLite engine bindings from the root English document and its Chinese mirror while preserving engine-independent durability and transaction semantics.
2. Align 42 RFC 2119 normative obligations one-to-one across the English and Chinese documents.
3. Define `dedup_retention_lower_bound` as independent watermark and UTC timestamp floors, clarify tombstone/replay/retention precedence, and label `CANDIDATE_ENCODING_V1` as a non-frozen illustrative format.

Claim the next available AID-2027 Work Item ID using the repository's authoritative create-only claim ref and project it into `work-item-claims`. Add a standalone manifest and evidence bundle without editing `14-ai-development/work-items/INDEX.md` or any GitHub Issue body. Merge the latest `origin/release/2026-12-09` baseline into the PR branch, push the PR branch, and verify the six required platform CI checks on the resulting 40-character head SHA.

## Safety boundaries

- Work only in a fresh isolated clone under `/tmp` or `/var/tmp` on `vm-43-ubuntu`; do not touch the node's dirty main worktree.
- Do not touch `crates/**`, Rust source files, or `Cargo.*`.
- Do not edit GitHub Issue bodies or `14-ai-development/work-items/INDEX.md`.
- Resolve any merge conflict semantically; do not use `--ours` or `--theirs`.
- Do not expose credentials or mutate production services.

## Provenance

This is a reconstructed prompt snapshot from the user-provided task in the current conversation. Exact transport-level prompt provenance is not independently verifiable; manifest `prompt_provenance` is therefore `NOT_VERIFIED`.
