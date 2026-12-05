"""Application script, run by the host through mais.

The host (platforms/desktop/main.cpp, or platforms/android/app/cpp/main.cpp
on a headset) owns the window, the engine and the frame loop. It calls the
functions below at fixed points of a session. Every function is optional:
delete the ones you do not need.

The same script runs on desktop, with the Python installed on the machine
(3.9 or newer), and on a headset, with the Python 3.15 packaged in the APK:
keep it valid for both. On a headset, `print` goes to `adb logcat` (tag
`python.stdout`) and the whole standard library is available except
`tkinter`, `idlelib`, `venv` and `ensurepip`.

What a script can see is defined in src/scripting/Services.hpp and bound in
src/scripting/Scripting.cpp. Add fields and commands there.

Keep hooks fast: they run on the main thread, inside the frame.
"""

import host
from sim.demo import Demo
from sim.pick import Clicks, ground_hit

demo = Demo()
clicks = Clicks()


def configure(settings):
    """Propose the window and engine settings, before the window exists.

    The host validates the proposal and falls back to its defaults when a
    value is out of range. A headset has no window and paces its frames
    itself: the proposal is ignored there.
    """
    settings.window_title = "Getting started"
    settings.width = 1280
    settings.height = 800

    # Engine settings, applied by the desktop host when it creates evan's
    # engine (platforms/desktop/main.cpp, runSession).
    settings.target_fps = 0  # 0: paced by the display; 30 caps at 30 fps
    settings.msaa_samples = 1  # anti-aliasing: 1 (off), 2 or 4
    settings.camera_controls = True  # W/A/S/D, Q/E and right-button drag


def on_start(context):
    """Called once, when the window is open and the first scene is built."""
    print("app.py: started")


def on_update(context):
    """Called every frame, before the frame is drawn.

    `context` is read-only except for `status`, which the host shows in the
    window.
    """
    seconds = int(context.elapsed_seconds)
    context.status = (
        f"Python says: {context.clicks} click(s), running for {seconds} s;"
        f" car: {demo.status}"
    )
    p = context.pointer
    context.status += (
        f"; pointer {'ok' if p.valid else 'none'}"
        f"; view {demo.view}"
    )

    # Simulation: step it, then ask the host to draw it. The draw list is
    # emptied before each call, so draw everything every frame.
    # Left click adds a checkpoint, middle click adds an obstacle, on the floor.
    pointer = context.pointer
    spot = ground_hit(pointer, context.floor_y)
    if spot is not None:
        if clicks.pressed("left", pointer.primary_down):
            demo.add_checkpoint(*spot)
        if clicks.pressed("middle", pointer.secondary_down):
            demo.add_obstacle(*spot)
    if clicks.pressed("third", pointer.third_down):
        demo.cycle_view()
    if clicks.pressed("fourth", pointer.fourth_down):
        demo.cycle_slot()
    if spot is not None:  # a marker where the ray meets the floor
        host.draw_box(spot[0], context.floor_y + 0.05, spot[1], 0.0,
                      0.15, 0.1, 0.15, 255, 80, 80)
    demo.step(context.delta_seconds)
    demo.draw(host.draw_box, context.floor_y)

    # Commands are requests: the host closes the window after this frame.
    # if context.clicks >= 10:
    #     host.request_quit()


def on_shutdown(context):
    """Called once, after the last frame."""
    print(f"app.py: stopped after {context.index} frames")
