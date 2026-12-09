Role: Worker architect for the security-governance domain of oahcom/AiMemoryBrainArchitecture.

Task: deliver three independent, bilingual, pure-architecture candidate contracts for Issues #3229, #3220 (A1), and Issue 3149. Base: release/2026-12-09 at defe85172ef9e95e6fb525b3d023ea0a6f6c3924. Branch: docs/09-security-p0-3229-3220-3149.

Hard constraints: create exactly nine new architecture documents (three root files and matching docs/en and docs/zh-CN mirrors) plus these three work-item evidence files only. Do not edit any existing file, crates/**, scripts/ci/**, .github/**, or 14-ai-development/work-items/INDEX.md. Preserve zero overlap with PR #3181, #3237, and #3054. Every Markdown file must remain below 1,000 lines. Mark all runtime/implementation tests NOT RUN and rust-impl-out-of-scope.

Contract A (#3229): Phase 1 strictly stateless per request; state UNBOUND -> VALIDATED | REJECTED. Decision Cache and Decision Lease are CANDIDATE (Phase 2); no implicit cache, offline lease, stale fallback, or degraded allow. Include fail-closed errors, negative matrix, A1/A3 alignment, and exact post-merge wiring anchors in the three predecessor documents.

Contract B (#3220 A1): record verified source pointers: authority.rs:220-246,307-325; authoritative_fence.rs:58-68; issuer_trust.rs:13-26,42-45,71-109; evidence.rs:55-96; restore_gate.rs:70-90. Do not cite forget_domains.rs or forget_exception_authority_binding. Specify RFC 8785 JCS UTF-16 code-unit sorting, framing AIMBA-SIGNED-PAYLOAD || 0x00 || u32_be(len(hdr)) || hdr || u64_be(len(payload)) || payload, UTF-16 ordering vector, D/I proof JSON plus VM-computed SHA-256, separate d_fence_generation/i_permission_epoch/d_commit_cursor, persistent nonce deduplication, rotation grace restricted to historical replay, revocation precedence, time bounds, offline revocation convergence, and monotonic trust_root_version. Include all negative cases.

Contract C (Issue 3149): specify five write defenses (CaMeL P-LLM/Q-LLM, FIDES taint, Nous source-capped Bayesian trust/decay, HAIMEDA + A-MemGuard pre-commit, DriftGuard causal attribution/MVCC rollback), three retrieval side-channel defenses (request coalescing and acl_epoch, Scope-before-Candidate constant budget, HNSW ghost-vector erasure with epoch keys/ECDSA evidence), MemoryEnvelope and RequestCoalescingKey, negative matrix, PR #3181 and Issue #3098 wiring.

Metadata: Draft / Unverified / Non-Canonical / Informative, Owner confirmation pending, bilingual counterpart pointers. Preserve exact root/EN/ZH title, heading, status and table-column parity.

Work item: AID-2027-105, implementing_ai_session 6b194938-2cb8-83e8-8963-859471dad407, review.status PENDING. The official claim was atomically created against Issue #3229. PR body must say BILINGUAL-MANIFEST: COMPLETE, include work-item traceability and post-merge wiring. Refs #3229, #3220, #1872; mention Issue 3149 in prose only, without making it a policy-effective issue reference.
