# Prompt Snapshot (v1) — Issue #4100

Resolve `oahcom/AiMemoryBrainArchitecture` Issue `#4100` (`spec(memory-compiler): clarify NFC/NFD coordinate basis for span_start_byte/span_end_byte in canonical_candidate_digest`) targeting `release/2026-12-13`:

1. Read Issue `#4100` in full and inspect `04-memory-compiler/candidate-serialization-profile-and-validation-report-contract.md` plus its `docs/en/` and `docs/zh-CN/` mirrors.
2. Explicitly and unambiguously define the NFC/NFD coordinate basis for `span_start_byte`/`span_end_byte` in `canonical_candidate_digest` and `@order: canonical-set` (around L64/L65/L74/L76) without contradicting upstream contracts.
3. Expand `GATE-CM-SER-02` (around L135) to cover span-bearing `CandidateEnvelope` inputs (NFC vs NFD byte-length difference + fail-closed `DIGEST_OR_SPAN_MISMATCH` negative cases).
4. Keep canonical doc + `docs/en/` + `docs/zh-CN/` mirrors 100% semantically aligned and update `Source revision` / `源版本` blob SHA metadata.
5. Run local governance checks, push feature branch `docs/issue-4100-canonical-span-basis`, and open a PR targeting `release/2026-12-13` with `Refs #4100` and valid Session Evidence.
