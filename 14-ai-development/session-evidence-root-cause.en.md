---
document_metadata:
  domain: ai-development
  role: review-report
  steward: "Architecture Governance"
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

# Root cause: `session-evidence.md` regenerates the same red every time a work item arrives

## Conclusion

Every new work item produces a fresh batch of GOV-DOC-002 errors, and the cause is neither a broken gate nor a corpus that is wrong on the whole. The dispatch chain has never turned the authoritative metadata contract into a generation constraint. No generator exists: the file is hand-written by a dispatched AI sub-session, the only YAML it can reach in the same directory is `manifest.yaml`, and the eleven illegal keys are that file's field set renamed. The correct skeleton exists (schema v3 plus template) but no entry point aimed at work-item authors references it. GOV-DOC-002 does report red on the pull request, but it is not a required status check, so red merges anyway.

| Role | Actual subject | Outcome |
|---|---|---|
| Producer | Dispatched AI sub-session (no generator, no template) | Writes `session-evidence.md` from `prompt-v1.md`, mapping `manifest.yaml` fields into `document_metadata` |
| Interceptor | `scripts/check_document_management.py` (GOV-DOC-002, incremental `--require-changed`) | 11 DM-02 plus 4 DM-01 per file, all hits |
| Releaser | GitHub branch protection `requiredStatusCheckContexts` | Three contexts only, GOV-DOC-002 absent, red merges |

Evidence: `scripts/ci/config/main-required-contexts.json:10-14`, `.github/workflows/document-management.yml:33,186`.

## 1. Who generates these files

**There is no generator.** A full-text search for `session-evidence.md` across `scripts/**` and `.github/**` returns only read paths, test fixtures and suffix validation, never a write:

| Location | Behaviour |
|---|---|
| `scripts/ci/check_work_item_manifest_schema.py:391` | requires `session_evidence_ref` to end in `session-evidence*.md` |
| `scripts/ci/reports/work-item-manifest-schema-violations.md:445` | historical violation list, read only |
| `scripts/ci/test_check_manifest_blob_pins.py:1978` | unit-test fixture |
| `scripts/ci/test_check_session_identity.py:421` | unit-test fixture |
| `scripts/test_check_work_item_manifest_schema.py:109` | `write_text("fixture session evidence\n")` inside a fixture |
| `scripts/ci/bind_session_evidence_input.py:54` | binds the Check Run input digest to `RUNNER_TEMP/session-evidence-input.json`; produces no Markdown |
| `scripts/check_session_evidence_workflow_shape.py` | validates the workflow YAML shape only |

Three generation paths exist, all of them "a human or a model copies whatever is nearest":

**Path one: the prompt says so directly.**
`14-ai-development/work-items/AID-2026-927/prompt-v1.md:30` states verbatim that the repository's AID directory structure is `manifest.yaml` + `prompt-v1.md` + `session-evidence.md`, and dictates "this task does not claim the ID, so `id_status` must be written as `UNCLAIMED`" — the one illegal key that is named explicitly. The same file at `:58` asks for "the `manifest.yaml` field values (aligned to AID-2026-907's existing field set: `status`, `id_status`, `risk` …) and the section skeleton of `session-evidence.md`".
`14-ai-development/work-items/AID-2026-833/prompt-v1.md:30` likewise requires the directory to contain `manifest.yaml`, `session-evidence.md` and `prompt-v1.md`.
Neither prompt contains the string `document_metadata`, and neither points at the schema or the template.

**Path two: copy the adjacent manifest and rename.**
The only YAML in the work-item directory is `manifest.yaml`, whose field set is `work_item_id / title / status / id_status / date / repository / base_branch / base_commit_sha / prompt_file`. The producer maps it into `document_metadata`:

| `manifest.yaml` field (`AID-2026-927/manifest.yaml:1-20`) | Key written into `document_metadata` |
|---|---|
| `work_item_id` | `document_id` |
| `title` | `title` |
| `status` | `status` |
| `id_status` | `id_status` |
| `date` | `date` |
| `repository` | `repository` |
| `base_branch` | `base_branch` |
| `base_commit_sha` | `base_commit_sha` |
| `prompt_file` | `related_prompt` |
| (no counterpart) | `document_type` (constant filler) |
| (no counterpart) | `related_manifest` (filler) |

