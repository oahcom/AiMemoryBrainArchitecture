#!/usr/bin/env python3
"""Generate `src/unified_1_2_17_specs.rs` from the BMCP unified 1.2.17 schema.

The generated file is the single source of truth for branch tables and the
JSON Schema structural-validation IR. The validator engine in
`src/unified_1_2_17.rs` must reference only this generated table.

Regenerate with:

    python -X utf8 crates/bmcp-protocol/tools/gen_branch_specs.py

Do not edit the generated file by hand.
"""
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CRATE = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(CRATE))
SCHEMA = os.path.join(
    REPO, "08-bmcp-protocol", "schemas", "bmcp.coc-jf10-unified-1.2.17.schema.json"
)
OUT = os.path.join(CRATE, "src", "unified_1_2_17_specs.rs")

ALLOWED_KEYWORDS = {
    "$schema", "$id", "title", "description", "$defs", "oneOf", "allOf",
    "if", "then", "not", "properties", "required", "additionalProperties",
    "unevaluatedProperties", "type", "const", "enum", "pattern", "minLength",
    "maxLength", "minimum", "items", "minItems", "uniqueItems", "format",
    "$ref", "x-normative-status",
}


def rust_str(value):
    return '"%s"' % str(value).replace("\\", "\\\\").replace('"', '\\"')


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


def validate_keywords(node, pointer):
    unknown = set(node) - ALLOWED_KEYWORDS
    if unknown:
        raise SystemExit(
            "%s: unsupported schema keywords: %s"
            % (pointer or "/", ", ".join(sorted(unknown)))
        )


def pointer_child(pointer, token):
    return pointer + "/" + str(token).replace("~", "~0").replace("/", "~1")


def definition_name(reference, defs, pointer):
    prefix = "#/$defs/"
    if not reference.startswith(prefix):
        raise SystemExit("%s: non-local $ref %r" % (pointer, reference))
    name = reference[len(prefix):]
    if not name or "/" in name or name not in defs:
        raise SystemExit("%s: unresolved $ref %r" % (pointer, reference))
    return name


def pattern_kind(pattern, pointer):
    mapping = {
        "^[0-9a-f]{64}$": "Sha256LowerHex",
        "^(0|[1-9][0-9]*)$": "NonNegativeDecimal",
    }
    if pattern not in mapping:
        raise SystemExit("%s: unsupported pattern %r" % (pointer, pattern))
    return "PatternKind::" + mapping[pattern]


def format_kind(value, pointer):
    if value != "date-time":
        raise SystemExit("%s: unsupported format %r" % (pointer, value))
    return "FormatKind::DateTime"


def string_options(node, pointer):
    pattern = (
        "Some(%s)" % pattern_kind(node["pattern"], pointer)
        if "pattern" in node else "None"
    )
    fmt = (
        "Some(%s)" % format_kind(node["format"], pointer)
        if "format" in node else "None"
    )
    minimum = (
        "Some(%d)" % node["minLength"]
        if "minLength" in node else "None"
    )
    maximum = (
        "Some(%d)" % node["maxLength"]
        if "maxLength" in node else "None"
    )
    return pattern, fmt, minimum, maximum


def rust_trigger(trigger):
    kind, argument = trigger
    if argument is None:
        return "Trigger::%s" % kind
    if kind == "Const":
        return "Trigger::Const(%s)" % argument
    return "Trigger::Enum(%s)" % rust_list(
        [rust_str(value) for value in argument], 0
    )


def collect_object_ifs(node, pointer, ignored):
    result = []
    if "if" in node and "then" in node:
        parsed = parse_condition(pointer, node)
        result.append(parsed)

    for index, child in enumerate(node.get("allOf") or []):
        child_pointer = pointer_child(pointer_child(pointer, "allOf"), index)
        if "if" in child and "then" in child:
            result.append(parse_condition(child_pointer, child))
        elif set(child).issubset({"description", "x-normative-status"}):
            continue
        else:
            raise SystemExit(
                "%s: allOf entry is not an if/then-only constraint"
                % child_pointer
            )
        ignored.append(child_pointer)
    return result


