"""Headless Blender smoke test: generate a game arm rig end-to-end.

Run from the repo root (adjust the scripts dir to the zip/symlink install
you want to test):

    rm -rf /tmp/gr_smoke && mkdir -p /tmp/gr_smoke/rigify
    ln -s "$PWD" /tmp/gr_smoke/rigify/gamerig
    BLENDER_USER_SCRIPTS=/tmp/gr_smoke blender --background --factory-startup \
        --python tests/blender_smoke.py

    # or, against the built zip:
    mkdir -p /tmp/gr_smoke/rigify && unzip -q dist/gamerig.zip -d /tmp/gr_smoke/rigify

Asserts the GameRig contract: 'game.*' rigs are registered, generation
produces a rig whose DEF bones form a single-root hierarchy with no
bendy-bone segmentation.
"""

import sys
import traceback

import bpy


def main():
    bpy.ops.preferences.addon_enable(module="rigify")
    prefs = bpy.context.preferences.addons["rigify"].preferences
    prefs.refresh_installed_feature_sets()

    gamerig_entry = None
    for entry in prefs.rigify_feature_sets:
        if entry.module_name == "gamerig":
            gamerig_entry = entry
    assert gamerig_entry is not None, "GameRig feature set not discovered"
    assert not gamerig_entry.has_exceptions, "GameRig feature set failed to register"
    if not gamerig_entry.enabled:
        gamerig_entry.enabled = True
    if hasattr(prefs, "update_external_rigs"):
        prefs.update_external_rigs()

    from rigify.rig_lists import rigs

    assert "game.limbs.arm" in rigs, "'game.limbs.arm' not registered with Rigify"

    bpy.ops.object.armature_add(location=(0, 0, 0))
    metarig = bpy.context.active_object
    metarig.name = "Metarig"

    from rigify.feature_sets.gamerig.rigs.game.limbs import arm as game_arm

    game_arm.create_sample(metarig)
    sample_type = metarig.pose.bones["upper_arm.L"].rigify_type
    assert sample_type == "game.limbs.arm", f"sample rigify_type is {sample_type!r}"

    bpy.context.view_layer.objects.active = metarig
    metarig.select_set(True)
    bpy.ops.object.mode_set(mode='POSE')
    bpy.ops.pose.gamerig_generate()

    rig_obj = None
    for cand in bpy.data.objects:
        if cand.type == 'ARMATURE' and cand.data.get('rig_id'):
            rig_obj = cand
    assert rig_obj is not None, "no generated rig found (data.rig_id missing)"

    def_bones = [b for b in rig_obj.data.bones if b.name.startswith("DEF-")]
    assert len(def_bones) > 0, "generated rig has no DEF- bones"

    roots = [b.name for b in def_bones if b.parent is None]
    assert len(roots) == 1, f"DEF bones must have a single root, got {roots}"

    for bone in def_bones:
        segments = getattr(rig_obj.pose.bones[bone.name], "bbone_segments", None)
        if segments is None:
            segments = bone.bbone_segments
        assert segments == 1, f"{bone.name} has bbone_segments={segments}, expected 1"

    print(f"SMOKE_OK def_bones={len(def_bones)} def_root={roots[0]}")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        print("SMOKE_FAIL")
        sys.exit(1)
    print("SMOKE_OK")
