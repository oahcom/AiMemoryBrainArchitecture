# 追加投递：证据已补齐，请直接产出补丁

你上一条回复拒绝给出未经验证的 400 行补丁，要求先看到证据。证据现在全部在此。**请按文末"交付要求"直接产出可 apply 的精确改动，不要再要求确认。**

## 0. 基线变了（并行推进很快，我按最新 main 重取）

`origin/main` = `a6044ad8adeddc6e40f8a2df6c8429caf65c00f8`（本次 fetch 得到，就是本片基线）。

自你上次看到的状态之后，仓库已落地：

- `2f9c530273 feat(memory-domain): own the five cross-crate domain value objects (#2180)` —— Lane A 已落地
- `44f1817b55 feat(memory-storage-sqlite): add single-writer SqliteUnitOfWork and ActiveWriteTx (#2271)` —— Lane B 已落地
- `105c30a779 feat(rt04): add non-forgeable evidence contracts and 7-dimension verified-read binding (#2290)` —— LC-01～LC-04 已落地：`AuthorizationEvidence` / `ForgetFenceEvidence` / `CommitEvidence` 已存在，`crates/memory-runtime/src/evidence_verify.rs` 已存在，`VerifiedReadAuthority::verify(auth, fence, commit)` 已是七维入口。

**但 LC-07 仍未实现**，以下六条实测（`git grep ... origin/main -- crates/`）：

| grep | 结论 |
|---|---|
| `DerivedIndexWatermark` | 存在，仍是**全 pub 字段**：`verified_read.rs:62-70`，其中 `:69 pub has_gap: bool` |
| `has_gap` | `memory-runtime` 内仍是 `bool`：`lib.rs:33`、`verified_read.rs:69`、`:556` 判定、`:823` 字面构造、`:1145` 测试置位；`lib.rs:100` 判定、`:306/:315/:436` 字面 `false` |
| `IndexWatermark` | `memory-runtime::IndexWatermark` 仍存在（`lib.rs:30-34`）；`memory-storage::IndexWatermark` **仍不存在**；`memory-storage-sqlite` 有同名两份（`fts5.rs:13`、`vector_index.rs:52 VectorWatermark`） |
| `AuthorityProvider` | 仍存在（`verified_read.rs:194` trait、`:253 from_provider`、`:680/:717` 两个测试实现者）；LC-05 未做 |
| `struct .*Watermark` | `memory-runtime::IndexWatermark`(lib.rs:30)、`DerivedIndexWatermark`(verified_read.rs:62)、`memory-storage-sqlite::IndexWatermark`(fts5.rs:13)、`VectorWatermark`(vector_index.rs:52)、`CanonicalWatermark`(memory-context:1793)、`CanonicalAuthorityWatermarks`(authoritative_fence.rs:32)、`DomainWatermark`(revocation.rs:326) —— 三态 gap 与唯一转换均无 |
| `git ls-tree crates/memory-runtime/src/` | `activation_policy.rs`、`evidence_verify.rs`、`forget_fence_activation.rs`、`index_healing.rs`、`lib.rs`、`verified_read.rs`（**无** `watermark_conversion.rs`） |

判定：LC-07 **完全未动**，本片继续做 LC-07（RT-07），不改变切片。

## 1. 你的五条要求，逐条核实（全部成立）

1. **成立**。`from_provider`（`verified_read.rs:253-292`）对 `index_generation` 等六个字段逐个 `ok_or(VerifiedReadError::MissingXxx)`，成功即必为 `Some`。
2. **成立**。`VerifiedReadAuthority` 字段全私有（`:218-227`），构造函数只有两个：`pub(super) fn from_bound_evidence`（`:234-250`，把 `index_generation` 硬置 `None`）与 `pub fn from_provider`（`:253`）。`verified_read.rs` 内部可取私有字段。
3. **成立**。`TrustedPartitionRegistry::kind_for`（`:273-276`）只提供 kind，不提供 generation/fence 证明。
4. **成立**。`crate::IndexWatermark`（`lib.rs:30-34`）只有 `partition_id` / `applied_through` / `has_gap`，**没有** generation、schema_version、fence、epoch。
5. **成立**。`PartitionCommitBehind`（`verified_read.rs`，`verify_partition` 内 `watermark.applied_through.0 < request.commit_cursor.0`）是合法落后态，因此转换函数不得用 authority 的 `commit_cursor` 覆盖持久态 `applied_through`。

## 2. 由此产生的唯一诚实裁决（按此实现，不要绕开，也不要伪造比较）

