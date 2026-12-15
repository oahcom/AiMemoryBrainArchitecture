"""Read-only GitHub PR Session Evidence Gate.

The validator reads trusted workflow code from the PR base revision and
resolves every evidence file exclusively against the PR head Git tree.
It never checks out or executes PR-head code.

Scope: this gate proves structure only. It proves that the declared fields
exist, that each declared reference resolves to a non-empty regular file in
the PR head tree, and that the recorded byte count and SHA-256 match that
blob. It does not prove that the evidence is truthful, complete or
sufficient, and it does not prove which model produced it. A
``AI-SESSION-EVIDENCE: PRESENT`` verdict means "the files exist and their
bytes are unchanged", nothing more.

Evidence-state vocabulary: an evidence section may instead carry one state
word, and the three states are three distinct claims:

* ``NOT_AVAILABLE``: the platform or interface does not provide the content.
* ``NOT_RECORDED``: the content was obtainable, but was not recorded at the
  time.
* ``REDACTED``: the original content exists, but the repository copy is
  redacted because of sensitive information; the redaction scope and reason
  must be stated.

The gate enforces the enum, and that every state word is accompanied by a
non-empty explanation of what could not be obtained and why. ``REDACTED``
additionally owes its scope and reason; this document records that obligation
but, beyond the same non-emptiness, the gate does not machine-check it. The
gate does not adjudicate which state is factually correct -- only the author
can know whether the platform withheld the content or the author failed to
record it. The three are therefore distinct as claims and indistinguishable
only in that the gate cannot verify the claim. The two spellings
``NOT_AVAILABLE`` and ``NOT_RECORDED`` are kept because the Work Item manifest
already uses them for ``executed_prompt_provenance`` and
``session_reference_status``.

Check numbering
---------------

Check numbers are stable historical identifiers, not a contiguous sequence,
and no call site depends on the gaps. Issue #799 states its requirements in
prose and numbers none of them, so this table names the requirement each
check enforces instead of borrowing an ordinal that does not exist::

    01  check_01_pr_fields_and_issue_references
        PR body: AI-assisted work YES requires evidence references, NO
        requires N/A; the Related Issues list is parsed.

    02  check_02_pr_declaration_and_references
        No independent requirement: re-parses the PR declaration whose
        status and references the later checks scope their work by.

    03  check_03_issue_policy_declarations
        Every linked Issue carries a declaration matching its PR mapping
        row; LEGACY_UNDECLARED only for an Issue created before the policy.

    04  check_04_head_tree_evidence_paths
        Every declared evidence path resolves to a regular, non-empty blob
        in the PR head tree.

    06  check_06_all_references_individually
        Each reference uses the canonical evidence path form, is not a
        duplicate within its own declaration scope, and resolves.

    09  check_09_manifest_and_evidence_entries
        Manifest session_evidence entries: issue_refs point at linked
        Issues, each evidence document has the required shape, and the
        OD-A2/OD-A3 mapping consistency holds.

    11  check_11_prompt_snapshot_hashes
    12  check_12_blob_pin_integrity
        Every declared blob identity resolves to committed bytes in the
        candidate tree, or to an explicitly declared and verified source
        commit for historical source pins.
        executed_prompt_sha256 and executed_prompt_bytes match the executed
        prompt snapshot blob.

``05`` and ``08`` were never written; ``07`` and ``10`` were deleted in
#1031 as unreachable duplicates of rules the manifest parser still enforces.
"""
from __future__ import annotations

import sys
import urllib.error
import urllib.request

sys.modules.setdefault(
    "scripts.governance.session_evidence.validate", sys.modules[__name__]
)

