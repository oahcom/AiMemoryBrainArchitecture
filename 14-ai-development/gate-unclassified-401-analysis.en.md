---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: review-report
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
      last_verification_note: "All numbers were reproduced read-only on this machine by running scripts/check_document_management.py and collect_governed(); no independent reviewer has re-run them."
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
# GOV-DOC-002 Unclassified-Document Gap: Evidence and Recovery Paths (401/407)

- **Document ID:** DOC-GOV-UNCLASS-401-ANALYSIS
- **Version:** 1.0
- **Status:** DRAFT / NON-NORMATIVE (analysis material; it makes no policy decision and authorises no gate change)
- **Evidence baseline:** `0895681296` (401 documents), `7ecd1d5955` (407) and `97f68978` (407)
- **Evidence date:** 2026-12-02
- **Read-only statement:** Evidence gathering only. Apart from these two files, nothing in the repository was modified.

## 1. Executive summary

1. Exit 2 from `check_document_management.py` is not a rule violation but a **whole-tree completeness gap**: 1387 classified documents have zero violations, and 407 governed documents carry no `document_metadata` block. The run is therefore INCOMPLETE (2), not FAIL (1).
2. The difference between 401 and 407 comes from the 7 commits in `0895681296..7ecd1d5955`: six new Markdown files added by AID-2026-943/944/945 (two each: `prompt-v1.md`, `session-evidence.md`), none of them carrying metadata. "401" is therefore not a stable constant; every merge of an unclassified document raises it. Conversely, six governed documents merged between `7ecd1d5955` and `97f68978`, all carrying metadata, so `unclassified` stayed at 407: **only merges without metadata push this number up**.
3. The commit that escalated `unclassified` from "printed only, still exit 0" to INCOMPLETE/exit 2 is `19b82f74c2` (2026-11-21, GOV-DOC-002 v1.4). No substantive change to the classification rule followed it.
4. The 407 are not "a pile of architecture documents missing metadata". They are four materially different populations: 89 bilingual mirrors, 223 historical evidence/research/gap records, 16 prompts, and 24 under `docs/` already declared as backlog by the scope registry; only the remaining 55 are current architecture documents that genuinely need metadata.
5. The decisive mechanical constraint: **backlog still counts as unclassified** (`docs/` is declared backlog, and its 24 files are still counted). Changing a directory to backlog therefore cannot lower the number; only supplying metadata, or declaring `excluded: not-documentation` (a claim that the files are not documents), can. And DM-14 forces `docs/en` and `docs/zh-CN` to stay governed, so mirrors cannot be excluded.
6. Section 6 compares the three paths. This document does not decide; it gives ranges, preconditions and risks.

## 2. Decision logic (file:line)

Line numbers refer to `scripts/check_document_management.py` at `7ecd1d5955`.

### 2.1 What `classified` means

- `check_document()` is at `scripts/check_document_management.py:980`.
- Classification has exactly one test: whether `read_metadata(text)` can parse the `document_metadata:` mapping block out of the YAML front matter. On success it returns `(errors, meta)` with `meta is not None`, and the file counts as `classified`.
- A missing block returns `([], None)` at `scripts/check_document_management.py:992-995`, whose comment reads "Not yet classified".
- A present but unparseable block returns `[DM-01 frontmatter unparseable: ...], None`: the file enters `unclassified` **and** produces a real error.

So `classified` = **a parseable `document_metadata` block exists**. It says nothing about content quality, approval state, or whether `steward` is filled in.

### 2.2 What `governed` means

`collect_governed()` is at `scripts/check_document_management.py:2056`. The governed set is the union of three parts:

1. `NORMATIVE_ROOTS` (`:50`): the 13 top-level directories imported from `check_bilingual_docs.NORMATIVE_ROOTS` (`00-governance` … `14-ai-development`), plus the two mirror roots `docs/en` and `docs/zh-CN`. It is imported rather than copied so the two gates cannot disagree about which directories are governed.
2. `GOVERNED_FILES` (`:60`): per-file exceptions, currently only `docs/governance/documentation-gaps.md`.
3. `backlog:` roots: directories declared as backlog in `00-governance/document-scope-registry.yaml` (currently only `docs`, declaring 27 documents).