规格 C4.5 的六个比较里，只有三个在本 crate 现有类型上可判定；另外三个**没有输入字段，判定不出来**：

| C4.5 检查 | 本片可否判定 | 裁决 |
|---|---|---|
| `partition_id` 一致 | 可（但本片无 snapshot 类型，改为：持久 `partition_id` 非空 + 已在 `TrustedPartitionRegistry` 注册） | 实现 |
| `persisted.generation == snapshot.persisted_generation` | **不可**（持久类型无 generation） | **不实现，不造假比较**，留给 LC-06 |
| `persisted.applied_through` 与快照一致 | **不可**（authority 的 `commit_cursor` 允许领先，见第 5 条） | 改为**方向性检查**：`persisted.applied_through <= authority.commit_cursor`，违反即 `Err` |
| `gap_state == Unknown` 必须保留 | 可 | 实现（原样搬运，不改造） |
| `permission_epoch` / `applied_fence_cursor` 一致 | **不可**（持久类型无这两个字段） | 只能从 `&VerifiedReadAuthority` 取，缺失即 `Err`；不做比较 |
| `UnknownSchemaVersion` / `InvalidPersistedGeneration` | **不可**（无 schema_version、无 generation 字段） | **不实现**，不新增无判定点的错误变体 |

也就是说：本片转换函数的可执行语义是 **"verified_generation / permission_epoch / applied_fence_cursor 三个字段只能来自 `&VerifiedReadAuthority`，持久态只贡献 `partition_id` / `applied_through` / `gap_state`，且缺任何一个可信字段都必须是 `Err` 而不是默认值"**。请在交付物里用一段话明确写出"为什么本片不含 `GenerationMismatch` / `UnknownSchemaVersion`"，并说明它们要等 LC-06 给持久类型补上 `generation` / `schema_version` 之后才有判定输入。

## 3. 本片最终形态（已定，请按此写代码）

- `GapState`：三变体 `KnownNoGap` / `KnownGap` / `Unknown`，**无 `Default`、无 `From<bool>`**，定义在 `crates/memory-runtime/src/lib.rs`（与 `IndexWatermark` 同处，`pub use verified_read::*` 之前，避免循环依赖），derive 由你决定但不得引入"可默认成无 gap"的能力。
- `crate::IndexWatermark.has_gap: bool` → `gap_state: GapState`（字段仍 `pub`；本片不做 LC-06 的字段私有化）。会波及：`lib.rs:100`、`lib.rs:306/315/436`、`tests/retrieval_suppression.rs:22-28`、`tests/verified_read_context.rs:39-43,71-75` —— 同步给最小改动。
- `DerivedIndexWatermark`：七个字段全部私有 + 七个只读 getter（`partition_id()` / `partition_kind()` / `applied_through()` / `applied_fence_cursor()` / `permission_epoch()` / `verified_generation()` / `gap_state()`）；保留 `#[derive(Clone, Debug, Eq, PartialEq)]`（`verify_inner` 需要 `clone()`，测试需要比较；它**不是** Evidence 类型，规格 C1.5 的能力禁令不适用于它）。
- 唯一构造入口：`pub(crate) fn convert_index_watermark_single_audited(persisted: &crate::IndexWatermark, authority: &VerifiedReadAuthority, registry: &dyn TrustedPartitionRegistry) -> Result<DerivedIndexWatermark, WatermarkConvertError>`，放在 `crates/memory-runtime/src/verified_read.rs`（本片不新建文件，避免与 `evidence_verify.rs` 的并行改动冲突）。结构体字面量只允许出现在该函数体内。
- `WatermarkConvertError`：变体必须有判定点，建议集合（可增删但每个都要有对应 `if`）：`EmptyPartitionId`、`UnregisteredPartition`、`MissingPermissionEpoch`、`MissingFenceCursor`、`UnverifiedGeneration`、`WatermarkAheadOfVerifiedCommit`。禁止加 `UnknownSchemaVersion` / `GenerationMismatch` / `InvalidPersistedGeneration`（无输入字段）。
- `verify_partition`（`verified_read.rs:553-573`）与 `candidate_generation`（`lib.rs:100`）改为穷尽 `match`：`KnownNoGap => {}`、`KnownGap => Err(IndexGap)`、`Unknown => Err(IndexGapUnknown)`；**不得**出现 `_ =>` 把 `Unknown` 吞进 `KnownNoGap`。
- `VerifiedReadError::IndexGapUnknown` 与 `RuntimeSuppressionError::IndexGapUnknown` 各新增一个变体。
- 测试构造辅助器：`#[cfg(test)] pub(crate) fn test_derived_watermark(...)`（与 `:675 test_authority_for` 同风格），供 `lib.rs` 的 `mod verified_suppression_pipeline_tests` 使用；`verified_read.rs` 内的 `mod tests` 是子模块，可直接读私有字段。

