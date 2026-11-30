---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: null
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-482/prompt-v1.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Authoring record; repository application, local tests, CI, independent review and Owner acceptance are not verified."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-482"
      - "Issue #1499"
      - "Manifest base pointer audit and repair"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# NORMALIZED DISPATCH SNAPSHOT

- Work item: AID-2026-482
- Tracking Issue: #1499
- Repository: oahcom/AiMemoryBrainArchitecture
- Base branch: `main`
- Measured target commit: `58668e08f967b5a3190786e3840f5c9d3c1c5159`
- Date: 2026-11-30
- Provenance: NOT_VERIFIED
- Original platform prompt ID: NOT_RECORDED

## Task

Audit and repair invalid manifest `base_commit_sha` pointers for Issue #1499 using the supplied measurements from `origin/main`. Produce only the authorised manifest, baseline, work-item registration, evidence, prompt snapshot, INDEX, and PR-body artifacts. Do not modify scripts, workflows, schemas, branch protection, other manifests, or any baseline entry other than the single specified INCOMPLETE finding.

## Required measurement

Use a full 40-character commit SHA; the checker rejects `HEAD`.

`python scripts/ci/check_manifest_base_pointers.py --commit 58668e08f967b5a3190786e3840f5c9d3c1c5159 --baseline scripts/ci/baselines/manifest-base-pointers.txt`

Supplied exact output:

```text
INCOMPLETE 14-ai-development/work-items/AID-2026-009/manifest.yaml :: /baseline/base_sha reason=unverified_pointer_value value="NOT_CAPTURED_IN_THIS_REGISTRATION_READ"
EXTERNAL_REPOSITORY 14-ai-development/work-items/AID-2026-313/manifest.yaml :: /base_commit_sha repository="oahcom/chatgpt-session-ops" sha=ea7bdd36607bcf99d8b68ccd647f4ee2ea7639e5
BASE POINTERS: target=58668e08f967b5a3190786e3840f5c9d3c1c5159 manifests=224 recognized=221 declarations=221 excluded_note_source=5 valid=219 invalid=0 policy=0 incomplete=1 external=1
```

The measured state is `invalid=0`, `policy=0`, `incomplete=1`, and `external=1`. The checker exited 0 because the baseline contains exactly the one INCOMPLETE finding.

## Original INVALID findings already repaired

Do not repeat these repairs. The original seven INVALID findings were repaired previously and their baseline entries retired:

- PR #1744, commit `b6b2b4751e762eecb81320a81e08d977d2341154`, repaired four findings and retired four baseline entries:
  - `INVALID 14-ai-development/work-items/AID-2026-029/manifest.yaml :: /baseline/base_tree_sha reason=tree_sha_is_not_a_commit_pointer object_type=tree sha=dd2089f0e818c2d246c5b26f497abd9dfef65ddc`
  - `INVALID 14-ai-development/work-items/AID-2026-116/manifest.yaml :: /base_commit_sha reason=sha_must_be_40_hex value="a7e7c64b"`
  - `INVALID 14-ai-development/work-items/AID-2026-342/manifest.yaml :: /base_commit_sha reason=sha_must_be_40_hex value="3da2e32cf"`
  - `INVALID 14-ai-development/work-items/AID-2026-362/manifest.yaml :: /base_commit_sha reason=sha_must_be_40_hex value="f0843a8f3"`
- PR #1748, commit `2318be1c682ccf62c681bfe684313ba1aa121c0d`, repaired three findings and retired three baseline entries:
  - `INVALID 14-ai-development/work-items/AID-2026-006/manifest.yaml :: /baseline/base_sha reason=object_missing_in_complete_object_database sha=5ab18f57f3f7e44e848c204c1386578fb6c12d18`
  - `INVALID 14-ai-development/work-items/AID-2026-051/manifest.yaml :: /base_commit_sha reason=object_missing_in_complete_object_database sha=063113f0291d7ba26ff8b7fb6c6c9b0dd1a8cf16`
  - `INVALID 14-ai-development/work-items/AID-2026-253/manifest.yaml :: /base_commit_sha reason=sha_must_be_40_hex value="branch created from current main; exact base recorded on PR"`

## Remaining INCOMPLETE finding and derivation

The sole remaining defect is:

`14-ai-development/work-items/AID-2026-009/manifest.yaml` declares `/baseline/base_sha` as `NOT_CAPTURED_IN_THIS_REGISTRATION_READ`.

The supplied Git-history evidence is:

```text
git log --diff-filter=A --format="%H %ci %s" -- 14-ai-development/work-items/AID-2026-009/manifest.yaml
cbe682ca3f2d2ae2a5c7f2fa2fb3edcf7f9fe91d 2026-11-19 19:37:31 +0800 docs(governance): register AID-2026-009 ...

git rev-list --parents -n 1 cbe682ca3f2d2ae2a5c7f2fa2fb3edcf7f9fe91d
cbe682ca3f2d2ae2a5c7f2fa2fb3edcf7f9fe91d f16d04de67b8955b77e7f25d4685ef5e500a471d

git merge-base --is-ancestor cbe682ca3f2d2ae2a5c7f2fa2fb3edcf7f9fe91d 58668e08f967b5a3190786e3840f5c9d3c1c5159; echo $?
0
```

The first-add commit is a single-parent, non-merge commit. Its sole parent `f16d04de67b8955b77e7f25d4685ef5e500a471d` is the main HEAD immediately before the manifest was first added. Use that parent as the correct registration baseline pointer.

