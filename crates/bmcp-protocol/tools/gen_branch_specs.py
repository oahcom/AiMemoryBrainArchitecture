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
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CRATE = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(CRATE))
SCHEMA = os.path.join(
    REPO, "08-bmcp-protocol", "schemas", "bmcp.coc-jf10-unified-1.2.17.schema.json"
)
OUT = os.path.join(CRATE, "src", "unified_1_2_17_specs.rs")
TMP = OUT + ".tmp"


def rust_str(value):
    return '"%s"' % value.replace("\\", "\\\\").replace('"', '\\"')


def rust_list(items, indent):
    pad = " " * indent
    if not items:
        return "&[]"
    body = "".join("%s    %s,\n" % (pad, item) for item in items)
    return "&[\n%s%s]" % (body, pad)


def collect_conditions(node, out, path=""):
    if "if" in node and "then" in node:
        out.append((path, node))
    for index, child in enumerate(node.get("allOf") or []):
        child_path = "%s%d" % ("allOf/" if not path else path + "/allOf/", index)
        collect_conditions(child, out, child_path)


def parse_condition(path, node):
    src = node["if"]
    props = src.get("properties") or {}
    if len(props) != 1:
        raise SystemExit("unexpected if.properties: %s" % json.dumps(src))
    field, rule = next(iter(props.items()))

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
    return {
        "path": path,
        "field": field,
        "trigger": trigger,
        "required": then.get("required") or [],
        "forbidden": ((then.get("not") or {}).get("required")) or [],
        "consts": [
            (key, value["const"])
            for key, value in (then.get("properties") or {}).items()
            if "const" in value
        ],
    }


def resolve_ref(node, defs):
    reference = node.get("$ref")
    if reference is None:
        return node
    if not reference.startswith("#/$defs/"):
        raise SystemExit("unsupported reference: %s" % reference)
    name = reference[len("#/$defs/"):]
    if "/" in name or name not in defs:
        raise SystemExit("unsupported reference target: %s" % reference)
    return defs[name]


def required_keys(node):
    return list(node.get("required") or [])


def pattern_kind(pattern):
    if pattern == "^[0-9a-f]{64}$":
        return "LowerHex64"
    raise SystemExit("unsupported schema pattern: %r" % pattern)


def field_constraints_for(branch, defs):
    constraints = []

    for part in branch.get("allOf", [])[1:]:
        for field, original in (part.get("properties") or {}).items():
            rule = resolve_ref(original, defs)

            if rule.get("pattern") is not None:
                constraints.append(
                    ("StringPattern", field, pattern_kind(rule["pattern"]))
                )

            if rule.get("type") == "object":
                required = required_keys(rule)
                if required:
                    constraints.append(("ObjectRequired", field, required))

                if "$ref" not in original:
                    for key, child_original in (rule.get("properties") or {}).items():
                        child = resolve_ref(child_original, defs)
                        child_required = required_keys(child)
                        if child.get("type") == "object" and child_required:
                            constraints.append(
                                ("NestedObjectRequired", field, key, child_required)
                            )

            if rule.get("type") == "array":
                minimum = rule.get("minItems")
                if minimum is not None:
                    constraints.append(("ArrayMinItems", field, minimum))

                items = rule.get("items") or {}
                variants = items.get("oneOf") or []
                if variants:
                    discriminator = None
                    allowed = []

                    for variant_original in variants:
                        variant = resolve_ref(variant_original, defs)
                        variant_properties = variant.get("properties") or {}
                        current = [
                            (name, value["const"])
                            for name, value in variant_properties.items()
                            if "const" in value
                        ]

                        if len(current) != 1:
                            raise SystemExit(
                                "unsupported array item discriminator: %s"
                                % json.dumps(variant)
                            )

                        name, const = current[0]
                        if discriminator is None:
                            discriminator = name
                        elif discriminator != name:
                            raise SystemExit("array item discriminator varies")

                        allowed.append(const)

                    constraints.append(
                        ("ArrayItemDiscriminator", field, discriminator, allowed)
                    )

    return constraints


def emit_constraints(constraints, lines):
    lines.append("        field_constraints: &[\n")

    for constraint in constraints:
        kind = constraint[0]

        if kind == "ObjectRequired":
            _, field, required = constraint
            lines.append("            FieldConstraint::ObjectRequired {\n")
            lines.append("                field: %s,\n" % rust_str(field))
            lines.append(
                "                required: %s,\n"
                % rust_list([rust_str(item) for item in required], 16)
            )
            lines.append("            },\n")

        elif kind == "NestedObjectRequired":
            _, field, key, required = constraint
            lines.append("            FieldConstraint::NestedObjectRequired {\n")
            lines.append("                field: %s,\n" % rust_str(field))
            lines.append("                key: %s,\n" % rust_str(key))
            lines.append(
                "                required: %s,\n"
                % rust_list([rust_str(item) for item in required], 16)
            )
            lines.append("            },\n")

        elif kind == "ArrayMinItems":
            _, field, minimum = constraint
            lines.append(
                "            FieldConstraint::ArrayMinItems { field: %s, minimum: %d },\n"
                % (rust_str(field), minimum)
            )

        elif kind == "StringPattern":
            _, field, pattern = constraint
            lines.append(
                "            FieldConstraint::StringPattern { field: %s, pattern: StringPattern::%s },\n"
                % (rust_str(field), pattern)
            )

        elif kind == "ArrayItemDiscriminator":
            _, field, discriminator, allowed = constraint
            lines.append("            FieldConstraint::ArrayItemDiscriminator {\n")
            lines.append("                field: %s,\n" % rust_str(field))
            lines.append("                discriminator: %s,\n" % rust_str(discriminator))
            lines.append(
                "                allowed: %s,\n"
                % rust_list([rust_str(item) for item in allowed], 16)
            )
            lines.append("            },\n")

    lines.append("        ],\n")


