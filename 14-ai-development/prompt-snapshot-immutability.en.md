---
document_metadata:
  domain: ai-development
  role: design-specification
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-02"
      last_verification_note: "Measurement commands were run by the delivery agent on origin/main 18c16d8d07; stdout is quoted in the body. The §1–§5 criteria and classification names were produced by a ChatGPT session and have not been independently reviewed."
    usage_status: Active
    modification_status: Modified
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Prompt Snapshot Immutability Contract (CANDIDATE)

- Work Item: M20-PROMPT-LOCK (no AID allocated)
- Date: 2026-12-02
- Baseline: `origin/main` = `18c16d8d07835212c8328bd1aa7d49a6fd6edae7`
- Status: **CANDIDATE**
- Attribution: user-authorized operator (delegated by account owner)
- Scope: documentation and a read-only validator specification; no implementation

This document turns "a historical prompt snapshot is immutable evidence" into decidable contract text. It delivers three things: an honest inventory of the guardrails that already exist (which are running, which are merely implicit), a read-only validator specification (criteria, exit codes, output; no implementation), and a governance reading that splits the DM-15 missing-steward ledger into "ordinary remediation" and "externally carried evidence".

Every number below comes from commands run on 2026-12-02 against `18c16d8d07`; inferences are marked "inferred".

## §1 Immutability Contract

### 1.1 Snapshot Definition and Path Criteria

"Snapshot" is not simply `prompt-v*.md`. The same class of evidence also lives in `*.source.txt` (see 1.5), and manifests carry separate executed-prompt and session-evidence references. Three layers:

- **Prompt Snapshot**: an immutable file that carries the historical prompt's content identity.
- **Prompt Evidence Reference**: a manifest or evidence pointer to a snapshot.
- **Snapshot Metadata**: external metadata describing a snapshot's identity, provenance and integrity.

**Ruling: content role first, path rule as fallback.**

| Class | Decidable path | In scope of the contract |
|---|---|---|
| Versioned prompt snapshot | `14-ai-development/work-items/*/prompt-v*.md` | yes |
| Original prompt source file | `14-ai-development/work-items/*/*.source.txt`, referenced by a manifest or evidence as the prompt source | yes |
| Executed prompt snapshot | `prompt-v*-executed.md` | yes (already covered by the row above) |
| errata / scope correction | `prompt-v*-errata.md`, `prompt-v*-scope-correction.md` | yes, but supplementary in semantics |
| session evidence | a file referenced by `session_evidence[*]` that carries historical prompt evidence | yes |
| Ordinary explanatory document | a `.md` that merely mentions a prompt and carries no historical prompt identity | no |

Notes:

- `prompt-v1-executed.md` already falls inside `prompt-v*.md`; no conflicting second rule is introduced.
- `prompt-v1-errata.md` / `prompt-v2-scope-correction.md` match the same pattern; being supplementary does not license editing the original snapshot.
- `.source.txt` must not be auto-classified by extension alone; it needs a manifest/evidence reference or an explicit census entry.
- For historical snapshots under other extensions, an explicit classification record outranks extension inference.

### 1.2 Integrity Authority and Conflict Resolution

| SHA-256 | Bytes | Verdict |
|---|---|---|
| match | match | PASS |
| differ | match | MISMATCH |
| match | differ | INCONSISTENT_PIN |
| differ | differ | MISMATCH |
| missing | present | INCOMPLETE |
| present | missing | INCOMPLETE |
| both missing | — | UNPINNED |

**SHA-256 decides content identity; bytes cannot substitute for SHA-256.** When SHA matches but bytes differ, the verdict is `INCONSISTENT_PIN`, never PASS on the grounds that "the hash agrees".

With multiple valid pins:

1. never pick the looser pin;
2. every valid pin must match the file's bytes;
3. any single mismatch fails the whole check;
4. `executed_prompt_sha256` must not replace the top-level `prompt_sha256`, nor be a candidate source for it (consistent with `00-governance/registry-migration/policy.md` §4.8).

