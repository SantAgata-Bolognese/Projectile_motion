"""Entry point for the Test_flight projectile module."""
from bokeh.io import curdoc

from engine.projectile import Engine
from module_tabs import build_tabs
from module_theme import THEME


def build_app():
    """Build the tabbed application. No module-level mutable state."""
    return build_tabs(Engine(), {})


curdoc().theme = THEME
curdoc().add_root(build_app())
