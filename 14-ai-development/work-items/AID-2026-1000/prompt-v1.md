# AID-2026-1000 executed prompt snapshot (prompt-v1)

This file is a verbatim snapshot of the prompts dispatched to the implementing
ChatGPT session `6b0ffd99-d1f4-83e9-bde1-59fe4c5805f5` for work item
`AID-2026-1000` under tracking issue `#2184`. The four dispatches are
concatenated in dispatch order, each introduced by a single heading line.
Nothing else is added, removed or reworded.

<!-- BEGIN p-s37-batch2.md -->

## Dispatch 1 of 4: batch scope for #2184 second batch

# 任务：给出 #2184 第二批的工作定义（把“骨架 + 首轮数字”推进到“可复现校准”）

## 现状（实测，不要改数）

- 第一批已交付并进入 PR #2429（分支 `bench/aid-2026-956-nt10-calibration`，工作项 `AID-2026-988`）：`benchmarks/brain-bench` 的 NT-10 九场景 Criterion 套件 + `src/calibration/mod.rs`（`ScenarioOutcome`、`[待实测校准]` 常量块、percentile 采样）。
- 首轮 `cargo bench -p brain-bench --bench nt10 -- --sample-size 10 --warm-up-time 0.2 --measurement-time 0.5` 实测区间（秒，criterion 三值）：
  - `concurrent_forget_read` 9.7537 / 10.471 / 11.444
  - `concurrent_forget_index` 8.0201 / 8.4423 / 9.0066
  - `multi_tenant_scan` 16.808 / 18.601 / 20.614
  - `oversized_scope` 7.7386 / 8.0147 / 8.3955
  - `t1_online_forget_latency` 9.9720 / 11.203 / 12.519
  - `idempotent_retry` 7.7042 / 8.2258 / 8.8376
  - `long_read_transaction_wal`、`t2_physical_cleanup_latency`、`crash_recovery` 走 `ScenarioOutcome::Unsupported`（现有 API 无法表达长读事务/WAL、物理清理延迟、崩溃注入），criterion 显示 3-5 ns 的空壳执行，不是测量。
- 全部 `[待实测校准]` 参数仍是占位值，没有任何一个定值。
- 机器：Windows 11，`C:\cargo-target-aimb` 作为 target 目录，无专用压测机。

## 你要产出的东西（严格 5 块）

1. **第二批工作项定义**：一个工作项（标题、class、risk、scope in/out、验收标准），只做“让首轮数字变成可复现校准结论”这件事。明确哪些必须换机器（列出最低硬件/OS 要求与理由），哪些可以在当前机器上完成。
2. **测量协议**：对每个可测场景给出：样本量、warm-up、measurement time、迭代次数、需要固定的环境变量（CPU 频率、NUMA、SQLite 编译特性、`CARGO_PROFILE_BENCH_*`）、重复轮次与如何判定稳定（例如中位数相对偏差阈值）、以及必须记录的元数据字段（机器指纹、rustc 版本、SQLite 版本、WAL 模式、page_size 等）。
3. **五个 `[待实测校准]` 参数的定值方法**：逐个给出“测什么、怎么算、样本不足时如何处理、定值后写到哪里（文件/字段）”，并说明每个参数如果定不出来应保留占位而不是猜。
4. **三个 Unsupported 场景的可行化路径**：分别给出“需要哪个 API/设施（长读事务与 WAL 快照、物理清理延迟观测点、崩溃注入夹具）”，以及在**不改生产 crate** 的前提下最小可行的替代方案（例如进程级 kill + 重启、只读快照句柄、落盘 tick 计数），并标注每条路径是否需要新工作项。
5. **PR 拆分与顺序**：给出 2-4 个可独立合并的 PR 序列（每个含分支名、标题、依赖关系、每个 PR 的完成判据）。

## 硬约束

- 不写代码，不给完整实现；只给工作定义、协议、判据、拆分。
- 不许把首轮数字当成结论；不许把 Unsupported 场景算成通过。
- 不出现占位符、`TBD`、em dash；数值必须是上面列出的实测值或明确的“待实测”。
<!-- END p-s37-batch2.md -->

<!-- BEGIN p-s38d-relayout.md -->

## Dispatch 2 of 4: re-lay the calibration modules onto the current benches layout

# 仓库布局变了：把 environment.rs / stability.rs 重新产出到 benches/calibration/ 下

main 已经把你的目标位置重构了。**当前真实树**（`git ls-tree -r origin/main benchmarks/brain-bench/`）：

```text
benchmarks/brain-bench/Cargo.toml
benchmarks/brain-bench/README.md
benchmarks/brain-bench/benches/calibration/mod.rs
benchmarks/brain-bench/benches/concurrency.rs
benchmarks/brain-bench/benches/core.rs
benchmarks/brain-bench/benches/nt10.rs
benchmarks/brain-bench/src/lib.rs
```

也就是说：校准模块现在是 **bench 侧的 `benches/calibration/mod.rs`**，不再是 `src/calibration/`。`benches/calibration/mod.rs` 顶部逐字：

```rust
//! Shared infrastructure for NT-10 offline calibration.
//!
//! Important:
//! - All tunable benchmark parameters live in this module.
//! - Values marked [待实测校准] are provisional measurement settings.
//! - They are not production defaults or approved SLA values.
//! - Unsupported scenarios must remain explicitly unsupported.

#![allow(dead_code)]

use memory_domain::{Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef};

use memory_storage_sqlite::SqliteMemoryStorage;
use memory_store::{MemoryStore, RevisionWrite};

use std::fs;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{Arc, Barrier};
use std::time::{Duration, Instant};
```

`benches/nt10.rs` 通过 `#[path = "calibration/mod.rs"] mod calibration;` 之类的方式引入（请以真实文件为准，不要假设）。

## 要你重新产出（严格按文件块，全部完整内容）

