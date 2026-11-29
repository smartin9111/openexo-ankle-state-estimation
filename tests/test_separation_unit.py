"""Perception and control must stay separate: they share ONLY src.common.

Static import check (no imports are executed), so it also catches imports hidden
inside functions.
"""
import ast
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
MYOASSIST_ROOTS = ("rl_train", "myoassist_utils", "myosuite", "assist_sim", "mujoco", "dm_control")


def imported_modules(path: Path):
    mods = set()
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            mods.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            mods.add(node.module)
    return mods


def package_files(package):
    return sorted((SRC / package).rglob("*.py"))


class TestSeparation(unittest.TestCase):
    def assert_no_import(self, package, forbidden_prefixes):
        bad = []
        for path in package_files(package):
            for mod in imported_modules(path):
                if any(mod == f or mod.startswith(f + ".") for f in forbidden_prefixes):
                    bad.append(f"{path.relative_to(SRC.parent)} imports {mod}")
        self.assertEqual(bad, [], "\n".join(bad))

    def test_perception_does_not_know_controllers_or_environment(self):
        self.assert_no_import("perception", ("src.controllers", "src.environment", "src.evaluation", "src.training"))

    def test_controllers_do_not_know_perception_or_environment(self):
        self.assert_no_import("controllers", ("src.perception", "src.environment", "src.evaluation", "src.training"))

    def test_only_training_code_may_import_both_sides(self):
        for package in ("common", "environment", "evaluation"):
            self.assert_no_import(package, ("src.training",))
        # training code is allowed to see both sides, but never the simulator directly
        self.assert_no_import("training", MYOASSIST_ROOTS + ("src.environment",))

    def test_only_environment_package_touches_the_simulator(self):
        for package in ("perception", "controllers", "common", "evaluation", "training"):
            self.assert_no_import(package, MYOASSIST_ROOTS)

    def test_ground_truth_never_reaches_perception_or_controllers(self):
        for package in ("perception", "controllers"):
            for path in package_files(package):
                self.assertNotIn("ground_truth_for_logging_only", path.read_text(), str(path))

    def test_common_is_dependency_free(self):
        self.assert_no_import("common", ("src.perception", "src.controllers", "src.environment", "src.evaluation",
                                         "src.training"))


if __name__ == "__main__":
    unittest.main()
