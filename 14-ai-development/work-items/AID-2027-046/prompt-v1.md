# AID-2027-046 prompt v1 — M01 architecture roadmap and evidence correction

## Objective

Resolve the two P1 findings raised by the independent R1 review of PR #2855:

1. Align the two README descriptions of `ARCHITECTURE_ROADMAP.md` with the roadmap's existing Canonical / Normative authority classification.
2. Restore the prompt snapshot as raw execution-prompt evidence and correct the prompt and review evidence records without fabricating historical execution or verification facts.

The review target is PR #2855 in `oahcom/AiMemoryBrainArchitecture`, based on `40afc35eb83761aa0f64dac893198bb064542a49`. The exact commit reviewed is bound by the corresponding GitHub review record and the manifest's `review.reviewed_head_sha`; do not hard-code a mutable PR head into this prompt.

## Scope

1. Update only the two roadmap descriptions in `README.md`:
   - The English Architecture Roadmap entry in the repository navigation section.
   - The corresponding Chinese 架构路线图 entry.
2. Describe the roadmap as Canonical / Normative within its declared scope. Preserve the distinction between the roadmap's strategic direction and milestone authority and the detailed technical requirements governed by their applicable approved contracts.
3. Remove the entire `document_metadata` front matter from `14-ai-development/work-items/AID-2027-046/prompt-v1.md`. The prompt file must contain only the raw prompt text, beginning with this heading.
4. Remove commit-specific frozen-head references from this prompt. Identify the review target by PR #2855 and let the immutable GitHub review record identify the exact reviewed commit.
5. Correct `manifest.yaml` and `session-evidence.md` so the review target and historical verification records are not conflated.
6. Preserve all historical operator-reported test results as historical reports. Do not change the commit identifier of a historical test run merely to make it match a later PR head.
7. Keep prompt digest, byte count, and Git blob SHA pending until the final prompt bytes are persisted and mechanically measured.

## Boundaries

- Allowed paths:
  - `ARCHITECTURE_ROADMAP.md`
  - `README.md`
  - `14-ai-development/work-items/AID-2027-046/**`
- Do not modify `00-governance/**`, `scripts/**`, `.github/**`, `crates/**`, `benchmarks/**`, or files belonging to other work items or tracks.
- Do not change `authority.canonical_status`, `authority.normative_status`, `lifecycle.approval.approved_version`, or historical approval records.
- Do not create a separate Chinese roadmap file.
- Do not change the three `bilingual_counterpart` values from `null`.
- Do not change architecture contracts, runtime behavior, CI rules, or test logic.
- Do not invent hashes, byte counts, approvals, evidence exemptions, test results, or review outcomes.

## Prompt evidence integrity

A `prompt-v*.md` file is an immutable execution-prompt snapshot: it is evidence, not an ordinary governed document. It must contain the exact prompt bytes and must not have `document_metadata` prepended.

The sibling manifest must pin the final prompt bytes using:
- `prompt_sha256`
- `prompt_bytes`
- `prompt_file_blob_sha`

The corresponding executed-prompt fields must describe the prompt that was actually executed. Do not claim that a newly authored or edited prompt was executed unless that execution is independently established.

Keep the manifest pin fields as `__PENDING__` until the final prompt text has been persisted and the operator has mechanically calculated the digest, byte count, and Git blob SHA. Then replace the placeholders with the actual measured values. Do not estimate or copy values from an earlier prompt version.

The repository's evidence-exemption policy requires an exact-path entry under `evidence_exemptions` in `00-governance/document-scope-registry.yaml`. This work item does not authorize modifying that governance file. If the exact exemption for `14-ai-development/work-items/AID-2027-046/prompt-v1.md` is absent, report the document-management gate as BLOCKED pending separately authorized governance work. Do not claim a pass and do not broaden this task's scope.

## Review-head and historical-evidence rules

- `review.reviewed_head_sha` identifies the immutable commit actually reviewed. It is not a symbolic reference to the PR's moving head.
- For this R1 review, use the exact commit SHA associated with the review target recorded by GitHub.
- A later PR update requires a new review against the new immutable commit. Do not rewrite an earlier review record to imply that it reviewed a commit that did not yet exist.
- Session evidence must distinguish the frozen review target from earlier reads and historical test runs.
- Preserve the exact HEAD used by each historical verification command. A check run against an earlier commit is not evidence that the later frozen head passed that check.
- Use PR #2855 as the stable navigation reference. Use the immutable GitHub review/check record and its commit ID as the exact historical binding.

## Acceptance criteria

1. The two README roadmap entries describe the roadmap as Canonical / Normative within its declared scope, in both English and Chinese.
2. Other README classifications, including the README's own informative-entry-point status and the RT Evidence Ledger's informative status, remain unchanged.
3. `prompt-v1.md` contains only raw prompt text and has no `document_metadata` front matter.
4. This prompt contains no commit-specific frozen-head SHA.
5. The manifest records the exact immutable commit reviewed by R1 in `review.reviewed_head_sha`.
6. Session Evidence distinguishes the R1 review target from earlier document reads and historical test-run commits.
7. Historical verification commands and outputs are not rewritten to imply they ran against a different commit.
8. Prompt digest, byte count, and blob SHA are mechanically calculated from the final persisted prompt bytes before prompt-pin verification is claimed.
9. The exact-path evidence exemption is verified. If it is absent and cannot be added within the authorized scope, the document-management gate is reported BLOCKED.
10. No out-of-scope file is changed and no unverified gate result is represented as PASS.

## Verification boundary

The operator-reported results already present in the evidence record remain historical reports. They are not fresh verification of the current PR head.

Run the applicable document-management, bilingual-document, manifest-schema, prompt-blob-pin, and Session Evidence checks against the actual final commit before reporting their outcomes.

Report each check as PASS, FAIL, BLOCKED, or NOT RUN according to its actual result. Do not infer a pass from a prior commit, a drafted replacement block, or an unverified local worktree.
