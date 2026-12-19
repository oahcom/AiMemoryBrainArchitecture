# Work Item Prompt — AID-2027-158 (Issue #3407 / SEC14-04)

Deliver a Stage 1 pure-architecture normative specification for Issue #3407 (`[Security][SEC14-04]`) in domain `09-security-governance` (umbrella `#1872`), targeting `release/2026-12-10` with strictly 6 exclusive new files and zero baseline or runtime code edits:

1. Define `ScopedProjectionEnvelope` (`effective_scope = AuthoritativePrincipalScopes ∩ RequestedScopeSelector`, `is_canonical: false`, opaque `projection_id`, `projection_digest`, `items[]`, optional `next_cursor`) and ban `memory_version_id`, canonical `content_digest`, `total_count`, `filtered_count`, `redacted_count`, and `hidden_ref_count`.
2. Specify the domain-separated RFC 8785 JCS `projection_digest` formula (`"sha256:" || hex(SHA256("aimba:scoped-proj:v1\n" || JCS(authorized_subset)))`) with pre-serialization pruning and lexicographical sorting of `entity_refs`, `relation_refs`, `source_refs`, and `provenance_refs`.
3. Specify pre-emission filtering, the non-terminal full-page invariant (`len(items) == page_size`), and stateless fixed-length padded AEAD `next_cursor` bound to AAD `(tenant_id, principal_id, effective_scope_hash, query_fingerprint, key_epoch)`.
4. Specify uniform `404` / empty-list response shapes (CWE-204), Welch's `|t| < 4.5` timing bound (CWE-208), BudgetLeak MIA ROC AUC `<= 0.52`, Fail-Closed state machine, and red-team gates `GATE-SEC-PROJ-01..06`.
5. Maintain exact 1:1:1 RFC 2119 parity (`MUST NOT`, never `MUST NEVER`) across Root, EN, and ZH-CN mirrors pinned to the 40-char root blob SHA.
