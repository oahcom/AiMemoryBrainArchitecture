---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verification_note: "Prompt authored in this ChatGPT response; executor must verify committed LF-normalized bytes and Git blob identity."
    usage_status: Active
    modification_status: Unmodified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Task: repair the two red required checks on main

Repository: `oahcom/AiMemoryBrainArchitecture`.

Repair the manifest schema failure introduced by AID-2026-550 by adding the four required top-level manifest blocks (`scope`, `evidence`, `documentation`, and `implementation`) without modifying `prompt-v1.md` or changing any existing prompt digest, Git blob SHA, or byte-count pin.

Repair the red-required-merges audit by correcting the historical effective intervals in `scripts/ci/config/main-required-contexts.json`. The three reported merge-group coverage failures belong to merges at 2026-11-30T16:30:16Z, 16:34:28Z, and 17:30:34Z. Repository protection-fingerprint observations show 19 contexts at 2026-11-30T19:03Z, 22 at 20:52Z, and 23 at 2026-12-01T05:25Z. Preserve the current live 23-context set in exactly one open-ended inventory entry. Use historical closed intervals to prevent later-added contexts from being retroactively required. Do not add the three findings to the shrink-only red-required-merges baseline.

Do not change `check_red_required_merges.py` or its decision logic. Do not change the prompt-to-commit trace ratchet. Keep the inventory's latest open interval exactly equal to the live branch-protection context set. Ensure no interval overlaps and every merge timestamp maps to exactly one interval.

Validate the schema checker, documentation-link checker, required-context drift checker, and red-required-merges checker. Include a negative control demonstrating that restoring the incorrect all-23-context historical interval reproduces the three red findings, while the corrected segmented inventory excludes them.