Directories under `excluded:` are not scanned. The only legal exclusion kind is `not-documentation` (`EXCLUSION_KINDS`, `:71`); `not-yet-migrated` is explicitly refused, for the reason given at `:61-70`: making "not yet migrated" an exclusion would make "we have not classified these" indistinguishable from "these are not architecture".

### 2.3 Where `unclassified` is collected and emitted

- Collection: `:2641-2666`. `meta is None` appends to `unclassified`; a DM-01 error is added only when `rel in required` (the incremental set) or `--strict` is used.
- Emission: `:2831-2836`

  ```
  if unclassified and not incremental:
      print(f"INCOMPLETE: no rule violations in {len(docs)} classified documents, "
            f"but {len(unclassified)} governed documents are still unclassified")
      return 2
  ```

- Incremental mode (`--require-changed origin/main`) does not reach this branch; it inspects only the change set. That is why every PR's incremental gate can be green while the whole-tree run is red.
- The accounting identity at `:2780` is `classified + unclassified == governed`, so a silently dropped file cannot shorten the list.

### 2.4 Two commonly misread points

- **Backlog is not an exemption.** Backlog directories are scanned and counted; files without metadata still land in `unclassified`. Evidence: `docs/` is backlog and its 24 files are still among the 407.
- **Mirrors cannot be excluded.** DM-14 at `:2326` hard-requires `docs/en` and `docs/zh-CN` to remain governed. A mirror leaves the count only by gaining metadata or by being deleted.

## 3. Where 401 → 407 comes from

| Baseline | governed | classified | unclassified |
|---|---:|---:|---:|
| `0895681296` | 1788 | 1387 | **401** |
| `7ecd1d5955` | 1794 | 1387 | **407** |
| `97f68978` (origin/main advanced here during evidence gathering) | 1800 | 1393 | **407** |

`git diff --name-status 0895681296..origin/main` shows exactly six added `.md` files:

```
A 14-ai-development/work-items/AID-2026-943/prompt-v1.md
A 14-ai-development/work-items/AID-2026-943/session-evidence.md
A 14-ai-development/work-items/AID-2026-944/prompt-v1.md
A 14-ai-development/work-items/AID-2026-944/session-evidence.md
A 14-ai-development/work-items/AID-2026-945/prompt-v1.md
A 14-ai-development/work-items/AID-2026-945/session-evidence.md
```

Conclusion: the +6 is ordinary work-item evidence growth, not a rule change. A further six governed documents merged between `7ecd1d5955` and `97f68978` (entry-document completion, all carrying metadata), so governed and classified both rose by 6 while unclassified stayed at 407 — the count is insensitive to merges that carry metadata and sensitive only to those that do not. **Its default direction is upward** unless an entry-point gate (for example, "a newly added governed Markdown file must carry metadata") narrows it.

## 4. Rule evolution: who escalated warning to INCOMPLETE

The five most recent entries of `git log -20 origin/main -- scripts/check_document_management.py`:

