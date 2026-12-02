"""RT-20 (graph half): workspace membership, layer ownership, no reverse edges.

The stress half of RT-20 is not covered here and is not claimed.
"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "ci"))

import check_crate_layering as layering  # noqa: E402

EXPECTED_LAYERED_PACKAGES = 14
EXPECTED_LAYERS = ["L0", "L1", "L2", "L3", "L4"]


class Rt20DependencyGraphTests(unittest.TestCase):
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

    def active_edges(self, feature_set):
        return layering.dependency_edges(
            self.packages, kind="normal", feature_set=feature_set
        ) + layering.dependency_edges(
            self.packages, kind="build", feature_set=feature_set
        )

    def test_workspace_membership_is_pinned(self):
        members = layering.workspace_packages(self.metadata)
        self.assertEqual(
            len(members), EXPECTED_LAYERED_PACKAGES + 1, "14 crates plus brain-bench"
        )
        self.assertEqual(len(self.packages), len(members))
        self.assertEqual(
            len(set(self.packages)), len(members), "duplicate workspace member"
        )
        self.assertEqual(
            len(self.layer_by_name), EXPECTED_LAYERED_PACKAGES, "14 layered packages"
        )
        self.assertEqual(
            set(self.config.get("out_of_scope", {})), {"brain-bench"}
        )

    def test_each_member_maps_to_its_physical_crate(self):
        for name, package in sorted(self.packages.items()):
            directory = Path(package["manifest_path"]).parent
            self.assertEqual(
                directory.name,
                name,
                f"workspace member {name} is not at its own crate directory",
            )
            prefix = "benchmarks" if name in self.config.get("out_of_scope", {}) else "crates"
            self.assertEqual(
                directory.parent.name, prefix, f"{name} is outside {prefix}/"
            )

    def test_layer_order_is_contiguous_and_each_layer_owns_members(self):
        self.assertEqual(list(self.config["layers"]), EXPECTED_LAYERS)
        assigned = {}
        for layer, names in self.config["layers"].items():
            self.assertTrue(names, f"{layer} owns no crate")
            for name in names:
                self.assertNotIn(name, assigned, f"{name} is in two layers")
                assigned[name] = layer
        self.assertEqual(assigned, self.layer_by_name)

    def test_no_cross_layer_reverse_edges(self):
        unexpected = []
        for feature_set in layering.FEATURE_SETS:
            for edge in self.active_edges(feature_set):
                source, target = edge["from"], edge["to"]
                rule_id = self.forbidden.get((source, target))
                if rule_id is None:
                    continue
                if feature_set in self.known.get((source, target, rule_id), set()):
                    continue
                unexpected.append(
                    f"{source} -> {target} [{rule_id}] {feature_set}/{edge['kind']}"
                )
        self.assertEqual(unexpected, [], "reverse layer edges are not exempted")

    def test_dependency_graph_is_acyclic(self):
        nodes = set(self.layer_by_name)
        for feature_set in layering.FEATURE_SETS:
            self.assertEqual(
                layering.topological_cycle_nodes(nodes, self.active_edges(feature_set)),
                [],
                f"{feature_set} workspace dependency graph contains a cycle",
            )


if __name__ == "__main__":
    unittest.main()
