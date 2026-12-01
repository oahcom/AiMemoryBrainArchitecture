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
        - "14-ai-development/work-items/AID-2026-551/prompt-v1.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Prompt archive is designated to contain the original operator request verbatim; SHA-256, byte count, and Git blob provenance require operator calculation and verification."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-551"
      - "prompt-archive"
      - "red-required-merges"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Task: fix the permanent FAILURE of the "Audit red required merges" check on main

You are the author of the fix. I am a mechanical executor: I will apply exactly what you write, run the checks, push, open the PR, and report results. Do not ask me questions — decide, and state your decision.

Repository: `oahcom/AiMemoryBrainArchitecture` (public), main tip at the time of writing: `ff14b1b39a7d55715ac5cf2070d9ca7728dc2c76`. The failing run I audited was on `7dd452452b360867f87c2373c2c058f1009c2003`.

---

## 1. The failure (verbatim)

Workflow `.github/workflows/red-required-merges.yml`, job name `Audit red required merges`, workflow run `46572366695`, job `142386358431`, conclusion FAILURE.

Step `Audit required-check state at merge time` runs:

```bash
python3 scripts/ci/check_red_required_merges.py \
  --repo "${GITHUB_REPOSITORY}" \
  --since "2026-11-29T10:57:57Z" \
  --limit 200 \
  --baseline scripts/ci/baselines/red-required-merges.txt \
  --format text > red-required-merges.txt
audit_status=$?
```

Tail of the log:

```
RED_REQUIRED_MERGES_SUMMARY total=238 red=3 missing=235 baselined=0 new=3 supersessions=24 filtered_out_of_window=88
##[error]Process completed with exit code 1.
```

The three non-MISSING findings, verbatim:

```
RED_REQUIRED_MERGE 6433301a688c3e28a973669d183f9ea929360190 Merge group coverage failure 2026-11-30T16:34:28Z 2026-11-30T16:36:30Z
RED_REQUIRED_MERGE 7dcffbadc41a3f7b8a2224d3ebb02fd4b122b096 Merge group coverage failure 2026-11-30T16:30:16Z 2026-11-30T16:31:22Z
RED_REQUIRED_MERGE defb3278fb1081a072665f0bf245f67e89636069 Merge group coverage failure 2026-11-30T17:30:34Z 2026-11-30T17:35:00Z
```

Mapped to pull requests (via `associatedPullRequests`): `6433301a` = PR #1802 head `6f0fadf310a683369400c501fc8acc302ac39c7f`; `7dcffbad` = PR #1824 head `30dc977fadb50b5bebe24f9ad27c57b989eb28cb`; `defb3278` = PR #1827 head `52537ad29a1b2c9149ea782175c3bd6d71471a6d`.

## 2. Why those three check runs are red — the gate itself could not reach a verdict

The job logs behind those three `Merge group coverage` check runs (jobs `142004355398`, `142001551717`, `142040537028`) all end with the same shape:

```
NOTICE rate limit encountered; retry 1/3 in 5s
NOTICE rate limit encountered; retry 2/3 in 15s
NOTICE rate limit encountered; retry 3/3 in 45s
INCOMPLETE GitHub protection API returned HTTP 403: {
	"message": "API rate limit exceeded for user ID 81014746. ..."
MERGE GROUP COVERAGE: INCOMPLETE
##[error]Process completed with exit code 2.
```

So these are **fail-closed INCOMPLETE results (exit 2) caused by REST rate-limit exhaustion on the shared `PROTECTION_FINGERPRINT_TOKEN`**, rendered by GitHub as `failure`, and then permanently ratcheted by the audit as if the merge had landed with a genuinely red required check. All three completed 1.4–2.4 minutes before the merge; no later success exists on those heads before merge time.

## 3. `.github/workflows/merge-group-coverage.yml` (current, on main) — the source of those runs

