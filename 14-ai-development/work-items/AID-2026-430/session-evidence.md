---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: "2026-11-29"
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-430/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "The implementing session UUID was supplied by the Owner for this work item. The prompt snapshot is authored as the fixed task input in this session; exact file-byte pins are pending coordinator computation."
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Session evidence for the Owner-authored task input and implementation context of AID-2026-430."
    canonical_scope_id: "ai-development/aid-2026-430-session-evidence"
    canonical_scope_keywords:
      - "AID-2026-430"
      - "implementing session"
      - "prompt snapshot"
      - "T-09"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-430 — Session evidence

## Session role / use case

**Session role:** IMPLEMENTER / OWNER-AUTHORED TASK INPUT.

**Use case:** Define the exact implementation boundary for PR #1704:
enforce INDEX Prompt-cell parity with the corresponding work-item manifest's
top-level `prompt_bytes` and `prompt_sha256`, preserve the historical finding
ratchet, and retain the existing required workflow and regression-test
integration.

## Session identification

- Work item: `AID-2026-430`.
- Tracking issue: `#1540`.
- Repository: `oahcom/AiMemoryBrainArchitecture`.
- Pull request: `#1704`.
- PR head supplied for this record: `fbbfca1084d8532d5ad77964120b868667408af0`.
- Base commit: `f1313bbe6783535518889ee0aa77a9e130a287b1`.
- Session role: `IMPLEMENTER`.
- Session identifier source: supplied by the Owner for this task.

implementing_ai_session: 6b0cf54b-8138-83ec-955b-9e467416d8a8

## Executed prompt snapshot

- Snapshot path: `14-ai-development/work-items/AID-2026-430/prompt-v1.md`.
- Snapshot authorship: Owner-authored fixed task input in this session.
- Snapshot byte count: pending exact calculation from the committed file.
- Snapshot SHA-256: pending exact calculation from the committed file.
- Git blob OID: pending exact calculation from the committed file.
- Prompt provenance: `NOT_VERIFIED` until the exact committed bytes and
  corresponding session transmission are verified.
- Session reference status: `RECORDED`.

The prompt snapshot defines the authorized work boundary and acceptance
criteria. It must not be silently edited after its pins are calculated.
Any substantive revision requires a new prompt version and corresponding
manifest/session-evidence update.

## Actual task input

The Owner supplied:

- PR #1704's actual changed-file list;
- PR head `fbbfca108`;
- the complete PR body, including the T-09 defect description, baseline
  findings, test statements, and negative-verification cases;
- the base commit `f1313bbe6783535518889ee0aa77a9e130a287b1`;
- the Owner authorization assigning `AID-2026-430`;
- the implementing session UUID recorded above;
- the instruction that the prompt snapshot itself be authored as the fixed
  implementation input.

The resulting task prompt is the complete `prompt-v1.md` file in this
directory.

## AI-visible output

The authored work-item package consists of:

1. `prompt-v1.md` — Owner-authored task input and acceptance boundary.
2. `manifest.yaml` — work-item identity, scope, implementation declaration,
   evidence references, review and acceptance status, and prompt pins.
3. `evidence.md` — PR scope, author-reported measurements, exclusions, and
   the separate PR-body digest diagnostic.
4. `session-evidence.md` — this record of the implementing session and
   prompt snapshot.

The package also requires one AID-2026-430 row in
`14-ai-development/work-items/INDEX.md`.

## Execution and verification boundary

This record does not claim that the coordinator has:

- committed these files;
- calculated or verified the final prompt SHA-256, Git blob OID, or byte count;
- updated the authoritative claim ref and work-item claim ledger;
- updated the PR body after the evidence path exists in the head tree;
- rerun the required GitHub Actions checks;
- reproduced the PR-author-reported tests or negative fixtures;
- completed independent exact-Head review;
- obtained Owner acceptance;
- merged PR #1704.

The coordinator must calculate the pins from the exact committed bytes,
update the manifest, and verify that the manifest and session-evidence
records refer to the same UUID and prompt snapshot.

