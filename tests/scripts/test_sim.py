"""Checks of scripts/sim, run by CTest: python3 test_sim.py <scripts-dir>."""

import math
import sys

sys.path.insert(0, sys.argv[1])

from sim.car import Car
from sim.lidar import scan
from sim.path import Attached, Path
from sim.pick import Clicks, ground_hit
from sim.world import Shape, World


def test_ray_range():
    w = World()
    w.add(Shape(1, "static", 5, 0, half_x=1, half_y=1))
    r = scan(w, 0, 0, 0, rays=1, fov=0.1)
    assert abs(r[0] - (5 - 1 - 0.3)) < 1e-9, r  # inflated by the static margin


def test_margin_is_live():
    w = World()
    w.add(Shape(1, "person", 5, 0, half_x=0.25, half_y=0.25))
    a = scan(w, 0, 0, 0, rays=1, fov=0.1)[0]
    w.margins["person"] = 1.0
    b = scan(w, 0, 0, 0, rays=1, fov=0.1)[0]
    assert abs(a - 4.25) < 1e-9 and abs(b - 3.75) < 1e-9, (a, b)


def test_occluded_and_misses():
    w = World()
    w.add(Shape(1, "static", 3, 0))
    w.add(Shape(2, "static", 8, 0))  # behind the first one
    w.add(Shape(3, "static", 0, 50))  # out of range
    r = scan(w, 0, 0, 0, rays=36, fov=2 * math.pi)
    assert abs(r[0] - 2.2) < 1e-9, r[0]
    assert r[9] == 20.0, r[9]  # straight at the far shape's side: nothing
    assert r[18] == 20.0


def test_front_only():
    w = World()
    w.add(Shape(1, "static", -5, 0))  # behind the car
    w.add(Shape(2, "static", 5, 5))  # 45 degrees: inside 120
    w.add(Shape(3, "static", 0, 5))  # 90 degrees: outside the +-60 cone
    r = scan(w, 0, 0, 0, rays=13)
    assert len(r) == 13
    assert r[6] == 20.0  # straight ahead: nothing
    assert all(v == 20.0 for v in r[:3]), r  # right side: nothing
    assert any(v < 20.0 for v in r[9:]), r  # the 45 degree shape is seen


def test_rotated_box():
    w = World()
    w.add(Shape(1, "static", 5, 0, yaw=math.pi / 4, half_x=1, half_y=1))
    r = scan(w, 0, 0, 0, rays=1, fov=0.1)[0]
    assert 3.0 < r < 4.3, r


def test_attached_slots():
    w = World()
    s = w.add(Shape(1, "person", 10, 5, yaw=math.pi / 2, half_x=0.25,
                    half_y=0.25))
    # Facing +y: behind is below, left is at -x.
    bx, by = Attached(s, standoff=1.0, slot="behind").point(w)
    lx, ly = Attached(s, standoff=1.0, slot="left").point(w)
    assert abs(bx - 10) < 1e-9 and abs(by - (5 - 0.25 - 1.0 - 0.3)) < 1e-9
    assert abs(ly - 5) < 1e-9 and abs(lx - (10 - 0.25 - 1.0 - 0.2)) < 1e-9
    # A standoff below the margin is raised to it: goal outside the inflated box.
    gx, gy = Attached(s, standoff=0.1, slot="behind").point(w)
    assert w.inflated_distance(s, gx, gy) > 0


def test_path_advances():
    w = World()
    p = Path([(1, 0), (2, 0)])
    assert p.goal(w, 0, 0) == (1, 0)
    assert p.goal(w, 0.9, 0) == (2, 0)
    assert p.goal(w, 2, 0) is None and p.finished
    p.add((5, 0))  # a finished path resumes towards the new point
    assert not p.finished and p.goal(w, 2, 0) == (5, 0)


def test_ground_hit():
    class P:
        valid = True
        origin_x, origin_y, origin_z = 1.0, 2.0, 3.0
        dir_x, dir_y, dir_z = 0.5, -1.0, 0.0

    assert ground_hit(P) == (2.0, 3.0)
    P.dir_y = 1.0  # looking up: never reaches the floor
    assert ground_hit(P) is None
    P.dir_y, P.valid = -1.0, False
    assert ground_hit(P) is None
    c = Clicks()
    assert [c.pressed("a", d) for d in (False, True, True, False, True)] == [
        False, True, False, False, True]


def test_car_limits():
    c = Car(max_speed=3.0, accel=2.0)
    c.step(10.0, 0.0, 0.5)
    assert abs(c.speed - 1.0) < 1e-9, c.speed
    for _ in range(100):
        c.step(10.0, 0.0, 0.1)
    assert c.speed == 3.0
    c.grip = 0.2
    c.step(0.0, 0.0, 0.5)
    assert abs(c.speed - 2.8) < 1e-9, c.speed  # braking is limited by grip


def test_grip_limits_turning():
    def radius(grip):
        c = Car(grip=grip, max_speed=3.0)
        c.speed = 3.0
        c.step(3.0, 0.5, 0.01)
        return c.speed / (abs(c.yaw) / 0.01)
    assert radius(0.2) > radius(1.0)


def test_demo_view_and_slot():
    from sim.demo import Demo
    d = Demo()

    def count(view):
        d.view, boxes = view, []
        d.step(0.05)
        d.draw(lambda *a: boxes.append(a))
        return len(boxes)
    assert count("truth") < count("both")  # no lidar hits
    assert count("sensed") < count("both")  # no rider or obstacle
    d.cycle_view()
    assert d.view == "both" or d.view in ("truth", "sensed")
    slots = []
    for _ in range(4):
        slots.append(d.controller.path.current.slot)
        d.cycle_slot()
    assert slots == ["behind", "left", "right", "behind"], slots


for name, fn in list(globals().items()):
    if name.startswith("test_"):
        fn()
print("all sim checks passed")
