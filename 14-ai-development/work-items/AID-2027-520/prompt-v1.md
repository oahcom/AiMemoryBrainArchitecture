# Executed Prompt Snapshot (AID-2027-520)

Deliver a zero-collision Pure-Arch PR targeting `release/2026-12-10` for Issue #3250 (Memory Compiler deduplication SSOT and partition isolation) and Issue #3287 (CM11-04 attention-degradation budget and metacognitive `Abstained` contract).

Requirements:
1. Create standalone contract specifications under `04-memory-compiler/` and `06-memory-context/` with synchronized `docs/en/` and `docs/zh-CN/` mirrors.
2. Do not modify any in-flight PR locked files, shared overviews/indexes, `data-flows.md`, `decision-register.md`, `architecture-invariants.md`, or `crates/**`.
3. Strictly preserve the 24 existing architecture invariants (I-01 through I-24) with zero new invariants beyond `I-01..I-24`.
4. Maintain 1:1:1 RFC 2119 keyword parity and exact `Source revision` / `源版本` root blob pointers.
5. Allocate unclaimed `AID-2027-520`, bind `pull_request` in `manifest.yaml`, and pass all local governance validators and `session_evidence.validate`.