```yaml
name: Merge group coverage

on:
  pull_request:
    types: [opened, synchronize, reopened, ready_for_review]
  merge_group:
    types: [checks_requested]

permissions:
  contents: read

jobs:
  merge-group-coverage:
    name: Merge group coverage
    runs-on: ubuntu-latest
    steps:
      - name: Check out repository
        uses: actions/checkout@v4
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.x"
      - name: Install pinned YAML parser
        run: python -m pip install --disable-pip-version-check PyYAML==6.0.2
      - name: Run unit tests
        run: python -m unittest discover -s scripts/ci -p 'test_check_merge_group_coverage.py' -v
      - name: Run live merge group coverage check
        env:
          GITHUB_TOKEN: ${{ secrets.PROTECTION_FINGERPRINT_TOKEN }}
        shell: bash
        run: |
          set +e
          log_file="$(mktemp)"
          trap 'rm -f "$log_file"' EXIT
          python scripts/ci/check_merge_group_coverage.py \
            --repo "${GITHUB_REPOSITORY}" \
            --branch main 2>&1 | tee "$log_file"
          status=${PIPESTATUS[0]}
          grep '^MERGE GROUP COVERAGE:' "$log_file" >> "$GITHUB_STEP_SUMMARY" || true
          exit "$status"
```

The checker `scripts/ci/check_merge_group_coverage.py` reads branch protection over **REST** (`GET /repos/{o}/{r}/branches/{branch}/protection`) and exits 2 on HTTP 403/401/transport failure after bounded retries. The Check Run's `output.title`/`output.summary`/`output.text` are all `null`, so the audit cannot see the `INCOMPLETE` verdict from the Check Run API.

## 4. Required-context inventory on main — `scripts/ci/config/main-required-contexts.json`

```json
{
  "schema_version": "1",
  "inventories": [
    {
      "effective_from": "2026-11-30T00:00:00Z",
      "effective_until": null,
      "source": "Observed main branch required-context snapshot from GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection; observed at 2026-12-01T05:40:00Z for AID-2026-477",
      "note": "This is an explicitly bounded observational inventory, not an authoritative GitHub branch-protection or ruleset declaration. Do not infer required contexts from Check Runs present on a PR head. This snapshot is strictly compared as a set against the platform-observed required contexts by scripts/ci/check_required_context_drift.py.",
      "contexts": [
        "GOV-DOC-001 structural checks",
        "Branch freshness vs base",
        "audit",
        "GOV-DOC-002 metadata checks",
        "BMCP protocol index (hard gate)",
        "BMCP conformance suite (hard gate)",
        "Schema non-empty audit (hard gate)",
        "Bilingual docs coverage (ratchet)",
        "Rust clippy (hard gate)",
        "Repository hygiene (hard gate)",
        "Rust format (hard gate)",
        "Rust doctests (hard gate)",
        "Session Evidence",
        "Session Evidence self-test (base)",
        "Session Evidence self-test (head)",
        "rust-workspace-test",
        "Session identity ratchet",
        "Work-item claim uniqueness",
        "Session identity preflight",
        "Required context drift",
        "Merge group coverage",
        "Claim authority drift"
      ]
    }
  ]
}
```

## 5. Evidence that the three flagged merges predate the requirement of `Merge group coverage`

Committed evidence of the platform-observed required-context set, taken from `scripts/ci/baselines/protection-fingerprint.json` (`fingerprint.contexts`):

