import importlib

from . import gamerig_generate
from . import operators
from . import ui

rigify_info = {
    'name': "GameRig",
    'author': "Armin Halac",
    'version': (2, 1, 1),
    'blender': (4, 5, 4),
    'description': "Feature set made for game rigs",
    'doc_url': "https://github.com/Arminando/GameRig#readme",
    'link': "https://github.com/Arminando/GameRig",
}


modules = [
    gamerig_generate,
    operators,
    ui,
]


def register():
    for m in modules:
        importlib.reload(m)
        m.register()


def unregister():
    for m in reversed(modules):
        m.unregister()
