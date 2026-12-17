import bpy

from rigify.utils.misc import verify_armature_obj

from .utils.ui import is_gamerig_metarig
from .operators.upgrade_metarig_types import outdated_types as outdated_game_types


def draw_gamerig_rigify_button(self, context):
    layout = self.layout
    obj = verify_armature_obj(context.object)
    if obj is None:
        return

    # Shown for every metarig, not just GameRig ones: generating from a
    # stock Rigify metarig auto-converts its types to game.* equivalents.
    layout.operator("pose.gamerig_generate", text="Generate GameRig", icon='GHOST_ENABLED')

    show_upgrade_game_face = False
    show_upgrade_game_types = False
    has_non_game_rigs = False

    for bone in obj.pose.bones:
        rigify_type = bone.rigify_type
        if rigify_type == 'game.faces.super_face':
            show_upgrade_game_face = True
        if rigify_type in outdated_game_types:
            show_upgrade_game_types = True
        if rigify_type and "game" not in rigify_type:
            has_non_game_rigs = True

    if show_upgrade_game_face:
        layout.label(text="This metarig uses the old game face rig.", icon='INFO')
        layout.operator("pose.gamerig_upgrade_game_face")
    if show_upgrade_game_types:
        layout.label(text="This metarig uses the old game types.", icon='ERROR')
        layout.operator("pose.gamerig_upgrade_types")

    if has_non_game_rigs and is_gamerig_metarig(obj):
        layout.label(text="Non Game types detected", icon='ERROR')


def register():
    bpy.types.DATA_PT_rigify.prepend(draw_gamerig_rigify_button)


def unregister():
    bpy.types.DATA_PT_rigify.remove(draw_gamerig_rigify_button)
