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
| `sqlite_version` | Runtime SQLite library version returned by `rusqlite::version()`. |
| `model_id` | Optional model identifier from `AIMB_BENCH_MODEL_ID`; unset or blank values are represented by `None`. |
| `model_revision` | Optional immutable model revision from `AIMB_BENCH_MODEL_REVISION`; unset or blank values are represented by `None`. |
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

`LatencySummary` retains the raw operation-level observations collected by
`measure` and `measure_operation`. `bench_scenario` seeds the significance arm
with the raw observations from its existing preflight invocation, then
consumes observations from subsequent Criterion `iter_custom` invocations
until it has exactly `SIGNIFICANCE_SAMPLE_COUNT` values. It does not invoke
extra scenario batches to fill the significance arm. With the unchanged
`SAMPLE_COUNT = 100` and `SIGNIFICANCE_SAMPLE_COUNT = 1000`, the significance
arm therefore reuses ten ordinary 100-observation batches (one preflight plus
nine Criterion batches) rather than running 1,000 batches of 100 operations.
Criterion's own measurement iterations remain unchanged.

The 1,000 observations are operation-level observations from one benchmark
process, not 1,000 independent process launches or independently initialized
calibration sessions. The in-run `Stable` verdict is only a dispersion
screen over that observation set; it is not a cross-process reproducibility
claim. If Criterion yields fewer than 1,000 raw observations, the harness
prints `InsufficientSamples` and makes no stability claim. `Unstable` is
printed with its reason and terminates the benchmark process with exit status
1.

Criterion reports its estimate and confidence interval for each benchmark.
A single-scenario latency measurement has no treatment/control contrast, so
it cannot honestly produce a comparative practical effect size. For policy
or parameter comparisons, use randomized paired arms on the same task set
and immutable model revision; report the paired absolute delta in natural
units, relative percentage change, confidence interval, and a pre-registered
minimum practically important effect. Do not substitute a standardized
single-arm score or a target threshold for that paired effect.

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

9. Inspect standard error for each scenario's stability diagnostic.
   Preserve the complete line, including verdict, reason, and sample count.
   The significance arm reuses raw operation observations already collected
   by preflight and Criterion; it must not trigger a second nested
   1,000-by-100 scenario loop. `Unstable` terminates the process with exit
   status 1.
   `InsufficientSamples` is explicitly reported without failing the process
   and makes no stability claim. Retain Criterion's estimate and confidence
   interval. For comparisons between policy/parameter arms, report the
   randomized paired absolute and relative effect, its confidence interval,
   and the pre-registered minimum practically important effect. Independently
   compare process-level repetitions before drawing a calibration conclusion.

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

`ScenarioOutcome::Failed` represents a scenario failure. If the initial
scenario invocation returns `Failed` before Criterion measurement, the
harness reports the failure and terminates the benchmark process with exit
status 1. If a scenario invocation returns `Failed` during the Criterion
measurement loop, the harness reports the measurement-time failure and
terminates the process with exit status 1. Neither case is a successful
measurement.

`ScenarioOutcome::Unsupported` represents a scenario that cannot currently
be expressed using the available APIs.

If the initial scenario invocation returns `Unsupported` before Criterion
measurement begins, the harness reports:

`SKIPPED <benchmark_name>: unsupported before Criterion measurement: <reason>`

The scenario is not registered for Criterion timing. A skipped scenario is
neither a passing test nor a successful performance measurement.

If a subsequent scenario invocation returns `Unsupported` after Criterion
measurement has begun, the harness reports that the scenario became
unsupported during Criterion measurement and terminates the process with
exit status 1. It does not report this transition as `SKIPPED`, and the
interrupted benchmark run must not be treated as a valid measurement.

Only `ScenarioOutcome::Measured` produces scenario timing samples. The
stability diagnostic consumes up to the declared 1,000 raw operation
observations from the preflight batch and subsequent Criterion batches; it
adds no separate nested sampling pass. `Unstable` is a process failure;
`InsufficientSamples` is reported without a stability conclusion. Criterion's
confidence interval describes the single benchmark estimate, not a
cross-arm effect. A comparative practical effect requires paired arms and
must be reported separately. None of these in-run results establishes
stability across independent process-level repetitions. Even a measured
result or an in-run `Stable` verdict is not, by itself, a calibration
conclusion.

NT-10.7 measures the production `forget_t2` operation. Each observation
creates a fresh temporary SQLite database, seeds one unique canary in a
serialized Claim and an FTS5 row, executes T1, and verifies the canary remains
observable after T1. The timed interval contains only `forget_t2`. A passing
observation requires both `canary_hits == 0` and `cleanup_state == "done"`.
Pending cleanup or surviving canary bytes fail the scenario and include
DB/WAL/SHM file facts in the diagnostic. WAL frame counts are diagnostic
metadata. This measures L3 SQLite artifact cleanup only; it does not establish
cryptographic key destruction or L4 assurance.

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
2. Which additional mechanism should capture SQLite compile options and
   runtime PRAGMAs alongside the linked SQLite version now reported by the
   harness?
3. How should the provisional relative MAD threshold be validated, and
   which confidence-interval method and minimum practically important paired
   effect should be pre-registered for policy comparisons?
4. Which independent process-level repetition count and Criterion
   configuration should be adopted as the formal calibration standard?
5. Who is authorized to review and approve parameter changes after the
   measurement evidence is collected?
6. What additional capability work items are required before the currently
   unsupported transaction/WAL, physical cleanup, and crash-recovery
   scenarios can be measured against production behavior?
