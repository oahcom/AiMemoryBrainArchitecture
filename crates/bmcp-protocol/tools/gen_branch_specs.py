#!/usr/bin/env python3
"""Generate the BMCP 1.2.17 schema tables.

The generated file contains:
- BranchSpec tables derived from the authoritative schema.
- Common-envelope constants and required-field consistency checks.
- The complete authoritative schema as SCHEMA_JSON for semantic drift tests.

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
    REPO,
    "08-bmcp-protocol",
    "schemas",
    "bmcp.coc-jf10-unified-1.2.17.schema.json",
)
OUT = os.path.join(CRATE, "src", "unified_1_2_17_specs.rs")


def rust_str(value):
    """Encode a schema string as a Rust string literal."""
    return json.dumps(value, ensure_ascii=True)


def rust_list(items, indent):
    """Render a Rust slice; rustfmt performs final layout normalization."""
    pad = " " * indent
    if not items:
        return "&[]"

    body = "".join(
        pad + "    " + item + ",\n"
        for item in items
    )
    return "&[\n" + body + pad + "]"


def collect_conditions(node, output, path=""):
    """Collect nested if/then nodes and retain their allOf paths."""
    if "if" in node and "then" in node:
        output.append((path, node))

    for index, child in enumerate(node.get("allOf") or []):
        child_path = (
            "allOf/" + str(index)
            if not path
            else path + "/allOf/" + str(index)
        )
        collect_conditions(child, output, child_path)


def parse_condition(path, node):
    """Convert a schema if/then node into a ConditionSpec description."""
    source = node["if"]
    properties = source["properties"]

    if len(properties) != 1:
        raise SystemExit(
            "unexpected if.properties: " + json.dumps(source, sort_keys=True)
        )

    field, rule = next(iter(properties.items()))

    if "const" in rule:
        trigger = ("Const", rule["const"])
    elif "enum" in rule:
        trigger = ("Enum", list(rule["enum"]))
    elif rule.get("type") == "null":
        trigger = ("IsNull", None)
    elif rule.get("type") == "string":
        trigger = ("IsString", None)
    else:
        raise SystemExit(
            "unsupported trigger: " + json.dumps(rule, sort_keys=True)
        )

    then = node["then"]
    required = then.get("required") or []
    forbidden = (then.get("not") or {}).get("required") or []
    consts = [
        (key, value["const"])
        for key, value in (then.get("properties") or {}).items()
        if "const" in value
    ]

    return {
        "path": path,
        "field": field,
        "trigger": trigger,
        "required": list(required),
        "forbidden": list(forbidden),
        "consts": consts,
    }


def emit_condition_specs(specs):
    """Render a branch's conditional constraints."""
    if not specs:
        return ["        conditions: &[]," ]

    lines = ["        conditions: &["]

    for spec in specs:
        kind, argument = spec["trigger"]

        if argument is None:
            trigger = "Trigger::%s" % kind
        elif kind == "Const":
            trigger = "Trigger::Const(%s)" % rust_str(argument)
        elif kind == "Enum":
            trigger = "Trigger::Enum(%s)" % rust_list(
                [rust_str(value) for value in argument],
                0,
            )
        else:
            raise SystemExit("unsupported parsed trigger: " + kind)

        lines.extend([
            "            ConditionSpec {",
            "                path: %s," % rust_str(spec["path"]),
            "                field: %s," % rust_str(spec["field"]),
            "                trigger: %s," % trigger,
            "                then_required: %s," % rust_list(
                [rust_str(value) for value in spec["required"]],
                16,
            ),
            "                then_forbidden: %s," % rust_list(
                [rust_str(value) for value in spec["forbidden"]],
                16,
            ),
        ])

        if spec["consts"]:
            lines.append("                then_consts: &[")
            for field, value in spec["consts"]:
                lines.append(
                    "                    (%s, %s),"
                    % (rust_str(field), rust_str(value))
                )
            lines.append("                ],")
        else:
            lines.append("                then_consts: &[],")

        lines.append("            },")

    lines.append("        ],")
    return lines