1. `benchmarks/brain-bench/benches/calibration/environment.rs`：和你上一轮同语义（`EnvironmentFingerprint` + `capture()`，纯 std、无 unwrap/expect/panic、失败降级）。
2. `benchmarks/brain-bench/benches/calibration/stability.rs`：同上，但**必须修掉上一轮的 `median` 遮蔽错误**（`let Some(median) = median(&values)` 导致第 77 行 `median(&deviations)` 编译失败 E0618）。
3. `benches/calibration/mod.rs` 的精确插入片段：声明两个子模块并 re-export（`pub use`），插入位置用真实锚点标注（`# INSERT AFTER use std::time::{Duration, Instant};`）。注意该文件已有 `#![allow(dead_code)]`，插入时不能破坏它。
4. `benchmarks/brain-bench/CALIBRATION.md` 只需说明一个改动：把文档里出现的路径 `src/calibration/...` 全部改成 `benches/calibration/...`，其余内容保持你上一轮不变。给出替换后的**路径出现清单**（old -> new，逐条），不要重发整篇文档。

## 硬约束

- 不改 `crates/`，不加依赖，不用 `unsafe`。
- 代码必须能过 `cargo clippy -p brain-bench --all-targets -- -D warnings`。
- 不出现 `TBD`、占位符、em dash。
<!-- END p-s38d-relayout.md -->

<!-- BEGIN p-s40-wire-bench.md -->

## Dispatch 3 of 4: wire the environment fingerprint and the stability verdict into the NT-10 bench

# 让 environment/stability 真正被用起来（否则 clippy -D warnings 直接失败）

现状：`benches/calibration/mod.rs` 里 `pub use environment::{capture, EnvironmentFingerprint};` 与 `pub use stability::{...}` 产生 `unused_imports` 警告：

```text
warning: unused imports: `EnvironmentFingerprint` and `capture`
  --> benchmarks/brain-bench/benches/calibration/mod.rs:25:23
warning: unused imports: `MINIMUM_REPETITIONS`, `RELATIVE_MAD_THRESHOLD`, `StabilityVerdict`, and `assess_stability`
  --> benchmarks/brain-bench/benches/calibration/mod.rs:27:5
```

`nt10.rs` 的真实结构（`use` 段与函数清单）：

```rust
//! NT-10 offline concurrency and calibration benchmark.
//!
//! This benchmark intentionally distinguishes:
//! - measurable behavior;
//! - behavior that can only be approximated;
//! - behavior that cannot be expressed through the current public APIs.
//!
//! Unsupported scenarios are not reported as successful measurements.

use criterion::{black_box, criterion_group, criterion_main, Criterion};

use memory_domain::OpaqueId;
use memory_storage::StorageError;
use memory_storage_sqlite::fts5::{Fts5ConsistencyMode, Fts5SearchRequest};

mod calibration;

use calibration::{
    benchmark_scope, measure, measure_operation, next_id, scope_for_tenant, tenant_scopes,
    write_fixture, ScenarioOutcome, TemporaryDatabase, CONCURRENT_READ_COUNT, FIXED_DIGEST,
    HUGE_SCOPE_COUNT, TENANT_COUNT,
};

use std::time::Duration;

// -----------------------------------------------------------------------------
// NT-10.1 Concurrent Forget + Read
// -----------------------------------------------------------------------------
```

```text
fn bench_scenario(              line 457
fn bench_concurrent_forget_read line 495
...
criterion_group!(...);          line 539
criterion_main!(nt10_concurrency); line 552
```

`bench_scenario` 全文（逐字）：

```rust
fn bench_scenario(
    c: &mut Criterion,
    benchmark_name: &'static str,
    scenario: fn() -> ScenarioOutcome,
) {
    match scenario() {
        ScenarioOutcome::Measured { .. } => {
            c.bench_function(benchmark_name, |b| {
                b.iter_custom(|iterations| {
                    let mut elapsed = Duration::ZERO;

                    for _ in 0..iterations {
                        match scenario() {
                            ScenarioOutcome::Measured { latency, .. } => {
                                elapsed += black_box(latency.total);
                            }
                            ScenarioOutcome::Failed { reason, .. } => {
                                panic!("{benchmark_name} failed: {reason}");
                            }
                            ScenarioOutcome::Unsupported { reason, .. } => {
                                panic!("{benchmark_name} became unsupported: {reason}");
                            }
                        }
                    }

                    elapsed
                })
            });
        }
        ScenarioOutcome::Failed { reason, .. } => {
            panic!("{benchmark_name} failed before Criterion measurement: {reason}");
        }
        ScenarioOutcome::Unsupported { reason, .. } => {
            eprintln!("SKIPPED {benchmark_name}: unsupported: {reason}");
        }
    }
}


```

## 输出（严格 2 块）

1. `nt10.rs` 的**完整新增/替换片段**：
   - 在基准启动时打印一次 `capture()` 的环境指纹（字段用 `Debug` 或逐字段 `eprintln!`，不得 `unwrap`）；
   - 在 `bench_scenario` 收集样本后，用 `assess_stability` 判定稳定性并把 `StabilityVerdict` 打进输出（同样不得 `unwrap`）；
   - 用真实锚点标注 `# INSERT ...` / `# REPLACE ...`，锚点必须逐字取自上面的真实代码；
   - 不改变任何已有场景语义与 criterion 配置。
2. 说明 `mod.rs` 的 `pub use` 是否还需要保留（如果只在本 bench 内部用，是否需要改为 `use` 或保持 `pub use`），并给出与 clippy 兼容的最小写法。

## 硬约束

- 不改 `crates/`；不加依赖；不用 `unsafe`；不 `unwrap`/`expect`/`panic`。
- 输出必须能过 `cargo clippy -p brain-bench --all-targets -- -D warnings`。
- 不出现 `TBD`、占位符、em dash。
<!-- END p-s40-wire-bench.md -->

<!-- BEGIN p-s41-docs.md -->

## Dispatch 4 of 4: produce CALIBRATION.md and the AID-2026-1000 governance records

# 任务：AID-2026-1000 文档与治理记录（#2184 第二批：可复现校准）

仓库 `oahcom/AiMemoryBrainArchitecture`，base branch `main`，base commit `35ad625755`。
工作项 `AID-2026-1000` 已成功 claim（claim ref `refs/heads/aid-claims/AID-2026-1000`，expires 2026-12-17）。
跟踪 issue `#2184`。全部内容由你产出，我机械落盘并实测。

## 已经落盘并通过本地门禁的代码（逐字，勿改）

