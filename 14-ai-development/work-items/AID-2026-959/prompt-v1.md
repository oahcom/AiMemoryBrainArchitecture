# 任务：紧急修复 main 不能编译（memory-store 依赖被删 + 新增 evidence.rs 的顺序冲突）

你是本仓架构负责人。下面是实测事实，不要重新怀疑，也不要问澄清问题：直接给出**一条**可落地的实现方案与完整补丁。

## 环境
- 仓库 AiMemoryBrainArchitecture，Rust edition 2021，workspace，Windows + PowerShell（无 WSL）。
- HEAD = origin/main = aaf032fe32c813d3573de0463eec730141798399
- 目标：恢复 main 能编译，同时**不把 #2274 刚清掉的 layering 违规装回去**。

## 实测编译失败（cargo check -p memory-store --all-targets）
```
error[E0433]: cannot find module or crate `memory_authorization` in this scope
 --> crates\memory-store\src\evidence.rs:1:5
1 | use memory_authorization::forget_fence::{
  |     ^^^^^^^^^^^^^^^^^^^^ use of unresolved module or unlinked crate `memory_authorization`

error[E0432]: unresolved import `memory_authorization`
 --> crates\memory-store\src\evidence.rs:4:5
4 | use memory_authorization::{
  |     ^^^^^^^^^^^^^^^^^^^^ use of unresolved module or unlinked crate `memory_authorization`

error[E0433]: cannot find module or crate `memory_authorization` in this scope
   --> crates\memory-store\src\evidence.rs:256:25
256 |         let requested = memory_authorization::ScopeSet::new(scopes.to_vec())
    |                         ^^^^^^^^^^^^^^^^^^^^ use of unresolved module or unlinked crate `memory_authorization`

error: could not compile `memory-store` (lib) due to 3 previous errors
```

## 根因（两条 lane 顺序冲突，不是笔误）
1. `30b1ef5fbf refactor(deps): drop A7/A8 layering violations per V3 DAG (#2274)`（12-02 20:05）删除了 `crates/memory-store/Cargo.toml` 里的 `memory-authorization` 依赖、删除了 `crates/memory-store/src/authorized.rs` 及其 lib.rs 导出、并从 `scripts/ci/crate_layers.json` 的 `baseline.declared_normal_edges` 里删掉了 `memory-store -> memory-authorization`。
2. `105c30a779 feat(rt04): add non-forgeable evidence contracts and 7-dimension verified-read binding (#2290)`（12-02 20:00，**合并更早但分支基于旧基线**）新增了 `crates/memory-store/src/evidence.rs`（599 行，`use memory_authorization::...`），并在 `memory-store/Cargo.toml` 末尾追加了 `[features] default=[] test-fixtures=[]`。

#2274 的实际 diff（memory-store 相关部分）：
```diff
crates/memory-store/Cargo.toml
@@ -9,7 +9,6 @@ publish = false
-memory-authorization = { path = "../memory-authorization" }
 
 [dev-dependencies]
 memory-storage-sqlite = { path = "../memory-storage-sqlite" }
crates/memory-store/src/lib.rs
@@ -1,11 +1,6 @@
-pub mod authorized;
-pub use authorized::{
-    AuthorizationContext, AuthorizedMemoryStore, AuthorizedOutcome, AuthorizedStoreError,
-};
-
 use memory_domain::{Memory, MemoryVersion, OpaqueId, ScopeRef};
 
 pub mod composition;
scripts/ci/crate_layers.json
@@ -230,10 +230,6 @@
-      },
-      {
-        "from": "memory-store",
-        "to": "memory-authorization"
         }
       ],
```
#2290 对 memory-store/Cargo.toml 只加了 features 块（依赖行当时已由 #2237 引入）。

