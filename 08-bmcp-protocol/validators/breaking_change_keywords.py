"""Draft 2020-12 JSON Schema breaking-change keyword helpers (fail-closed).

Extracted from canonical_validator.py to keep all validator modules strictly <1000L
while providing recursive / fail-closed breaking-change coverage for:
- propertyNames
- patternProperties
- dependentSchemas
- dependentRequired
- prefixItems (including contraction against restrictive `items`)
- contains (including minContains / maxContains tightening when `contains` is active)
- not
- if / then / else
- unevaluatedProperties
- unevaluatedItems
"""

from __future__ import annotations

from typing import Any, Callable

BreakingChecker = Callable[..., list[str]]
_ABSENT = object()


def _check_subschema_pair(
    old_val: Any,
    new_val: Any,
    path: str,
    keyword: str,
    check_fn: BreakingChecker,
    *,
    default_when_absent: Any = None,
) -> list[str]:
    """Compare an optional subschema (dict or bool) fail-closed.

    Distinguishes keyword absence (`_ABSENT`) from explicit JSON `null` (`None`),
    treating explicit `None` or any non-(dict|bool) value as malformed fail-closed.
    """
    breaks: list[str] = []
    old_absent = old_val is _ABSENT
    new_absent = new_val is _ABSENT
    if old_absent and new_absent:
        return breaks

    if not new_absent and not isinstance(new_val, (dict, bool)):
        breaks.append(f"{path}.{keyword}: malformed {keyword} schema {new_val!r} (fail-closed)")
        return breaks
    if not old_absent and not isinstance(old_val, (dict, bool)):
        if new_val is not True:
            breaks.append(f"{path}.{keyword}: old {keyword} schema malformed {old_val!r} (fail-closed)")
        return breaks

    eff_old = default_when_absent if old_absent else old_val
    eff_new = default_when_absent if new_absent else new_val
    if eff_new is False and eff_old is not False:
        breaks.append(f"{path}.{keyword}: tightened to false")
    elif old_absent and isinstance(new_val, dict):
        breaks.append(f"{path}.{keyword}: added {keyword} schema constraint")
    elif isinstance(old_val, dict) and isinstance(new_val, dict):
        breaks.extend(check_fn(old_val, new_val, path=f"{path}.{keyword}"))
    elif old_val is True and isinstance(new_val, dict):
        breaks.append(f"{path}.{keyword}: narrowed from true to schema constraint")
    elif not old_absent and not new_absent and type(old_val) is not type(new_val):
        if not (old_val is False and new_val is True) and not (isinstance(old_val, dict) and new_val is True):
            breaks.append(f"{path}.{keyword}: schema form changed from {old_val!r} to {new_val!r}")
    return breaks


def _check_schema_map(
    old_map: Any,
    new_map: Any,
    path: str,
    keyword: str,
    check_fn: BreakingChecker,
    *,
    removed_is_breaking: bool = False,
) -> list[str]:
    """Compare mapping-of-subschemas keywords (patternProperties, dependentSchemas)."""
    breaks: list[str] = []
    if old_map is _ABSENT and new_map is _ABSENT:
        return breaks
    if new_map is not _ABSENT and not isinstance(new_map, dict):
        breaks.append(f"{path}.{keyword}: malformed {keyword} mapping {new_map!r} (fail-closed)")
        return breaks
    old_dict = old_map if isinstance(old_map, dict) else {}
    new_dict = new_map if isinstance(new_map, dict) else {}

    for key in sorted(new_dict):
        if key not in old_dict:
            breaks.append(f"{path}.{keyword}[{key!r}]: added {keyword} constraint")
        else:
            breaks.extend(
                _check_subschema_pair(
                    old_dict[key],
                    new_dict[key],
                    path,
                    f"{keyword}[{key!r}]",
                    check_fn,
                )
            )
    if removed_is_breaking:
        for key in sorted(old_dict):
            if key not in new_dict:
                breaks.append(f"{path}.{keyword}[{key!r}]: removed {keyword} entry")
    return breaks