from .blob_pins import BlobPinError, verify_blob_pins  # noqa: F401, E402
from .issue_ref_dedupe import (  # noqa: F401, E402
    _issue_ref_dedupe_key,
    classify_issue_refs_block_line,
    has_duplicate_issue_refs,
    is_valid_issue_ref,
    parse_positive_issue_number,
)
from .checks import (  # noqa: F401, E402
    check_01_pr_fields_and_issue_references,
    check_02_pr_declaration_and_references,
    check_03_issue_policy_declarations,
    check_04_head_tree_evidence_paths,
    check_06_all_references_individually,
    check_09_manifest_and_evidence_entries,
    check_11_prompt_snapshot_hashes,
    check_12_blob_pin_integrity,
)
from .context_loader import (  # noqa: F401, E402
    _changed_paths_for_manifest,
    _check_manifest_entries,
    _load_context,
    _load_merge_group_contexts,
    _manifest_path_from_pr,
    _validate_member_body_digest,
)
from .field_parsing import (  # noqa: F401, E402
    EVIDENCE_HEADING_NUMBER_PREFIX_RE,
    FIELD_ALIASES,
    FIELD_LABELS,
    INLINE_ONLY_ALIASES,
    PR_FIELD_GUIDANCE,
    PR_MAPPING_TABLE_GUIDANCE,
    REQUIRED_ROLE_HEADINGS,
    _explicit_no_related_issue_declaration,
    _extract_field,
    _field_lines_without_fenced_code,
    _field_value_from_lines,
    _has_required_role_heading,
    _is_field_boundary_line,
    _markdown_list_content_indent,
    _mask_inline_code_spans,
    _normalise_evidence_heading,
    _normalise_field_label,
    _normalise_field_label_before_colon,
    _normalise_label,
    _parse_status,
    _related_issue_field_counts,
)
from .github_client import (  # noqa: F401, E402
    API_ERROR_SUMMARY_LIMIT,
    API_MAX_ATTEMPTS,
    API_RETRY_BASE_SECONDS,
    API_RETRY_JITTER_RATIO,
    SLEEP,
    _API_ROOT,
    _API_VERSION,
    _BLOB_BYTES_CACHE,
    _BLOB_CACHE,
    _TREE_CACHE,
    _api_endpoint,
    _api_error_summary,
    _api_retry_delay,
    _is_rate_limit,
    _request_json,
    _retry_delay,
    gh_api,
    gh_graphql,
)
from .github_queries import (  # noqa: F401, E402
    _issue_first_cross_reference_at,
    _issue_user_content_edit_times,
    _load_issue_temporal_metadata,
    gh_blob_bytes,
    gh_blob_text,
    gh_compare_paths,
    gh_pr_files_paths,
    gh_tree,
)
from .manifest_evidence import (  # noqa: F401, E402
    ALLOWED_PROVENANCE,
    ALLOWED_SESSION_STATUS,
    MANIFEST_FIELDS,
    _parse_evidence_region,
    _validate_evidence_document,
    _validate_manifest_entry,
    _yaml_scalar,
    parse_manifest_session_entries,
    parse_pr_issue_table,
)
from .models import (  # noqa: F401, E402
    ApiObjectMissing,
    IncompleteValidationError,
    IssueRecord,
    ValidationContext,
    ValidationError,
)
from .reference_parsing import (  # noqa: F401, E402
    EVIDENCE_REFERENCE_PATTERNS,
    _COMMIT_REFERENCE_CACHE,
    _canonical_issue_url,
    _check_single_value,
    _contains_joined_values,
    _is_path_reference,
    _normalise_issue_reference,
    _parse_api_timestamp,
    _parse_issue_declaration,
    _parse_reference_lines,
    _path_references,
    _tree_index,
    _validate_identifier_evidence,
    _validate_regular_file,
    parse_related_issues,
    parse_utc_timestamp,
    reference_dedup_key,
    split_evidence_reference,
    validate_canonical_evidence_path,
)
from .runner import (  # noqa: F401, E402
    SUMMARY_SCOPE_NOTE,
    _historical_not_applicable,
    _member_fingerprint,
    _not_applicable_verdict,
    _run_checks,
    _run_merge_group_checks,
    _validate_reference_scopes,
    _write_merge_group_summary,
    _write_summary,
    main,
)


if __name__ == "__main__":
    raise SystemExit(main())
