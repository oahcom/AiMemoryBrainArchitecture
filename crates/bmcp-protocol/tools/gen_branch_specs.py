#!/usr/bin/env python3
"""Generate `src/unified_1_2_17_specs.rs` from the BMCP unified 1.2.17 schema.

The generated file is the single source of truth for branch tables. The
validator engine in `src/unified_1_2_17.rs` must reference only this table and
must not contain any field-name literal.

Regenerate with:

    python -X utf8 crates/bmcp-protocol/tools/gen_branch_specs.py

Do not edit the generated file by hand.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CRATE = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(CRATE))
SCHEMA = os.path.join(
    REPO, "08-bmcp-protocol", "schemas", "bmcp.coc-jf10-unified-1.2.17.schema.json"
)
OUT = os.path.join(CRATE, "src", "unified_1_2_17_specs.rs")


def rust_str(value):
    return '"%s"' % (
        str(value)
        .replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
        .replace("\r", "\\r")
        .replace("\t", "\\t")
    )


def rust_list(items, indent):
    pad = " " * indent
    if not items:
        return "&[]"
    body = "".join("%s    %s,\n" % (pad, item) for item in items)
    return "&[\n%s%s]" % (body, pad)


def collect_conditions(node, out, path=""):
    if "if" in node and "then" in node:
        out.append((path, node))
    children = node.get("allOf") or []
    for index, child in enumerate(children):
        child_path = "%s%d" % ("allOf/" if not path else path + "/allOf/", index)
        collect_conditions(child, out, child_path)


def parse_condition(path, node):
    src = node["if"]
    props = src["properties"]
    if len(props) != 1:
        raise SystemExit("unexpected if.properties: %s" % json.dumps(src))
    field = next(iter(props))
    rule = props[field]
    if "const" in rule:
        trigger = ("Const", rust_str(rule["const"]))
    elif "enum" in rule:
        trigger = ("Enum", [str(v) for v in rule["enum"]])
    elif rule.get("type") == "null":
        trigger = ("IsNull", None)
    elif rule.get("type") == "string":
        trigger = ("IsString", None)
    else:
        raise SystemExit("unsupported trigger: %s" % json.dumps(rule))

    then = node["then"]
    required = then.get("required") or []
    forbidden = ((then.get("not") or {}).get("required")) or []
    consts = [
        (k, v["const"])
        for k, v in (then.get("properties") or {}).items()
        if "const" in v
    ]
    return {
        "path": path,
        "field": field,
        "trigger": trigger,
        "required": required,
        "forbidden": forbidden,
        "consts": consts,
    }


def resolve_envelope_rule(field, rule, defs):
    """Resolve direct constraints and local property references."""
    resolved = dict(rule)

    ref = resolved.pop("$ref", None)
    if ref is not None:
        prefix = "#/$defs/"
        if not ref.startswith(prefix):
            raise SystemExit("unsupported envelope property ref: %s" % ref)

        definition_name = ref[len(prefix):]
        if definition_name not in defs:
            raise SystemExit("unknown envelope property ref: %s" % ref)

        definition = defs[definition_name]
        for key in ("const", "type", "pattern", "enum"):
            if key in definition:
                resolved.setdefault(key, definition[key])

    const_value = resolved.get("const")
    type_name = resolved.get("type")
    pattern = resolved.get("pattern")
    allowed = resolved.get("enum")

    if const_value is not None and not isinstance(const_value, str):
        raise SystemExit(
            "non-string envelope const for %s: %r" % (field, const_value)
        )

    if type_name is not None and not isinstance(type_name, str):
        raise SystemExit(
            "unsupported envelope type for %s: %r" % (field, type_name)
        )

    if pattern is not None and not isinstance(pattern, str):
        raise SystemExit(
            "unsupported envelope pattern for %s: %r" % (field, pattern)
        )

    if allowed is not None and (
        not isinstance(allowed, list)
        or not all(isinstance(value, str) for value in allowed)
    ):
        raise SystemExit(
            "unsupported envelope enum for %s: %r" % (field, allowed)
        )

    return {
        "field": field,
        "const": const_value,
        "type": type_name,
        "pattern": pattern,
        "allowed": allowed,
    }


def collect_envelope_fields(envelope, defs):
    fields = []
    for field, rule in envelope["properties"].items():
        resolved = resolve_envelope_rule(field, rule, defs)
        if any(
            resolved[key] is not None
            for key in ("const", "type", "pattern", "allowed")
        ):
            fields.append(resolved)
    return fields


def render_envelope_fields(fields):
    lines = ["pub static ENVELOPE_FIELDS: &[FieldRule] = &[\n"]
    for rule in fields:
        lines.append("    FieldRule {\n")
        lines.append("        field: %s,\n" % rust_str(rule["field"]))

        for key in ("const", "type", "pattern"):
            value = rule[key]
            rust_field = {
                "const": "const_value",
                "type": "type_name",
                "pattern": "pattern",
            }[key]

            rendered = "None" if value is None else "Some(%s)" % rust_str(value)
            lines.append("        %s: %s,\n" % (rust_field, rendered))

        allowed = rule["allowed"]
        if allowed is None:
            lines.append("        allowed: None,\n")
        else:
            lines.append(
                "        allowed: Some(%s),\n"
                % rust_list([rust_str(v) for v in allowed], 12)
            )

        lines.append("    },\n")

    lines.append("];\n\n")
    return "".join(lines)


def collect_declared_types(branches):
    """Collect consistent inline property types across all branches."""
    seen = {}

    for branch in branches:
        inline = [
            part
            for part in branch["allOf"][1:]
            if "required" in part or "properties" in part
        ]

        for part in inline:
            for field, rule in (part.get("properties") or {}).items():
                raw_type = rule.get("type")
                if raw_type is None:
                    continue

                if isinstance(raw_type, str):
                    types = {raw_type}
                elif (
                    isinstance(raw_type, list)
                    and raw_type
                    and all(isinstance(item, str) for item in raw_type)
                ):
                    types = set(raw_type)
                else:
                    raise SystemExit(
                        "unsupported declared type for %s: %r"
                        % (field, raw_type)
                    )

                nullable = "null" in types
                non_null_types = types - {"null"}

                if len(non_null_types) > 1:
                    raise SystemExit(
                        "unsupported multi-type declaration for %s: %r"
                        % (field, raw_type)
                    )

                signature = (frozenset(non_null_types), nullable)

                previous = seen.get(field)
                if previous is not None and previous != signature:
                    raise SystemExit(
                        "declared type varies across branches for %s: %r vs %r"
                        % (field, previous, signature)
                    )

                seen[field] = signature

    supported = {"array", "object", "integer", "boolean"}

    return [
        (field, next(iter(types)), nullable)
        for field, (types, nullable) in seen.items()
        if len(types) == 1 and next(iter(types)) in supported
    ]


def render_declared_types(types):
    lines = [
        "pub static DECLARED_TYPES: &[(&'static str, &'static str, bool)] = &[\n"
    ]

    for field, type_name, nullable in types:
        lines.append(
            "    (%s, %s, %s),\n"
            % (
                rust_str(field),
                rust_str(type_name),
                "true" if nullable else "false",
            )
        )

    lines.append("];\n\n")
    return "".join(lines)


def main():
    with open(SCHEMA, encoding="utf-8") as handle:
        schema = json.load(handle)

    defs = schema["$defs"]

    lines = []
    lines.append("// @generated by crates/bmcp-protocol/tools/gen_branch_specs.py -- do not edit.\n")
    lines.append("//! Generated branch tables for the BMCP unified 1.2.17 envelope.\n")
    lines.append("//!\n")
    lines.append("//! Source: `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json`.\n")
    lines.append("//! Every table entry is derived mechanically from `oneOf`, the `$defs`\n")
    lines.append("//! targets of `allOf[0].$ref`, the `allOf[1..]` object schemas, and their\n")
    lines.append("//! nested `if`/`then` conditionals. Regenerate instead of editing.\n\n")
    lines.append("#![allow(clippy::all)]\n\n")

    lines.append("#[derive(Clone, Copy, Debug, Eq, PartialEq)]\n")
    lines.append("pub enum Trigger {\n")
    lines.append("    Const(&'static str),\n")
    lines.append("    Enum(&'static [&'static str]),\n")
    lines.append("    IsNull,\n")
    lines.append("    IsString,\n")
    lines.append("}\n\n")

    lines.append("#[derive(Clone, Copy, Debug, Eq, PartialEq)]\n")
    lines.append("pub struct FieldRule {\n")
    lines.append("    pub field: &'static str,\n")
    lines.append("    pub const_value: Option<&'static str>,\n")
    lines.append("    pub type_name: Option<&'static str>,\n")
    lines.append("    pub pattern: Option<&'static str>,\n")
    lines.append("    pub allowed: Option<&'static [&'static str]>,\n")
    lines.append("}\n\n")

    lines.append("#[derive(Clone, Copy, Debug, Eq, PartialEq)]\n")
    lines.append("pub struct ConditionSpec {\n")
    lines.append("    /// Stable path of the `if`/`then` node inside the branch `allOf` tree.\n")
    lines.append("    pub path: &'static str,\n")
    lines.append("    pub field: &'static str,\n")
    lines.append("    pub trigger: Trigger,\n")
    lines.append("    pub then_required: &'static [&'static str],\n")
    lines.append("    pub then_forbidden: &'static [&'static str],\n")
    lines.append("    pub then_consts: &'static [(&'static str, &'static str)],\n")
    lines.append("}\n\n")

    lines.append("#[derive(Clone, Copy, Debug, Eq, PartialEq)]\n")
    lines.append("pub struct BranchSpec {\n")
    lines.append("    pub message_type: &'static str,\n")
    lines.append("    pub envelope_required: &'static [&'static str],\n")
    lines.append("    pub branch_required: &'static [&'static str],\n")
    lines.append("    pub declared: &'static [&'static str],\n")
    lines.append("    pub enums: &'static [(&'static str, &'static [&'static str])],\n")
    lines.append("    pub conditions: &'static [ConditionSpec],\n")
    lines.append("}\n\n")

    branch_blocks = []
    seen_envelope = None
    seen_envelope_fields = None

    for branch in schema["oneOf"]:
        ref = branch["allOf"][0]["$ref"]
        if not ref.startswith("#/$defs/"):
            raise SystemExit("non-local ref: %s" % ref)

        envelope = defs[ref[len("#/$defs/"):]]

        envelope_required = list(envelope["required"])
        if seen_envelope is None:
            seen_envelope = envelope_required
        elif envelope_required != seen_envelope:
            raise SystemExit("envelope required varies across branches")

        envelope_fields = collect_envelope_fields(envelope, defs)
        if seen_envelope_fields is None:
            seen_envelope_fields = envelope_fields
        elif envelope_fields != seen_envelope_fields:
            raise SystemExit("envelope field rules vary across branches")

        inline = [
            part
            for part in branch["allOf"][1:]
            if "required" in part or "properties" in part
        ]

        branch_required = []
        declared = list(envelope["properties"].keys())
        enums = []

        for part in inline:
            for field in part.get("required") or []:
                if field not in branch_required:
                    branch_required.append(field)

            for field, rule in (part.get("properties") or {}).items():
                if field not in declared:
                    declared.append(field)

                if field == "message_type":
                    continue

                if "enum" in rule:
                    enums.append((field, list(rule["enum"])))
                elif "const" in rule:
                    enums.append((field, [rule["const"]]))

        conditions = []
        collect_conditions(branch, conditions)
        specs = [
            parse_condition(path, node)
            for path, node in conditions
        ]

        message_type = branch["allOf"][1]["properties"]["message_type"]["const"]

        block = []
        block.append("    BranchSpec {\n")
        block.append("        message_type: %s,\n" % rust_str(message_type))
        block.append(
            "        envelope_required: %s,\n"
            % rust_list([rust_str(f) for f in envelope_required], 8)
        )
        block.append(
            "        branch_required: %s,\n"
            % rust_list([rust_str(f) for f in branch_required], 8)
        )
        block.append(
            "        declared: %s,\n"
            % rust_list([rust_str(f) for f in declared], 8)
        )

        if enums:
            block.append("        enums: &[\n")
            for field, values in enums:
                block.append(
                    "            (%s, %s),\n"
                    % (
                        rust_str(field),
                        rust_list([rust_str(v) for v in values], 12),
                    )
                )
            block.append("        ],\n")
        else:
            block.append("        enums: &[],\n")

        if specs:
            block.append("        conditions: &[\n")
            for spec in specs:
                kind, arg = spec["trigger"]

                if arg is None:
                    trigger = "Trigger::%s" % kind
                elif kind == "Const":
                    trigger = "Trigger::Const(%s)" % arg
                else:
                    trigger = "Trigger::Enum(%s)" % rust_list(
                        [rust_str(v) for v in spec["trigger"][1]], 0
                    )

                block.append("            ConditionSpec {\n")
                block.append(
                    "                path: %s,\n" % rust_str(spec["path"])
                )
                block.append(
                    "                field: %s,\n" % rust_str(spec["field"])
                )
                block.append("                trigger: %s,\n" % trigger)
                block.append(
                    "                then_required: %s,\n"
                    % rust_list(
                        [rust_str(f) for f in spec["required"]], 16
                    )
                )
                block.append(
                    "                then_forbidden: %s,\n"
                    % rust_list(
                        [rust_str(f) for f in spec["forbidden"]], 16
                    )
                )

                if spec["consts"]:
                    block.append("                then_consts: &[\n")
                    for field, value in spec["consts"]:
                        block.append(
                            "                    (%s, %s),\n"
                            % (rust_str(field), rust_str(value))
                        )
                    block.append("                ],\n")
                else:
                    block.append("                then_consts: &[],\n")

                block.append("            },\n")

            block.append("        ],\n")
        else:
            block.append("        conditions: &[],\n")

        block.append("    },\n")
        branch_blocks.append("".join(block))

    lines.append(render_envelope_fields(seen_envelope_fields or []))
    lines.append(render_declared_types(collect_declared_types(schema["oneOf"])))
    lines.append("pub static BRANCHES: &[BranchSpec] = &[\n")
    lines.extend(branch_blocks)
    lines.append("];\n")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("".join(lines))

    print(
        "wrote %s (%d bytes, %d branches)"
        % (OUT, os.path.getsize(OUT), len(schema["oneOf"]))
    )


if __name__ == "__main__":
    sys.exit(main())