## 关键门禁事实（scripts/ci/check_crate_layering.py + crate_layers.json）
- 分层：L0=[memory-domain]；L1=[memory-storage, memory-event-store, memory-authorization, bmcp-protocol]；L2=[memory-storage-sqlite, memory-context]；L3=[memory-event-store-sqlite, memory-store, agent-integration]；L4=[memory-runtime, memory-compiler, brain-cli, bmcp-server]。
- 规则只禁止**向上**依赖（L1→L2/L3/L4、L2→L3/L4、L3→L4 等），以及 DEP-PORT-01/02、DEP-ADAPTER-01/02 点对规则。**L3(memory-store) → L1(memory-authorization) 本身不违反任何 layer 规则**。
- 但门禁还有 `baseline.declared_normal_edges` **精确白名单**：现状 normal 边集合与白名单必须完全相等，多一条 → `[BASELINE_DRIFT] UNEXPECTED_NORMAL_EDGES` → RESULT: FAIL。当前白名单中 memory-store 只有三条出边：`memory-store->memory-domain`、`memory-store->memory-event-store`、`memory-store->memory-storage`。所以「把依赖加回去」会立刻让 layering 门禁红，必须同步改白名单（= 改架构基线，需要单独审阅）。
- 门禁按 `default` 和 `all-features` 两套 feature 集各跑一遍。

## 相关 crate 依赖现状（证明没有现成可用的中间层 re-export）

```toml
# crates/memory-store/Cargo.toml
[package]
name = "memory-store"
version = "0.1.0"
edition = "2021"
license = "UNLICENSED"
publish = false

[dependencies]
memory-domain = { path = "../memory-domain" }
memory-storage = { path = "../memory-storage" }
memory-event-store = { path = "../memory-event-store" }

[dev-dependencies]
memory-storage-sqlite = { path = "../memory-storage-sqlite" }
memory-event-store-sqlite = { path = "../memory-event-store-sqlite" }

[features]
default = []
test-fixtures = []
```

```toml
# crates/memory-runtime/Cargo.toml
[package]
name = "memory-runtime"
version = "0.1.0"
edition = "2021"

[dependencies]
memory-authorization = { path = "../memory-authorization" }
memory-store = { path = "../memory-store" }

[dev-dependencies]
memory-authorization = { path = "../memory-authorization", features = ["test-fixtures"] }
memory-store = { path = "../memory-store", features = ["test-fixtures"] }
memory-domain = { path = "../memory-domain" }
```

```toml
# crates/memory-domain/Cargo.toml
[package]
name = "memory-domain"
version = "0.1.0"
edition = "2021"
license = "UNLICENSED"
publish = false

[dependencies]
serde = { version = "1", features = ["derive"] }

[dev-dependencies]
serde_json = "1"
```

```toml
# crates/memory-storage/Cargo.toml
[package]
name = "memory-storage"
version = "0.1.0"
edition = "2021"
license = "UNLICENSED"
publish = false

[dependencies]
memory-domain = { path = "../memory-domain" }
serde = { version = "1", features = ["derive"] }
```

```toml
# crates/memory-event-store/Cargo.toml
[package]
name = "memory-event-store"
version = "0.1.0"
edition = "2021"
license = "UNLICENSED"
publish = false

[dependencies]
memory-domain = { path = "../memory-domain" }

serde = { version = "1", features = ["derive"] }
```

```toml
# crates/memory-authorization/Cargo.toml
[package]
name = "memory-authorization"
version = "0.1.0"
edition = "2021"
license = "UNLICENSED"
publish = false

[dependencies]
memory-domain = { path = "../memory-domain" }

[features]
default = []
test-fixtures = []
```

`memory-domain` 只依赖 serde；`memory-storage`/`memory-event-store` 只依赖 memory-domain（+serde），都没有、也不可能 re-export `memory-authorization` 的 `forget_fence::*` 或 `ScopeSet`（那会让 L1→L1 多出一条基线外依赖）。