Replace only the `base_sha` line and the `base_sha_note` folded paragraph in AID-2026-009/manifest.yaml. The note must explain the first-add commit, its sole parent, and why that parent is the registration baseline. Do not leave the old note claiming that the exact SHA was not captured.

## External-repository pointer

The AID-2026-313 pointer:

`EXTERNAL_REPOSITORY 14-ai-development/work-items/AID-2026-313/manifest.yaml :: /base_commit_sha repository="oahcom/chatgpt-session-ops" sha=ea7bdd36607bcf99d8b68ccd647f4ee2ea7639e5`

is intentional. It belongs to `oahcom/chatgpt-session-ops`, is classified as external by design, and must not be changed.

## Baseline change

The supplied current `scripts/ci/baselines/manifest-base-pointers.txt` consists of five comment lines, one blank line, and exactly one INCOMPLETE entry for AID-2026-009. Preserve all existing comments and remove only that one finding line. A comment may be added to record that the finding was retired after reconstructing the registration baseline from the first-add commit parent. Do not add any INVALID, POLICY, or INCOMPLETE entries.

## AID allocation and work-item records

Use AID-2026-482. At allocation time the registry maximum declared number is 490, the directory maximum is 451, and the claim-ref maximum is 490; AID-2026-448, AID-2026-470, AID-2026-480 and AID-2026-481 are already held by other routes, so the first free id in the 480 band is AID-2026-482.

Create exactly these three files:

- `14-ai-development/work-items/AID-2026-482/manifest.yaml`
- `14-ai-development/work-items/AID-2026-482/session-evidence.md`
- `14-ai-development/work-items/AID-2026-482/prompt-v1.md`

The manifest must follow the AID-2026-439 structure and include these top-level fields in the corresponding order:

`work_item_id`, `title`, `class`, `risk`, `risk_rationale`, `status`, `id_status`, `sponsor`, `accountable_owner`, `acceptance_authority`, `attribution`, `date`, `repository`, `base_branch`, `base_commit_sha`, `tracking_issue`, followed by `scope`, `evidence`, `documentation`, `session_evidence`, `implementation`, `review`, and `acceptance`.

Manifest values and constraints:

- `work_item_id: AID-2026-482`
- `date: "2026-11-30"`
- `base_commit_sha: "58668e08f967b5a3190786e3840f5c9d3c1c5159"`
- `tracking_issue: "#1499"`
- `status: IN_PROGRESS`
- `implementation.status: IN_PROGRESS`
- `sponsor: USER-PRINCIPAL-DELEGATED`
- `accountable_owner: USER-PRINCIPAL-DELEGATED`
- `acceptance_authority: NOT_ASSIGNED`
- `attribution: "user-authorized operator (delegated by account owner)"`
- `scope` must include `issue`, `issue_refs`, `in_scope`, `out_of_scope`, and `change_boundary`.
- Every `documentation` item must include `path` and `relationship`.
- `session_evidence.issue_refs` must be a YAML block list with `- "#1499"` on its own line, not an inline list.
- `session_evidence.implementing_ai_session: 6b0bebd1-35b8-83ec-8aac-71bd6c9c13f7`.
- Do not invent prompt digests, byte counts, blob SHAs, platform prompt IDs, or executed prompt hashes. Omit unmeasured fields or record `NOT_RECORDED`.
- Include implementation, review, and acceptance sections. Review must not claim an independent review; acceptance must not claim Owner acceptance.

The session evidence file must use nested `document_metadata:` frontmatter only. Do not put `prompt_sha256` or `prompt_bytes` at the root, and do not include `superseded_by`. Include `# Session role / use case`, `## Actual AI input`, `## AI-visible output`, and the exact standalone line:

`implementing_ai_session: 6b0bebd1-35b8-83ec-8aac-71bd6c9c13f7`

The prompt snapshot must be labelled `NORMALIZED DISPATCH SNAPSHOT`, with provenance `NOT_VERIFIED`. Do not fabricate a platform prompt ID.

## INDEX append

Append exactly one Markdown table row to `14-ai-development/work-items/INDEX.md`, using the same column count and order as existing rows:

`| [AID-2026-482](AID-2026-482/manifest.yaml) | title | owner | class / risk | status | prompt state | change scope | review | acceptance |`

Use owner `USER-PRINCIPAL-DELEGATED`. Use only ASCII ` - ` separators, not em dashes. Do not invent prompt digest or byte-count values. State that the prompt is a normalized dispatch snapshot, provenance is NOT_VERIFIED, and digest/bytes are NOT_RECORDED.

## PR body

Produce the PR body between `<<<BODY>>>` and `<<<END>>>`. It must contain:

- `Related issue(s): #1499`
- `AI-assisted work: YES`
- A single line with the inline-code path: `Session evidence reference(s): `14-ai-development/work-items/AID-2026-482/session-evidence.md``
- Mapping table header `| Issue | Status | Evidence references |`
- Mapping table row `| #1499 | LEGACY_UNDECLARED | N/A |`
- Explain that this work repairs one INCOMPLETE finding; the seven INVALID findings were already repaired by PRs #1744 and #1748; the external-repository pointer is intentional; and the single baseline entry is retired.
- Do not claim CI is green, that the work is merged, or that Owner acceptance has been granted.

## Output contract

Return only:
- The AID-2026-009 manifest replacement block.
- The baseline file replacement block.
- The three AID-2026-482 CREATE blocks.
- One INDEX APPEND block containing a single row.
- The PR body between `<<<BODY>>>` and `<<<END>>>`.

For REPLACE blocks, OLD content must match the supplied repository text exactly. Do not wrap file contents in Markdown code fences.
