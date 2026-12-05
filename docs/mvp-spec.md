# MVP specification: mixed-reality driving sandbox

Status: draft, nothing is implemented. This page records the idea and the
decisions taken so far. Items marked **open** are not decided.

## Idea

Turn the visual environment into a 3D representation made of tracked, movable
shapes, so that virtual objects and skins can be anchored to it. The first
use is a semi-virtual environment for autonomous cars: a simulated car drives
in the mixed scene and its sensors are fed from what the scene contains,
real and virtual.

Target: Meta headsets first; any device with a camera later.

## Demo script

1. The user draws checkpoints on the ground. A virtual car appears and
   follows them.
2. The user places a virtual obstacle on the path. The car goes around it
   and rejoins the path.
3. A real rider crosses the path, tracked as a box. The car stops or avoids.
4. A skin is applied to the rider and follows them.
5. A checkpoint is attached to the rider with a 1 m standoff, in a slot beside
   them. The car follows and keeps the gap.
6. The rider passes straight through a virtual obstacle. Nothing stops the
   rider, since the obstacle is not physical, but the car's lidar sees it and
   the car must avoid it. Once clear, it catches up and takes its place beside
   the rider again. This is the mixed-reality point of the demo: the same
   virtual object constrains the simulated car and not the real person.

Steps 1 and 2 need no camera: they run in a fully virtual world. Perception
(steps 3 and 4) is added once the rest works.

## Architecture

Three layers:

1. **Perception**: camera frames in, tracked 3D shapes out. For the MVP this
   is a fake or replayed source first (decided); a real model comes after
   the rest works. Replay, on-device and remote (a PC) are interchangeable
   sources behind one interface, and the world model does not know which one
   runs. Remote is the first real source (see Performance budget).
2. **World model**: shapes with an id, class, pose, velocity and size, plus
   virtual objects anchored to them. Real and virtual shapes are treated the
   same by the sensors.
3. **Output**: rendering (evan and guillaume), the simulated sensors, and
   later the feed to an external car stack.

The repository already covers the output layer. Perception is new and is the
main risk of the MVP.

## The car

The car is virtual. It is described by a plain config file (JSON, loaded at
start-up; presets are just other files):

- **Style**: body model or primitive, colour, size, wheelbase.
- **Sensors**: a list of `{type, mount, params}`. `mount` is a pose relative
  to the car. Several sensors of the same type are allowed.
  - `lidar`: 2D planar scan over the front 120 degrees by default (only the
    front matters for driving), about 72 rays, field of view, range, rate,
    optional noise.
  - `camera`: field of view, resolution, rate.
- **Dynamics**: `max_speed`, `max_accel`, `max_brake`, `max_steer`,
  `steer_rate`, `grip`.

### Dynamics

Not a physics engine, and fidelity is a non-goal. A kinematic bicycle model
moves toward the commanded speed and steering angle, clamped by the limits
above. `grip` (0 to 1) scales how sharply the car can turn at speed. There is
no slip, no friction circle and no mass. Every parameter must still visibly
change the behaviour (overshooting, braking distance, cornering).

A per-position grip multiplier (wet or sticker zones) is possible later and
is not in the MVP.

## Sensors

Sensors are simulated in Python (see Python first), inside the script that
owns the world model. The host only supplies plain inputs and draws plain
outputs.

- **Lidar**: rays cast from the mount pose against the coarse hitboxes of the
  world model (see Hitboxes below), not against detailed geometry. The result is a list of ranges with the angle
  step and the maximum range. Occluded or out-of-range objects are absent.
- **Hitboxes**: every shape has an undetailed hitbox, an oriented box or
  cylinder, inflated by a `safety_margin` that depends on its class (larger for
  `person` and `bicycle` than for a static obstacle). The car's lidar and
  avoidance only see the inflated hitbox, so the car always keeps a safety
  distance from people and obstacles and noisy or changing real shapes do not
  matter. The margins are live parameters, editable at run time like the
  dynamics, with these defaults (metres): `person` 0.5, `bicycle` 0.7, static
  obstacle 0.3. The standoff of an attached checkpoint is measured from the
  raw hitbox, and the car never enters the inflated one, so the effective gap
  is the larger of the two: with the default margins, a 1 m standoff wins.
- **Camera**: a second render pass from the mount pose. It needs evan, so it
  lives in the hosts. **Blocked:** the pinned evan (v2026.4.7) has no
  offscreen render target or second-view API, and guillaume's `Image` widget
  only loads a texture from a file path. See the open questions. It must work on the headset: seeing the car's point of
  view in XR is the point of the project. Start with a low resolution and
  rate, shown as a picture-in-picture panel or on a surface in the scene, and
  raise them as the frame budget allows. Desktop gets the same code.

## Path and control

- The user draws a polyline or a list of checkpoints on the ground plane. The
  path is stored in world coordinates and drawn as a line with markers.
