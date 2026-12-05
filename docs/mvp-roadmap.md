# MVP roadmap

Status: draft plan, nothing is implemented. It follows
[mvp-spec.md](mvp-spec.md): read that page first. Each phase ends with
something that can be run and checked, and phases are ordered so the risky
unknowns are settled before the code that depends on them.

Checks used throughout: `ctest --preset default`, and
`GETTING_STARTED_MAX_FRAMES=120 ./build/bin/getting_started` on desktop. The
headset phases add a frame-time reading on the device.

## Milestones

| Milestone | Phases | What you can show |
| --- | --- | --- |
| M1: virtual demo on desktop | 0 to 4 | Draw checkpoints, the car follows and avoids a virtual obstacle, the lidar view, a virtual object being followed at 1 m. |
| M2: virtual demo on the headset | 5 to 6 | The same, in XR on the Quest 3 at 72 Hz, with the parameter panel. |
| M3: real rider | 7 to 8 | A real person or bicycle tracked by a PC, followed by the car, with a skin. |

## Phase 0: spikes (settle the unknowns)

Nothing here ships. Each spike ends with a written answer in `docs/`.

1. **Drawing 3D in a scene.** Scenes are guillaume code and `src/` may not
   use evan. How does a scene draw a car, boxes, a polyline and a few hundred
   points in 3D? Ask `library-scout` (the guillaume evan example uses
   `addMesh`). If it cannot be done from `src/`, decide where the 3D drawing
   lives (host side, fed by plain data). This decides the shape of phase 3.
2. **Config format.** The car config is planned as JSON. Check whether
   `utility` or the pinned libraries already parse JSON, and whether it
   builds for Android. If not, pick the smallest option; a new dependency is a
   decision for the user.
3. **Input rays.** How do the hosts expose a mouse ray (desktop) and a
   controller or hand ray (OpenXR) to shared code? Needed to draw checkpoints.
4. **Frame-time instrumentation** on both hosts, so every later phase is
   measured.

Exit: a short note per spike, and the issues filed on the libraries for what
is missing (the evan render-to-texture request is already prepared).

Phase 1 progress: `scripts/sim/` has the world, the 2D lidar and the car
motion, tested by `sim.core`. A scan of 10 boxes in desktop CPython 3.9
(PC, not the headset) takes 4.6 ms for 360 rays and 0.9 ms for 72 rays, so 72
rays at 20 to 30 Hz is the starting point. The path (fixed and attached
checkpoints) and the controller are written and tested headless by
`sim.drive`: around a box, blocked in a pocket, following a moving shape
past an obstacle without crossing its front.

Findings so far are in [mvp-phase0.md](mvp-phase0.md). The draw-list renderer is
host code shared by both hosts, outside `src/`, and lines are drawn as thin
quads because evan has no line topology.

## Phase 1: simulation core (Python, no UI)

Python in `scripts/sim/`, standard library only, valid on the desktop Python
and on Python 3.15. No new C++.

- World model: shapes with id, class, pose, velocity, size; virtual and real
  shapes treated the same; hitboxes inflated by the per-class
  `safety_margin` (defaults in the spec).
- Car config struct (style, sensors, dynamics) and its loader.
- Car motion: the clamped kinematic bicycle model.
- 2D lidar: rays against inflated hitboxes, output as a plain scan.
- Path: polyline, fixed and attached checkpoints, looping flag, statuses.

Tests: Python tests run through CTest, next to `tests/scripts/fixture.py`.
Cases:
a ray hits a box at the right range, occluded shapes are absent, the car
respects its limits, an attached checkpoint resolves to the right goal point
and the gap never goes below the standoff or the margin.

Exit: `ctest` passes; the car can be stepped headless along a path. Time one
scan of 360 rays against ten boxes in CPython and note it in the roadmap: it
decides the ray count and scan rate.

## Phase 2: Python controller

- The only C++ of the application logic, written once: plain structs in
  `src/scripting/Services.hpp` for the inputs (rays, frame time, perception
  shapes if the host receives them) and the outputs (the draw list: shapes,
  lines and points; parameters; status), bound in `src/scripting/Scripting.*`,
  and the hook called from both hosts.
- `scripts/`: the controller on top of the phase 1 simulation. Pure pursuit on
  the path, lidar avoidance, speed matching to hold the gap, rejoin the slot
  after avoiding (`recovering`).