`benchmarks/brain-bench/benches/calibration/environment.rs`：

```rust
use std::path::PathBuf;
use std::process::Command;

/// Best-effort description of the environment in which a calibration run executes.
///
/// Fields that cannot be detected are represented by `None` or a conservative
/// fallback value. This fingerprint is diagnostic metadata, not a host attestation.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct EnvironmentFingerprint {
    pub os: String,
    pub arch: String,
    pub cpu_count: Option<usize>,
    pub rustc_version: Option<String>,
    pub sqlite_version: Option<String>,
    pub target_dir: PathBuf,
    pub profile: String,
}

/// Captures available environment metadata without making capture failures fatal.
pub fn capture() -> EnvironmentFingerprint {
    let cpu_count = std::thread::available_parallelism().ok().map(usize::from);

    let rustc_version = Command::new("rustc")
        .arg("--version")
        .output()
        .ok()
        .filter(|output| output.status.success())
        .and_then(|output| String::from_utf8(output.stdout).ok())
        .map(|version| version.trim().to_owned())
        .filter(|version| !version.is_empty());

    let target_dir = std::env::var_os("CARGO_TARGET_DIR")
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from("target"));

    let profile = std::env::var("PROFILE")
        .ok()
        .or_else(|| option_env!("PROFILE").map(str::to_owned))
        .filter(|value| !value.trim().is_empty())
        .unwrap_or_else(|| "unknown".to_owned());

    EnvironmentFingerprint {
        os: std::env::consts::OS.to_owned(),
        arch: std::env::consts::ARCH.to_owned(),
        cpu_count,
        rustc_version,
        sqlite_version: None,
        target_dir,
        profile,
    }
}
```

`benchmarks/brain-bench/benches/calibration/stability.rs`：

```rust
use std::time::Duration;

/// Minimum number of independent repetitions required for a stability decision.
pub const MINIMUM_REPETITIONS: usize = 5;

/// Maximum permitted median absolute deviation relative to the sample median.
///
/// [待实测校准] This threshold is provisional and must be validated on the
/// dedicated calibration host.
pub const RELATIVE_MAD_THRESHOLD: f64 = 0.05;

/// Result of assessing the consistency of a set of benchmark repetitions.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum StabilityVerdict {
    Stable,
    Unstable { reason: String },
    InsufficientSamples { have: usize, need: usize },
}

/// Assesses sample stability using the relative median absolute deviation.
pub fn assess_stability(samples: &[Duration]) -> StabilityVerdict {
    if samples.len() < MINIMUM_REPETITIONS {
        return StabilityVerdict::InsufficientSamples {
            have: samples.len(),
            need: MINIMUM_REPETITIONS,
        };
    }

    let mut values: Vec<f64> = samples.iter().map(Duration::as_secs_f64).collect();
    values.sort_by(f64::total_cmp);

    let Some(median_value) = median(&values) else {
        return StabilityVerdict::Unstable {
            reason: "Unable to calculate the sample median".to_owned(),
        };
    };

    if median_value <= 0.0 {
        return StabilityVerdict::Unstable {
            reason: "The sample median must be greater than zero".to_owned(),
        };
    }

    let mut deviations: Vec<f64> = values
        .iter()
        .map(|value| (value - median_value).abs())
        .collect();
    deviations.sort_by(f64::total_cmp);

    let Some(median_absolute_deviation) = median(&deviations) else {
        return StabilityVerdict::Unstable {
            reason: "Unable to calculate the median absolute deviation".to_owned(),
        };
    };

    let relative_median_deviation = median_absolute_deviation / median_value;

    if relative_median_deviation <= RELATIVE_MAD_THRESHOLD {
        StabilityVerdict::Stable
    } else {
        StabilityVerdict::Unstable {
            reason: format!(
                "Relative median absolute deviation {relative_median_deviation:.4} exceeds threshold {RELATIVE_MAD_THRESHOLD:.4}"
            ),
        }
    }
}

/// Returns the median of an already sorted, non-empty slice.
fn median(sorted_values: &[f64]) -> Option<f64> {
    let middle = sorted_values.len() / 2;

    if sorted_values.is_empty() {
        return None;
    }

    if sorted_values.len() % 2 == 1 {
        sorted_values.get(middle).copied()
    } else {
        let lower = sorted_values.get(middle.checked_sub(1)?)?;
        let upper = sorted_values.get(middle)?;
        Some((lower + upper) / 2.0)
    }
}
```

`benchmarks/brain-bench/benches/calibration/mod.rs` 中相关片段（该文件整体结构：文件级 `//!` 注释、`mod` 声明、`pub(super) use`、其余既有辅助函数）：

