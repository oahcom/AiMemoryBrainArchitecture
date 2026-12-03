---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: reference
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
      last_verified_date: null
      last_verification_note: null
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Document classification scopes (path C, step 1)
# 文档分类归属方案（路径 C 第 1 步）

- **Document ID:** GOV-DOC-CLASSIFY-C1
- **Status:** DRAFT — mechanism description, not adopted
- **Chinese original:** [classification-scheme-c1.md](classification-scheme-c1.md)
- **Upstream:** GOV-DOC-002 §2 (`00-governance/architecture-document-management-policy.md`), `00-governance/document-scope-registry.yaml`

## 1. What this document answers

A whole-tree GOV-DOC-002 run prints one number: how many governed documents still lack a parseable `document_metadata` block. That number used to be unattributed — 412 documents collapsed into a single "unclassified", which could not answer what those documents are, why they carry no metadata, or who owes what.

This document explains how that gap is split into **named, verifiable management ownership**, and why doing so is not covering the debt.

It records the mechanism and one baseline. The live numbers are the gate's output: where the two disagree, the gate wins.

## 2. Three accounting buckets, not two

| Bucket | Test | Meaning |
|---|---|---|
| `classified` | the file carries a parseable `document_metadata` block | metadata complete |
| `categorized` | no metadata, but the path matches a registered scope | ownership named, metadata still missing |
| `unclassified` | neither | no ownership and no metadata |

`categorized` is **not** a second kind of metadata and **not** an exemption: the file stays in the governed set, stays scanned, and still fails `--strict` for missing metadata. What it adds is an answer that did not exist before — which register the document belongs to.

The accounting identity therefore becomes:

```
classified + categorized + unclassified = governed
```

The three sets are pairwise disjoint: a document lands in exactly one bucket.

## 3. The three scopes

All three are registered under the top-level key `categorized_scopes:` in `00-governance/document-scope-registry.yaml`, each with `baseline` (the pinned set of member paths), `include` / `exclude` (repository-relative POSIX globs), and `reason` / `reason_zh` (the basis). The former `documents` count is gone: a count over a set that only grows is stale by construction, so `baseline` is compared path-for-path with the disk and `--pin` regenerates it.

### 3.1 `historical-archive`

**Match:** `14-ai-development/work-items/**`, `13-engineering-decisions/technology-research/**`, `13-engineering-decisions/domain-model-research/**`, `14-ai-development/governance-register/**`, `14-ai-development/research/**`, `00-governance/reports/**`, `00-governance/drafts/**`, plus the `phase-*.md` review and contract records under `02`, `04`, `06`, and `08`.

**Basis:** the body of these files is a record of what happened on a date — work-item evidence, completed research programmes, governance registers, review reports, phase contracts. Their value is that they stay as they were; rewriting a historical record to satisfy a metadata requirement would alter the evidence, which is exactly why archival material is not normalised. Their content is also not a rule anyone must now follow, so it needs no `normative_status` stance.

**Audit fields:** scope name, include/exclude patterns, the pinned member set (`baseline`), the path set and count actually matched on each run, and the bilingual basis.

### 3.2 `prompt-snapshot`

**Match:** `14-ai-development/prompts/**`.

**Basis:** these are preserved prompt texts whose identity is an **input snapshot**. A snapshot has one property — what was actually sent is what is stored here; attaching governance fields to the body would destroy the only thing it proves. The repository-root `prompts/` directory is a runtime directory, excluded as `not-documentation`; this scope covers the snapshots kept inside the governed tree.

**Audit fields:** as above.

### 3.3 `declared-backlog`

**Match:** `docs/**`, excluding `docs/en/**` and `docs/zh-CN/**`.

**Basis:** `docs/` is already declared as architecture-document backlog in the same registry. This scope registers only the part of it that still lacks metadata: it names the register, it does not complete it.

**Two counts, which must not be merged:** `backlog: docs: documents:` counts every document in the directory; this scope's `documents` counts only those still without metadata. The first is the size of the directory, the second is the size of the debt.

## 4. Baseline and arithmetic

After this change set, including this pair of documents (`python scripts/check_document_management.py`, measured):

| Item | Count |
|---|---:|
| governed | 1820 |
| classified | 1410 |
| categorized | 281 |
| unclassified | 129 |

`1410 + 281 + 129 = 1820`.

`categorized = 242 (historical-archive) + 16 (prompt-snapshot) + 23 (declared-backlog) = 281`.

The remaining 129 are 89 bilingual mirror documents without metadata and 40 current documents that genuinely need metadata.

## 5. Why the mirrors are in no scope

`docs/en/` and `docs/zh-CN/` hold 347 documents, 89 of which lack metadata. They enter **no** scope, for three reasons:

1. `declared-backlog` explicitly excludes both mirror directories;
2. the gate rejects any scope whose `include` names a mirror directory, and rejects any mirror path that a scope actually matches;
3. DM-14's directory-presence and governance requirements are unchanged — mirrors are always governed.

So the mirrors remain visible as `unclassified`. They are public debt, not an archived exception.

## 6. Why this is not covering the debt

All five must hold, and all five do:

1. **The exit code is unchanged.** A whole-tree run with a non-zero `unclassified` still returns 2 (INCOMPLETE); `19b82f74c2`'s `return 2` is intact. After the change the whole tree is still INCOMPLETE — 132 instead of 412, with the destination of the other 280 written down.
2. **`--strict` is unchanged.** It still demands real metadata for every governed document; `categorized` buys no exemption. Measured: `--strict` still reports 412 missing-metadata errors.
3. **The member set is a checkable claim.** Each scope's `baseline` is compared path-for-path with the set of unclassified governed documents it actually matches, on every run, and the failure prints the paths that entered and left. Editing a number cannot make the gate pass — there is no number to edit.
4. **Membership is auditable one path at a time.** Every run prints each scope's matched count; membership only moves when `include`/`exclude` changes or a document is added, removed or classified, and any such move must re-pin `baseline` in the same change with `--pin` — so "which document left the debt" is always a diff.
5. **The baseline is untouched.** `steward-adoption-baseline.json` was not refreshed; DM-15's 351-document steward gap remains as it was.

## 7. Upgrade path

None of the three scopes is a destination:

- `declared-backlog` members should each gain metadata and leave the scope (a document stops matching once it is classified, and the next `--pin` drops the path from `baseline`);
- a `historical-archive` or `prompt-snapshot` document that must become normative has to gain metadata first, then the `include` set narrows;
- any new scope must ship a `baseline`, path patterns, and a bilingual basis, and accepts set comparison against the disk.

A shrinking scope count is progress; a growing one needs an argument, and is never a place to put newly unclassified documents.
