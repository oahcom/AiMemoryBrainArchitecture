# AID-2027-038 — M18 Architecture Documentation Convergence Prompt Snapshot

## Objective

Complete the bounded M18 documentation convergence for PR #2864 in `oahcom/AiMemoryBrainArchitecture`, on branch `docs/pure-arch-m18-docs-glossary-hub`.

The work consolidates the architecture documentation entry point, writing standard, and shared glossary. It is a documentation-only change. Do not introduce architecture decisions, implementation mechanisms, runtime behavior, or new normative architecture contracts.

## Repository baseline and identity

- Repository: `oahcom/AiMemoryBrainArchitecture`
- PR: #2864
- Branch: `docs/pure-arch-m18-docs-glossary-hub`
- Base branch: `main`
- Base commit: `40afc35eb83761aa0f64dac893198bb064542a49`
- Work Item ID: `AID-2027-038`
- Date: `2026-12-06`
- Implementing ChatGPT session: `6b151178-41b4-83e8-bd03-56b5b850af6a`
- Orchestration-side account attribution: `acct3`

## In-scope documentation

The PR's three existing documentation paths are the only pre-existing files in the implementation scope:

1. `docs/README.md`
   - Maintain the bilingual documentation navigation.
   - Preserve the governance template entry point and repair its documentation links as already implemented.
2. `docs/documentation-style-guide.md`
   - Consolidate repetitive wording.
   - Present Chinese and English explanations together where appropriate.
   - Preserve all existing MUST/MUST NOT requirements, non-guarantee statements, bilingual parity requirements, and change-review obligations.
   - Keep terminology consistency requirements explicit and tabular.
3. `docs/glossary/architecture-glossary.md`
   - Maintain the shared architecture terminology baseline.
   - Remove obsolete implementation details and retain the established architecture concepts.
   - Preserve canonical English identifiers and their Chinese explanations.
   - Do not create competing terminology definitions.

## Explicit boundaries

- Do not modify Rust crates, runtime code, CI workflows, governance validators, or canonical architecture contracts.
- Do not create new architecture decisions or imply that informative documentation is normative.
- Do not add `docs/en/**` or `docs/zh-CN/**` mirror trees.
- Do not expand the three-file documentation scope.
- The only additional authorized paths are the Work Item evidence files under:
  `14-ai-development/work-items/AID-2027-038/`
- Do not invent related Issues. This Work Item has `issue_refs: []`.
- Preserve the existing PR declaration `Related issue(s): NONE` and `AI-assisted work: YES`.

## Acceptance criteria and measured results

The documentation change must remain limited to the three in-scope paths and preserve the following measured results:

- Three changed documentation files.
- `git diff --numstat`:
  - `docs/README.md`: `+70 -61`
  - `docs/documentation-style-guide.md`: `+141 -118`
  - `docs/glossary/architecture-glossary.md`: `+106 -38`
  - Three-document subtotal: `+317 -217`
- `untracked`: 0 in the measured documentation-change snapshot.
- `deleted`: 0.
- Out-of-bound paths: 0.
- Relative links: 13 resolved successfully; 0 broken links.
- Placeholder scan (`TBD/TODO/XXX/待补`): 0 matches in the three documentation files.
- Preserve the bilingual manifest declaration `BILINGUAL-MANIFEST: COMPLETE`.

## Work Item and evidence requirements

Create the following three Work Item files under the authorized directory:

- `14-ai-development/work-items/AID-2027-038/prompt-v1.md`
- `14-ai-development/work-items/AID-2027-038/session-evidence.md`
- `14-ai-development/work-items/AID-2027-038/manifest.yaml`

The manifest must use the established Work Item manifest structure and include one `session_evidence` entry with:

- `role: implementation_authoring`
- `issue_refs: []`
- `implementing_ai_session: 6b151178-41b4-83e8-bd03-56b5b850af6a`
- `executed_prompt_snapshot_file` pointing to this prompt snapshot
- `executed_prompt_sha256` and `executed_prompt_bytes` matching the prompt snapshot's exact original bytes
- `executed_prompt_provenance: VERIFIED`
- `session_reference_status: RECORDED`
- `session_evidence_ref` pointing to the Work Item session evidence document

The session evidence document must include a valid `document_metadata` front matter and record the prompt snapshot's SHA-256, byte count, and Git blob SHA.

The three in-scope documentation files must each receive a valid `document_metadata` front matter. Their existing bodies are converged in this PR, with a three-document subtotal of `+317 -217`, and each receives `document_metadata` front matter with `Draft` / `Informative` status. Use the actual roles: `index` for README, `guide` for the style guide, and `reference` for the glossary.

## Hash and byte integrity

Do not invent or estimate cryptographic values. The three integrity values are calculated by the orchestrator after this prompt snapshot is finalized, from its exact original bytes and Git blob, and recorded in the manifest fields `prompt_sha256` / `prompt_bytes` / `prompt_file_blob_sha` and `session_evidence[0].executed_prompt_sha256` / `executed_prompt_bytes`, as well as in the session-evidence document.

The SHA-256 and byte count in the manifest's top-level prompt fields and in the `session_evidence` entry must agree. The Git blob SHA must identify the committed prompt snapshot. The session evidence document must repeat the same three values.

## Review and reporting discipline

- Treat the supplied measured values as fixed facts; do not alter or embellish them.
- Do not claim that validators passed unless they have actually been run against the completed candidate tree.
- Keep implementation evidence separate from independent review evidence.
- The Work Item review remains pending until a reviewer records an actual review.
- The Work Item and its evidence establish traceability and structural provenance; they do not independently prove architecture correctness or reviewer acceptance.

Produce the Work Item prompt snapshot, session evidence, manifest, and the three requested document metadata blocks. Keep the changes within the authorized paths and preserve the existing PR's documentation-only scope.

## Errata and authorization

This prompt snapshot records the bounded M18 documentation-convergence instruction as executed. After the initial draft, the orchestrator was explicitly authorized by the Owner to (1) add the `AID-2027-038` Work Item evidence files under `14-ai-development/work-items/AID-2027-038/`, and (2) record the actual `document_metadata` roles of the three documentation files as `index`, `guide`, and `reference`. Two statements from the initial draft were corrected against the measured tree rather than left stale: the three-document diff subtotal is `+317 -217` (`docs/README.md +70 -61`, `docs/documentation-style-guide.md +141 -118`, `docs/glossary/architecture-glossary.md +106 -38`), and the three documentation bodies are converged in this same PR in addition to receiving front matter. The glossary adds six contract-referenced terms that had never previously been included before this PR: `ForgetFenceGeneration`, `PermissionEpoch`, `Producer Barrier`, `CanonicalCommitCursor`, `IndexWatermark`, and `Anti-resurrection`. These are newly added coverage, not restored or previously deleted glossary entries. No other acceptance statement was changed.