- Drawing is a ray hitting the ground plane. Each host supplies its own ray
  (mouse on desktop, controller or hand on the headset); the rest is shared
  code.
- For the MVP the ground is a fixed plane at floor height, not detected.
- Control is a Python script that receives the car state, the lidar scan and
  the next N path points, and sets steering and throttle through flags. It
  combines a path follower (pure pursuit) with lidar avoidance. Start with
  the basic version: slow down and steer toward free space, then rejoin.
- Statuses the host exposes: following, recovering, blocked, off path,
  target lost, finished.

### Checkpoints that follow an object

A checkpoint is either **fixed** (a point on the ground) or **attached** to a
world-model shape by id, with a `standoff` distance. An attached checkpoint
means "stay `standoff` metres from that object", for example follow the rider
at 1 m.

- An attached checkpoint has a `standoff` and a `slot`: where the car sits
  relative to the object's heading (`behind`, `left`, `right`). The default
  is `behind`. `left` and `right` put the car beside the object, at `standoff`
  from its side.
- The host resolves an attached checkpoint every frame into a plain target:
  the goal point, the object's velocity and the current gap. The goal is the
  point at `standoff` from the object's nearest surface, in the chosen slot.
  Python never sees the shape itself.
- The gap is measured between the car body and the object's box, not between
  centres.
- The controller matches the object's speed to hold the gap: it slows when
  the gap is below `standoff` and speeds up, within `max_speed`, when it is
  above. It never closes below `standoff`, even if the object stops.
- Lidar avoidance stays active. The followed object is not an obstacle to
  steer around, but every other shape still is. The followed object's id is
  passed so the script can tell them apart.
- Avoiding an obstacle takes the car away from its slot, and the goal point
  keeps moving with the object. The controller recomputes the goal every frame
  and rejoins it once the way is clear, using speed up to `max_speed` to catch
  up. While off its slot the status is `recovering`. The followed object may
  pass through things the car cannot (virtual obstacles), so the car can fall
  behind; if it cannot catch up, the status stays `recovering` instead of the
  car taking risks.
- The lidar's minimum usable range must be smaller than `standoff`, or the
  car cannot see what it is following.
- If the object is lost (perception no longer tracks it), the car brakes to a
  stop and the status becomes `target lost`. The car resumes
  when the object reappears.
- Attached checkpoints can be mixed with fixed ones in the same path: for
  example drive to a point, then follow the rider.
- Works with virtual objects too, so it can be tested with no camera.

## Seeing what the car senses

Two data sets are kept apart: the **ground truth** (the whole world model)
and the **sensed view** (only what the sensors return). A toggle shows
ground truth, sensed, or both.

1. **In-scene overlay**: lidar hits as points, optionally the rays, drawn
   from the car's position. Built first.
2. **Car-centric 3D view**: a pane showing only the sensed points, the car and
   its path, from above or behind.
3. **Camera feed**: the simulated camera as a panel or a surface
   in the scene, on the headset and on desktop.

## Editing

All car parameters live in one plain struct owned by `app::Context`. A
guillaume panel with sliders can write it (dynamics, sensor mount poses,
colour, safety margins) and the simulation reads it each frame. Moving the lidar on screen
moves the drawn points at once. Loading a file at start-up is enough for the
first version; the live panel is part of the MVP (step 4 of the order).

## Python first

The application logic is written in Python, with C++ only where Python cannot
reach. The repository rules decide the split: scripts see only the plain
structs of `Services.hpp`, cannot bind the engine, a scene or a widget, and
use the standard library only.

In Python (`scripts/`, standard library, valid on the desktop Python and on
Python 3.15):

- the world model, hitboxes, car config loading (`json`) and car motion;
- the lidar simulation, the path, attached checkpoints and the controller;
- the replay perception source and the client of the remote perception
  socket;
- its tests.

In C++, written once and then left alone:

- the plain structs added to `Services.hpp` and their binding in
  `src/scripting/Scripting.*`;
- a generic **draw list**: Python fills a list of shapes, lines and points in
  `Services`, and one host-side routine draws it. Python never calls the
  engine;
- the input rays (mouse, controller, hand), the frame-time reading, and the
  headset camera capture and compression for remote perception;
- the simulated camera pass, once evan supports it.

The PC-side perception program is a separate Python program and may use any
packages.

## Constraints from the repository rules

- Python only sees the plain structs of `src/scripting/Services.hpp`; no
  engine, scene or widget is bound. Additions: the inputs (rays, frame time,
  perception shapes) and the outputs (the draw list, parameters, status).
  The simulation state itself stays in Python.
- Python commands set flags in `Services`; the host acts on them in its loop.
- Hooks run on the main thread and must not block. Real perception cannot run
  in a hook: it is a separate process (or a worker thread), and a hook only
  reads its results without waiting.
