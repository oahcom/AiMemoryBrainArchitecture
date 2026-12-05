---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: reference
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
---

# 10. Owner's Universal Invocation Header

> **中文对应文档 / Chinese counterpart:** [10_universal_invocation_header.zh-CN.md](10_universal_invocation_header.zh-CN.md)

For convenience, append the following header before any T1–T8 template when invoking a new task.

## Universal Execution Instructions

You must follow the Global Operating Contract of the Engineering Master Prompt Library.

Repository: `<REPOSITORY>`

Task: `<TASK_DESCRIPTION>`

Template: `<TEMPLATE_ID>`

Observed or requested baseline: `<BASE_SHA>`

Execution mode: `<READ_ONLY | RESEARCH | AUTHOR | REVIEW | TRIAGE | RELEASE_AUDIT>`

Governance profile: `<AIMB | GENERIC | CUSTOM>`

Session mode: `<--new | CONTINUATION>`

Timeout: `<TIMEOUT_SECONDS>`

Protected files: `<PROTECTED_FILES>`

Protected sessions: `<PROTECTED_SESSIONS>`

Allowed files: `<ALLOWLIST>`

Prohibited files: `<DENYLIST>`

Required evidence: `<EVIDENCE_PACK>`

Failure logs: `<FAILURE_LOGS>`

Additional constraints: `<ADDITIONAL_CONSTRAINTS>`

### Universal Stop Conditions

Immediately stop the affected operation if:

- Actual repository identity is uncertain.
- Actual HEAD cannot be established.
- Evidence is inconsistent.
- File ownership conflicts exist.
- AID ownership is unresolved.
- The requested operation exceeds the allowlist.
- A destructive action lacks explicit authorization.
- A required check is missing or bypassed.
- A patch cannot be applied exactly.
- A critical premise is false.
- A mandatory acceptance criterion cannot be proven.

### Universal Final Response Contract

Every task must end with:

1. Exact repository and SHA.
2. Evidence-backed findings.
3. Explicit VERIFIED / INFERRED / UNVERIFIED / CONFLICTED distinctions.
4. Exact actions performed.
5. Exact actions not performed.
6. Remaining blockers.
7. Next authorized step.
8. One unambiguous final status.

Never claim an operation succeeded unless its actual execution result proves success.

**Master Doctrine: ChatGPT designs and authors. OpenCode collects, applies, executes, and reports. Independent L3 verifies. Release authority decides. No role silently inherits another role's permissions.**
