"""Plain-python invariant checks for the GameRig feature set.

Run with:  python3 -m unittest discover -s tests -v

These checks deliberately avoid importing bpy/Rigify so they run anywhere.
They pin two contracts that broke silently in the past:
  * create_sample() outputs must use current (non-outdated) game.* types
    whose rig module actually exists under rigs/game/.
  * utils.ui.is_gamerig_metarig() must return a bool for every input,
    including None and non-armature objects.
"""

import ast
import importlib.util
import re
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
GAME_TYPE_RE = re.compile(r"'(game\.[a-z0-9_.]+)'")


def outdated_types():
    path = ROOT / "operators" / "upgrade_metarig_types.py"
    tree = ast.parse(path.read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "outdated_types" for t in node.targets
        ):
            return ast.literal_eval(node.value)
    raise AssertionError("outdated_types dict not found")


def sample_game_types():
    found = {}
    for path in sorted((ROOT / "rigs").rglob("*.py")):
        for line in path.read_text().splitlines():
            if "rigify_type" in line and "=" in line:
                for match in GAME_TYPE_RE.findall(line):
                    found.setdefault(match, []).append(str(path.relative_to(ROOT)))
    return found


def rig_module_exists(game_type):
    parts = game_type.split(".")[1:]  # strip leading 'game'
    candidate = ROOT / "rigs" / "game" / Path(*parts)
    return candidate.with_suffix(".py").is_file()


class SampleRigTypeTests(unittest.TestCase):
    def test_samples_do_not_use_outdated_types(self):
        outdated = outdated_types()
        offenders = {
            t: files
            for t, files in sample_game_types().items()
            if t in outdated
        }
        self.assertEqual(
            offenders, {},
            "create_sample() must emit current types, not outdated ones: "
            f"{offenders} (upgrade targets: "
            f"{ {t: outdated[t] for t in offenders} })",
        )

    def test_every_sample_type_has_a_rig_module(self):
        missing = [t for t in sample_game_types() if not rig_module_exists(t)]
        self.assertEqual(missing, [], f"no rigs/game/ module for types: {missing}")

    def test_every_upgrade_target_has_a_rig_module(self):
        missing = [t for t in outdated_types().values() if not rig_module_exists(t)]
        self.assertEqual(missing, [], f"outdated_types targets without module: {missing}")


def load_ui_helper():
    path = ROOT / "utils" / "ui.py"
    spec = importlib.util.spec_from_file_location("gamerig_utils_ui", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.is_gamerig_metarig


def fake_rig(type_="ARMATURE", types=(), with_rig_id=False):
    data = {"rig_id": "x"} if with_rig_id else {}
    return SimpleNamespace(
        type=type_,
        data=data,
        pose=SimpleNamespace(bones=[SimpleNamespace(rigify_type=t) for t in types]),
    )


class IsGameRigMetarigTests(unittest.TestCase):
    def setUp(self):
        self.is_gamerig_metarig = load_ui_helper()

    def test_none_is_false(self):
        self.assertIs(self.is_gamerig_metarig(None), False)

    def test_non_armature_is_false(self):
        self.assertIs(self.is_gamerig_metarig(fake_rig(type_="MESH")), False)

    def test_armature_without_game_bones_is_false(self):
        self.assertIs(self.is_gamerig_metarig(fake_rig(types=["limbs.arm"])), False)

    def test_armature_with_game_bone_is_true(self):
        rig = fake_rig(types=["limbs.arm", "game.limbs.arm"])
        self.assertIs(self.is_gamerig_metarig(rig), True)

    def test_generated_rig_is_false(self):
        rig = fake_rig(types=["game.limbs.arm"], with_rig_id=True)
        self.assertIs(self.is_gamerig_metarig(rig), False)


class FeatureSetZipTests(unittest.TestCase):
    def test_build_script_produces_installable_zip(self):
        script = ROOT / "scripts" / "build_feature_set_zip.py"
        self.assertTrue(script.is_file(), "scripts/build_feature_set_zip.py missing")
        spec = importlib.util.spec_from_file_location("build_zip", script)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "gamerig.zip"
            module.build_zip(out)
            with zipfile.ZipFile(out) as zf:
                names = zf.namelist()

        # Mirror Rigify's verify_feature_set_archive(): one base directory,
        # <base>/__init__.py, and a rigs/**/__init__.py below it.
        top_levels = {n.split("/")[0] for n in names if n.strip("/")}
        self.assertEqual(top_levels, {"gamerig"})
        self.assertIn("gamerig/__init__.py", names)
        self.assertTrue(
            any(n.startswith("gamerig/rigs/") and n.endswith("/__init__.py") for n in names),
            "zip has no rigs/**/__init__.py",
        )
        self.assertFalse(any("__pycache__" in n for n in names))
        self.assertFalse(any(n.startswith("gamerig/.git/") for n in names))


if __name__ == "__main__":
    unittest.main()
