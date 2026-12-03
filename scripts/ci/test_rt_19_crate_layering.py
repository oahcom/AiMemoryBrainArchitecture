"""RT-19: hard gate over the V3-banned direct edges of memory-compiler.

Owner ruling Q2=B ratcheted the two bans down through a registered removal
baseline. RT-19 stage 4 completed the physical removal, so the baseline is now
empty and this file is the hard gate: any banned edge reappearing fails
immediately, and the compiler must not declare the removed optional
dependencies or the `sqlite` feature at all. Nothing here claims RT-19 passed
gate acceptance.
"""

import json
import os
import re
import subprocess
import sys
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "ci"))

import check_crate_layering as layering  # noqa: E402

BASELINE_PATH = ROOT / "scripts" / "ci" / "rt19_pending_removal.json"
BASELINE_REL = "scripts/ci/rt19_pending_removal.json"
PACKAGE = "memory-compiler"
# Direct dependencies the V3 matrix bans regardless of feature activation.
# ``optional = true`` gates feature activation, not the architecture edge.
V3_BANNED_TARGETS = ("rusqlite", "memory-event-store-sqlite")


def load_baseline(text):
    """Return the registered {(from, to)} set from baseline JSON text."""
    data = json.loads(text)
    return {(edge["from"], edge["to"]) for edge in data["edges"]}


def ratchet_errors(actual, baseline, base_baseline):
    """Return the reasons this candidate must fail; empty means admissible."""
    errors = []
    missing = sorted(actual - baseline)
    if missing:
        errors.append(f"unregistered banned edges: {missing}")
    stale = sorted(baseline - actual)
    if stale:
        errors.append(f"registered edges no longer exist: {stale}")
    expanded = sorted(baseline - base_baseline)
    if expanded:
        errors.append(f"baseline expanded over the base branch: {expanded}")
    return errors