| commit | date | author | subject | relation to the classification rule |
|---|---|---|---|---|
| `f299f8221c` | 2026-12-01 | oahcom | fix(ci): preserve GOV-DOC-002 diagnostics on malformed metadata (#1927) | Advisory prose-only-status census only (swallows `ParseError` so the census cannot crash); does not change classification |
| `0b915a05c4` | 2026-11-29 | oahcom | make DM-15b compare the steward census on every run (#1602) | The direct cause of the `DM-15 steward adoption baseline: 355 ...` line |
| `16771216e8` | 2026-11-28 | Review Probe | merge | — |
| `9f5d4c3ec9` | 2026-11-27 | oahcom | extend DM-12 for extra mirrors and source-less groups | Mirror declaration rules, not classification |
| `02577a5326` | 2026-11-27 | oahcom | merge | — |

The escalation itself:

- **`19b82f74c2`**, 2026-11-21 12:28 +0800, subject `docs(governance): GOV-DOC-002 v1.4 - fourth review counterexamples`, Git author field `unknown <1491856051>` (an unattributed local identity).
- Before it (`19b82f74c2^`), that point printed `adoption backlog: <preview>` and then `PASS` / `return 0` when no error existed.
- After it, the run prints `INCOMPLETE: no rule violations in N classified documents, but M governed documents are still unclassified` and returns 2. That behaviour survives to today.
- The mechanical part of the classification rule (`NORMATIVE_ROOTS`, `collect_governed`, `backlog_counts`, `EXCLUSION_KINDS`) was last materially changed on the same day, 2026-11-21 (the v1.3 / v1.8 / v1.10 / v1.12 / v1.13 self-review counterexample series). After that only diagnostics changed.

**Identity boundary:** the commit hash, date, subject and Git author field are established facts. What cannot be established is which real governance owner `unknown <1491856051>` maps to, or whether that escalation carried formal policy authorisation — the latter needs independent evidence. An unattributed Git author must not be written up as "this rule has no owner".

## 5. Composition of the 407

### 5.1 Clustering by directory (per-file counts, top 8)

| # | Directory | Files |
|---:|---|---:|
| 1 | `14-ai-development/work-items` | 155 |
| 2 | `docs/en` | 45 |
| 3 | `docs/zh-CN` | 44 |
| 4 | `13-engineering-decisions/technology-research` | 33 |
| 5 | `13-engineering-decisions/domain-model-research` | 24 |
| 6 | `14-ai-development` (root) | 20 |
| 7 | `14-ai-development/prompts` | 16 |
| 8 | `docs/architecture-convergence` | 12 |

Remainder: `14-ai-development/governance-register` 11, `06-memory-context` 9, `docs/research` 7, `14-ai-development/adr` 6, `00-governance/templates` 4, `14-ai-development/research` 4, `08-bmcp-protocol` 3, `docs` root 2, `00-governance` root 2, `docs/governance` 2, `04-memory-compiler` 2, `02-domain-model` 2, `00-governance/reports` 2, `docs/glossary` 1, `00-governance/drafts` 1.

### 5.2 Breakdown by nature

| Nature | Files | Notes |
|---|---:|---|
| Bilingual mirrors | 89 | `docs/en` 45 + `docs/zh-CN` 44. Pair-by-pair: 44 pairs are missing on both sides, plus one orphan `docs/en/14-ai-development/AI-EXEC-001.md` with no zh side. **Not one case is "Chinese side classified, mirror side missed"** — whole pairs were never registered. |
| Historical / archival | 223 | work-items 155 (old evidence bundles: `prompt-vN`, `r3-evidence/execution-record-001..018`, errata) + 57 in the two research directories under `13-engineering-decisions` (TECH-REALITY-001-A/C, DOMAIN-REALITY-001-B working papers) + 11 in governance-register (GAP-EXEC / GOV-NC registers). |
| Declared backlog | 24 | The unclassified part of the 27 `docs/` files the registry already declares as backlog (architecture-convergence 12, research/product-first 7, `docs` root 2, governance 2, glossary 1). Not a defect by policy, but still counted. |
| Prompts | 16 | `14-ai-development/prompts` (`owners/A..I/owner-session-vN`, `global/*`). |
| Current architecture documents | 55 | `14-ai-development` root 20, `06-memory-context` 9, `00-governance` 9 (incl. 4 templates, 2 reports, 1 draft), `adr` 6, `research/phase-0` 4, `08-bmcp-protocol` 3, `02-domain-model` 2, `04-memory-compiler` 2. |

Total 407.

### 5.3 How much of it "should not be governed"

- **89 mirrors.** Not redundant copies, but their governance status is imposed by DM-14 and cannot be removed by exclusion. They leave the count only by gaining metadata, or by moving the sources out of `docs/en` and `docs/zh-CN` together — which means changing DM-14, a policy change.
- **223 historical / archival.** This is the population that most resembles "should not be governed under the current standard". But "not a current norm" does not mean "not a governance asset": they are still traceable evidence. Declaring them `not-documentation` would be dishonest — they are documents, just archival. The scope registry has no `archive:` state and refuses `not-yet-migrated`, so this population has **no existing legal exit**.
- **16 prompts.** The top-level `prompts/` is registered as `excluded: not-documentation` (reason: prompt text consumed by tools at runtime), while `14-ai-development/prompts` sits inside a governed root, so the same kind of artefact is split across two rules. That is a **consistency-review need**, but a similar directory name does not prove a similar nature: `14-ai-development/prompts/owners/*` may carry Prompt ID and execution-record duties. Until the duties are adjudicated, directory name and extension alone cannot establish the same exclusion eligibility.
- **Generated artefacts.** Reading the first six lines of every file found one mention of "generated" in the unclassified set (`TECH-REALITY-001-C/inference-boundary-and-trust-model.md`, in prose, not a marker). The real generated artefacts in the repository are `14-ai-development/work-items/INDEX.md` (produced by `scripts/render_work_item_index.py`, already classified) and `14-ai-development/reports/steward-adoption-baseline.json` (not Markdown, outside this gate).
  **Claim boundary:** on the current per-file sample and the known list of generated artefacts, no generated artefact has been found to be a substantive source of the unclassified count. That is an exclusionary judgement within the available evidence; it is not a complete proof over all generation sources and should not be used to widen this review.

## 6. Three paths back to exit 0

All three are measured "to whole-tree exit 0", excluding owner adjudication and PR review latency; every figure is `[to be calibrated by measurement]`.

### 6.1 Path A: register all 407

Add a four-dimension `document_metadata` block to every file. Writing the block is easy (copy `00-governance/templates/document-metadata-template.md`); the difficulty is elsewhere:

1. Every file needs a truthful `domain` / `role` / `lifecycle` / `authority`, and none may be inflated just to lower the count.
2. The 89 mirrors must agree with their sources on `domain`, `role` and `normative_status`, keep the 44 pair relations, and explain the single orphan's provenance.
3. The 223 historical records must uniformly land on `Draft` + `Unverified` + `Non-Canonical` + `archival.*`, with a verifiable steward and no invented approval, acceptance or owner-responsibility evidence.

Effort: **23–40 hours** (55 documents 3–5h, 89 mirrors 4–7h, 223 historical 11–19h, 24 backlog 1–2h, 16 prompts 1–2h, batch integration and fixes 3–5h). A pure per-file registration floor of 20–34 hours can also be quoted. `[to be calibrated by measurement]`

- Pros: no gate semantics change, no policy adjudication, no "rule exception" invented; the baseline becomes real once and only the entry point needs guarding afterwards.
- Cons: largest effort, and the highest risk of historical semantic pollution (metadata completeness ≠ steward adoption; the 355 missing-steward baseline is a separate problem — 351 at `97f68978` — that exit 0 will not remove).

### 6.2 Path B: downgrade to a warning

Turn the INCOMPLETE at `:2831` back into a notice, or add an `--allow-unclassified` switch. The change is small: roughly 10–30 lines plus tests, **1–3 hours of engineering**, but it also requires checking whether CI consumers depend on exit 2, revising the policy text, and still reporting DM-01 errors produced by `ParseError` separately. `[to be calibrated by measurement]`

- Pros: fastest route to exit 0, lowest engineering cost.
- Cons: it is effectively a reversal of the governance hardening in `19b82f74c2`, re-hiding the "adoption gaps must stay visible" requirement of policy §8. The number stays, metadata integrity stays, and future growth becomes easier to ignore. Reasonable as a counterfactual in gate-policy discussion, not as a recovery plan.

### 6.3 Path C: register the mandatory subset + explicit exemptions

Register only what must be registered and exclude the rest. This path must explicitly cover the 89 mirrors, otherwise **it cannot reach exit 0 even if everything else is finished** (407 − 79 − 223 − 16 = 89, exactly the mirrors).

Corrected breakdown:

| Item | Files | Treatment | Effort |
|---|---:|---|---:|
| C0 | 89 | Mirrors get metadata, preserving 44 pairs and verifying the orphan's provenance | 4–7h |
| C1 | 79 | 55 current documents + 24 declared-backlog files | 4–7h |
| C2 | 223 | Historical archive: needs a policy-recognised `archive:` state (registry schema + DM-14 adaptation), or relocation out of governed directories | 6–12h |
| C3 | 16 | Prompt-rule adjudication and consistency handling | 0.5–2h |
| — | — | Integration tests, migration verification | 2–4h |

Total **16.5–32 hours**, excluding policy review round-trips. `[to be calibrated by measurement]`

Policy preconditions (C2 cannot land without all of them): whether an independent archival category exists; whether archive stays inside governed scope; whether archive needs minimal metadata and a steward; whether archive may omit lifecycle/authority; whether bilingual archives remain bound by DM-14; whether prompts get their own policy.

- Pros: strongest policy meaning — it separates "current norm / historical record / research material / tool-consumed prompt / mirror" instead of treating everything alike.
- Cons: requires changing the scope registry and DM-14, i.e. a policy change; "move out of governed directories" also requires verifying links, evidence references, the work-items index and mirror relations, so it cannot be estimated as file-operation time. Do **not** design archive as an implicit exclusion.

### 6.4 One line each

- A: no rule change, most honest, largest effort, with historical semantic pollution to guard against.
- B: one switch buys exit 0, and covers the visible debt back up.
- C: right direction, but policy must change before the number can, and the 89 mirrors must be inside it.

## 7. Relation to #2218 / #2224 / #2225 / #2226

`origin/main` advanced from `7ecd1d5955` to `97f68978` during evidence gathering. Checking the squash-merge records, all four PRs **had already landed on main** before evidence was finished:

| PR | Merge commit | Changes | Relation to this lane |
|---|---|---|---|
| #2218 | `6665159451` | Three `07-agent-integration` documents, `14-ai-development/reports/steward-adoption-baseline.json`, AID-2026-827 (manifest/prompt/evidence), `work-items/INDEX.md` | Same file as the DM-15 steward baseline (census 355 → 351); the three AID-2026-827 files carried metadata and did not raise `unclassified` |
| #2224 | `56803a11f6` | `08-bmcp-protocol/protocol-index.md` + `.zh-CN` + the `docs/en` and `docs/zh-CN` mirrors (4 files) | Changes classified documents and their mirrors; does not touch the decision logic |
| #2225 | `0895681296` | `.github/workflows/bilingual-docs.yml`, `gates.yml`, `rust-phase1.yml` | No overlap. **Note: the "main = 0895681296" quoted in this lane's task brief is exactly the #2225 merge commit** |
| #2226 | `522405fa31` | `.github/workflows/arch-gates.yml`, `scripts/ci/*` (crate layering, API snapshot) | No overlap |

Measured effect: together these four moved governed from 1794 to 1800 and classified from 1387 to 1393, with `unclassified` flat at 407. They neither worsened nor closed the gap.

None of them changed `scripts/check_document_management.py` or `00-governance/document-scope-registry.yaml`, so there is no collision with this document. The only coordination point is that #2218 rewrote `steward-adoption-baseline.json`: any later DM-15 work must start from the merged baseline.

## 8. Four governance boundaries this document must state

1. **INCOMPLETE ≠ rule violation.** 1387 classified documents have zero violations; 407 are unclassified; adoption is incomplete. It must not be reported as "407 DM violations".
2. **Backlog ≠ exclusion.** Declaring backlog only names a gap; it does not leave governed accounting.
3. **Metadata completeness ≠ authority completeness.** Filling metadata into historical files must not manufacture approval, acceptance, approval-record or owner-responsibility evidence that does not exist.
4. **Whole-tree exit 0 ≠ steward adoption complete.** The 355 missing-steward baseline (351 at `97f68978`) is an independent problem.

## 9. Review corrections applied

The first draft was reviewed by an external session (ChatGPT, acct6, conversation `6b0feb4e-a1a4-83e8-a6d1-839b22e1796b`). Four corrections were adopted:

1. Path C originally omitted the 89 DM-14-forced mirrors; they are now C0, without which C cannot reach exit 0.
2. "There are no generated artefacts in Markdown" was downgraded from an assertion to an exclusionary judgement within the available evidence.
3. An unattributed Git author must not be read as "this rule has no owner" or "unauthorised".
4. The prompts inconsistency was downgraded from "confirmed violation" to "consistency-review need awaiting adjudication".

## 10. Appendix: evidence commands

```powershell
git fetch origin --prune
git worktree add C:\Users\Administrator\AppData\Local\Temp\opencode\c400 origin/main
cd C:\Users\Administrator\AppData\Local\Temp\opencode\c400
python scripts/check_document_management.py                 # whole tree: 407 unclassified, exit 2
git log -20 origin/main -- scripts/check_document_management.py
git log -S "governed documents are still unclassified" -- scripts/check_document_management.py
git diff --name-status 0895681296..origin/main -- '*.md'
git fetch origin refs/pull/2218/head:refs/remotes/pr/2218
git diff --name-only origin/main...refs/remotes/pr/2218
```

The directory clustering and the breakdown by nature were recomputed by a one-off read-only script calling `collect_governed()` and `check_document()`; the result matches the gate's own 407 (`classified + unclassified == governed`: `1387 + 407 = 1794` at `7ecd1d5955`, `1393 + 407 = 1800` at `97f68978`, the latter including these two files).
