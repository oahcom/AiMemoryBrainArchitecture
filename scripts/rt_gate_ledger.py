#!/usr/bin/env python3
"""RT-01..RT-20 acceptance-gate ledger (read-only).

Source of truth: research_reports/ARCH_FREEZE_2180_2186_V3.md section 2
(Red-Team Acceptance Gate Registry). This script does not modify crates/ and
does not decide that a gate is satisfied: it records, per gate, what command
could prove it, which existing test carries the evidence, and the result of
that test when --run is used.

--run executes only registered (crate, test-target) pairs:
    cargo test -p <crate> --test <target>
and records PASS / FAIL / TIMEOUT per target.

Exit codes
    0  every registered target PASSed and no gate is unmapped or unrun
    1  at least one FAIL or TIMEOUT
    2  the ledger is incomplete: some gate is NO-TEST-EXISTS, or a registered
       target was not executed in this invocation

Exit code 2 is the expected outcome while any gate lacks a covering test. It
must not be read as green.

Windows note: building libsqlite3-sys needs a C compiler on PATH.
    $env:PATH = "<winlibs>\\mingw64\\bin;" + $env:PATH
    $env:CC = "gcc"

Usage:
    python -X utf8 scripts/rt_gate_ledger.py            # ledger only
    python -X utf8 scripts/rt_gate_ledger.py --run      # ledger + cargo test
    python -X utf8 scripts/rt_gate_ledger.py --run --timeout 1800
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

# ---------------------------------------------------------------------------
# Gate metadata. coverage:
#   "partial" - an existing test asserts part of the acceptance statement
#   "none"    - no existing test asserts the acceptance statement
# `tests` entries are the runnable evidence carriers; `names` are the exact
# test functions inspected in that target (for audit, not for -p/--test).
# ---------------------------------------------------------------------------

GATES = [
    {
        "id": "RT-01",
        "issues": "#2180,#2181,#2182",
        "summary": "D Fence + Storage Projection + 7 Ports in single UoW; no 2nd conn / nested tx / full rollback proof",
        "prove": "one test that commits fence+projection+7 ports in one transaction, asserts a single connection, and asserts full rollback on port failure",
        "coverage": "none",
        "closest": "memory-store/tests/facade_contract.rs (composed_commit_* / prepare_failure_does_not_call_event_store_or_publish_a_revision) covers 3-port receipt alignment only; no port count, no single-connection assertion, no rollback proof",
        "tests": [],
    },
    {
        "id": "RT-02",
        "issues": "#2181,#2182",
        "summary": "FTS writes gated by current D Authority; no local projection self-decision",
        "prove": "cargo test -p memory-storage-sqlite --test sc12_projection_fail_closed",
        "coverage": "partial",
        "closest": "rebuild_projection_from_authority rejects local-sequence-only evidence; does not assert the FTS write path itself",
        "tests": [
            {
                "crate": "memory-storage-sqlite",
                "target": "sc12_projection_fail_closed",
                "kind": "test",
                "names": ["rebuild_uses_d_authority_and_refuses_local_sequence_only_evidence"],
            }
        ],
    },
    {
        "id": "RT-03",
        "issues": "#2181,#2182,#2185",
        "summary": "Concurrent Forget/Read/Index fails closed with zero split-brain",
        "prove": "cargo test -p memory-storage-sqlite --test context_version_persistence and cargo test -p memory-event-store-sqlite --test forget_fence",
        "coverage": "partial",
        "closest": "covers concurrent forget-vs-read; no concurrent index writer under the same fence",
        "tests": [
            {
                "crate": "memory-storage-sqlite",
                "target": "context_version_persistence",
                "kind": "test",
                "names": ["concurrent_forget_fence_and_read_snapshot_stay_consistent"],
            },
            {
                "crate": "memory-event-store-sqlite",
                "target": "forget_fence",
                "kind": "test",
                "names": ["concurrent_forget_waits_for_restore_snapshot_lock"],
            },
        ],
    },
    {
        "id": "RT-04",
        "issues": "#2181",
        "summary": "Evidence structs reject serde deserialization & unchecked construction",
        "prove": "a compile-fail or runtime test proving Evidence cannot be built via serde/unchecked construction",
        "coverage": "none",
        "closest": "memory-compiler/tests/evidence.rs asserts post-deserialize validation only; memory-domain/src/lib.rs:322 still derives serde::Deserialize on Evidence, so the gate's premise is unmet on this tree",
        "tests": [],
    },
    {
        "id": "RT-05",
        "issues": "#2181,#2185",
        "summary": "Four cursor/epoch domains isolated; cross-principal/tenant/scope replay rejected",
        "prove": "one test asserting all four cursor/epoch domains are separated and each rejects cross-domain replay",
        "coverage": "none",
        "closest": "memory-authorization/tests/epoch_monotonic_authorization.rs (epoch domain only); memory-event-store/tests/trait_guarantees.rs::cross_scope_status_is_hidden_and_replay_fails_closed (cross-scope replay only); memory-storage-sqlite::canonical_commit_and_forget_cursors_must_not_regress (2 of 4 domains). No single test asserts four-domain isolation",
        "tests": [],
    },
    {
        "id": "RT-06",
        "issues": "#2181,#2185",
        "summary": "PermissionEpoch advance invalidates stale Evidence",
        "prove": "cargo test -p memory-store --test i_authorization_enforcement and cargo test -p memory-storage-sqlite --test context_version_persistence",
        "coverage": "partial",
        "closest": "stale/revoked epoch is rejected and isolated from forget fence; the invalidated object is not an Evidence value",
        "tests": [
            {
                "crate": "memory-store",
                "target": "i_authorization_enforcement",
                "kind": "test",
                "names": ["expired_revoked_stale_epoch_and_partition_gap_are_rejected_and_isolated_from_forget_fence"],
            },
            {
                "crate": "memory-storage-sqlite",
                "target": "context_version_persistence",
                "kind": "test",
                "names": ["permission_epoch_regression_across_parent_chain_is_rejected"],
            },
        ],
    },
    {
        "id": "RT-07",
        "issues": "#2181",
        "summary": "IndexWatermark -> DerivedIndexWatermark single auditable conversion preserving gaps/unknowns",
        "prove": "cargo test -p memory-runtime --test retrieval_suppression",
        "coverage": "partial",
        "closest": "gap and lag fail closed at the watermark boundary; single-conversion auditability is not asserted",
        "tests": [
            {
                "crate": "memory-runtime",
                "target": "retrieval_suppression",
                "kind": "test",
                "names": ["watermark_gap_fails_closed", "watermark_lag_fails_closed"],
            }
        ],
    },
    {
        "id": "RT-08",
        "issues": "#2183,#2184",
        "summary": "Multi-turn User/Assistant history ordering intact across Region Stage changes",
        "prove": "a test with a multi-turn User/Assistant history that crosses Region Stage changes and asserts stable ordering",
        "coverage": "none",
        "closest": "no multi-turn conversation history type in the tree; memory-context/src/orthogonal/memory_projection.rs unit tests cover region-stage thresholds only",
        "tests": [],
    },
    {
        "id": "RT-09",
        "issues": "#2183",
        "summary": "Host Thinking Read-Back isolated from historical Assistant text; digest invalidation sound",
        "prove": "a test proving thinking read-back cannot be sourced from historical assistant text and that digest invalidation is sound",
        "coverage": "none",
        "closest": "memory-context/src/orthogonal/thinking_view.rs unit tests (digest_only_reference_is_rejected, window_trims_oldest_and_keeps_latest_k) cover the view window only",
        "tests": [],
    },
    {
        "id": "RT-10",
        "issues": "#2183,#2184",
        "summary": "High-Cache / Balanced / Low-Cache satisfy 5 semantic-equivalence invariants",
        "prove": "a test enumerating the 5 semantic-equivalence invariants across all three cache tiers",
        "coverage": "none",
        "closest": "memory-context/src/orthogonal/cache_policy.rs unit tests assert per-tier layout legality (high_cache_layout_only_allows_tail_rotation, balanced_layout_preserves_prefix_and_allows_finite_reordering, low_cache_layout_allows_full_context_manipulation); no equivalence invariants",
        "tests": [],
    },
    {
        "id": "RT-11",
        "issues": "#2183,#2184",
        "summary": "High-Cache tail rotation rotates whole ConversationTurns preserving ToolCall/ToolResult",
        "prove": "a tail-rotation test over whole ConversationTurns asserting ToolCall/ToolResult pairing survives",
        "coverage": "none",
        "closest": "no ConversationTurn / ToolCall / ToolResult type exists in crates/; cache_policy unit tests operate on layout policy only",
        "tests": [],
    },
    {
        "id": "RT-12",
        "issues": "#2182,#2184",
        "summary": "T1 online Forget completes without waiting for VACUUM or global connection close",
        "prove": "a test that forgets while a reader holds the database and asserts completion without VACUUM or global close",
        "coverage": "none",
        "closest": "memory-storage-sqlite/tests/sc_fts5_erasure.rs::fts5_forget_erasure_is_logical_only_not_physical shows erase-without-vacuum shape; memory-event-store-sqlite::concurrent_forget_waits_for_restore_snapshot_lock shows the path does block on a restore snapshot lock",
        "tests": [],
    },
    {
        "id": "RT-13",
        "issues": "#2182",
        "summary": "T2 maintenance retries cleanly when blocked by long-running readers",
        "prove": "a test with a long-running reader asserting T2 maintenance retries instead of failing or corrupting",
        "coverage": "none",
        "closest": "memory-event-store-sqlite/tests/forget_fence.rs::concurrent_forget_waits_for_restore_snapshot_lock asserts waiting, not a retry path",
        "tests": [],
    },
    {
        "id": "RT-14",
        "issues": "#2182",
        "summary": "WAL / SHM / Journal / Backup purge state independently auditable",
        "prove": "cargo test -p memory-event-store-sqlite --test forget_fence_real_schema",
        "coverage": "partial",
        "closest": "WAL-copy state is auditable (live copy fails closed until checkpointed); SHM / Journal / Backup are not audited on separate axes",
        "tests": [
            {
                "crate": "memory-event-store-sqlite",
                "target": "forget_fence_real_schema",
                "kind": "test",
                "names": ["live_wal_copy_fails_closed_until_checkpointed"],
            }
        ],
    },
    {
        "id": "RT-15",
        "issues": "#2186",
        "summary": "BMCP rejects/ignores untrusted params.principal_id; uses TransportContext identity",
        "prove": "a bmcp-server test sending params.principal_id and asserting the transport identity wins",
        "coverage": "none",
        "closest": "no TransportContext symbol in crates/; principal_id exists only in memory-runtime (verified_read / retrieval_suppression), not at the BMCP transport boundary",
        "tests": [],
    },
    {
        "id": "RT-16",
        "issues": "#2186",
        "summary": "Unauthorized principal blocked from cross-tenant search/read (fail-closed)",
        "prove": "cargo test -p memory-runtime --test retrieval_suppression",
        "coverage": "partial",
        "closest": "scope predicate drops out-of-scope candidates and empty principal fails closed; no tenant-labeled search/read surface",
        "tests": [
            {
                "crate": "memory-runtime",
                "target": "retrieval_suppression",
                "kind": "test",
                "names": [
                    "scope_predicate_drops_out_of_scope_candidates",
                    "empty_principal_and_empty_scopes_fail_closed",
                ],
            }
        ],
    },
    {
        "id": "RT-17",
        "issues": "#2184,#2186",
        "summary": "Untrusted Taint persists across Search, Read, Compression, Projection",
        "prove": "a test that tags a memory Untrusted and asserts the taint survives search, read, compression and projection",
        "coverage": "none",
        "closest": "taint appears in memory-authorization/src/obligation.rs and memory-compiler/src/producer_admission.rs; no test asserts cross-stage persistence",
        "tests": [],
    },
    {
        "id": "RT-18",
        "issues": "#2186",
        "summary": "BMCP Schema<->Dispatch<->Authz, OutputSchema<->Return, and unknown-tool deny CI parity",
        "prove": "cargo test -p bmcp-server --test unified_1_2_17_dispatch and cargo test -p bmcp-server --test protocol_parity",
        "coverage": "partial",
        "closest": "unknown method/tool deny and Rust-vs-Python verdict parity are asserted; Schema<->Authz and OutputSchema<->Return parity are not covered",
        "tests": [
            {
                "crate": "bmcp-server",
                "target": "unified_1_2_17_dispatch",
                "kind": "test",
                "names": ["unknown_method_and_unknown_tool_keep_their_existing_json_rpc_error_codes"],
            },
            {
                "crate": "bmcp-server",
                "target": "protocol_parity",
                "kind": "test",
                "names": ["valid_fixture_agrees_with_python_and_pins_digest"],
            },
        ],
    },
    {
        "id": "RT-19",
        "issues": "#2180",
        "summary": 'memory-compiler removes rusqlite & default = ["sqlite"]',
        "prove": "manifest inspection of crates/memory-compiler/Cargo.toml (no test carries this)",
        "coverage": "none",
        "closest": 'crates/memory-compiler/Cargo.toml on this tree still declares rusqlite (bundled, optional) and default = ["sqlite"]',
        "tests": [],
    },
    {
        "id": "RT-20",
        "issues": "#2180,#2184,#2186",
        "summary": "Full 14-crate (+ brain-bench) dependency graph & concurrent stress checks pass CI",
        "prove": "CI dependency-graph job plus concurrent stress job over the full workspace",
        "coverage": "none",
        "closest": "no in-repo test asserts the 14-crate closure or runs a workspace-wide concurrent stress profile; CI-only",
        "tests": [],
    },
]

PASS, FAIL, TIMEOUT, NOTRUN = "PASS", "FAIL", "TIMEOUT", "NOT-RUN"


def repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def registered_targets(gates):
    seen = []
    for gate in gates:
        for test in gate["tests"]:
            key = (test["crate"], test["target"], test["kind"])
            if key not in seen:
                seen.append(key)
    return seen


def target_status(gate, results):
    statuses = []
    for test in gate["tests"]:
        statuses.append(results.get((test["crate"], test["target"], test["kind"]), NOTRUN))
    for worse in (FAIL, TIMEOUT, NOTRUN, PASS):
        if worse in statuses:
            return worse
    return NOTRUN


def fmt_gate(gate, results):
    coverage = gate["coverage"].upper()
    lines = []
    if not gate["tests"]:
        result = "NO-TEST-EXISTS"
    elif results is None:
        result = NOTRUN
    else:
        result = target_status(gate, results)
    lines.append(f"{gate['id']}  [{result:<13}] coverage={coverage:<7} {gate['issues']}")
    lines.append(f"    gate: {gate['summary']}")
    lines.append(f"    prove: {gate['prove']}")
    if gate["tests"]:
        for test in gate["tests"]:
            key = (test["crate"], test["target"], test["kind"])
            st = NOTRUN if results is None else results.get(key, NOTRUN)
            lines.append(
                f"    test: cargo test -p {test['crate']} --{test['kind']} {test['target']}"
                f"  -> {st}"
            )
            for name in test["names"]:
                lines.append(f"          {test['crate']}/tests/{test['target']}.rs::{name}")
    else:
        lines.append(f"    NO-TEST-EXISTS: {gate['closest']}")
    if gate["tests"] and gate["coverage"] == "partial":
        lines.append(f"    coverage gap: {gate['closest']}")
    return "\n".join(lines)


def run_target(crate, target, kind, root, timeout):
    cmd = ["cargo", "test", "-p", crate, f"--{kind}", target]
    started = time.time()
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(root),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        elapsed = time.time() - started
        output = exc.output.decode("utf-8", "replace") if exc.output else ""
        return TIMEOUT, elapsed, output
    elapsed = time.time() - started
    output = proc.stdout.decode("utf-8", "replace") if proc.stdout else ""
    return (PASS if proc.returncode == 0 else FAIL), elapsed, output


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="RT-01..RT-20 gate ledger (read-only; never asserts that a gate is satisfied)."
    )
    parser.add_argument("--run", action="store_true", help="execute registered cargo test targets")
    parser.add_argument("--timeout", type=int, default=1800, help="per-target timeout in seconds")
    parser.add_argument("--repo", default=None, help="repository root (default: parent of scripts/)")
    parser.add_argument(
        "--show-output",
        action="store_true",
        help="print the tail of each target's output",
    )
    args = parser.parse_args(argv)

    root = Path(args.repo).resolve() if args.repo else repo_root()
    if not (root / "Cargo.toml").is_file():
        print(f"error: {root} is not a cargo workspace root", file=sys.stderr)
        return 2

    results = None
    logs = {}
    if args.run:
        if shutil.which("gcc") is None:
            print(
                "warn: gcc not on PATH; libsqlite3-sys may fail to build "
                '(set $env:CC="gcc" and prepend the WinLibs mingw64\\bin directory)',
                file=sys.stderr,
            )
        results = {}
        for crate, target, kind in registered_targets(GATES):
            print(f"run: cargo test -p {crate} --{kind} {target}", flush=True)
            status, elapsed, output = run_target(crate, target, kind, root, args.timeout)
            results[(crate, target, kind)] = status
            logs[(crate, target, kind)] = output
            print(f"  -> {status} ({elapsed:.1f}s)", flush=True)

    print()
    print("RT gate ledger (read-only)")
    print("source: research_reports/ARCH_FREEZE_2180_2186_V3.md section 2")
    print(f"repo:   {root}")
    print(f"mode:   {'--run (registered targets executed)' if args.run else 'ledger-only (no tests executed)'}")
    print()
    for gate in GATES:
        print(fmt_gate(gate, results))
        print()

    if args.show_output:
        for key, output in logs.items():
            print(f"--- output: {key[0]} {key[2]} {key[1]} ---")
            print("\n".join(output.splitlines()[-40:]))
            print()

    total = len(GATES)
    mapped = sum(1 for g in GATES if g["tests"])
    no_test = total - mapped
    executed = [s for s in (results or {}).values()]
    counts = {
        PASS: executed.count(PASS),
        FAIL: executed.count(FAIL),
        TIMEOUT: executed.count(TIMEOUT),
    }
    unrun = [
        f"{c}/{k}/{t}"
        for (c, t, k) in registered_targets(GATES)
        if results is None or (c, t, k) not in results
    ]

    print("counts")
    print(f"  gates                 : {total}")
    print(f"  gates with test       : {mapped}")
    print(f"  gates NO-TEST-EXISTS  : {no_test}")
    print(f"  registered targets    : {len(registered_targets(GATES))}")
    print(f"  target PASS           : {counts[PASS]}")
    print(f"  target FAIL           : {counts[FAIL]}")
    print(f"  target TIMEOUT        : {counts[TIMEOUT]}")
    print(f"  target NOT-RUN        : {len(unrun)}")
    if unrun:
        print("  unrun targets         : " + ", ".join(unrun))
    print()
    print("note: a PASS here means one registered test binary exited 0.")
    print("      it does not assert that the gate itself is satisfied.")
    print("      coverage=PARTIAL gates carry the gaps listed above.")

    if counts[FAIL] or counts[TIMEOUT]:
        return 1
    if no_test or unrun:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
