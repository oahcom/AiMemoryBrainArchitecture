# Module to Documentation Layer Mapping

- Document ID: ARCH-MODULE-DOC-MAP-001
- Version: 1.0
- Status: DECIDED
- English counterpart of: MODULE_DOC_MAP.md

## 1. Purpose and Conclusion

**Conclusion: The repository's fourteen crates and fourteen documentation layers currently form a one-to-one 14↔14 bijection.**

This document is the P4 documentation-layer-to-code-module mapping registry (§A.6).

Its purposes are to:

- Eliminate documentation ghosts with no code ownership.
- Eliminate orphan code with no documentation ownership.
- Establish the forward mapping from crates to documentation layers.
- Establish the reverse mapping from documentation layers to crates.
- Provide CI with executable bidirectional consistency checks.

This mapping is based on the crates and documentation directories that actually exist in the repository.

The top-level numbered directories are the canonical documentation.

`docs/en/<layer>/` and `docs/zh-CN/<layer>/` are bilingual mirrors.

`12-testing-and-acceptance` is a special case: this directory does not exist at the repository root. The currently existing path is `docs/zh-CN/12-testing-and-acceptance`.

This special path is still included in the fourteen-layer mapping.

This document establishes a one-to-one mapping between fourteen Rust crates and fourteen documentation layers. It prevents documentation layers without code ownership and code crates without documentation ownership. The canonical numbered directories and the existing mirrored testing documentation path are treated according to their actual repository locations.

## 2. Bijection Table

| # | Documentation Layer Directory | Documentation Root Path | Hosting Crate | Crate Responsibility | Documentation Responsibility | Bidirectional Status |
|---:|---|---|---|---|---|---|
| 1 | `00-governance` | `00-governance` | `memory-authorization` | Authorization and permission policies | Governance rules and authorization constraints | DECIDED |
| 2 | `01-system-architecture` | `01-system-architecture` | `bmcp-server` | BMCP service hosting | System architecture and service boundaries | DECIDED |
| 3 | `02-domain-model` | `02-domain-model` | `memory-domain` | Domain types and domain entities | Domain models and conceptual constraints | DECIDED |
| 4 | `03-memory-brain` | `03-memory-brain` | `memory-store` | Memory Store hosting | Core Memory Brain concepts and overall organization | DECIDED |
| 5 | `04-memory-compiler` | `04-memory-compiler` | `memory-compiler` | Compiler-stage processing | Compilation workflow and compiler constraints | DECIDED |
| 6 | `05-memory-runtime` | `05-memory-runtime` | `memory-runtime` | Runtime processing | Runtime behavior and runtime constraints | DECIDED |
| 7 | `06-memory-context` | `06-memory-context` | `memory-context` | Context management and delivery lifecycle | Context model and context-delivery constraints | DECIDED |
| 8 | `07-agent-integration` | `07-agent-integration` | `agent-integration` | Agent integration | Agent onboarding and integration boundaries | DECIDED |
| 9 | `08-bmcp-protocol` | `08-bmcp-protocol` | `bmcp-protocol` | BMCP protocol types and contracts | Protocol structure and protocol constraints | DECIDED |
| 10 | `09-security-governance` | `09-security-governance` | `memory-storage` | Memory Storage hosting | Security governance and storage-access constraints | DECIDED |
| 11 | `10-storage-consistency` | `10-storage-consistency` | `memory-storage-sqlite` | SQLite storage implementation | Physical storage consistency and persistence constraints | TO_VALIDATE |
| 12 | `12-testing-and-acceptance` | `docs/zh-CN/12-testing-and-acceptance` | `brain-cli` | Command-line entry point | Testing and acceptance specifications | TO_VALIDATE |
| 13 | `13-engineering-decisions` | `13-engineering-decisions` | `memory-event-store` | Event Store hosting | Engineering decisions and technical rulings | DECIDED |
| 14 | `14-ai-development` | `14-ai-development` | `memory-event-store-sqlite` | SQLite Event Store implementation | AI development governance and engineering execution constraints | DECIDED |

The table contains exactly fourteen rows. Each crate appears once and each documentation root appears once. `TO_VALIDATE` records known documentation completeness or path-layout gaps; it does not invalidate the structural 14-to-14 mapping.

## 3. Ownership of Three Ghost Modules

The following three logical modules are all hosted internally by `memory-runtime`:

| Logical Module | Ownership |
|---|---|
| `Memory Lifecycle Manager` | `memory-runtime` |
| `Activation Policy Engine` | `memory-runtime` |
| `Retrieval Engine` | `memory-runtime` |

These three names do not authorize the creation of additional crates.

MUST NOT:

- Create a crate for `Memory Lifecycle Manager`.
- Create a crate for `Activation Policy Engine`.
- Create a crate for `Retrieval Engine`.
- Incorrectly register the three logical modules as independent hosting crates.

These logical modules may be described independently at the documentation level, but their code ownership is unified under `memory-runtime`.

`Memory Lifecycle Manager`, `Activation Policy Engine`, and `Retrieval Engine` are internal responsibilities of `memory-runtime`. They do not authorize new crates. Their documentation may describe separate logical responsibilities, but their code ownership remains within `memory-runtime`.

## 4. Mapping Criteria

### 4.1 Mapped

A crate or documentation layer is considered mapped only when all of the following conditions are met:

1. The crate appears in the bijection table.
2. The corresponding documentation root path exists.
3. The documentation root path is a directory.
4. There is exactly one mapping relationship between the crate and the documentation layer.

