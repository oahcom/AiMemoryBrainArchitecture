# Prompt Snapshot — AID-2027-216 (Issues #3113, #3151)

- Task: Deliver a 100% zero-collision Pure-Arch PR targeting `release/2026-12-10` on `oachom-local` closing Open P1 Issues `#3113` (SSOT single-writer & bilingual drift elimination) and `#3151` (Model-First CALM/LikeC4 metamodel, Alloy 6 / Quint Connect locked-invariant verification, Rust SQLite WAL DST via `orbitinghail/sqlite-plugin` + `tokio-rs/turmoil`, and five anti-cheating CI hard gates).
- Constraints:
  1. Zero edits to `crates/**`, shared registry/index files, or any open-PR-locked files; author standalone new canonical contracts under `00-governance/` and `01-system-architecture/` plus `docs/{en,zh-CN}/` mirrors.
  2. Strictly preserve the existing 24 invariants (`I-01`..`I-24`) with zero new top-level invariants beyond `I-01..I-24`.
  3. Maintain 1:1:1 heading tree and RFC 2119 modal parity across Root/EN/ZH and exact 40-hex `Source revision` / `源版本` blob SHA pointers.
  4. Pass all local CI gates (`check_line_endings.py`, `check_fence_issuer.py`, `check_bilingual_docs.py`, `check_repository_hygiene.py`, `check_source_revision_pointers.py`, `check_document_management.py --require-changed origin/release/2026-12-10`, `pure_arch_policy`, and `scripts.governance.session_evidence.validate`).