## 4. 仓库当前源码（逐字，基线 `a6044ad8`，行号即该 sha）

### crates/memory-runtime/src/lib.rs  (1-45)
```rust
//! Runtime retrieval contracts with distinct, non-interchangeable cursors.
//!
//! ```compile_fail
//! use memory_runtime::{ForgetFenceCursor, PermissionEpoch};
//! let fence = ForgetFenceCursor(7);
//! let epoch = PermissionEpoch::new(7);
//! assert_eq!(fence, epoch);
//! ```

pub mod forget_fence_activation;
pub use forget_fence_activation::{
    decide_activation, ActivationCandidate, ActivationDecision, FenceAuthorityState,
    ForgetFenceBinding, ForgetFenceGeneration, GenerationFormatError, SchemaArtifactFacts,
};

use std::collections::BTreeSet;

pub use memory_authorization::PermissionEpoch;

#[derive(Clone, Copy, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub struct CanonicalCommitCursor(pub u64);
#[derive(Clone, Copy, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub struct AggregateRevision(pub u64);
#[derive(Clone, Copy, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub struct LifecycleEventCursor(pub u64);
#[derive(Clone, Copy, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub struct ForgetFenceCursor(pub u64);

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct IndexWatermark {
    pub partition_id: String,
    pub applied_through: CanonicalCommitCursor,
    pub has_gap: bool,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct RetrievalScopeFilter {
    pub trusted_scopes: Vec<String>,
    pub principal_id: String,
    pub required_cursor: CanonicalCommitCursor,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct CandidateRecord {
    pub memory_id: String,
```

### crates/memory-runtime/src/lib.rs  (76-106)
```rust
    pub candidates: Vec<CandidateRecord>,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum RuntimeSuppressionError {
    EmptyPrincipal,
    EmptyTrustedScopes,
    IndexGap,
    IndexStale,
    AuthorityIndeterminate,
    CursorRegression,
}

pub fn candidate_generation(
    filter: &RetrievalScopeFilter,
    watermark: &IndexWatermark,
    raw_candidates: &[CandidateRecord],
) -> Result<CandidateBatch, RuntimeSuppressionError> {
    if filter.principal_id.trim().is_empty() {
        return Err(RuntimeSuppressionError::EmptyPrincipal);
    }
    if filter.trusted_scopes.is_empty() {
        return Err(RuntimeSuppressionError::EmptyTrustedScopes);
    }
    if watermark.has_gap {
        return Err(RuntimeSuppressionError::IndexGap);
    }
    if watermark.applied_through < filter.required_cursor {
        return Err(RuntimeSuppressionError::IndexStale);
    }

```

### crates/memory-runtime/src/lib.rs  (198-232)
```rust
        })
        .collect())
}

pub mod verified_read;
pub use verified_read::*;

pub mod evidence_verify;
pub use evidence_verify::*;

pub mod activation_policy;
pub mod index_healing;
pub use index_healing::*;

/// Errors returned by the verified suppression pipeline.
#[derive(Clone, Debug, Eq, PartialEq)]
pub enum VerifiedSuppressionError {
    VerifiedRead(VerifiedReadError),
    Suppression(RuntimeSuppressionError),
}

