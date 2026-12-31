# Prompt v1 — Track Fix-C: Remove `crates/` Architecture-Authority Residue & Sync Bilingual Mirrors

Audit `origin/release/2026-12-12` across `00-governance/` through `12-testing-and-acceptance/` (focusing on `05-memory-runtime/runtime-overview.md` and `09-security-governance/security-and-identity-overview.md`, plus any other remaining statements violating PureArch `#2633`/`#2857`/`#3043` by treating `crates/` as architecture authority).

Requirements:
- Ground Phase 1 `ActorRef` / `ScopeRef` and monotonic `PermissionEpoch` / authorization authority strictly in `02-domain-model/` and `09-security-governance/` per `01-system-architecture/system-boundaries.md` §3.5, explicitly stating that `crates/memory-domain` and `crates/memory-authorization` are non-normative reference implementations with zero architecture authority.
- Keep `docs/en/` and `docs/zh-CN/` bilingual mirrors strictly symmetric (1:1 parity) and synchronize `Source revision` / `源版本` Git blob SHA pointers.
- Do not modify `crates/**`, `*.rs`, `Cargo.*`, or `14-ai-development/work-items/INDEX.md`.
- Verify `python3 scripts/check_source_revision_pointers.py` exits `0` (`STALE=0`, `BAD=0`) and repository hygiene / pure-arch guard unit tests pass.