def git_show(path, ref):
    result = subprocess.run(
        ["git", "show", f"{ref}:{path}"],
        cwd=ROOT,
        text=True,
        encoding="utf-8",
        errors="replace",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if result.returncode:
        raise AssertionError(f"cannot read {path} at {ref}: {result.stderr}")
    return result.stdout


def compile_tree(feature_flag=None):
    args = ["cargo", "tree", "-p", PACKAGE, "--depth", "1", "--charset", "ascii"]
    if feature_flag:
        args.append(feature_flag)
    result = subprocess.run(
        args,
        cwd=ROOT,
        text=True,
        encoding="utf-8",
        errors="replace",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if result.returncode:
        raise AssertionError(f"cargo tree {feature_flag} failed: {result.stderr}")
    return result.stdout


class Rt19CompilerDependencyParityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = layering.load_json(layering.CONFIG_PATH)
        cls.metadata = layering.run_metadata()
        cls.packages, cls.layer_by_name = layering.package_maps(
            cls.metadata, cls.config
        )
        cls.forbidden = {
            (source, target): rule_id
            for source, target, rule_id in layering.expand_rules(cls.config)
        }
        cls.known = layering.known_violation_map(cls.config)
        cls.manifest = tomllib.loads(
            Path(cls.packages[PACKAGE]["manifest_path"]).read_text(encoding="utf-8")
        )
        cls.baseline = load_baseline(BASELINE_PATH.read_text(encoding="utf-8"))
        cls.all_features_tree = compile_tree("--all-features")

    def active_pairs(self, feature_set, kind):
        return layering.edge_pairs(
            layering.dependency_edges(self.packages, kind=kind, feature_set=feature_set)
        )

    def test_layer_matrix_covers_the_workspace_exactly_once(self):
        self.assertEqual(
            set(self.layer_by_name),
            set(self.packages) - set(self.config.get("out_of_scope", {})),
            "crate_layers.json layers must name every layered workspace member",
        )

    def test_every_exemption_still_reproduces(self):
        for (source, target, rule_id), feature_sets in sorted(self.known.items()):
            self.assertEqual(self.forbidden.get((source, target)), rule_id)
            for feature_set in sorted(feature_sets):
                active = self.active_pairs(feature_set, "normal") | self.active_pairs(
                    feature_set, "build"
                )
                self.assertIn(
                    (source, target),
                    active,
                    f"known_violations lists {source} -> {target} [{rule_id}] but "
                    "the edge is gone: remove the stale exemption",
                )

    def test_no_reverse_edge_outside_the_exemption_list(self):
        unexpected = []
        for feature_set in layering.FEATURE_SETS:
            for kind in ("normal", "build"):
                for source, target in self.active_pairs(feature_set, kind):
                    rule_id = self.forbidden.get((source, target))
                    if rule_id and feature_set not in self.known.get(
                        (source, target, rule_id), set()
                    ):
                        unexpected.append(f"{source} -> {target} [{rule_id}] {feature_set}")
        self.assertEqual(unexpected, [], "unexempted reverse layer edges")

    def test_compiler_declares_no_banned_dependency_or_feature(self):
        """The removal is physical: no optional entry and no `sqlite` feature."""
        self.assertEqual(
            self.manifest.get("features", {}),
            {},
            "the compiler must not carry feature switches after RT-19 stage 4",
        )
        optional = {
            name
            for name, dependency in self.manifest.get("dependencies", {}).items()
            if isinstance(dependency, dict) and dependency.get("optional", False)
        }
        self.assertEqual(
            optional, set(), "the compiler must declare no optional dependency"
        )
        for name in V3_BANNED_TARGETS:
            self.assertNotIn(
                name,
                self.manifest.get("dependencies", {}),
                f"{name} must not appear in the compiler manifest at all",
            )
            self.assertNotRegex(
                self.all_features_tree,
                rf"(?m)(?:^|\s){re.escape(name)} v",
                f"{name} must not resolve into the compiler dependency tree",
            )

    def test_actual_banned_edges_equal_the_registered_baseline(self):
        declared = {
            (PACKAGE, name)
            for name in self.manifest.get("dependencies", {})
            if name in V3_BANNED_TARGETS
        }
        resolved = {
            (PACKAGE, name)
            for name in V3_BANNED_TARGETS
            if re.search(rf"(?m)(?:^|\s){re.escape(name)} v", self.all_features_tree)
        }
        self.assertEqual(
            declared, resolved, "manifest and --all-features tree disagree"
        )
        self.assertEqual(
            ratchet_errors(declared, self.baseline, self.baseline),
            [],
            "the live banned set and the registered removal baseline differ",
        )

    def test_head_baseline_is_subset_of_base_branch_baseline(self):
        base_ref = (
            os.environ.get("RT19_BASE_SHA")
            or os.environ.get("GITHUB_BASE_SHA")
            or "origin/main"
        )
        try:
            base = load_baseline(git_show(BASELINE_REL, base_ref))
        except AssertionError:
            # Bootstrap: this PR introduces the baseline file, so the base
            # commit has no registration yet. The base commit's own manifest
            # is the ground truth for which bans already existed there.
            base_manifest = tomllib.loads(
                git_show("crates/memory-compiler/Cargo.toml", base_ref)
            )
            base = {
                (PACKAGE, name)
                for name in base_manifest.get("dependencies", {})
                if name in V3_BANNED_TARGETS
            }
        self.assertEqual(
            ratchet_errors(self.baseline, self.baseline, base),
            [],
            f"head baseline is not a subset of {base_ref}: expanding the "
            "baseline to hide a new edge is not admissible",
        )

    def test_empty_baseline_turns_a_banned_edge_into_a_hard_failure(self):
        self.assertEqual(ratchet_errors({(PACKAGE, "rusqlite")}, set(), set()),
                         [f"unregistered banned edges: [('{PACKAGE}', 'rusqlite')]"])

    def test_expanding_the_baseline_fails_even_if_actual_matches_it(self):
        grown = {(PACKAGE, "rusqlite"), (PACKAGE, "some-new-ban")}
        errors = ratchet_errors(
            grown, grown, {(PACKAGE, "rusqlite")}
        )
        self.assertEqual(len(errors), 1)
        self.assertIn("baseline expanded", errors[0])


if __name__ == "__main__":
    unittest.main()