/// The recommended end-to-end controlled suppression pipeline.
#[allow(clippy::too_many_arguments)]
pub fn verified_suppression_pipeline(
    request: &VerifiedReadRequest,
    authority: &VerifiedReadAuthority,
    watermarks: &[DerivedIndexWatermark],
    expected_partitions: (&str, &str),
    registry: &dyn TrustedPartitionRegistry,
    candidates: &[CandidateRecord],
    checkpoint: &mut SuppressionCheckpoint,
    final_authority: &SuppressionAuthorityState,
) -> Result<Vec<CandidateRecord>, VerifiedSuppressionError> {
    let context = VerifiedReadContext::verify_with_partitions(
        request,
```

### crates/memory-runtime/src/lib.rs  (260-320)
```rust
    use std::collections::{BTreeMap, BTreeSet};

    const FTS5_ID: &str = "fts5-primary";
    const VECTOR_ID: &str = "vector-primary";

    struct TestPartitionRegistry {
        partitions: BTreeMap<String, IndexPartitionKind>,
    }

    impl TestPartitionRegistry {
        fn new() -> Self {
            Self {
                partitions: BTreeMap::from([
                    (FTS5_ID.to_owned(), IndexPartitionKind::Fts5),
                    (VECTOR_ID.to_owned(), IndexPartitionKind::Vector),
                ]),
            }
        }
    }

    impl TrustedPartitionRegistry for TestPartitionRegistry {
        fn kind_for(&self, partition_id: &str) -> Option<IndexPartitionKind> {
            self.partitions.get(partition_id).copied()
        }
    }

    fn request() -> VerifiedReadRequest {
        VerifiedReadRequest::new(
            ResolvedPrincipal::new("alice", "tenant-a").unwrap(),
            BTreeSet::from(["memory:read".to_owned()]),
            PermissionEpoch::new(7),
            ForgetFenceCursor(20),
            CanonicalCommitCursor(100),
            VerifiedIndexGeneration(3),
        )
    }

    fn watermarks() -> Vec<DerivedIndexWatermark> {
        vec![
            DerivedIndexWatermark {
                partition_id: FTS5_ID.to_owned(),
                partition_kind: IndexPartitionKind::Fts5,
                applied_through: CanonicalCommitCursor(100),
                applied_fence_cursor: ForgetFenceCursor(20),
                permission_epoch: PermissionEpoch::new(7),
                verified_generation: VerifiedIndexGeneration(3),
                has_gap: false,
            },
            DerivedIndexWatermark {
                partition_id: VECTOR_ID.to_owned(),
                partition_kind: IndexPartitionKind::Vector,
                applied_through: CanonicalCommitCursor(100),
                applied_fence_cursor: ForgetFenceCursor(20),
                permission_epoch: PermissionEpoch::new(7),
                verified_generation: VerifiedIndexGeneration(3),
                has_gap: false,
            },
        ]
    }

    fn candidate(memory_id: &str, cursor: u64) -> CandidateRecord {
```

### crates/memory-runtime/src/lib.rs  (425-448)
```rust

    #[test]
    fn legacy_suppression_primitives_remain_callable() {
        let filter = RetrievalScopeFilter {
            trusted_scopes: vec!["memory:read".to_owned()],
            principal_id: "alice".to_owned(),
            required_cursor: CanonicalCommitCursor(10),
        };
        let watermark = IndexWatermark {
            partition_id: "legacy-index".to_owned(),
            applied_through: CanonicalCommitCursor(10),
            has_gap: false,
        };
        let raw = vec![candidate("memory-live", 10)];

        let batch = candidate_generation(&filter, &watermark, &raw).unwrap();
        let mut checkpoint = SuppressionCheckpoint::default();
        let checked =
            apply_suppression_checkpoint(batch, &mut checkpoint, &final_authority()).unwrap();
        let emitted = emit_results(checked, &checkpoint, &final_authority()).unwrap();

        assert_eq!(emitted, raw);
    }
}
```

### crates/memory-runtime/src/verified_read.rs  (55-75)
```rust
pub enum IndexPartitionKind {
    Fts5,
    Vector,
}

/// A watermark carrying the verification state of one index partition.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct DerivedIndexWatermark {
    pub partition_id: String,
    pub partition_kind: IndexPartitionKind,
    pub applied_through: CanonicalCommitCursor,
    pub applied_fence_cursor: ForgetFenceCursor,
    pub permission_epoch: PermissionEpoch,
    pub verified_generation: VerifiedIndexGeneration,
    pub has_gap: bool,
}

/// Complete isolation identity for a verified read working set.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct IsolationKey {
    pub principal: ResolvedPrincipal,
```

### crates/memory-runtime/src/verified_read.rs  (225-292)
```rust
    commit_cursor: Option<CanonicalCommitCursor>,
    index_generation: Option<VerifiedIndexGeneration>,
}

impl VerifiedReadAuthority {
    /// Constructs authority bound to three independently issued evidence values.
    ///
    /// This constructor intentionally leaves index generation unknown.
    /// Evidence verification is not derived-index verification.
    pub(super) fn from_bound_evidence(
        principal: ResolvedPrincipal,
        scopes: BTreeSet<String>,
        permission_epoch: PermissionEpoch,
        fence_cursor: ForgetFenceCursor,
        commit_cursor: CanonicalCommitCursor,
    ) -> Self {
        Self {
            knowledge: AuthorityKnowledge::Known,
            principal: Some(principal),
            scopes: Some(scopes),
            permission_epoch: Some(permission_epoch),
            fence_cursor: Some(fence_cursor),
            commit_cursor: Some(commit_cursor),
            index_generation: None,
        }
    }

