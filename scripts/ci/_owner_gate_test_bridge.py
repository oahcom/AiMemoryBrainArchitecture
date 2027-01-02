"""Keep main Owner Gate coverage while the release workflow layout converges.

The release branch owns the strict workflow assertions. On a main-based tree that
has the signed gate implementation but not yet the release-only workflow steps,
the original main test module delegates to this adapted suite. On release, the
native release suite runs unchanged; on a pre-gate main tree, the legacy suite
runs unchanged.
"""

from __future__ import annotations

import importlib


def _has_signed_gate(gate: object) -> bool:
    return hasattr(gate, "verify_receipt_signature")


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
        suite = importlib.import_module("_owner_gate_release_tests")
    return loader.loadTestsFromModule(suite)