## 全仓引用范围（实测 grep）
- `CommitEvidence` / `ForgetFenceEvidence` / `issue_commit_for_test` / `issue_fence_for_test` / `issue_fence_for_test_state` 的**唯一外部消费者**是 `crates/memory-runtime/src/evidence_verify.rs`。
- `crates/memory-store/src/lib.rs` 的导出块：
```rust
pub mod composition;
pub use composition::{
    ComposedCommit, ComposedMemoryStore, ComposedReceipt, ComposedView, CompositionError,
};

pub mod evidence;
#[cfg(any(test, feature = "test-fixtures"))]
pub use evidence::{issue_commit_for_test, issue_fence_for_test, issue_fence_for_test_state};
pub use evidence::{
    CommitEvidence, CommitEvidenceError, ForgetFenceEvidence, ForgetFenceEvidenceError,
};
```
- `crates/memory-runtime/src/lib.rs` 相关行：
```rust
pub use memory_authorization::PermissionEpoch;   // line 18
...
pub mod verified_read;                            // 202
pub use verified_read::*;                         // 203
pub mod evidence_verify;                          // 205
pub use evidence_verify::*;                       // 206
```
- `crates/memory-runtime/src/evidence_verify.rs` 头部：
```rust
use memory_authorization::forget_fence::{FenceOperation, ForgetFenceState};
use memory_authorization::{AuthorizationEvidence, AuthorizationOperation};
use memory_store::{CommitEvidence, ForgetFenceEvidence};
```
其 `#[cfg(test)]` 模块内：
```rust
use memory_store::{issue_commit_for_test, issue_fence_for_test, issue_fence_for_test_state};
```
- `crates/memory-store/tests/forget_e2e.rs` 只在构造 `evidence_refs` 字段时用了字符串，不引用 evidence 类型。
- `scripts/ci/api-snapshot/` 目录下只有 `README.txt`，**没有已提交的 API golden 文件**（bootstrap workflow 才刚加）。
- `scripts/ci/rt_gates.json` 里 RT-04 状态 `Pending`，`planned_test_path` 写的是 `crates/bmcp-protocol/tests/rt_04_evidence_construction.rs`（与 #2290 实际落点 memory-store 不一致，但该 gate 目前不校验）。

## crates/memory-store/src/evidence.rs 全文（599 行）
```rust

use memory_authorization::forget_fence::{
    FenceOperation, ForgetFence, ForgetFenceError, ForgetFenceState,
};
use memory_authorization::{
    AuthorizationCapability, AuthorizationEffect, AuthorizationOperation, AuthorizationResourceRef,
    PermissionEpoch, PrincipalRef, TenantRef,
};
use memory_domain::ScopeRef;
use memory_storage::CommitReceipt;

/// Errors encountered while issuing Forget fence evidence.
#[derive(Clone, Debug, Eq, PartialEq)]
pub enum ForgetFenceEvidenceError {
    FenceBlocked,
    FenceUnknown,
    FenceUnavailable,
    InvalidResource,
    InvalidOperation,
    InvalidEpoch,
}

/// Evidence of a complete, non-blocking Forget fence evaluation.
///
/// This type cannot be constructed through a struct literal or deserialized.
///
/// ```compile_fail
/// use memory_store::ForgetFenceEvidence;
///
/// let _evidence = ForgetFenceEvidence {
///     resource: todo!(),
///     operation: todo!(),
///     permission_epoch: todo!(),
///     observed_commit: 1,
///     state: todo!(),
/// };
/// ```
///
/// Neither `new_unchecked` nor `From<u64>` exists.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ForgetFenceEvidence {
    resource: AuthorizationResourceRef,
    operation: FenceOperation,
    permission_epoch: PermissionEpoch,
    observed_commit: u64,
    state: Option<ForgetFenceState>,
}

impl ForgetFenceEvidence {
    pub(crate) fn mint(
        resource: AuthorizationResourceRef,
        operation: FenceOperation,
        epoch: PermissionEpoch,
        commit_cursor: u64,
        state: ForgetFenceState,
    ) -> Result<Self, ForgetFenceEvidenceError> {
        if state != ForgetFenceState::Inactive {
            return Err(ForgetFenceEvidenceError::FenceBlocked);
        }

        Ok(Self {
            resource,
            operation,
            permission_epoch: epoch,
            observed_commit: commit_cursor,
            state: Some(state),
        })
    }

    /// Evaluates the actual fence before issuing evidence.
    pub fn issue(
        fence: &ForgetFence,
        resource: &AuthorizationResourceRef,
        operation: FenceOperation,
        epoch: PermissionEpoch,
        observed_commit: u64,
    ) -> Result<Self, ForgetFenceEvidenceError> {
        let state = fence
            .effective_state(resource)
            .map_err(|error| match error {
                ForgetFenceError::SourceUnavailable => ForgetFenceEvidenceError::FenceUnavailable,
                _ => ForgetFenceEvidenceError::FenceUnknown,
            })?;

        if state == ForgetFenceState::Unknown {
            return Err(ForgetFenceEvidenceError::FenceUnknown);
        }

        if state.is_blocking() {
            return Err(ForgetFenceEvidenceError::FenceBlocked);
        }

        Self::mint(resource.clone(), operation, epoch, observed_commit, state)
    }