### 1.3 Permitted and Prohibited Changes

**Permitted:**

- adding standalone errata, scope-correction, review-report or evidence files;
- adding manifest references that point at an existing snapshot;
- adding external SHA-256, bytes, provenance, commit/blob evidence;
- adding a standalone immutability census;
- correcting a wrong manifest pin, provided an auditable repair record is kept and the current file content is not passed off as the original bytes without proof;
- adding steward and governance metadata outside the snapshot.

**Prohibited:**

- appending front matter inside a snapshot;
- appending any bytes at the start, end or middle of a snapshot;
- modifying any existing byte, including whitespace, punctuation and line endings;
- LF/CRLF conversion;
- adding, removing or converting a BOM;
- re-encoding UTF-8 or any other encoding;
- Unicode normalization;
- auto-formatting, Markdown repair, trailing-whitespace cleanup;
- rewriting a snapshot to satisfy DM-15, document management or schema requirements;
- editing a manifest pin to cover up an unauthorized snapshot change.

"Immutable" here means **byte-immutable**, not "semantically identical".

### 1.4 Executable Violation Criteria

For a registered immutable-evidence file, any of the following is a `VIOLATION`:

1. the path exists in the registered baseline but not in the target commit;
2. the current SHA-256 differs from the registered SHA-256;
3. the current byte count differs from the registered byte count;
4. an unauthorized change exists with no standalone attribution record;
5. the file is still referenced by a manifest but its pin is incomplete or unparseable;
6. the file was silently removed from the immutability census;
7. the original snapshot was replaced by a governance-metadata rewrite.

**Key criterion: "the content looks the same" or "Markdown still parses" never waives a byte difference.**

### 1.5 Violations That Already Happened (measured)

On `18c16d8d07` the repository's own manifest-pin checker already reports four drifted prompt snapshots, and all four now start with a `---` + `document_metadata:` block, i.e. they were damaged by "adding front matter":

| File | declared sha256 | actual sha256 | bytes declared → measured |
|---|---|---|---|
| `AID-2026-600/prompt-v1.md` | `96fc4705281d7b38ff63416b44d4144c4c5c5ad5fd02da1166073fcbd22a0d82` | `8a829185e6106ebc3ef8ffd716dcba115fb249ce0ba0e52cbf37b7fa286f3d8e` | 1836 → 1798 |
| `AID-2026-707/prompt-v1.md` | `484e56c9ca7ce6d7b446475caa9aa3c8e2637859b7a450418eb04bb4820c4581` | `fa5ac1fc9a259429a9c94bddf7f659cb21cbb1975ba691360284a5b7df8843a5` | 14856 → 15586 |
| `AID-2026-822/prompt-v1.md` | `e38abc9ecd1173abaee4dd4725a0aac938b90827ef04cfea1687d5b3bfa46cbb` | `3cbbb630ace228808adead144a25a125feb96feda8b92ddce90598258053e747` | 3982 → 3977 |
| `AID-2026-920/prompt-v1.md` | `1e99aa88b17003eeec367aaacffc253d8459bd6969e88dae7008c53edf9f845e` | `90d291545b8b1c417ec2fd1ee7057d703f95b7c9ef20d7d336bf8c244f86f623` | undeclared → to be registered |

Attribution (git):

