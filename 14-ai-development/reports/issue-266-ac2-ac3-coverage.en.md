---
document_metadata:
  domain: ai-development
  role: review-report
  steward: "AID-2026-345 delegated operator session"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      evidence_reference: []
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Measurement report produced by executing the commands it quotes on e1f787d87; the counts are tool output, not an approval. Owner acceptance is not recorded."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Issue #266 AC2 and AC3: measured coverage, one fail-open gate, two verdicts left open

- Document: measurement and gate repair for Issue #266 acceptance criteria 2 and 3
- Repository: `oahcom/AiMemoryBrainArchitecture`
- Measured baseline: `e1f787d87154ebca5a115055698279bb37b12a5f` (`origin/main`, 2026-11-29)
- Work item: AID-2026-345 (pointer only; this file is evidence, not a normative standard)
- Language: English; paired Chinese document: [issue-266-ac2-ac3-coverage.zh-CN.md](issue-266-ac2-ac3-coverage.zh-CN.md)
- Verdict: **AC2 `[ ]`**, **AC3 `[ ]`**. Neither criterion is upgraded by this document.

## 1. What was measured, and with what

One command produces every number below. It walks the governed set with the gate's
own parser, so the counts and the gate's verdict cannot disagree about which files
are governed:

```
python scripts/check_document_management.py --list-missing --json
```

At baseline `e1f787d87` it prints one JSON line:

```
{"classified": 954, "governed": 1319, "missing": [529 paths], "normative_status": {"Informative": 851, "Normative": 103}, "pin": "e1f787d87154ebca5a115055698279bb37b12a5f", "present": 425}
```

The whole-tree verdict on the same tree:

```
python scripts/check_document_management.py
GOV-DOC-002: 1319 governed documents, 954 classified, 365 unclassified
exit 2   # INCOMPLETE: backlog remains; zero rule violations
```

`exit 2` is the gate's documented INCOMPLETE verdict: no document violates a rule,
and 365 governed documents are not classified at all. The gate never prints `FAIL`
on this tree, so every classified document satisfies every required field.

These counts are the tree at `e1f787d87`, before this document existed. This
document is itself a governed document and is classified, so the same command on
a tree that contains it reports exactly two more governed and two more classified
documents, both stewarded, and two more `Informative`. The unclassified count is
unaffected, so the coverage percentage moves by a fraction of a point and nothing
in the argument depends on which side of that delta is quoted.

## 2. AC2 — "Normative and informative documents are distinguishable"

### 2.1 The mechanism exists, is required, and has a second reader

- `00-governance/architecture-document-metadata.schema.yaml:247-252` declares
  `authority.normative_status`, `required: true`, `enum: Informative | Normative`.
- `scripts/check_document_management.py:1044-1045` enforces the enumeration
  (`DM-02`); `scripts/check_document_management.py:910,1009` enforces the schema's
  `required` flags (`DM-01`), deferring only `steward`.
- It is not a write-only field: `scripts/check_document_management.py:1696-1707`
  (`DM-12`) requires a document and its bilingual mirror to agree on
  `authority.normative_status`, so the value is compared across documents, not
  merely present.

Mutation probes, each run against a copy of a real classified document
(`01-system-architecture/component-map.md`) through the gate's own
`check_document()`:

| Mutation | Gate result |
|---|---|
| remove `authority.normative_status` | `DM-01 missing required field: authority.normative_status` |
| `normative_status: normative` (wrong case) | `DM-02 normative_status not in enumeration: 'normative'` |
| remove the whole `authority` block | `DM-01 missing required field: authority` |
| `Normative` → `Informative` | no error — the value is an author claim, not a derivable fact (manual control M-02) |

The mechanism is fail-closed. The gap is not the mechanism.

### 2.2 Coverage

**954 / 1319 governed documents (72.33%) carry a `normative_status`; 365 carry
none because they carry no metadata block at all.** Among the 954: 103 `Normative`,
851 `Informative`, 0 missing.

The 365 are not scattered noise; they are concentrated:

| Root | Unclassified governed documents |
|---|---|
| `14-ai-development` | 166 |
| `docs` | 113 |
| `13-engineering-decisions` | 58 |
| `00-governance` | 9 |
| `06-memory-context` | 9 |
| `08-bmcp-protocol` | 6 |
| `02-domain-model` | 2 |
| `04-memory-compiler` | 2 |
| **Total** | **365** |

For those 365 the question "is this document normative or informative?" has no
recorded answer, so the criterion's proposition is not decidable on them. The
`classified + unclassified = governed` identity is asserted by the runner
(`scripts/check_document_management.py:2737-2741`), which is why the denominator
is 1319 and not an estimate.

### 2.3 Verdict

**`[ ]`.** Mechanism: present, required, fail-closed, with a cross-document reader.
Coverage: 954/1319. The missing 365 are a classification backlog, not a code
defect; closing them means authoring metadata (domain, role, lifecycle, authority,
steward) for each, which is a per-document governance decision and cannot be
derived mechanically. No rule change in this PR moves that number.

## 3. AC3, authority half — "authority is explicit"

- The `authority` block is `required: true` and carries three required leaves:
  `canonical_status` (`Candidate | Canonical | Non-Canonical`),
  `canonical_conflict_status` (`None | Resolved | Under-Review`), `normative_status`
  (`00-governance/architecture-document-metadata.schema.yaml:210-252`).
- Measured: **954 / 954 classified documents (100%) carry all three**; a document
  missing any of them fails `DM-01` (probes in §2.1). That is 954/1319 = 72.33% of
  the governed set.
- `scripts/check_document_management.py:1198` (`resolve_canonical`) resolves each
  declared scope to one document, so the declaration has a consumer.