- Update `tests/ScriptingTest.cpp` and `tests/scripts/fixture.py`; add a
  block to the scripting tour (`scripts/features.py`) for each new part of
  the mais API used.
- Keep a C++ fallback for the car when Python fails to start, as the Android
  host requires (`src/Frame.cpp`, `writeDefaultStatus`).

Exit: headless run where the car follows a path around a box and never
enters the inflated hitbox.

## Phase 3: scene on desktop

- A scene registered in `src/Application.hpp` that draws the draw list written
  by Python (per the phase 0 spike): the car, the obstacles and the path.
- Lidar overlay (points, optional rays) and the ground-truth / sensed /
  both toggle.
- Checkpoint drawing with the mouse ray on the ground plane (fixed plane at
  a configured height).
- Placing a virtual obstacle.
- Doxygen comments and the MIT header on every new file; run
  `./tools/run-clang-format.sh`.

Exit: `GETTING_STARTED_MAX_FRAMES=120` runs clean; you can draw a path and
watch the car go around an obstacle.

## Phase 4: attached checkpoints and the follow demo

- Virtual moving object (scripted path) as the followed shape.
- Slot (`behind`, `left`, `right`) and the standoff in the UI.
- Obstacle in the way: the car drops behind, passes, returns to its slot,
  never crosses in front, status `recovering`.
- Car-centric 3D view: the sensed points, the car and its path, from above
  or behind.

Exit (end of M1): the demo script steps 1, 2, 5 and 6 work on desktop with a
virtual object standing in for the rider.

## Phase 5: parameter panel

- One plain struct owned by `app::Context`; a guillaume panel with sliders
  for dynamics, sensor mount poses, colour and safety margins; presets as
  config files.
- Moving the lidar on screen moves the drawn points at once.

Exit: changing max speed, grip and margin visibly changes the car's
behaviour.

## Phase 6: the headset

- Android host: the same scene, the controller or hand ray for drawing, the
  ground plane at a configured floor height, scale as a setting.
- Run at 72 Hz with all the jobs of the frame together; read the frame time
  and adjust (overlay density first).
- Follow the `android-headset` skill for the build, install and logcat.

Exit (end of M2): steps 1, 2, 5 and 6 in XR on the Quest 3 at 72 Hz.

## Phase 7: perception

- One interface for the shapes source, with three implementations: replay
  (first), remote, and on-device later.
- Replay: recorded tracked boxes for a person and a bicycle, played into the
  world model with their timing. Demo step 3 on replay data.
- Remote: the headset sends compressed camera frames to a PC; the PC returns
  shapes over a socket. A worker thread on the headset, never in the frame.
  Extrapolate shapes from their velocity between updates. A dropped link
  gives `target lost` and the car stops.
- The PC side is a separate program. Where it lives (this repository or
  another) is for the user to decide.

Exit: the car stops for, and follows, a real person or bicycle seen through
the headset, at the latency measured in phase 0.

## Phase 8: skins

- A skin mesh attached to a tracked box (one box per rider and bicycle).
- Applying and removing it live from the UI, in the same runtime.

Exit (end of M3): the full demo script, steps 1 to 6.

## Later

- Simulated camera view: blocked until evan can render a second view to a
  texture and guillaume can display it. Then it goes in as a panel or a
  surface in the scene, at 256x256 and 10 to 15 Hz to start.
- Body mesh with pose for skins.
- External stack bridge (feed format, message schema and transport), and
  per-position grip zones.

## Risks, in order

1. **3D drawing from shared code** (phase 0, spike 1): if scenes cannot draw
   3D, phase 3 changes shape.
2. **Perception on a moving real rider** (phase 7): noisy boxes, network
   latency, and the PC program to write. The coarse hitboxes and the margins
   are the answer to noise; replay first limits the exposure.
3. **Frame budget at 72 Hz** (phase 6): the overlay and the later camera pass.
4. **Camera view blocked on evan.**
5. **Headset camera access** from the app: the spec assumes it is available.

## Not checked

This plan was written from the project instructions and the spec. I have not
read `Services.hpp`, `Scripting.*`, `src/Frame.cpp` or the hosts, so file
names and the shape of the hooks in phases 2 and 3 are expectations, not
verified facts. Phase 0 exists for that reason.