def emit_if_spec(spec, indent):
    pad = " " * indent
    return (
        pad + "IfSpec {\n"
        + pad + "    field: %s,\n" % rust_str(spec["field"])
        + pad + "    trigger: %s,\n" % rust_trigger(spec["trigger"])
        + pad + "    then_required: %s,\n"
        % rust_list([rust_str(v) for v in spec["required"]], indent + 4)
        + pad + "    then_forbidden: %s,\n"
        % rust_list([rust_str(v) for v in spec["forbidden"]], indent + 4)
        + pad + "},\n"
    )


def emit_node(node, defs, pointer, ignored, depth=0):
    if depth > 6:
        raise SystemExit("%s: inline schema nesting exceeds 6 levels" % pointer)

    validate_keywords(node, pointer)

    if "$ref" in node:
        if len(set(node) - {"$ref", "description", "title", "x-normative-status"}) != 0:
            raise SystemExit("%s: $ref cannot be combined with other constraints" % pointer)
        name = definition_name(node["$ref"], defs, pointer)
        return "NodeKind::Ref(%s)" % rust_str(name)

    if "const" in node:
        if not isinstance(node["const"], str):
            raise SystemExit("%s: non-string const is unsupported" % pointer)
        return "NodeKind::Const(%s)" % rust_str(node["const"])

    if "enum" in node:
        if not all(isinstance(value, str) for value in node["enum"]):
            raise SystemExit("%s: non-string enum value is unsupported" % pointer)
        return "NodeKind::Enum(%s)" % rust_list(
            [rust_str(value) for value in node["enum"]], 0
        )

    if "oneOf" in node:
        allowed = {
            "oneOf", "description", "title", "x-normative-status"
        }
        if set(node) - allowed:
            raise SystemExit("%s: unsupported oneOf combination" % pointer)
        children = [
            "&Node { kind: %s }"
            % emit_node(child, defs, pointer_child(pointer_child(pointer, "oneOf"), i),
                        ignored, depth + 1)
            for i, child in enumerate(node["oneOf"])
        ]
        return "NodeKind::OneOf(%s)" % rust_list(children, 0)

    schema_type = node.get("type")

    if schema_type == "string" or schema_type == ["string", "null"]:
        options = string_options(node, pointer)
        kind = "String" if schema_type == "string" else "NullableString"
        return (
            "NodeKind::%s { pattern: %s, format: %s, "
            "min_length: %s, max_length: %s }"
            % (kind, *options)
        )

    if schema_type == "integer":
        if "minimum" in node:
            minimum = node["minimum"]
            if not isinstance(minimum, int) or isinstance(minimum, bool):
                raise SystemExit("%s: integer minimum is invalid" % pointer)
            value = "Some(%d)" % minimum
        else:
            value = "None"
        return "NodeKind::Integer { minimum: %s }" % value

    if schema_type == "boolean":
        return "NodeKind::Boolean"

    if schema_type == "null":
        return "NodeKind::Null"

    if schema_type == "array":
        item = node.get("items")
        item_expr = (
            "Some(&Node { kind: %s })"
            % emit_node(item, defs, pointer_child(pointer, "items"),
                        ignored, depth + 1)
            if item is not None else "None"
        )
        minimum = (
            "Some(%d)" % node["minItems"]
            if "minItems" in node else "None"
        )
        unique = "true" if node.get("uniqueItems", False) else "false"
        return (
            "NodeKind::Array { items: %s, min_items: %s, unique_items: %s }"
            % (item_expr, minimum, unique)
        )

    if schema_type == "object" or (
        schema_type is None and ("properties" in node or "required" in node)
    ):
        object_ifs = collect_object_ifs(node, pointer, ignored)
        properties = []
        for name, child in (node.get("properties") or {}).items():
            child_pointer = pointer_child(pointer_child(pointer, "properties"), name)
            properties.append(
                "(%s, &Node { kind: %s })"
                % (
                    rust_str(name),
                    emit_node(child, defs, child_pointer, ignored, depth + 1),
                )
            )
        required = [rust_str(value) for value in (node.get("required") or [])]
        closed = (
            node.get("additionalProperties") is False
            or node.get("unevaluatedProperties") is False
        )
        if "additionalProperties" in node and node["additionalProperties"] is not False:
            raise SystemExit("%s: unsupported additionalProperties" % pointer)
        if "unevaluatedProperties" in node and node["unevaluatedProperties"] is not False:
            raise SystemExit("%s: unsupported unevaluatedProperties" % pointer)
        if node.get("allOf"):
            for index, child in enumerate(node["allOf"]):
                child_pointer = pointer_child(pointer_child(pointer, "allOf"), index)
                if not ("if" in child and "then" in child):
                    raise SystemExit("%s: unsupported object allOf entry" % child_pointer)
        ifs = "".join(emit_if_spec(spec, 8) for spec in object_ifs)
        return (
            "NodeKind::Object(&ObjectSpec {\n"
            "        properties: %s,\n"
            "        required: %s,\n"
            "        closed: %s,\n"
            "        ifs: %s,\n"
            "    })"
            % (
                rust_list(properties, 8),
                rust_list(required, 8),
                "true" if closed else "false",
                rust_list(
                    ["&" + entry.rstrip(",\n").replace("\n", "\n        ") + "," 
                     for entry in []], 8
                ) if False else (
                    "&[]"
                    if not object_ifs
                    else "&[\n" + ifs + "    ]"
                ),
            )
        )

    if schema_type is None:
        if set(node).issubset({"description", "title", "x-normative-status"}):
            return "NodeKind::Any"
        raise SystemExit("%s: unsupported schema node without type" % pointer)

    raise SystemExit("%s: unsupported type %r" % (pointer, schema_type))