    /// Returns the resource whose fence was evaluated.
    pub fn resource(&self) -> &AuthorizationResourceRef {
        &self.resource
    }

    /// Returns the fence operation.
    pub fn operation(&self) -> FenceOperation {
        self.operation
    }

    /// Returns the permission epoch.
    pub fn permission_epoch(&self) -> PermissionEpoch {
        self.permission_epoch
    }

    /// Returns the commit cursor observed during fence evaluation.
    pub fn observed_commit(&self) -> u64 {
        self.observed_commit
    }

    /// Returns the evaluated state, if present.
    pub fn state(&self) -> Option<ForgetFenceState> {
        self.state
    }
}

/// Errors encountered while issuing canonical commit evidence.
#[derive(Clone, Debug, Eq, PartialEq)]
pub enum CommitEvidenceError {
    EmptyScope,
    InvalidScope,
    CapabilityDenied,
    UnauthenticatedPrincipal,
    InvalidOperation,
    EpochMismatch,
    InvalidCommitCursor,
    InvalidReceipt,
    ScopeNotGranted,
}

/// Evidence tying a canonical storage receipt to an authorization decision.
///
/// Fields are private, and no serde or unchecked constructor is provided.
///
/// ```compile_fail
/// use memory_store::CommitEvidence;
///
/// let _evidence = CommitEvidence {
///     memory_id: todo!(),
///     commit_id: todo!(),
///     idempotency_key: String::new(),
///     principal: todo!(),
///     tenant: todo!(),
///     scopes: Vec::new(),
///     operation: todo!(),
///     permission_epoch: todo!(),
///     observed_fence: 0,
///     canonical_commit: 0,
/// };
/// ```
///
/// `From<u64>` and `new_unchecked` are intentionally absent.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct CommitEvidence {
    memory_id: memory_domain::OpaqueId,
    commit_id: memory_domain::OpaqueId,
    idempotency_key: String,
    principal: PrincipalRef,
    tenant: TenantRef,
    scopes: Vec<ScopeRef>,
    operation: AuthorizationOperation,
    permission_epoch: PermissionEpoch,
    observed_fence: u64,
    canonical_commit: u64,
}

impl CommitEvidence {
    #[allow(clippy::too_many_arguments)]
    pub(crate) fn mint(
        receipt: &CommitReceipt,
        principal: PrincipalRef,
        tenant: TenantRef,
        scopes: Vec<ScopeRef>,
        operation: AuthorizationOperation,
        epoch: PermissionEpoch,
        fence_cursor: u64,
        canonical_commit: u64,
    ) -> Result<Self, CommitEvidenceError> {
        if scopes.is_empty() {
            return Err(CommitEvidenceError::EmptyScope);
        }

        for scope in &scopes {
            scope
                .validate()
                .map_err(|_| CommitEvidenceError::InvalidScope)?;
        }

        if receipt.idempotency_key.trim().is_empty() {
            return Err(CommitEvidenceError::InvalidReceipt);
        }

        if canonical_commit == 0 {
            return Err(CommitEvidenceError::InvalidCommitCursor);
        }

        let mut unique = Vec::with_capacity(scopes.len());
        for scope in scopes {
            if !unique.contains(&scope) {
                unique.push(scope);
            }
        }

        Ok(Self {
            memory_id: receipt.memory_id.clone(),
            commit_id: receipt.resulting_version_id.clone(),
            idempotency_key: receipt.idempotency_key.clone(),
            principal,
            tenant,
            scopes: unique,
            operation,
            permission_epoch: epoch,
            observed_fence: fence_cursor,
            canonical_commit,
        })
    }

