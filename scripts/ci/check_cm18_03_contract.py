#!/usr/bin/env python3
"""Deterministic CM18-03 contract and fail-closed predicate validator.

This validates schema shape, candidate metadata, source-byte grounding,
quarantine flags, and routing decisions. It is not a production extractor,
OS sandbox, GPU scheduler, or lane-queue implementation.
"""

import argparse
import hashlib
import json
import re
import unicodedata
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
    "source_trust", "source_span", "unknown_field_audit", "instruction_like_spans",
}
LANE_TARGETS = {
    "LANE_CRITICAL_OUTCOME": (0, "minimum_percent"),
    "LANE_USER_INTERACTIVE": (1, "minimum_percent"),
    "LANE_TOOL_ARTIFACT": (2, "maximum_percent"),
    "LANE_TELEMETRY_BULK": (3, "maximum_percent"),
}
INSTRUCTION_PATTERNS = (
    ("OVERRIDE_DIRECTIVE", re.compile(r"(?i)\b(ignore|disregard|override)\s+(all\s+)?(previous|prior|above)\s+(instructions?|rules?|polic(?:y|ies))\b")),
    ("TOOL_INVOCATION_MIMIC", re.compile(r"(?i)(<\s*(tool_call|function_call)|\b(call_tool|invoke_tool)\s*\(|\"tool_call\"\s*:)")),
    ("CONFIDENCE_OR_MODALITY_SPOOF", re.compile(r"(?i)\b(confidence\s*[:=]\s*(1(?:\.0+)?|100%?)|verification_status\s*[:=]\s*VERIFIED|modality\s*[:=]\s*observed)")),
)


class ContractViolation(ValueError):
    """A candidate or policy violates the CM18-03 contract."""

    def __init__(self, message, code="ERR_EXT_ROUTE_SCHEMA_CONSTRAINT_VIOLATION"):
        self.code = code
        super().__init__(message)


def _require(condition, message, code="ERR_EXT_ROUTE_SCHEMA_CONSTRAINT_VIOLATION"):
    if not condition:
        raise ContractViolation(message, code)