```rust
//! Shared infrastructure for NT-10 offline calibration.
//!
//! Important:
//! - All tunable benchmark parameters live in this module.
//! - Values marked [待实测校准] are provisional measurement settings.
//! - They are not production defaults or approved SLA values.
//! - Unsupported scenarios must remain explicitly unsupported.

#![allow(dead_code)]

use memory_domain::{Memory, MemoryLifecycle, MemoryVersion, OpaqueId, ScopeKind, ScopeRef};

use memory_storage_sqlite::SqliteMemoryStorage;
use memory_store::{MemoryStore, RevisionWrite};

use std::fs;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{Arc, Barrier};
use std::time::{Duration, Instant};

mod environment;
mod stability;

pub(super) use environment::{capture, EnvironmentFingerprint};
pub(super) use stability::{assess_stability, StabilityVerdict};

// -----------------------------------------------------------------------------
// Calibration parameters
// -----------------------------------------------------------------------------
//
// These values only configure this benchmark harness.
// They do not establish production runtime defaults.
//
// -----------------------------------------------------------------------------

/// Number of observations collected by the offline sampler.
pub const SAMPLE_COUNT: usize = 100; // [待实测校准]

/// Number of independently created tenant fixtures.
pub const TENANT_COUNT: usize = 16; // [待实测校准]

/// Number of scopes supplied to the oversized-scope scenario.
pub const HUGE_SCOPE_COUNT: usize = 256; // [待实测校准]

/// Number of reader observations in the concurrent Forget+Read scenario.
pub const CONCURRENT_READ_COUNT: usize = 32; // [待实测校准]

/// Number of concurrent participants in barrier-based scenarios.
pub const CONCURRENT_PARTICIPANTS: usize = 2; // [待实测校准]

/// Maximum number of indexed documents in future index calibration scenarios.
pub const INDEX_CANDIDATE_LIMIT: usize = 1000; // [待实测校准]

/// Candidate default for the thinking window.
pub const THINKING_WINDOW_K: usize = 3; // [待实测校准]

/// Candidate default for the ephemeral retention comparison.
pub const EPHEMERAL_K_TURN: usize = 3; // [待实测校准]

/// Candidate projection promotion threshold.
pub const PROJECTION_PROMOTE_AFTER_STEPS: u32 = 3; // [待实测校准]

/// Candidate projection demotion threshold.
pub const PROJECTION_DEMOTE_AT_DISAGREEMENTS: u32 = 2; // [待实测校准]

/// Candidate retrieval budget.
pub const RETRIEVAL_BUDGET: usize = 100; // [待实测校准]

/// Candidate context token budget.
pub const CONTEXT_TOKEN_BUDGET: usize = 8192; // [待实测校准]

/// Candidate operation timeout.
pub const OPERATION_TIMEOUT_MS: u64 = 5000; // [待实测校准]

/// Candidate T1 online Forget latency target.
pub const T1_LATENCY_TARGET_MS: u64 = 100; // [待实测校准]

/// Candidate T2 physical cleanup latency target.
pub const T2_LATENCY_TARGET_MS: u64 = 60000; // [待实测校准]

/// Candidate provider cache threshold.
pub const PROVIDER_CACHE_THRESHOLD: usize = 100; // [待实测校准]

/// Candidate minimum sample count for significance analysis.
pub const SIGNIFICANCE_SAMPLE_COUNT: usize = 1000; // [待实测校准]

/// Candidate P95 latency target.
pub const P95_TARGET_MS: u64 = 100; // [待实测校准]

// -----------------------------------------------------------------------------
// Shared fixture values
// -----------------------------------------------------------------------------

pub const FIXED_TIMESTAMP: &str = "2026-12-01T00:00:00Z";

pub const FIXED_DIGEST: &str =
    "sha256:ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad";

static NEXT_ID: AtomicU64 = AtomicU64::new(0);

// -----------------------------------------------------------------------------
// Scenario results
// -----------------------------------------------------------------------------

#[derive(Clone, Debug)]
pub struct LatencySummary {
    pub sample_count: usize,
    pub total: Duration,
    pub minimum: Duration,
    pub maximum: Duration,
    pub p50: Duration,
    pub p95: Duration,
    pub p99: Duration,
}

#[derive(Clone, Debug)]
pub enum ScenarioOutcome {
    Measured {
        scenario: &'static str,
        latency: LatencySummary,
    },

    Unsupported {
        scenario: &'static str,
        reason: &'static str,
    },

    Failed {
        scenario: &'static str,
        reason: String,
    },
}

impl ScenarioOutcome {
    pub fn unsupported(scenario: &'static str, reason: &'static str) -> Self {
        Self::Unsupported { scenario, reason }
    }

    pub fn failed(scenario: &'static str, reason: impl Into<String>) -> Self {
        Self::Failed {
            scenario,
            reason: reason.into(),
        }
    }
}

// -----------------------------------------------------------------------------
// Temporary SQLite database management
// -----------------------------------------------------------------------------

pub fn next_id(prefix: &str) -> String {
    let sequence = NEXT_ID.fetch_add(1, Ordering::Relaxed);

    format!("{prefix}-{sequence}")
}

pub fn database_path(label: &str) -> PathBuf {
    let sequence = NEXT_ID.fetch_add(1, Ordering::Relaxed);

    std::env::temp_dir().join(format!(
        "aimb-nt10-{}-{label}-{sequence}.sqlite",
        std::process::id(),
    ))
}

pub fn remove_database(path: &Path) {
    let _ = fs::remove_file(path);

    for suffix in ["-wal", "-shm"] {
        let mut sidecar = path.as_os_str().to_os_string();
        sidecar.push(suffix);

        let _ = fs::remove_file(PathBuf::from(sidecar));
    }
}

pub struct TemporaryDatabase {
    path: PathBuf,
}

impl TemporaryDatabase {
    pub fn new(label: &str) -> Self {
        Self {
            path: database_path(label),
        }
    }

    pub fn path(&self) -> &Path {
        &self.path
    }

    pub fn open_storage(&self) -> Result<SqliteMemoryStorage, String> {
        SqliteMemoryStorage::open(&self.path)
            .map_err(|error| format!("SQLite open failed: {error:?}"))
    }

    pub fn open_store(&self) -> Result<MemoryStore<SqliteMemoryStorage>, String> {
        let storage = self.open_storage()?;

        Ok(MemoryStore::new(storage))
    }
}

impl Drop for TemporaryDatabase {
    fn drop(&mut self) {
        remove_database(&self.path);
    }
}

// -----------------------------------------------------------------------------
// Scope and tenant construction
// -----------------------------------------------------------------------------

pub fn scope_for_tenant(tenant: &str) -> ScopeRef {
    ScopeRef {
        scope_id: OpaqueId::new(format!("scope-{tenant}")).expect("valid scope identity"),
        scope_kind: ScopeKind::User,
        namespace_key: tenant.to_owned(),
    }
}

pub fn benchmark_scope() -> ScopeRef {
    scope_for_tenant("benchmark-user")
}

pub fn tenant_scopes(count: usize) -> Vec<ScopeRef> {
    (0..count)
        .map(|index| scope_for_tenant(&format!("tenant-{index}")))
        .collect()
}

// -----------------------------------------------------------------------------
// Memory fixture construction
// -----------------------------------------------------------------------------

pub fn write_fixture(
    store: &mut MemoryStore<SqliteMemoryStorage>,
    memory_id: &str,
    scope: &ScopeRef,
) -> Result<OpaqueId, String> {
    let id =
        OpaqueId::new(memory_id).map_err(|error| format!("invalid memory identity: {error:?}"))?;

    let version_id = OpaqueId::new(format!("version-{memory_id}"))
        .map_err(|error| format!("invalid version identity: {error:?}"))?;

    let memory = Memory {
        memory_id: id.clone(),
        memory_kind: "fact".to_owned(),
        scope_refs: vec![scope.clone()],
        current_version_id: None,
        lifecycle_state: MemoryLifecycle::Active,
        retention_class: "standard".to_owned(),
        sensitivity: "normal".to_owned(),
        created_at: FIXED_TIMESTAMP.to_owned(),
        updated_at: FIXED_TIMESTAMP.to_owned(),
    };

    let revision = MemoryVersion {
        memory_version_id: version_id,
        memory_id: id.clone(),
        version_number: 1,
        parent_version_id: None,
        created_at: FIXED_TIMESTAMP.to_owned(),
        author_kind: "benchmark".to_owned(),
        change_reason: "initial".to_owned(),
        claims: Vec::new(),
        entity_refs: Vec::new(),
        relation_refs: Vec::new(),
        source_refs: Vec::new(),
        provenance_refs: Vec::new(),
        content_digest: FIXED_DIGEST.to_owned(),
        schema_version: "1".to_owned(),
    };

    store
        .create_memory(memory, std::slice::from_ref(scope))
        .map_err(|error| format!("create_memory failed: {error:?}"))?;

    store
        .write_revision(
            RevisionWrite {
                memory_id: id.clone(),
                expected_current_version: None,
                revision,
                idempotency_key: format!("revision-{memory_id}"),
                request_digest: FIXED_DIGEST.to_owned(),
            },
            std::slice::from_ref(scope),
        )
        .map_err(|error| format!("write_revision failed: {error:?}"))?;

    Ok(id)
}

// -----------------------------------------------------------------------------
// Concurrency helpers
// -----------------------------------------------------------------------------

pub fn concurrency_barrier() -> Arc<Barrier> {
    Arc::new(Barrier::new(CONCURRENT_PARTICIPANTS))
}

// -----------------------------------------------------------------------------
// Sampling and percentile calculation
// -----------------------------------------------------------------------------

fn percentile(sorted: &[Duration], percentile: usize) -> Duration {
    if sorted.is_empty() {
        return Duration::ZERO;
    }

    let index = ((sorted.len() - 1) * percentile).div_ceil(100);

    sorted[index.min(sorted.len() - 1)]
}

/// Measure the duration returned by an operation, excluding setup performed
/// before its internal timing boundary.
pub fn measure_operation<F>(scenario: &'static str, mut operation: F) -> ScenarioOutcome
where
    F: FnMut() -> Result<Duration, String>,
{
    let mut observations = Vec::with_capacity(SAMPLE_COUNT);

    for sample_index in 0..SAMPLE_COUNT {
        match operation() {
            Ok(elapsed) => observations.push(elapsed),
            Err(error) => {
                return ScenarioOutcome::failed(
                    scenario,
                    format!("sample {sample_index} failed: {error}"),
                );
            }
        }
    }

    observations.sort_unstable();
    let total: Duration = observations.iter().copied().sum();

    let minimum = observations.first().copied().unwrap_or(Duration::ZERO);
    let maximum = observations.last().copied().unwrap_or(Duration::ZERO);
    let latency = LatencySummary {
        sample_count: observations.len(),
        total,
        minimum,
        maximum,
        p50: percentile(&observations, 50),
        p95: percentile(&observations, 95),
        p99: percentile(&observations, 99),
    };

    ScenarioOutcome::Measured { scenario, latency }
}

/// Execute a deterministic offline operation repeatedly and calculate
/// latency percentiles using std::time::Instant.
///
/// The operation must perform its own fixture reset when it is stateful.
pub fn measure<F>(scenario: &'static str, mut operation: F) -> ScenarioOutcome
where
    F: FnMut() -> Result<(), String>,
{
    let mut observations = Vec::with_capacity(SAMPLE_COUNT);
    let total_start = Instant::now();

    for sample_index in 0..SAMPLE_COUNT {
        let start = Instant::now();

        if let Err(error) = operation() {
            return ScenarioOutcome::failed(
                scenario,
                format!("sample {sample_index} failed: {error}"),
            );
        }

        observations.push(start.elapsed());
    }

    let total = total_start.elapsed();

    observations.sort_unstable();

    let minimum = observations.first().copied().unwrap_or(Duration::ZERO);

    let maximum = observations.last().copied().unwrap_or(Duration::ZERO);

    let latency = LatencySummary {
        sample_count: observations.len(),
        total,
        minimum,
        maximum,
        p50: percentile(&observations, 50),
        p95: percentile(&observations, 95),
        p99: percentile(&observations, 99),
    };

    ScenarioOutcome::Measured { scenario, latency }
}
```

