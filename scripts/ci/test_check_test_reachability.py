#!/usr/bin/env python3
"""Self-check for check_test_reachability.py.

Each case builds a throwaway tree, so the cases state what the gate promises
rather than what today's repository happens to contain. The last case runs the
gate against the real repository and asserts it is green, which is the property
the required gate depends on.
"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

GATE = Path(__file__).with_name("check_test_reachability.py")
REPO = GATE.parent.parent.parent
sys.path.insert(0, str(GATE.parent))
from reachability_workflow_parser import (  # noqa: E402
    ENV_MAX_NESTED_DEPTH,
    ENV_MAX_SHELL_DEPTH,
    ENV_MAX_WORKFLOW_CALL_DEPTH,
    ENV_MAX_YAML_BYTES,
    ENV_AUTO_TRIGGERS,
    extract_commands_from_blocks,
    extract_exec_tokens,
    load_config,
    preprocess_shell,
)


def run(root, env_extra=None):
    env = os.environ.copy()
    if env_extra:
        env.update(env_extra)
    result = subprocess.run(
        [sys.executable, str(GATE), str(root)],
        capture_output=True,
        text=True,
        env=env,
    )
    return result.returncode, result.stdout, result.stderr


class ReachabilityTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / ".github" / "workflows").mkdir(parents=True)
        self.baseline()

    def tearDown(self):
        self._tmp.cleanup()

    def workflow(self, body, name="w.yml"):
        (self.root / ".github" / "workflows" / name).write_text(body, encoding="utf-8")

    def auto_workflow(self, steps_body, name="w.yml", trigger="pull_request"):
        """Write a valid automatically triggered GitHub Actions workflow."""
        body = (
            "on:\n"
            "  %s:\n"
            "jobs:\n"
            "  a:\n"
            "    runs-on: ubuntu-latest\n"
            "    steps:\n"
            "%s" % (trigger, steps_body)
        )
        self.workflow(body, name=name)

    def baseline(self, *entries):
        """Write the gate-wiring baseline the checker requires."""
        self.baseline_raw(
            "".join("%s expires_on=2099-01-01\n" % entry for entry in entries)
        )

    def baseline_raw(self, text):
        path = self.root / "scripts" / "ci" / "baselines" / "gate-wiring.txt"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def gate(self, relative="scripts/check_thing.py"):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return relative

    def write_test(self, body, relative="pkg/test_x.py"):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
        return path

    def test_unreachable_test_fails(self):
        self.write_test("")
        self.auto_workflow("      - run: echo hi\n")
        code, out, err = run(self.root)
        self.assertEqual(code, 1)
        self.assertIn("pkg/test_x.py", out)
        self.assertIn("1 of 1", err)

    def test_discover_root_reaches_test(self):
        self.write_test("def test_a():\n    pass\n")
        self.auto_workflow("      - run: python3 -m unittest discover -s pkg\n")
        code, out, err = run(self.root)
        self.assertEqual(code, 0, out + err)
        self.assertIn("0 unreachable", err)

    def test_discover_pattern_excludes_and_includes(self):
        self.write_test("def test_a():\n    pass\n", "pkg/test_keep.py")
        self.write_test("def test_b():\n    pass\n", "pkg/test_skip.py")
        self.auto_workflow(
            "      - run: python3 -m unittest discover -s pkg -p 'test_keep*.py'\n"
        )
        code, out, err = run(self.root)
        self.assertEqual(code, 1)
        self.assertIn("pkg/test_skip.py", out)
        self.assertNotIn("pkg/test_keep.py", out)

    def test_discover_pattern_survives_intervening_flags(self):
        self.write_test("def test_a():\n    pass\n", "pkg/test_keep.py")
        self.write_test("def test_b():\n    pass\n", "pkg/test_skip.py")
        for command in (
            "python3 -m unittest discover -s pkg -v -p 'test_keep.py'",
            "python3 -m unittest discover -s pkg -t . -p 'test_keep.py'",
            "python3 -m unittest discover --start-directory=pkg -v --pattern=test_keep.py",
            "python3 -m unittest discover -spkg -ptest_keep.py",
            "unittest discover -s pkg -v -p test_keep.py",
        ):
            with self.subTest(command=command):
                self.auto_workflow("      - run: %s\n" % command)
                code, out, err = run(self.root)
                self.assertEqual(code, 1, out + err)
                self.assertIn("pkg/test_skip.py", out)
                self.assertNotIn("pkg/test_keep.py", out)

    def test_non_unittest_discover_text_does_not_create_discovery_root(self):
        self.write_test("def test_a():\n    pass\n")
        self.auto_workflow(
            "      - run: |\n"
            '          grep "discover -s pkg" README.md\n'
            '          python3 -c "print(\'discover -s pkg\')"\n'
        )
        code, out, err = run(self.root)
        self.assertEqual(code, 1, out + err)
        self.assertIn("pkg/test_x.py", out)

    def test_quoted_pattern_is_unquoted(self):
        self.write_test("def test_a():\n    pass\n", "pkg/test_a.py")
        self.auto_workflow(
            '      - run: python -m unittest discover -s pkg -p "test_*.py" -v\n'
        )
        code, out, err = run(self.root)
        self.assertEqual(code, 0, out + err)

    def test_explicit_module_path_reaches_test(self):
        self.write_test("class T(unittest.TestCase):\n    pass\n")
        self.auto_workflow("      - run: python3 -m unittest pkg.test_x\n")
        code, out, err = run(self.root)
        self.assertEqual(code, 0, out + err)

    def test_explicit_script_path_reaches_test(self):
        self.write_test("if __name__ == '__main__':\n    pass\n")
        self.auto_workflow("      - run: python3 pkg/test_x.py\n")
        code, out, err = run(self.root)
        self.assertEqual(code, 0, out + err)

    def test_root_relative_to_working_directory_is_resolved_by_suffix(self):
        self.write_test(
            "def test_a():\n    pass\n",
            "a/b/conformance/provider_outcome/test_p.py",
        )
        self.auto_workflow(
            "      - run: python3 -m unittest discover -s provider_outcome\n"
        )
        code, out, err = run(self.root)
        self.assertEqual(code, 0, out + err)

    def test_ambiguous_discovery_root_fails_closed(self):
        for name in ("one", "two"):
            self.write_test("", "%s/same/test_%s.py" % (name, name))
        self.auto_workflow("      - run: python3 -m unittest discover -s same\n")
        code, out, err = run(self.root)
        self.assertEqual(code, 2)
        self.assertIn("ambiguous", err)

    def test_shared_stem_fails_closed_with_both_paths(self):
        for parent in ("scripts", "scripts/ci"):
            self.write_test("", "%s/test_check_fmt.py" % parent)
        self.auto_workflow("      - run: python3 scripts/test_check_fmt.py\n")
        code, out, err = run(self.root)
        self.assertEqual(code, 1, out + err)
        self.assertIn("scripts/test_check_fmt.py", err)
        self.assertIn("scripts/ci/test_check_fmt.py", err)
        self.assertIn("shared", err)

    def test_unique_stems_still_pass(self):
        for parent, name in (("scripts", "test_a.py"), ("scripts/ci", "test_b.py")):
            self.write_test(
                "if __name__ == '__main__':\n    pass\n",
                "%s/%s" % (parent, name),
            )
        self.auto_workflow(
            "      - run: python3 scripts/test_a.py\n"
            "      - run: python3 scripts/ci/test_b.py\n"
        )
        code, out, err = run(self.root)
        self.assertEqual(code, 0, out + err)

    def test_real_repository_has_no_duplicate_stems(self):
        """The precondition bare-stem matching depends on, asserted against the real tree."""
        stems = {}
        for test in REPO.rglob("test_*.py"):
            if ".git" in test.parts:
                continue
            stems.setdefault(test.stem, []).append(
                test.relative_to(REPO).as_posix()
            )
        collisions = {k: v for k, v in stems.items() if len(v) > 1}
        self.assertEqual(collisions, {})

    def test_escaping_discovery_root_fails_closed(self):
        self.write_test("")
        self.auto_workflow("      - run: python3 -m unittest discover -s ../elsewhere\n")
        code, out, err = run(self.root)
        self.assertEqual(code, 2)
        self.assertIn("escapes repository", err)

    def test_out_of_repository_symlinks_fail_closed(self):
        outside = self.root.parent / (self.root.name + "-outside")
        outside.mkdir()
        try:
            external_test = outside / "test_external.py"
            external_test.write_text("def test_external(): pass\n", encoding="utf-8")
            link = self.root / "pkg" / "test_external.py"
            link.parent.mkdir(parents=True)
            link.symlink_to(external_test)
            self.auto_workflow("      - run: echo no-op\n")
            code, out, err = run(self.root)
            self.assertEqual(code, 2, out + err)
            self.assertIn("symlink escapes root", err)
            link.unlink()
            external_dir = outside / "nested"
            external_dir.mkdir()
            (external_dir / "test_nested.py").write_text(
                "def test_nested(): pass\n", encoding="utf-8"
            )
            directory_link = self.root / "pkg" / "external"
            directory_link.symlink_to(external_dir, target_is_directory=True)
            code, out, err = run(self.root)
            self.assertEqual(code, 2, out + err)
            self.assertIn("directory symlink escapes root", err)
        finally:
            import shutil
            shutil.rmtree(outside)

    def test_out_of_repository_workflow_symlink_fails_closed(self):
        outside = self.root.parent / (self.root.name + "-workflow-outside")
        outside.write_text(
            "on: [pull_request]\njobs: {a: {steps: [{run: 'echo ok'}]}}\n",
            encoding="utf-8",
        )
        try:
            link = self.root / ".github" / "workflows" / "linked.yml"
            link.symlink_to(outside)
            code, out, err = run(self.root)
            self.assertEqual(code, 2, out + err)
            self.assertIn("workflow path escapes repository", err)
        finally:
            outside.unlink(missing_ok=True)

    def test_inspection_commands_and_for_items_do_not_count_as_execution(self):
        self.write_test("def test_x(): pass\n")
        gate = self.gate("scripts/check_fake_gate.py")
        runner = self.root / "scripts" / "ci" / "inspect_only.sh"
        runner.parent.mkdir(parents=True, exist_ok=True)
        runner.write_text("python3 pkg/test_x.py\n", encoding="utf-8")
        self.auto_workflow(
            "      - run: |\n"
            "          test -f pkg/test_x.py\n"
            "          cat pkg/test_x.py\n"
            "          chmod +x %s scripts/ci/inspect_only.sh\n"
            "          for f in pkg/test_x.py %s scripts/ci/inspect_only.sh; do echo $f; done\n"
            % (gate, gate)
        )
        code, out, err = run(self.root)
        self.assertEqual(code, 1, out + err)
        self.assertIn("pkg/test_x.py", out)
        self.assertIn(gate, out)

    def test_command_and_builtin_wrappers_do_not_turn_inspection_into_execution(self):
        self.write_test("if __name__ == '__main__': pass\n")
        self.auto_workflow(
            "      - run: |\n"
            "          command echo pkg/test_x.py\n"
            "          command -v python3 pkg/test_x.py\n"
            "          command -V python3 pkg/test_x.py\n"
            "          builtin echo pkg/test_x.py\n"
        )
        code, out, err = run(self.root)
        self.assertEqual(code, 1, out + err)
        self.assertIn("pkg/test_x.py", out)

    def test_command_wrapper_still_executes_real_test_command(self):
        self.write_test("if __name__ == '__main__': pass\n")
        self.auto_workflow(
            "      - run: |\n"
            "          command -- python3 pkg/test_x.py\n"
            "          command -p python3 pkg/test_x.py\n"
            "          builtin -- python3 pkg/test_x.py\n"
        )
        code, out, err = run(self.root)
        self.assertEqual(code, 0, out + err)

    def test_statically_unreachable_shell_branches_do_not_make_tests_reachable(self):
        self.write_test("if __name__ == '__main__': pass\n")
        dead_blocks = (
            "false && python3 pkg/test_x.py\n",
            "true || python3 pkg/test_x.py\n",
            "if false; then python3 pkg/test_x.py; fi\n",
            "if false; then\n  python3 pkg/test_x.py\nfi\n",
            "if false; then echo no; elif false; then python3 pkg/test_x.py; else echo no; fi\n",
            "if true; then echo yes; else python3 pkg/test_x.py; fi\n",
            "if true; then echo yes;\nelse\n  python3 pkg/test_x.py\nfi\n",
        )
        for index, block in enumerate(dead_blocks):
            with self.subTest(block=block):
                self.auto_workflow(
                    "      - run: |\n" + "".join(
                        "          " + line for line in block.splitlines(keepends=True)
                    ), name="dead-%d.yml" % index
                )
                code, out, err = run(self.root)
                self.assertEqual(code, 1, out + err)
                self.assertIn("pkg/test_x.py", out)

    def test_statically_live_else_branch_and_elif_false_are_scanned(self):
        self.write_test("if __name__ == '__main__': pass\n")
        self.auto_workflow(
            "      - run: |\n"
            "          if false; then echo no; elif false; then echo no; else python3 pkg/test_x.py; fi\n"
        )
        code, out, err = run(self.root)
        self.assertEqual(code, 0, out + err)

    def test_elif_unknown_cannot_reopen_else_after_true_branch(self):
        commands = extract_commands_from_blocks([
            "if true; then echo yes; elif [ -f x ]; then echo no; "
            "else python3 pkg/test_x.py; fi"
        ])
        self.assertFalse(
            any(
                tokens[:1] == ["python3"] and "pkg/test_x.py" in tokens
                for _, tokens in commands
            ),
            commands,
        )

    def test_auto_trigger_override_rejects_manual_reusable_and_unknown_events(self):
        for trigger in ("workflow_dispatch", "workflow_call", "not_a_github_event"):
            with self.subTest(trigger=trigger):
                with patch.dict(os.environ, {ENV_AUTO_TRIGGERS: trigger}):
                    with self.assertRaisesRegex(OSError, "non-automatic or unsupported"):
                        load_config()

    def test_auto_trigger_override_accepts_allowlisted_automatic_events(self):
        with patch.dict(os.environ, {ENV_AUTO_TRIGGERS: "push, workflow_run"}):
            self.assertEqual(load_config().auto_triggers, frozenset({"push", "workflow_run"}))

    def test_real_checker_fails_closed_for_manual_trigger_override(self):
        self.write_test("if __name__ == '__main__': pass\n")
        self.auto_workflow("      - run: python3 pkg/test_x.py\n")
        code, out, err = run(self.root, {ENV_AUTO_TRIGGERS: "workflow_dispatch"})
        self.assertEqual(code, 2, out + err)
        self.assertIn("workflow_dispatch", err)

    def test_for_items_count_only_when_loop_body_executes_the_variable(self):
        self.write_test("def test_x(): pass\n")
        self.auto_workflow(
            "      - run: for f in pkg/test_x.py; do python3 \"$f\"; done\n"
        )
        code, out, err = run(self.root)
        self.assertEqual(code, 0, out + err)

    def test_python_interpreter_flags_before_unittest_module_are_supported(self):
        self.write_test("def test_x(): pass\n")
        self.auto_workflow(
            "      - run: |\n"
            "          python3 -u -m unittest discover -s pkg\n"
            "          python3 -X utf8 -m unittest discover -s pkg\n"
        )
        code, out, err = run(self.root)
        self.assertEqual(code, 0, out + err)

    def test_python_interpreter_value_flag_before_script_is_supported(self):
        self.write_test("def test_x(): pass\n")
        self.auto_workflow("      - run: python3 -X utf8 pkg/test_x.py\n")
        code, out, err = run(self.root)
        self.assertEqual(code, 1, out + err)
        self.assertIn("Execution collectability (MISSING_ENTRYPOINT): pkg/test_x.py", err)

    def test_missing_workflows_directory_fails_closed(self):
        empty = self.root / "bare"
        empty.mkdir()
        (empty / "test_x.py").write_text("", encoding="utf-8")
        code, out, err = run(empty)
        self.assertEqual(code, 2)
        self.assertIn("no .github/workflows", err)

    def test_too_many_arguments_is_usage_error(self):
        result = subprocess.run(
            [sys.executable, str(GATE), "a", "b"], capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 2)

    def test_real_repository_is_fully_reachable(self):
        """The property the required gate relies on: nothing is orphaned today."""
        code, out, err = run(REPO)
        self.assertEqual(code, 0, out + err)
        self.assertIn("0 unreachable", err)

    # --- gate-shaped scripts (#925) -------------------------------------

    def test_gate_referenced_only_in_a_comment_is_unwired(self):
        gate = self.gate()
        self.auto_workflow(
            "      # TODO: wire %s one day\n"
            "      - run: |\n"
            "          set -euo pipefail\n"
            "          # python3 %s would go here\n"
            "          echo hi\n" % (gate, gate)
        )
        code, out, err = run(self.root)
        self.assertEqual(code, 1, out + err)
        self.assertIn(gate, out)
        self.assertIn("Gate wiring", err)

    def test_gate_whose_test_is_wired_but_gate_is_not(self):
        gate = self.gate("scripts/check_policy_inheritance.py")
        self.write_test(
            "class T(unittest.TestCase):\n    pass\n",
            "tests/test_policy_inheritance.py",
        )
        self.auto_workflow(
            "      - run: python3 -m unittest tests/test_policy_inheritance.py\n"
        )
        code, out, err = run(self.root)
        self.assertEqual(code, 1, out + err)
        self.assertIn(gate, out)
        self.assertNotIn("tests/test_policy_inheritance.py", out)

    def test_gate_invoked_in_a_run_block_is_wired(self):
        gate = self.gate()
        self.auto_workflow("      - run: python3 %s\n" % gate)
        code, out, err = run(self.root)
        self.assertEqual(code, 0, out + err)
        self.assertIn("0 unreachable", err)
        self.assertIn("1 gate scripts, 0 unwired", err)

    def test_inspection_command_arguments_do_not_reach_tests_or_wire_gates(self):
        self.write_test("if __name__ == '__main__': pass\n")
        gate = self.gate("scripts/ci/check_fake_gate.py")
        self.auto_workflow(
            "      - run: |\n"
            "          cat pkg/test_x.py %s\n"
            "          grep needle pkg/test_x.py %s\n"
            "          head -n 2 pkg/test_x.py\n"
            "          tail -n 2 %s\n"
            "          wc -l pkg/test_x.py\n"
            "          ls pkg/test_x.py %s\n"
            "          stat pkg/test_x.py %s\n"
            "          file pkg/test_x.py\n"
            "          git diff -- pkg/test_x.py %s\n"
            "          git show HEAD:pkg/test_x.py\n"
            "          git log -- pkg/test_x.py\n"
            "          python3 -m pytest --ignore pkg/test_x.py\n"
            "          python3 -m pytest --ignore %s\n"
            "          echo pkg/test_x.py %s\n"
            "          printf '%%s' pkg/test_x.py\n"
            "          diff -u pkg/test_x.py %s\n"
            "          sha256sum pkg/test_x.py %s\n"
            "          cp pkg/test_x.py %s\n"
            "          mv pkg/test_x.py %s\n"
            "          rm -f pkg/test_x.py %s\n"
            "          chmod +x pkg/test_x.py %s\n"
            "          touch pkg/test_x.py %s\n"
            "          sed -n '1p' pkg/test_x.py\n"
            "          awk '{print}' %s\n"
            % ((gate,) * 16)
        )
        code, out, err = run(self.root)
        self.assertEqual(code, 1, out + err)
        self.assertIn("pkg/test_x.py", out)
        self.assertIn(gate, out)
        self.assertIn("1 of 1 test files", err)
        self.assertIn("::error::Gate wiring", err)

    def test_execution_wrappers_still_reach_tests_and_gate_scripts(self):
        self.write_test("if __name__ == '__main__': pass\n")
        gate = self.gate("scripts/check_wrapped_gate.py")
        nested = self.root / "scripts" / "ci" / "run_nested.sh"
        nested.parent.mkdir(parents=True, exist_ok=True)
        nested.write_text(
            "python3 pkg/test_x.py\npython3 %s\n" % gate,
            encoding="utf-8",
        )
        self.auto_workflow(
            "      - run: |\n"
            "          env python3 pkg/test_x.py\n"
            "          exec python3 pkg/test_x.py\n"
            "          timeout 10s python3 pkg/test_x.py\n"
            "          xargs python3 pkg/test_x.py\n"
            "          bash scripts/ci/run_nested.sh\n"
            "          env python3 %s\n" % gate
        )
        code, out, err = run(self.root)
        self.assertEqual(code, 0, out + err)
        self.assertIn("1 test files, 1 reachable, 0 unreachable", err)
        self.assertIn("1 gate scripts, 0 unwired", err)

    def test_gate_in_a_block_scalar_run_is_wired_by_basename(self):
        self.gate("scripts/ci/check_thing.py")
        self.auto_workflow(
            "      - run: |\n"
            "          set -euo pipefail\n"
            "          python3 -c 'import yaml'\n"
            "          cd scripts/ci\n"
            "          python3 check_thing.py\n"
        )
        code, out, err = run(self.root)
        self.assertEqual(code, 0, out + err)

    def test_new_unwired_gate_fails_and_names_the_script(self):
        gate = self.gate()
        self.auto_workflow("      - run: echo hi\n")
        code, out, err = run(self.root)
        self.assertEqual(code, 1, out + err)
        self.assertIn(gate, out)
        self.assertIn("not in scripts/ci/baselines/gate-wiring.txt", err)

    def test_baselined_unwired_gate_is_tolerated(self):
        gate = self.gate()
        self.baseline(gate)
        self.auto_workflow("      - run: echo hi\n")
        code, out, err = run(self.root)
        self.assertEqual(code, 0, out + err)
        self.assertIn("1 gate scripts, 1 unwired, 1 baselined", err)

    def test_baseline_entry_that_became_wired_is_stale(self):
        gate = self.gate()
        self.baseline(gate)
        self.auto_workflow("      - run: python3 %s\n" % gate)
        code, out, err = run(self.root)
        self.assertEqual(code, 1, out + err)
        self.assertIn("stale", err)
        self.assertIn(gate, err)
        self.baseline()
        code, out, err = run(self.root)
        self.assertEqual(code, 0, out + err)
        self.assertIn("1 gate scripts, 0 unwired, 0 baselined", err)

    def test_unreadable_baseline_is_incomplete_not_pass(self):
        (self.root / "scripts" / "ci" / "baselines" / "gate-wiring.txt").unlink()
        self.auto_workflow("      - run: echo hi\n")
        code, out, err = run(self.root)
        self.assertEqual(code, 2, out + err)
        self.assertIn("gate-wiring baseline not found", err)

    def test_gate_under_a_sibling_directory_is_still_found(self):
        gate = self.gate("scripts/governance/status_migration/check_status_gates.py")
        self.auto_workflow("      - run: echo hi\n")
        code, out, err = run(self.root)
        self.assertEqual(code, 1, out + err)
        self.assertIn(gate, out)

    # --- comment-blind Rule B and the .yaml suffix (#1212) ---------------

    def test_test_named_only_in_a_comment_is_unreachable(self):
        self.write_test("")
        self.auto_workflow(
            "      - run: echo hi\n"
            "      # TODO: run pkg/test_x.py once the fixture exists\n"
        )
        code, out, err = run(self.root)
        self.assertEqual(code, 1, out + err)
        self.assertIn("pkg/test_x.py", out)
        self.assertIn("1 of 1", err)

    def test_discover_in_a_comment_is_not_a_discovery_root(self):
        self.write_test("")
        self.auto_workflow(
            "      - run: echo hi\n"
            "      # - run: python3 -m unittest discover -s pkg\n"
        )
        code, out, err = run(self.root)
        self.assertEqual(code, 1, out + err)
        self.assertIn("pkg/test_x.py", out)

    def test_yaml_workflow_suffix_is_read_for_both_branches(self):
        gate = self.gate()
        self.write_test("def test_a():\n    pass\n")
        self.auto_workflow(
            "      - run: python3 -m unittest discover -s pkg\n"
            "      - run: python3 %s\n" % gate,
            name="w.yaml",
        )
        code, out, err = run(self.root)
        self.assertEqual(code, 0, out + err)
        self.assertIn("0 unreachable", err)
        self.assertIn("1 gate scripts, 0 unwired", err)

    # --- Rule C: execution collectability (blocking) ---------------------

    def test_script_call_without_entrypoint_fails(self):
        self.write_test("class T(unittest.TestCase):\n    def test_a(self):\n        pass\n")
        self.auto_workflow("      - run: python3 pkg/test_x.py\n")
        code, out, err = run(self.root)
        self.assertEqual(code, 1, out + err)
        self.assertIn("(MISSING_ENTRYPOINT): pkg/test_x.py", err)

    def test_unittest_call_over_pytest_functions_fails(self):
        self.write_test("def test_a():\n    assert True\n")
        self.auto_workflow("      - run: python3 -m unittest pkg/test_x.py\n")
        code, out, err = run(self.root)
        self.assertEqual(code, 1, out + err)
        self.assertIn("(ZERO_COLLECTION): pkg/test_x.py", err)

    def test_pytest_call_over_no_tests_fails(self):
        self.write_test("VALUE = 1\n")
        self.auto_workflow("      - run: python3 -m pytest pkg/test_x.py\n")
        code, out, err = run(self.root)
        self.assertEqual(code, 1, out + err)
        self.assertIn("(PYTEST_ZERO): pkg/test_x.py", err)

    def test_reachable_test_with_no_tests_fails_without_a_script_call(self):
        self.write_test("VALUE = 1\n")
        self.auto_workflow("      - run: python3 -m unittest discover -s pkg\n")
        code, out, err = run(self.root)
        self.assertEqual(code, 1, out + err)
        self.assertIn("(NO_TESTS): pkg/test_x.py", err)

    def test_single_shot_script_is_not_a_collection_question(self):
        self.write_test(
            "import sys\nassert True\nif __name__ == '__main__':\n    sys.exit(0)\n"
        )
        self.auto_workflow("      - run: python3 pkg/test_x.py\n")
        code, out, err = run(self.root)
        self.assertEqual(code, 0, out + err)
        self.assertNotIn("Execution collectability", err)

    def test_collecting_call_forms_are_not_reported(self):
        for body, command in (
            ('if __name__ == "__main__":\n    unittest.main()\n', "python3 pkg/test_x.py"),
            ("class T(unittest.TestCase):\n    pass\n", "python3 -m unittest pkg/test_x.py"),
            ("def test_a():\n    pass\n", "python3 -m pytest pkg/test_x.py"),
        ):
            self.write_test(body)
            self.auto_workflow("      - run: %s\n" % command)
            code, out, err = run(self.root)
            self.assertEqual(code, 0, out + err)
            self.assertNotIn("Execution collectability", err)
        (self.root / "pkg" / "test_x.py").unlink()
        self.gate("scripts/run_job.py")
        self.auto_workflow("      - run: python3 scripts/run_job.py\n")
        code, out, err = run(self.root)
        self.assertEqual(code, 0, out + err)
        self.assertNotIn("Execution collectability", err)

    def test_rule_c_finding_is_red_even_when_everything_else_is_green(self):
        self.write_test("def test_a():\n    pass\n")
        self.auto_workflow("      - run: python3 pkg/test_x.py\n")
        code, out, err = run(self.root)
        self.assertEqual(code, 1, out + err)
        self.assertIn("MISSING_ENTRYPOINT", err)

    # --- Reference integrity (REFERENCE_DANGLING) ------------------------

    def test_reference_to_deleted_script_fails(self):
        self.auto_workflow("      - run: python3 scripts/ci/gone.py\n")
        code, out, err = run(self.root)
        self.assertEqual(code, 1, out + err)
        self.assertIn("REFERENCE_DANGLING", err)
        self.assertIn("scripts/ci/gone.py", err)
        self.assertIn("w.yml:7", err)

    def test_renamed_script_leaves_a_dangling_reference(self):
        self.gate("scripts/ci/check_thing.py")
        self.auto_workflow("      - run: python3 scripts/ci/check_thing.py\n")
        code, out, err = run(self.root)
        self.assertEqual(code, 0, out + err)
        (self.root / "scripts" / "ci" / "check_thing.py").rename(
            self.root / "scripts" / "ci" / "thing_tool.py"
        )
        code, out, err = run(self.root)
        self.assertEqual(code, 1, out + err)
        self.assertIn("REFERENCE_DANGLING", err)
        self.assertIn("scripts/ci/check_thing.py", err)

    def test_reference_in_a_block_run_is_checked(self):
        self.auto_workflow(
            "      - run: |\n"
            "          python3 scripts/ci/one.py\n"
            "          bash scripts/ci/two.sh\n"
        )
        code, out, err = run(self.root)
        self.assertEqual(code, 1, out + err)
        self.assertIn("scripts/ci/one.py", err)
        self.assertIn("scripts/ci/two.sh", err)

    def test_local_action_must_exist(self):
        self.auto_workflow("      - uses: ./missing-action\n")
        code, out, err = run(self.root)
        self.assertEqual(code, 1, out + err)
        self.assertIn("REFERENCE_DANGLING", err)
        self.assertIn("missing-action", err)

    def test_glob_tokens_are_not_references(self):
        self.auto_workflow("      - run: cp -r .github/* /tmp/x\n")
        code, out, err = run(self.root)
        self.assertEqual(code, 0, out + err)

    # --- gate-wiring baseline expiry -------------------------------------

    def test_baseline_entry_without_expiry_fails_closed(self):
        self.gate()
        self.baseline_raw("scripts/check_thing.py\n")
        self.auto_workflow("      - run: echo hi\n")
        code, out, err = run(self.root)
        self.assertEqual(code, 2, out + err)
        self.assertIn("expires_on", err)

    def test_expired_baseline_entry_fails(self):
        gate = self.gate()
        self.baseline_raw("%s expires_on=2000-01-01\n" % gate)
        self.auto_workflow("      - run: echo hi\n")
        code, out, err = run(self.root)
        self.assertEqual(code, 1, out + err)
        self.assertIn("expired", err)
        self.assertIn(gate, err)

    def test_future_baseline_entry_is_tolerated(self):
        gate = self.gate()
        self.baseline_raw("%s expires_on=2099-01-01\n" % gate)
        self.auto_workflow("      - run: echo hi\n")
        code, out, err = run(self.root)
        self.assertEqual(code, 0, out + err)
        self.assertIn("1 gate scripts, 1 unwired, 1 baselined, 0 expired", err)

    def test_root_trusted_base_checkout_is_excluded_from_walk(self):
        for rel in ("tests/test_sample.py", "_trusted_base/tests/test_sample.py"):
            self.write_test("def test_a():\n    pass\n", rel)
        self.auto_workflow("      - run: python3 -m unittest discover -s tests\n")
        code, out, err = run(self.root)
        self.assertEqual(code, 0, out + err)
        self.assertIn("1 test files, 1 reachable, 0 unreachable", err)

    # --- Issue #4407 regressions: YAML parsing, triggers, exact tokens ---

    def test_proper_substring_pair_does_not_produce_false_green(self):
        """Running pkg/test_ab.py must NOT make pkg/test_a.py count as reachable."""
        self.write_test("if __name__ == '__main__':\n    pass\n", "pkg/test_a.py")
        self.write_test("if __name__ == '__main__':\n    pass\n", "pkg/test_ab.py")
        self.auto_workflow("      - run: python3 pkg/test_ab.py\n")
        code, out, err = run(self.root)
        self.assertEqual(code, 1, out + err)
        self.assertIn("pkg/test_a.py", out)
        self.assertNotIn("pkg/test_ab.py", out)
        self.assertIn("1 of 2", err)

    def test_workflow_dispatch_only_does_not_make_test_reachable(self):
        """A workflow_dispatch-only workflow cannot make a test reachable."""
        self.write_test("if __name__ == '__main__':\n    pass\n")
        self.workflow(
            "on:\n"
            "  workflow_dispatch:\n"
            "jobs:\n"
            "  manual:\n"
            "    runs-on: ubuntu-latest\n"
            "    steps:\n"
            "      - run: python3 pkg/test_x.py\n",
            name="manual.yml",
        )
        code, out, err = run(self.root)
        self.assertEqual(code, 1, out + err)
        self.assertIn("pkg/test_x.py", out)
        self.assertIn("Manual-only reference", err)
        self.assertIn(".github/workflows/manual.yml", err)

    def test_workflow_dispatch_only_does_not_wire_gate(self):
        gate = self.gate()
        self.workflow(
            "on:\n"
            "  workflow_dispatch:\n"
            "jobs:\n"
            "  manual:\n"
            "    runs-on: ubuntu-latest\n"
            "    steps:\n"
            "      - run: python3 %s\n" % gate,
            name="manual.yml",
        )
        code, out, err = run(self.root)
        self.assertEqual(code, 1, out + err)
        self.assertIn(gate, out)
        self.assertIn("Manual-only gate reference", err)
        self.assertIn(".github/workflows/manual.yml", err)

    def test_workflow_call_reaches_only_when_invoked_by_auto_workflow(self):
        self.write_test("if __name__ == '__main__':\n    pass\n")
        self.workflow(
            "on:\n"
            "  workflow_call:\n"
            "jobs:\n"
            "  reusable:\n"
            "    runs-on: ubuntu-latest\n"
            "    steps:\n"
            "      - run: python3 pkg/test_x.py\n",
            name="reusable.yml",
        )
        # Uncalled workflow_call is NOT automatic.
        code, out, err = run(self.root)
        self.assertEqual(code, 1, out + err)
        self.assertIn("pkg/test_x.py", out)

        # Calling it from an automatic workflow promotes it.
        self.workflow(
            "on:\n"
            "  pull_request:\n"
            "jobs:\n"
            "  call_reusable:\n"
            "    uses: ./.github/workflows/reusable.yml\n",
            name="caller.yml",
        )
        code, out, err = run(self.root)
        self.assertEqual(code, 0, out + err)
        self.assertIn("2 automatic, 0 manual-only", err)

    def test_step_name_and_echo_do_not_make_test_or_discover_reachable(self):
        self.write_test("def test_a():\n    pass\n")
        self.auto_workflow(
            "      - name: Run pkg/test_x.py and python3 -m unittest discover -s pkg\n"
            "        run: |\n"
            "          echo pkg/test_x.py\n"
            '          printf "python3 -m unittest discover -s pkg\\n"\n'
        )
        code, out, err = run(self.root)
        self.assertEqual(code, 1, out + err)
        self.assertIn("pkg/test_x.py", out)

    def test_if_false_dead_step_and_dead_job_do_not_make_test_reachable(self):
        self.write_test("if __name__ == '__main__':\n    pass\n", "pkg/test_step_bool.py")
        self.write_test("if __name__ == '__main__':\n    pass\n", "pkg/test_step_str.py")
        self.write_test("if __name__ == '__main__':\n    pass\n", "pkg/test_step_expr.py")
        self.write_test("if __name__ == '__main__':\n    pass\n", "pkg/test_dead_job.py")
        self.workflow(
            "on: [push]\n"
            "jobs:\n"
            "  live:\n"
            "    runs-on: ubuntu-latest\n"
            "    steps:\n"
            "      - if: false\n"
            "        run: python3 pkg/test_step_bool.py\n"
            "      - if: 'false'\n"
            "        run: python3 pkg/test_step_str.py\n"
            "      - if: ${{ false }}\n"
            "        run: python3 pkg/test_step_expr.py\n"
            "  dead:\n"
            "    if: false\n"
            "    runs-on: ubuntu-latest\n"
            "    steps:\n"
            "      - run: python3 pkg/test_dead_job.py\n"
        )
        code, out, err = run(self.root)
        self.assertEqual(code, 1, out + err)
        for name in (
            "pkg/test_step_bool.py",
            "pkg/test_step_str.py",
            "pkg/test_step_expr.py",
            "pkg/test_dead_job.py",
        ):
            self.assertIn(name, out)
        self.assertIn("4 of 4", err)

    def test_multiline_quoted_run_and_yaml_anchors_and_pyyaml_on_true_key(self):
        self.write_test("if __name__ == '__main__':\n    pass\n", "pkg/test_quoted.py")
        self.write_test("if __name__ == '__main__':\n    pass\n", "pkg/test_anchor.py")
        self.workflow(
            "on:\n"
            "  schedule:\n"
            "    - cron: '0 0 * * *'\n"
            "x-anchor-step: &anchor_step\n"
            "  run: python3 pkg/test_anchor.py\n"
            "jobs:\n"
            "  test:\n"
            "    runs-on: ubuntu-latest\n"
            "    steps:\n"
            '      - run: "python3\n'
            '          pkg/test_quoted.py"\n'
            "      - *anchor_step\n"
        )
        code, out, err = run(self.root)
        self.assertEqual(code, 0, out + err)
        self.assertIn("2 test files, 2 reachable, 0 unreachable", err)

    def test_escaped_quotes_in_shell_comment_stripping(self):
        self.write_test("if __name__ == '__main__':\n    pass\n", "pkg/test_live.py")
        self.write_test("if __name__ == '__main__':\n    pass\n", "pkg/test_commented.py")
        self.auto_workflow(
            "      - run: |\n"
            '          python3 -c "print(\\"# not a comment\\")" && python3 pkg/test_live.py # real comment\n'
            '          echo "escaped \\" # still string" # python3 pkg/test_commented.py\n'
        )
        code, out, err = run(self.root)
        self.assertEqual(code, 1, out + err)
        self.assertNotIn("pkg/test_live.py", out)
        self.assertIn("pkg/test_commented.py", out)

    def test_invoked_shell_script_reaches_test_and_respects_max_depth(self):
        self.write_test("if __name__ == '__main__':\n    pass\n")
        runner = self.root / "scripts" / "ci" / "run_suite.sh"
        runner.parent.mkdir(parents=True, exist_ok=True)
        runner.write_text("#!/usr/bin/env bash\npython3 pkg/test_x.py\n", encoding="utf-8")
        self.auto_workflow("      - run: bash scripts/ci/run_suite.sh\n")

        code, out, err = run(self.root)
        self.assertEqual(code, 0, out + err)

        code0, out0, err0 = run(
            self.root, env_extra={"AIMBA_REACHABILITY_MAX_SHELL_DEPTH": "0"}
        )
        self.assertEqual(code0, 1, out0 + err0)
        self.assertIn("pkg/test_x.py", out0)

    def test_invalid_yaml_and_invalid_env_fail_closed(self):
        self.workflow("on: [pull_request\njobs: {\n")
        code, out, err = run(self.root)
        self.assertEqual(code, 2, out + err)
        self.assertIn("invalid YAML", err)

        self.auto_workflow("      - run: echo ok\n")
        code2, out2, err2 = run(
            self.root, env_extra={"AIMBA_REACHABILITY_MAX_SHELL_DEPTH": "-1"}
        )
        self.assertEqual(code2, 2, out2 + err2)
        self.assertIn("AIMBA_REACHABILITY_MAX_SHELL_DEPTH", err2)

    def test_nested_depth_is_configurable_and_integer_limits_are_bounded(self):
        with patch.dict(os.environ, {ENV_MAX_NESTED_DEPTH: "7"}):
            self.assertEqual(load_config().max_nested_depth, 7)
        for name, value in (
            (ENV_MAX_SHELL_DEPTH, "33"),
            (ENV_MAX_WORKFLOW_CALL_DEPTH, "33"),
            (ENV_MAX_NESTED_DEPTH, "33"),
            (ENV_MAX_YAML_BYTES, str(16 * 1024 * 1024 + 1)),
            (ENV_MAX_YAML_BYTES, "0"),
        ):
            with self.subTest(name=name, value=value):
                with patch.dict(os.environ, {name: value}):
                    with self.assertRaisesRegex(OSError, name):
                        load_config()

    def test_odd_trailing_backslash_continues_shell_line(self):
        source = "echo one" + "\\" * 3 + "\n  two"
        self.assertEqual(
            preprocess_shell(source), ["echo one" + "\\" * 2 + "   two"]
        )

    def test_ignore_option_target_is_not_an_executable_reference(self):
        commands = extract_commands_from_blocks(
            ["python3 scripts/ci/check_tool.py --ignore scripts/ci/test_ignored.py"]
        )
        tokens = extract_exec_tokens(commands)
        self.assertIn("scripts/ci/check_tool.py", tokens)
        self.assertNotIn("scripts/ci/test_ignored.py", tokens)


if __name__ == "__main__":
    unittest.main(verbosity=2)