    /// Issues evidence from a real storage receipt and authorization capability.
    pub fn issue(
        receipt: &CommitReceipt,
        capability: &AuthorizationCapability,
        tenant: TenantRef,
        scopes: &[ScopeRef],
        epoch: PermissionEpoch,
        observed_fence: u64,
        canonical_commit: u64,
    ) -> Result<Self, CommitEvidenceError> {
        if capability.effect() != AuthorizationEffect::Allow {
            return Err(CommitEvidenceError::CapabilityDenied);
        }

        if !capability.principal_is_authenticated() {
            return Err(CommitEvidenceError::UnauthenticatedPrincipal);
        }

        if !matches!(
            capability.operation(),
            AuthorizationOperation::MemoryWriteVersion
                | AuthorizationOperation::MemoryPublishPrepared
        ) {
            return Err(CommitEvidenceError::InvalidOperation);
        }

        if capability.permission_epoch() != epoch {
            return Err(CommitEvidenceError::EpochMismatch);
        }

        if scopes.is_empty() {
            return Err(CommitEvidenceError::EmptyScope);
        }

        let requested = memory_authorization::ScopeSet::new(scopes.to_vec())
            .map_err(|_| CommitEvidenceError::InvalidScope)?;

        if !requested.is_subset_of(capability.granted_scope_set()) {
            return Err(CommitEvidenceError::ScopeNotGranted);
        }

        if canonical_commit == 0 {
            return Err(CommitEvidenceError::InvalidCommitCursor);
        }

        if receipt.idempotency_key.trim().is_empty()
            || receipt.memory_id.as_str().trim().is_empty()
            || receipt.resulting_version_id.as_str().trim().is_empty()
        {
            return Err(CommitEvidenceError::InvalidReceipt);
        }

        Self::mint(
            receipt,
            capability.principal().clone(),
            tenant,
            scopes.to_vec(),
            capability.operation(),
            epoch,
            observed_fence,
            canonical_commit,
        )
    }

    /// Returns the memory identity.
    pub fn memory_id(&self) -> &memory_domain::OpaqueId {
        &self.memory_id
    }

    /// Returns the committed version identity.
    pub fn commit_id(&self) -> &memory_domain::OpaqueId {
        &self.commit_id
    }

    /// Returns the storage idempotency key.
    pub fn idempotency_key(&self) -> &str {
        &self.idempotency_key
    }

    /// Returns the principal.
    pub fn principal(&self) -> &PrincipalRef {
        &self.principal
    }

    /// Returns the tenant.
    pub fn tenant(&self) -> &TenantRef {
        &self.tenant
    }

    /// Returns the scopes.
    pub fn scopes(&self) -> &[ScopeRef] {
        &self.scopes
    }

    /// Returns the operation.
    pub fn operation(&self) -> AuthorizationOperation {
        self.operation
    }

    /// Returns the permission epoch.
    pub fn permission_epoch(&self) -> PermissionEpoch {
        self.permission_epoch
    }

    /// Returns the fence cursor observed by the commit.
    pub fn observed_fence(&self) -> u64 {
        self.observed_fence
    }

    /// Returns the caller-supplied canonical commit cursor.
    ///
    /// This is not inferred from `CommitSequence`.
    pub fn canonical_commit(&self) -> u64 {
        self.canonical_commit
    }

    /// Canonical representation used for cross-evidence scope comparison.
    pub fn canonical_scopes(&self) -> Vec<String> {
        let mut values: Vec<String> = self
            .scopes
            .iter()
            .map(|scope| {
                format!(
                    "{:?}:{}:{}",
                    scope.scope_kind,
                    scope.scope_id.as_str(),
                    scope.namespace_key
                )
            })
            .collect();
        values.sort();
        values.dedup();
        values
    }
}

/// Test-only fence evidence issuer.
///
/// Does not evaluate a production Forget fence.
#[cfg(any(test, feature = "test-fixtures"))]
pub fn issue_fence_for_test(
    resource: AuthorizationResourceRef,
    operation: FenceOperation,
    epoch: PermissionEpoch,
    observed_commit: u64,
) -> Result<ForgetFenceEvidence, ForgetFenceEvidenceError> {
    ForgetFenceEvidence::mint(
        resource,
        operation,
        epoch,
        observed_commit,
        ForgetFenceState::Inactive,
    )
}

/// Test-only constructor permitting negative fence-state verification.
///
/// This bypasses production fence evaluation and is available only in test
/// builds or with the non-default `test-fixtures` feature.
#[cfg(any(test, feature = "test-fixtures"))]
pub fn issue_fence_for_test_state(
    resource: AuthorizationResourceRef,
    operation: FenceOperation,
    epoch: PermissionEpoch,
    observed_commit: u64,
    state: ForgetFenceState,
) -> ForgetFenceEvidence {
    ForgetFenceEvidence {
        resource,
        operation,
        permission_epoch: epoch,
        observed_commit,
        state: Some(state),
    }
}