`benchmarks/brain-bench/benches/nt10.rs` 中被替换的 `bench_scenario` 与新增的环境上报（逐字）：

```rust
fn bench_scenario(
    c: &mut Criterion,
    benchmark_name: &'static str,
    scenario: fn() -> ScenarioOutcome,
) {
    report_environment_once();

    match scenario() {
        ScenarioOutcome::Measured { .. } => {
            c.bench_function(benchmark_name, |b| {
                b.iter_custom(|iterations| {
                    let mut elapsed = Duration::ZERO;
                    let mut samples = Vec::new();

                    for _ in 0..iterations {
                        match scenario() {
                            ScenarioOutcome::Measured { latency, .. } => {
                                let sample = black_box(latency.total);
                                elapsed += sample;
                                samples.push(sample);
                            }
                            ScenarioOutcome::Failed { reason, .. } => {
                                eprintln!("{benchmark_name} failed: {reason}");
                                std::process::exit(1);
                            }
                            ScenarioOutcome::Unsupported { reason, .. } => {
                                eprintln!("{benchmark_name} became unsupported: {reason}");
                                std::process::exit(1);
                            }
                        }
                    }

                    let verdict: StabilityVerdict = assess_stability(&samples);
                    eprintln!(
                        "{benchmark_name}: stability={verdict:?}, samples={}",
                        samples.len()
                    );

                    elapsed
                })
            });
        }
        ScenarioOutcome::Failed { reason, .. } => {
            eprintln!("{benchmark_name} failed before Criterion measurement: {reason}");
            std::process::exit(1);
        }
        ScenarioOutcome::Unsupported { reason, .. } => {
            eprintln!("SKIPPED {benchmark_name}: unsupported: {reason}");
        }
    }
}


```

