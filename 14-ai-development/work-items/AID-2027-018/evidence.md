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
- Exact PR Head SHA: `e7beb2c11dcd5d38f4674d10c2b67f652ddd58e8`
- PR state at GitHub readback: OPEN, not merged

The PR updates these two documentation artifacts:

- `13-engineering-decisions/rt-evidence-ledger.md`
- `13-engineering-decisions/rt-evidence-ledger.en.md`

The PR body read back from GitHub declares `AI-assisted work: YES`, but currently declares `Work Item ID: NONE`. That declaration is the Session Evidence traceability defect addressed by this Work Item.

## 2. Prompt snapshot

The operator supplied the following exact prompt snapshot identity and will place the original bytes at the declared path:

- Path: `14-ai-development/work-items/AID-2027-018/prompt-v1.md`
- Bytes: `63001`
- SHA-256: `f01bda1c67c507f905855fcda4a8c46286a2becdb772155267ed11740c5c3093`
- Prompt ID: `AID-2027-018-PROMPT`
- Version: `v1`
- Provenance: `NOT_VERIFIED`

This session has not independently read and hashed the resulting file. No Git blob SHA, prompt-containing commit SHA, or prompt creation timestamp is asserted here.

## 3. Session reference and ownership

The PR body supplies:

`conversation:6b14ec09-18bc-83ee-b3e8-a0ee34e2aa63`

The PR body describes the work as ChatGPT session content with OpenCode lane D performing mechanical application.

SMC was queried for the supplied conversation ID. The returned status was:

- `status: unknown`
- `work_item_id: null`
- `error: SESSION_OWNERSHIP_UNKNOWN`

Therefore:

- The supplied conversation reference is recorded as supplied.
- The conversation reference is not treated as proof of SMC ownership.
- Session ownership verification is `NOT_VERIFIED`.
- Prompt execution provenance is `NOT_VERIFIED`.
- No claim is made that SMC has linked this session to `AID-2027-018`.

## 4. Audit baseline and registered runner results

All RT verdicts in the ledger are bound to:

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

## 6. PR checks and baseline failures

### 6.1 Session Evidence — PR-specific red

The operator supplied the following Session Evidence failure output:

```text
MISSING: PR description: Work Item ID 'N/A (issue-driven architecture review)' is neither AID-YYYY-NNN(N) nor NONE
MISSING: PR description: Work Item ID NONE is only valid when AI-assisted work is NO with N/A references; a pull request that declares AI-assisted work YES must name a work item, because its session evidence entry is validated against that work item's manifest
```

The current PR body read back from GitHub confirms the relevant state:

```text
Work Item ID: NONE
AI-assisted work: YES
Session evidence reference(s): conversation:6b14ec09-18bc-83ee-b3e8-a0ee34e2aa63
```

The intended correction is to declare `AID-2027-018` and retain the supplied conversation reference while adding the Work Item's `session-evidence.md` reference. Session ownership must remain explicitly NOT_VERIFIED.

### 6.2 Pre-existing base-branch reds

The operator reports that these checks were already red on the exact base SHA:

- `Repository hygiene (hard gate)`
- `GOV-DOC-002`
- `Test reachability (canary)`

These are reported as existing base-branch failures, not failures introduced by PR #2845.

The PR body separately records that the whole-tree document-management/GOV-DOC-002 check returned exit code 2 on both the base and the PR Head. It reports no new DM-12 finding on base and no new DM-12 or DM-01 finding on the PR Head.

### 6.3 Reported green checks

The PR body records:

- `check_bilingual_docs.py`: PASS
- Bilingual baseline: 74 frozen, 0 new gaps
- `GOV-DOC-001`: PASS for the two changed paths

The PR body also records that full `cargo test`, `cargo clippy`, and `cargo fmt --check` were not run because this PR changes no Rust files.

## 7. Verification provenance and limits

The GitHub PR readback independently confirms the PR number, state, base SHA, head branch, head SHA, and the current PR-body declarations.

The contract and gate runner results, base check-run reds, and exact Session Evidence failure output above are recorded as operator-reported measurements. They have not been rerun by this registration session.

The prompt bytes and SHA-256 are also operator-supplied and have not been independently recomputed here.

No merge, Owner acceptance, independent review, session ownership verification, or prompt provenance verification is claimed.