/// Test-only commit evidence issuer.
///
/// Does not require a production authorization capability or storage receipt.
#[cfg(any(test, feature = "test-fixtures"))]
#[allow(clippy::too_many_arguments)]
pub fn issue_commit_for_test(
    memory_id: &str,
    commit_id: &str,
    idempotency_key: &str,
    principal: &str,
    tenant: &str,
    scopes: Vec<ScopeRef>,
    operation: AuthorizationOperation,
    epoch: PermissionEpoch,
    observed_fence: u64,
    canonical_commit: u64,
) -> Result<CommitEvidence, CommitEvidenceError> {
    let receipt = CommitReceipt {
        memory_id: memory_domain::OpaqueId::new(memory_id)
            .map_err(|_| CommitEvidenceError::InvalidReceipt)?,
        resulting_version_id: memory_domain::OpaqueId::new(commit_id)
            .map_err(|_| CommitEvidenceError::InvalidReceipt)?,
        commit_sequence: memory_storage::CommitSequence(canonical_commit),
        idempotency_key: idempotency_key.to_owned(),
    };

    let principal =
        PrincipalRef::new(principal).map_err(|_| CommitEvidenceError::InvalidReceipt)?;
    let tenant = TenantRef::new(tenant).map_err(|_| CommitEvidenceError::InvalidReceipt)?;

    CommitEvidence::mint(
        &receipt,
        principal,
        tenant,
        scopes,
        operation,
        epoch,
        observed_fence,
        canonical_commit,
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    use memory_authorization::PermissionEpoch;
    use memory_domain::{OpaqueId, ScopeKind};

    fn resource() -> AuthorizationResourceRef {
        AuthorizationResourceRef::new("memory-a").expect("valid resource")
    }

    fn scope() -> ScopeRef {
        ScopeRef {
            scope_id: OpaqueId::new("scope-a").expect("valid ID"),
            scope_kind: ScopeKind::User,
            namespace_key: "user".to_owned(),
        }
    }

    #[test]
    fn fence_issue_accepts_inactive_fence() {
        let fence = ForgetFence::new();
        let evidence = ForgetFenceEvidence::issue(
            &fence,
            &resource(),
            FenceOperation::Read,
            PermissionEpoch::new(1),
            10,
        )
        .expect("inactive fence");

        assert_eq!(evidence.state(), Some(ForgetFenceState::Inactive));
        assert_eq!(evidence.observed_commit(), 10);
    }

    #[test]
    fn fence_issue_rejects_active_fence() {
        let mut fence = ForgetFence::new();
        fence.set_state(resource(), ForgetFenceState::Active);

        assert_eq!(
            ForgetFenceEvidence::issue(
                &fence,
                &resource(),
                FenceOperation::Read,
                PermissionEpoch::new(1),
                10,
            ),
            Err(ForgetFenceEvidenceError::FenceBlocked)
        );
    }

    #[test]
    fn fence_issue_rejects_completed_fence() {
        let mut fence = ForgetFence::new();
        fence.set_state(resource(), ForgetFenceState::Completed);

        assert_eq!(
            ForgetFenceEvidence::issue(
                &fence,
                &resource(),
                FenceOperation::Read,
                PermissionEpoch::new(1),
                10,
            ),
            Err(ForgetFenceEvidenceError::FenceBlocked)
        );
    }

    #[test]
    fn fence_issue_rejects_unknown_fence() {
        let mut fence = ForgetFence::new();
        fence.set_state(resource(), ForgetFenceState::Unknown);

        assert_eq!(
            ForgetFenceEvidence::issue(
                &fence,
                &resource(),
                FenceOperation::Read,
                PermissionEpoch::new(1),
                10,
            ),
            Err(ForgetFenceEvidenceError::FenceUnknown)
        );
    }

    #[test]
    fn fence_issue_rejects_unavailable_source() {
        let mut fence = ForgetFence::new();
        fence.set_source_unavailable(true);

        assert_eq!(
            ForgetFenceEvidence::issue(
                &fence,
                &resource(),
                FenceOperation::Read,
                PermissionEpoch::new(1),
                10,
            ),
            Err(ForgetFenceEvidenceError::FenceUnavailable)
        );
    }

    #[test]
    fn fixture_commit_rejects_empty_scope() {
        assert_eq!(
            issue_commit_for_test(
                "memory-a",
                "version-a",
                "key-a",
                "alice",
                "tenant-a",
                Vec::new(),
                AuthorizationOperation::MemoryWriteVersion,
                PermissionEpoch::new(1),
                10,
                11,
            ),
            Err(CommitEvidenceError::EmptyScope)
        );
    }

    #[test]
    fn fixture_commit_rejects_zero_cursor() {
        assert_eq!(
            issue_commit_for_test(
                "memory-a",
                "version-a",
                "key-a",
                "alice",
                "tenant-a",
                vec![scope()],
                AuthorizationOperation::MemoryWriteVersion,
                PermissionEpoch::new(1),
                10,
                0,
            ),
            Err(CommitEvidenceError::InvalidCommitCursor)
        );
    }

    #[test]
    fn fixture_commit_issues_valid_evidence() {
        let evidence = issue_commit_for_test(
            "memory-a",
            "version-a",
            "key-a",
            "alice",
            "tenant-a",
            vec![scope()],
            AuthorizationOperation::MemoryWriteVersion,
            PermissionEpoch::new(1),
            10,
            11,
        )
        .expect("valid fixture");

        assert_eq!(evidence.canonical_commit(), 11);
        assert_eq!(evidence.observed_fence(), 10);
    }
}

```

## 修法优先级（必须按此顺序判断并明确说明为什么放弃更高优先级项）
1. **首选**：把 `evidence.rs` 对 `memory_authorization` 的依赖改为经**允许的中间层**（例如 domain 侧已有的 re-export，或把契约搬到允许依赖 authz 的 crate），保持 layering 门禁绿、基线不动。
2. **次选**：若 `evidence.rs` 本就该寄生在另一个 crate —— 给出整文件搬迁 + 调用点/导出/doctest 更新（注意：`memory-runtime` 是 L4，合法依赖 L1 authz + L3 store，且是唯一消费者）。
3. **最后手段（仅当 1、2 都不可行）**：把依赖加回 `memory-store/Cargo.toml` **并同时**更新 `crate_layers.json` 的 `baseline.declared_normal_edges`，说明这条边为何必需且被 Owner 裁决允许，并显式标注「改动 layering 基线，需单独审阅」。

## 硬约束
- 不得引入新的 layering 违规；不得放宽 `check_crate_layering.py` 的规则（只允许在最后手段下改 baseline 白名单）。
- 保持「非可伪造 evidence」语义不变：字段私有、无 serde、无 `new_unchecked`、`compile_fail` doctest 必须继续有效。
- 必须让这些命令全绿：
  - `cargo test --workspace --all-targets --no-fail-fast`（0 failed，这是验收核心）
  - `cargo fmt --all -- --check`
  - `cargo clippy --workspace --all-targets -- -D warnings`
  - 若改了 layering 基线，还要跑 `python scripts/ci/check_crate_layering.py --mode ratchet` 与 `--self-test`。
- 不要改 `crate_layers.json` 的 `rules`；不要动 RT-19 ratchet 那一条。
- 代码风格：`cargo fmt` 默认；clippy `-D warnings` 下不得新增 `#[allow]`（除非原有）。

## 交付格式（严格遵守，便于机械落盘）
先写 3 段判断（≤15 行）：选了哪条修法 / 为什么放弃更高优先级 / 是否动 layering 基线。

然后输出一个 **单一** 的、可直接 `git apply -p1` 的统一 diff（a/ b/ 前缀，新文件用 `new file mode`），覆盖所有需要的文件（Cargo.toml、lib.rs、evidence.rs 的新位置、调用点、doctest 路径、必要的 tests 移动）。

然后输出 PR 正文，用下面两行标记包裹，正文为简体中文 Markdown：
```
----BEGIN PR BODY----
...
----END PR BODY----
```
PR 标题固定用：`fix(memory-store): restore a compiling main without re-adding the A7 layering edge`（若走最后手段则改成如实描述，并在正文说明）。正文必须包含：两条 lane 的顺序冲突、所选修法、为什么不是简单加依赖、改动文件清单、以及验证命令与结果占位（`cargo test --workspace --all-targets` 的 targets/passed/failed 由我填实测数字，你写占位 `TARGETS/PASSED/FAILED`）。