导入块为：

```rust
use calibration::{
    assess_stability, benchmark_scope, capture, measure, measure_operation, next_id,
    scope_for_tenant, tenant_scopes, write_fixture, EnvironmentFingerprint, ScenarioOutcome,
    StabilityVerdict, TemporaryDatabase, CONCURRENT_READ_COUNT, FIXED_DIGEST, HUGE_SCOPE_COUNT,
    TENANT_COUNT,
};
```

## 本机实测结果（真实输出）

```text
cargo +1.100.1-x86_64-pc-windows-gnu check -p brain-bench --all-targets --offline  -> exit 0
cargo +1.100.1-x86_64-pc-windows-gnu clippy -p brain-bench --all-targets --offline -- -D warnings -> exit 0
cargo +1.100.1-x86_64-pc-windows-gnu fmt -p brain-bench -- --check -> exit 0
```

尚未运行任何 `cargo bench`；本次没有任何实测数值。

## 现有 `benchmarks/brain-bench/README.md` 前 40 行（逐字，用于避免内容重复）

```markdown
# brain-bench

Offline performance and calibration harness for AiMemoryBrainArchitecture.

This package measures existing production APIs without modifying production
crates or introducing network dependencies.

The NT-10 benchmark suite is an initial calibration skeleton for issue #2184.

## 1. Scope

The first NT-10 batch covers nine required scenarios:

| ID | Scenario | Implementation | Status |
|---|---|---|---|
| NT-10.1 | Concurrent Forget + Read | Independent SQLite handles and concurrent threads | Implemented |
| NT-10.2 | Concurrent Forget + Index | SQLite FTS5 and Forget visibility gate | Implemented |
| NT-10.3 | Multi-tenant scan | Multiple tenant-scoped MemoryStore fixtures | Implemented |
| NT-10.4 | Oversized Scope | Large scope collection and MemoryStore read | Implemented |
| NT-10.5 | Long read transaction + WAL growth | Requires a production transaction/snapshot API | Unsupported |
| NT-10.6 | T1 online Forget latency | MemoryStore::forget_memory | Implemented |
| NT-10.7 | T2 physical cleanup latency | Requires a physical cleanup API and receipt | Unsupported |
| NT-10.8 | Power-loss / crash recovery | Requires crash injection and interrupted-transaction fixtures | Unsupported |
| NT-10.9 | Idempotent retry | Repeated Forget with identical reason digest | Implemented |

Unsupported scenarios are deliberately retained in the suite.

They must not be counted as passing tests or successful measurements.

## 2. Run

Run the NT-10 benchmark suite:

```bash
cargo bench -p brain-bench --bench nt10
```

The separate `core`, `concurrency`, and `nt10` targets are declared
independently in `Cargo.toml`; use `--bench nt10` to run the nine NT-10
scenarios documented above.
```

## 需要你产出的三个文件

### 文件 1：`benchmarks/brain-bench/CALIBRATION.md`

英文，与 README 互补而不重复（README 讲场景清单与运行方式，CALIBRATION 讲**可复现校准协议**）。必须逐条覆盖：

- 校准目的与边界：本文件定义方法，不声明任何已校准数值；所有 `[待实测校准]` 参数保持未校准状态。
- 环境指纹：`EnvironmentFingerprint` 的字段逐个说明（`os`、`arch`、`cpu_count`、`rustc_version`、`sqlite_version`、`target_dir`、`profile`），说明 `sqlite_version` 当前恒为 `None` 的原因（无 API 暴露），说明该指纹是诊断元数据、不是主机证明。
- 稳定性判定：`MINIMUM_REPETITIONS = 5`、`RELATIVE_MAD_THRESHOLD = 0.05`、相对中位绝对偏差的定义与公式、`StabilityVerdict` 三个分支（`Stable` / `Unstable` / `InsufficientSamples`）的语义，以及阈值本身为 `[待实测校准]`。
- 复现步骤：从干净 checkout 到产出可信区间的编号步骤（工具链固定、`CARGO_TARGET_DIR` 固定、关闭并行噪声、重复轮次、如何读取 `stderr` 上的 `stability=...` 行、什么条件下结果不得作为校准结论）。
- 失败与跳过语义：`ScenarioOutcome::Failed` 以非零退出码终止、`ScenarioOutcome::Unsupported` 报告 `SKIPPED` 且不参与计时。
- 禁止事项：不得把单次 Criterion 输出称为校准结论；不得把 `Unsupported` 场景计为通过；不得在未记录指纹的情况下比较两台机器的数字。
- 一节 `## Open questions`，列出仍需人类裁定的点（例如专用标定机、`sqlite_version` 采集方式、阈值标定方法）。

### 文件 2：`14-ai-development/work-items/AID-2026-1000/manifest.yaml`

必须与下面这份已合入的同类 manifest 结构一致（逐字给出，仅允许改内容，不得增删顶层键；`evidence`、`documentation`、`session_evidence` 的条目形状照抄）：

