"""Headless drives of scripts/sim: python3 test_drive.py <scripts-dir>."""

import math
import sys

sys.path.insert(0, sys.argv[1])

from sim import controller as ctl
from sim.car import Car
from sim.controller import Controller
from sim.path import Attached, Path
from sim.world import Shape, World

DT = 0.05
CYCLE_CHECK = 19.0  # seconds to drive the drawn path


def drive(world, car, path, seconds, on_tick=None):
    c = Controller(world, car, path)
    seen = set()
    min_gap = math.inf
    for k in range(int(seconds / DT)):
        world.step(DT)
        c.step(DT)
        seen.add(c.status)
        for s in world.shapes:
            min_gap = min(min_gap, world.inflated_distance(s, car.x, car.y))
        if on_tick:
            on_tick(k, c)
        if c.status == ctl.FINISHED:
            break
    return c, seen, min_gap


def test_fixed_path_around_box():
    w = World()
    w.add(Shape(1, "static", 5, 0, half_x=0.5, half_y=0.5))
    car = Car()
    path = Path([(10, 0), (10, 4)])
    c, seen, gap = drive(w, car, path, 40)
    assert c.status == ctl.FINISHED, (c.status, car.x, car.y)
    assert gap > 0.0, gap  # never entered the inflated hitbox
    assert ctl.RECOVERING in seen


def test_blocked_by_wall():
    w = World()
    # A pocket: wall ahead and walls on both sides, nowhere free to go.
    w.add(Shape(1, "static", 3, 0, half_x=0.2, half_y=3))
    w.add(Shape(2, "static", 1.5, 1.5, half_x=1.7, half_y=0.2))
    w.add(Shape(3, "static", 1.5, -1.5, half_x=1.7, half_y=0.2))
    c, seen, gap = drive(w, Car(), Path([(10, 0)]), 20)
    assert c.status == ctl.BLOCKED and c.car.speed == 0.0, c.status
    assert gap > 0.0


def test_follow_behind_with_obstacle():
    w = World()
    rider = w.add(Shape(1, "bicycle", 4, 0, half_x=0.9, half_y=0.3, vx=1.0))
    w.add(Shape(2, "static", 2.5, 0, half_x=0.4, half_y=0.4))  # in the way
    car = Car(x=-1.0)
    path = Path([Attached(rider, standoff=1.0, slot="behind")])
    front = []

    def tick(k, c):
        px, py = car.x - rider.x, car.y - rider.y
        front.append(px * math.cos(rider.yaw) + py * math.sin(rider.yaw))

    c, seen, gap = drive(w, car, path, 25, tick)
    assert gap > 0.0, gap
    assert ctl.RECOVERING in seen, seen
    assert max(front) <= rider.half_x, max(front)  # never ahead of the rider
    final = front[-1]
    assert -4.0 < final < -1.5, final  # back in its slot


def test_drawn_path_past_obstacle():
    from sim.demo import Demo
    d = Demo()
    d.add_obstacle(0, -4)  # host-space floor points, as the mouse gives them
    d.add_checkpoint(-3, -4)
    d.add_checkpoint(3, -4)
    gap = math.inf
    for _ in range(int(CYCLE_CHECK / DT)):
        d.step(DT)
        gap = min(gap, *(d.world.inflated_distance(s, d.car.x, d.car.y)
                         for s in d.world.shapes))
    assert d.status == ctl.FINISHED, d.status
    assert gap > 0.0, gap
    assert d.rider not in d.world.shapes  # the drawn path replaces the rider


def test_target_lost():
    w = World()
    rider = w.add(Shape(1, "person", 3, 0, vx=0.5))
    car = Car()
    c = Controller(w, car, Path([Attached(rider)]))
    w.shapes.remove(rider)
    c.step(DT)
    assert c.status == ctl.TARGET_LOST


def test_slot_switch_keeps_the_car_close():
    from sim.demo import Demo
    for switch_at in (0.0, 3.0, 8.0, 12.0):
        for presses in (1, 2):
            d = Demo()
            for k in range(int(21 / 0.05)):
                if abs(k * 0.05 - switch_at) < 1e-6:
                    for _ in range(presses):
                        d.cycle_slot()
                d.step(0.05)
                assert d.world.inflated_distance(d.obstacle, d.car.x, d.car.y) > 0.0
            dist = math.hypot(d.car.x - d.rider.x, d.car.y - d.rider.y)
            assert dist < 4.0, (switch_at, presses, dist)


for name, fn in list(globals().items()):
    if name.startswith("test_"):
        fn()
print("all drive checks passed")