Writing a name in the table alone does not mean that the actual path exists.

A mapping is valid only when the crate appears in the table, its documentation root exists as a directory, and the relationship is unique.

### 4.2 Documentation Ghost

Any of the following conditions constitutes a documentation ghost:

- The documentation layer points to a nonexistent path.
- The documentation layer points to a path that is not a directory.
- The documentation layer has no corresponding crate.
- The documentation layer duplicates a crate mapping from another row.

A documentation directory that exists but is an empty shell is also a documentation ghost or documentation-integrity gap requiring governance.

The existence of a directory does not mean its documentation content is complete.

### 4.3 Orphan Crate

Any of the following conditions constitutes an orphan crate:

- The crate does not appear in the bijection table.
- The crate does not have a unique documentation-layer assignment.
- The crate is incorrectly merged into the same mapping row as another crate.

A documentation ghost is a missing, non-directory, unowned, duplicated, or empty-shell documentation layer. An orphan crate is a crate without exactly one documentation-layer mapping.

## 5. Known Gaps

The following gaps must be recorded truthfully and must not be concealed by the bijection determination.

### 5.1 `10-storage-consistency` Documentation Gap

Currently, `10-storage-consistency` contains only one document:

`storage-physical-consistency-contract.md`

Of the four P0 storage documents required by §A.6, the other three have not yet been written to disk.

Status:

`TO_VALIDATE`

This is a documentation-completeness gap. It does not change the one-to-one mapping between this documentation layer and `memory-storage-sqlite`.

### 5.2 `12-testing-and-acceptance` Path Gap

The following directory does not exist at the repository root:

`12-testing-and-acceptance`

The path that currently exists is:

`docs/zh-CN/12-testing-and-acceptance`

There is also an English mirror:

`docs/en/12-testing-and-acceptance`

This mapping uses the actual existing Chinese path:

`docs/zh-CN/12-testing-and-acceptance`

Status:

`TO_VALIDATE`

Do not put a nonexistent root-level directory in the documentation-root-path column.

### 5.3 Bijection Conclusion

The two gaps above must continue to be recorded, but they do not affect the current 14↔14 bijection determination:

- The number of crates is 14.
- The number of documentation layers is 14.
- Each crate appears exactly once.
- Each documentation root path appears exactly once.
- All mapped paths must pass the actual directory-existence check.

The storage documentation is incomplete: only `storage-physical-consistency-contract.md` exists in `10-storage-consistency`, while three of the four required P0 storage documents have not been written. The testing documentation root also remains under `docs/zh-CN/12-testing-and-acceptance`, not at the repository root. Both are `TO_VALIDATE` gaps and do not invalidate the structural bijection.

## 6. Validation

Unified validation script:

`scripts/ci/check_module_doc_map.py`

Execution:

```bash
python scripts/ci/check_module_doc_map.py
```

Ubuntu:

```bash
python3 scripts/ci/check_module_doc_map.py
```

The script checks four things:

1. `crates/<name>/Cargo.toml` must exist for every mapped crate.
2. Every mapped documentation root path must exist and be a directory.
3. The crate set and documentation-layer set must form a bijection: no duplicates, no omissions, row-by-row pairing, and equal set sizes.
4. The number of table rows must equal the number of actual directories under `crates/*` that contain `Cargo.toml`.

### 6.1 Exit Codes

| Exit Code | Meaning |
|---:|---|
| 0 | All checks passed |
| 1 | Mapping violations detected |
| 2 | Input is missing or cannot be parsed |

### 6.2 Output Contract

Each check must output:

- `PASS <check-id> <detail>`
- `FAIL <check-id> <detail>`

Final output:

```text
RESULT: PASS (N rows, N crates, N doc roots)
```

or:

```text
RESULT: FAIL (k problems)
```

Here, N is the actual count, and k is the number of problems found.

The CI script validates crate manifests, documentation-root directories, row-by-row bijection, and total row count against actual workspace crate directories. Exit code 0 means PASS, 1 means mapping violations, and 2 means missing or unparseable inputs.

## 7. Change Rules

The following changes must be accompanied by updates to this document and the validation result:

- Adding a crate.
- Removing a crate.
- Adding a documentation layer.
- Removing a documentation layer.
- Moving a documentation root path.
- Changing a crate's documentation ownership.
- Changing the hosting crate of a documentation layer.

Adding a crate or documentation layer requires updating this table in the same change.

Do not merge a crate or documentation layer first and fill in the mapping in a subsequent change.

Every mapping change must satisfy the following:

1. Update the bijection table in this document.
2. Preserve the one-to-one relationship between crates and documentation layers.
3. Confirm that the documentation root path exists.
4. Run `scripts/ci/check_module_doc_map.py`.
5. Confirm that the validation exit code is 0.

If this table is not updated together with the change, or validation fails, the gate must FAIL.

Any addition, removal, relocation, or reassignment of a crate or documentation layer requires updating this table in the same change. The mapping checker must pass before the change can be accepted.

## 8. Status Definitions

| Status | Meaning |
|---|---|
| `DECIDED` | The mapping relationship has been determined |
| `TO_VALIDATE` | A documentation-completeness or path-layout gap remains to be validated |
| `OPEN` | The mapping has not yet been determined |

The structural mapping in this document is DECIDED.

The documentation completeness of `10-storage-consistency` and the path layout of `12-testing-and-acceptance` remain TO_VALIDATE.

Do not interpret a structural bijection PASS as meaning that all documentation content has been completed.
