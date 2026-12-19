#!/usr/bin/env python3
"""Self-check for scripts/check_document_management.py.

Negative cases matter more than positive ones here: the parser is the trust
root, so every input outside the declared subset must fail, not degrade.

    python3 scripts/test_check_document_management.py
"""

from __future__ import annotations

import sys
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _SCRIPTS_DIR.parent
for _p in (str(_REPO_ROOT), str(_SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from tests.doc_mgmt_selfcheck.common import (  # noqa: E402, F401
    ALLOWED_SKIPS,
    APPROVED,
    BASE,
    CANONICAL,
    ENFORCED_ROOTS,
    EXPECTED_AGGREGATE,
    FILE,
    RESULTS,
    RESULTS_BY_NAME,
    SKIPPED,
    UNEXPECTED_SKIPS,
    _create_symlink_or_skip,
    _git,
    _is_symlink_unavailable_error,
    _repo,
    capture_gate,
    doc,
    evidence_yaml,
    expect,
    expect_gate,
    gate_roots,
    prompt_snapshot,
    record,
    registry_text,
    run_gate,
    skip,
)
from tests.doc_mgmt_selfcheck.suite_approval_dm10 import (  # noqa: E402, F401
    run_approval_binding,
    run_approval_scope,
    run_dm10_scope,
    run_git_decode_locale,
    run_prose_status_census,
    run_scope_key_removal,
    run_shallow_history,
    test_frontmatter_clears_the_prose_only_count,
    test_incremental_in_scope_stale_pin_still_fails,
    test_incremental_one_in_scope_one_out_of_scope,
    test_incremental_out_of_scope_stale_pin_is_counted_not_failed,
    test_incremental_zero_out_of_scope_still_prints_the_count,
    test_out_of_scope_stale_pin_emits_both_a_note_and_a_count,
    test_prose_only_status_counts_files_outside_work_items,
    test_prose_only_survives_malformed_front_matter,
    test_prose_only_work_item_status_is_counted_not_blocking,
    test_whole_tree_run_still_reports_every_stale_pin,
)
from tests.doc_mgmt_selfcheck.suite_core_rules import (  # noqa: E402
    run_fields,
    run_parser,
    run_repository_rules,
    run_resolver,
)
from tests.doc_mgmt_selfcheck.suite_fault_emissions import (  # noqa: E402
    run_fault_injection,
    run_unbound_emissions,
)
from tests.doc_mgmt_selfcheck.suite_golden_boundaries import (  # noqa: E402
    run_golden_corpus,
    run_scan_boundary,
    run_schema_fail_closed,
    run_symlink_boundary,
)
from tests.doc_mgmt_selfcheck.suite_historical_archive import (  # noqa: E402
    run_historical_archive_p1,
    run_historical_archive_p2,
    run_historical_archive_p3,
    run_historical_archive_p4,
    run_historical_archive_p5,
    run_historical_archive_p6,
    run_historical_archive_p7,
    run_historical_archive_p8,
    run_historical_archive_p9,
    run_dm14_metadata_only_repair,
    run_kind_contract,
)
from tests.doc_mgmt_selfcheck.suite_paths_bilingual import (  # noqa: E402
    run_bilingual_closure,
    run_body_hash_equivalence,
    run_changed_paths,
    run_path_safety,
)
from tests.doc_mgmt_selfcheck.suite_policy_guards import (  # noqa: E402
    POLICY_ASSERTIONS,
    run_policy_assertions,
    run_restored_guards,
    run_single_entry_callers,
    run_skip_boundary,
)
from tests.doc_mgmt_selfcheck.suite_scan_schema_meta import (  # noqa: E402
    run_declared_but_unread,
    run_bilingual_count,
    run_count_vocabulary,
    run_manual_controls,
    run_registry_version,
    run_schema_of_schema,
    run_structural_schema,
    run_unified_scan,
    run_unreadable_walk,
)
from tests.doc_mgmt_selfcheck.suite_schema_scope import (  # noqa: E402
    run_schema_agreement,
    run_scope_registry,
)
from tests.doc_mgmt_selfcheck.suite_steward_exemptions import (  # noqa: E402
    run_evidence_exemptions,
    run_m02_optional_approval_identity_fields,
    run_normative_status_census,
    run_security_readme_canonical_status,
    run_steward_assignment,
    run_steward_baseline_ratchet,
    run_symlink_unavailable_self_check,
)


def main() -> int:
    print("check_document_management self-check")
    runners = (
        run_parser,
        run_fields,
        run_resolver,
        run_repository_rules,
        run_approval_binding,
        run_git_decode_locale,
        run_approval_scope,
        run_scope_key_removal,
        run_dm10_scope,
        run_prose_status_census,
        run_shallow_history,
        run_changed_paths,
        run_path_safety,
        run_body_hash_equivalence,
        run_bilingual_closure,
        run_scope_registry,
        run_historical_archive_p1,
        run_historical_archive_p2,
        run_historical_archive_p3,
        run_historical_archive_p4,
        run_historical_archive_p5,
        run_historical_archive_p6,
        run_historical_archive_p7,
        run_historical_archive_p8,
        run_historical_archive_p9,
        run_dm14_metadata_only_repair,
        run_kind_contract,
        run_restored_guards,
        run_golden_corpus,
        run_schema_fail_closed,
        run_symlink_boundary,
        run_scan_boundary,
        run_declared_but_unread,
        run_unified_scan,
        run_schema_of_schema,
        run_structural_schema,
        run_registry_version,
        run_bilingual_count,
        run_unreadable_walk,
        run_manual_controls,
        run_m02_optional_approval_identity_fields,
        run_steward_assignment,
        run_steward_baseline_ratchet,
        run_normative_status_census,
        run_security_readme_canonical_status,
        run_count_vocabulary,
        run_skip_boundary,
        run_policy_assertions,
        run_single_entry_callers,
        run_fault_injection,
        run_unbound_emissions,
        run_symlink_unavailable_self_check,
        run_evidence_exemptions,
        run_schema_agreement,
    )
    for runner in runners:
        try:
            runner()
        except Exception as exc:
            failure_name = f"{runner.__name__} section failure"
            print(
                f"[FAIL] {runner.__name__} raised "
                f"{type(exc).__name__}: {exc}"
            )
            RESULTS.append(False)
            RESULTS_BY_NAME[failure_name] = False

    passed, executed = sum(RESULTS), len(RESULTS)
    skipped = len(SKIPPED)
    total = executed + skipped
    print(f"{passed}/{executed};{skipped} skipped")
    if skipped:
        print(f"{skipped} skipped, {skipped - len(UNEXPECTED_SKIPS)} "
              f"registered of {len(ALLOWED_SKIPS)} allowed: " + "; ".join(SKIPPED))
    if executed == 0:
        print("FAIL: no cases executed")
        return 1
    if UNEXPECTED_SKIPS:
        print(f"FAIL: {len(UNEXPECTED_SKIPS)} unregistered skip(s): "
              + "; ".join(UNEXPECTED_SKIPS))
        return 1
    if total != EXPECTED_AGGREGATE:
        print(f"FAIL: expected {EXPECTED_AGGREGATE} executed and skipped "
              f"cases, got {total} ({executed} executed, {skipped} skipped)")
        return 1
    return 0 if passed == executed else 1


if __name__ == "__main__":
    sys.exit(main())
# aimba-supersedes-reconcile: 9743196158394f449e2545ee8b7e347fe1545ab4 (Wave 2 Batch 3)
