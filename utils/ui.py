def is_gamerig_metarig(rig):
    if rig is None or rig.type != 'ARMATURE' or 'rig_id' in rig.data:
        return False
    return any('game' in bone.rigify_type for bone in rig.pose.bones)
