```markdown
# Prompt v1 — PR #2860 DOMAIN-REALITY-001-B successor decision package

P0 mandatory tool-discovery reminder:

Inspect `ALL_TOOLS` before acting. Discover and directly use the mounted
GitHub MCP, remote VM/Node MCP, and session orchestration MCP; tool namespaces
vary by account. Do not assume tools are unavailable. Read the live repository
state, exact PR diff, CI checks/logs, and relevant Issue/PR discussion. Never
fabricate inspection results.

## Objective

Produce a documentation-only successor decision package for
`DOMAIN-REALITY-001-B` in `oahcom/AiMemoryBrainArchitecture`, for PR #2860.
The target is the PR head
`f7d18e47496910606488c77a8ce773b1beab6cf8`, based on `main` at
`40afc35eb83761aa0f64dac893198bb064542a49`.

## Scope

Create exactly three canonical documents and their six bilingual mirrors:

- `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/cross-owner-domain-semantics-matrix.md`
- `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-semantics-conflict-register-successor.md`
- `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr-successor.md`
- matching paths under `docs/en/` and `docs/zh-CN/`.

Cover the nine owners B, D, E, F, G, H, I, Storage, and A. Preserve the
frozen archive under DM-14; add successor records rather than rewriting
frozen records. Keep unresolved decisions explicitly unresolved. Candidate
identity criteria are proposals, not approved ADR decisions. Preserve
conflict-register history and do not mark conflicts resolved without evidence
and authority.

## Hard boundaries

- Documentation only: do not change executable code, schemas, DDL,
  migrations, tests, CI/workflows, scripts, `.github`, governance policy, or
  crates.
- Do not edit frozen/archive files.
- Do not invent Owner decisions, approvals, provenance, issue references,
  test results, or acceptance.
- Keep source/mirror metadata reciprocal and bilingual semantics aligned.
  Do not claim machine proof of translation parity unless actually checked.
- Do not edit the work-item index by hand; it is generated.

## Required verification

Inspect the exact PR head and changed-file list. Run or retrieve evidence for
bilingual documentation checks, incremental document-management checks,
line-ending checks, and all required CI contexts. Distinguish current
successful checks from unrelated baseline failures and failed canary/self-tests.
Record exact commands, outcomes, and limitations; do not claim a check passed
unless output supports it.

## Exit conditions

The package is complete only when the three canonical documents and six
mirrors exist, all nine owners are covered, frozen files and
non-documentation paths are untouched, metadata/mirror links are coherent,
conflicts and ADR status are not overstated, and verification evidence is
recorded. Report remaining blockers plainly. Do not modify files outside the
stated scope. Do not claim merge readiness or governance approval merely
because documentation checks pass.
```