def write_atomic(content):
    """Format a same-directory temporary file before atomically replacing OUT."""
    try:
        with open(TMP, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)

        subprocess.run(
            ["rustfmt", "--edition", "2021", TMP],
            check=True,
            shell=False,
        )

        os.replace(TMP, OUT)

    except BaseException:
        try:
            os.unlink(TMP)
        except FileNotFoundError:
            pass
        raise

    finally:
        try:
            os.unlink(TMP)
        except FileNotFoundError:
            pass


def main():
    with open(SCHEMA, encoding="utf-8") as handle:
        schema = json.load(handle)

    defs = schema["$defs"]

    lines = [
        "// @generated by crates/bmcp-protocol/tools/gen_branch_specs.py -- do not edit.\n",
        "//! Generated branch tables for the BMCP unified 1.2.17 envelope.\n",
        "//! Source: `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json`.\n",
        "//! Every table entry is derived mechanically from `oneOf`, the `$defs`\n",
        "//! targets of `allOf[0].$ref`, the `allOf[1..]` object schemas, and their\n",
        "//! nested `if`/`then` conditionals. Regenerate instead of editing.\n\n",
        "#![allow(clippy::all)]\n\n",
        "#[derive(Clone, Copy, Debug, Eq, PartialEq)]\n",
        "pub enum Trigger {\n",
        "    Const(&'static str),\n",
        "    Enum(&'static [&'static str]),\n",
        "    IsNull,\n",
        "    IsString,\n",
        "}\n\n",
        "#[derive(Clone, Copy, Debug, Eq, PartialEq)]\n",
        "pub enum StringPattern {\n",
        "    LowerHex64,\n",
        "}\n\n",
        "#[derive(Clone, Copy, Debug, Eq, PartialEq)]\n",
        "pub enum FieldConstraint {\n",
        "    ObjectRequired { field: &'static str, required: &'static [&'static str] },\n",
        "    NestedObjectRequired { field: &'static str, key: &'static str, required: &'static [&'static str] },\n",
        "    ArrayMinItems { field: &'static str, minimum: usize },\n",
        "    StringPattern { field: &'static str, pattern: StringPattern },\n",
        "    ArrayItemDiscriminator { field: &'static str, discriminator: &'static str, allowed: &'static [&'static str] },\n",
        "}\n\n",
        "#[derive(Clone, Copy, Debug, Eq, PartialEq)]\n",
        "pub struct ConditionSpec {\n",
        "    /// Stable path of the `if`/`then` node inside the branch `allOf` tree.\n",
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
        "    pub enums: &'static [(&'static str, &'static [&'static str])],\n",
        "    pub conditions: &'static [ConditionSpec],\n",
        "    pub field_constraints: &'static [FieldConstraint],\n",
        "}\n\n",
    ]

    branch_blocks = []
    seen_envelope = None

    for branch in schema["oneOf"]:
        ref = branch["allOf"][0]["$ref"]
        if not ref.startswith("#/$defs/"):
            raise SystemExit("non-local ref: %s" % ref)

        envelope = defs[ref[len("#/$defs/") :]]
        envelope_required = list(envelope["required"])

        if seen_envelope is None:
            seen_envelope = envelope_required
        elif envelope_required != seen_envelope:
            raise SystemExit("envelope required varies across branches")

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
        condition_specs = [
            parse_condition(path, node) for path, node in conditions
        ]
        field_constraints = field_constraints_for(branch, defs)

        message_type = branch["allOf"][1]["properties"]["message_type"]["const"]

        block = [
            "    BranchSpec {\n",
            "        message_type: %s,\n" % rust_str(message_type),
            "        envelope_required: %s,\n"
            % rust_list([rust_str(field) for field in envelope_required], 8),
            "        branch_required: %s,\n"
            % rust_list([rust_str(field) for field in branch_required], 8),
            "        declared: %s,\n"
            % rust_list([rust_str(field) for field in declared], 8),
        ]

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

        if condition_specs:
            block.append("        conditions: &[\n")

            for spec in condition_specs:
                kind, arg = spec["trigger"]

                if arg is None:
                    trigger = "Trigger::%s" % kind
                elif kind == "Const":
                    trigger = "Trigger::Const(%s)" % arg
                else:
                    trigger = "Trigger::Enum(%s)" % rust_list(
                        [rust_str(v) for v in arg], 0
                    )

                block.extend([
                    "            ConditionSpec {\n",
                    "                path: %s,\n" % rust_str(spec["path"]),
                    "                field: %s,\n" % rust_str(spec["field"]),
                    "                trigger: %s,\n" % trigger,
                    "                then_required: %s,\n"
                    % rust_list([rust_str(v) for v in spec["required"]], 16),
                    "                then_forbidden: %s,\n"
                    % rust_list([rust_str(v) for v in spec["forbidden"]], 16),
                ])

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

        emit_constraints(field_constraints, block)
        block.append("    },\n")
        branch_blocks.append("".join(block))

    lines.append("pub static BRANCHES: &[BranchSpec] = &[\n")
    lines.extend(branch_blocks)
    lines.append("];\n")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    write_atomic("".join(lines))

    print(
        "wrote %s (%d bytes, %d branches)"
        % (OUT, os.path.getsize(OUT), len(schema["oneOf"]))
    )


if __name__ == "__main__":
    sys.exit(main())