## Required identity and pin consistency

The following values must agree:

| Field | Required value |
|---|---|
| Work item ID | `AID-2026-430` |
| Directory | `14-ai-development/work-items/AID-2026-430/` |
| PR | `#1704` |
| Implementing session | `6b0cf54b-8138-83ec-955b-9e467416d8a8` |
| Prompt snapshot | `14-ai-development/work-items/AID-2026-430/prompt-v1.md` |
| Session evidence | `14-ai-development/work-items/AID-2026-430/session-evidence.md` |

The `implementing_ai_session` identifier must remain an exact standalone line
in this file and must also be recorded in the manifest's implementing-session
attribution.
```

## 5. INDEX 新增行

```text
| [AID-2026-430](AID-2026-430/manifest.yaml) | Enforce INDEX prompt evidence parity with work-item manifests | USER-PRINCIPAL-DELEGATED | GATE/TEST / R2 | DISPATCHED — PR #1704 adds T-09 INDEX/manifest top-level prompt parity, a shrink-only historical finding baseline, regression tests and required workflow wiring; exact-Head verification pending | `prompt-v1.md` — SHA-256 `PENDING_PIN`, `0` bytes; Git blob `PENDING_PIN`; provenance NOT_VERIFIED | Compare INDEX Prompt bytes/SHA-256 with manifest top-level prompt_bytes/prompt_sha256; reject incomplete, conflicting, malformed and undeclared claims; retain T-04 duplicate-row responsibility and the 95-finding shrink-only baseline | NOT_ASSIGNED — independent exact-Head review not recorded | PENDING — no Owner acceptance asserted |
```

这行中的 `0 bytes` 仅是上述 manifest 的临时整数占位，不是最终 INDEX 值。计算 prompt 文件的真实字节数后，必须同步替换 INDEX 行中的 `0`、manifest 的 `executed_prompt_bytes`，并完成 SHA-256 与 Git blob OID 回填。

## 6. 完整新 PR body

以下保留了 GitHub 当前 body 的技术说明与负面验证段落，只将工作项身份和 evidence 路径改为 AID-2026-430。

<<<NEW_PR_BODY
Work Item ID: AID-2026-430

AI-assisted work: YES

## Related issue(s)

- #1540

## Session evidence reference(s)

14-ai-development/work-items/AID-2026-430/session-evidence.md

### Per-Issue AI session evidence

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
|---|---|---|
| #1540 | YES | 14-ai-development/work-items/AID-2026-430/session-evidence.md |

The relationship to the existing governance work is limited to enforcement of top-level manifest prompt declarations. T-09 compares INDEX prompt pins against the manifest's top-level `prompt_bytes` and `prompt_sha256`, providing an additional consistency check. This PR does not claim to fix the separate blob-pin checker implementation or to resolve every finding tracked elsewhere.

## What was wrong

`d3839888d` ("drop the six duplicated INDEX rows") kept the stale row of each duplicated pair and deleted the correct one. Six `Prompt` cells and one `Status` cell have disagreed with the tree ever since, and nothing failed, because T-03 asserts requirement membership and T-04 asserts that a row and a manifest exist for each other. Neither reads a cell's content.

Measured on `main f1313bbe6` before this branch:

```text
$ python scripts/check_traceability.py --index-only   # before
PASS TRACEABILITY: 0 requirements / 201 work items / 0 errors / 243 warnings
```

...while the cells named `4428 bytes` for a 4370-byte file.

## Data (measured from the committed bytes, not from the cells)

```text
081  4370  a0272451912214b9608f4050f2168f22fece00010de305fca039ac892ac44f0c
085  7631  80a1ecb80d093c69b3a1921eb7146852df44a0bf4aa5da775f8907fd4f5447f9
084  4717  3e02da52ac4560ec1d8a2eca1b88a9102354401e14377b8476961740c05d6745
101  4412  de3b9b80c952096d7ba14b5226517eed8c14b61593328f80d3a3cf3f1122fc94
102  4412  468a1d4fd8f43d81c8ffba081afd46497b54a2b427849838946163785716072d
241  7105  2bcdadfaa7a7ed85e6080058e3eefbacd77cc0347037089c3d814adfe0b4927d
```

AID-2026-241's `Status` cell said `DISPATCHED` while PR #1325 merged it as `3daebd2c` on `2026-11-27T04:38:42Z`; the cell now says so. Its `Review` and `Acceptance` cells are untouched: a merge is not an independent review and not Owner acceptance.

`git diff --stat` for the INDEX is 6 lines, 6 insertions, 6 deletions. Nothing else in the file moved: the header at line 54, the nine-column separator at line 97, the row-block layout, and AID-2026-071's missing trailing pipe are all out of scope and unchanged.

## Check (T-09)

In `validate_index_and_manifests()`, so both `--index-only` and the default entry point run it, in the existing required context (`Check INDEX rows against the work-item tree`, `repository-hygiene.yml`):

- compares the INDEX `Prompt` cell with the manifest's **top-level** `prompt_bytes` / `prompt_sha256`, not with the file: the prompt/blob-pin checkers already compare the manifest to the bytes, and this is the other edge of the same triangle;
- fails on byte mismatch, digest mismatch, conflicting digests in one cell, a missing half of the INDEX pair, an incomplete manifest pair, an unparseable digest, and an INDEX claim with no manifest declaration;
- closed placeholder set (`PENDING`, `NOT_VERIFIED`, ... ) — no fuzzy inference;
- a nested `session_evidence[].executed_prompt_sha256` is not a top-level declaration;
- rows without a trailing pipe are parsed; duplicate rows stay T-04's finding, so T-09 cannot pick one of them and call it a pass.

## Why a ledger

95 findings already exist on `main`:

```text
$ python scripts/check_traceability.py --index-only   # with T-09, no ledger
FAIL TRACEABILITY: 0 requirements / 201 work items / 95 errors / 243 warnings
  41 INCOMPLETE / 39 UNDECLARED / 15 BYTES_MISSING