| commit | commit time (UTC) | contexts | has `Merge group coverage` |
| --- | --- | --- | --- |
| `6e8264672` (PR #1795, "synchronize the protection fingerprint baseline to the measured 19 contexts") | 2026-11-30T19:03:29Z | 19 | no |
| `07b7ddba4` (PR #1863, "re-sync the governance declarations") | 2026-11-30T20:52:23Z | 22 | yes (first appearance; `git log -S` confirms) |
| `2b870e0ac` (PR #1895, "align snapshot to 22") | 2026-12-01T02:15:54Z | 22 | yes |
| `ff14b1b39` (current main) | — | 23 | yes |

The three flagged merges happened at 2026-11-30T16:31:22Z, 16:36:30Z and 17:35:00Z — i.e. **before the last measured 19-context state**, ~1.5 hours or more before any commit that declares `Merge group coverage` as required. The `main-required-contexts.json` inventory nevertheless back-dates the 22-context set to `2026-11-30T00:00:00Z`, so the audit evaluated those merges against a context that was not yet required on main.

`Merge group coverage` did exist as a workflow before it was required — that is why red check runs exist on those heads at all.

## 6. The gate's own rules (do not break these)

From `scripts/ci/check_red_required_merges.py`:

- `required_contexts_for_merge()` selects the unique inventory whose `[effective_from, effective_until)` contains `merged_at`; **two matches raise `Incomplete` (`inventories overlap`)**; **zero matches falls back to the union of every inventory's contexts**.
- `MISSING` findings are observable but excluded from the ratchet: `red_baseline` drops `subject[2] == "MISSING"` and `red_observed = _red_findings(observed)` (non-MISSING only). Exit 1 only when `new_failures` is non-empty.
- `load_baseline()` parses `RED_REQUIRED_MERGE <merge_sha> <context...> <conclusion> <completed_at> <merged_at>`.
- Exit codes: 0 clear, 1 new red findings, 2 incomplete/ambiguous evidence.

From `scripts/ci/gate_ratchet.py`: the baseline is base-commit-anchored and **"the candidate baseline may remove entries to pay down existing debt, but may never add entries"** — growing `scripts/ci/baselines/red-required-merges.txt` fails the `audit` required context. Treat baseline growth as unavailable.

From `scripts/ci/check_required_context_drift.py`: the snapshot must contain **exactly one** inventory with `effective_until: null`, and that inventory's contexts are compared as a set against the live platform-observed required contexts (currently 22 required contexts; `ff14b1b39` added a 23rd context, `Merge group payload dependencies`, to the fingerprint).

## 7. Hard constraints on the change

- 22 required status contexts must all be green at the PR head. `strict=true` is on and the token I hold has **no administration write**, so branch protection cannot be changed and the required set cannot be altered.
- The branch must contain the current main tip (behind branches are rejected with `22 of 22 required status checks are expected`).
- No growth of `scripts/ci/baselines/red-required-merges.txt`.
- No weakening of fail-closed behaviour in any checker: exit 2 must remain the answer when evidence is unobtainable.
- The audit's history is immutable: the three findings will be recomputed on every run, so the fix must make the *rule* stop calling them findings, not hide the output.
- Minimal diff. Prefer editing the inventory (data) over the checker (code). Every extra file is extra gate surface.

## 8. Repository workflow requirements the PR must satisfy (for your PR body and manifest)

- AID work item `AID-2026-551` is already claimed by me (`refs/heads/aid-claims/AID-2026-551`, claim commit `742f1daa4abaf4a7117b4521977fe07b9f4dfb87`, expires 2026-12-15). Branch: `fix/audit-red-required-merges-ff14b1b`, base `main`.
- PR body must contain `- Work Item ID: AID-2026-551`, `- AI-assisted work: YES`, a `Related issue(s)` field, a `Session Evidence reference(s)` field whose value is repo-relative paths that exist on the branch, and a three-column issue-mapping table. Historical issues (created before the session-evidence effective instant) must use `LEGACY_UNDECLARED` and `N/A` in that table.
- Work-item directory `14-ai-development/work-items/AID-2026-551/` must contain `manifest.yaml`, `prompt-v1.md`, `evidence.md`, `session-evidence.md`, plus one row in `14-ai-development/work-items/INDEX.md`.
- `prompt-v1.md` is the archive of this very request: I will write your brief verbatim into it, so give me the manifest with placeholders `{{PROMPT_SHA256}}`, `{{PROMPT_BLOB}}`, `{{PROMPT_BYTES}}` and I will substitute the computed values.
- Manifest shape to follow (fields observed to pass the schema, from `AID-2026-498`): `work_item_id`, `title`, `class`, `risk`, `risk_rationale`, `status`, `id_status`, `sponsor`, `accountable_owner`, `acceptance_authority`, `attribution`, `date`, `repository`, `base_branch`, `base_commit_sha`, `tracking_issue`, `document_metadata` (domain/steward/role/lifecycle{approval,evidence_verification,usage_status,modification_status}/authority/bilingual_counterpart/prompt_provenance), `prompt_file`, `prompt_sha256`, `prompt_file_blob_sha`, `prompt_commit_trace_initial_registration`, `scope` (objective/in_scope/out_of_scope/contract), `evidence`, `documentation` (path/kind/relationship/normative_status), `session_evidence`, `review`, `implementation`.
- INDEX.md row format (9 columns, keep the existing escaping style `&#124;` not needed, use `—` as the repo does):

```
| [AID-2026-551](AID-2026-551/manifest.yaml) | <title> | USER-PRINCIPAL-DELEGATED | <CLASS> / <R1|R2> | <STATUS> — <note> | `prompt-v1.md`; SHA-256 `{{PROMPT_SHA256}}`; `{{PROMPT_BYTES}}` bytes; blob pin `{{PROMPT_BLOB}}`; provenance NOT_VERIFIED | <scope> | NOT_ASSIGNED — independent exact-Head review pending | PENDING — no Owner acceptance asserted |
```

- Local checks I will run and require green: `python -m unittest -v scripts/ci/test_check_red_required_merges.py` (75 existing tests), `test_failure_set_diff.py`, `test_bind_gov_doc_001_input.py`, `test_check_required_context_drift.py`, `test_check_required_context_execution.py`, `python scripts/ci/check_repository_hygiene.py --base <merge-base> --head HEAD`, `python scripts/ci/check_manifest_blob_pins.py --commit HEAD`, `python scripts/check_document_management.py --require-changed origin/main`, plus `python scripts/ci/check_red_required_merges.py` replayed offline if a fixture is needed.

## 9. What I need from you, in this order

**A. Root cause.** One paragraph plus the evidence chain, naming the defective artefact(s). If you disagree with my reading in §5 (back-dated inventory), say so and give the correct mechanism instead.

**B. The patch.** Complete `old` → `new` blocks, file by file, ready to apply verbatim. Specifically decide and justify:

1. Whether the fix is the effective-dating split of `scripts/ci/config/main-required-contexts.json` (19-context interval ending at a proven instant, then the 22-context interval), and what exact `effective_until` / `effective_from` boundary to use — the last proven-19 instant `2026-11-30T19:03:29Z` (fail-closed: over-strict in the 1h49m gap, under-strict nowhere) or the first proven-22 instant `2026-11-30T20:52:23Z` (under-strict in that gap). Note that a gap between intervals is not allowed either: a merge in a gap falls back to the *union* of all contexts, which would reintroduce the bug. The two intervals must be contiguous.
2. Whether `check_red_required_merges.py` needs any code change at all. If you think it does, give the exact block, plus the tests. If you think it must not be touched, say so plainly — the inventory-only fix is the cheaper path and I will take it.
3. Whether to *also* harden `check_merge_group_coverage.py` / `.github/workflows/merge-group-coverage.yml` against REST rate-limit INCOMPLETE (e.g. GraphQL `repository.branchProtectionRules`, or emitting a machine-readable verdict into the Check Run so the audit can distinguish INCOMPLETE from red). If yes, exact blocks; if no, say why not, and say what prevents the same class of finding from recurring in the 22-context era.
4. The test additions/updates required so the new invariants are locked in (contiguity of intervals, boundary instant, no regression for merges before/after the boundary). Give complete test code, matching the existing `unittest` style of `scripts/ci/test_check_red_required_merges.py`.

**C. Documentation set.** Full file contents for `14-ai-development/work-items/AID-2026-551/manifest.yaml` (with the three placeholders), `evidence.md`, `session-evidence.md`, and the `INDEX.md` row. Facts you may state as operator-supplied: local test results I will fill in afterwards — leave them as explicit `EXECUTED_BY_OPERATOR` lines with `{{...}}` placeholders if you need the numbers, or write them as `NOT_RUN` and I will not overclaim. Do not assert CI success, review, acceptance, merge, or issue closure.

**D. PR title and PR body.** Ready to paste, satisfying §8, with the issue-mapping table. Use `LEGACY_UNDECLARED` + `N/A` for historical issues; if you consider an issue number unknown, use a single `Related issue(s)` entry that you can actually justify, or `N/A` — your call, but the body must pass `scripts/ci/precheck_pr_body.py`.

Output format: for each file, a heading with the repo-relative path, then one fenced block containing the complete file (or the exact old/new blocks when you are patching). No prose between the blocks beyond a one-line rationale. No questions back to me.
