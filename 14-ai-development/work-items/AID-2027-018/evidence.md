# AID-2027-018 Evidence — Issue #2620 / PR #2845

## 1. Work Item and PR identity

- Work Item ID: `AID-2027-018`
- Repository: `oahcom/AiMemoryBrainArchitecture`
- Tracking issue: [#2620](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/2620)
- Related PR: [#2845](https://github.com/oahcom/AiMemoryBrainArchitecture/pull/2845)
- Superseded PR: #2843 is closed and replaced by #2845
- Base branch: `main`
- Exact base SHA: `40afc35eb83761aa0f64dac893198bb064542a49`
- Head branch: `docs/issue-2620-rt-evidence-ledger`
- Current PR head: read from GitHub at update time; this record intentionally does not pin a head SHA because each documentation correction changes it
- PR state at GitHub readback: OPEN, not merged

The seven changed paths in this PR are:

- `13-engineering-decisions/rt-evidence-ledger.md`
- `13-engineering-decisions/rt-evidence-ledger.en.md`
- `14-ai-development/work-items/AID-2027-018/manifest.yaml`
- `14-ai-development/work-items/AID-2027-018/prompt-v1.md`
- `14-ai-development/work-items/AID-2027-018/evidence.md`
- `14-ai-development/work-items/AID-2027-018/session-evidence.md`
- `14-ai-development/work-items/INDEX.md`

The two RT evidence-ledger documents above are the only business-content paths authorized by frozen prompt-v1.md section 1. The five Work Item paths are narrow repository-CI-mandated procedural evidence artifacts for Work Item registration and traceability, distinct from the business-content ledger edits. The Session Evidence workflow `.github/workflows/session-evidence.yml` validates the AI-assisted PR Work Item declaration and requires the corresponding manifest and session-evidence record at PR head. This classification describes CI procedure only; it does not claim separate user authorization, Owner approval, Owner authorization, or Owner acceptance.

The current PR body declares:

- `Work Item ID: AID-2027-018`
- `AI-assisted work: YES`
- Session evidence references: the supplied conversation reference and this Work Item's `session-evidence.md`

The Session Evidence Gate is green on the current PR workflow run.

## 2. Prompt snapshot

The prompt snapshot is stored at:

`14-ai-development/work-items/AID-2027-018/prompt-v1.md`

Its declared identity is:

- Prompt ID: `AID-2027-018-PROMPT`
- Version: `v1`
- Bytes: `63001`
- SHA-256: `f01bda1c67c507f905855fcda4a8c46286a2becdb772155267ed11740c5c3093`
- Git blob: `4223f93812bc68e61947edca96f58b61ade55d15`

The current repository snapshot identity is VERIFIED at the recorded PR snapshot: 63,001 bytes, SHA-256 `f01bda1c67c507f905855fcda4a8c46286a2becdb772155267ed11740c5c3093`, Git blob `4223f93812bc68e61947edca96f58b61ade55d15`. This verifies the stored file identity only; it does not prove which bytes the referenced session executed.

**SUPERSEDED / HISTORICAL_ONLY:** the earlier snapshot identity `48bdb99751c1a1537971c6e7109317a61cecc36d7377f63462df123919f1f894` / 62,998 bytes is retained only as a historical record and must not be treated as the current prompt snapshot.

Prompt execution provenance remains `NOT_VERIFIED`. A matching file hash and Git blob prove stored snapshot integrity and content addressing, not session-to-prompt execution provenance.



No prompt creation timestamp or independently verified session-to-prompt execution link is asserted.

## 3. Session reference and ownership

The PR body supplies:

`conversation:6b14ec09-18bc-83ee-b3e8-a0ee34e2aa63`

The PR body describes the work as ChatGPT session content with OpenCode lane D performing mechanical application.

The SMC session deliverability query returned:

- `status: unknown`
- `work_item_id: null`
- `error: SESSION_OWNERSHIP_UNKNOWN`

Therefore:

- The supplied conversation reference is recorded as supplied.
- The conversation reference is not treated as proof of SMC ownership.
- Session ownership verification remains `NOT_VERIFIED`.
- Prompt execution provenance remains `NOT_VERIFIED`.
- No claim is made that SMC has linked this session to `AID-2027-018`.

The current PR body declares `Work Item ID: AID-2027-018`, and the current PR workflow reports Session Evidence Gate as successful. That validates the PR's Work Item/session-evidence registration contract; it does not establish SMC session ownership.

## 4. Audit baseline and registered runner results

All RT verdicts in the two evidence ledgers are bound to:

`40afc35eb83761aa0f64dac893198bb064542a49`

### 4.1 RT contract registry

Operator-reported command:

```text
python -X utf8 scripts/ci/check_rt_contract.py --jobs 2 --timeout 1800
```

Reported result:

```text
RT CONTRACT SUMMARY: pass=3 fail=0 unverified=17
```

Exit code: `2`.

Only three contract entries were reported as PASS; seventeen remained UNVERIFIED. The non-zero result is not represented as a full contract pass.

### 4.2 Architecture Gates registry

Operator-reported command:

```text
python scripts/ci/check_rt_gates.py --run --report /var/tmp/rt2620-gates-report-final.json
```

Reported result:

```text
RT SUMMARY: passed=20 failed=0 not_runnable=0 path_missing=0 registered_pending=0
```

Exit code: `0`.

The reported result is 20/20 recorded gate runs Passed. This records the registered gate targets; it does not convert the seventeen UNVERIFIED contract entries into PASS or close the remaining V3 evidence gaps.

## 5. Evidence-ledger verdicts

The Chinese and English ledgers record the same verdict distribution:

- `13 PROVEN`
- `7 PARTIAL`

The seven PARTIAL gates are:

- RT-01
- RT-02
- RT-06
- RT-07
- RT-10
- RT-18
- RT-20

The Gap Register contains 13 open gaps:

- `RT-01-G1`
- `RT-01-G2`
- `RT-02-G1`
- `RT-02-G2`
- `RT-06-G1`
- `RT-07-G1`
- `RT-10-G1`
- `RT-18-G1`
- `RT-18-G2`
- `RT-20-G1`
- `RT-20-G2`
- `RT-20-G3`
- `RT-20-G4`

No verdict is promoted by this Work Item registration. The two ledgers remain evidence and adjudication indexes; this registration does not change the V3 contract or either runner's definitions.

## 6. PR checks and baseline findings

### 6.1 Session Evidence

The current PR body read back from GitHub confirms:

```text
Work Item ID: AID-2027-018
AI-assisted work: YES
Session evidence reference(s): conversation:6b14ec09-18bc-83ee-b3e8-a0ee34e2aa63; 14-ai-development/work-items/AID-2027-018/session-evidence.md
```

The current PR workflow reports:

- `Session Evidence Gate`: success

The previous Work Item ID `NONE` mismatch is no longer the current PR body state. The current Session Evidence Gate result is green.

SMC session ownership remains independently unverified as described in Section 3.

### 6.2 Repository hygiene and AID-2026-1013 attribution

The base SHA workflow run contains a failed `Repository hygiene (hard gate)` job:

- Workflow run: `47555737756`
- Job: `145785424466`
- Job conclusion: `failure`

The base job log does not contain `REVIEW_NODE_NOT_MAPPING`.

Its actual failure lines are:

```text
##[error]ratchet regression: PATH_MISSING manifest=14-ai-development/work-items/AID-2026-1013/manifest.yaml field=session_evidence[0].executed_prompt_snapshot_file classification=PATH_MISSING reason=PATH_ABSENT declared=0 actual=<not-queried> algorithm=bytes path=14-ai-development/work-items/AID-2026-1013/prompt-v1.md object_type=not_queried

##[error]ratchet regression: PATH_MISSING manifest=14-ai-development/work-items/AID-2026-1013/manifest.yaml field=session_evidence[0].executed_prompt_snapshot_file classification=PATH_MISSING reason=PATH_ABSENT declared=0000000000000000000000000000000000000000000000000000000000000000 actual=<not-queried> algorithm=sha256 path=14-ai-development/work-items/AID-2026-1013/prompt-v1.md object_type=not_queried

##[error]Process completed with exit code 1.
```

The base job's step `Self-check the review contract baseline` was `skipped`. Therefore, the base workflow log cannot be cited as having reported the review-contract finding.

The underlying `AID-2026-1013/manifest.yaml` already exists on the base tree and uses a flow-style `review: {...}` mapping. Running the current validator against the exact base/head pair on the remote VM produced:

```text
::error::review contract regression: '14-ai-development/work-items/AID-2026-1013/manifest.yaml': REVIEW_NODE_NOT_MAPPING
review_contract_baseline_version=1
review_contract_base=40afc35eb83761aa0f64dac893198bb064542a49
review_contract_event_base=40afc35eb83761aa0f64dac893198bb064542a49
review_contract_head=$HEAD_SHA
review_contract_baseline_entries=0
review_contract_base_findings=1
review_contract_effective_baseline_entries=0
review_contract_stale_baseline_entries=0
review_contract_head_findings=1
review_contract_new_findings=1
review_contract_baseline_growth=0
review_contract_scan_complete=true
```

The actual validator output above was produced against the current PR head.

Attribution:

- The malformed flow-style review node exists in the base tree; it was not introduced by this PR.
- The base workflow log did not report this review-contract finding because its review-contract self-check step was skipped.
- The active validator now scans the base and head trees and finds the same malformed node in both.
- The review-contract baseline inventory has zero entries, so the existing base finding is not grandfathered.
- The `new_findings=1` result is a baseline/ratchet enforcement issue, not evidence that this PR introduced the malformed manifest.

The current Repository hygiene check is therefore NOT PASS.

### 6.3 Other CI failures

The base and current PR workflow runs both report failures for:

- `GOV-DOC-002` / Architecture document management gate
- `Test reachability (canary)`

These workflow conclusions are red on both base and PR head. Their failure states must not be described as passing. The base workflow's Repository hygiene failure is documented separately in Section 6.2 because its logged failure reason differs from the current review-contract finding.

### 6.4 Bilingual documentation

Independent remote command on the exact PR head:

```text
BASE_SHA=40afc35eb83761aa0f64dac893198bb064542a49 HEAD_SHA=$HEAD_SHA PR_BODY='BILINGUAL-MANIFEST: COMPLETE' python3 -X utf8 scripts/check_bilingual_docs.py
```

Result:

```text
bilingual baseline: 74 frozen, 0 new gaps
Bilingual documentation and prompt-library gate: PASS (7 changed paths inspected).
EXIT_BILINGUAL=0
```

This is a structural gate result only; semantic parity still requires independent review.

### 6.5 Prompt-to-commit trace

Independent remote command:

```text
python3 -X utf8 scripts/ci/check_prompt_commit_trace.py --root . --commit $HEAD_SHA --base 40afc35eb83761aa0f64dac893198bb064542a49 --audit-only
```

Result:

```text
PROMPT-COMMIT-TRACE manifests=412
PRIMARY NO_TRACE=382
PRIMARY DIGEST_UNPINNED=4
PRIMARY DIGEST_MISMATCH=1
PRIMARY COMMIT_UNREACHABLE=0
PRIMARY TRACEABLE=25
EXIT_PROMPT_TRACE=0
```

This was an audit-only invocation. Exit code 0 is not a claim that every manifest in the repository is traceable.

### 6.6 Snapshot whitespace

`git diff --check` reports trailing whitespace in `prompt-v1.md` at lines 706 and 771 and a blank line at EOF. The prompt snapshot's independently verified byte count and SHA-256 are recorded in Section 2. Do not normalize or edit this frozen prompt snapshot as part of the documentation corrections unless its snapshot identity is intentionally replaced and re-verified.

## 7. Verification provenance and limits

GitHub PR readback independently confirms:

- PR #2845 is OPEN and not merged.
- Base branch is `main` at `40afc35eb83761aa0f64dac893198bb064542a49`.
- Head branch is `docs/issue-2620-rt-evidence-ledger`.
- Current head was read from GitHub at update time and is not pinned in this file.
- The PR body declares Work Item ID `AID-2027-018` and AI-assisted work YES.
- The current Session Evidence Gate is successful.

The prompt snapshot's byte count and SHA-256 were independently recomputed on the exact current PR head.

The following runner results remain operator-reported rather than independently rerun in this registration session:

- RT contract registry: 3 PASS / 17 UNVERIFIED, exit 2.
- Architecture Gates registry: 20/20 recorded runs Passed, exit 0.

The following checks were independently rerun on the exact frozen PR head:

- Repository hygiene: exit 1; one review-contract finding on AID-2026-1013.
- Bilingual documentation: PASS; 7 changed paths, 74 frozen, 0 new gaps.
- Prompt-to-commit trace audit-only: exit 0.
- Prompt snapshot byte count and SHA-256: match.

The Work Item manifest currently retains `id_status: PROVISIONAL`. No Owner acceptance, independent review, SMC session ownership verification, prompt execution provenance verification, or PR merge is claimed.
