"""Keep main Owner Gate coverage while the release workflow layout converges.

The release branch owns the strict workflow assertions. On a main-based tree that
has the signed gate implementation but not yet the release-only workflow steps,
the original main test module delegates to this adapted suite. On release, the
native release suite runs unchanged; on a pre-gate main tree, the legacy suite
runs unchanged. If a main-based tree has the signed gate but lacks the
release-only support modules, the native main suite is preserved.
"""

from __future__ import annotations

import importlib


def _has_signed_gate(gate: object) -> bool:
    # Compatibility-only layouts expose verify_receipt_signature but not the
    # release layout's trusted-sync entrypoint; keep their native tests.
    return hasattr(gate, "verify_receipt_signature") and hasattr(gate, "evaluate_trusted_main_sync")


def _is_native_release_suite(cls: type) -> bool:
    return hasattr(cls, "test_oidc_immediate_trigger_called_only_when_blocked")


def load_tests(module_globals: dict, loader, tests, pattern):
    gate = module_globals.get("gate")
    cls = module_globals.get("ReleasePrOwnerGateTests")
    if gate is None or cls is None or not _has_signed_gate(gate) or _is_native_release_suite(cls):
        return tests
    try:
        suite = importlib.import_module("scripts.ci._owner_gate_release_tests")
    except ModuleNotFoundError:
        try:
            suite = importlib.import_module("_owner_gate_release_tests")
        except ModuleNotFoundError:
            # The release-only suite imports release_diff_fingerprint and test helpers.
            # Keep main's native suite until those support modules reach main.
            return tests
    return loader.loadTestsFromModule(suite)
