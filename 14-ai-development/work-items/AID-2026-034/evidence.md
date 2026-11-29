---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-034/manifest.yaml"
        - "#1628"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "本记录中的测试、真实 GitHub API 端到端输出及缺陷修复事实为实施工作树提供的实测值；GitHub Actions CI 未运行，独立评审和 Owner 验收未分配。"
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
    canonical_scope: "本文件记录 AID-2026-034 的问题背景、设计判据、缺陷演进、改动范围及本地验证结果。"
    canonical_scope_id: "ai-development/aid-2026-034-implementation-verification-evidence"
    canonical_scope_keywords:
      - "AID-2026-034"
      - "red-required-merges"
      - "verification"
      - "acceptance"
      - "required-context"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---

# Evidence — AID-2026-034

## 1. Work item

- Work item: `AID-2026-034`
- Title: Detect main-branch merges that landed while a required check was red
- Issue: [#1628](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/1628)
- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base branch: `main`
- Branch: `fix/2026-11-29-aid034-red-required-merges`
- Branch starting commit: `8fdaac507a8133cd08705861ccc011c6b7a208e2`
- Date: **2026-11-29**
- Implementation session: `6b0a8957-c720-83ec-8fe7-d8ec3acf3572`
- Session reference status: `RECORDED`

## 2. Problem background

A merge-time audit is needed to determine whether a pull request landed on `main` while one or more required status contexts were red. The ordinary current status of a branch is not sufficient evidence for that historical question: the audit must inspect the Check Runs associated with the pull request's head commit and compare their completion times with the merge time.

The audit must also distinguish an actual red result from missing evidence. A required context with no completed run on the relevant head is an observable gap, but treating every such gap as a red regression would swamp the signal and distort baseline comparison. Similarly, GitHub's merged-pull-request search supports date-granularity constraints, which are not precise enough to enforce an arbitrary UTC time window without filtering the fetched PR details.

The checker therefore needs stable finding identity, deterministic selection among runs, effective-dated required-context inventories, exact client-side time filtering, bounded handling of transient API failures, and explicit fail-closed behavior when the evidence cannot support a decision.

## 3. Defect history and design evolution

The following defects were identified during implementation and addressed in the final design.

### D1 — `http.client.IncompleteRead` was not caught

An `IncompleteRead` response caused a traceback and exit 1. It is now handled as an incomplete transport result, producing the fail-closed exit 2 behavior.

### D2 — Strict `total_count` equality

A strict equality assertion against GitHub search `total_count` caused persistent exit 2 on an active repository. The pagination logic was corrected so that a changing result set does not make an otherwise complete bounded scan permanently unusable.

### D3 — Same completion time, multiple runs

Two runs for the same context and `completed_at` were incorrectly treated as ambiguous even when their conclusions agreed.

Observed on PR #1619, head `a36ed99939f414cd7e85cdb19799b0f3c2c2c649`:

- Run id `141251583087`, conclusion `success`, completed at `2026-11-29T06:03:28Z`.
- Run id `141248808570`, conclusion `success`, completed at `2026-11-29T06:03:28Z`.

The final rule is deterministic: when the latest completion time is shared and all conclusions agree, select the run with the highest `id`. If conclusions differ at that same completion time, the evidence is ambiguous and the checker returns `INCOMPLETE`.

### D4 — CLI and workflow mismatch

The workflow invoked `--repo`, `--limit`, and `--format`, while the checker did not accept the same interface. The CLI and workflow contract were aligned. The supported options include `--repo`/`--repository`, `--since`, `--until`, `--days`, `--limit`, `--baseline`, `--required-contexts`, `--format text|schema`, `--diff-base`, `--commit`, and `--token-env`.

### D5 — Effective-dated required-context inventory was discarded

The effective-date structure of the required-context inventory had been reduced to a flat `{"contexts": [...]}` representation. The final implementation preserves `inventories[]` and selects the applicable inventory using the merge timestamp. It retains compatibility with the legacy flat `{"contexts": [...]}` format and returns exit 2 when effective intervals overlap.

### D6 — Search window had only day-level precision

The GitHub merged-pull-request search qualifier applies date-level boundaries. Consequently, PRs outside a requested time-of-day window could leak into the candidate set. The final implementation validates each fetched PR detail and applies an exact inclusive UTC filter:

`since <= merged_at <= until`

Out-of-window PRs are excluded from the audit findings and counted in `filtered_out_of_window`.

### D7 — MISSING observations overwhelmed the finding signal

A pre-fix full-window observation produced:

```text
window: --since 2026-11-28T07:00:00Z --limit 400
finding_count = 444
by conclusion = {'MISSING': 432, 'failure': 12}
non-missing 12 条中，2 条是本 work item 的 baseline（#1543 / #1550 的 Repository hygiene failure），
其余 10 条是 2026-11-24/25 的 Session Evidence failure（窗口外泄漏，即 D6 缺陷的证据）。
distinct PRs with MISSING = 110
```

The final policy keeps each `MISSING` observation visible in the output and summary, but excludes it from baseline comparison and from the red-finding exit decision. Only newly observed non-MISSING red findings can cause exit 1.

### D8 — Rate-limit 403 was treated as deterministic failure

HTTP 403 responses whose body contains `rate limit` are now retried with bounded backoff: 5 seconds, 15 seconds, and 45 seconds, for up to three retries. Ordinary 403 responses remain immediate fail-closed errors. Authentication, not-found, and validation errors (401, 404, and 422) also remain immediate failures.

## 4. Final decision rules

The final implementation uses the following rules:

1. **Evidence anchor:** Check Runs are fetched for `pull_request.head.sha`. The merge commit SHA is used as part of finding identity, not as a substitute Check Runs anchor.
2. **Candidate timing:** A completed Check Run is a candidate only when `completed_at <= merged_at`.
3. **Stable identity:** The finding key is `merge_commit_sha + context + conclusion`. Timestamps are evidence fields and are not part of the identity.
4. **Same-time run selection:** For multiple runs at the same latest `completed_at`, identical conclusions are resolved by selecting the highest run `id`; differing conclusions are ambiguous and return `INCOMPLETE` (exit 2).
5. **Effective-dated inventory:** Select the inventory satisfying `effective_from <= merged_at < effective_until`. Legacy flat `{"contexts": [...]}` remains supported. Overlapping effective intervals are rejected as incomplete evidence.
6. **MISSING policy:** A required context without a completed run on the PR head is emitted as `MISSING`. It remains observable and contributes to the summary, but is excluded from baseline comparison and the red-finding exit decision.
7. **Exact window:** GitHub search uses date-level merged qualifiers; fetched PR details are then filtered by the inclusive UTC interval `since <= merged_at <= until`. Excluded PRs contribute to `filtered_out_of_window`.
8. **Retry policy:** Transport failures (`IncompleteRead`, `ConnectionResetError`, `TimeoutError`, `ssl.SSLError`) and HTTP 5xx responses are retried at most three times with 1s/2s backoff. Rate-limit 403 responses are retried up to three times with 5s/15s/45s backoff. Ordinary 403 and 401/404/422 errors fail immediately.
9. **Differential mode:** `--diff-base` fails closed. Live GitHub REST does not provide immutable Check Run snapshots for two commits, so the checker cannot make a defensible base-relative comparison from that evidence.
10. **Exit codes:** 0 means no new red finding; 1 means at least one new red finding; 2 means evidence is unavailable, incomplete, or ambiguous.

## 5. Scope of implementation

Changed files:

- `.github/workflows/red-required-merges.yml` — new audit workflow.
- `scripts/ci/check_red_required_merges.py` — new audit checker.
- `scripts/ci/test_check_red_required_merges.py` — new checker tests.
- `scripts/ci/config/main-required-contexts.json` — new required-context inventory.
- `scripts/ci/baselines/red-required-merges.txt` — new baseline.
- `scripts/ci/gate_ratchet.py` — modified to add the baseline registration.
- `14-ai-development/work-items/INDEX.md` — modified to register AID-2026-034.
- `14-ai-development/work-items/AID-2026-034/manifest.yaml` — new work-item manifest.
- `14-ai-development/work-items/AID-2026-034/evidence.md` — this evidence record.
- `14-ai-development/work-items/AID-2026-034/session-evidence.md` — implementation session evidence.
- `14-ai-development/work-items/AID-2026-034/prompt-v1.md` — readable prompt archive.
- `14-ai-development/work-items/AID-2026-034/prompt-v1-executed.md` — executed prompt snapshot.

## 6. Local verification results

All results below are the supplied measurements from the implementation worktree.

### 6.1 Test and syntax checks

```text
=== pytest (scripts/ci) ===
65 passed in 0.16s

=== ast.parse(check_red_required_merges.py) ===
OK
```

### 6.2 Real GitHub API end-to-end run

Command:

```text
python scripts/ci/check_red_required_merges.py --since 2026-11-28T07:00:00Z --until 2026-11-28T08:00:00Z --limit 200 --format schema
```

Observed output:

```json
{"baselined_count": 2, "checker": "red-required-merges", "filtered_out_of_window": 194, "finding_count": 2, "findings": [{"completed_at": "2026-11-28T06:27:59Z", "conclusion": "failure", "context": "Repository hygiene (hard gate)", "head_sha": "6a7b72cd0e18fbba639d7da74ff7bf84c48baddd", "merge_sha": "0194920a0b5e9c297d5baf92b236741386260404", "merged_at": "2026-11-28T07:28:16Z", "type": "RED_REQUIRED_MERGE"}, {"completed_at": "2026-11-28T06:23:05Z", "conclusion": "failure", "context": "Repository hygiene (hard gate)", "head_sha": "a1f43fb71db07a99f94de639ee909b8a1310e991", "merge_sha": "87e83795dbef99dff98a0d48d6fed28e3a768578", "merged_at": "2026-11-28T07:28:11Z", "type": "RED_REQUIRED_MERGE"}], "limit": 200, "missing_count": 0, "new_finding_count": 0, "new_findings": [], "red_count": 2, "repository": "oahcom/AiMemoryBrainArchitecture", "schema_version": 1, "since": "2026-11-28T07:00:00Z", "until": "2026-11-28T08:00:00Z"}
EXIT=0
ELAPSED 348.8s
```

The observed schema result reports:

- `finding_count`: 2
- `red_count`: 2
- `missing_count`: 0
- `baselined_count`: 2
- `new_finding_count`: 0
- `filtered_out_of_window`: 194
- Exit: 0
- Elapsed: 348.8 seconds

This is a real GitHub API end-to-end measurement for the stated window and limit. It is not a GitHub Actions CI result.

## 7. Verification status and governance boundary

**Local implementation verification: PASS.**

The supplied local evidence establishes that the scripts/ci test suite passed, the checker parsed successfully, and the real GitHub API end-to-end invocation returned exit 0 with the recorded schema result.

The following statuses are explicitly not claimed:

- **GitHub Actions CI: NOT RUN.**
- **Independent review: NOT_ASSIGNED.**
- **Owner acceptance: NOT_ASSIGNED.**

These local results do not establish GitHub Actions CI success, independent approval, Owner acceptance, or merge completion.