def _check_dependent_required(old_schema: dict[str, Any], new_schema: dict[str, Any], path: str) -> list[str]:
    breaks: list[str] = []
    old_dr = old_schema.get("dependentRequired", _ABSENT)
    new_dr = new_schema.get("dependentRequired", _ABSENT)
    if old_dr is _ABSENT and new_dr is _ABSENT:
        return breaks
    if new_dr is not _ABSENT and not isinstance(new_dr, dict):
        breaks.append(f"{path}.dependentRequired: malformed mapping {new_dr!r} (fail-closed)")
        return breaks
    old_dict = old_dr if isinstance(old_dr, dict) else {}
    new_dict = new_dr if isinstance(new_dr, dict) else {}
    for prop, new_reqs in sorted(new_dict.items()):
        if not isinstance(new_reqs, list):
            breaks.append(f"{path}.dependentRequired[{prop!r}]: malformed list {new_reqs!r} (fail-closed)")
            continue
        if prop not in old_dict:
            if new_reqs:
                breaks.append(
                    f"{path}.dependentRequired[{prop!r}]: added dependentRequired fields: {', '.join(map(str, new_reqs))}"
                )
        else:
            old_reqs = old_dict[prop] if isinstance(old_dict[prop], list) else []
            added = sorted(set(new_reqs) - set(old_reqs))
            if added:
                breaks.append(
                    f"{path}.dependentRequired[{prop!r}]: added required field(s): {', '.join(map(str, added))}"
                )
    return breaks


def _check_prefix_items(
    old_schema: dict[str, Any], new_schema: dict[str, Any], path: str, check_fn: BreakingChecker
) -> list[str]:
    breaks: list[str] = []
    old_pi = old_schema.get("prefixItems", _ABSENT)
    new_pi = new_schema.get("prefixItems", _ABSENT)
    if old_pi is _ABSENT and new_pi is _ABSENT:
        return breaks
    if new_pi is not _ABSENT and not isinstance(new_pi, list):
        breaks.append(f"{path}.prefixItems: malformed list {new_pi!r} (fail-closed)")
        return breaks
    if old_pi is _ABSENT:
        if new_pi:
            breaks.append(f"{path}.prefixItems: added positional tuple constraints ({len(new_pi)} item(s))")
        return breaks
    if not isinstance(old_pi, list):
        breaks.append(f"{path}.prefixItems: old prefixItems malformed {old_pi!r} (fail-closed)")
        return breaks
    if new_pi is _ABSENT:
        if old_pi:
            breaks.append(f"{path}.prefixItems: prefixItems removed")
        return breaks
    if len(new_pi) > len(old_pi):
        breaks.append(f"{path}.prefixItems: added positional constraint(s) ({len(old_pi)} -> {len(new_pi)})")
    for idx in range(min(len(old_pi), len(new_pi))):
        breaks.extend(
            _check_subschema_pair(old_pi[idx], new_pi[idx], path, f"prefixItems[{idx}]", check_fn)
        )
    if len(new_pi) < len(old_pi):
        # In Draft 2020-12, removed prefixItems slots fall under `items` (if present) or
        # `unevaluatedItems` (default True when absent). If either fallback is restrictive
        # (False, a schema dict, or malformed), contraction can reject previously valid instances.
        fallback_kw = (
            "items"
            if "items" in new_schema
            else ("unevaluatedItems" if "unevaluatedItems" in new_schema else None)
        )
        if fallback_kw is not None:
            fallback_schema = new_schema[fallback_kw]
            if fallback_schema is not True:
                for idx in range(len(new_pi), len(old_pi)):
                    breaks.extend(
                        _check_subschema_pair(
                            old_pi[idx],
                            fallback_schema,
                            path,
                            f"prefixItems[{idx}]->{fallback_kw}",
                            check_fn,
                            default_when_absent=True,
                        )
                    )
    return breaks


def _check_contains(
    old_schema: dict[str, Any], new_schema: dict[str, Any], path: str, check_fn: BreakingChecker
) -> list[str]:
    breaks: list[str] = []
    old_c = old_schema.get("contains", _ABSENT)
    new_c = new_schema.get("contains", _ABSENT)
    breaks.extend(_check_subschema_pair(old_c, new_c, path, "contains", check_fn))

    # Draft 2020-12: minContains / maxContains only apply when `contains` is present.
    # Still fail-closed on malformed minContains / maxContains values regardless.
    old_has_contains = old_c is not _ABSENT
    new_has_contains = new_c is not _ABSENT

    old_min = old_schema.get("minContains", _ABSENT)
    new_min = new_schema.get("minContains", _ABSENT)
    new_min_malformed = new_min is not _ABSENT and (
        isinstance(new_min, bool) or not isinstance(new_min, int) or new_min < 0
    )
    if new_min_malformed:
        breaks.append(f"{path}: malformed minContains {new_min!r} (fail-closed)")
    elif new_has_contains:
        eff_old_min = (
            old_min
            if (old_has_contains and isinstance(old_min, int) and not isinstance(old_min, bool))
            else (1 if old_has_contains else 0)
        )
        eff_new_min = new_min if (isinstance(new_min, int) and not isinstance(new_min, bool)) else 1
        if eff_new_min > eff_old_min:
            breaks.append(f"{path}: minContains tightened from {eff_old_min} to {eff_new_min}")

    old_max = old_schema.get("maxContains", _ABSENT)
    new_max = new_schema.get("maxContains", _ABSENT)
    if new_max is not _ABSENT:
        if isinstance(new_max, bool) or not isinstance(new_max, int) or new_max < 0:
            breaks.append(f"{path}: malformed maxContains {new_max!r} (fail-closed)")
        elif new_has_contains:
            if not old_has_contains or old_max is _ABSENT:
                breaks.append(f"{path}: added maxContains constraint {new_max}")
            elif isinstance(old_max, int) and not isinstance(old_max, bool) and new_max < old_max:
                breaks.append(f"{path}: maxContains tightened from {old_max} to {new_max}")
    return breaks


