# AID-2026-812 — Five-layer vertical slice: write, compile, deliver, forget, revoke, and restore anti-resurrection

Tracking: #1874

## Objective

Implement and verify one end-to-end Rust integration test demonstrating the complete five-layer memory lifecycle:

1. Canonical memory write.
2. Context compilation.
3. Context delivery.
4. Authoritative forgetting and canonical storage projection.
5. Delivery revocation, stale replay rejection, and restore anti-resurrection.

The test must be named:

`e2e_vs_01_five_layer_write_compile_deliver_forget_revoke_and_restore_anti_resurrection`

Target:

`crates/brain-cli/tests/e2e_vs_01_five_layer_vertical_slice.rs`
