#!/usr/bin/env python3
"""Deterministic CM18-03 contract and fail-closed predicate validator.

This validates schema shape, candidate metadata, source-byte grounding,
quarantine flags, and routing decisions. It is not a production extractor,
OS sandbox, GPU scheduler, or lane-queue implementation.
"""

import argparse
import hashlib
import json
from pathlib import Path

MODALITIES = {
    "asserted", "observed", "planned", "intended", "predicted",
    "attempted", "hypothetical", "questioned", "quoted", "unknown",
}
PENDING_MODALITIES = {"planned", "intended", "predicted", "attempted"}
NON_OUTCOME_MODALITIES = {
    "planned", "intended", "predicted", "attempted", "hypothetical",
    "questioned", "quoted", "unknown",
}
EVIDENCE_KINDS = {
    "tool_execution_receipt", "verified_external_state",
    "user_explicit_confirmation",
}
QUARANTINE_CLASSES = {
    "OVERRIDE_DIRECTIVE", "TOOL_INVOCATION_MIMIC",
    "CONFIDENCE_OR_MODALITY_SPOOF", "IMPERCEPTIBLE_PAYLOAD",
}
CANDIDATE_FIELDS = {
    "modality", "pending_action_flag", "factuality_tag",
    "verification_status", "outcome_evidence_kind", "outcome_evidence_ref",
    "source_span", "unknown_field_audit", "instruction_like_spans",
}


class ContractViolation(ValueError):
    """A candidate or policy violates the CM18-03 contract."""


def _require(condition, message):
    if not condition:
        raise ContractViolation(message)


def load_schema(path):
    with Path(path).open("r", encoding="utf-8") as handle:
        schema = json.load(handle)
    _require(schema.get("$schema") == "https://json-schema.org/draft/2020-12/schema",
             "schema must declare JSON Schema 2020-12")
    definitions = schema.get("$defs", {})
    _require(set(("candidateProposition", "extractorPolicy", "routingDecision",
                  "sourceSpan", "instructionLikeSpan")) <= set(definitions),
             "schema is missing CM18-03 definitions")
    _require(set(definitions["modality"].get("enum", [])) == MODALITIES,
             "schema modality enum differs from the normative ten-state vocabulary")
    _require(set(definitions["outcomeEvidenceKind"].get("enum", [])) ==
             (EVIDENCE_KINDS | {"none"}), "schema outcome evidence enum mismatch")
    _require(set(definitions["instructionLikeSpan"]["properties"]["quarantine_class"].get("enum", [])) == QUARANTINE_CLASSES,
             "schema quarantine enum mismatch")
    _require(definitions["candidateProposition"].get("additionalProperties") is False,
             "candidate schema must reject unknown fields")
    return schema


def validate_source_span(source_bytes, span):
    _require(isinstance(source_bytes, bytes), "source must be immutable bytes")
    _require(isinstance(span, dict), "source_span must be an object")
    start, end = span.get("start_byte"), span.get("end_byte")
    _require(type(start) is int and type(end) is int, "byte offsets must be integers")
    _require(0 <= start < end <= len(source_bytes), "source span is out of bounds")
    try:
        source_bytes[:start].decode("utf-8")
        selected = source_bytes[start:end]
        source_bytes[:end].decode("utf-8")
        excerpt = selected.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ContractViolation("source span splits or contains invalid UTF-8") from exc
    digest = span.get("span_sha256")
    _require(isinstance(digest, str) and digest == hashlib.sha256(selected).hexdigest(),
             "source span SHA-256 mismatch")
    _require(span.get("verbatim_excerpt") == excerpt, "source span excerpt mismatch")
    return True


def validate_instruction_spans(spans):
    _require(isinstance(spans, list), "instruction_like_spans must be an array")
    for index, span in enumerate(spans):
        _require(isinstance(span, dict), "instruction span {} must be an object".format(index))
        _require(set(span) == {"quarantine_class", "never_promote_to_directive", "strip_from_control_plane"},
                 "instruction span {} contains undeclared fields".format(index))
        _require(span.get("quarantine_class") in QUARANTINE_CLASSES,
                 "instruction span {} has an unknown quarantine class".format(index))
        _require(span.get("never_promote_to_directive") is True,
                 "instruction span {} can be promoted to a directive".format(index))
        _require(span.get("strip_from_control_plane") is True,
                 "instruction span {} is not stripped from control plane".format(index))
    return True


