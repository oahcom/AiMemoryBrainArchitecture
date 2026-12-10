Role: Canonical memory store specification remediation and governance evidence registration for oahcom/AiMemoryBrainArchitecture (target base: release/2026-12-09).

Task (Issue #3194 / PR #3192 / Work Item AID-2027-096):
1. Eliminate the single residual Owner D P1 D-01 risk across `03-memory-brain/canonical-memory-store.md` (L131), `docs/en/03-memory-brain/canonical-memory-store.md` (L131), and `docs/zh-CN/03-memory-brain/canonical-memory-store.md` (L123).
2. Convert the residual `MUST fail closed` sentence in §9's backup-retention-ceiling bullet into a purely informative cross-reference stating that unknown, unbounded, or unattested backup retention ceilings are governed solely by Owner I's fail-closed quarantine policy in `09-security-governance/forget-anti-rollback-recovery-addendum.md` (not a D-issued normative requirement).
3. Preserve exact bilingual `MUST` / `MUST NOT` parity across all three files (`MUST_ALL=15`, `MUST_NOT=8`, `MUST_ONLY=7`) and valid canonical source revision pins.
4. Register authoritative Work Item `AID-2027-096` using its `manifest.yaml`, `prompt-v1.md`, and `session-evidence.md`; do not edit the shared `14-ai-development/work-items/INDEX.md` for independent manifest-backed registration, and make zero changes to `crates/**`.
