"""Fixture for tests/ScriptingTest.cpp: one use of each host binding."""

import host


def configure(settings):
    settings.window_title = "fixture"
    settings.width = 640
    settings.height = 480
    settings.target_fps = 30
    settings.msaa_samples = 4
    settings.camera_controls = False


def on_update(context):
    p = context.pointer
    context.status = (f"frame {context.index}, {context.clicks} clicks, "
                      f"pointer {p.valid} {p.dir_y} {p.primary_down} "
                      f"floor {context.floor_y} {p.third_down} {p.fourth_down}")
    # Out-of-range colour channels are clamped to 0..255.
    host.draw_box(1, 2, 3, 0.5, 1, 1, 1, 300, -5, 7)


def on_shutdown(context):
    host.request_quit()


def write_read_only_field(context):
    context.clicks = 99
