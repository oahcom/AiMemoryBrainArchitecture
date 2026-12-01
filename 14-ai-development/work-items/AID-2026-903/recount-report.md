---
document_metadata:
  domain: ai-development
  role: review-report
  steward: "user-authorized operator (delegated by account owner)"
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

# BMCP 1.2.17 Candidate Baseline Recount and Reproducibility Report

This report records read-only recounts of the BMCP schema non-empty audit, protocol index, and schema files at the candidate work-item branch and base identified below; it does not change the draft status of PR `#2062` (`14-ai-development/work-items/AID-2026-903/recount-report.md`).

## 1. Count reconciliation (5613 vs 5599)

The audit contains seven sections whose declared counts sum to 5599, while direct counting of physical data rows produces 5613; the two figures describe different count definitions (`08-bmcp-protocol/schema-nonempty-audit.md` §A–§G; `08-bmcp-protocol/schema-nonempty-audit.md:35-41`).

| Audit section | Declared count | Measured data rows |
|---|---:|---:|
| §A `bmcp.applied-delivery-evidence-1.0.0` + `bmcp.recovery-join-1.0.2` | 93 | 107 |
| §B `bmcp.applied-ack-*` | 14 | 14 |
| §C `bmcp.coc-jf10-unified-*` | 5309 | 5309 |
| §D `bmcp.i-owner-snapshot-attestation-*` | 28 | 28 |
| §E `bmcp.recovery-cutoff-*` | 83 | 83 |
| §F `bmcp.recovery-join-*` 1.0.0/1.0.1 | 58 | 58 |
| §G `bmcp.storage-prepared-participant-proof-*` | 14 | 14 |
| **Total** | **5599** | **5613** |

The only section-level difference is in §A: its 107 physical rows comprise 42 rows for `bmcp.applied-delivery-evidence-1.0.0.schema.json` and 65 rows for `bmcp.recovery-join-1.0.2.schema.json`; the 14-row excess consists entirely of `required (array property)` entries at `08-bmcp-protocol/schema-nonempty-audit.md:152-165` (`08-bmcp-protocol/schema-nonempty-audit.md` §A).

The other six sections match their declared counts, and §F covers only `bmcp.recovery-join-*` 1.0.0/1.0.1; the 1.0.2 rows are already included in §A and are not repeated in §F (`08-bmcp-protocol/schema-nonempty-audit.md` §B–§G).

The measured distribution across all 5613 physical rows is `minLength` 4289, `pattern` 1236, `minItems` 56, `minProperties` 18, and `required (array property)` 14 (`08-bmcp-protocol/schema-nonempty-audit.md` §A–§G).

The two independently closed arithmetic paths are:

- **Declared aggregation:** 5506 rows from the 30 files outside §A, plus the original 93 declared entries, equals 5599; the 5506 figure matches the audit's statement “5506 distinct triples in the 30 new files” (`08-bmcp-protocol/schema-nonempty-audit.md:25`; `08-bmcp-protocol/schema-nonempty-audit.md` §B–§G).
- **Physical row count:** 5506 rows from those same 30 files, plus all 107 physical rows in §A, equals 5613 (`08-bmcp-protocol/schema-nonempty-audit.md` §A–§G).

Accordingly, **5599** is the declared aggregation count: 5506 entries from the 30 new files plus the initial declaration of 93; it does not count the `required (array property)` class as part of that declared 93 (`08-bmcp-protocol/schema-nonempty-audit.md:25`; `08-bmcp-protocol/schema-nonempty-audit.md` §A).

**5613** is the physical data-row count in the audit table, including the 14 `required (array property)` rows located in §A (`08-bmcp-protocol/schema-nonempty-audit.md:152-165`; `08-bmcp-protocol/schema-nonempty-audit.md` §A–§G).

The existing audit already records the reconciliation between these two counts; this recount independently confirms the arithmetic and identifies the 14-row difference as exactly the number of `required (array property)` entries (`08-bmcp-protocol/schema-nonempty-audit.md:35-41`; `08-bmcp-protocol/schema-nonempty-audit.md:152-165`).