def _check_not_and_conditionals(
    old_schema: dict[str, Any], new_schema: dict[str, Any], path: str, check_fn: BreakingChecker
) -> list[str]:
    breaks: list[str] = []
    # `not` inverts polarity: widening the inner subschema narrows the outer schema -> fail-closed
    if "not" in new_schema:
        if "not" not in old_schema:
            breaks.append(f"{path}.not: added negation constraint")
        elif old_schema["not"] != new_schema["not"]:
            breaks.append(f"{path}.not: negation subschema changed (fail-closed)")

    # `if` / `then` / `else`: changing `if` alters branch applicability -> fail-closed
    has_old_if = "if" in old_schema
    has_new_if = "if" in new_schema
    if not has_old_if and has_new_if:
        breaks.append(f"{path}.if: added conditional schema branch")
    elif has_old_if and has_new_if and old_schema["if"] != new_schema["if"]:
        breaks.append(f"{path}.if: conditional trigger schema changed (fail-closed)")

    for branch_kw in ("then", "else"):
        if branch_kw in old_schema or branch_kw in new_schema:
            breaks.extend(
                _check_subschema_pair(
                    old_schema.get(branch_kw, _ABSENT),
                    new_schema.get(branch_kw, _ABSENT),
                    path,
                    branch_kw,
                    check_fn,
                )
            )
    return breaks


def _check_combinators(
    old_schema: dict[str, Any],
    new_schema: dict[str, Any],
    path: str,
    check_fn: BreakingChecker,
) -> list[str]:
    breaks: list[str] = []
    for comb in ("oneOf", "anyOf"):
        old_branches = old_schema.get(comb, _ABSENT)
        new_branches = new_schema.get(comb, _ABSENT)
        if old_branches is _ABSENT:
            if new_branches is not _ABSENT:
                breaks.append(f"{path}.{comb}: added {comb} combinator constraint")
            continue
        if not isinstance(old_branches, list):
            breaks.append(f"{path}.{comb}: malformed old {comb} combinator (fail-closed)")
            continue
        if not isinstance(new_branches, list):
            breaks.append(f"{path}.{comb}: combinator removed or malformed")
            continue
        if len(new_branches) < len(old_branches):
            breaks.append(
                f"{path}.{comb}: branch count decreased from {len(old_branches)} to {len(new_branches)}"
            )
        elif comb == "oneOf" and len(new_branches) > len(old_branches):
            if any(branch is not False for branch in new_branches[len(old_branches) :]):
                breaks.append(
                    f"{path}.oneOf: added branch(es) ({len(old_branches)} -> {len(new_branches)}) may overlap existing branches (fail-closed)"
                )
        for idx in range(min(len(old_branches), len(new_branches))):
            old_b, new_b = old_branches[idx], new_branches[idx]
            if comb == "oneOf" and (isinstance(old_b, bool) or isinstance(new_b, bool)):
                if old_b != new_b:
                    breaks.append(f"{path}.oneOf[{idx}]: boolean branch changed from {old_b!r} to {new_b!r}")
            elif comb == "oneOf" and len(new_branches) > 1 and old_b != new_b:
                sub_breaks = _check_subschema_pair(old_b, new_b, path, f"{comb}[{idx}]", check_fn)
                if sub_breaks:
                    breaks.extend(sub_breaks)
                else:
                    breaks.append(
                        f"{path}.oneOf[{idx}]: branch changed in multi-branch oneOf and may overlap sibling branches (fail-closed)"
                    )
            else:
                breaks.extend(_check_subschema_pair(old_b, new_b, path, f"{comb}[{idx}]", check_fn))

    old_all = old_schema.get("allOf", _ABSENT)
    new_all = new_schema.get("allOf", _ABSENT)
    if old_all is not _ABSENT or new_all is not _ABSENT:
        if old_all is not _ABSENT and not isinstance(old_all, list):
            breaks.append(f"{path}.allOf: malformed old allOf combinator (fail-closed)")
        elif new_all is not _ABSENT and not isinstance(new_all, list):
            breaks.append(f"{path}.allOf: malformed new allOf combinator (fail-closed)")
        else:
            old_list = old_all if isinstance(old_all, list) else []
            new_list = new_all if isinstance(new_all, list) else []
            if len(new_list) > len(old_list):
                breaks.append(f"{path}.allOf: added constraint branch(es) ({len(old_list)} -> {len(new_list)})")
            for idx in range(min(len(old_list), len(new_list))):
                breaks.extend(
                    _check_subschema_pair(old_list[idx], new_list[idx], path, f"allOf[{idx}]", check_fn)
                )
    return breaks