The authority half holds for every classified document and is undecidable for the
same 365 as AC2, for the same reason.

## 4. AC3, ownership half — "ownership is explicit"

### 4.1 The field, and who must fill it

`steward` is the only ownership field: the schema's top level is six blocks
(`domain`, `role`, `lifecycle`, `authority`, `bilingual_counterpart`, `steward`),
and no `owner:` key exists in any governed document (`git grep -n "^  owner:" -- "*.md"`
→ 0 matches). `steward` is declared `required: true`
(`00-governance/architecture-document-metadata.schema.yaml:269-271`) but the gate
defers the requirement (`scripts/check_document_management.py:1009`,
`deferred_required={"steward"}`) and enforces it instead through `DM-15` for every
governed document this change touches
(`scripts/check_document_management.py:2648-2652`).

Both directions were probed on the real tree:

| Probe | Result |
|---|---|
| copy a classified document to a new path, run `--require-changed origin/main` | `exit 1`, `DM-15 … must declare a non-empty steward` |
| commit a whitespace change to a steward-less existing document, same command | `exit 1`, same rule |
| delete one `steward:` line from a document that has one, run the whole tree | `exit 1`, `DM-15b … 1 path(s) newly missing a steward` |

So the requirement is fail-closed for the increment. It is not, and cannot be,
fail-closed for the legacy corpus: 529 classified documents have never had a
steward, and hard-failing them would block every unrelated pull request.

### 4.2 Adoption

**425 / 954 classified documents (44.55%) declare a non-empty steward; 529 do not.**
Against the governed set that is 425/1319 = 32.22%. Missing by root:
`14-ai-development` 244, `docs` 221, `06-memory-context` 12, `02-domain-model` 10,
`07-agent-integration` 8, `00-governance` 7, `01-system-architecture` 7,
`03-memory-brain` 6, `04-memory-compiler` 5, `05-memory-runtime` 3,
`08-bmcp-protocol` 3, `09-security-governance` 2, `10-storage-consistency` 1.

### 4.3 A gate that did not gate

`DM-15b` is supposed to keep the committed census honest
(`14-ai-development/reports/steward-adoption-baseline.json`). It compared the
recorded set to the measured set only when the recorded `pin` equalled `HEAD^1` —
true for the commit that wrote the census and for no other. Everywhere else a
drifted census was accepted silently, and it had drifted: the committed file
recorded **566** steward-less classified documents while the tree held **529**, a
37-path divergence that no run reported. The proof is a three-commit fixture whose
census pin is the first commit:

```
old steward_baseline_errors(root, [])  ->  []
new steward_baseline_errors(root, [])  ->  ['DM-15b steward adoption baseline is stale: recorded 1 missing path(s), measured 0; 1 recorded path(s) now carry one, e.g. a.md. …']
```

This PR removes the pin escape hatch, compares on every run, and refreshes the
census to the measured 529 paths. `pin` stays in the file as provenance; it is no
longer a comparison key.

### 4.4 Verdict

**`[ ]`.** Ownership is explicit for 425/954 classified documents (32.22% of the
governed set). The mechanism now fails closed on every increment and on census
drift, but a mechanism cannot assign an owner: 529 documents need a named steward,
which is an accountability decision per document.

## 5. What this change adds, and what it does not

Changed:

- `scripts/check_document_management.py`
  - `DM-15b` compares the committed census on every run instead of only at the
    commit that wrote it (`steward_baseline_errors`, lines 2482-2527).
  - `--list-missing --json` now also emits the `normative_status` split, so the
    AC2 coverage number is produced by the shipped tool instead of a private
    script over the same parse (lines 2711-2725).
  - `DM-15`'s message says "changed or new": the rule already fired on modified
    documents, and the old wording sent readers looking for an addition.
- `scripts/test_check_document_management.py` — six new cases (an older-pin census
  is still compared; a matching older-pin census passes; the census is valid JSON;
  the split has both keys; the split sums to `classified`; the steward keys the
  workflow consumes survive). Aggregate contract raised 386 → 392.
- `14-ai-development/reports/steward-adoption-baseline.json` — refreshed to the
  measured set (566 → 529 recorded paths).
- `14-ai-development/reports/issue-266-ac2-ac3-coverage.en.md` and `.zh-CN.md` —
  this document, registered as evidence in the AID-2026-345 manifest. It lives in
  a governed root because a new Markdown file outside `NORMATIVE_ROOTS` is
  rejected by the bilingual gate, and it is therefore itself a classified
  governed document.

Not claimed:

- Not claiming AC2 or AC3 is satisfied. Both stay `[ ]`; the numbers above are the
  reason.
- Not claiming the 365 unclassified documents are unimportant, or that the 529
  steward-less documents are unowned in practice — only that no record says who
  owns them.
- Not claiming a steward value names a real, accountable party. `steward` is a
  string; whether the named party accepted is a manual control, like M-02.
- Not claiming the refreshed census is stable: it is a snapshot at
  `e1f787d87` and must be refreshed by whichever change moves the set.

## 6. Reproduction

```
python scripts/check_document_management.py --list-missing --json
python scripts/check_document_management.py                     # exit 2, INCOMPLETE
python scripts/test_check_document_management.py                # 391/391, exit 0
```

Note on the Issue text: AC2 cites
`00-governance/architecture-document-metadata.schema.yaml:255-263` for
`authority.normative_status`. At `e1f787d87` that range is inside
`bilingual_counterpart`; the field is at lines 247-252. The mechanism the Issue
describes is present — the pointer moved, and the `steward` block that AC3 quotes
as `required: false` is now `required: true` (lines 269-271).