**Numerical coincidence warning:** the audit separately reports 14 rows classified as “Yes — legally empty,” consisting of 10 `minItems: 0` entries and four high-water lower-bound entries; that count is unrelated to the 14 `required (array property)` rows and must not be combined with them (`08-bmcp-protocol/schema-nonempty-audit.md:30`; `08-bmcp-protocol/schema-nonempty-audit.md:152-165`).

**Verdict: REPRODUCIBLE — 5599 declared aggregation rows and 5613 physical audit rows are both independently reproducible.**

## 2. Schema-to-document reverse check

### Message-type set

The schema-side message-type set contains 22 entries, and the `Message types` table in the protocol index contains 22 entries; the two sets are equal, with zero schema-only entries and zero index-only entries (`08-bmcp-protocol/protocol-index.md:52-73`; `08-bmcp-protocol/schemas/`).

### JSON Pointer targets

The 22 index rows contain 29 schema-path/JSON-Pointer references; resolving each pointer yields a `const` value equal to the message type named in its row, with zero mismatches (`08-bmcp-protocol/protocol-index.md:52-73`; `08-bmcp-protocol/schemas/`).

An earlier parser that split index cells on `;` reported three mismatches at index lines 57, 59, and 60 because it included the explanatory text `repeated conditional guard at …` in the pointer string; this is a parser defect, not a document mismatch (`08-bmcp-protocol/protocol-index.md:57`; `08-bmcp-protocol/protocol-index.md:59`; `08-bmcp-protocol/protocol-index.md:60`).

Direct resolution of the three affected pointers yields, respectively, `JF10_BRIDGE_RECONCILIATION_RECORDED`, `JF10_PREPARED_PARTICIPANT_REGISTERED`, and `JF10_PREPARE_INTENT_REGISTERED`, each matching the message type in its index row (`08-bmcp-protocol/protocol-index.md:57`; `08-bmcp-protocol/protocol-index.md:59`; `08-bmcp-protocol/protocol-index.md:60`; `08-bmcp-protocol/schemas/`).

### Referenced-path existence

The `Message types` section references 30 distinct paths across `schemas/`, `validators/`, `tests/`, `runtime_reference/`, and `docs/`; all 67 path occurrences resolve to existing work-tree paths, with zero missing references (`08-bmcp-protocol/protocol-index.md:52-73`).

### Required-key coverage boundary

The protocol index table has columns for message type, definition source, schema and JSON Pointer, validator, conformance test, and status; it does not register a required-key set for each message type (`08-bmcp-protocol/protocol-index.md:52-73`).

The schema-side model contains 637 distinct `(message type, required key)` pairs, of which 569 key names do not appear anywhere in the protocol-index text; this measures the index's scope boundary and is not a defect in the index's stated table structure (`08-bmcp-protocol/protocol-index.md:52-73`; `08-bmcp-protocol/schemas/`).

The index therefore documents message-type registration, pointers, validators, tests, and status, but this check does not establish that the index documents payload shapes or required-key inventories (`08-bmcp-protocol/protocol-index.md:52-73`; `08-bmcp-protocol/schemas/`).

### 1.2.17 field-family cross-check

The 1.2.17 convergence entry names nine field families: `owner_snapshot_ref`, `owner_snapshot_digest`, `owner_snapshot_attestation_ref`, `owner_snapshot_attestation_digest`, `owner_ledger_root`, `scope_generation_ref`, `anti_rollback_anchor_ref`, `owner_specific_high_waters`, and `owner_specific_high_waters_digest` (`08-bmcp-protocol/protocol-index.md:288`).

All nine names are properties in the 1.2.17 schema, and each appears in at least one `required` array; the measured mismatch count is zero (`08-bmcp-protocol/protocol-index.md:288`; `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json`).

### Version-ledger cross-check

The 16 ledger rows for revisions 1.2.1 through 1.2.16 report `minLength`, `required`, `pattern`, and `enum` measurements that each match the corresponding schema measurements; the mismatch count is zero (`08-bmcp-protocol/protocol-index.md:269-284`; `08-bmcp-protocol/schemas/`).

