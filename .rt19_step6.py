import pathlib

p = pathlib.Path(r"D:\code\wt-rt19s4\scripts\ci\test_rt_19_crate_layering.py")
s = p.read_text(encoding="utf-8")

old_doc = '''"""RT-19: strict ratchet over the V3-banned direct edges of memory-compiler.

Owner ruling Q2=B: the two live bans are a finite, registered removal baseline.
CI compares the PR head baseline with the base branch baseline and enforces
``head subset-of base``: a new ban, an expanded baseline, or a baseline edit
that hides a new edge fails. Once the baseline is empty this becomes a hard
gate: any banned edge reappears red immediately. Nothing here claims RT-19
passed gate acceptance.
"""'''
new_doc = '''"""RT-19: hard gate over the V3-banned direct edges of memory-compiler.

Owner ruling Q2=B ratcheted the two bans down through a registered removal
baseline. RT-19 stage 4 completed the physical removal, so the baseline is now
empty and this file is the hard gate: any banned edge reappearing fails
immediately, and the compiler must not declare the removed optional
dependencies or the `sqlite` feature at all. Nothing here claims RT-19 passed
gate acceptance.
"""'''
assert old_doc in s
s = s.replace(old_doc, new_doc)

old_test = s[s.index("    def test_all_features_really_activates_feature_gated_dependencies(self):"):s.index("    def test_actual_banned_edges_equal_the_registered_baseline(self):")]
new_test = '''    def test_compiler_declares_no_banned_dependency_or_feature(self):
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
                rf"(?m)(?:^|\\s){re.escape(name)} v",
                f"{name} must not resolve into the compiler dependency tree",
            )

'''
s = s.replace(old_test, new_test)
p.write_text(s, encoding="utf-8", newline="")
print("rt19 test updated")