```yaml
work_item_id: AID-2026-988
title: "Implement NT-10 concurrent stress benchmark suite and offline calibration skeleton for #2184"
class: BENCH/TEST
risk: R2
risk_rationale: "The work introduces an offline benchmark and calibration harness that exercises existing production APIs. Incorrect benchmark interpretation could lead to misleading performance conclusions. Production crates, production retrieval paths, and unverified calibration parameters remain outside the implementation scope."
status: DISPATCHED
id_status: PROVISIONAL
sponsor: USER-PRINCIPAL-DELEGATED
accountable_owner: USER-PRINCIPAL-DELEGATED
acceptance_authority: NOT_ASSIGNED
attribution: "user-authorized operator (delegated by account owner)"
date: "2026-12-03"
repository: oahcom/AiMemoryBrainArchitecture
base_branch: main
base_commit_sha: "d0b999b371af44cced4e39841d01b15bb3997a2b"
tracking_issue: "#2184"
prompt_file: "14-ai-development/work-items/AID-2026-988/prompt-v1.md"
prompt_sha256: "20aa7c2a00ac5558f726cedbee86947592e5d0ef6c6fef4d31a5d7366320a917"
prompt_file_blob_sha: "892bda0a9b7ac07facd7ee4c5760b6d2a0daab45"
prompt_commit_trace_initial_registration: true

scope:
  objective: >-
    Deliver the first batch of the NT-10 concurrent stress and offline
    calibration suite for tracking issue #2184. Implement a standalone
    offline benchmark package using existing production APIs, cover
    nine required benchmark scenarios, explicitly classify scenarios
    that cannot be expressed by existing APIs as Unsupported, and
    establish an initial measurement baseline without claiming that
    the observed measurements constitute calibration conclusions.
  in_scope:
    - "benchmarks/brain-bench/Cargo.toml"
    - "benchmarks/brain-bench/README.md"
    - "benchmarks/brain-bench/src/lib.rs"
    - "benchmarks/brain-bench/src/calibration/mod.rs"
    - "benchmarks/brain-bench/benches/nt10.rs"
    - "Cargo.lock"
    - "14-ai-development/work-items/AID-2026-988/"
    - "14-ai-development/work-items/INDEX.md"
  out_of_scope:
    - Modification of files under crates/.
    - Changes to production retrieval paths or production retrieval behavior.
    - Treating any [待实测校准] parameter as an established or calibrated value.
    - Claiming unsupported scenarios have been successfully measured.
    - Treating the initial small-sample Criterion output as a calibration conclusion.
  contract:
    benchmark_package: "benchmarks/brain-bench"
    benchmark_suite: "NT-10"
    required_scenarios: 9
    unsupported_scenarios: "Explicitly represented by ScenarioOutcome::Unsupported with capability-specific reasons"
    production_crates: unchanged
    production_retrieval_paths: unchanged
    calibration_parameters: unchanged
    initial_measurements: "Existence evidence only, not calibration conclusions"

evidence:
  - type: gate
    description: >-
      cargo check -p brain-bench --all-targets --offline completed
      successfully with exit code 0.
    path: "benchmarks/brain-bench"
    verification_status: VERIFIED
  - type: gate
    description: >-
      cargo clippy -p brain-bench --all-targets --offline -- -D warnings
      completed with zero errors and zero warnings.
    path: "benchmarks/brain-bench"
    verification_status: VERIFIED
  - type: benchmark
    description: >-
      The initial Criterion NT-10 benchmark run completed with
      --sample-size 10 --warm-up-time 0.2 --measurement-time 0.5.
      The nine reported scenario measurements were:
      concurrent_forget_read: 9.7537 s, 10.471 s, 11.444 s;
      concurrent_forget_index: 8.0201 s, 8.4423 s, 9.0066 s;
      multi_tenant_scan: 16.808 s, 18.601 s, 20.614 s;
      oversized_scope: 7.7386 s, 8.0147 s, 8.3955 s;
      long_read_transaction_wal: 2.9813 ns, 3.0463 ns, 3.1343 ns;
      t1_online_forget_latency: 9.9720 s, 11.203 s, 12.519 s;
      t2_physical_cleanup_latency: 3.3583 ns, 4.0491 ns, 4.7588 ns;
      crash_recovery: 2.9323 ns, 3.0647 ns, 3.2604 ns;
      idempotent_retry: 7.7042 s, 8.2258 s, 8.8376 s.
      These are historical Criterion three-value intervals from the
      pre-correction harness. The very small sample size makes them
      existence evidence only. They do not establish reliable
      performance baselines or calibration conclusions. In the
      corrected harness, Failed outcomes abort the benchmark and
      Unsupported outcomes are reported as skipped, not timed.
    path: "benchmarks/brain-bench/benches/nt10.rs"
    verification_status: VERIFIED
  - type: calibration
    description: >-
      The initial benchmark data uses only 10 samples with a 0.2-second
      warm-up and a 0.5-second measurement period. The sample size and
      measurement duration are insufficient for calibration conclusions.
      Reliable calibration requires a dedicated benchmark machine and
      a full-sample measurement run. No [待实测校准] parameter is
      established or changed by this work.
    path: "benchmarks/brain-bench/README.md"
    verification_status: PENDING
  - type: capability
    description: >-
      NT-10.5 long read transaction and WAL growth is Unsupported
      because the existing production API does not expose the required
      transaction or snapshot API.
      NT-10.7 physical cleanup latency is Unsupported because the
      existing production API does not expose a physical cleanup API
      and corresponding cleanup receipt.
      NT-10.8 power-loss and crash recovery is Unsupported because
      the existing testable API does not expose crash injection and
      interrupted-transaction fixtures.
      Each unsupported outcome is represented by
      ScenarioOutcome::Unsupported with an explicit reason.
      These scenarios are retained in the suite but are not passing
      tests or successful performance measurements.
    path: "benchmarks/brain-bench/benches/nt10.rs"
    verification_status: VERIFIED
  - type: prompt-integrity
    description: >-
      The registered prompt-v1.md snapshot has SHA-256
      20aa7c2a00ac5558f726cedbee86947592e5d0ef6c6fef4d31a5d7366320a917,
      Git blob SHA 892bda0a9b7ac07facd7ee4c5760b6d2a0daab45,
      and a size of 72050 bytes.
    path: "14-ai-development/work-items/AID-2026-988/prompt-v1.md"
    verification_status: VERIFIED

documentation:
  - path: "benchmarks/brain-bench/README.md"
    relationship: implementation
  - path: "benchmarks/brain-bench/benches/nt10.rs"
    relationship: implementation
  - path: "benchmarks/brain-bench/src/calibration/mod.rs"
    relationship: implementation
  - path: "14-ai-development/work-items/AID-2026-988/prompt-v1.md"
    relationship: reference
  - path: "14-ai-development/work-items/AID-2026-988/session-evidence.md"
    relationship: evidence

session_evidence:
  - role: implementation_authoring
    implementing_ai_session: "6b0ffd99-d1f4-83e9-bde1-59fe4c5805f5"
    session_reference_status: RECORDED
    issue_refs:
      - "#2184"
    session_evidence_ref: "14-ai-development/work-items/AID-2026-988/session-evidence.md"
    executed_prompt_snapshot_file: "14-ai-development/work-items/AID-2026-988/prompt-v1.md"
    executed_prompt_sha256: "20aa7c2a00ac5558f726cedbee86947592e5d0ef6c6fef4d31a5d7366320a917"
    executed_prompt_blob_sha: "892bda0a9b7ac07facd7ee4c5760b6d2a0daab45"
    executed_prompt_bytes: 72050
    executed_prompt_provenance: RECORDED_SNAPSHOT

review:
  required: true
  status: PENDING
  implementation_identity: "AI-assisted author-side implementation"
  reviewer_identity: NOT_ASSIGNED
  evidence_refs: []
  blocker_reason: NOT_AVAILABLE
  exception_ref: null
  reviewed_base_sha: null
  reviewed_head_sha: null

implementation:
  status: IMPLEMENTED
  summary: >-
    Delivered the first NT-10 concurrent stress and offline calibration
    benchmark suite for tracking issue #2184. Added the standalone
    brain-bench package, calibration module, benchmark documentation,
    and nine-scenario NT-10 benchmark harness. Implemented the scenarios
    expressible through existing production APIs and explicitly retained
    unsupported scenarios through ScenarioOutcome::Unsupported with
    capability-specific reasons. Added the AID-2026-988 work-item
    evidence and prompt provenance records.

    The implementation code is delivered on branch
    bench/aid-2026-956-nt10-calibration at code-bearing commit
    861920822fb92bc70c78c054cec7e261a78427ad. This commit contains
    the corrected NT-10 implementation; the following manifest-only
    provenance commit refreshes this recorded implementation identity.

    cargo check and clippy both passed offline. The initial Criterion
    run produced nine reported outputs, but its small sample size
    does not establish calibration conclusions. No [待实测校准]
    parameters were changed. Full calibration remains outstanding
    pending execution on a dedicated benchmark machine with full
    sample counts. The branch has not been merged.
  files_changed:
    - "benchmarks/brain-bench/Cargo.toml"
    - "benchmarks/brain-bench/README.md"
    - "benchmarks/brain-bench/src/lib.rs"
    - "benchmarks/brain-bench/src/calibration/mod.rs"
    - "benchmarks/brain-bench/benches/nt10.rs"
    - "14-ai-development/work-items/AID-2026-988/prompt-v1.md"
    - "14-ai-development/work-items/AID-2026-988/manifest.yaml"
    - "14-ai-development/work-items/AID-2026-988/session-evidence.md"
    - "14-ai-development/work-items/INDEX.md"
    - "Cargo.lock"
  tests:
    - "PASS: cargo check -p brain-bench --all-targets --offline."
    - "PASS: cargo clippy -p brain-bench --all-targets --offline -- -D warnings: zero errors, zero warnings."
    - "OBSERVED: cargo bench -p brain-bench --bench nt10 -- --sample-size 10 --warm-up-time 0.2 --measurement-time 0.5: nine Criterion three-value intervals reported; existence evidence only, insufficient for calibration."
```