The 1.2.17 ledger entry reports pointer deltas `+45 / -0 / ~7`, which match the measured delta from 1.2.16 (`08-bmcp-protocol/protocol-index.md:288`; `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.16.schema.json`; `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json`).

**Verdict: REPRODUCIBLE, 0 defects in message-type membership, pointer resolution, referenced-path existence, nine-field membership, and the 16-row version-ledger measurements. Scope difference: 1, limited to required-key coverage.**

## 3. Reproducibility of the 325 figure

The non-empty constraint count is defined as the sum of `minLength` nodes whose value is at least 1, `pattern` nodes, `minItems` nodes, and `minProperties` nodes; `required` key counts and `enum` counts are measured separately and are not included in this total (`08-bmcp-protocol/schemas/`; `08-bmcp-protocol/schema-nonempty-audit.md` §C).

| Revision | `minLength` | `pattern` | `minItems` | `minProperties` | Total | Required keys |
|---|---:|---:|---:|---:|---:|---:|
| 1.2.0 | 167 | 33 | 2 | 0 | 202 | 204 |
| 1.2.1 | 211 | 46 | 2 | 0 | 259 | 270 |
| 1.2.2 | 217 | 53 | 2 | 0 | 272 | 292 |
| 1.2.3 | 224 | 55 | 2 | 0 | 281 | 303 |
| 1.2.4 | 224 | 55 | 2 | 0 | 281 | 304 |
| 1.2.5 | 232 | 71 | 1 | 0 | 304 | 352 |
| 1.2.6 | 232 | 71 | 1 | 0 | 304 | 352 |
| 1.2.7 | 233 | 71 | 1 | 0 | 305 | 352 |
| 1.2.8 | 233 | 72 | 1 | 0 | 306 | 352 |
| 1.2.9 | 234 | 70 | 2 | 0 | 306 | 421 |
| 1.2.10 | 234 | 70 | 2 | 0 | 306 | 421 |
| 1.2.11 | 234 | 70 | 2 | 0 | 306 | 422 |
| 1.2.12 | 234 | 70 | 2 | 0 | 306 | 435 |
| 1.2.13 | 233 | 70 | 2 | 0 | 305 | 434 |
| 1.2.14 | 234 | 70 | 2 | 0 | 306 | 435 |
| 1.2.15 | 241 | 71 | 2 | 0 | 314 | 448 |
| 1.2.16 | 247 | 72 | 2 | 0 | 321 | 455 |
| 1.2.17 | 251 | 72 | 2 | 0 | **325** | 464 |

The 1.2.17 result is `251 + 72 + 2 + 0 = 325`, using the four structural categories in the stated definition (`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json`).

An independent audit-table count finds exactly 325 rows for `bmcp.coc-jf10-unified-1.2.17.schema.json`, at `08-bmcp-protocol/schema-nonempty-audit.md:2819-3143`; this agrees with the schema traversal result (`08-bmcp-protocol/schema-nonempty-audit.md:2819-3143`; `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json`).

Across all 32 schema files, the audit-row count and the four-category structural total differ for exactly one file: `bmcp.recovery-join-1.0.2.schema.json` has 65 audit rows and a four-category total of 51, a difference of +14 corresponding to the `required (array property)` entries counted in the first recount (`08-bmcp-protocol/schema-nonempty-audit.md` §A; `08-bmcp-protocol/schemas/bmcp.recovery-join-1.0.2.schema.json`).

The 1.2.17 `pattern` count is 72, matching 1.2.16, and the `minItems` count is 2; the 325 total is therefore `251 + 72 + 2 + 0` (`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.16.schema.json`; `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json`).

**Verdict: REPRODUCIBLE — the 325 count matches both independent counting paths.**

## 4. Method and limitations