def node_static(name, node, defs, pointer, ignored):
    kind = emit_node(node, defs, pointer, ignored)
    return "pub static %s: Node = Node { kind: %s };\n\n" % (name, kind)


def main():
    with open(SCHEMA, encoding="utf-8") as handle:
        schema = json.load(handle)

    defs = schema["$defs"]
    ignored = []
    lines = [
        "// @generated by crates/bmcp-protocol/tools/gen_branch_specs.py -- do not edit.\n",
        "//! Generated branch tables and structural validation nodes.\n",
        "//! Source: `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json`.\n",
        "//! Ignored allOf nodes (their if/then constraints are emitted separately):\n",
    ]

    # Discover every conditional-only allOf node for the audit header.
    for name, definition in defs.items():
        collect_object_ifs(definition, "/$defs/%s" % name, ignored)
    for index, branch in enumerate(schema["oneOf"]):
        collect_conditions(branch, [])
        for part_index, part in enumerate(branch.get("allOf") or []):
            if "if" in part and "then" in part:
                ignored.append("/oneOf/%d/allOf/%d" % (index, part_index))

    for pointer in sorted(set(ignored)):
        lines.append("//! - `%s`\n" % pointer)
    lines.append("\n#![allow(clippy::all)]\n\n")

    lines.extend([
        "#[derive(Clone, Copy, Debug, Eq, PartialEq)]\n",
        "pub enum Trigger {\n",
        "    Const(&'static str),\n",
        "    Enum(&'static [&'static str]),\n",
        "    IsNull,\n",
        "    IsString,\n",
        "}\n\n",
        "#[derive(Clone, Copy, Debug, Eq, PartialEq)]\n",
        "pub enum PatternKind { Sha256LowerHex, NonNegativeDecimal }\n\n",
        "#[derive(Clone, Copy, Debug, Eq, PartialEq)]\n",
        "pub enum FormatKind { DateTime }\n\n",
        "#[derive(Clone, Copy, Debug, Eq, PartialEq)]\n",
        "pub enum NodeKind {\n",
        "    Any,\n",
        "    Const(&'static str),\n",
        "    Enum(&'static [&'static str]),\n",
        "    String { pattern: Option<PatternKind>, format: Option<FormatKind>, min_length: Option<usize>, max_length: Option<usize> },\n",
        "    NullableString { pattern: Option<PatternKind>, format: Option<FormatKind>, min_length: Option<usize>, max_length: Option<usize> },\n",
        "    Integer { minimum: Option<i64> },\n",
        "    Boolean,\n",
        "    Null,\n",
        "    Array { items: Option<&'static Node>, min_items: Option<usize>, unique_items: bool },\n",
        "    Object(&'static ObjectSpec),\n",
        "    OneOf(&'static [&'static Node]),\n",
        "    Ref(&'static str),\n",
        "}\n\n",
        "#[derive(Clone, Copy, Debug, Eq, PartialEq)]\n",
        "pub struct Node { pub kind: NodeKind }\n\n",
        "#[derive(Clone, Copy, Debug, Eq, PartialEq)]\n",
        "pub struct IfSpec {\n",
        "    pub field: &'static str,\n",
        "    pub trigger: Trigger,\n",
        "    pub then_required: &'static [&'static str],\n",
        "    pub then_forbidden: &'static [&'static str],\n",
        "}\n\n",
        "#[derive(Clone, Copy, Debug, Eq, PartialEq)]\n",
        "pub struct ObjectSpec {\n",
        "    pub properties: &'static [(&'static str, &'static Node)],\n",
        "    pub required: &'static [&'static str],\n",
        "    pub closed: bool,\n",
        "    pub ifs: &'static [IfSpec],\n",
        "}\n\n",
        "#[derive(Clone, Copy, Debug, Eq, PartialEq)]\n",
        "pub struct ConditionSpec {\n",
        "    pub path: &'static str,\n",
        "    pub field: &'static str,\n",
        "    pub trigger: Trigger,\n",
        "    pub then_required: &'static [&'static str],\n",
        "    pub then_forbidden: &'static [&'static str],\n",
        "    pub then_consts: &'static [(&'static str, &'static str)],\n",
        "}\n\n",
        "#[derive(Clone, Copy, Debug, Eq, PartialEq)]\n",
        "pub struct BranchSpec {\n",
        "    pub message_type: &'static str,\n",
        "    pub envelope_required: &'static [&'static str],\n",
        "    pub branch_required: &'static [&'static str],\n",
        "    pub declared: &'static [&'static str],\n",
        "    pub envelope_consts: &'static [(&'static str, &'static str)],\n",
        "    pub enums: &'static [(&'static str, &'static [&'static str])],\n",
        "    pub conditions: &'static [ConditionSpec],\n",
        "    pub body: &'static Node,\n",
        "}\n\n",
    ])

    for name, definition in defs.items():
        ignored_for_node = []
        lines.append(
            node_static(
                "DEF_" + "".join(c if c.isalnum() else "_" for c in name).upper(),
                definition,
                defs,
                "/$defs/%s" % name,
                ignored_for_node,
            )
        )
        for pointer in ignored_for_node:
            if pointer not in ignored:
                ignored.append(pointer)

    lines.append("pub static DEFS: &[(&str, &Node)] = &[\n")
    for name in defs:
        ident = "DEF_" + "".join(c if c.isalnum() else "_" for c in name).upper()
        lines.append("    (%s, &%s),\n" % (rust_str(name), ident))
    lines.append("];\n\n")

    common_ref = schema["oneOf"][0]["allOf"][0]["$ref"]
    common_name = definition_name(common_ref, defs, "/oneOf/0/allOf/0/$ref")
    common_ident = "DEF_" + "".join(
        c if c.isalnum() else "_" for c in common_name
    ).upper()
    lines.append("pub static ENVELOPE: &Node = &%s;\n\n" % common_ident)

    branch_blocks = []
    body_blocks = []
    seen_envelope = None

    for index, branch in enumerate(schema["oneOf"]):
        reference = branch["allOf"][0]["$ref"]
        envelope_name = definition_name(
            reference, defs, "/oneOf/%d/allOf/0/$ref" % index
        )
        envelope = defs[envelope_name]
        envelope_required = list(envelope["required"])
        envelope_consts = [
            (field, rule["const"])
            for field, rule in envelope["properties"].items()
            if "const" in rule
        ]
        if seen_envelope is None:
            seen_envelope = envelope_required
        elif envelope_required != seen_envelope:
            raise SystemExit("envelope required varies across branches")

        inline = [
            part for part in branch["allOf"][1:]
            if "required" in part or "properties" in part
        ]
        branch_required = []
        declared = list(envelope["properties"].keys())
        enums = []
        merged_properties = {}
        for part in inline:
            for field in part.get("required") or []:
                if field not in branch_required:
                    branch_required.append(field)
            for field, rule in (part.get("properties") or {}).items():
                merged_properties[field] = rule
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
        specs = [parse_condition(path, node) for path, node in conditions]
        message_type = branch["allOf"][1]["properties"]["message_type"]["const"]
        body_ident = "BODY_" + "".join(
            c if c.isalnum() else "_" for c in message_type
        ).upper()

        body_node = {
            "type": "object",
            "properties": merged_properties,
            "required": branch_required,
        }
        body_expr = emit_node(
            body_node, defs, "/oneOf/%d/body" % index, ignored
        )
        body_blocks.append(
            "pub static %s: Node = Node { kind: %s };\n\n"
            % (body_ident, body_expr)
        )

        block = [
            "    BranchSpec {\n",
            "        message_type: %s,\n" % rust_str(message_type),
            "        envelope_required: %s,\n"
            % rust_list([rust_str(f) for f in envelope_required], 8),
            "        branch_required: %s,\n"
            % rust_list([rust_str(f) for f in branch_required], 8),
            "        declared: %s,\n" % rust_list([rust_str(f) for f in declared], 8),
        ]
        if envelope_consts:
            block.append("        envelope_consts: &[\n")
            for field, value in envelope_consts:
                block.append(
                    "            (%s, %s),\n"
                    % (rust_str(field), rust_str(value))
                )
            block.append("        ],\n")
        else:
            block.append("        envelope_consts: &[],\n")

        if enums:
            block.append("        enums: &[\n")
            for field, values in enums:
                block.append(
                    "            (%s, %s),\n"
                    % (rust_str(field), rust_list([rust_str(v) for v in values], 12))
                )
            block.append("        ],\n")
        else:
            block.append("        enums: &[],\n")

        if specs:
            block.append("        conditions: &[\n")
            for spec in specs:
                block.append("            ConditionSpec {\n")
                block.append("                path: %s,\n" % rust_str(spec["path"]))
                block.append("                field: %s,\n" % rust_str(spec["field"]))
                block.append("                trigger: %s,\n" % rust_trigger(spec["trigger"]))
                block.append(
                    "                then_required: %s,\n"
                    % rust_list([rust_str(f) for f in spec["required"]], 16)
                )
                block.append(
                    "                then_forbidden: %s,\n"
                    % rust_list([rust_str(f) for f in spec["forbidden"]], 16)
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
        block.append("        body: &%s,\n" % body_ident)
        block.append("    },\n")
        branch_blocks.append("".join(block))

    lines.extend(body_blocks)
    lines.append("pub static BRANCHES: &[BranchSpec] = &[\n")
    lines.extend(branch_blocks)
    lines.append("];\n")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("".join(lines))

    rustfmt = shutil.which("rustfmt")
    if rustfmt:
        subprocess.run([rustfmt, "--edition", "2021", OUT], check=True)
    else:
        print("warning: rustfmt not found; skipping generated Rust formatting")

    print(
        "wrote %s (%d bytes, %d branches, %d definitions)"
        % (OUT, os.path.getsize(OUT), len(schema["oneOf"]), len(defs))
    )


if __name__ == "__main__":
    sys.exit(main())
