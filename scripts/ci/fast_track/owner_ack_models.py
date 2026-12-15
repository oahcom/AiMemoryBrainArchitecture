"""Data models, YAML parser, and status renderer for AIMBA Owner ACK validator."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

try:  # Optional: governed ratchet YAML is parsed strictly if PyYAML is present.
    import yaml as _yaml
except ImportError:  # pragma: no cover - exercised only on stdlib-only runners.
    _yaml = None

STATUS_ELIGIBLE = "ELIGIBLE"
STATUS_FALLBACK = "FALLBACK_TO_TRAIN_STRICT_REVIEW"
IDEMPOTENT_COMMENT_MARKER = "<!-- AIMBA_FAST_TRACK_STATUS_COMMENT -->"
_FORBIDDEN_OWNER_ROLES: frozenset[str] = frozenset({"worker", "author", "committer"})


class GitHubContextError(RuntimeError):
    """Fail-closed error raised when GitHub context cannot be trusted in full."""


@dataclass(frozen=True)
class SessionIdentityRatchetContext:
    """Identity ratchet context enforcing L-02 session & role isolation."""

    worker_session_id: str | None = None
    author_session_id: str | None = None
    committer_session_id: str | None = None
    worker_login: str | None = None
    committer_login: str | None = None
    retired_session_ids: frozenset[str] = field(default_factory=frozenset)
    allowed_roles_by_owner: Mapping[str, frozenset[str]] = field(default_factory=dict)
    trusted_logins_by_owner: Mapping[str, frozenset[str]] = field(default_factory=dict)
    trusted_session_ids_by_owner: Mapping[str, frozenset[str]] = field(default_factory=dict)
    default_allowed_roles: frozenset[str] = field(default_factory=frozenset)

    def has_producer_session_ids(self) -> bool:
        return any(
            isinstance(sid, str) and bool(sid.strip())
            for sid in (
                self.worker_session_id,
                self.author_session_id,
                self.committer_session_id,
            )
        )

    def forbidden_session_ids(self) -> set[str]:
        ids: set[str] = {s.strip().lower() for s in self.retired_session_ids if s and s.strip()}
        for sid in (
            self.worker_session_id,
            self.author_session_id,
            self.committer_session_id,
        ):
            if sid and sid.strip():
                ids.add(sid.strip().lower())
        return ids

    def shared_or_producer_logins(self, pr_author: str) -> set[str]:
        logins: set[str] = set()
        for login in (pr_author, self.worker_login, self.committer_login):
            if login and login.strip():
                logins.add(login.strip().lower())
        logins.update(self.multi_owner_trusted_logins())
        return logins

    def multi_owner_trusted_logins(self) -> set[str]:
        """Return normalized logins configured as trusted for 2+ distinct owners."""
        owners_by_login: dict[str, set[str]] = {}
        for owner, trusted in self.trusted_logins_by_owner.items():
            norm_owner = str(owner).strip().upper()
            if not norm_owner:
                continue
            for item in trusted:
                if isinstance(item, str) and item.strip():
                    owners_by_login.setdefault(item.strip().lower(), set()).add(norm_owner)
        return {
            login for login, owners in owners_by_login.items() if len(owners) >= 2
        }

    def is_role_allowed(self, owner: str, role: str) -> bool:
        norm_role = role.strip().lower()
        if not norm_role or norm_role in _FORBIDDEN_OWNER_ROLES:
            return False
        if owner in self.allowed_roles_by_owner:
            allowed = {
                r.strip().lower()
                for r in self.allowed_roles_by_owner[owner]
                if r.strip().lower() not in _FORBIDDEN_OWNER_ROLES
            }
        else:
            allowed = {
                r.strip().lower()
                for r in self.default_allowed_roles
                if r.strip().lower() not in _FORBIDDEN_OWNER_ROLES
            }
        return norm_role in allowed

    def is_login_trusted_for_owner(self, owner: str, login: str) -> bool:
        norm_owner = owner.strip().upper()
        norm_login = login.strip().lower()
        if not norm_owner or not norm_login:
            return False
        trusted = self.trusted_logins_by_owner.get(norm_owner)
        if not trusted:
            return False
        return norm_login in {
            item.strip().lower() for item in trusted if isinstance(item, str) and item.strip()
        }

    def is_shared_session_bound_to_owner(self, owner: str, session_id: str) -> bool:
        norm_owner = owner.strip().upper()
        norm_sid = session_id.strip().lower()
        if not norm_owner or not norm_sid:
            return False
        bound = self.trusted_session_ids_by_owner.get(norm_owner)
        if not bound:
            return False
        return norm_sid in {
            item.strip().lower() for item in bound if isinstance(item, str) and item.strip()
        }




def render_status_markdown(verdict: Mapping[str, Any]) -> str:
    """Render idempotent PR status summary Markdown from a verdict dict."""
    status = verdict.get("fast_track_status", STATUS_FALLBACK)
    missing = verdict.get("missing_owners") or []
    missing_str = ", ".join(missing) if missing else "NONE"
    bound_sha = verdict.get("bound_head_sha", "")
    required_str = ", ".join(verdict.get("required_owners") or []) or "NONE"
    approved_str = ", ".join(verdict.get("approved_owners") or []) or "NONE"
    failures = verdict.get("failures") or []

    lines = [
        IDEMPOTENT_COMMENT_MARKER,
        "### AIMBA Fast-Track Owner ACK Status",
        "",
        f"- `FAST_TRACK_STATUS: {status}`",
        f"- `MISSING_OWNERS: {missing_str}`",
        f"- `BOUND_HEAD_SHA: {bound_sha}`",
        f"- `REQUIRED_OWNERS: {required_str}`",
        f"- `APPROVED_OWNERS: {approved_str}`",
    ]
    if verdict.get("semantic_patch_hash"):
        lines.append(f"- `SEMANTIC_PATCH_HASH: {verdict['semantic_patch_hash']}`")
    if failures:
        lines.append(f"- `DIAGNOSTICS: {', '.join(failures)}`")
    return "\n".join(lines) + "\n"




def _parse_session_ratchet_yaml(text: str) -> dict[str, Any]:
    """Parse the governed session-ratchet YAML into a plain mapping.

    PyYAML is used when available; otherwise only the documented subset is
    accepted (`key: scalar`, inline `[a, b]` lists and one nested mapping level).
    Anything outside that subset raises GitHubContextError (fail-closed).
    """
    if _yaml is not None:
        try:
            parsed = _yaml.safe_load(text) or {}
        except Exception as exc:  # noqa: BLE001 - surfaced as a diagnostic.
            raise GitHubContextError(
                f"unparsable_session_ratchet_yaml:{type(exc).__name__}"
            ) from exc
        if not isinstance(parsed, dict):
            raise GitHubContextError("session_ratchet_yaml_not_a_mapping")
        return parsed

    data: dict[str, Any] = {}
    nested: dict[str, Any] | None = None
    for raw_line in text.replace("\r\n", "\n").split("\n"):
        line = raw_line.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(" "))
        key, sep, value = line.strip().partition(":")
        if not sep or not key.strip():
            raise GitHubContextError(
                f"unsupported_session_ratchet_yaml_line:{line.strip()!r}"
            )
        key = key.strip()
        value = value.strip()
        if indent == 0:
            nested = None
            if value:
                data[key] = _yaml_scalar(value)
            else:
                nested = {}
                data[key] = nested
        elif nested is not None:
            nested[key] = _yaml_scalar(value)
        else:
            raise GitHubContextError(
                f"unsupported_session_ratchet_yaml_line:{line.strip()!r}"
            )
    return data


def _yaml_scalar(value: str) -> Any:
    raw = value.strip()
    if raw.startswith("[") and raw.endswith("]"):
        inner = raw[1:-1].strip()
        return [_yaml_scalar(part) for part in inner.split(",")] if inner else []
    if raw in ("", "null", "Null", "NULL", "~"):
        return None
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "\"'":
        return raw[1:-1]
    return raw




def _normalize_owner_str_map(raw_map: Any, field_name: str) -> dict[str, list[str]]:
    if raw_map is None:
        return {}
    if not isinstance(raw_map, Mapping):
        raise GitHubContextError(f"{field_name}_not_a_mapping")
    out: dict[str, list[str]] = {}
    for owner, values in raw_map.items():
        if isinstance(values, str):
            values = [values]
        if not isinstance(values, Sequence):
            raise GitHubContextError(f"{field_name}_entry_not_a_list")
        out[str(owner).strip().upper()] = [
            str(v).strip() for v in values if str(v).strip()
        ]
    return out


def _ratchet_context_dict(raw: Mapping[str, Any]) -> dict[str, Any]:
    """Normalize a governed ratchet mapping into SessionIdentityRatchetContext kwargs."""
    allowed_raw = raw.get("allowed_roles_by_owner") or {}
    if not isinstance(allowed_raw, Mapping):
        raise GitHubContextError("allowed_roles_by_owner_not_a_mapping")
    allowed_roles_by_owner: dict[str, list[str]] = {}
    for owner, roles in allowed_raw.items():
        if isinstance(roles, str):
            roles = [roles]
        if not isinstance(roles, Sequence):
            raise GitHubContextError("allowed_roles_by_owner_entry_not_a_list")
        allowed_roles_by_owner[str(owner)] = [str(role) for role in roles]

    def _sessions(key: str) -> list[str]:
        value = raw.get(key)
        if value is None:
            return []
        if isinstance(value, str):
            value = [value]
        if not isinstance(value, Sequence):
            raise GitHubContextError(f"{key}_not_a_list")
        return [str(item).strip() for item in value if str(item).strip()]

    return {
        "worker_session_id": _first(raw.get("worker_session_id")),
        "author_session_id": _first(raw.get("author_session_id")),
        "committer_session_id": _first(raw.get("committer_session_id")),
        "worker_login": _first(raw.get("worker_login")),
        "committer_login": _first(raw.get("committer_login")),
        "retired_session_ids": _sessions("retired_session_ids"),
        "allowed_roles_by_owner": allowed_roles_by_owner,
        "trusted_logins_by_owner": _normalize_owner_str_map(raw.get("trusted_logins_by_owner"), "trusted_logins_by_owner"),
        "trusted_session_ids_by_owner": _normalize_owner_str_map(raw.get("trusted_session_ids_by_owner"), "trusted_session_ids_by_owner"),
    }


def _first(value: Any) -> str | None:
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None




def _is_aid_session_evidence_path(filename: str) -> bool:
    """Accept only work-item evidence paths (`AID-*` or work-items/<AID-*>/...)."""
    parts = filename.split("/")
    if len(parts) < 2 or parts[-1] != "session-evidence.md":
        return False
    if any(part in ("", ".", "..") for part in parts):
        return False
    for index, part in enumerate(parts[:-1]):
        if part.startswith("AID-"):
            return True
        if part == "work-items" and index + 1 < len(parts):
            return parts[index + 1].startswith("AID-")
    return False