The recount is read-only: it opens the audit, index, and schema files for reading, traverses parsed JSON structures, and prints three output blocks; it does not write or modify repository artifacts (reproduction script in this report's Appendix A).

The physical-row recount counts table lines beginning with a backtick-delimited first cell and having at least four pipe-separated cells; section declarations are extracted from section headings containing a numeric `constraints` or `处约束` count (reproduction script in this report's Appendix A).

The schema structural count includes `minLength` only when its value is an integer greater than or equal to 1, includes every `pattern` key, includes integer `minItems` and `minProperties` values, and excludes `required` and `enum` from the total (reproduction script in this report's Appendix A).

The message-type comparison extracts `const` and `enum` values from `message_type` objects, associates them with the applicable `required` list, and compares the resulting type set with the rows in the protocol index's `Message types` section (reproduction script in this report's Appendix A).

The required-key coverage measurement counts distinct `(type, required key)` pairs and then counts pairs whose key name does not occur in the protocol-index text; it does not assert that the index is intended to publish payload-key inventories (reproduction script in this report's Appendix A; `08-bmcp-protocol/protocol-index.md:52-73`).

The nine-field check, JSON Pointer resolution, and work-tree path-existence check are separate cross-checks described by their measured results; their scope is the supplied 1.2.17 schema and protocol-index material, not production behavior (`08-bmcp-protocol/protocol-index.md:52-73`; `08-bmcp-protocol/protocol-index.md:288`; `08-bmcp-protocol/schemas/`).

This report does not establish production consistency or determine schema correctness; the recount measures the supplied files and the defined structural predicates only (`08-bmcp-protocol/schema-nonempty-audit.md`; `08-bmcp-protocol/protocol-index.md`; `08-bmcp-protocol/schemas/`).

The I-branch field-name divergence remains **DIVERGENT / OPEN**: the conditional requirement references `inventory_epoch_ref` at `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2557`, while the I-branch object has `additionalProperties: false` at line 3290, defines `producer_domain_inventory_epoch_ref` at line 3316, and lists that name in its required declaration at lines 3323-3330 (`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2557`; `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3290`; `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3316`; `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3323-3330`).

This report records that divergence only; its resolution remains **OPEN — evidence not supplied** (`08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2557`; `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3290`; `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3316`; `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3323-3330`).

**Verdict: REPRODUCIBLE within the stated read-only measurement scope; production consistency, schema correctness, and the I-branch divergence remain outside the findings.**

## 5. Reproduction

From the repository root, save Appendix A as `recount.py` and run `python -X utf8 recount.py`; read the first, second, and third printed blocks for the three recounts (reproduction script in this report's Appendix A).

### Appendix A — `recount.py`

```python
# -*- coding: utf-8 -*-
"""recount.py — read-only recount for the BMCP 1.2.17 candidate audit.
Run from the repository root:  python -X utf8 recount.py
Writes nothing; prints three machine-checkable blocks.
"""
import json, os, re
from collections import Counter, OrderedDict

ROOT = os.getcwd()
SD = os.path.join(ROOT, "08-bmcp-protocol", "schemas")
AUD = os.path.join(ROOT, "08-bmcp-protocol", "schema-nonempty-audit.md")
IDX = os.path.join(ROOT, "08-bmcp-protocol", "protocol-index.md")
STRUCT = ("minLength", "pattern", "minItems", "minProperties")


def structural(schema):
    c = dict.fromkeys(STRUCT, 0)
    c["required_keys"] = 0
    c["enum"] = 0

    def walk(n):
        if isinstance(n, dict):
            if isinstance(n.get("minLength"), int) and n["minLength"] >= 1:
                c["minLength"] += 1
            if "pattern" in n:
                c["pattern"] += 1
            if isinstance(n.get("minItems"), int):
                c["minItems"] += 1
            if isinstance(n.get("minProperties"), int):
                c["minProperties"] += 1
            if isinstance(n.get("required"), list):
                c["required_keys"] += len([x for x in n["required"] if isinstance(x, str)])
            if isinstance(n.get("enum"), list):
                c["enum"] += 1
            for v in n.values():
                walk(v)
        elif isinstance(n, list):
            for v in n:
                walk(v)

    walk(schema)
    c["total"] = sum(c[k] for k in STRUCT)
    return c


# 1. audit rows per H2 section vs the section-title declaration
lines = open(AUD, encoding="utf-8").read().split("\n")
heads = [(i, l) for i, l in enumerate(lines, 1) if l.startswith("## ")] + [(len(lines) + 1, "")]
print("== 1. audit rows vs section-title declarations ==")
rows_total = decl_total = 0
for k in range(len(heads) - 1):
    start, title = heads[k]
    end = heads[k + 1][0]
    rows = [l for l in lines[start:end - 1]
            if l.strip().startswith("| `") and len([c for c in l.strip().strip("|").split("|")]) >= 4]
    m = re.search(r"(\d+)\s*(?:constraints|处约束)", title)
    decl = int(m.group(1)) if m else None
    rows_total += len(rows)
    decl_total += decl or 0
    if len(rows) or decl:
        print("  %-58s declared=%-5s rows=%-5d %s"
              % (title[:58], decl, len(rows), "" if decl in (None, len(rows)) else "MISMATCH"))
print("  TOTAL rows=%d   sum-of-declarations=%d   delta=%+d" % (rows_total, decl_total, rows_total - decl_total))
classes = Counter()
for l in lines:
    cells = [c.strip() for c in l.strip().strip("|").split("|")]
    if l.strip().startswith("| `") and len(cells) >= 4:
        classes[re.sub(r"[=:].*$", "", cells[2].strip("`"))] += 1
print("  rows by constraint class:", dict(classes))

# 2. schema-model message types and required keys vs protocol-index
print("\n== 2. message types and required keys, schema vs protocol-index ==")


def types_of(schema):
    out = {}

    def walk(n, req):
        if isinstance(n, dict):
            r = n.get("required") if isinstance(n.get("required"), list) else req
            mt = n.get("message_type")
            if isinstance(mt, dict):
                vals = ([mt["const"]] if isinstance(mt.get("const"), str) else []) + list(mt.get("enum") or [])
                for v in vals:
                    if isinstance(v, str):
                        out.setdefault(v, set()).update(r or [])
            for v in n.values():
                walk(v, r)
        elif isinstance(n, list):
            for v in n:
                walk(v, req)

    walk(schema, None)
    return out


model = {}
for name in sorted(os.listdir(SD)):
    if name.endswith(".json"):
        for t, req in types_of(json.load(open(os.path.join(SD, name), encoding="utf-8"))).items():
            model.setdefault(t, set()).update(req)
idx_text = open(IDX, encoding="utf-8").read()
il = idx_text.split("\n")
s = next(i for i, l in enumerate(il) if l.strip() == "## Message types")
e = next(i for i in range(s + 1, len(il)) if il[i].startswith("## "))
indexed = OrderedDict()
for l in il[s + 1:e]:
    c = [x.strip() for x in l.strip().strip("|").split("|")]
    if l.strip().startswith("| `") and len(c) == 6:
        indexed[c[0].strip("`")] = c[2]
print("  schema types=%d  indexed types=%d" % (len(model), len(indexed)))
print("  schema-only=%s" % (sorted(set(model) - set(indexed)) or "NONE"))
print("  index-only=%s" % (sorted(set(indexed) - set(model)) or "NONE"))
pairs = [(t, k) for t in model for k in model[t]]
unmentioned = [(t, k) for t, k in pairs if k not in idx_text]
print("  distinct (type, required key) pairs=%d; key names absent from protocol-index=%d"
      % (len(pairs), len(unmentioned)))

# 3. per-version non-empty constraint counts
print("\n== 3. non-empty constraints per Unified artifact revision ==")
print("  %-8s %9s %8s %8s %9s %7s %10s" % ("rev", "minLength", "pattern", "minItems", "minProp", "TOTAL", "req_keys"))
for i in range(18):
    c = structural(json.load(open(os.path.join(SD, "bmcp.coc-jf10-unified-1.2.%d.schema.json" % i), encoding="utf-8")))
    print("  %-8s %9d %8d %8d %9d %7d %10d"
          % ("1.2.%d" % i, c["minLength"], c["pattern"], c["minItems"], c["minProperties"], c["total"], c["required_keys"]))
```

## 6. Forensic Finding on the DECIDED Claim and Bilingual Pairing Completion

### 6.1 Earliest Introduction of the DECIDED Claim

The earliest commit found by both `git log --all --format="%h %an %ae %ci %s" -S "Owner decided" -- 08-bmcp-protocol/` and the corresponding search for `Architecture Owner ruling` is `779d3b51b1`; both searches return that same unique commit (`commit 779d3b51b1`).

| Item | Evidence |
|---|---|
| Earliest introducing commit | `779d3b51b1` (`commit 779d3b51b1`) |
| Author | `oahcom` / `oahcom@users.noreply.github.com` (`commit 779d3b51b1`) |
| Commit time | `2026-12-01 22:54:26 +0800` (`commit 779d3b51b1`) |
| Commit subject | `docs(bmcp): record the Owner-decided Phase 1 protocol baseline (BMCP 1.2.17 DECIDED, 1.3.0 Phase 2)` (`commit 779d3b51b1`) |
| Files touched | `08-bmcp-protocol/protocol-index.md`, `docs/en/08-bmcp-protocol/protocol-index.md`, and `docs/zh-CN/08-bmcp-protocol/protocol-index.md`; each received 15 added lines, 45 additions total (`commit 779d3b51b1`) |
| Root Chinese index touched | No; `08-bmcp-protocol/protocol-index.zh-CN.md` was not touched by this commit (`commit 779d3b51b1`) |
| Ruling identifier cited | No; `git grep -n -i OWNER_RULING_20261201 779d3b51b1 -- .` returned no matches (`commit 779d3b51b1`) |

The commit records the phrase “Architecture Owner ruling, 2026-12-01” but contains no `OWNER_RULING_20261201` identifier reference; its three-file change also leaves the root English and root Chinese indexes at different lengths (`commit 779d3b51b1`).

### 6.2 In-Repository Support Check

**Per the evidence in `origin/main`, no Owner decision exists.** The repository-support search results are empty for `git grep -n -i "owner decid" origin/main -- 14-ai-development/adr ARCHITECTURE_ROADMAP.md`, `git grep -n -i OWNER_RULING_20261201 origin/main -- .`, and `git log --all --diff-filter=A -- "*OWNER_RULING*"` (`commit 9c97bcc4ba424b5b7831c6e8b27b4f5bc671acec`).

**In-repository support = none.** No ADR, issue, or PR record supporting the DECIDED claim was found in the specified repository searches; the two statements on `origin/main` below explicitly describe a candidate and state that Owner approval was not obtained (`commit 9c97bcc4ba424b5b7831c6e8b27b4f5bc671acec`).

The two contrary statements on `origin/main` are:

- `ARCHITECTURE_ROADMAP.md:11`: “Consolidate and fold … into the `1.2.17` candidate baseline.” (`commit 9c97bcc4ba424b5b7831c6e8b27b4f5bc671acec`)
- `04-memory-compiler/phase-3.8.7-e-1.2.17-producer-registration-highwater-convergence.md:22`: `last_verification_note: "This document is a normative amendment converging the memory-compiler producer path onto BMCP 1.2.17; Owner approval not obtained; implementation not verified."` (`commit 9c97bcc4ba424b5b7831c6e8b27b4f5bc671acec`)

The introducing commit is not an ancestor of `origin/main`; `git merge-base --is-ancestor 779d3b51b1 origin/main` returned false (`commit 779d3b51b1`; `commit 9c97bcc4ba424b5b7831c6e8b27b4f5bc671acec`).

### 6.3 Distribution of `OWNER_RULING_20261201`

The identifier occurs in four commits, none of which is merged into `main` (`commit cc3c44b1a5`; `commit b4dfbfbbad`; `commit 5ce776eaad`; `commit 1de64cdcab`; `commit 9c97bcc4ba424b5b7831c6e8b27b4f5bc671acec`).

| Commit | Author | Time (+0800) | Remote branch status |
|---|---|---|---|
| `cc3c44b1a5` | `agent` / `agent@local` | `2026-12-01 22:54:44` | No remote branch (`commit cc3c44b1a5`) |
| `b4dfbfbbad` | `R-A lane` / `ra@local` | `2026-12-01 23:11:28` | `origin/docs/r-a-2026-12-01-owner-rulings` (`commit b4dfbfbbad`) |
| `5ce776eaad` | `m13-exec` / `m13@local` | `2026-12-01 23:13:44` | No remote branch (`commit 5ce776eaad`) |
| `1de64cdcab` | `opencode` / `opencode@local` | `2026-12-01 23:13:52` | `origin/docs/m19-bmcp-1.2.17-dual-approval` (`commit 1de64cdcab`) |

Commit `1de64cdcab` adds an approval table at `08-bmcp-protocol/protocol-index.md:340-341` and identifies its authority source as `D:\code\opencode-supervisor\OWNER_RULING_20261201.md §1 + §2`, an absolute path outside the repository (`commit 1de64cdcab`; `08-bmcp-protocol/protocol-index.md:340-341`).

### 6.4 External File and Chronology

The referenced external file exists locally and has a size of 4,938 bytes. Its own status text says `OWNER DECIDED（权威裁决，立即生效）`, and line 18 states that the only Phase 1 `DECIDED` protocol baseline is `BMCP 1.2.17`, corresponding to `#2062` and `#1999` (`D:\code\opencode-supervisor\OWNER_RULING_20261201.md:18`).

The file's `CreationTime` is `2026-12-01 22:25:41.051`, before the earliest citing commit `779d3b51b1` at `22:54:26`. Its `LastWriteTime` is `2026-12-01 23:19:45.802`, after all four citing commits, the latest of which is `1de64cdcab` at `23:13:52`. The file is 4,938 bytes and has SHA-256 `bd7088117a20aa76dbfc3f24de197d7e722de2c9c5464710509ec51b72e607e6` (`D:\code\opencode-supervisor\OWNER_RULING_20261201.md`; `commit 779d3b51b1`; `commit cc3c44b1a5`; `commit b4dfbfbbad`; `commit 5ce776eaad`; `commit 1de64cdcab`).

The file is not in the repository: `git log --all --diff-filter=A -- "*OWNER_RULING*"` returns no additions. Its lack of a signature, source fields, and an in-repository decision-record reference is documented in the fixed evidence file `D:\code\opencode-supervisor\EVIDENCE_OWNER_RULING_20261201.md` (`D:\code\opencode-supervisor\EVIDENCE_OWNER_RULING_20261201.md`).

The chronology establishes that the file was created before the earliest citing commit but last modified after all four citing commits. Therefore, the text relied upon at commit time and the text currently on disk cannot be proven to be the same version. The current on-disk contents do not establish what text, if any, those commits relied upon (`D:\code\opencode-supervisor\OWNER_RULING_20261201.md`; `D:\code\opencode-supervisor\EVIDENCE_OWNER_RULING_20261201.md`; `commit 779d3b51b1`; `commit cc3c44b1a5`; `commit b4dfbfbbad`; `commit 5ce776eaad`; `commit 1de64cdcab`).

The external file may be recorded as an external reference cited by `1de64cdcab`, but it cannot serve as an in-repository decision record or establish repository-level support for the earlier `DECIDED` claim (`commit 1de64cdcab`; `D:\code\opencode-supervisor\EVIDENCE_OWNER_RULING_20261201.md`).

### 6.5 Candidate-Lane Text Verification

No file authored by this lane asserts that `BMCP 1.2.17` is `DECIDED`. The only `DECIDED` occurrence in a status position among the checked protocol and audit files is at `08-bmcp-protocol/protocol-index.zh-CN.md:221`: `| BMCP 1.2.17 | DECIDED | Phase 1 | Architecture Owner 裁决，2026-12-01 |`. It is within the 15-line segment at `08-bmcp-protocol/protocol-index.zh-CN.md:217-231`, introduced by another contributor in `commit 779d3b51b1` and copied verbatim by this lane for bilingual pairing (`08-bmcp-protocol/protocol-index.zh-CN.md:217-231`; `commit 779d3b51b1`).

The two audit files contain zero occurrences of `DECIDED`: `08-bmcp-protocol/schema-nonempty-audit.md` and `08-bmcp-protocol/schema-nonempty-audit.zh-CN.md`. The report itself contains fifteen occurrences of `DECIDED`, all in this section's analytical discussion of the claim rather than as status assertions (`08-bmcp-protocol/schema-nonempty-audit.md`; `08-bmcp-protocol/schema-nonempty-audit.zh-CN.md`; `14-ai-development/work-items/AID-2026-903/recount-report.md`).

Accordingly, the `DECIDED` label in the root Chinese index is attributable to the segment introduced by `779d3b51b1`; its presence in the paired copy does not make it a status assertion by this lane (`commit 779d3b51b1`; `08-bmcp-protocol/protocol-index.zh-CN.md:217-231`).

### 6.6 Bilingual Pairing Completion

The root Chinese index `08-bmcp-protocol/protocol-index.zh-CN.md` was completed by inserting 15 lines immediately before `## Unified 1.2.17 候选基线收敛台账（CANDIDATE）`; the inserted text is taken verbatim from the existing Chinese mirror at `docs/zh-CN/08-bmcp-protocol/protocol-index.md:219-233` (`blob c6fdaf62a1dad55b4db19dadaf2da7270a5a3897`; `08-bmcp-protocol/protocol-index.zh-CN.md`).

The inserted 15 lines include the word `DECIDED`. They are a verbatim copy of another contributor's text, copied for EN/ZH pairing; that copied wording does not constitute this lane's status position or endorsement of the `DECIDED` label (`08-bmcp-protocol/protocol-index.zh-CN.md:217-231`; `docs/zh-CN/08-bmcp-protocol/protocol-index.md:219-233`; `commit 779d3b51b1`).

The corresponding English source is `08-bmcp-protocol/protocol-index.md:221-235`, whose blob at the introducing commit is `7dd245bcbd5ed786c76035ea4643bae04dda7d81` (`blob 7dd245bcbd5ed786c76035ea4643bae04dda7d81`; `08-bmcp-protocol/protocol-index.md:221-235`).

The root Chinese file's pre-completion blob, at 320 lines, is `f47525d5d92fb60c439e34280630466f64088d01`; its post-completion blob, at 335 lines, is `176ceb4913fa43040205cc77d731c835fddce77f` (`blob f47525d5d92fb60c439e34280630466f64088d01`; `blob 176ceb4913fa43040205cc77d731c835fddce77f`).

After completion, the root Chinese file and the `docs/zh-CN` mirror have identical bodies line by line; their only difference is the two-line `bilingual_counterpart` front matter block (`blob 176ceb4913fa43040205cc77d731c835fddce77f`; `blob c6fdaf62a1dad55b4db19dadaf2da7270a5a3897`).

### 6.7 Disposition

The `UNSUPPORTED IN-REPOSITORY` conclusion is supported by two contrary statements on `origin/main`: `ARCHITECTURE_ROADMAP.md:11` describes the work as being “into the `1.2.17` candidate baseline”; `04-memory-compiler/phase-3.8.7-e-1.2.17-producer-registration-highwater-convergence.md:22` states `Owner approval not obtained; implementation not verified.` (`commit 9c97bcc4ba424b5b7831c6e8b27b4f5bc671acec`; `ARCHITECTURE_ROADMAP.md:11`; `04-memory-compiler/phase-3.8.7-e-1.2.17-producer-registration-highwater-convergence.md:22`).

This conclusion concerns whether an in-repository decision record supports the claim. It is independent of the external-file chronology: the chronology affects whether the current on-disk text can establish what the citing commits relied upon, not whether `origin/main` contains an in-repository decision record (`D:\code\opencode-supervisor\EVIDENCE_OWNER_RULING_20261201.md`; `commit 9c97bcc4ba424b5b7831c6e8b27b4f5bc671acec`; `ARCHITECTURE_ROADMAP.md:11`; `04-memory-compiler/phase-3.8.7-e-1.2.17-producer-registration-highwater-convergence.md:22`).

The disposition is registration only: the Phase 1 segment must either be supported by an in-repository decision record or be returned to CANDIDATE wording; this lane records the evidence and does not alter another contributor's text (`commit 779d3b51b1`; `commit 9c97bcc4ba424b5b7831c6e8b27b4f5bc671acec`).

**Verdict: UNSUPPORTED IN-REPOSITORY**
