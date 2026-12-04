---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-03"
      last_verification_note: null
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---
你是本仓库的实现权威。请给出**最小回滚补丁**（只输出补丁，不要解释性长文）。

# 背景
仓库 oahcom/AiMemoryBrainArchitecture，分支 main，文件 crates/memory-context/src/orthogonal/cache_policy.rs。
OD-03（2026-12-02 18:10）批准 `CachePolicy::default() == Balanced`。PR #2524（commit 8a52a1c4）把默认值改成 HighCache，并同步改了 3 处测试字面量；该 PR 同时加入的 secure_delete=ON 属于已批准的另一半，必须原样保留。

# 当前 main 的相关代码（逐字）
```rust
//! 文件头第 5 行已写：Balanced is the default policy.

impl Default for CachePolicy {
    /// Returns HighCache as the default cache policy.
    fn default() -> Self {
        Self::HighCache
    }
}
```

```rust
    #[test]
    fn high_cache_is_the_default_cache_policy() {
        assert_eq!(CachePolicy::default(), CachePolicy::HighCache);
    }
```

```rust
        assert_eq!(config.cache_policy, CachePolicy::HighCache);
```

`OrthogonalConfig` 字段文档第 162 行已是 `/// Default: Balanced.`（与 #2524 前一致，未被改动）。

# 任务
1. 输出把默认值回滚为 Balanced 的最小补丁：`impl Default` 的文档注释与函数体、上述 2 个测试块（测试函数名也恢复为 `balanced_is_the_default_cache_policy`）。
2. 明确 `cache_policy.rs:162` 的 `/// Default: Balanced.` 是否保持原样（应保持）。
3. 不得触碰 crates/memory-storage-sqlite/** 任何一行。
4. 输出格式：一个 ```diff 代码块，标准 unified diff（a/ b/ 路径相对仓库根），只包含上述文件；行数最少。

# 已达到的红证据（供你确认断言方向）
干净 main 上集成断言 `CachePolicy::default() == CachePolicy::Balanced` 失败：exit 101，实际值 HighCache。
