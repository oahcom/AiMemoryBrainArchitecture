# Public API snapshots

This directory contains generated public API baselines for the 13 in-scope
workspace library crates. Each crate has two snapshots: `default` and
`all-features`, for 26 files total.

## Pinned generation environment

- `cargo-public-api`: `0.53.0`
- Rust toolchain used to generate rustdoc JSON: `nightly-2026-11-30`
- Target: `x86_64-unknown-linux-gnu`
- Snapshot header `rustc=` is obtained with
  `rustup run nightly-2026-11-30 rustc --version`

The workflow installs `cargo-public-api` using stable Rust, installs the pinned
nightly toolchain, and invokes the generator as
`cargo +nightly-2026-11-30 public-api`. The stable toolchain is not used to
generate rustdoc JSON.

## Commands

Check committed snapshots:

