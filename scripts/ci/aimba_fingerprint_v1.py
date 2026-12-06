"""AIMBA v65 Fingerprint & Evidence Canonicalization Module (Pure Python stdlib)."""

from __future__ import annotations

import hashlib
import json
import re
import uuid
from typing import Any, Mapping, Sequence

MAX_SAFE_INTEGER: int = (2**53) - 1
MIN_SAFE_INTEGER: int = -MAX_SAFE_INTEGER

SCHEMA_VERSION_V1: str = "AIMBA-EV-V1"
LIVE_VERIFICATION_LAYER: str = "LIVE-VERIFY"
VALID_VERIFICATION_LAYERS: frozenset[str] = frozenset({"LOCAL-FAST", "LIVE-VERIFY"})
VALID_RESULTS: frozenset[str] = frozenset(
    {"LOCAL_PASS", "LIVE_PASS", "INCOMPLETE", "PENDING_LIVE_VERIFICATION"}
)
VALID_CREDENTIAL_SOURCES: frozenset[str] = frozenset(
    {"pat", "github_app_installation", "oauth_token"}
)
SHA1_HEX_RE = re.compile(r"^[0-9a-f]{40}$")
SHA256_HEX_RE = re.compile(r"^[0-9a-f]{64}$")
RFC3339_UTC_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$")

BASE_REQUIRED_FIELDS: frozenset[str] = frozenset(
    {
        "schema_version",
        "target_commit_sha",
        "verification_id",
        "verification_layer",
        "result",
        "observed_at",
        "evidence_digest",
    }
)

LIVE_EXTRA_FIELDS: frozenset[str] = frozenset(
    {
        "protection_fingerprint",
        "protection_observed_at",
        "observed_protection_scope",
        "observed_executor_identity",
    }
)

LIVE_REQUIRED_FIELDS: frozenset[str] = BASE_REQUIRED_FIELDS | LIVE_EXTRA_FIELDS

OBSERVED_PROTECTION_SCOPE_FIELDS: frozenset[str] = frozenset(
    {"classic_protection_url", "ruleset_ids", "target_ref"}
)

OBSERVED_EXECUTOR_IDENTITY_FIELDS: frozenset[str] = frozenset(
    {"actor_login", "actor_id", "credential_source", "credential_instance_id"}
)

VALID_BYPASS_ACTOR_TYPES: frozenset[str] = frozenset(
    {"Integration", "OrganizationAdmin", "RepositoryRole", "Team", "DeployKey", "User"}
)

VALID_BYPASS_MODES: frozenset[str] = frozenset({"always", "pull_request", "exempt"})

PROTECTION_SNAPSHOT_FIELDS: frozenset[str] = frozenset(
    {"checks", "contexts", "users", "teams", "apps", "bypass_actors", "rulesets"}
)

CHECK_ITEM_FIELDS: frozenset[str] = frozenset({"context", "app_id"})
IDENTITY_ITEM_FIELDS: frozenset[str] = frozenset({"id", "slug"})
BYPASS_ACTOR_FIELDS: frozenset[str] = frozenset({"actor_type", "actor_id", "bypass_mode"})
RULESET_FIELDS: frozenset[str] = frozenset(
    {"ruleset_id", "name", "enforcement", "rules", "bypass_actors"}
)
RULE_FIELDS: frozenset[str] = frozenset({"type", "parameters"})


class IncompleteError(Exception):
    """Raised on any schema, JCS, digest, duplicate, conflict, or unobservable error."""


def _validate_no_lone_surrogates(value: str) -> None:
    for ch in value:
        code = ord(ch)
        if 0xD800 <= code <= 0xDFFF:
            raise IncompleteError(f"Lone surrogate U+{code:04X} is forbidden in JCS/UTF-8")


def _utf16_be_key(value: str) -> bytes:
    _validate_no_lone_surrogates(value)
    return value.encode("utf-16-be")


def _validate_safe_int(value: int) -> int:
    if isinstance(value, bool):
        raise IncompleteError("Boolean cannot be treated as integer")
    if value < MIN_SAFE_INTEGER or value > MAX_SAFE_INTEGER:
        raise IncompleteError(
            f"Integer {value} outside safe JCS range [{MIN_SAFE_INTEGER}, {MAX_SAFE_INTEGER}]"
        )
    return value


def _strict_parse_int(raw: str) -> int:
    if raw == "-0":
        raise IncompleteError("Negative zero (-0) is forbidden in JCS")
    return _validate_safe_int(int(raw, 10))


def _reject_float(raw: str) -> Any:
    raise IncompleteError(f"Floating-point number {raw!r} is forbidden in JCS")


def _reject_constant(raw: str) -> Any:
    raise IncompleteError(f"Non-finite constant {raw!r} is forbidden in JCS")


def _no_duplicate_keys_hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, val in pairs:
        _validate_no_lone_surrogates(key)
        if key in result:
            raise IncompleteError(f"Duplicate JSON key intercepted: {key!r}")
        result[key] = val
    return result


def loads_strict_json(raw_json: str | bytes) -> Any:
    if isinstance(raw_json, bytes):
        if raw_json.startswith(b"\xef\xbb\xbf"):
            raise IncompleteError("UTF-8 BOM is forbidden")
        try:
            text = raw_json.decode("utf-8", errors="strict")
        except UnicodeDecodeError as exc:
            raise IncompleteError(f"Invalid UTF-8 input: {exc}") from exc
    elif isinstance(raw_json, str):
        if raw_json.startswith("\ufeff"):
            raise IncompleteError("BOM is forbidden")
        text = raw_json
    else:
        raise IncompleteError(f"Expected str or bytes, got {type(raw_json).__name__}")
    try:
        return json.loads(
            text,
            object_pairs_hook=_no_duplicate_keys_hook,
            parse_int=_strict_parse_int,
            parse_float=_reject_float,
            parse_constant=_reject_constant,
        )
    except IncompleteError:
        raise
    except (json.JSONDecodeError, ValueError, TypeError) as exc:
        raise IncompleteError(f"Invalid JSON input: {exc}") from exc


def _jcs_serialize_str(value: str) -> str:
    _validate_no_lone_surrogates(value)
    return json.dumps(value, ensure_ascii=False, allow_nan=False)