要求：

- `work_item_id: AID-2026-1000`，`title` 反映"第二批：可复现校准协议与环境指纹/稳定性判定"。
- `class`、`risk`、`risk_rationale` 自行判定并给理由。
- `base_commit_sha: "__BASE_COMMIT_SHA__"`、`prompt_sha256: "__PROMPT_SHA256__"`、`prompt_file_blob_sha: "__PROMPT_BLOB_SHA__"`，三个令牌必须逐字保留，我落盘后机械替换为真实值。
- `prompt_file: "14-ai-development/work-items/AID-2026-1000/prompt-v1.md"`。
- `scope.in_scope` 精确到实际文件：`benchmarks/brain-bench/benches/calibration/environment.rs`、`benchmarks/brain-bench/benches/calibration/stability.rs`、`benchmarks/brain-bench/benches/calibration/mod.rs`、`benchmarks/brain-bench/benches/nt10.rs`、`benchmarks/brain-bench/CALIBRATION.md`、`14-ai-development/work-items/AID-2026-1000/`、`14-ai-development/work-items/INDEX.md`。**不要**包含 `Cargo.toml`、`Cargo.lock`、`README.md`（本批未改）。
- `evidence` 里的 `cargo check` / `clippy` / `fmt` 三条按上面真实输出写，`verification_status: VERIFIED`；不得写任何 bench 数值。
- `implementation.summary` 必须写明：本批新增环境指纹与稳定性判定，并说明它们尚未在专用标定机上验证；数值阈值仍为 `[待实测校准]`。
- `review.status: PENDING`、`implementation.status: IMPLEMENTED`。
- 不要出现 em dash（—），用普通连字符或冒号。

### 文件 3：`14-ai-development/work-items/AID-2026-1000/session-evidence.md`

按 `AID-2026-988/session-evidence.md` 的记录风格写（我看不到它的正文，按 manifest 里 `session_evidence` 字段要求即可），必须包含：

- 会话 ID `6b0ffd99-d1f4-83e9-bde1-59fe4c5805f5`（ChatGPT 侧实现作者），角色 `implementation_authoring`。
- 三次实际投递的提示词文件名与用途：`p-s37-batch2.md`（批次范围）、`p-s38d-relayout.md`（按 main 新布局重排模块）、`p-s40-wire-bench.md`（把 environment/stability 接入基准）。这些都已被拼进本工作项的 `prompt-v1.md` 快照。
- 明确记录：代码由会话产出，落盘与门禁执行由本机操作者机械完成；本批未运行 `cargo bench`，无实测数值。
- 一小节 `## Not claimed`，列出本批未主张的事项（未校准、未在专用机验证、未改生产 crate）。

## 输出格式（严格 3 块，按序）

1. ```` ```markdown ```` 包含 `CALIBRATION.md` 全文
2. ```` ```yaml ```` 包含 `manifest.yaml` 全文
3. ```` ```markdown ```` 包含 `session-evidence.md` 全文

除这 3 块外只允许一行标题说明。不要 diff，不要省略号，不要 `TBD`。
<!-- END p-s41-docs.md -->