- `AID-2026-707`: `6a33dd26ae` (#2121, *repair AID-2026-707 evidence front matter*) inserted 29 front-matter lines into `prompt-v1.md`; the manifest was not updated;
- `AID-2026-822`: `c2b0031dd0` (#2212, *repair front matter schema violations*), same mechanism;
- `AID-2026-600`: `36be2ba5b2` changed one line inside the snapshot in place, while the manifest kept `96fc47…`;
- `AID-2026-920`: `d2113aa785` (#2116, *repin owner-snapshot blob … retire the stale CRLF pin*) created the snapshot and wrote the pin in the same commit, but the two sides disagree (apparently only one side was updated after re-encoding).

**None of these four is among the 88 missing-steward files** — they left that list precisely because steward front matter was added, and that is what broke the pin. The DM-15 steward pressure destroyed exactly the evidence chain it was meant to protect.

Additionally, `AID-2026-186` / `AID-2026-241` pin `prompt-v1-original.source.txt` through `session_evidence[0]`, with bytes 2285 → 2340 and 6983 → 7130 and mismatching sha: the collapse is not limited to the `prompt-v*.md` filename.

## §2 Existing Guardrails Inventory

### 2.1 Implicit `deferred_required` Exemption

`scripts/check_document_management.py`:

- `:912` parameter `deferred_required: frozenset[str] = frozenset()`;
- `:937` skips a missing required field when `sub.get("required") is True and f"{where}{name}" not in deferred_required`;
- `:948` threads it through recursion;
- `:1007-1008` comment: steward is schema-required for new/changed documents while DM-15b tracks the grandfathered corpus against its census;
- `:1009` the single call site `check_kinds(meta, schema(root), errors, deferred_required=frozenset({"steward"}))`.

So the schema declares `steward` required and this one call site exempts it, while no document states "prompt snapshots therefore carry no steward". **This is an implementation-level implicit exemption, not a defined immutability policy.**

`deferred_required` is also not proof that snapshots are permanently steward-exempt. What must be written down is:

> For a snapshot formally registered as `immutable-evidence`, steward must not be satisfied by editing the snapshot; its governance responsibility is carried by external evidence registration and pins.

### 2.2 Existing SHA/bytes Guardrails (they exist, and they are red)

| Tool | Capability | Role |
|---|---|---|
| `scripts/ci/check_manifest_blob_pins.py` | compares manifest pins with file bytes across top-level and nested `prompt.*`, `executed_*`, `session_evidence[i].*`; exit 0/1/2 | authoritative manifest→blob consistency check |
| `scripts/ci/check_prompt_commit_trace.py` | compares prompt blob bytes with HEAD prompt bytes and enforces `prompt_sha256` | commit/blob history trace |
| the read-only classification validator of §3 | classification census, coverage, attribution, classification completeness | governance layer; **does not recompute existing pins** |

Wiring: `.github/workflows/repository-hygiene.yml:157,170,214,231`, `.github/workflows/gates.yml:399,409,416,426,435,503,508,557`; exception ledger `scripts/ci/baselines/manifest-blob-pins.txt` (the four files above are not listed).

Conclusion: sha consistency is **not unmanaged**; it is "managed and currently red". What is missing is contract text and explicit classification, not a second calculator.

### 2.3 Gaps and Priorities

| Priority | Gap | Problem | Response |
|---|---|---|---|
| P0 | no immutability contract text | nothing forbids editing historical snapshots | §1 |
| P0 | no explicit classification of the 88 | DM-15 still counts them as missing steward | standalone census |
| P0 | no change-attribution rule | drift is detectable but does not establish responsibility or authorization | external provenance record |
| P1 | no classification coverage check | cannot prove every protected file is registered | §3 validator |
| P1 | incomplete sentinel coverage | the `NOT_AVAILABLE` string form is not covered by the existing sentinel logic | validator reports `INCOMPLETE` |
| P1 | missing vs unpinned conflated | path missing / pin missing / pin incomplete collapse into one bucket | four diagnostic categories |
| P2 | adjacent extensions uncovered | `*.source.txt` and similar evidence are not uniformly in scope | extend census scope |
| P2 | CI blocking policy undefined | checks exist but the contract states no blocking condition | §3.8 |

### 2.4 Handling NOT_AVAILABLE

`AID-2026-828` writes `NOT_AVAILABLE` into `prompt_sha256` / `prompt_bytes`, a form the existing sentinel logic does not cover. The classification validator must treat all of the following as "no valid pin" and emit `INCOMPLETE`: field absent, `null`, empty string, `NOT_AVAILABLE`, and any other placeholder string the schema does not allow. A placeholder string is never a valid SHA or a valid byte count. This requires no change to `check_manifest_blob_pins.py` and none to its sentinel logic.

## §3 Read-only Validator Specification

### 3.1 Name and Responsibilities

`scripts/ci/check_prompt_snapshot_immutability.py`

Responsibility: verify that the snapshot classification census is complete, consistent with repository paths and manifest references, and free of unattributable change. It **does not reimplement the manifest-pin SHA/bytes comparison.**

| Check | This script | `check_manifest_blob_pins.py` |
|---|---|---|
| census validity | yes | no |
| immutable-evidence coverage | yes | no |
| path existence | yes | related check exists |
| manifest SHA/bytes comparison | not reimplemented | yes |
| `NOT_AVAILABLE` classification | yes (as INCOMPLETE) | existing behaviour kept |
| change attribution | yes | no |
| pin presence | yes (coverage state) | yes (concrete pins) |
| pin consistency | consumes existing results or delegates | yes |

### 3.2 Inputs

```bash
python scripts/ci/check_prompt_snapshot_immutability.py \
  --commit HEAD \
  --baseline origin/main \
  --inventory scripts/ci/baselines/prompt-snapshot-immutability.json
```

| Flag | Required | Meaning |
|---|---|---|
| `--commit` | yes | commit under inspection |
| `--baseline` | yes | baseline used for change and attribution comparison |
| `--inventory` | yes | immutable-evidence census |
| `--json` | no | machine-readable output |
| `--changed-only` | no | report only files changed against the baseline |

All file content must be read from the named commit; never mix working-tree content with commit content (inferred: reading through the Git object database is more reliable).

### 3.3 Classification Inventory Structure

Standalone file `scripts/ci/baselines/prompt-snapshot-immutability.json`; it is not a second manifest and does not change the work-item registry.

```json
{
  "schema_version": 1,
  "policy": "immutable-evidence",
  "entries": [
    {
      "path": "14-ai-development/work-items/AID-2026-100/prompt-v1.md",
      "classification": "immutable-evidence",
      "steward_semantics": "external-evidence-ownership",
      "sha256": "<verified-original-sha256>",
      "bytes": 2405,
      "source": "manifest.yaml",
      "source_commit": "<verified-commit>",
      "change_policy": "no-in-place-modification"
    }
  ]
}
```

The example shows structure, not the 88-entry list; `source_commit` must be a verified value. **A historical file whose original SHA cannot be established must not have its current SHA auto-registered as the trusted original**, or a damaged file would be re-certified as original evidence; register it as pending verification instead.

### 3.4 Validation Criteria

| ID | Criterion | Failure class |
|---|---|---|
| V01 | inventory format, version, fields valid | INVALID_INVENTORY |
| V02 | every registered path exists in the target commit | ABSENT |
| V03 | the file is explicitly registered as `immutable-evidence` | UNCLASSIFIED |
| V04 | every file has a valid SHA-256 | INCOMPLETE |
| V05 | every file has a valid byte count | INCOMPLETE |
| V06 | the corresponding manifest/evidence pin is locatable | UNPINNED |
| V07 | pin values do not conflict with inventory values | INCONSISTENT_PIN |
| V08 | current bytes match the confirmed baseline SHA/bytes | MISMATCH |
| V09 | every addition, deletion and rewrite has an attribution record | UNATTRIBUTED_CHANGE |
| V10 | no snapshot referenced by a manifest is unregistered | UNCLASSIFIED |

An attribution record never legitimizes a change: an in-place edit that violates the contract remains a `VIOLATION` even with attribution; attribution exists to establish responsibility, incident scope and the recovery path.

### 3.5 Four Core Diagnostic Categories

| Category | Definition |
|---|---|
| `MISMATCH` | file exists but actual SHA/bytes differ from the declared values |
| `ABSENT` | a registered snapshot path does not exist in the target commit |
| `UNPINNED` | file exists but no valid pin is identifiable |
| `INCOMPLETE` | a pin exists but SHA/bytes are missing, placeholder or unparseable |

A file may carry several problems; the primary category is reported in the order `ABSENT → INCOMPLETE → UNPINNED → MISMATCH`. Other governance errors are reported separately and never folded into these four.

### 3.6 Exit Codes

| Exit | Meaning |
|---|---|
| `0` | PASS: classification, paths, pin coverage and attribution all pass |
| `1` | VIOLATION: MISMATCH / ABSENT / UNPINNED / unclassified file / unauthorized change |
| `2` | INCOMPLETE: inputs, inventory, commit or necessary evidence incomplete, verdict impossible |
| `3` | INVALID_INPUT: flags, inventory schema or input format invalid |

Priority: a definite violation is `1` even alongside incomplete evidence; no violation but an unfinished check is `2`; unparseable flags or inventory are `3`; everything complete and clean is `0`.

### 3.7 stdout Format

```text
PROMPT-SNAPSHOT-IMMUTABILITY: VIOLATION
commit: <commit>
baseline: <baseline>
inventory: <inventory>

SUMMARY:
  classified: <n>
  verified: <n>
  MISMATCH: <n>
  ABSENT: <n>
  UNPINNED: <n>
  INCOMPLETE: <n>
  UNATTRIBUTED_CHANGE: <n>

DETAIL:
  MISMATCH  path=<path> declared_sha256=<sha> actual_sha256=<sha> declared_bytes=<n> actual_bytes=<n>
  ABSENT    path=<path>
  UNPINNED  path=<path>
  INCOMPLETE path=<path> reason=<reason>

EXIT: 1
```

```json
{
  "status": "VIOLATION",
  "commit": "<commit>",
  "baseline": "<baseline>",
  "summary": {
    "classified": 0, "verified": 0,
    "MISMATCH": 0, "ABSENT": 0, "UNPINNED": 0,
    "INCOMPLETE": 0, "UNATTRIBUTED_CHANGE": 0
  },
  "diagnostics": []
}
```

### 3.8 CI Integration and Blocking Policy

Wire into `.github/workflows/repository-hygiene.yml`, after the manifest blob-pin check; order: manifest/schema basics → `check_manifest_blob_pins.py` → `check_prompt_commit_trace.py` → `check_prompt_snapshot_immutability.py` → the remaining document checks that do not depend on snapshot integrity.

**Ruling: once formally wired, the classification validator must be blocking.** This round adds no CI wiring and does not require clearing the four known mismatches. Blocking preconditions: the 88 have verified registrations, the trusted source of the original pins is established, known anomalies sit in an explicit exception ledger, and the validator cannot re-register an existing anomaly as PASS. Until then it runs locally and observes non-blocking in CI.

## §4 DM-15 Convergence Plan

### 4.1 Classification Targets (with arithmetic correction)

| Class | Count | Action |
|---|---:|---|
| DM-15 missing steward (measured now) | 351 | current baseline |
| of which historical prompt snapshots | 88 | classify as `immutable-evidence` |
| remaining documents missing steward | 263 | ordinary steward remediation |

**Arithmetic correction: 351 − 88 = 263, not 157.** If the target really is 157, another 106 documents need their own lawful classification or disposition; nothing in the current evidence shows those 106 fall into any other exemption class.

**Ruling: this round approves the 351 → 263 classification split only; it does not approve any claim that 351 → 157 is evidenced.** If those 106 are later found to satisfy existing lawful classification conditions, record their evidence separately; never widen `immutable-evidence` to hit a number.

(The 355 quoted in the task brief is an earlier baseline; the same `--list-missing --json` yields 351 on current main.)

### 4.2 Explicit Classification of the 88 Files

The classification name is fixed: `immutable-evidence`. Substitutes are forbidden: `deferred`, `legacy`, `grandfathered`, `steward-exempt`, `unclassified` (they imply, respectively, "merely postponed", "protection unstated", "no governance duty", and the opposite of the goal).

Meaning of `immutable-evidence`:

> The file itself carries historical evidence identity and its content is not modifiable; its governance responsibility is carried by external identity pins, provenance records and the attribution chain, not by appending steward metadata inside the file.

### 4.3 Classification Carrier

**Ruling: a standalone JSON census; no metadata is written into the 88 snapshots and no existing work-item manifest field is changed.**

Rationale: no snapshot edit, no manifest-schema change, no registry-migration-policy change, readable by the read-only validator, classification additions and removals auditable through Git history, and confirmed original pins are distinguishable from pending verification.

### 4.4 Relationship to `deferred_required`

Hard boundary: this round changes neither `scripts/check_document_management.py` nor `deferred_required` nor the schema required rules. Two layers must therefore stay separate:

- **Layer 1, raw DM-15 output**: the current command still reports 351 missing, including the 88 snapshots.
- **Layer 2, governance classification**: after the external census, the ledger reads `DM-15 raw missing: 351 / immutable-evidence: 88 / ordinary steward remediation: 263`.

**A standalone census does not change `check_document_management.py --list-missing` output by itself.** Making the tool itself report 263 needs a future code-level authorization to consume an explicit classification source; this round forbids that change. Consequently this round may not claim the tool converged to 263, and certainly not to 157.

### 4.5 Why This Is Not an Exemption Escape

All five must hold:

1. the 88 paths are listed individually; a glob is not a substitute for the list;
2. each entry has its own SHA-256;
3. each entry has its own byte count;
4. each entry has a traceable manifest/evidence source;
5. any future content drift produces a blocking violation.

Together these show the files are not an omission, not an indefinite historical ignore, and not ownerless: they carry historical evidence responsibility backed by external pins. **Moving steward semantics from inside the snapshot to external evidence governance is not the cancellation of steward responsibility.**

### 4.6 Handling the Remaining Documents

The remaining 263 continue on the ordinary DM-15 path: no bulk `immutable-evidence` classification, no automatic exemption because a file shares a work-item directory, no mistaking ordinary design documents, reports or decision records for historical snapshots. Documents that need steward satisfy it in the document body or through an existing lawful external carrier, and the existing DM checker verifies before and after. If one of them truly is historical evidence, submit its classification basis separately.

## §5 Detection Commands

### 5.1 Full Local Detection

```bash
python scripts/ci/check_manifest_blob_pins.py --commit HEAD
```

Baseline output for this round:

```text
manifests=349 pins=1029 ok=1014 mismatch=11 path_missing=0 incomplete=4 unbound=0 excluded=0
```

This checks all manifest pins, not only the 88 files.

### 5.2 Narrowing to the prompt-v*.md Subset

```bash
git ls-files '14-ai-development/work-items/*/prompt-v*.md'
```

Currently 355 files: `prompt-v1.md` 335, `prompt-v2.md` 11, `prompt-v1-executed.md` 6, and one each of `prompt-v3-w5-session-evidence.md`, `prompt-v2-scope-correction.md`, `prompt-v1-errata.md`. This is **every** snapshot path, not the 88-entry immutable-evidence list, and current bytes are not proof of original bytes.

### 5.3 Inspecting Known Mismatches

`check_manifest_blob_pins.py --commit HEAD` already prints `MISMATCH … declared=… actual=…` lines. The four files in §1.5 must stay under observation; all four are `MISMATCH`, not metadata problems fixable by "adding steward".

### 5.4 Classification of the Four Diagnostic States

| Category | Detection condition | Handling |
|---|---|---|
| `MISMATCH` | SHA or bytes differ from the trusted declaration | keep the anomaly, trace original bytes and the changing commit |
| `ABSENT` | registered path does not exist | check for deletion or path migration |
| `UNPINNED` | file exists but no pin is identifiable | establish traceable provenance |
| `INCOMPLETE` | pin empty, missing or placeholder | add trusted evidence; never guess |

`AID-2026-828` is `INCOMPLETE` (`NOT_AVAILABLE`), neither `MISMATCH` nor PASS.

### 5.5 Declared vs Actual

```bash
git show HEAD:14-ai-development/work-items/AID-2026-600/prompt-v1.md | sha256sum
git cat-file -s HEAD:14-ai-development/work-items/AID-2026-600/prompt-v1.md
```

Windows PowerShell equivalent (hash raw bytes; avoid piping binary through text conversion):

```powershell
$p = '14-ai-development/work-items/AID-2026-600/prompt-v1.md'
git show "HEAD:$p" | Out-File -Encoding Byte -Path "$env:TEMP\snap.bin"
(Get-FileHash "$env:TEMP\snap.bin" -Algorithm SHA256).Hash.ToLower()
(Get-Item "$env:TEMP\snap.bin").Length
```

The existing script is not shown to support path filters or per-file JSON (this round invents no `--path` / `--filter`); per-file four-state diagnostics and full declared/actual output belong to the §3 validator.

### 5.6 Governance of Current Anomalies

**Ruling: this round does not repair the four known mismatches** (AID-2026-600 / 707 / 822 / 920); they stay exposed as `MISMATCH`. Do not add front matter again, do not overwrite the declared manifest SHA with the actual one, do not re-register the current file as the trusted original, do not silently drop it from the census, and do not mark it PASS as a "historical repair". Restoring original bytes requires provable original content (Git blob or equivalent trusted evidence) and an independently authorized follow-up task. `AID-2026-828` stays exposed as `INCOMPLETE`. `AID-2026-186` / `AID-2026-241` go to a follow-up extension survey and are not declared damaged until original pin evidence exists.

### 5.7 Current Detection Findings

> On `18c16d8d07`, `check_manifest_blob_pins.py --commit HEAD` measured 349 manifests / 1029 pins / 1014 ok / 11 mismatch / 0 path_missing / 4 incomplete / 0 unbound / 0 excluded. An independent direct comparison found 9 of 621 prompt-related pins mismatching, pointing at the same four files. All four were front-matter-patched or edited in place, and none of them is in the current 88-file missing-steward set.

This fact must not be rewritten as "all 355 pass" or "all 88 are damaged".

## What This Document Does Not Do

This document only defines the prompt-snapshot immutability contract, the guardrail gaps, the read-only validator specification, the classification plan and the local detection method. It explicitly authorizes none of the following:

1. modifying `scripts/check_document_management.py`;
2. modifying the `deferred_required` parameter, its recursive threading or its call site;
3. modifying any `prompt-v*.md` (front matter, steward, line-ending or encoding conversion, or any other byte-level edit);
4. modifying anything under `crates/`;
5. modifying any baseline file;
6. implementing the new validator, wiring a new CI job, or changing current CI blocking policy;
7. editing a manifest SHA-256 or byte count to cover up detected content drift;
8. treating current content as the original historical snapshot automatically;
9. classifying any file as `immutable-evidence` without supporting evidence.

This round delivers exactly two documents: `14-ai-development/prompt-snapshot-immutability.md` and `14-ai-development/prompt-snapshot-immutability.en.md`.

AID-2026-600 / 707 / 822 / 920 keep their current state: no restore, no rewrite, no re-pin, and they must keep being detected as `MISMATCH` by the §5 method. The `NOT_AVAILABLE` pin of AID-2026-828 stays `INCOMPLETE`.

This document is a contract and specification for follow-up governance; it does not mean the code, census, validator or CI guardrails have landed.