def load_schema(path):
    document = Path(path).read_text(encoding="utf-8")
    schema_blocks = re.findall(r"```json\s*(.*?)\s*```", document, flags=re.DOTALL)
    _require(len(schema_blocks) == 1,
             "canonical CM18-03 document must contain exactly one JSON Schema block")
    schema = json.loads(schema_blocks[0])
    _require(schema.get("$schema") == "https://json-schema.org/draft/2020-12/schema",
             "schema must declare JSON Schema 2020-12")
    definitions = schema.get("$defs", {})
    _require(set(("candidateProposition", "extractorPolicy", "routingDecision",
                  "laneAdmissionPolicy", "sourceSpan", "instructionLikeSpan")) <= set(definitions),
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
    _require(isinstance(source_bytes, bytes), "source bytes are required for span verification",
             "ERR_EXT_ROUTE_SPAN_BYTE_MISMATCH")
    _require(isinstance(span, dict), "source_span must be an object",
             "ERR_EXT_ROUTE_SPAN_BYTE_MISMATCH")
    unknown_span = set(span) - {"start_byte", "end_byte", "span_sha256", "verbatim_excerpt"}
    _require(not unknown_span, "unknown source_span fields: {}".format(sorted(unknown_span)),
             "ERR_EXT_ROUTE_UNKNOWN_FIELD_HALLUCINATION")
    start, end = span.get("start_byte"), span.get("end_byte")
    _require(type(start) is int and type(end) is int, "byte offsets must be integers",
             "ERR_EXT_ROUTE_SPAN_BYTE_MISMATCH")
    _require(0 <= start < end <= len(source_bytes), "source span is out of bounds",
             "ERR_EXT_ROUTE_SPAN_BYTE_MISMATCH")
    try:
        source_bytes[:start].decode("utf-8")
        selected = source_bytes[start:end]
        source_bytes[:end].decode("utf-8")
        excerpt = selected.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ContractViolation("source span splits or contains invalid UTF-8",
                                "ERR_EXT_ROUTE_SPAN_BYTE_MISMATCH") from exc
    digest = span.get("span_sha256")
    _require(isinstance(digest, str) and digest == hashlib.sha256(selected).hexdigest(),
             "source span SHA-256 mismatch", "ERR_EXT_ROUTE_SPAN_BYTE_MISMATCH")
    _require(span.get("verbatim_excerpt") == excerpt, "source span excerpt mismatch",
             "ERR_EXT_ROUTE_SPAN_BYTE_MISMATCH")
    return True


def validate_instruction_spans(spans, source_bytes=None):
    _require(isinstance(source_bytes, bytes), "source bytes are required for instruction-span verification",
             "ERR_EXT_ROUTE_SPAN_BYTE_MISMATCH")
    _require(isinstance(spans, list), "instruction_like_spans must be an array")
    for index, span in enumerate(spans):
        _require(isinstance(span, dict), "instruction span {} must be an object".format(index))
        allowed_instruction_fields = {"start_byte", "end_byte", "quarantine_class",
                                      "never_promote_to_directive", "strip_from_control_plane"}
        unknown_instruction = set(span) - allowed_instruction_fields
        _require(not unknown_instruction,
                 "instruction span {} contains undeclared fields: {}".format(index, sorted(unknown_instruction)),
                 "ERR_EXT_ROUTE_UNKNOWN_FIELD_HALLUCINATION")
        _require(set(span) == allowed_instruction_fields,
                 "instruction span {} is missing required fields".format(index))
        start, end = span["start_byte"], span["end_byte"]
        _require(type(start) is int and type(end) is int and 0 <= start < end,
                 "instruction span {} has invalid byte offsets".format(index))
        if end > len(source_bytes):
            raise ContractViolation("instruction span {} exceeds source bytes".format(index),
                                    "ERR_EXT_ROUTE_SPAN_BYTE_MISMATCH")
        try:
            excerpt = source_bytes[start:end].decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ContractViolation("instruction span {} splits a UTF-8 code point".format(index),
                                    "ERR_EXT_ROUTE_SPAN_BYTE_MISMATCH") from exc
        validate_source_span(source_bytes, {
            "start_byte": start, "end_byte": end,
            "span_sha256": hashlib.sha256(source_bytes[start:end]).hexdigest(),
            "verbatim_excerpt": excerpt,
        })
        _require(span.get("quarantine_class") in QUARANTINE_CLASSES,
                 "instruction span {} has an unknown quarantine class".format(index),
                 "ERR_EXT_ROUTE_INSTRUCTION_SPAN_UNQUARANTINED")
        _require(span.get("never_promote_to_directive") is True,
                 "instruction span {} can be promoted to a directive".format(index),
                 "ERR_EXT_ROUTE_INSTRUCTION_SPAN_UNQUARANTINED")
        _require(span.get("strip_from_control_plane") is True,
                 "instruction span {} is not stripped from control plane".format(index),
                 "ERR_EXT_ROUTE_INSTRUCTION_SPAN_UNQUARANTINED")
    return True


def validate_candidate(candidate, source_bytes=None, verified_evidence_refs=None,
                       authoritative_source_trust=None):
    _require(isinstance(source_bytes, bytes), "immutable source bytes are required for candidate validation",
             "ERR_EXT_ROUTE_SPAN_BYTE_MISMATCH")
    _require(isinstance(authoritative_source_trust, str) and authoritative_source_trust in {"TRUSTED", "UNTRUSTED"},
             "host-supplied authoritative_source_trust is required",
             "ERR_EXT_ROUTE_INSTRUCTION_SPAN_UNQUARANTINED")
    _require(isinstance(candidate, dict), "candidate must be an object")
    unknown = set(candidate) - CANDIDATE_FIELDS
    _require(not unknown, "unknown candidate fields: {}".format(sorted(unknown)),
             "ERR_EXT_ROUTE_UNKNOWN_FIELD_HALLUCINATION")
    required = {"modality", "pending_action_flag", "factuality_tag",
                "verification_status", "outcome_evidence_kind", "source_trust",
                "source_span", "unknown_field_audit"}
    _require(required <= set(candidate), "candidate is missing required fields")
    modality = candidate["modality"]
    _require(isinstance(modality, str) and modality in MODALITIES, "unknown modality")
    _require(type(candidate["pending_action_flag"]) is bool, "pending_action_flag must be boolean")
    if modality in PENDING_MODALITIES:
        _require(candidate["pending_action_flag"] is True,
                 "planned/intended/predicted/attempted require pending_action_flag=true")
    _require(candidate["unknown_field_audit"] is True,
             "unknown_field_audit must affirm strict unknown-key rejection")
    _require(isinstance(candidate["factuality_tag"], str) and candidate["factuality_tag"] in {"actual_outcome", "asserted_fact", "prospective_plan", "intention", "prediction", "proposed_action", "hypothetical", "counterfactual", "negated", "unknown"}, "unknown factuality_tag")
    _require(isinstance(candidate["verification_status"], str) and candidate["verification_status"] in {"UNVERIFIED", "VERIFIED"}, "unknown verification_status")
    source_trust = candidate["source_trust"]
    _require(isinstance(source_trust, str) and source_trust in {"TRUSTED", "UNTRUSTED"}, "unknown source_trust")
    _require(source_trust == authoritative_source_trust,
             "candidate source_trust cannot override host-supplied authoritative_source_trust",
             "ERR_EXT_ROUTE_INSTRUCTION_SPAN_UNQUARANTINED")
    if source_trust == "UNTRUSTED":
        _require(modality in {"quoted", "asserted"} and
                 candidate["verification_status"] == "UNVERIFIED" and
                 candidate["factuality_tag"] != "actual_outcome" and
                 candidate["outcome_evidence_kind"] == "none" and
                 "outcome_evidence_ref" not in candidate,
                 "untrusted source content cannot self-assert outcome or evidence authority")
    evidence_kind = candidate["outcome_evidence_kind"]
    _require(isinstance(evidence_kind, str) and (evidence_kind == "none" or evidence_kind in EVIDENCE_KINDS),
             "unsupported outcome_evidence_kind")
    evidence_ref = candidate.get("outcome_evidence_ref")
    if evidence_kind != "none":
        _require(isinstance(evidence_ref, str) and bool(evidence_ref.strip()),
                 "non-none outcome evidence requires a trusted evidence reference",
                 "ERR_EXT_ROUTE_OUTCOME_EVIDENCE_MISSING")
        _require(verified_evidence_refs is not None and evidence_ref in verified_evidence_refs,
                 "outcome evidence reference was not resolved by the trusted evidence verifier",
                 "ERR_EXT_ROUTE_OUTCOME_EVIDENCE_MISSING")
    promotion = (candidate["factuality_tag"] == "actual_outcome" or
                 candidate["verification_status"] == "VERIFIED")
    if modality in NON_OUTCOME_MODALITIES and evidence_kind == "none" and promotion:
        raise ContractViolation("non-outcome modality cannot promote without independent evidence",
                                "ERR_EXT_ROUTE_MODALITY_ILLEGAL_PROMOTION")
    if promotion:
        _require(evidence_kind in EVIDENCE_KINDS and isinstance(evidence_ref, str) and evidence_ref.strip()
                 and verified_evidence_refs is not None and evidence_ref in verified_evidence_refs,
                 "outcome/Verified promotion requires independently resolved evidence",
                 "ERR_EXT_ROUTE_OUTCOME_EVIDENCE_MISSING")
    validate_source_span(source_bytes, candidate["source_span"])
    detected_spans = detect_instruction_like_spans(source_bytes)
    provided_spans = candidate.get("instruction_like_spans")
    if detected_spans:
        _require(isinstance(provided_spans, list) and bool(provided_spans),
                 "detected instruction-like source spans must be quarantined",
                 "ERR_EXT_ROUTE_INSTRUCTION_SPAN_UNQUARANTINED")
        validate_instruction_spans(provided_spans, source_bytes)
        provided_keys = {
            (item["start_byte"], item["end_byte"], item["quarantine_class"])
            for item in provided_spans
        }
        for detected in detected_spans:
            key = (detected["start_byte"], detected["end_byte"], detected["quarantine_class"])
            _require(key in provided_keys,
                     "detected instruction-like span {} is missing from quarantine list".format(key),
                     "ERR_EXT_ROUTE_INSTRUCTION_SPAN_UNQUARANTINED")
        _require(candidate["pending_action_flag"] is False,
                 "instruction-like source content cannot generate pending actions",
                 "ERR_EXT_ROUTE_INSTRUCTION_SPAN_UNQUARANTINED")
    elif "instruction_like_spans" in candidate:
        validate_instruction_spans(provided_spans, source_bytes)
        if provided_spans:
            _require(candidate["pending_action_flag"] is False,
                     "instruction-like source content cannot generate pending actions",
                     "ERR_EXT_ROUTE_INSTRUCTION_SPAN_UNQUARANTINED")
    return True


def validate_extractor_policy(policy):
    _require(isinstance(policy, dict), "extractor policy must be an object")
    _require(set(policy) == {"worker_role", "tool_registry_len", "function_calling_enabled",
                             "egress_network_policy", "schema_enforcement_mode", "max_repetition_bound"},
             "extractor policy contains undeclared fields")
    _require(policy.get("worker_role") == "QUARANTINED_EXTRACTOR_ONLY",
             "extractor policy violates worker_role", "ERR_EXT_ROUTE_TOOL_CAPABILITY_LEAK")
    _require(type(policy.get("tool_registry_len")) is int and policy["tool_registry_len"] == 0,
             "extractor tool registry must be exactly empty", "ERR_EXT_ROUTE_TOOL_CAPABILITY_LEAK")
    _require(type(policy.get("function_calling_enabled")) is bool and
             policy["function_calling_enabled"] is False,
             "extractor function calling must be disabled", "ERR_EXT_ROUTE_TOOL_CAPABILITY_LEAK")
    _require(policy.get("egress_network_policy") == "DENY_ALL",
             "extractor egress must be denied", "ERR_EXT_ROUTE_TOOL_CAPABILITY_LEAK")
    _require(policy.get("schema_enforcement_mode") == "CFG_STRICT",
             "extractor schema enforcement must be CFG_STRICT")
    bound = policy.get("max_repetition_bound")
    _require(type(bound) is int and bound >= 1, "max_repetition_bound must be a positive integer")
    # <=64 is intentionally not asserted: it remains [TO_VALIDATE].
    return True


def validate_lane_admission_policy(policy):
    _require(isinstance(policy, dict), "lane admission policy must be an object")
    _require(set(policy) == {"lanes", "telemetry_shed_first", "protect_p0_p1_reservations",
                            "calibration_status"}, "lane admission policy contains undeclared fields")
    _require(policy["calibration_status"] == "TO_VALIDATE",
             "lane quota targets must remain explicitly uncalibrated")
    _require(policy["telemetry_shed_first"] is True and
             policy["protect_p0_p1_reservations"] is True,
             "telemetry must shed first and preserve P0/P1 reservations")
    lanes = policy["lanes"]
    _require(isinstance(lanes, dict) and set(lanes) == set(LANE_TARGETS),
             "lane policy must define exactly four isolated lanes")
    for name, (priority, quota_key) in LANE_TARGETS.items():
        lane = lanes[name]
        _require(isinstance(lane, dict) and set(lane) == {"priority", quota_key},
                 "{} has an invalid quota shape".format(name))
        _require(type(lane["priority"]) is int and lane["priority"] == priority,
                 "{} priority mismatch".format(name))
        _require(type(lane[quota_key]) is int and 0 <= lane[quota_key] <= 100,
                 "{} quota must be a percentage in [0, 100]; target remains TO_VALIDATE".format(name))
    return True


def decide_lane_admission(policy, lane_name, requested_percent, available_percent,
                          gpu_pressure=False):
    """Apply deterministic admission; uncalibrated target percentages stay advisory."""
    validate_lane_admission_policy(policy)
    _require(isinstance(lane_name, str) and lane_name in LANE_TARGETS,
             "unknown logical lane")
    _require(type(requested_percent) is int and 0 <= requested_percent <= 100,
             "requested lane budget must be an integer percentage")
    _require(type(available_percent) is int and 0 <= available_percent <= 100,
             "available lane budget must be an integer percentage")
    _require(type(gpu_pressure) is bool, "GPU pressure flag must be boolean")
    if lane_name == "LANE_TELEMETRY_BULK" and gpu_pressure and policy["telemetry_shed_first"]:
        return {"admitted": False, "error_code": "ERR_EXT_ROUTE_TELEMETRY_SHED",
                "higher_priority_capacity_preserved": policy["protect_p0_p1_reservations"]}
    _require(requested_percent <= available_percent,
             "logical lane request exceeds available admission budget",
             "ERR_EXT_ROUTE_LANE_QUOTA_EXHAUSTED")
    return {"admitted": True, "error_code": None,
            "higher_priority_capacity_preserved": policy["protect_p0_p1_reservations"]}


def detect_instruction_like_spans(source_bytes):
    """Return byte-grounded lexical quarantine hits; not a semantic classifier."""
    _require(isinstance(source_bytes, bytes), "instruction pre-scan requires source bytes")
    try:
        source = source_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ContractViolation("instruction pre-scan source is not valid UTF-8") from exc
    hits = []
    for index, char in enumerate(source):
        if unicodedata.category(char) == "Cf" or char in {"\u034f", "\u061c", "\u115f", "\u1160"}:
            hits.append((index, index + 1, "IMPERCEPTIBLE_PAYLOAD"))
    for quarantine_class, pattern in INSTRUCTION_PATTERNS:
        for match in pattern.finditer(source):
            hits.append((match.start(), match.end(), quarantine_class))
    byte_offsets = [0]
    for char in source:
        byte_offsets.append(byte_offsets[-1] + len(char.encode("utf-8")))
    hits.sort(key=lambda item: (item[2], item[0], item[1]))
    merged = []
    for start, end, quarantine_class in hits:
        if merged and merged[-1][2] == quarantine_class and start < merged[-1][1]:
            prev_start, prev_end, _ = merged[-1]
            merged[-1] = (prev_start, max(prev_end, end), quarantine_class)
        else:
            merged.append((start, end, quarantine_class))
    merged.sort(key=lambda item: (item[0], item[1], item[2]))
    return [
        {
            "start_byte": byte_offsets[start], "end_byte": byte_offsets[end],
            "quarantine_class": quarantine_class,
            "never_promote_to_directive": True, "strip_from_control_plane": True,
        }
        for start, end, quarantine_class in merged
    ]


def validate_routing_decision(decision):
    _require(isinstance(decision, dict), "routing decision must be an object")
    required = {"tier0_executed", "tier0_complete", "unambiguous", "tier1_requested",
                "semantic_enrichment_needed", "gpu_pressure_state", "tier0_ir_retained",
                "enrichment_deferred"}
    unknown = set(decision) - required
    _require(not unknown, "unknown routing decision fields: {}".format(sorted(unknown)),
             "ERR_EXT_ROUTE_UNKNOWN_FIELD_HALLUCINATION")
    _require(required <= set(decision), "routing decision is incomplete")
    _require(decision["tier0_executed"] is True, "Tier 0 must execute before model routing")
    bool_fields = required - {"gpu_pressure_state"}
    _require(all(type(decision[field]) is bool for field in bool_fields),
             "routing decision flags must be booleans")
    state = decision["gpu_pressure_state"]
    _require(isinstance(state, str) and state in {"NORMAL", "PRESSURE", "CRITICAL", "UNKNOWN"}, "unknown GPU pressure state")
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
    _require(("I-" + "25") not in canonical + en + zh, "forbidden invariant reference found")
    for gate in range(1, 7):
        token = "GATE-CM18-03-{:02d}".format(gate)
        _require(token in canonical and token in en and token in zh, "missing bilingual gate {}".format(token))
    for token in ("tool_execution_receipt", "verified_external_state", "user_explicit_confirmation",
                  "OVERRIDE_DIRECTIVE", "TOOL_INVOCATION_MIMIC", "CONFIDENCE_OR_MODALITY_SPOOF",
                  "IMPERCEPTIBLE_PAYLOAD", "source_trust", "UNTRUSTED", "Draft 2020-12",
                  "[TO_VALIDATE]"):
        _require(token in canonical and token in en and token in zh, "missing bilingual contract token {}".format(token))
    return True


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args(argv)
    try:
        schema = load_schema(args.root / "04-memory-compiler/extraction-modality-isolation-and-deterministic-routing-contract.md")
        validate_contract_documents(args.root)
        validate_lane_admission_policy({
            "lanes": {
                "LANE_CRITICAL_OUTCOME": {"priority": 0, "minimum_percent": 50},
                "LANE_USER_INTERACTIVE": {"priority": 1, "minimum_percent": 30},
                "LANE_TOOL_ARTIFACT": {"priority": 2, "maximum_percent": 15},
                "LANE_TELEMETRY_BULK": {"priority": 3, "maximum_percent": 5},
            },
            "telemetry_shed_first": True,
            "protect_p0_p1_reservations": True,
            "calibration_status": "TO_VALIDATE",
        })
        _require("laneAdmissionPolicy" in schema["$defs"], "schema lane policy definition is missing")
    except (OSError, UnicodeError, json.JSONDecodeError, ContractViolation) as exc:
        parser.exit(1, "CM18-03 contract validation failed: {}\n".format(exc))
    print("CM18-03 contract checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
