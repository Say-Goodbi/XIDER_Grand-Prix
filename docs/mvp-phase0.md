# Phase 0 findings

Answers to the spikes of [mvp-roadmap.md](mvp-roadmap.md). Everything here was
read from the application sources and the pinned library headers (evan,
utility, guillaume). Nothing was built or run, so each point says what is
verified by reading and what is left to try.

## Current state of the application

- `src/scripting/Services.hpp` holds `Settings`, `FrameContext` (index,
  delta, elapsed, clicks, writable `status`) and `quitRequested`. Python gets
  `Settings` and `FrameContext` through `src/scripting/Scripting.cpp`, plus
  one command, `host.request_quit()`.
- The scripts are `scripts/app.py` and `scripts/features.py`.
- The desktop host creates the `evan::Engine`, keeps a raw pointer to it,
  then hands ownership to guillaume (`platforms/desktop/main.cpp`). The host
  can therefore call the engine each frame. A scene, which is guillaume code
  in `src/`, cannot.

## Spike 1: drawing 3D

Verdict: possible, from the hosts and not from `src/`.

- evan registers geometry with `Engine::addMesh(const utility::graphic::Mesh&,
  materialName, shader)` and `Engine::createObject(shared_ptr<Renderable>)`;
  `updateObject` and `removeObject` exist.
- A `RenderObject` has `setTransform(glm::mat4)`, so a car or a box can move
  every frame without rebuilding its mesh. `updateMeshes` re-uses the GPU
  buffers when the vertex and index counts are unchanged.
- I found no line or point topology in the evan headers. A path and the lidar
  rays have to be drawn as thin quads or small boxes, and lidar points as
  small meshes.
- `Engine` reports `isInstancingEnabled()`: instancing would suit the many
  lidar points. Not tried.
- The project rule forbids evan in `src/`, so the draw-list renderer lives in
  the hosts. It should be one file shared by the desktop and Android hosts
  (for example under `platforms/`), not two copies. This replaces the spec's
  "host-side routine" with a concrete place.

guillaume has an `entities::Mesh` widget, but it shows a model file at a fixed
size, so it does not suit boxes that move every frame.

Left to try: build a car mesh, a box and a path quad, and move them from the
desktop host for 120 frames. Check that the engine's own camera shows them.

## Spike 2: config format

Resolved by the Python-first decision: the car config is read with the `json`
module in a script. No C++ parser and no new dependency.

## Spike 3: input rays

- The engine exposes input through `Engine::pollEvents()`: keyboard, mouse and
  "xr controller input" events (`utility::event`). On desktop, mouse button
  and motion events are the source of the pointer.
- `Engine::getView()` returns the view; a ground-plane ray needs the view and
  the projection to unproject a pixel. `ViewSet::getProjection` exists. I did
  not find a ready screen-to-world function.
- The Android host (`platforms/android/app/cpp/main.cpp`) has no controller or
  hand input code yet; it only notes where to enable the AR extensions.

Left to do: write the unprojection once (host side) and pass Python a plain
origin and direction. On the headset, find out which XR event carries the
controller aim pose.

## Spike 4: frame time

evan already has `Engine::getFrameStats()` (`FrameStats`, per-phase CPU times
in nanoseconds) and `getDeltaTime()`. The first need is therefore small: put
`frame.deltaSeconds` and the engine's phase times in `FrameContext` so a
script can log them, and read them on the headset through logcat. Whether the
stats include GPU time was not checked.

## What this changes in the plan

- The draw-list renderer is host code shared by both hosts, outside `src/`.
- Lines are quads: the draw list needs a width, and the path and the lidar
  rays cost more triangles than lines would.
- Phase 0 is not finished until the drawing and the ray are tried in a build.
  The next step is a small draw-list prototype on desktop.

## Not checked

- Whether guillaume leaves the engine's objects alone when it renders its own
  UI in the same frame, and the order of the two.
- How the engine camera is moved from the host, and how the 3D scene sits
  behind the guillaume UI.
- Anything on the OpenXR backend beyond the headers.