def emit_branch_tables(schema):
    """Generate branch tables and enforce common-envelope consistency."""
    definitions = schema["$defs"]
    branch_blocks = []
    common_envelope_required = None

    for branch_index, branch in enumerate(schema["oneOf"]):
        parts = branch["allOf"]
        reference = parts[0]["$ref"]

        if not reference.startswith("#/$defs/"):
            raise SystemExit(
                "non-local envelope reference: " + reference
            )

        definition_name = reference[len("#/$defs/"):]
        if definition_name not in definitions:
            raise SystemExit(
                "unknown envelope definition: " + definition_name
            )

        envelope = definitions[definition_name]
        current_envelope_required = list(envelope["required"])

        if common_envelope_required is None:
            common_envelope_required = current_envelope_required
        elif current_envelope_required != common_envelope_required:
            raise SystemExit(
                "common envelope required fields differ "
                "at branch index %d" % branch_index
            )

        envelope_properties = envelope["properties"]
        envelope_consts = [
            (field, rule["const"])
            for field, rule in envelope_properties.items()
            if "const" in rule
        ]

        branch_required = []
        declared = list(envelope_properties.keys())
        enums = []

        inline_parts = [
            part
            for part in parts[1:]
            if "required" in part or "properties" in part
        ]

        for part in inline_parts:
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
        parsed_conditions = [
            parse_condition(path, node)
            for path, node in conditions
        ]

        try:
            message_type = parts[1]["properties"]["message_type"]["const"]
        except (IndexError, KeyError, TypeError):
            raise SystemExit(
                "branch %d has no allOf[1].properties.message_type.const"
                % branch_index
            )

        block = [
            "    BranchSpec {",
            "        message_type: %s," % rust_str(message_type),
            "        envelope_required: %s," % rust_list(
                [rust_str(field) for field in current_envelope_required],
                8,
            ),
            "        branch_required: %s," % rust_list(
                [rust_str(field) for field in branch_required],
                8,
            ),
            "        declared: %s," % rust_list(
                [rust_str(field) for field in declared],
                8,
            ),
        ]

        if envelope_consts:
            block.append("        envelope_consts: &[")
            for field, value in envelope_consts:
                block.append(
                    "            (%s, %s),"
                    % (rust_str(field), rust_str(value))
                )
            block.append("        ],")
        else:
            block.append("        envelope_consts: &[],")

        if enums:
            block.append("        enums: &[")
            for field, values in enums:
                block.append(
                    "            (%s, %s),"
                    % (
                        rust_str(field),
                        rust_list(
                            [rust_str(value) for value in values],
                            12,
                        ),
                    )
                )
            block.append("        ],")
        else:
            block.append("        enums: &[],")

        block.extend(emit_condition_specs(parsed_conditions))
        block.append("    },")

        branch_blocks.append("\n".join(block))

    return "\n".join(branch_blocks)


def main():
    rustfmt = shutil.which("rustfmt")
    if rustfmt is None:
        raise SystemExit(
            "rustfmt was not found on PATH; refusing to generate "
            "an unformatted Rust source file"
        )

    with open(SCHEMA, "r", encoding="utf-8") as handle:
        schema = json.load(handle)

    branches = schema.get("oneOf")
    if not isinstance(branches, list) or len(branches) != 11:
        raise SystemExit("expected 11 top-level branches")

    schema_json = json.dumps(
        schema,
        ensure_ascii=True,
        separators=(",", ":"),
    )

    branch_tables = emit_branch_tables(schema)

    header = r'''// @generated by tools/gen_branch_specs.py -- do not edit.
//! Generated BMCP 1.2.17 schema tables.

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Trigger {
    Const(&'static str),
    Enum(&'static [&'static str]),
    IsNull,
    IsString,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ConditionSpec {
    pub path: &'static str,
    pub field: &'static str,
    pub trigger: Trigger,
    pub then_required: &'static [&'static str],
    pub then_forbidden: &'static [&'static str],
    pub then_consts: &'static [(&'static str, &'static str)],
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct BranchSpec {
    pub message_type: &'static str,
    pub envelope_required: &'static [&'static str],
    pub branch_required: &'static [&'static str],
    pub declared: &'static [&'static str],
    pub envelope_consts: &'static [(&'static str, &'static str)],
    pub enums: &'static [(&'static str, &'static [&'static str])],
    pub conditions: &'static [ConditionSpec],
}

/// Complete authoritative schema, including nested definitions,
/// applicators, references, and value constraints.
pub const SCHEMA_JSON: &str = r###"'''

    footer = r'''"###;

'''

    output = (
        header
        + schema_json
        + footer
        + "pub static BRANCHES: &[BranchSpec] = &[\n"
        + branch_tables
        + "\n];\n"
    )

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(output)

    subprocess.run(
        [rustfmt, "--edition", "2021", OUT],
        check=True,
    )

    print(
        "wrote %s (%d bytes, %d branches)"
        % (OUT, os.path.getsize(OUT), len(branches))
    )


if __name__ == "__main__":
    sys.exit(main())


# Formatting strategy: run the repository's installed rustfmt after generation,
# rather than reimplementing rustfmt's version-dependent line-wrapping rules.