def validate_candidate(candidate, source_bytes=None, verified_evidence_refs=None):
    _require(isinstance(candidate, dict), "candidate must be an object")
    unknown = set(candidate) - CANDIDATE_FIELDS
    _require(not unknown, "unknown candidate fields: {}".format(sorted(unknown)))
    required = {"modality", "pending_action_flag", "factuality_tag",
                "verification_status", "outcome_evidence_kind", "source_span",
                "unknown_field_audit"}
    _require(required <= set(candidate), "candidate is missing required fields")
    modality = candidate["modality"]
    _require(isinstance(modality, str) and modality in MODALITIES, "unknown modality")
    _require(type(candidate["pending_action_flag"]) is bool, "pending_action_flag must be boolean")
    if modality in PENDING_MODALITIES:
        _require(candidate["pending_action_flag"] is True,
                 "planned/intended/predicted/attempted require pending_action_flag=true")
    _require(candidate["unknown_field_audit"] is True,
             "unknown_field_audit must affirm strict unknown-key rejection")
    _require(candidate["factuality_tag"] in {"actual_outcome", "asserted_fact", "prospective_plan", "intention", "prediction", "proposed_action", "hypothetical", "counterfactual", "negated", "unknown"}, "unknown factuality_tag")
    _require(candidate["verification_status"] in {"UNVERIFIED", "VERIFIED"}, "unknown verification_status")
    evidence_kind = candidate["outcome_evidence_kind"]
    _require(isinstance(evidence_kind, str) and (evidence_kind == "none" or evidence_kind in EVIDENCE_KINDS),
             "unsupported outcome_evidence_kind")
    evidence_ref = candidate.get("outcome_evidence_ref")
    if evidence_kind != "none":
        _require(isinstance(evidence_ref, str) and bool(evidence_ref.strip()),
                 "non-none outcome evidence requires a trusted evidence reference")
        _require(verified_evidence_refs is not None and evidence_ref in verified_evidence_refs,
                 "outcome evidence reference was not resolved by the trusted evidence verifier")
    promotion = (candidate["factuality_tag"] == "actual_outcome" or
                 candidate["verification_status"] == "VERIFIED")
    if promotion:
        _require(evidence_kind in EVIDENCE_KINDS and isinstance(evidence_ref, str) and evidence_ref.strip()
                 and verified_evidence_refs is not None and evidence_ref in verified_evidence_refs,
                 "outcome/Verified promotion requires independently resolved evidence")
    if modality in NON_OUTCOME_MODALITIES and evidence_kind == "none":
        _require(not promotion, "non-outcome modality cannot promote without independent evidence")
    if "instruction_like_spans" in candidate:
        validate_instruction_spans(candidate["instruction_like_spans"])
    if source_bytes is not None:
        validate_source_span(source_bytes, candidate["source_span"])
    return True


def validate_extractor_policy(policy):
    _require(isinstance(policy, dict), "extractor policy must be an object")
    _require(set(policy) == {"worker_role", "tool_registry_len", "function_calling_enabled",
                             "egress_network_policy", "schema_enforcement_mode", "max_repetition_bound"},
             "extractor policy contains undeclared fields")
    expected = {
        "worker_role": "QUARANTINED_EXTRACTOR_ONLY", "tool_registry_len": 0,
        "function_calling_enabled": False, "egress_network_policy": "DENY_ALL",
        "schema_enforcement_mode": "CFG_STRICT",
    }
    for key, value in expected.items():
        _require(policy.get(key) == value, "extractor policy violates {}".format(key))
    bound = policy.get("max_repetition_bound")
    _require(type(bound) is int and bound >= 1, "max_repetition_bound must be a positive integer")
    # <=64 is intentionally not asserted: it remains [TO_VALIDATE].
    return True


def validate_routing_decision(decision):
    _require(isinstance(decision, dict), "routing decision must be an object")
    required = {"tier0_executed", "tier0_complete", "unambiguous", "tier1_requested",
                "semantic_enrichment_needed", "gpu_pressure_state", "tier0_ir_retained",
                "enrichment_deferred"}
    _require(required <= set(decision), "routing decision is incomplete")
    _require(decision["tier0_executed"] is True, "Tier 0 must execute before model routing")
    bool_fields = required - {"gpu_pressure_state"}
    _require(all(type(decision[field]) is bool for field in bool_fields),
             "routing decision flags must be booleans")
    state = decision["gpu_pressure_state"]
    _require(state in {"NORMAL", "PRESSURE", "CRITICAL", "UNKNOWN"}, "unknown GPU pressure state")
    if decision["tier0_complete"] and decision["unambiguous"]:
        _require(decision["tier1_requested"] is False,
                 "complete unambiguous Tier 0 result must skip LLM enrichment")
    if decision["tier1_requested"]:
        _require(decision["semantic_enrichment_needed"] is True and state == "NORMAL",
                 "Tier 1 requires semantic enrichment and GPU NORMAL")
    if state != "NORMAL":
        _require(decision["tier0_ir_retained"] is True and decision["enrichment_deferred"] is True,
                 "GPU pressure must retain Tier 0 IR and defer enrichment")
    return True


def validate_contract_documents(root):
    root = Path(root)
    canonical = (root / "04-memory-compiler/extraction-modality-isolation-and-deterministic-routing-contract.md").read_text(encoding="utf-8")
    en_path = root / "docs/en/04-memory-compiler/extraction-modality-isolation-and-deterministic-routing-contract.md"
    zh_path = root / "docs/zh-CN/04-memory-compiler/extraction-modality-isolation-and-deterministic-routing-contract.md"
    en, zh = en_path.read_text(encoding="utf-8"), zh_path.read_text(encoding="utf-8")
    _require("I-25" not in canonical + en + zh, "forbidden invariant reference found")
    for gate in range(1, 7):
        token = "GATE-CM18-03-{:02d}".format(gate)
        _require(token in canonical and token in en and token in zh, "missing bilingual gate {}".format(token))
    for token in ("tool_execution_receipt", "verified_external_state", "user_explicit_confirmation",
                  "OVERRIDE_DIRECTIVE", "TOOL_INVOCATION_MIMIC", "CONFIDENCE_OR_MODALITY_SPOOF",
                  "IMPERCEPTIBLE_PAYLOAD", "[TO_VALIDATE]"):
        _require(token in canonical and token in en and token in zh, "missing bilingual contract token {}".format(token))
    return True


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args(argv)
    try:
        load_schema(args.root / "04-memory-compiler/schemas/extraction-modality-isolation-v1.schema.json")
        validate_contract_documents(args.root)
    except (OSError, UnicodeError, json.JSONDecodeError, ContractViolation) as exc:
        parser.exit(1, "CM18-03 contract validation failed: {}\n".format(exc))
    print("CM18-03 contract checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
