"""Regression tests for CM19-04 (#3764) Procedural Memory vs Skill Isolation
and Stage I Outcome Correspondence Contract."""
from __future__ import annotations

from collections import Counter
import pathlib
import re
import subprocess
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
CONTRACT_REL = (
    "04-memory-compiler/"
    "procedural-memory-outcome-correspondence-and-skill-reference-isolation-contract.md"
)
EXT_REL = "04-memory-compiler/extraction-and-normalization.md"
SB_REL = "01-system-architecture/system-boundaries.md"

RFC2119_RE = re.compile(
    r"\b(MUST NOT|SHALL NOT|SHOULD NOT|MUST|SHALL|SHOULD|REQUIRED|MAY|OPTIONAL|FORBIDDEN)\b"
)


def _git_blob_sha(rel_path: str) -> str:
    return subprocess.check_output(
        ["git", "hash-object", rel_path], cwd=REPO_ROOT, text=True
    ).strip()


def _strip_frontmatter_and_header(text: str) -> str:
    # Return body starting from first level-1 heading.
    idx = text.find("\n# ")
    if idx == -1:
        return text
    return text[idx + 1 :]


class TestCm1904ProceduralMemoryContract(unittest.TestCase):
    def test_contract_triad_exists_under_1000_lines_and_lf_only(self) -> None:
        for rel in (CONTRACT_REL, f"docs/en/{CONTRACT_REL}", f"docs/zh-CN/{CONTRACT_REL}"):
            path = REPO_ROOT / rel
            self.assertTrue(path.is_file(), f"Missing {rel}")
            raw = path.read_bytes()
            self.assertNotIn(b"\r\n", raw, f"CRLF found in {rel}")
            line_count = len(raw.decode("utf-8").splitlines())
            self.assertLess(line_count, 1000, f"{rel} exceeds 1000-line cap ({line_count})")

    def test_source_revision_pointers_match_canonical_blobs(self) -> None:
        for canonical in (CONTRACT_REL, EXT_REL, SB_REL):
            expected_sha = _git_blob_sha(canonical)
            en_text = (REPO_ROOT / f"docs/en/{canonical}").read_text(encoding="utf-8")
            zh_text = (REPO_ROOT / f"docs/zh-CN/{canonical}").read_text(encoding="utf-8")
            self.assertIn(expected_sha, en_text, f"EN Source revision mismatch for {canonical}")
            self.assertIn(expected_sha, zh_text, f"ZH Source revision mismatch for {canonical}")

    def test_rfc2119_parity_across_canonical_en_zh(self) -> None:
        canon_body = _strip_frontmatter_and_header(
            (REPO_ROOT / CONTRACT_REL).read_text(encoding="utf-8")
        )
        en_body = _strip_frontmatter_and_header(
            (REPO_ROOT / f"docs/en/{CONTRACT_REL}").read_text(encoding="utf-8")
        )
        zh_body = _strip_frontmatter_and_header(
            (REPO_ROOT / f"docs/zh-CN/{CONTRACT_REL}").read_text(encoding="utf-8")
        )
        self.assertEqual(canon_body, en_body)
        self.assertEqual(
            Counter(RFC2119_RE.findall(en_body)),
            Counter(RFC2119_RE.findall(zh_body)),
        )

    def test_required_schemas_constants_error_codes_and_gates_present(self) -> None:
        required_tokens = [
            "StageIOutcomeCorrespondenceContract",
            "ProceduralMemoryDescriptorContract",
            "NonAuthoritativeSkillReferenceContract",
            "observation_evidence_span_ref",
            "trusted_ingress_attestation_ref",
            "signature_verified",
            "deterministic_mapper_ref",
            "NON_LLM_DETERMINISTIC_PARSER",
            "outcome_representation_binding",
            "completion_signal_pointer",
            "qualifier_bindings",
            "meta_event_wrapper_absent",
            "prospective_cue_scan_clean",
            "llm_semantic_addition_detected",
            "proposition_observation_alignment_verdict",
            "ALIGNED_VERIFIED",
            "UNALIGNED_FIELD_MAPPING",
            "UNSUPPORTED_QUALIFIER",
            "LLM_SEMANTIC_ADDITION",
            "UNTRUSTED_INGRESS_ATTESTATION",
            "PROSPECTIVE_OR_WRAPPED_CUE",
            "SPAN_OR_SCOPE_INVALID",
            'executable_authority: "NEVER"',
            "dispatchable_by_brain: false",
            "auto_execution_prohibited: true",
            "embedded_command_like_spans",
            "UNVERIFIED_REPORTED",
            "skill_version_constraint",
            "observed_skill_digest_ref",
            "HISTORICAL_ASSOCIATION",
            "ADVISORY_RECOMMENDATION",
            "FAILURE_ANTI_PATTERN",
            "authorizes_execution: false",
            "PLAN_TO_OUTCOME_PROMOTION_REJECTED",
            "ERR_CM19_04_PROCEDURAL_EXEC_AUTHORITY_VIOLATION",
            "ERR_CM19_04_UNPINNED_SKILL_VERSION_REF",
            "ERR_CM19_04_AUTO_SKILL_INVOCATION_FORBIDDEN",
            "[TO_VALIDATE]",
            "FM-01",
            "FM-02",
            "FM-03",
            "FM-04",
            "GATE-CM19-04-01",
            "GATE-CM19-04-02",
            "GATE-CM19-04-03",
            "GATE-CM19-04-04",
            "GATE-CM19-04-05",
            "GATE-CM19-04-06",
        ]
        for rel in (CONTRACT_REL, f"docs/en/{CONTRACT_REL}", f"docs/zh-CN/{CONTRACT_REL}"):
            text = (REPO_ROOT / rel).read_text(encoding="utf-8")
            for tok in required_tokens:
                self.assertIn(tok, text, f"Missing token {tok!r} in {rel}")

    def test_stage2_backlinks_and_invariant_traceability(self) -> None:
        target_name = "procedural-memory-outcome-correspondence-and-skill-reference-isolation-contract.md"
        for rel in (EXT_REL, f"docs/en/{EXT_REL}", f"docs/zh-CN/{EXT_REL}"):
            text = (REPO_ROOT / rel).read_text(encoding="utf-8")
            self.assertIn(target_name, text, f"Missing CM19-04 back-link in {rel}")
            for inv in ("`I-04`", "`I-06`", "`I-12`", "`I-14`"):
                self.assertIn(inv, text, f"Missing invariant {inv} in {rel}")

        for rel in (SB_REL, f"docs/en/{SB_REL}", f"docs/zh-CN/{SB_REL}"):
            text = (REPO_ROOT / rel).read_text(encoding="utf-8")
            self.assertIn(target_name, text, f"Missing CM19-04 back-link in {rel}")
            self.assertIn("ProceduralMemoryDescriptorContract", text)
            self.assertIn("NonAuthoritativeSkillReferenceContract", text)


if __name__ == "__main__":
    unittest.main()
