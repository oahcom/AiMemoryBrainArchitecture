# AID-2026-1100 executed prompt snapshot (prompt-v1)

This file is a verbatim snapshot of the prompts dispatched to the implementing
ChatGPT session `6b0ffd99-d1f4-83e9-bde1-59fe4c5805f5` for work item
`AID-2026-1100` under tracking issue `#2184`. The two dispatches are
concatenated in dispatch order, each introduced by a single heading line.
Nothing else is added, removed or reworded.

<!-- BEGIN p-s43-review.md -->

## Dispatch 1 of 2: pre-merge review of the AID-2026-1000 pull request

# 任务：PR #2595 合并前审查（AID-2026-1000，#2184 第二批）

你是本仓库的 Owner 审查方。只做审查裁决与缺陷清单，不写实现代码。所有事实来自下面的真实内容。

## 变更范围

分支 `feat/2184-batch2` 相对 `main` 的代码与治理差异（逐字 diff，共 27217 字节）：

```diff
﻿diff --git a/00-governance/document-scope-registry.yaml b/00-governance/document-scope-registry.yaml
index e86f63ecec..f6363c18c4 100644
--- a/00-governance/document-scope-registry.yaml
+++ b/00-governance/document-scope-registry.yaml
@@ -565,8 +565,8 @@ excluded:
 
   benchmarks:
     kind: not-documentation
-    reason: "Benchmark harness notes and result logs; measurements, not decisions."
-    reason_zh: "鍩哄噯娴嬭瘯妗嗘灦璇存槑涓庣粨鏋滄棩蹇楋紱灞炰簬娴嬮噺鏁版嵁锛屼笉鏄喅绛栥€?
+    reason: "Benchmark harness notes, calibration procedures, and result logs; they document measurement mechanics and provisional methods, not architecture contracts, production defaults, or approved decisions. The brain-bench CALIBRATION.md procedure explicitly leaves thresholds provisional and requires human review."
+    reason_zh: "鍩哄噯娴嬭瘯妗嗘灦璇存槑銆佹牎鍑嗘祦绋嬩笌缁撴灉鏃ュ織锛涘畠浠褰曟祴閲忔満鍒跺拰鏆傚畾鏂规硶锛屼笉鏋勬垚鏋舵瀯濂戠害銆佺敓浜ч粯璁ゅ€兼垨鑾锋壒鍐崇瓥銆俠rain-bench 鐨?CALIBRATION.md 鏄庣‘淇濈暀鏆傚畾闃堝€煎苟瑕佹眰浜哄伐瀹℃煡銆?
 
   crates:
     kind: not-documentation
diff --git a/benchmarks/brain-bench/CALIBRATION.md b/benchmarks/brain-bench/CALIBRATION.md
new file mode 100644
index 0000000000..3fd2aca12c
--- /dev/null
+++ b/benchmarks/brain-bench/CALIBRATION.md
@@ -0,0 +1,238 @@
+# NT-10 Reproducible Calibration Protocol
+
+## 1. Purpose and Boundaries
+
+This document defines a reproducible procedure for collecting and evaluating
+NT-10 benchmark measurements. It does not declare any parameter calibrated,
+establish a production default, or approve an SLA value.
+
+All benchmark parameters marked `[寰呭疄娴嬫牎鍑哴` remain provisional. Their
+current values are measurement settings only. They must not be treated as
+validated production configuration.
+
+The calibration harness exercises existing production APIs. It does not
+change production retrieval behavior or establish performance guarantees for
+scenarios that the current APIs cannot express.
+
+## 2. Environment Fingerprint
+
+The benchmark captures an `EnvironmentFingerprint` at startup and prints it
+to standard error. The fingerprint is diagnostic metadata intended to help
+describe and compare measurement environments. It is not a host attestation,
+cryptographic identity, or proof that two runs used identical hardware.
+
+The fields are:
+
+| Field | Meaning |
+|---|---|
+| `os` | Operating system identifier reported by `std::env::consts::OS`. |
+| `arch` | Target architecture identifier reported by `std::env::consts::ARCH`. |
+| `cpu_count` | Number of logical CPUs available to the process, when `std::thread::available_parallelism()` succeeds. |
+| `rustc_version` | Rust compiler version string obtained by running `rustc --version`; unavailable or unsuccessful execution is represented by `None`. |
+| `sqlite_version` | SQLite version metadata. It is currently always `None` because the benchmark's available storage API does not expose the linked SQLite version. |
+| `target_dir` | `CARGO_TARGET_DIR` when set, otherwise the relative fallback path `target`. |
+| `profile` | The `PROFILE` environment value, then the compile-time `PROFILE` value if available, otherwise `unknown`. |
+
+A missing field is not evidence that the corresponding environment component
+does not exist. It means the current capture mechanism could not provide that
+value. In particular, `target_dir` is a best-effort value and must not be
+treated as proof of the actual Cargo target directory if the environment does
+not expose it.
+
+Record the complete fingerprint output with every calibration run. Also
+record relevant host and runtime details that the fingerprint does not
+capture, including CPU model and microcode, physical and logical core counts,
+memory, firmware, operating system and kernel version, storage device and
+filesystem, CPU governor and frequency behavior, NUMA configuration, SQLite
+compile options and PRAGMAs when independently available, and background
+system load.
+
+## 3. Stability Assessment
+
+The stability assessor uses these constants:
+
+- `MINIMUM_REPETITIONS = 5`
+- `RELATIVE_MAD_THRESHOLD = 0.05`
+
+The threshold is provisional and remains `[寰呭疄娴嬫牎鍑哴`. It must be validated
+using repeated measurements on the selected calibration host before it is
+used as an acceptance criterion for calibrated values.
+
+For a sorted sample set \(x_1, \ldots, x_n\), the median is:
+
+\[
+m = \operatorname{median}(x_1, \ldots, x_n)
+\]
+
+The median absolute deviation (MAD) is:
+
+\[
+\operatorname{MAD}
+= \operatorname{median}(|x_1-m|, \ldots, |x_n-m|)
+\]
+
+The relative median absolute deviation is:
+
+\[
+\operatorname{RelativeMAD} = \frac{\operatorname{MAD}}{m}
+\]
+
+The assessor requires at least five samples and a strictly positive median.
+When those preconditions hold, it returns `Stable` if
+`RelativeMAD <= RELATIVE_MAD_THRESHOLD`; otherwise it returns `Unstable`.
+
+`StabilityVerdict` has three variants:
+
+- `Stable`: the supplied samples meet the current relative MAD threshold.
+  This is a result of the implemented calculation, not proof of
+  cross-machine reproducibility or production readiness.
+- `Unstable { reason }`: the samples cannot be assessed, the median is not
+  positive, or the relative MAD exceeds the threshold. The reason describes
+  the detected condition.
+- `InsufficientSamples { have, need }`: fewer than the required five samples
+  were supplied. No stability conclusion is made.
+
+### Interpretation of the current benchmark wiring
+
+The current `nt10.rs` integration collects `latency.total` from each
+`ScenarioOutcome::Measured` returned during Criterion's `iter_custom` loop.
+Those values are passed to `assess_stability` and printed in a
+`stability=...` diagnostic line.
+
+Consequently, the current `MINIMUM_REPETITIONS` check applies to the samples
+collected inside that Criterion measurement loop. It does not aggregate five
+independent process launches or five independently initialized calibration
+sessions. A `Stable` result from this line is therefore an in-run diagnostic
+for the collected iteration samples, not a substitute for independent
+repetitions of the complete benchmark process.
+
+For calibration evidence, perform independent process-level repetitions as
+described below, preserve each run's output, and assess consistency across
+those runs as a separate analysis step. Do not interpret the in-run verdict
+as that cross-run assessment.
+
+## 4. Reproducible Procedure
+
+Follow these steps when collecting calibration evidence.
+
+1. Start from a clean checkout of the intended commit. Record the full commit
+   SHA, branch, and whether the working tree is clean. Do not compare results
+   from different code revisions as if they were the same benchmark.
+
+2. Fix the Rust toolchain. Record the exact `rustc -Vv` and `cargo -V`
+   output, the installed toolchain identifier, and the target triple. Use the
+   same toolchain and target for every run being compared.
+
+3. Set `CARGO_TARGET_DIR` to one fixed, recorded absolute path. Keep the
+   target directory consistent across the compared runs. Record the Cargo
+   profile and any relevant profile environment variables and `RUSTFLAGS`.
+
+4. Build and check the benchmark using the recorded toolchain. For example:
+
+   ```bash
+   cargo check -p brain-bench --all-targets --offline
+   cargo clippy -p brain-bench --all-targets --offline -- -D warnings
+   ```
+
+   Record the exact commands and exit statuses. Do not modify source files
+   between the check and the measurement runs.
+
+5. Prepare a quiet, dedicated calibration environment. Close unrelated
+   workloads, prevent concurrent benchmark jobs, and record CPU governor,
+   affinity, NUMA policy, thermal or frequency throttling, memory pressure,
+   swap activity, and storage conditions. Do not silently discard a run
+   affected by an environmental anomaly; record the anomaly and classify the
+   run as unsuitable for calibration if it invalidates comparability.
+
+6. Capture the environment fingerprint and the additional host metadata
+   before measurement. Retain the standard output and standard error of
+   every run. The `NT-10 calibration environment` report is emitted to
+   standard error.
+
+7. Run the NT-10 benchmark with a fixed Criterion configuration. Record the
+   exact command, including sample size, warm-up duration, and measurement
+   duration. Use the same settings for all runs in a comparison. Do not
+   shorten the measurement merely to obtain a result more quickly.
+
+8. Perform at least five independent process-level repetitions. Start each
+   repetition from a consistently prepared fixture and environment. Record
+   the start time, end time, process exit status, and output paths for every
+   repetition. If fixture state can persist between runs, reset it using the
+   same documented procedure before each repetition.
+
+9. Inspect standard error for each scenario's
+   `stability=...` diagnostic line. Preserve the complete line, including
+   the verdict and sample count. Treat `InsufficientSamples` as no stability
+   conclusion and `Unstable` as a failed stability assessment. A `Stable`
+   line is only the in-run assessment described above; independently compare
+   the process-level repetitions before drawing a calibration conclusion.
+
+10. Review the Criterion output for each scenario and retain its reported
+    estimate and confidence interval together with the raw run artifacts.
+    Compare only runs with matching code revision, toolchain, benchmark
+    configuration, fixture procedure, and sufficiently comparable
+    environments. Document exclusions and their reasons rather than
+    silently removing inconvenient results.
+
+11. Publish a calibration conclusion only after the independent repetitions
+    are mutually consistent, the environment records are complete enough to
+    establish comparability, and the measurement method has been reviewed.
+    Record the evidence and rationale for every parameter decision. If the
+    evidence is insufficient, leave the parameter marked
+    `[寰呭疄娴嬫牎鍑哴`.
+
+A run is not suitable evidence for a calibration conclusion if its code
+revision or toolchain is unknown, its environment fingerprint is missing,
+its Criterion configuration differs without an explicit analysis, it has
+fewer than five independent process-level repetitions, it contains an
+unresolved environmental anomaly, or its scenario result is failed,
+unsupported, or otherwise not a valid measurement.
+
+## 5. Failure and Skip Semantics
+
+`ScenarioOutcome::Failed` represents a scenario failure. The NT-10 harness
+reports the failure and terminates the benchmark process with a non-zero
+exit status. Such a run must not be treated as a successful measurement.
+
+`ScenarioOutcome::Unsupported` represents a scenario that cannot currently
+be expressed using the available APIs. The harness reports it as
+`SKIPPED` and does not include it in Criterion timing. A skipped scenario
+is neither a passing test nor a successful performance measurement.
+
+Only `ScenarioOutcome::Measured` produces scenario timing data. Even a
+measured result is not, by itself, a calibration conclusion.
+
+## 6. Prohibited Interpretations
+
+- Do not describe a single Criterion output or a single process run as a
+  calibration conclusion.
+- Do not count an `Unsupported` scenario as passed, measured, or calibrated.
+- Do not compare performance numbers from two machines without recording
+  their environment fingerprints and evaluating whether the environments
+  are sufficiently comparable.
+- Do not treat the `Stable` in-run verdict as proof of stability across
+  independent process runs.
+- Do not promote any `[寰呭疄娴嬫牎鍑哴` parameter to a production default or
+  approved SLA value solely because a benchmark completed.
+- Do not interpret diagnostic metadata as a host identity or attestation.
+
+## 7. Open questions
+
+The following decisions require human review before calibration results can
+be approved:
+
+1. Which dedicated calibration machine will be the authoritative host, and
+   what hardware, operating system, storage, and isolation requirements
+   must it satisfy?
+2. Which supported mechanism should provide the linked SQLite version,
+   compile options, and runtime PRAGMAs without changing production APIs?
+3. How should the provisional relative MAD threshold be validated, and
+   should the final acceptance protocol include additional dispersion or
+   outlier criteria?
+4. Which independent process-level repetition count and Criterion
+   configuration should be adopted as the formal calibration standard?
+5. Who is authorized to review and approve parameter changes after the
+   measurement evidence is collected?
+6. What additional capability work items are required before the currently
+   unsupported transaction/WAL, physical cleanup, and crash-recovery
+   scenarios can be measured against production behavior?
diff --git a/benchmarks/brain-bench/benches/calibration/environment.rs b/benchmarks/brain-bench/benches/calibration/environment.rs
new file mode 100644
index 0000000000..6c7ee64f0e
--- /dev/null
+++ b/benchmarks/brain-bench/benches/calibration/environment.rs
@@ -0,0 +1,51 @@
+use std::path::PathBuf;
+use std::process::Command;
+
+/// Best-effort description of the environment in which a calibration run executes.
+///
+/// Fields that cannot be detected are represented by `None` or a conservative
+/// fallback value. This fingerprint is diagnostic metadata, not a host attestation.
+#[derive(Clone, Debug, PartialEq, Eq)]
+pub struct EnvironmentFingerprint {
+    pub os: String,
+    pub arch: String,
+    pub cpu_count: Option<usize>,
+    pub rustc_version: Option<String>,
+    pub sqlite_version: Option<String>,
+    pub target_dir: PathBuf,
+    pub profile: String,
+}
+
+/// Captures available environment metadata without making capture failures fatal.
+pub fn capture() -> EnvironmentFingerprint {
+    let cpu_count = std::thread::available_parallelism().ok().map(usize::from);
+
+    let rustc_version = Command::new("rustc")
+        .arg("--version")
+        .output()
+        .ok()
+        .filter(|output| output.status.success())
+        .and_then(|output| String::from_utf8(output.stdout).ok())
+        .map(|version| version.trim().to_owned())
+        .filter(|version| !version.is_empty());
+
+    let target_dir = std::env::var_os("CARGO_TARGET_DIR")
+        .map(PathBuf::from)
+        .unwrap_or_else(|| PathBuf::from("target"));
+
+    let profile = std::env::var("PROFILE")
+        .ok()
+        .or_else(|| option_env!("PROFILE").map(str::to_owned))
+        .filter(|value| !value.trim().is_empty())
+        .unwrap_or_else(|| "unknown".to_owned());
+
+    EnvironmentFingerprint {
+        os: std::env::consts::OS.to_owned(),
+        arch: std::env::consts::ARCH.to_owned(),
+        cpu_count,
+        rustc_version,
+        sqlite_version: None,
+        target_dir,
+        profile,
+    }
+}
diff --git a/benchmarks/brain-bench/benches/calibration/mod.rs b/benchmarks/brain-bench/benches/calibration/mod.rs
index aee8084b2a..1546cae087 100644
--- a/benchmarks/brain-bench/benches/calibration/mod.rs
+++ b/benchmarks/brain-bench/benches/calibration/mod.rs
@@ -19,6 +19,12 @@ use std::sync::atomic::{AtomicU64, Ordering};
 use std::sync::{Arc, Barrier};
 use std::time::{Duration, Instant};
 
+mod environment;
+mod stability;
+
+pub(super) use environment::{capture, EnvironmentFingerprint};
+pub(super) use stability::{assess_stability, StabilityVerdict};
+
 // -----------------------------------------------------------------------------
 // Calibration parameters
 // -----------------------------------------------------------------------------
diff --git a/benchmarks/brain-bench/benches/calibration/stability.rs b/benchmarks/brain-bench/benches/calibration/stability.rs
new file mode 100644
index 0000000000..e4c78774c9
--- /dev/null
+++ b/benchmarks/brain-bench/benches/calibration/stability.rs
@@ -0,0 +1,84 @@
+use std::time::Duration;
+
+/// Minimum number of independent repetitions required for a stability decision.
+pub const MINIMUM_REPETITIONS: usize = 5;
+
+/// Maximum permitted median absolute deviation relative to the sample median.
+///
+/// [寰呭疄娴嬫牎鍑哴 This threshold is provisional and must be validated on the
+/// dedicated calibration host.
+pub const RELATIVE_MAD_THRESHOLD: f64 = 0.05;
+
+/// Result of assessing the consistency of a set of benchmark repetitions.
+#[derive(Clone, Debug, PartialEq, Eq)]
+pub enum StabilityVerdict {
+    Stable,
+    Unstable { reason: String },
+    InsufficientSamples { have: usize, need: usize },
+}
+
+/// Assesses sample stability using the relative median absolute deviation.
+pub fn assess_stability(samples: &[Duration]) -> StabilityVerdict {
+    if samples.len() < MINIMUM_REPETITIONS {
+        return StabilityVerdict::InsufficientSamples {
+            have: samples.len(),
+            need: MINIMUM_REPETITIONS,
+        };
+    }
+
+    let mut values: Vec<f64> = samples.iter().map(Duration::as_secs_f64).collect();
+    values.sort_by(f64::total_cmp);
+
+    let Some(median_value) = median(&values) else {
+        return StabilityVerdict::Unstable {
+            reason: "Unable to calculate the sample median".to_owned(),
+        };
+    };
+
+    if median_value <= 0.0 {
+        return StabilityVerdict::Unstable {
+            reason: "The sample median must be greater than zero".to_owned(),
+        };
+    }
+
+    let mut deviations: Vec<f64> = values
+        .iter()
+        .map(|value| (value - median_value).abs())
+        .collect();
+    deviations.sort_by(f64::total_cmp);
+
+    let Some(median_absolute_deviation) = median(&deviations) else {
+        return StabilityVerdict::Unstable {
+            reason: "Unable to calculate the median absolute deviation".to_owned(),
+        };
+    };
+
+    let relative_median_deviation = median_absolute_deviation / median_value;
+
+    if relative_median_deviation <= RELATIVE_MAD_THRESHOLD {
+        StabilityVerdict::Stable
+    } else {
+        StabilityVerdict::Unstable {
+            reason: format!(
+                "Relative median absolute deviation {relative_median_deviation:.4} exceeds threshold {RELATIVE_MAD_THRESHOLD:.4}"
+            ),
+        }
+    }
+}
+
+/// Returns the median of an already sorted, non-empty slice.
+fn median(sorted_values: &[f64]) -> Option<f64> {
+    let middle = sorted_values.len() / 2;
+
+    if sorted_values.is_empty() {
+        return None;
+    }
+
+    if sorted_values.len() % 2 == 1 {
+        sorted_values.get(middle).copied()
+    } else {
+        let lower = sorted_values.get(middle.checked_sub(1)?)?;
+        let upper = sorted_values.get(middle)?;
+        Some((lower + upper) / 2.0)
+    }
+}
diff --git a/benchmarks/brain-bench/benches/nt10.rs b/benchmarks/brain-bench/benches/nt10.rs
index 049f2063b4..24b7f6ff05 100644
--- a/benchmarks/brain-bench/benches/nt10.rs
+++ b/benchmarks/brain-bench/benches/nt10.rs
@@ -16,13 +16,25 @@ use memory_storage_sqlite::fts5::{Fts5ConsistencyMode, Fts5SearchRequest};
 mod calibration;
 
 use calibration::{
-    benchmark_scope, measure, measure_operation, next_id, scope_for_tenant, tenant_scopes,
-    write_fixture, ScenarioOutcome, TemporaryDatabase, CONCURRENT_READ_COUNT, FIXED_DIGEST,
-    HUGE_SCOPE_COUNT, TENANT_COUNT,
+    assess_stability, benchmark_scope, capture, measure, measure_operation, next_id,
+    scope_for_tenant, tenant_scopes, write_fixture, EnvironmentFingerprint, ScenarioOutcome,
+    StabilityVerdict, TemporaryDatabase, CONCURRENT_READ_COUNT, FIXED_DIGEST, HUGE_SCOPE_COUNT,
+    TENANT_COUNT,
 };
 
 use std::time::Duration;
 
+use std::sync::Once;
+
+static ENVIRONMENT_REPORTED: Once = Once::new();
+
+fn report_environment_once() {
+    ENVIRONMENT_REPORTED.call_once(|| {
+        let fingerprint: EnvironmentFingerprint = capture();
+        eprintln!("NT-10 calibration environment: {fingerprint:#?}");
+    });
+}
+
 // -----------------------------------------------------------------------------
 // NT-10.1 Concurrent Forget + Read
 // -----------------------------------------------------------------------------
@@ -459,32 +471,46 @@ fn bench_scenario(
     benchmark_name: &'static str,
     scenario: fn() -> ScenarioOutcome,
 ) {
+    report_environment_once();
+
     match scenario() {
         ScenarioOutcome::Measured { .. } => {
             c.bench_function(benchmark_name, |b| {
                 b.iter_custom(|iterations| {
                     let mut elapsed = Duration::ZERO;
+                    let mut samples = Vec::new();
 
                     for _ in 0..iterations {
                         match scenario() {
                             ScenarioOutcome::Measured { latency, .. } => {
-                                elapsed += black_box(latency.total);
+                                let sample = black_box(latency.total);
+                                elapsed += sample;
+                                samples.push(sample);
                             }
                             ScenarioOutcome::Failed { reason, .. } => {
-                                panic!("{benchmark_name} failed: {reason}");
+                                eprintln!("{benchmark_name} failed: {reason}");
+                                std::process::exit(1);
                             }
                             ScenarioOutcome::Unsupported { reason, .. } => {
-                                panic!("{benchmark_name} became unsupported: {reason}");
+                                eprintln!("{benchmark_name} became unsupported: {reason}");
+                                std::process::exit(1);
                             }
                         }
                     }
 
+                    let verdict: StabilityVerdict = assess_stability(&samples);
+                    eprintln!(
+                        "{benchmark_name}: stability={verdict:?}, samples={}",
+                        samples.len()
+                    );
+
                     elapsed
                 })
             });
         }
         ScenarioOutcome::Failed { reason, .. } => {
-            panic!("{benchmark_name} failed before Criterion measurement: {reason}");
+            eprintln!("{benchmark_name} failed before Criterion measurement: {reason}");
+            std::process::exit(1);
         }
         ScenarioOutcome::Unsupported { reason, .. } => {
             eprintln!("SKIPPED {benchmark_name}: unsupported: {reason}");
diff --git a/scripts/check_bilingual_docs.py b/scripts/check_bilingual_docs.py
index 9cf5fae2d8..b6c54ab577 100644
--- a/scripts/check_bilingual_docs.py
+++ b/scripts/check_bilingual_docs.py
@@ -35,6 +35,16 @@ OUTSIDE_ROOT_EXCLUSIONS: dict[str, tuple[str, str]] = {
         "鍩哄噯娴嬭瘯鍖呯殑浣跨敤璇存槑涓庢鏋舵敞璁版弿杩扮绾垮疄楠屾満鍒讹紝鑰岄潪鏋舵瀯濂戠害鎴栧喅绛栵紱"
         "GOV-DOC-002 鑼冨洿鐧昏琛ㄥ凡灏?benchmarks 鏍圭洰褰曟槑纭帓闄や负闈炴灦鏋勬枃妗ｃ€?,
     ),
+    "benchmarks/brain-bench/CALIBRATION.md": (
+        "This file documents the reproducible measurement procedure for the "
+        "brain-bench benchmark only. Its thresholds remain provisional and "
+        "explicitly require human review; it does not establish architecture "
+        "contracts, production defaults, or approved SLAs. The benchmarks root "
+        "is excluded as not-documentation in the GOV-DOC-002 scope registry.",
+        "鏈枃浠朵粎璁板綍 brain-bench 鐨勫彲澶嶇幇瀹炴祴娴佺▼锛涘叾涓槇鍊间粛涓烘殏瀹氬€硷紝鏄庣‘瑕佹眰浜哄伐瀹℃煡锛?
+        "涓嶅缓绔嬫灦鏋勫绾︺€佺敓浜ч粯璁ゅ€兼垨鑾锋壒 SLA銆侴OV-DOC-002 鑼冨洿鐧昏琛ㄥ皢 benchmarks "
+        "鏍圭洰褰曟帓闄や负闈炴灦鏋勬枃妗ｃ€?,
+    ),
 }
 
 
diff --git a/scripts/ci/bind_claim_to_pull_request.py b/scripts/ci/bind_claim_to_pull_request.py
index fac8a94664..2a3490cc7a 100644
--- a/scripts/ci/bind_claim_to_pull_request.py
+++ b/scripts/ci/bind_claim_to_pull_request.py
@@ -17,7 +17,7 @@ import urllib.error
 import urllib.request
 from datetime import datetime, timezone
 
-AID_RE = re.compile(r"AID-[0-9]{4}-[0-9]{3}\Z")
+AID_RE = re.compile(r"AID-[0-9]{4}-[0-9]{3,4}\Z")
 EVENT_ID_RE = re.compile(r"[0-9A-Za-z-]+\Z")
 CLAIM_PREFIX = "refs/heads/aid-claims/"
 EVENT_PREFIX = "refs/heads/aid-claim-events/"
diff --git a/scripts/ci/check_repository_hygiene.py b/scripts/ci/check_repository_hygiene.py
index a391f257ee..917dfe8e63 100644
--- a/scripts/ci/check_repository_hygiene.py
+++ b/scripts/ci/check_repository_hygiene.py
@@ -204,7 +204,7 @@ FULL_SHA_RE = re.compile(r"[0-9a-fA-F]{40}\Z")
 # constant -- pinning it to one value would reject next year's first item,
 # which is a rule nobody would remember to edit.
 WORK_ITEM_MANIFEST_RE = re.compile(
-    r"14-ai-development/work-items/AID-\d{4}-\d{3}/manifest\.yaml"
+    r"14-ai-development/work-items/AID-\d{4}-\d{3,4}/manifest\.yaml"
 )
 
 # The schema registry is the one file directly under work-items/ that is not a
diff --git a/scripts/ci/test_work_item_id_width.py b/scripts/ci/test_work_item_id_width.py
index 3f9c975e8c..945ed3016c 100644
--- a/scripts/ci/test_work_item_id_width.py
+++ b/scripts/ci/test_work_item_id_width.py
@@ -24,6 +24,8 @@ import check_work_item_registry as registry
 import check_work_item_manifest_schema as manifest_schema
 import claim_work_item as legacy_claim
 import render_work_item_index as index_renderer
+import bind_claim_to_pull_request as claim_binding
+import check_repository_hygiene as hygiene
 
 
 SCHEMA_PATH = (
@@ -242,6 +244,32 @@ class AIDIdentifierWidthTests(unittest.TestCase):
                 claim_tool.AID_RE.fullmatch(work_item_id)
             )
 
+    def test_claim_binding_accepts_four_digit_suffix(self):
+        for work_item_id in ("AID-2026-1000", "AID-2026-9999"):
+            self.assertTrue(
+                claim_binding.AID_RE.fullmatch(work_item_id)
+            )
+
+        for work_item_id in ("AID-2026-99", "AID-2026-10000"):
+            self.assertIsNone(
+                claim_binding.AID_RE.fullmatch(work_item_id)
+            )
+
+    def test_new_file_admission_accepts_four_digit_manifest(self):
+        for work_item_id in ("AID-2026-1000", "AID-2026-9999"):
+            path = f"{ROOT}/{work_item_id}/manifest.yaml"
+
+            self.assertTrue(
+                hygiene.WORK_ITEM_MANIFEST_RE.fullmatch(path)
+            )
+
+        for work_item_id in ("AID-2026-99", "AID-2026-10000"):
+            path = f"{ROOT}/{work_item_id}/manifest.yaml"
+
+            self.assertIsNone(
+                hygiene.WORK_ITEM_MANIFEST_RE.fullmatch(path)
+            )
+
 
 if __name__ == "__main__":
     unittest.main()
```

## 已通过的门禁（真实结果）

```text
rust-workspace-test                              success
BMCP conformance suite (hard gate)               success
GOV-DOC-001 structural checks                    success
Test reachability                                success
Module documentation map (hard gate)             success
Prompt-to-commit trace (ratchet)                 success
Work Item registry validator (hard gate)         success
Schema non-empty audit (hard gate)               success
Bilingual docs coverage (ratchet)                success
Branch freshness vs base                         success
crate-layering                                   success
public-api-snapshot                              success
rt-gates                                         success
```

本机实测：

```text
cargo check   -p brain-bench --all-targets --offline            exit 0
cargo clippy  -p brain-bench --all-targets --offline -- -D warnings  exit 0, zero warnings
cargo fmt     -p brain-bench -- --check                          exit 0
python -m unittest scripts.ci.test_work_item_id_width            8 tests OK
```

## 仍然红、且与本 PR 无关或非必需上下文

```text
Work Item manifest schema (read-only baseline)
  new_manifest_noncompliance: 1 -> AID-2026-801 documentation[4].path not in git tree:
  crates/memory-compiler/tests/authoritative_fence_suppression.rs
GOV-DOC-002 metadata checks        (非必需上下文)
Session Evidence                   (issue #2184 缺 policy-effective 声明)
Repository hygiene (hard gate)     (本 PR 已修 4 位 AID 准入；残余为 main 上既有 index 条目)
```

## CALIBRATION.md 全文（逐字，供你审查其与代码是否一致）

```markdown
# NT-10 Reproducible Calibration Protocol

## 1. Purpose and Boundaries

This document defines a reproducible procedure for collecting and evaluating
NT-10 benchmark measurements. It does not declare any parameter calibrated,
establish a production default, or approve an SLA value.

All benchmark parameters marked `[待实测校准]` remain provisional. Their
current values are measurement settings only. They must not be treated as
validated production configuration.

The calibration harness exercises existing production APIs. It does not
change production retrieval behavior or establish performance guarantees for
scenarios that the current APIs cannot express.

## 2. Environment Fingerprint

The benchmark captures an `EnvironmentFingerprint` at startup and prints it
to standard error. The fingerprint is diagnostic metadata intended to help
describe and compare measurement environments. It is not a host attestation,
cryptographic identity, or proof that two runs used identical hardware.

The fields are:

| Field | Meaning |
|---|---|
| `os` | Operating system identifier reported by `std::env::consts::OS`. |
| `arch` | Target architecture identifier reported by `std::env::consts::ARCH`. |
| `cpu_count` | Number of logical CPUs available to the process, when `std::thread::available_parallelism()` succeeds. |
| `rustc_version` | Rust compiler version string obtained by running `rustc --version`; unavailable or unsuccessful execution is represented by `None`. |
| `sqlite_version` | SQLite version metadata. It is currently always `None` because the benchmark's available storage API does not expose the linked SQLite version. |
| `target_dir` | `CARGO_TARGET_DIR` when set, otherwise the relative fallback path `target`. |
| `profile` | The `PROFILE` environment value, then the compile-time `PROFILE` value if available, otherwise `unknown`. |

A missing field is not evidence that the corresponding environment component
does not exist. It means the current capture mechanism could not provide that
value. In particular, `target_dir` is a best-effort value and must not be
treated as proof of the actual Cargo target directory if the environment does
not expose it.

Record the complete fingerprint output with every calibration run. Also
record relevant host and runtime details that the fingerprint does not
capture, including CPU model and microcode, physical and logical core counts,
memory, firmware, operating system and kernel version, storage device and
filesystem, CPU governor and frequency behavior, NUMA configuration, SQLite
compile options and PRAGMAs when independently available, and background
system load.

## 3. Stability Assessment

The stability assessor uses these constants:

- `MINIMUM_REPETITIONS = 5`
- `RELATIVE_MAD_THRESHOLD = 0.05`

The threshold is provisional and remains `[待实测校准]`. It must be validated
using repeated measurements on the selected calibration host before it is
used as an acceptance criterion for calibrated values.

For a sorted sample set \(x_1, \ldots, x_n\), the median is:

\[
m = \operatorname{median}(x_1, \ldots, x_n)
\]

The median absolute deviation (MAD) is:

\[
\operatorname{MAD}
= \operatorname{median}(|x_1-m|, \ldots, |x_n-m|)
\]

The relative median absolute deviation is:

\[
\operatorname{RelativeMAD} = \frac{\operatorname{MAD}}{m}
\]

The assessor requires at least five samples and a strictly positive median.
When those preconditions hold, it returns `Stable` if
`RelativeMAD <= RELATIVE_MAD_THRESHOLD`; otherwise it returns `Unstable`.

`StabilityVerdict` has three variants:

- `Stable`: the supplied samples meet the current relative MAD threshold.
  This is a result of the implemented calculation, not proof of
  cross-machine reproducibility or production readiness.
- `Unstable { reason }`: the samples cannot be assessed, the median is not
  positive, or the relative MAD exceeds the threshold. The reason describes
  the detected condition.
- `InsufficientSamples { have, need }`: fewer than the required five samples
  were supplied. No stability conclusion is made.

### Interpretation of the current benchmark wiring

The current `nt10.rs` integration collects `latency.total` from each
`ScenarioOutcome::Measured` returned during Criterion's `iter_custom` loop.
Those values are passed to `assess_stability` and printed in a
`stability=...` diagnostic line.

Consequently, the current `MINIMUM_REPETITIONS` check applies to the samples
collected inside that Criterion measurement loop. It does not aggregate five
independent process launches or five independently initialized calibration
sessions. A `Stable` result from this line is therefore an in-run diagnostic
for the collected iteration samples, not a substitute for independent
repetitions of the complete benchmark process.

For calibration evidence, perform independent process-level repetitions as
described below, preserve each run's output, and assess consistency across
those runs as a separate analysis step. Do not interpret the in-run verdict
as that cross-run assessment.

## 4. Reproducible Procedure

Follow these steps when collecting calibration evidence.

1. Start from a clean checkout of the intended commit. Record the full commit
   SHA, branch, and whether the working tree is clean. Do not compare results
   from different code revisions as if they were the same benchmark.

2. Fix the Rust toolchain. Record the exact `rustc -Vv` and `cargo -V`
   output, the installed toolchain identifier, and the target triple. Use the
   same toolchain and target for every run being compared.

3. Set `CARGO_TARGET_DIR` to one fixed, recorded absolute path. Keep the
   target directory consistent across the compared runs. Record the Cargo
   profile and any relevant profile environment variables and `RUSTFLAGS`.

4. Build and check the benchmark using the recorded toolchain. For example:

   ```bash
   cargo check -p brain-bench --all-targets --offline
   cargo clippy -p brain-bench --all-targets --offline -- -D warnings
   ```

   Record the exact commands and exit statuses. Do not modify source files
   between the check and the measurement runs.

5. Prepare a quiet, dedicated calibration environment. Close unrelated
   workloads, prevent concurrent benchmark jobs, and record CPU governor,
   affinity, NUMA policy, thermal or frequency throttling, memory pressure,
   swap activity, and storage conditions. Do not silently discard a run
   affected by an environmental anomaly; record the anomaly and classify the
   run as unsuitable for calibration if it invalidates comparability.

6. Capture the environment fingerprint and the additional host metadata
   before measurement. Retain the standard output and standard error of
   every run. The `NT-10 calibration environment` report is emitted to
   standard error.

7. Run the NT-10 benchmark with a fixed Criterion configuration. Record the
   exact command, including sample size, warm-up duration, and measurement
   duration. Use the same settings for all runs in a comparison. Do not
   shorten the measurement merely to obtain a result more quickly.

8. Perform at least five independent process-level repetitions. Start each
   repetition from a consistently prepared fixture and environment. Record
   the start time, end time, process exit status, and output paths for every
   repetition. If fixture state can persist between runs, reset it using the
   same documented procedure before each repetition.

9. Inspect standard error for each scenario's
   `stability=...` diagnostic line. Preserve the complete line, including
   the verdict and sample count. Treat `InsufficientSamples` as no stability
   conclusion and `Unstable` as a failed stability assessment. A `Stable`
   line is only the in-run assessment described above; independently compare
   the process-level repetitions before drawing a calibration conclusion.

10. Review the Criterion output for each scenario and retain its reported
    estimate and confidence interval together with the raw run artifacts.
    Compare only runs with matching code revision, toolchain, benchmark
    configuration, fixture procedure, and sufficiently comparable
    environments. Document exclusions and their reasons rather than
    silently removing inconvenient results.

11. Publish a calibration conclusion only after the independent repetitions
    are mutually consistent, the environment records are complete enough to
    establish comparability, and the measurement method has been reviewed.
    Record the evidence and rationale for every parameter decision. If the
    evidence is insufficient, leave the parameter marked
    `[待实测校准]`.

A run is not suitable evidence for a calibration conclusion if its code
revision or toolchain is unknown, its environment fingerprint is missing,
its Criterion configuration differs without an explicit analysis, it has
fewer than five independent process-level repetitions, it contains an
unresolved environmental anomaly, or its scenario result is failed,
unsupported, or otherwise not a valid measurement.

## 5. Failure and Skip Semantics

`ScenarioOutcome::Failed` represents a scenario failure. The NT-10 harness
reports the failure and terminates the benchmark process with a non-zero
exit status. Such a run must not be treated as a successful measurement.

`ScenarioOutcome::Unsupported` represents a scenario that cannot currently
be expressed using the available APIs. The harness reports it as
`SKIPPED` and does not include it in Criterion timing. A skipped scenario
is neither a passing test nor a successful performance measurement.

Only `ScenarioOutcome::Measured` produces scenario timing data. Even a
measured result is not, by itself, a calibration conclusion.

## 6. Prohibited Interpretations

- Do not describe a single Criterion output or a single process run as a
  calibration conclusion.
- Do not count an `Unsupported` scenario as passed, measured, or calibrated.
- Do not compare performance numbers from two machines without recording
  their environment fingerprints and evaluating whether the environments
  are sufficiently comparable.
- Do not treat the `Stable` in-run verdict as proof of stability across
  independent process runs.
- Do not promote any `[待实测校准]` parameter to a production default or
  approved SLA value solely because a benchmark completed.
- Do not interpret diagnostic metadata as a host identity or attestation.

## 7. Open questions

The following decisions require human review before calibration results can
be approved:

1. Which dedicated calibration machine will be the authoritative host, and
   what hardware, operating system, storage, and isolation requirements
   must it satisfy?
2. Which supported mechanism should provide the linked SQLite version,
   compile options, and runtime PRAGMAs without changing production APIs?
3. How should the provisional relative MAD threshold be validated, and
   should the final acceptance protocol include additional dispersion or
   outlier criteria?
4. Which independent process-level repetition count and Criterion
   configuration should be adopted as the formal calibration standard?
5. Who is authorized to review and approve parameter changes after the
   measurement evidence is collected?
6. What additional capability work items are required before the currently
   unsupported transaction/WAL, physical cleanup, and crash-recovery
   scenarios can be measured against production behavior?
```

## 审查要求

1. 逐条判断：本 PR 是否可以在 `AID-2026-1000` 的名义下合并（只含校准协议、环境指纹、稳定性判定、治理记录；不含生产 crate 变更）。
2. 指出任何**阻断性**缺陷：与真实代码不一致的文档陈述、会被后续门禁判红的设计、`[待实测校准]` 被隐性当成已校准、稳定性判定的统计错误、`Unsupported`/`Failed` 语义被曲解。
3. 对每条缺陷给出：文件、位置（函数名或小节）、为什么错、期望的正确表述（不要给完整补丁，只要精确到句的修正指令）。
4. 给出最终裁决：`APPROVE` / `APPROVE WITH FOLLOW-UP` / `CHANGES REQUIRED`，并列出 follow-up 清单（若无可写 none）。

## 输出格式（严格 3 段）

1. `## Verdict`：一行裁决
2. `## Blocking defects`：编号列表，每条含文件/位置/原因/修正指令；无则写 `none`
3. `## Follow-ups`：编号列表；无则写 `none`

不要 em dash，不要客套话，不要重复 diff 内容。
<!-- END p-s43-review.md -->

<!-- BEGIN p-s44-fix.md -->

## Dispatch 2 of 2: corrected files for the post-merge defects and the four-digit AID admission fix

# 任务：AID-2026-1100 收敛修正（PR #2595 合并后遗留缺陷 + 4 位 AID 准入）

AID-2026-1000 的 PR #2595 已被合并进 `main`，但合并快照里留下两类真实缺陷。现在由你产出修正内容，我机械落盘。

## 缺陷 A：治理记录里残留未替换令牌（已合并进 main）

`14-ai-development/work-items/AID-2026-1000/session-evidence.md` 在 main 上仍含 `__PROMPT_SHA256__`、`__PROMPT_BLOB_SHA__`。真实值：

- `prompt-v1.md` SHA-256：`ca6521df96f1a267b1300c4a75a1e6b0fd46a49e8214db6f0248c7221458db7b`
- Git blob：`141c0043145e4b63cbc694e3188f6e8dd7efff68`
- 字节数：48061

## 缺陷 B：审查裁决 CHANGES REQUIRED 的三条（逐字摘录）

1. `stability.rs` 的 `MINIMUM_REPETITIONS` 注释把样本称为 "independent repetitions"，但 `nt10.rs::bench_scenario` 传入的是单次 `iter_custom` 内的逐次 `latency.total`，不是独立进程级重复。修正指令：注释改为 "minimum number of samples"，明确不代表独立进程级重复。
2. `nt10.rs` 测量循环内若后续调用返回 `Unsupported`，代码 `process::exit(1)`；而 `CALIBRATION.md` 第 5 节笼统说 `Unsupported` 会 `SKIPPED` 且不参与计时。修正指令：统一策略或精确限定 `SKIPPED` 只适用于测量前的初始判定，并说明测量期间状态变化的终止语义。
3. 审查方看到 diff 里中文乱码 `[寰呭疄娴嬫牎鍑哴`。已实测证伪：`main` 上 `benchmarks/brain-bench/CALIBRATION.md`、`00-governance/document-scope-registry.yaml`、`scripts/check_bilingual_docs.py` 三个 blob 均为合法 UTF-8，`待实测校准` 出现 1 次、乱码串 0 次。此项无需修改，但你在新文档里仍需保证 `[待实测校准]` 逐字正确。

## 当前 main 上的真实文件内容（逐字）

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

`benchmarks/brain-bench/benches/nt10.rs` 的 `bench_scenario`（逐字）：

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

`benchmarks/brain-bench/CALIBRATION.md` 第 5 节（逐字）：

```markdown
## 5. Failure and Skip Semantics

`ScenarioOutcome::Failed` represents a scenario failure. The NT-10 harness
reports the failure and terminates the benchmark process with a non-zero
exit status. Such a run must not be treated as a successful measurement.

`ScenarioOutcome::Unsupported` represents a scenario that cannot currently
be expressed using the available APIs. The harness reports it as
`SKIPPED` and does not include it in Criterion timing. A skipped scenario
is neither a passing test nor a successful performance measurement.

Only `ScenarioOutcome::Measured` produces scenario timing data. Even a
measured result is not, by itself, a calibration conclusion.

```

`14-ai-development/work-items/AID-2026-1000/manifest.yaml`（结构模板，逐字）：

```yaml
work_item_id: AID-2026-1000
title: "Deliver the second NT-10 batch: reproducible calibration protocol, environment fingerprint, and stability assessment for #2184"
class: BENCH/TEST
risk: R2
risk_rationale: "The work adds diagnostic environment metadata, benchmark stability assessment, and a reproducible calibration protocol. Incorrect interpretation could produce misleading performance conclusions, but the implementation remains confined to the offline benchmark harness and its governance documentation. Production crates, production retrieval paths, and calibration parameter values remain unchanged."
status: DISPATCHED
id_status: PROVISIONAL
sponsor: USER-PRINCIPAL-DELEGATED
accountable_owner: USER-PRINCIPAL-DELEGATED
acceptance_authority: NOT_ASSIGNED
attribution: "user-authorized operator (delegated by account owner)"
date: "2026-12-03"
repository: oahcom/AiMemoryBrainArchitecture
base_branch: main
base_commit_sha: "79e418d671d917ef49d6b18d693c26ba5cf3b925"
tracking_issue: "#2184"
prompt_file: "14-ai-development/work-items/AID-2026-1000/prompt-v1.md"
prompt_sha256: "ca6521df96f1a267b1300c4a75a1e6b0fd46a49e8214db6f0248c7221458db7b"
prompt_file_blob_sha: "141c0043145e4b63cbc694e3188f6e8dd7efff68"
prompt_commit_trace_initial_registration: true

scope:
  objective: >-
    Deliver the second batch of the NT-10 offline calibration work for
    tracking issue #2184. Add best-effort environment fingerprint capture,
    an explicit stability assessment for collected benchmark samples, and
    a reproducible calibration protocol. Keep the work confined to the
    benchmark harness and governance records. Do not change production
    crates, production retrieval paths, or provisional calibration values.
  in_scope:
    - "benchmarks/brain-bench/benches/calibration/environment.rs"
    - "benchmarks/brain-bench/benches/calibration/stability.rs"
    - "benchmarks/brain-bench/benches/calibration/mod.rs"
    - "benchmarks/brain-bench/benches/nt10.rs"
    - "benchmarks/brain-bench/CALIBRATION.md"
    - "14-ai-development/work-items/AID-2026-1000/"
    - "14-ai-development/work-items/INDEX.md"
  out_of_scope:
    - "Modification of files under crates/."
    - "Changes to production retrieval paths or production retrieval behavior."
    - "Adding dependencies or unsafe code."
    - "Treating any [待实测校准] parameter as an established or calibrated value."
    - "Claiming that an Unsupported scenario is a passing test or successful measurement."
    - "Claiming calibration conclusions without dedicated-host measurements and independent repetitions."
  contract:
    benchmark_package: "benchmarks/brain-bench"
    benchmark_suite: "NT-10"
    environment_fingerprint: "Best-effort diagnostic metadata captured by the benchmark harness; not host attestation"
    stability_assessment: "Relative median absolute deviation with a minimum of five collected samples and a provisional 0.05 threshold"
    unsupported_scenarios: "Remain explicitly represented by ScenarioOutcome::Unsupported and are not timed"
    production_crates: unchanged
    production_retrieval_paths: unchanged
    calibration_parameters: unchanged
    calibration_conclusions: "None established by this work"

evidence:
  - type: gate
    description: >-
      cargo +1.100.1-x86_64-pc-windows-gnu check -p brain-bench
      --all-targets --offline completed successfully with exit code 0.
    path: "benchmarks/brain-bench"
    verification_status: VERIFIED
  - type: gate
    description: >-
      cargo +1.100.1-x86_64-pc-windows-gnu clippy -p brain-bench
      --all-targets --offline -- -D warnings completed with exit code 0,
      with zero errors and zero warnings.
    path: "benchmarks/brain-bench"
    verification_status: VERIFIED
  - type: gate
    description: >-
      cargo +1.100.1-x86_64-pc-windows-gnu fmt -p brain-bench -- --check
      completed successfully with exit code 0.
    path: "benchmarks/brain-bench"
    verification_status: VERIFIED

documentation:
  - path: "benchmarks/brain-bench/CALIBRATION.md"
    relationship: implementation
  - path: "benchmarks/brain-bench/benches/calibration/environment.rs"
    relationship: implementation
  - path: "benchmarks/brain-bench/benches/calibration/stability.rs"
    relationship: implementation
  - path: "benchmarks/brain-bench/benches/calibration/mod.rs"
    relationship: implementation
  - path: "benchmarks/brain-bench/benches/nt10.rs"
    relationship: implementation
  - path: "14-ai-development/work-items/AID-2026-1000/prompt-v1.md"
    relationship: reference
  - path: "14-ai-development/work-items/AID-2026-1000/session-evidence.md"
    relationship: evidence

session_evidence:
  - role: implementation_authoring
    implementing_ai_session: "6b0ffd99-d1f4-83e9-bde1-59fe4c5805f5"
    session_reference_status: RECORDED
    issue_refs:
      - "#2184"
    session_evidence_ref: "14-ai-development/work-items/AID-2026-1000/session-evidence.md"
    executed_prompt_snapshot_file: "14-ai-development/work-items/AID-2026-1000/prompt-v1.md"
    executed_prompt_sha256: "ca6521df96f1a267b1300c4a75a1e6b0fd46a49e8214db6f0248c7221458db7b"
    executed_prompt_blob_sha: "141c0043145e4b63cbc694e3188f6e8dd7efff68"
    executed_prompt_bytes: 48061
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
    Delivered the second NT-10 calibration batch. Added best-effort
    EnvironmentFingerprint capture and a stability assessment using
    the relative median absolute deviation of collected samples. Wired
    environment reporting and stability verdict output into the NT-10
    benchmark harness, and added the reproducible calibration protocol
    in CALIBRATION.md.

    The environment fingerprint and stability assessment have passed
    local check, Clippy, and formatting gates on the recorded Windows
    toolchain. They have not been validated on a dedicated calibration
    machine. The SQLite version field remains unavailable through the
    current API and is reported as None. The relative MAD threshold
    remains [待实测校准]. No calibration parameter has been established
    or changed by this work.

    The code was produced by the recorded implementation-authoring
    session. The local operator performed mechanical file placement and
    ran the reported verification commands. No cargo bench command was
    run for this batch, and no benchmark measurements were collected.
  files_changed:
    - "benchmarks/brain-bench/benches/calibration/environment.rs"
    - "benchmarks/brain-bench/benches/calibration/stability.rs"
    - "benchmarks/brain-bench/benches/calibration/mod.rs"
    - "benchmarks/brain-bench/benches/nt10.rs"
    - "benchmarks/brain-bench/CALIBRATION.md"
    - "14-ai-development/work-items/AID-2026-1000/prompt-v1.md"
    - "14-ai-development/work-items/AID-2026-1000/manifest.yaml"
    - "14-ai-development/work-items/AID-2026-1000/session-evidence.md"
    - "14-ai-development/work-items/INDEX.md"
  tests:
    - "PASS: cargo +1.100.1-x86_64-pc-windows-gnu check -p brain-bench --all-targets --offline."
    - "PASS: cargo +1.100.1-x86_64-pc-windows-gnu clippy -p brain-bench --all-targets --offline -- -D warnings: zero errors, zero warnings."
    - "PASS: cargo +1.100.1-x86_64-pc-windows-gnu fmt -p brain-bench -- --check."
    - "NOT RUN: cargo bench; no benchmark measurements were collected."
```

`14-ai-development/work-items/AID-2026-1000/session-evidence.md`（结构模板，逐字）：

```markdown
# Session Evidence: AID-2026-1000

## Work Item

- Work item: `AID-2026-1000`
- Tracking issue: `#2184`
- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base branch: `main`
- Base commit supplied for this work: `35ad625755`
- Claim reference: `refs/heads/aid-claims/AID-2026-1000`
- Claim expiry: `2026-12-17`
- Claim ledger: projected into `work-item-claims`

## Machine-readable identity

```text
implementing_ai_session: 6b0ffd99-d1f4-83e9-bde1-59fe4c5805f5
session_reference_status: RECORDED
```

## Implementation Authoring Session

- Role: `implementation_authoring`
- ChatGPT session ID: `6b0ffd99-d1f4-83e9-bde1-59fe4c5805f5`
- Session reference status: `RECORDED`
- Issue reference: `#2184`

The implementation code and documentation in this work item were produced
by the recorded ChatGPT implementation-authoring session. The local
operator performed mechanical file placement and executed the local
verification commands. The operator's file placement and command execution
are not represented as ChatGPT tool execution.

## Prompt Delivery Records

The following three prompts were delivered during this work. Their contents
were combined into the registered `prompt-v1.md` snapshot for this work item.

| Prompt file | Purpose |
|---|---|
| `p-s37-batch2.md` | Defined the second-batch scope for the reproducible NT-10 calibration protocol and supporting evidence. |
| `p-s38d-relayout.md` | Re-targeted the environment and stability modules to the repository's updated `benches/calibration/` layout. |
| `p-s40-wire-bench.md` | Connected environment fingerprint reporting and stability assessment to the NT-10 benchmark harness. |

- Executed prompt snapshot: `14-ai-development/work-items/AID-2026-1000/prompt-v1.md`
- Prompt SHA-256: `ca6521df96f1a267b1300c4a75a1e6b0fd46a49e8214db6f0248c7221458db7b`
- Prompt Git blob SHA: `141c0043145e4b63cbc694e3188f6e8dd7efff68`
- Prompt snapshot size: `48061` bytes

The prompt snapshot is the provenance record for the combined instructions.
The individual delivery filenames above identify the three constituent
prompt deliveries and their purposes.

## Delivered Files

- `benchmarks/brain-bench/benches/calibration/environment.rs`
- `benchmarks/brain-bench/benches/calibration/stability.rs`
- `benchmarks/brain-bench/benches/calibration/mod.rs`
- `benchmarks/brain-bench/benches/nt10.rs`
- `benchmarks/brain-bench/CALIBRATION.md`
- `14-ai-development/work-items/AID-2026-1000/manifest.yaml`
- `14-ai-development/work-items/AID-2026-1000/session-evidence.md`
- `14-ai-development/work-items/AID-2026-1000/prompt-v1.md`
- `14-ai-development/work-items/INDEX.md`

## Verification Evidence

The local operator reported the following command results:

| Command | Result |
|---|---|
| `cargo +1.100.1-x86_64-pc-windows-gnu check -p brain-bench --all-targets --offline` | PASS, exit code 0 |
| `cargo +1.100.1-x86_64-pc-windows-gnu clippy -p brain-bench --all-targets --offline -- -D warnings` | PASS, exit code 0, zero errors and zero warnings |
| `cargo +1.100.1-x86_64-pc-windows-gnu fmt -p brain-bench -- --check` | PASS, exit code 0 |

These results are recorded as operator-reported local verification. They
were not executed by the ChatGPT authoring session.

No `cargo bench` command was run for this batch. No benchmark measurements,
Criterion intervals, or calibration values were collected.

## Not claimed

- No `[待实测校准]` parameter is calibrated, approved, or promoted to a production default.
- The environment fingerprint and stability assessment have not been validated on a dedicated calibration machine.
- The current `sqlite_version` field remains `None` because the available API does not expose the linked SQLite version.
- The in-run stability verdict is not claimed to establish consistency across independent process-level repetitions.
- No NT-10 scenario is claimed to have produced a new measurement in this batch.
- No unsupported scenario is claimed as passed or measured.
- No production crate or production retrieval path was modified.
- No `cargo bench` result or performance conclusion is claimed.

## Review Status

- Review required: `true`
- Review status: `PENDING`
- Reviewer identity: `NOT_ASSIGNED`
- Reviewed base SHA: not recorded
- Reviewed head SHA: not recorded
```

## 本 PR 还要包含的 CI 修复（已由操作者机械应用，内容仅此两处加测试）

`scripts/ci/bind_claim_to_pull_request.py`：`AID_RE` 由 `AID-[0-9]{4}-[0-9]{3}\Z` 改为 `AID-[0-9]{4}-[0-9]{3,4}\Z`。
`scripts/ci/check_repository_hygiene.py`：`WORK_ITEM_MANIFEST_RE` 由 `AID-\d{4}-\d{3}` 改为 `AID-\d{4}-\d{3,4}`。
`scripts/ci/test_work_item_id_width.py`：新增 2 个用例覆盖上述两处。

## 需要你产出

### 1. `benchmarks/brain-bench/benches/calibration/stability.rs` 完整文件

保持现有逻辑与公开 API 不变，只改注释措辞，使"样本"不再被描述为独立进程级重复；`[待实测校准]` 标记保留。

### 2. `nt10.rs` 中 `bench_scenario` 的完整替换版本

统一 `Unsupported` 语义：给出明确且可实现的行为，并在 `eprintln!` 文本里区分"测量前 skip"与"测量中变为 unsupported"。不得 `unwrap`/`panic`，不得改变 Criterion 配置，不得改动其它函数。

### 3. `CALIBRATION.md` 第 5 节的完整替换文本

与新 `bench_scenario` 行为逐字对齐；只输出这一节的全文（从 `## 5.` 到 `## 6.` 之前）。

### 4. `14-ai-development/work-items/AID-2026-1100/manifest.yaml` 完整文件

- 结构照抄上面的模板，顶层键一个不少、一个不多。
- `work_item_id: AID-2026-1100`，`tracking_issue: "#2184"`。
- `base_commit_sha: "__BASE_COMMIT_SHA__"`、`prompt_sha256: "__PROMPT_SHA256__"`、`prompt_file_blob_sha: "__PROMPT_BLOB_SHA__"` 三个令牌逐字保留。
- `prompt_file: "14-ai-development/work-items/AID-2026-1100/prompt-v1.md"`。
- `scope.in_scope` 精确列出：`benchmarks/brain-bench/benches/calibration/stability.rs`、`benchmarks/brain-bench/benches/nt10.rs`、`benchmarks/brain-bench/CALIBRATION.md`、`14-ai-development/work-items/AID-2026-1000/session-evidence.md`、`scripts/ci/bind_claim_to_pull_request.py`、`scripts/ci/check_repository_hygiene.py`、`scripts/ci/test_work_item_id_width.py`、`14-ai-development/work-items/AID-2026-1100/`、`14-ai-development/work-items/INDEX.md`。
- `class: BENCH/TEST`，`risk: R2`，`status: DISPATCHED`，`id_status: PROVISIONAL`，`review.status: PENDING`，`implementation.status: IMPLEMENTED`。
- `evidence` 只写已发生的真实事实：本机的 check/clippy/fmt 结果由操作者提供前请用 `verification_status: PENDING`，不要伪造 VERIFIED；`AID-2026-1000` 治理记录令牌修复与 4 位 AID 准入属结构性修复，可写为 VERIFIED 但描述要精确到文件。
- 不得出现 em dash。

### 5. `14-ai-development/work-items/AID-2026-1100/session-evidence.md` 完整文件

结构照抄模板，必须包含：

- `## Machine-readable identity` 小节，```text 围栏内逐字两行：`implementing_ai_session: 6b0ffd99-d1f4-83e9-bde1-59fe4c5805f5` 与 `session_reference_status: RECORDED`（只能出现一次）。
- 会话 ID 同为 `6b0ffd99-d1f4-83e9-bde1-59fe4c5805f5`。
- 明确记录：本工作项修正 PR #2595 合并后的三个缺陷（令牌未替换、注释语义、Unsupported 路径语义），并说明审查裁决来自同一会话。
- `## Not claimed`：不主张任何校准数值、不主张跨进程稳定性结论、不主张 Unsupported 场景通过。

## 输出格式（严格 5 块，按序）

1. ```rust  完整 `stability.rs`
2. ```rust  仅 `bench_scenario` 的完整替换版本
3. ```markdown  仅 `CALIBRATION.md` 第 5 节全文
4. ```yaml  完整 `manifest.yaml`
5. ```markdown  完整 `session-evidence.md`

除这 5 块外只允许一行标题。不要 diff，不要省略号，不要 `TBD`。
<!-- END p-s44-fix.md -->