def _jcs_serialize_value(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        _validate_safe_int(value)
        return str(value)
    if isinstance(value, float):
        raise IncompleteError(f"Floating-point value {value!r} is forbidden in JCS")
    if isinstance(value, str):
        return _jcs_serialize_str(value)
    if isinstance(value, (list, tuple)):
        return "[" + ",".join(_jcs_serialize_value(item) for item in value) + "]"
    if isinstance(value, Mapping):
        for k in value.keys():
            if not isinstance(k, str):
                raise IncompleteError(f"JSON object keys must be str, got {type(k).__name__}")
        sorted_keys = sorted(value.keys(), key=_utf16_be_key)
        parts = [f"{_jcs_serialize_str(k)}:{_jcs_serialize_value(value[k])}" for k in sorted_keys]
        return "{" + ",".join(parts) + "}"
    raise IncompleteError(f"Unsupported type for JCS serialization: {type(value).__name__}")


def canonicalize_jcs(obj: Any) -> bytes:
    encoded = _jcs_serialize_value(obj).encode("utf-8")
    if encoded.startswith(b"\xef\xbb\xbf"):
        raise IncompleteError("UTF-8 BOM is forbidden")
    return encoded


def canonical_sha256_hex(obj: Any) -> str:
    return hashlib.sha256(canonicalize_jcs(obj)).hexdigest()


def _assert_closed_keys(
    obj: Mapping[str, Any],
    allowed_keys: frozenset[str],
    required_keys: frozenset[str] | None = None,
    context_name: str = "object",
) -> None:
    if not isinstance(obj, Mapping):
        raise IncompleteError(f"{context_name} must be a JSON object")
    keys = set(obj.keys())
    extra = keys - allowed_keys
    if extra:
        raise IncompleteError(f"Unexpected fields in closed {context_name}: {sorted(extra)}")
    if required_keys is not None:
        missing = required_keys - keys
        if missing:
            raise IncompleteError(f"Missing required fields in {context_name}: {sorted(missing)}")


def _require_non_empty_str(value: Any, field_name: str) -> str:
    if not isinstance(value, str) or not value:
        raise IncompleteError(f"{field_name} must be a non-empty string")
    _validate_no_lone_surrogates(value)
    return value


def resolve_bypass_actor(actor: Mapping[str, Any]) -> dict[str, Any]:
    _assert_closed_keys(
        actor,
        allowed_keys=BYPASS_ACTOR_FIELDS,
        required_keys=BYPASS_ACTOR_FIELDS,
        context_name="bypass_actor",
    )
    actor_type = actor["actor_type"]
    if not isinstance(actor_type, str) or actor_type not in VALID_BYPASS_ACTOR_TYPES:
        raise IncompleteError(f"Unknown bypass actor_type: {actor_type!r}")
    bypass_mode = actor["bypass_mode"]
    if not isinstance(bypass_mode, str) or bypass_mode not in VALID_BYPASS_MODES:
        raise IncompleteError(f"Unknown bypass_mode: {bypass_mode!r}")
    if actor_type == "DeployKey" and bypass_mode == "pull_request":
        raise IncompleteError("DeployKey is forbidden from using bypass_mode 'pull_request'")
    actor_id = actor["actor_id"]
    if actor_id is None or isinstance(actor_id, bool):
        raise IncompleteError(f"Unobservable or invalid actor_id {actor_id!r} for {actor_type}")
    if isinstance(actor_id, int):
        _validate_safe_int(actor_id)
    elif isinstance(actor_id, str):
        _require_non_empty_str(actor_id, f"{actor_type}.actor_id")
    else:
        raise IncompleteError(f"Unsupported actor_id type {type(actor_id).__name__} for {actor_type}")
    return {"actor_type": actor_type, "actor_id": actor_id, "bypass_mode": bypass_mode}


def _actor_id_sort_key(actor_id: int | str) -> tuple[int, Any]:
    return (0, actor_id) if isinstance(actor_id, int) else (1, _utf16_be_key(actor_id))


def _normalize_checks(checks: Sequence[Any]) -> list[dict[str, Any]]:
    if not isinstance(checks, (list, tuple)):
        raise IncompleteError("checks must be an array")
    seen: set[tuple[str, int | None]] = set()
    normalized: list[dict[str, Any]] = []
    for item in checks:
        _assert_closed_keys(item, allowed_keys=CHECK_ITEM_FIELDS, required_keys=frozenset({"context"}), context_name="checks[]")
        ctx = _require_non_empty_str(item["context"], "checks[].context")
        app_id = item.get("app_id")
        if app_id is not None:
            if not isinstance(app_id, int) or isinstance(app_id, bool):
                raise IncompleteError("checks[].app_id must be int or null")
            _validate_safe_int(app_id)
        key = (ctx, app_id)
        if key in seen:
            raise IncompleteError(f"Duplicate check entry (context={ctx!r}, app_id={app_id!r})")
        seen.add(key)
        normalized.append({"context": ctx, "app_id": app_id})
    normalized.sort(key=lambda x: (_utf16_be_key(x["context"]), 0 if x["app_id"] is None else 1, 0 if x["app_id"] is None else x["app_id"]))
    return normalized


def _normalize_contexts(contexts: Sequence[Any]) -> list[str]:
    if not isinstance(contexts, (list, tuple)):
        raise IncompleteError("contexts must be an array")
    return sorted({_require_non_empty_str(ctx, "contexts[]") for ctx in contexts}, key=_utf16_be_key)


def _normalize_id_entities(items: Sequence[Any], field_name: str) -> list[Any]:
    if not isinstance(items, (list, tuple)):
        raise IncompleteError(f"{field_name} must be an array")
    seen_ids: set[int | str] = set()
    normalized: list[Any] = []
    for item in items:
        if isinstance(item, Mapping):
            _assert_closed_keys(item, allowed_keys=IDENTITY_ITEM_FIELDS, required_keys=frozenset({"id"}), context_name=f"{field_name}[]")
            entity_id = item["id"]
            if isinstance(entity_id, bool) or not isinstance(entity_id, (int, str)):
                raise IncompleteError(f"{field_name}[].id must be int or str")
            if isinstance(entity_id, int):
                _validate_safe_int(entity_id)
            else:
                _require_non_empty_str(entity_id, f"{field_name}[].id")
            if entity_id in seen_ids:
                raise IncompleteError(f"Duplicate id {entity_id!r} in {field_name}")
            seen_ids.add(entity_id)
            entry: dict[str, Any] = {"id": entity_id}
            if "slug" in item:
                entry["slug"] = _require_non_empty_str(item["slug"], f"{field_name}[].slug")
            normalized.append((_actor_id_sort_key(entity_id), entry))
        elif isinstance(item, (int, str)) and not isinstance(item, bool):
            if isinstance(item, int):
                _validate_safe_int(item)
            else:
                _require_non_empty_str(item, f"{field_name}[]")
            if item in seen_ids:
                raise IncompleteError(f"Duplicate id {item!r} in {field_name}")
            seen_ids.add(item)
            normalized.append((_actor_id_sort_key(item), item))
        else:
            raise IncompleteError(f"Unsupported entry in {field_name}: {type(item).__name__}")
    normalized.sort(key=lambda pair: pair[0])
    return [pair[1] for pair in normalized]


def _normalize_bypass_actors(actors: Sequence[Any]) -> list[dict[str, Any]]:
    if not isinstance(actors, (list, tuple)):
        raise IncompleteError("bypass_actors must be an array")
    seen_identities: dict[tuple[str, int | str], str] = {}
    normalized: list[dict[str, Any]] = []
    for raw_actor in actors:
        resolved = resolve_bypass_actor(raw_actor)
        identity = (resolved["actor_type"], resolved["actor_id"])
        mode = resolved["bypass_mode"]
        if identity in seen_identities:
            prev_mode = seen_identities[identity]
            if prev_mode != mode:
                raise IncompleteError(f"Conflicting bypass_mode for {identity}: {prev_mode!r} vs {mode!r}")
            raise IncompleteError(f"Duplicate bypass_actor identity: {identity}")
        seen_identities[identity] = mode
        normalized.append(resolved)
    normalized.sort(key=lambda a: (_utf16_be_key(a["actor_type"]), _actor_id_sort_key(a["actor_id"]), _utf16_be_key(a["bypass_mode"])))
    return normalized


def _normalize_rules(rules: Sequence[Any]) -> list[dict[str, Any]]:
    if not isinstance(rules, (list, tuple)):
        raise IncompleteError("rules must be an array")
    seen_rules: set[tuple[str, str]] = set()
    normalized: list[tuple[tuple[bytes, str], dict[str, Any]]] = []
    for rule in rules:
        _assert_closed_keys(rule, allowed_keys=RULE_FIELDS, required_keys=frozenset({"type"}), context_name="ruleset.rules[]")
        rule_type = _require_non_empty_str(rule["type"], "ruleset.rules[].type")
        params = rule.get("parameters", {})
        if not isinstance(params, Mapping):
            raise IncompleteError("ruleset.rules[].parameters must be an object")
        params_sha256 = canonical_sha256_hex(params)
        dedup_key = (rule_type, params_sha256)
        if dedup_key in seen_rules:
            raise IncompleteError(f"Duplicate rule in ruleset: type={rule_type!r}, parameters_sha256={params_sha256}")
        seen_rules.add(dedup_key)
        entry: dict[str, Any] = {"type": rule_type}
        if "parameters" in rule:
            entry["parameters"] = params
        normalized.append(((_utf16_be_key(rule_type), params_sha256), entry))
    normalized.sort(key=lambda pair: pair[0])
    return [pair[1] for pair in normalized]


def _normalize_rulesets(rulesets: Sequence[Any]) -> list[dict[str, Any]]:
    if not isinstance(rulesets, (list, tuple)):
        raise IncompleteError("rulesets must be an array")
    seen_ids: set[int | str] = set()
    normalized: list[tuple[tuple[int, Any], dict[str, Any]]] = []
    for rs in rulesets:
        _assert_closed_keys(rs, allowed_keys=RULESET_FIELDS, required_keys=frozenset({"ruleset_id", "rules"}), context_name="rulesets[]")
        rs_id = rs["ruleset_id"]
        if isinstance(rs_id, bool) or not isinstance(rs_id, (int, str)):
            raise IncompleteError("rulesets[].ruleset_id must be int or str")
        if isinstance(rs_id, int):
            _validate_safe_int(rs_id)
        else:
            _require_non_empty_str(rs_id, "rulesets[].ruleset_id")
        if rs_id in seen_ids:
            raise IncompleteError(f"Duplicate ruleset_id: {rs_id!r}")
        seen_ids.add(rs_id)
        entry: dict[str, Any] = {"ruleset_id": rs_id, "rules": _normalize_rules(rs["rules"])}
        if "name" in rs:
            entry["name"] = _require_non_empty_str(rs["name"], "rulesets[].name")
        if "enforcement" in rs:
            entry["enforcement"] = _require_non_empty_str(rs["enforcement"], "rulesets[].enforcement")
        if "bypass_actors" in rs:
            entry["bypass_actors"] = _normalize_bypass_actors(rs["bypass_actors"])
        normalized.append((_actor_id_sort_key(rs_id), entry))
    normalized.sort(key=lambda pair: pair[0])
    return [pair[1] for pair in normalized]


def normalize_protection_snapshot(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    _assert_closed_keys(snapshot, allowed_keys=PROTECTION_SNAPSHOT_FIELDS, required_keys=frozenset(), context_name="protection_snapshot")
    out: dict[str, Any] = {}
    for key, fn in (
        ("checks", _normalize_checks),
        ("contexts", _normalize_contexts),
        ("users", lambda v: _normalize_id_entities(v, "users")),
        ("teams", lambda v: _normalize_id_entities(v, "teams")),
        ("apps", lambda v: _normalize_id_entities(v, "apps")),
        ("bypass_actors", _normalize_bypass_actors),
        ("rulesets", _normalize_rulesets),
    ):
        if key in snapshot:
            out[key] = fn(snapshot[key])
    return out


def compute_protection_fingerprint(snapshot: Mapping[str, Any]) -> str:
    return canonical_sha256_hex(normalize_protection_snapshot(snapshot))


def compute_evidence_digest(evidence: Mapping[str, Any]) -> str:
    if not isinstance(evidence, Mapping):
        raise IncompleteError("Evidence must be a JSON object")
    return canonical_sha256_hex({k: v for k, v in evidence.items() if k != "evidence_digest"})


def validate_evidence_v1(evidence_input: str | bytes | Mapping[str, Any]) -> dict[str, Any]:
    if isinstance(evidence_input, (str, bytes)):
        evidence = loads_strict_json(evidence_input)
    elif isinstance(evidence_input, Mapping):
        evidence = dict(evidence_input)
    else:
        raise IncompleteError(f"Unsupported evidence input type: {type(evidence_input).__name__}")
    if not isinstance(evidence, Mapping):
        raise IncompleteError("Top-level evidence must be a JSON object")
    if "verification_layer" not in evidence:
        raise IncompleteError("Missing required field: 'verification_layer'")
    layer = _require_non_empty_str(evidence["verification_layer"], "verification_layer")
    if layer not in VALID_VERIFICATION_LAYERS:
        raise IncompleteError(f"Unknown verification_layer: {layer!r}")
    is_live = layer == LIVE_VERIFICATION_LAYER
    if is_live:
        _assert_closed_keys(evidence, allowed_keys=LIVE_REQUIRED_FIELDS, required_keys=LIVE_REQUIRED_FIELDS, context_name="AIMBA-EV-V1(LIVE-VERIFY)")
    else:
        present_live = sorted(set(evidence.keys()) & LIVE_EXTRA_FIELDS)
        if present_live:
            raise IncompleteError(f"Non-LIVE layer {layer!r} must not contain LIVE fields: {present_live}")
        _assert_closed_keys(evidence, allowed_keys=BASE_REQUIRED_FIELDS, required_keys=BASE_REQUIRED_FIELDS, context_name=f"AIMBA-EV-V1({layer})")
    if evidence["schema_version"] != SCHEMA_VERSION_V1:
        raise IncompleteError(f"Invalid schema_version: {evidence['schema_version']!r}")
    if not SHA1_HEX_RE.match(_require_non_empty_str(evidence["target_commit_sha"], "target_commit_sha")):
        raise IncompleteError("Invalid target_commit_sha format")
    _require_non_empty_str(evidence["verification_id"], "verification_id")
    if _require_non_empty_str(evidence["result"], "result") not in VALID_RESULTS:
        raise IncompleteError(f"Invalid result enum: {evidence['result']!r}")
    if not RFC3339_UTC_RE.match(_require_non_empty_str(evidence["observed_at"], "observed_at")):
        raise IncompleteError("Invalid observed_at RFC3339 UTC timestamp")
    if not SHA256_HEX_RE.match(_require_non_empty_str(evidence["evidence_digest"], "evidence_digest")):
        raise IncompleteError("Invalid evidence_digest format")
    if is_live:
        if not SHA256_HEX_RE.match(_require_non_empty_str(evidence["protection_fingerprint"], "protection_fingerprint")):
            raise IncompleteError("Invalid protection_fingerprint format")
        if not RFC3339_UTC_RE.match(_require_non_empty_str(evidence["protection_observed_at"], "protection_observed_at")):
            raise IncompleteError("Invalid protection_observed_at RFC3339 UTC timestamp")
        scope = evidence["observed_protection_scope"]
        _assert_closed_keys(scope, allowed_keys=OBSERVED_PROTECTION_SCOPE_FIELDS, required_keys=OBSERVED_PROTECTION_SCOPE_FIELDS, context_name="observed_protection_scope")
        _require_non_empty_str(scope["classic_protection_url"], "observed_protection_scope.classic_protection_url")
        _require_non_empty_str(scope["target_ref"], "observed_protection_scope.target_ref")
        rs_ids = scope["ruleset_ids"]
        if not isinstance(rs_ids, list) or len({x for x in rs_ids if isinstance(x, int) and not isinstance(x, bool) and _validate_safe_int(x) == x}) != len(rs_ids):
            raise IncompleteError("observed_protection_scope.ruleset_ids must be a list of unique safe integers")
        executor = evidence["observed_executor_identity"]
        _assert_closed_keys(executor, allowed_keys=OBSERVED_EXECUTOR_IDENTITY_FIELDS, required_keys=OBSERVED_EXECUTOR_IDENTITY_FIELDS, context_name="observed_executor_identity")
        _require_non_empty_str(executor["actor_login"], "observed_executor_identity.actor_login")
        actor_id = executor["actor_id"]
        if isinstance(actor_id, bool) or not isinstance(actor_id, int):
            raise IncompleteError("observed_executor_identity.actor_id must be a safe integer")
        _validate_safe_int(actor_id)
        if _require_non_empty_str(executor["credential_source"], "observed_executor_identity.credential_source") not in VALID_CREDENTIAL_SOURCES:
            raise IncompleteError("Invalid observed_executor_identity.credential_source")
        _require_non_empty_str(executor["credential_instance_id"], "observed_executor_identity.credential_instance_id")
    if evidence["evidence_digest"] != compute_evidence_digest(evidence):
        raise IncompleteError("evidence_digest mismatch")
    return dict(evidence)


class AuthHandle:
    __slots__ = ("_token", "credential_instance_id", "actor_login", "actor_id", "credential_source")

    def __init__(self, token: str, actor_login: str, actor_id: int, credential_source: str = "pat") -> None:
        if not isinstance(token, str) or not token:
            raise IncompleteError("AuthHandle token must be a non-empty string")
        _require_non_empty_str(actor_login, "AuthHandle.actor_login")
        if isinstance(actor_id, bool) or not isinstance(actor_id, int):
            raise IncompleteError("AuthHandle.actor_id must be a safe integer")
        _validate_safe_int(actor_id)
        if credential_source not in VALID_CREDENTIAL_SOURCES:
            raise IncompleteError(f"Unknown credential_source: {credential_source!r}")
        self._token = token
        self.credential_instance_id = f"cred-{uuid.uuid4().hex}"
        self.actor_login = actor_login
        self.actor_id = actor_id
        self.credential_source = credential_source

    def to_executor_identity(self) -> dict[str, Any]:
        return {
            "actor_login": self.actor_login,
            "actor_id": self.actor_id,
            "credential_source": self.credential_source,
            "credential_instance_id": self.credential_instance_id,
        }

    def __repr__(self) -> str:
        return f"AuthHandle(credential_instance_id={self.credential_instance_id!r}, actor_login={self.actor_login!r}, actor_id={self.actor_id!r})"


def verify_same_auth_handle(git_handle: AuthHandle, api_handle: AuthHandle) -> str:
    if not isinstance(git_handle, AuthHandle) or not isinstance(api_handle, AuthHandle):
        raise IncompleteError("Both git_handle and api_handle must be AuthHandle instances")
    if git_handle is not api_handle:
        raise IncompleteError("Git transport and API verification must use the same AuthHandle instance")
    if git_handle.credential_instance_id != api_handle.credential_instance_id:
        raise IncompleteError("credential_instance_id mismatch")
    return git_handle.credential_instance_id