    /// Obtains and validates a snapshot from a trusted provider.
    pub fn from_provider<P: AuthorityProvider + ?Sized>(
        provider: &P,
        request: &VerifiedReadRequest,
    ) -> Result<Self, VerifiedReadError> {
        let stamp = provider
            .issue_snapshot(request)
            .map_err(VerifiedReadError::AuthorityProvider)?;

        if stamp.knowledge == AuthorityKnowledge::Unknown {
            return Err(VerifiedReadError::UnknownAuthority);
        }

        let principal = stamp.principal.ok_or(VerifiedReadError::MissingPrincipal)?;
        let scopes = stamp.scopes.ok_or(VerifiedReadError::MissingScopes)?;
        let permission_epoch = stamp
            .permission_epoch
            .ok_or(VerifiedReadError::MissingPermissionEpoch)?;
        let fence_cursor = stamp
            .fence_cursor
            .ok_or(VerifiedReadError::MissingFenceCursor)?;
        let commit_cursor = stamp
            .commit_cursor
            .ok_or(VerifiedReadError::MissingCommitCursor)?;
        let index_generation = stamp
            .index_generation
            .ok_or(VerifiedReadError::MissingIndexGeneration)?;

        validate_principal(&principal)?;
        validate_scopes(&scopes)?;

        Ok(Self {
            knowledge: AuthorityKnowledge::Known,
            principal: Some(principal),
            scopes: Some(scopes),
            permission_epoch: Some(permission_epoch),
            fence_cursor: Some(fence_cursor),
            commit_cursor: Some(commit_cursor),
            index_generation: Some(index_generation),
        })
    }
```

### crates/memory-runtime/src/verified_read.rs  (545-585)
```rust
                index_generation: request.index_generation,
            },
            fts5_watermark: fts5.clone(),
            vector_watermark: vector.clone(),
        })
    }

    fn verify_partition(
        watermark: &DerivedIndexWatermark,
        request: &VerifiedReadRequest,
    ) -> Result<(), VerifiedReadError> {
        if watermark.has_gap {
            return Err(VerifiedReadError::IndexGap);
        }
        if watermark.permission_epoch != request.permission_epoch {
            return Err(VerifiedReadError::PartitionPermissionEpochMismatch);
        }
        if watermark.applied_fence_cursor.0 < request.fence_cursor.0 {
            return Err(VerifiedReadError::PartitionFenceBehind);
        }
        if watermark.applied_through.0 < request.commit_cursor.0 {
            return Err(VerifiedReadError::PartitionCommitBehind);
        }
        if watermark.verified_generation != request.index_generation {
            return Err(VerifiedReadError::PartitionGenerationMismatch);
        }
        Ok(())
    }

    /// Admits only candidates inside this exact request snapshot.
    ///
    /// A candidate without a forget-fence cursor is rejected. Any invalid
    /// candidate rejects the entire batch.
    pub fn admit_candidates(
        &self,
        candidates: &[CandidateRecord],
    ) -> Result<Vec<CandidateRecord>, VerifiedReadError> {
        let key = &self.isolation_key;
        let mut admitted = Vec::with_capacity(candidates.len());

        for candidate in candidates {
```

### crates/memory-runtime/src/verified_read.rs  (655-700)
```rust
    if principal.principal_id.trim().is_empty() {
        return Err(VerifiedReadError::InvalidPrincipal);
    }
    if principal.tenant_id.trim().is_empty() {
        return Err(VerifiedReadError::InvalidTenant);
    }
    Ok(())
}

fn validate_scopes(scopes: &BTreeSet<String>) -> Result<(), VerifiedReadError> {
    if scopes.is_empty() {
        return Err(VerifiedReadError::EmptyScopes);
    }
    if scopes.iter().any(|scope| scope.trim().is_empty()) {
        return Err(VerifiedReadError::InvalidScope);
    }
    Ok(())
}

#[cfg(test)]
pub(crate) fn test_authority_for(request: &VerifiedReadRequest) -> VerifiedReadAuthority {
    struct TestProvider(VerifiedAuthorityStamp);

    impl private::Sealed for TestProvider {}

    impl AuthorityProvider for TestProvider {
        fn issue_snapshot(
            &self,
            _request: &VerifiedReadRequest,
        ) -> Result<VerifiedAuthorityStamp, AuthorityProviderError> {
            Ok(self.0.clone())
        }
    }

    let provider = TestProvider(VerifiedAuthorityStamp {
        knowledge: AuthorityKnowledge::Known,
        principal: Some(request.principal.clone()),
        scopes: Some(request.scopes.clone()),
        permission_epoch: Some(request.permission_epoch),
        fence_cursor: Some(request.fence_cursor),
        commit_cursor: Some(request.commit_cursor),
        index_generation: Some(request.index_generation),
    });

    VerifiedReadAuthority::from_provider(&provider, request)
        .expect("test provider issues a complete authority snapshot")
```

### crates/memory-runtime/src/verified_read.rs  (800-850)
```rust
        VerifiedReadAuthority::from_provider(&provider, request)
    }

    fn watermark(
        kind: IndexPartitionKind,
        permission_epoch: u64,
        fence_cursor: u64,
        commit_cursor: u64,
        generation: u64,
        has_gap: bool,
    ) -> DerivedIndexWatermark {
        let partition_id = match kind {
            IndexPartitionKind::Fts5 => FTS5_ID,
            IndexPartitionKind::Vector => VECTOR_ID,
        };

        DerivedIndexWatermark {
            partition_id: partition_id.to_owned(),
            partition_kind: kind,
            applied_through: CanonicalCommitCursor(commit_cursor),
            applied_fence_cursor: ForgetFenceCursor(fence_cursor),
            permission_epoch: PermissionEpoch::new(permission_epoch),
            verified_generation: VerifiedIndexGeneration(generation),
            has_gap,
        }
    }

    fn watermarks(request: &VerifiedReadRequest) -> Vec<DerivedIndexWatermark> {
        vec![
            watermark(
                IndexPartitionKind::Fts5,
                request.permission_epoch.value(),
                request.fence_cursor.0,
                request.commit_cursor.0,
                request.index_generation.0,
                false,
            ),
            watermark(
                IndexPartitionKind::Vector,
                request.permission_epoch.value(),
                request.fence_cursor.0,
                request.commit_cursor.0,
                request.index_generation.0,
                false,
            ),
        ]
    }

    fn verify(
        request: &VerifiedReadRequest,
        authority: &VerifiedReadAuthority,
```

### crates/memory-runtime/src/verified_read.rs  (1125-1165)
```rust
            Err(VerifiedReadError::IndexGenerationMismatch)
        );
    }

    #[test]
    fn e2e_17_partition_watermarks_must_be_complete_and_consistent() {
        let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
        let admitted = authority(&current);
        let indexes = watermarks(&current);

        assert_eq!(
            verify(&current, &admitted, &indexes[..1]),
            Err(VerifiedReadError::MissingVectorPartition)
        );
        assert_eq!(
            verify(&current, &admitted, &indexes[1..]),
            Err(VerifiedReadError::MissingFts5Partition)
        );

        let mut gapped = indexes.clone();
        gapped[0].has_gap = true;
        assert_eq!(
            verify(&current, &admitted, &gapped),
            Err(VerifiedReadError::IndexGap)
        );

        let mut inconsistent = indexes;
        inconsistent[1].applied_through = CanonicalCommitCursor(21);
        assert_eq!(
            verify(&current, &admitted, &inconsistent),
            Err(VerifiedReadError::CrossPartitionInconsistency)
        );
    }

    #[test]
    fn vr02_registry_and_partition_ids_are_enforced() {
        let current = request(principal("alice", "tenant-a"), 1, 10, 20, 3);
        let admitted = authority(&current);
        let indexes = watermarks(&current);
        let registry = MockPartitionRegistry::standard();

```

### crates/memory-runtime/src/evidence_verify.rs  (1-20)
```rust
use std::collections::BTreeSet;

use memory_authorization::forget_fence::{FenceOperation, ForgetFenceState};
use memory_authorization::{AuthorizationEvidence, AuthorizationOperation};
use memory_store::{CommitEvidence, ForgetFenceEvidence};

use crate::{CanonicalCommitCursor, ForgetFenceCursor, ResolvedPrincipal, VerifiedReadAuthority};

/// Errors produced by cross-evidence verification.
///
/// Each dimension has an independent failure category.
#[derive(Clone, Debug, Eq, PartialEq)]
pub enum EvidenceVerificationError {
    UnknownField,
    MissingField,

    PrincipalMismatch,
    TenantMismatch,
    ScopeMismatch,
    OperationMismatch,
```

### crates/memory-runtime/src/evidence_verify.rs  (60-172)
```rust
    ///
    /// This method verifies seven dimensions:
    ///
    /// 1. Principal
    /// 2. Tenant
    /// 3. Scope
    /// 4. Operation
    /// 5. Permission epoch
    /// 6. Forget fence
    /// 7. Canonical commit
    ///
    /// The evidence values must have been minted by their respective
    /// crate-internal trusted issuance paths.
    ///
    /// This method does not establish index-generation binding.
    /// The returned authority therefore always has `index_generation: None`.
    /// Consumers requiring verified indexes must subsequently use
    /// `verify_with_partitions`.
    pub fn verify(
        auth: &AuthorizationEvidence,
        fence: &ForgetFenceEvidence,
        commit: &CommitEvidence,
    ) -> Result<Self, EvidenceVerificationError> {
        if auth.principal().as_str().trim().is_empty()
            || commit.principal().as_str().trim().is_empty()
            || fence.resource().as_str().trim().is_empty()
        {
            return Err(EvidenceVerificationError::MissingField);
        }

        if auth.tenant().as_str().trim().is_empty() || commit.tenant().as_str().trim().is_empty() {
            return Err(EvidenceVerificationError::MissingField);
        }

        if auth.scopes().is_empty() || commit.scopes().is_empty() {
            return Err(EvidenceVerificationError::MissingField);
        }

        if auth.principal() != commit.principal() {
            return Err(EvidenceVerificationError::PrincipalMismatch);
        }

        if auth.tenant() != commit.tenant() {
            return Err(EvidenceVerificationError::TenantMismatch);
        }

        if !canonical_scopes_equal(auth, commit) {
            return Err(EvidenceVerificationError::ScopeMismatch);
        }

        if auth.operation() != commit.operation()
            || expected_fence_operation(auth.operation()) != Some(fence.operation())
        {
            return Err(EvidenceVerificationError::OperationMismatch);
        }

        let auth_epoch = auth.permission_epoch();
        let fence_epoch = fence.permission_epoch();
        let commit_epoch = commit.permission_epoch();

        if auth_epoch != fence_epoch || auth_epoch != commit_epoch {
            if auth_epoch.value() < fence_epoch.value() && auth_epoch.value() < commit_epoch.value()
            {
                return Err(EvidenceVerificationError::EpochExpired);
            }

            return Err(EvidenceVerificationError::PermissionEpochMismatch);
        }

        let state = fence
            .state()
            .ok_or(EvidenceVerificationError::UnknownField)?;

        if state == ForgetFenceState::Unknown {
            return Err(EvidenceVerificationError::UnknownField);
        }

        if state != ForgetFenceState::Inactive {
            return Err(EvidenceVerificationError::FenceBlocked);
        }

        if commit.canonical_commit() == 0 {
            return Err(EvidenceVerificationError::InvalidCanonicalCommit);
        }

        if commit.canonical_commit() < fence.observed_commit() {
            return Err(EvidenceVerificationError::CommitBehindFence);
        }

        let principal = ResolvedPrincipal::new(auth.principal().as_str(), auth.tenant().as_str())
            .map_err(|_| {
            if auth.principal().as_str().trim().is_empty() {
                EvidenceVerificationError::InvalidPrincipal
            } else {
                EvidenceVerificationError::InvalidTenant
            }
        })?;

        let scopes: BTreeSet<String> = auth.canonical_scopes().into_iter().collect();

        if scopes.is_empty() {
            return Err(EvidenceVerificationError::MissingField);
        }

        Ok(Self::from_bound_evidence(
            principal,
            scopes,
            auth_epoch,
            ForgetFenceCursor(commit.observed_fence()),
            CanonicalCommitCursor(commit.canonical_commit()),
        ))
    }
}
```


# 交付要求（A→F，按序输出，只给一个确定实现）

## A. 精确改动（逐处 old/new）

每个文件、每一处改动都要给：文件路径 + 定位锚点（函数名或紧邻的一行原文）+ **原文块** + **新文块**。要求无歧义、可直接字符串替换。

禁止：`...` 省略、`同上`、`其余类似`、`保持不变`、只给 diff 片段不给完整块。

涉及文件（只许这四个，且测试文件仅做字段改名的最小同步）：

1. `crates/memory-runtime/src/lib.rs`
2. `crates/memory-runtime/src/verified_read.rs`
3. `crates/memory-runtime/tests/retrieval_suppression.rs`（仅 `has_gap` → `gap_state`）
4. `crates/memory-runtime/tests/verified_read_context.rs`（仅 `has_gap` → `gap_state`）

## B. `has_gap` 三值化的最终形态

- `GapState` 确切定义 + 放置位置 + derive 列表 + 是否 `pub use`
- `Unknown` 由谁产出、在哪条路径上出现
- **逐条说明"永不默认 false"由什么保证**：没有 `Default`、没有 `From<bool>`、哪个 `match` 穷尽且不允许 `_`、缺失可信字段为什么是 `Err` 而不是 `KnownNoGap`
- 两个判定点（`verify_partition`、`candidate_generation`）的最终 `match` 代码
- `VerifiedReadError::IndexGapUnknown` / `RuntimeSuppressionError::IndexGapUnknown` 放入的位置，并说明为什么 `Unknown` 不能复用 `IndexGap`

## C. 唯一转换函数

- 完整函数实现（含文档注释）
- 逐字段来源表：`partition_id` / `partition_kind` / `applied_through` / `applied_fence_cursor` / `permission_epoch` / `verified_generation` / `gap_state` 各自取自哪里、为什么
- **为什么它不能伪造 `verified_generation`**：必须引用三条硬事实 —— `VerifiedReadAuthority` 字段全私有（`verified_read.rs:218-227`）、构造器只有 `pub(super) from_bound_evidence`（`:234`，`index_generation: None`）与 `pub from_provider`（`:253`，缺失即 `MissingIndexGeneration`）、`AuthorityProvider` 被 `private::Sealed` 封闭（`:166-199`）；并说明 `from_bound_evidence` 产出的 authority 走到转换函数必然得到 `UnverifiedGeneration`
- `partition_kind` 的权威来源，未注册时的错误
- `applied_through` 为什么只能取持久态、只做方向性检查（引用 `PartitionCommitBehind` 语义）
- 用哪条测试证明"生产代码里 `DerivedIndexWatermark {` 只出现在该函数体内"

## D. 新增测试（函数名 + 断言语义 + 完整代码）

至少覆盖：

1. 字段不可外部字面构造（`compile_fail` doctest，写在本 crate 既有 doctest 风格位置；同时给一个正向 doctest 证明 getter 可读）
2. `GapState::Unknown` 不被当成 `KnownNoGap`：`verify_partition` 路径得到 `IndexGapUnknown` 且**断言它不等于** `IndexGap`；`candidate_generation` 路径 fail closed 到 `RuntimeSuppressionError::IndexGapUnknown`
3. 转换不改变未知态：`persisted.gap_state = Unknown` → `derived.gap_state() == GapState::Unknown`
4. 转换拒绝路径：authority 无 `index_generation` → `Err(WatermarkConvertError::UnverifiedGeneration)`；未注册分区 → `Err(UnregisteredPartition)`；空 `partition_id` → `Err(EmptyPartitionId)`；`applied_through > authority.commit_cursor` → `Err(WatermarkAheadOfVerifiedCommit)`
5. 转换成功路径逐字段断言（七个字段）
6. `e2e_17_partition_watermarks_must_be_complete_and_consistent`（`verified_read.rs:1145` 的 `gapped[0].has_gap = true;`）的替代写法，**必须保持** `Err(VerifiedReadError::IndexGap)`

命名建议（可换名但语义必须等价）：`derived_watermark_fields_are_private`、`unknown_gap_is_not_treated_as_no_gap`、`watermark_conversion_preserves_unknown_gap`、`watermark_conversion_requires_verified_generation`、`watermark_conversion_rejects_unregistered_partition`、`watermark_conversion_preserves_all_fields`。

不得删除任何既有测试，不得把 `assert_eq!` 降级为 `assert!`，不得用 `#[allow]`。

## E. 为什么本片不需要 UoW / 三个 Evidence / epoch 搬迁

一段明确论证。注意：Lane A / Lane B / LC-01～LC-04 **现在都已落地**，所以这里的论证不是"它们不存在"，而是"本片不依赖它们的新能力"：只改 `memory-runtime` 内的纯值类型与纯函数，不新增写路径、不新增授权真值、不改 `crates/memory-domain`。若实现中真的需要上述前置才能编译，请直接指出卡点并停下，不要偷偷引入。

## F. 规模自检

给出新增/删除行数估算，确保 `git diff --numstat` 合计 ≤400；若你判断超过 400，指出哪部分可以不加（但不得删测试覆盖项）。