def _check_format(
    old_schema: dict[str, Any],
    new_schema: dict[str, Any],
    path: str,
) -> list[str]:
    """Fail closed when a JSON Schema format constraint is added, changed, or malformed."""
    if "format" not in new_schema:
        return []
    new_fmt = new_schema["format"]
    if not isinstance(new_fmt, str) or not new_fmt.strip():
        return [f"{path}: format cannot be proven compatible (malformed {new_fmt!r})"]
    if "format" not in old_schema:
        return [f"{path}: added format constraint {new_fmt!r}"]
    old_fmt = old_schema["format"]
    if not isinstance(old_fmt, str) or not old_fmt.strip():
        return [f"{path}: format cannot be proven compatible (old malformed {old_fmt!r})"]
    if new_fmt != old_fmt:
        return [f"{path}: format changed from {old_fmt!r} to {new_fmt!r}"]
    return []


def check_draft2020_12_breaking_keywords(
    old_schema: dict[str, Any],
    new_schema: dict[str, Any],
    path: str,
    check_fn: BreakingChecker,
) -> list[str]:
    """Check Draft 2020-12 constraint keywords recursively and fail-closed."""
    breaks: list[str] = []
    breaks.extend(_check_combinators(old_schema, new_schema, path, check_fn))
    breaks.extend(
        _check_subschema_pair(
            old_schema.get("propertyNames", _ABSENT),
            new_schema.get("propertyNames", _ABSENT),
            path,
            "propertyNames",
            check_fn,
            default_when_absent=True,
        )
    )
    new_additional = new_schema.get("additionalProperties", _ABSENT)
    new_unevaluated = new_schema.get("unevaluatedProperties", _ABSENT)
    pattern_removed_is_breaking = (
        (new_additional is not _ABSENT and new_additional is not True)
        or (new_unevaluated is not _ABSENT and new_unevaluated is not True)
    )
    breaks.extend(
        _check_schema_map(
            old_schema.get("patternProperties", _ABSENT),
            new_schema.get("patternProperties", _ABSENT),
            path,
            "patternProperties",
            check_fn,
            removed_is_breaking=pattern_removed_is_breaking,
        )
    )
    breaks.extend(
        _check_schema_map(
            old_schema.get("dependentSchemas", _ABSENT),
            new_schema.get("dependentSchemas", _ABSENT),
            path,
            "dependentSchemas",
            check_fn,
            removed_is_breaking=False,
        )
    )
    breaks.extend(_check_dependent_required(old_schema, new_schema, path))
    breaks.extend(_check_prefix_items(old_schema, new_schema, path, check_fn))
    breaks.extend(_check_contains(old_schema, new_schema, path, check_fn))
    breaks.extend(_check_not_and_conditionals(old_schema, new_schema, path, check_fn))
    breaks.extend(_check_format(old_schema, new_schema, path))
    breaks.extend(
        _check_subschema_pair(
            old_schema.get("unevaluatedProperties", _ABSENT),
            new_schema.get("unevaluatedProperties", _ABSENT),
            path,
            "unevaluatedProperties",
            check_fn,
            default_when_absent=True,
        )
    )
    breaks.extend(
        _check_subschema_pair(
            old_schema.get("unevaluatedItems", _ABSENT),
            new_schema.get("unevaluatedItems", _ABSENT),
            path,
            "unevaluatedItems",
            check_fn,
            default_when_absent=True,
        )
    )
    return breaks