927 and 833 performed the same mapping independently: one instruction about which three files the directory holds, one identical wrong shape.

**Path three: reproducing a retired convention, not copying the majority.**
Front-matter shape of `14-ai-development/work-items/**/session-evidence*.md` per commit:

| commit | files | four-dimension schema v3 | legacy (`document_id`) | no front matter |
|---|---:|---:|---:|---:|
| `d2776681fd^` (before #2152 introduced 927) | 304 | 295 | 0 | 9 |
| `d2776681fd` (#2152) | 305 | 295 | 1 | 9 |
| `d57c03cc9d` (#2189 introduced 833) | 318 | 305 | 2 | 11 |
| `46a1ffa1c3^` (before the #2215 repair) | 322 | 308 | 1 | 13 |
| `e816633736` (origin/main, today) | 331 | 314 | 0 | 17 |

At generation time 295 of 304 neighbours already used the correct shape, and both new files still came out legacy. "Copied the wrong neighbour" is therefore false; what holds is "copied the one YAML within reach" (path two) plus the prompt naming `id_status` (path one).

**The correct skeleton has always existed; nothing points at it:**

- `00-governance/architecture-document-metadata.schema.yaml:27` declares `schema_version: "3"`; `:31` `domain`, `:47` `role`, `:60` `lifecycle` and `authority` are required; `:10` carries the comment "To fill in a document, copy `00-governance/templates/document-metadata-template.md`".
- `00-governance/templates/document-metadata-template.md:2` is the copyable four-dimension block; `:36` is the block repeated in the body.
- `14-ai-development/prompt-and-evidence-template.md:1-20` itself carries correct four-dimension metadata.
- `00-governance/architecture-document-management-policy.md:66` onwards: scope is every Markdown file under `NORMATIVE_ROOTS` from `scripts/check_bilingual_docs.py`, and `14-ai-development/**` is inside it — a new work item's `session-evidence.md` is governed by construction, nobody has to register it.
- Yet `14-ai-development/ai-development-standard.md`, `README.md` and `iteration-lifecycle.md` mention `document_metadata` **zero** times.

## 2. Are 927 and 833 the same shape

Placing the raw bytes of `d2776681fd:…/AID-2026-927/session-evidence.md` (17,653 B) and `d57c03cc9d:…/AID-2026-833/session-evidence.md` (9,640 B) into an isolated fixture and running GOV-DOC-002 yields exactly 15 errors per file:

| Field | 927 | 833 | Same shape |
|---|---|---|---|
| `document_metadata.document_id` | DM-02 unknown key | DM-02 unknown key | yes |
| `document_metadata.title` | DM-02 unknown key | DM-02 unknown key | yes |
| `document_metadata.document_type` | DM-02 unknown key | DM-02 unknown key | yes |
| `document_metadata.status` | DM-02 unknown key | DM-02 unknown key | yes |
| `document_metadata.id_status` | DM-02 unknown key | DM-02 unknown key | yes |
| `document_metadata.date` | DM-02 unknown key | DM-02 unknown key | yes |
| `document_metadata.repository` | DM-02 unknown key | DM-02 unknown key | yes |
| `document_metadata.base_branch` | DM-02 unknown key | DM-02 unknown key | yes |
| `document_metadata.base_commit_sha` | DM-02 unknown key | DM-02 unknown key | yes |
| `document_metadata.related_prompt` | DM-02 unknown key | DM-02 unknown key | yes |
| `document_metadata.related_manifest` | DM-02 unknown key | DM-02 unknown key | yes |
| `domain` | DM-01 missing required field | DM-01 missing required field | yes |
| `role` | DM-01 missing required field | DM-01 missing required field | yes |
| `lifecycle` | DM-01 missing required field | DM-01 missing required field | yes |
| `authority` | DM-01 missing required field | DM-01 missing required field | yes |

- Illegal-key sets: 927 = 11, 833 = 11, intersection 11, union 11.
- Missing-required sets: 927 = 4, 833 = 4, intersection 4, union 4.
- Total intersection 15 / union 15, Jaccard = 15/15 = **1.0**.

This is not two independent omissions; it is a deterministic repeat of one missing generation contract. The gate side maps to two places: `scripts/check_document_management.py:558-562` (DM-02 unknown key) and `:938` (DM-01 missing required field).

## 3. Why generation did not stop it

1. **The schema exists but never enters the dispatch input.** `00-governance/architecture-document-metadata.schema.yaml:27-60` defines v3 and the four required dimensions; neither dispatch prompt references it (`document_metadata` appears zero times in `AID-2026-927/prompt-v1.md` and `AID-2026-833/prompt-v1.md`).
2. **The template exists but has no entry point.** `00-governance/templates/document-metadata-template.md:2` and `14-ai-development/prompt-and-evidence-template.md:1-20` are directly copyable; the three files that guide work-item authors mention `document_metadata` zero times. The correct practice exists and nobody is told about it.
3. **No machine constraint at generation time.** With no generator (§1) nothing validates at write time, and the only adjacent YAML is `manifest.yaml`, which therefore becomes the de facto template.
4. **After the file lands, the similarly named gate cannot see it.** The job at `.github/workflows/session-evidence.yml:110` is called `Session Evidence`, but `scripts/governance/session_evidence/validate.py:1-11` states it only proves structure, that references resolve, and that bytes are unchanged; the string `document_metadata` appears zero times in that file. The gate whose name matches the artifact is structurally blind to this class.
5. **The gate that can catch it reports red without blocking.** `scripts/ci/config/main-required-contexts.json:10-14` lists three required contexts: `BMCP conformance suite (hard gate)`, `GOV-DOC-001 structural checks`, `rust-workspace-test`. The `source` note at `:8` still records the confusion: "The 2026-12-01 AID-2026-600 record named GOV-DOC-002 metadata checks for the third context; the platform requires GOV-DOC-001 structural checks."
6. **"Red still merges" is measured, not inferred.** `MERGE_GATE_BYPASS_AUDIT.md` (an opencode-supervisor workspace file, not in this repository) at `:21-31` reads `requiredStatusCheckContexts` as the same three, `isAdminEnforced=true`, `requiredApprovingReviewCount=null`; `:83` reports head rollup FAILURE on 30 of 30 recently merged pull requests; `:108` traces all 24 of today's reds back to commits that landed red. The independent in-repo corroboration is `main-required-contexts.json:10-14`.
7. **There is no producer-side fail-closed.** #1953 (1,003 lines) tried to add "quota exhausted ⇒ INCOMPLETE"; it was closed unlanded, and `scripts/governance/session_evidence/validate.py` contains the token `quota` **zero** times. Truncated or missing evidence is therefore indistinguishable from complete evidence on the gate side.

Causal chain: schema exists → dispatch does not reference it → the sub-session copies the adjacent manifest → no validation at generation → GOV-DOC-002 reports red → not required → merges red → the next work item repeats.

**Independent secondary red channel: encoding.** During the #2212/#2215 repairs, versions written directly by PowerShell were judged `DM-01 not valid UTF-8: …/session-evidence.md`. That is a different fault from schema misuse:

| Fault | Trigger | Error class | Fixed by a schema fix |
|---|---|---|---|
| Metadata misuse | manifest fields written into `document_metadata` | DM-01 + DM-02 | — |
| Encoding damage | writing files on Windows without an explicit UTF-8 encoding | DM-01 | no |

## 4. Minimal fix, three options (no decision taken)

### A. Put the authoritative skeleton in front

- **What changes**: add a work-item `session-evidence` skeleton (metadata block plus required section headings) taken from `00-governance/templates/document-metadata-template.md:36`, at `14-ai-development/templates/work-item-session-evidence.template.md`; add one line to `14-ai-development/ai-development-standard.md` and to the dispatch-prompt skeleton saying "copy this template; never map `manifest.yaml` fields into `document_metadata`".
- **Who references it**: the dispatch prompt every work item already carries (`prompt-v1.md`), and the standard.
- **What it misses**: relies on compliance, silent when ignored, does not cover encoding, does not change the required list.
- **Trade-off**: smallest change, hits the source, same origin as schema v3; no machine force.

### B. A local read-only "validate on generation" script

- **What changes**: add `scripts/ci/check_work_item_evidence_metadata.py` that imports the parser from `check_document_management.py` (import, not copy), runs DM-01/DM-02/DM-15 plus a UTF-8 decode on one work-item directory, prints field-level errors and exits non-zero. Read-only.
- **Who runs it**: the dispatch flow before hand-off; optionally a pre-commit hook.
- **What it misses**: does not repair content; without wiring it is equivalent to nothing; does not touch branch protection.
- **Trade-off**: shortest feedback loop (seconds, reproducible, testable); depends on being called.

### C. Land the #1953 quota check

- **What changes**: implement "evidence acquisition quota exhausted ⇒ INCOMPLETE" in `scripts/governance/session_evidence/validate.py`, with boundary tests.
- **Who runs it**: the Session Evidence gate maintainer; CI executes it.
- **What it misses**: corrects no front matter (none of the 15 errors above), covers no encoding fault.
- **Trade-off**: covers "evidence incomplete", orthogonal to A and B, replaces neither.

The three scopes differ: A constrains generation input, B constrains generation output, C constrains evidence completeness. **This document does not choose.**

## 5. Measurement

**Metric: First-Pass Acceptance Rate (FPAR) for new work items.**

- Numerator: new work items whose `session-evidence.md` first GOV-DOC-002 check reports **no DM-01/DM-02 error**, within the window.
- Denominator: new work items with at least one GOV-DOC-002 check record within the window; one AID counts once.
- Attribution: by first-check time, not by post-repair merge time.
- Exclusions: body-only edits of existing work items, re-runs, bulk historical re-checks.
- Missing data: no confirmable first check ⇒ `N/A`, never 100%.

Collection (Check Run fields need calibration against the real API):

```powershell
gh pr list --repo oahcom/AiMemoryBrainArchitecture --state merged --limit 100 `
  --json number,mergedAt,headRefOid | ConvertFrom-Json
gh api repos/oahcom/AiMemoryBrainArchitecture/commits/<HEAD_SHA>/check-runs
```

Supporting metrics: first-failure rate, mean first-pass error count, schema error rate, encoding error rate, post-repair pass rate (never a substitute for FPAR).

Expectations (all pending calibration): FPAR gain after A `[pending measurement]`; legacy-key error reduction `[pending measurement]`; template reference coverage `[pending measurement]`; sampling window of ten consecutive new work items `[pending measurement]`.

## Appendix: reproduction commands (Windows PowerShell; WSL is not used)

```powershell
$Repo = "D:\code\AiMemoryBrainArchitecture"
$Fixture = Join-Path $env:TEMP "se-root-cause-fixture"
$env:REPO_ROOT = $Repo; $env:FIXTURE_ROOT = $Fixture

@'
import os, pathlib, subprocess
repo = pathlib.Path(os.environ["REPO_ROOT"]); fx = pathlib.Path(os.environ["FIXTURE_ROOT"])
items = [("d2776681fd", "14-ai-development/work-items/AID-2026-927/session-evidence.md"),
         ("d57c03cc9d", "14-ai-development/work-items/AID-2026-833/session-evidence.md")]
for commit, rel in items:
    data = subprocess.check_output(["git", "-C", str(repo), "cat-file", "blob", f"{commit}:{rel}"])
    target = fx / rel; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(data)
    print(rel, len(data), "bytes")
'@ | python -X utf8 -

New-Item -ItemType Directory -Force "$Fixture\00-governance" | Out-Null
Copy-Item "$Repo\00-governance\*.yaml" "$Fixture\00-governance\" -Force
python -X utf8 "$Repo\scripts\check_document_management.py" --root $Fixture
```

Criteria: 927 = 17,653 B / 15 errors; 833 = 9,640 B / 15 errors; DM-02 = 11 and DM-01 = 4 per file; field intersection 15, union 15, Jaccard = 1.0. When `--root` points at the fixture, `00-governance/*.yaml` must be copied too, otherwise the gate exits while loading the schema (that is not part of this conclusion).

**Root-cause verdict**: the missing generation constraint is the direct cause of the repeated red; GOV-DOC-002 not being a required context is the configuration cause that lets it keep landing. Either one alone keeps the sawtooth alive.