```

Fixing them means editing ~80 manifests, which is the separate `restore canonical prompt pins` change, not this one. `scripts/ci/baselines/t09-index-prompt.txt` names each of the 95: an unlisted finding fails, and a listed finding that stops reproducing also fails, so the ledger can only shrink. The seven cells fixed here are not in it.

```text
$ python scripts/check_traceability.py --index-only   # after
PASS TRACEABILITY: 0 requirements / 201 work items / 0 errors / 243 warnings
T-09 INDEX/manifest prompt parity: 95 baselined, 49 not comparable
```

## Tests

`scripts/test_check_traceability_index_prompt.py` — 14 tests, run by the existing `Self-check the traceability gate` step:

```text
$ cd scripts && python -m unittest test_check_traceability_index_prompt
Ran 14 tests in 0.092s
OK
$ python -m unittest test_check_traceability test_check_traceability_sanitize
Ran 47 tests in 51.360s
OK
```

```text
$ python scripts/ci/check_test_reachability.py
Test reachability: 106 test files, 106 reachable, 0 unreachable
```

## Negative verification (each exits 1, tree restored afterwards)

```text
NV1  INDEX bytes 4370 -> 4428
     001. .../AID-2026-081/manifest.yaml -> ERROR T-09 AID-2026-081 BYTES_MISMATCH INDEX says 4428 bytes, manifest says 4370
NV2  INDEX sha256 last digit flipped
     001. .../AID-2026-081/manifest.yaml -> ERROR T-09 AID-2026-081 SHA_MISMATCH INDEX digest differs from the manifest's prompt_sha256
NV3  manifest prompt_sha256 removed, INDEX keeps the concrete digest
     001. .../AID-2026-081/manifest.yaml -> ERROR T-09 AID-2026-081 INCOMPLETE manifest declares only prompt_bytes
NV4  081 row wrapped in an HTML comment
     001. .../AID-2026-081/manifest.yaml -> ERROR T-04 manifest ... exists on disk but is not indexed