- Code in `src/` also builds for Android: no evan or desktop-only API there.
  Only the draw-list renderer and the structs live there; the drawing that
  needs evan, the input rays, the camera capture and the camera pass stay in
  the hosts.
- pybind11 and mais stay inside `src/scripting/Scripting.*`.
- Scripts use the standard library only and must run on the desktop Python
  and Python 3.15.
- New scenes go in `src/Application.hpp`, never in one host only.
- A change to a binding updates `tests/ScriptingTest.cpp` and
  `tests/scripts/fixture.py`.

## MVP order

1. Virtual world, car config file, car motion.
2. Checkpoint drawing, path following, obstacle avoidance, and attached
   checkpoints (tested on a virtual moving object first).
3. Lidar simulation, sensed-points overlay, ground-truth toggle.
4. Parameter panel for dynamics and sensor placement.
5. Perception: a real rider as a tracked box.
6. Skins that follow the rider.
7. Simulated camera view, on the headset and on desktop.

## Non-goals

- Accurate vehicle physics.
- A full external car-stack integration (ROS 2, CARLA and similar), and so a
  sensor feed format (message schema and transport) for one. The world model
  stays serialisable and the lidar scan keeps the usual fields (angle step,
  range, maximum range), so a bridge can be added later.
- Ground-plane detection and metric scale from perception in the MVP.
- 3D lidar.

## Decisions

- Perception source: replay or fake first, a real model later.
- Headset: Meta Quest 3, 72 Hz target. Camera frames are
  available on the device. Perception may run on another device, such as a
  PC.
- Setting: human scale. The tracked object is a real person or a real
  bicycle, and the virtual car is sized to drive next to them. The ground
  plane is the floor or ground, a fixed plane at a configured height at
  first. Scale is a setting, configured by hand at first and later taken from
  the headset's own tracking or from a marker. Standoff and lidar range are in
  scene units, which are metres at that scale, so the 1 m standoff of the
  demo is a real metre.
- Tracked classes for the MVP: `person` and `bicycle`, each as an oriented
  box with a pose and a velocity. A rider on a bicycle is one box. There is no
  minimum box size for now.
- Safety: hitboxes are coarse and inflated by a per-class `safety_margin`, so
  the car plays it safe around people and obstacles. The margin is dynamic
  (editable live), with defaults of 0.5 m for `person`, 0.7 m for `bicycle`
  and 0.3 m for a static obstacle.
- The simulated camera view exists on the headset, not only on desktop.
- Skin following: a tracked box carries the skin mesh. A body mesh with pose
  is a later upgrade.
- Path edits while the car drives are allowed.
- The path stops at the last checkpoint; a `loop` flag on the path repeats
  it.
- Live parameter panel: in the MVP.
- A lost object that reappears is resumed. The standoff is editable while
  following.
- When an obstacle is on the side opposite the car's slot, the car never
  crosses in front of the followed object. It drops behind it, passes, and
  returns to its slot, keeping at least the standoff from the object.

## Performance budget

Target: 72 Hz, about 14 ms per frame, with every job running together.

- The lidar simulation, the car simulation and the controller run in the
  frame, in Python. They are no longer negligible: about 3,000 ray-box tests
  per frame for 360 rays and a few boxes. Measure it first; to stay inside the
  budget use fewer rays (90 to 180), a scan at 20 to 30 Hz instead of every
  frame, and early rejection of boxes a ray cannot reach. The overlay drawing
  is a generic C++ draw-list renderer and is small.
- The simulated camera pass runs in the frame at a low resolution and rate
  (start at 256x256 and 10 to 15 Hz), and is skipped when its panel is not
  visible. If the frame time rises, lower the rate or the resolution before
  anything else.
- Perception never runs in the frame. It is a remote process (or a worker
  thread) that publishes plain shapes. A Python hook may read them from a
  non-blocking socket, but must not wait for them.
- Remote perception: the headset sends compressed camera frames to a PC, and
  the PC returns tracked shapes (id, class, pose, velocity, size) over a
  socket. Latency is hidden by extrapolating each shape from its velocity
  between updates; the safety margins cover the rest.
- First task of the implementation: add frame-time instrumentation, so these
  numbers are measured, not assumed.

## Open questions

1. Network between the headset and the PC: how much latency and which frame
   rate and compression the demo tolerates, and what happens when the link
   drops (the status is `target lost`, and the car stops).
2. The simulated camera pass is blocked on evan: it has no offscreen render
   target, so a second view cannot be rendered to a texture on either
   backend (checked by reading the pinned sources, not by building). A feature
   request for evan is prepared; guillaume would also need to display a
   texture that is not a file. Options until then: wait for evan, add the
   feature to evan ourselves, or fall back to showing only the lidar and the
   car-centric 3D view (a view built from the sensed points, which needs no
   second render pass) and keep step 7 for later. The camera view stays a
   goal; its date depends on this.
