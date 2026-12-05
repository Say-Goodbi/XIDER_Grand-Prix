"""Controller: go to the goal, steer into free space, slow for what is ahead."""

import math

from .lidar import FRONT_FOV, scan
from .path import Attached

FOLLOWING = "following"
RECOVERING = "recovering"
BLOCKED = "blocked"
TARGET_LOST = "target lost"
FINISHED = "finished"


def _wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


class Controller:
    def __init__(self, world, car, path, rays=37, fov=FRONT_FOV,
                 max_range=10.0, look=3.0, stop_gap=0.1, gain=2.0):
        self.world, self.car, self.path = world, car, path
        self.rays, self.fov, self.max_range = rays, fov, max_range
        self.look, self.stop_gap, self.gain = look, stop_gap, gain
        self.status = FOLLOWING
        self.ranges = []
        self._avoiding = False

    def _free(self, i, need):
        """A heading is free if it and its neighbours see `need` metres."""
        lo, hi = max(i - 2, 0), min(i + 2, len(self.ranges) - 1)
        return all(r >= need for r in self.ranges[lo:hi + 1])

    def step(self, dt):
        """One control tick: scan, choose a heading and speed, move the car."""
        car, world = self.car, self.world
        cp = self.path.current
        if isinstance(cp, Attached) and cp.shape not in world.shapes:
            self.status = TARGET_LOST
            car.step(0.0, 0.0, dt)
            return
        goal = self.path.goal(world, car.x, car.y)
        if goal is None:
            self.status = FINISHED
            car.step(0.0, 0.0, dt)
            return

        self.ranges = scan(world, car.x, car.y, car.yaw, self.rays, self.fov,
                           self.max_range)
        dist = math.hypot(goal[0] - car.x, goal[1] - car.y)
        want = _wrap(math.atan2(goal[1] - car.y, goal[0] - car.x) - car.yaw)

        if isinstance(cp, Attached) and dist < 1.0:
            # Near the slot: the direction to the goal is noise (and may point back), hold the
            # followed shape's heading instead.
            want = _wrap(cp.shape.yaw - car.yaw)
        if abs(want) > self.fov / 2:  # goal outside the cone: turn towards it
            want = math.copysign(self.fov / 2, want)

        # The free heading closest to the wanted one. Headings that lead
        # ahead of a followed shape are not allowed: never cross its front.
        need = min(dist, self.look)
        if isinstance(cp, Attached) and dist < 1.0:
            need = min(need, 0.3)  # the followed shape is beside us: not an obstacle
        best, best_err = None, math.inf
        for i in range(len(self.ranges)):
            a = -self.fov / 2 + self.fov * i / (len(self.ranges) - 1)
            if not self._free(i, need):
                continue
            if (isinstance(cp, Attached) and dist >= 1.0
                    and self._crosses_front(cp, car.yaw + a)):
                continue
            if abs(_wrap(a - want)) < best_err:
                best, best_err = a, abs(_wrap(a - want))
        if best is None:
            self.status = BLOCKED
            car.step(0.0, 0.0, dt)
            return
        deviates = best_err > math.radians(10)
        if deviates:
            self._avoiding = True
        elif self._avoiding and dist < 2 * self.path.reach:
            self._avoiding = False
        self.status = RECOVERING if self._avoiding else FOLLOWING

        steer = self.gain * best

        # Speed: stop before the nearest thing on our heading, match the followed shape.
        # Along the chosen heading: a car that must turn away from a wall
        # still has to move to turn, so the wall dead ahead must not stop it.
        i = round((best + self.fov / 2) / self.fov * (len(self.ranges) - 1))
        ahead = min(self.ranges[max(0, i - 2):i + 3])
        room = max(ahead - self.stop_gap, 0.0)
        brake = math.sqrt(2 * car.accel * car.grip * 0.8 * room)
        if isinstance(cp, Attached):
            s = cp.shape
            gap = dist
            if dist < 1.0:  # near the slot: only the error along the shape's heading counts, and it can be negative (car ahead)
                gap = ((goal[0] - car.x) * math.cos(s.yaw)
                       + (goal[1] - car.y) * math.sin(s.yaw))
            target = max(0.0, math.hypot(s.vx, s.vy) + 1.5 * gap)
            if best_err > math.radians(40):
                # The way to the slot is shut: drop back and let the shape
                # move on instead of driving away from it at full speed.
                target = min(target, 0.3 * math.hypot(s.vx, s.vy))
        else:
            target = car.max_speed * min(1.0, dist)
        car.step(min(target, brake), steer, dt)

    def _crosses_front(self, cp, heading):
        """Would driving on this way put the car ahead of the shape?

        Looks `look` metres ahead, but no further than the goal (at least
        0.5 m): a car already in a side slot must be able to keep pace.
        """
        s = cp.shape
        goal = self.path.goal(self.world, self.car.x, self.car.y)
        reach = min(self.look, max(0.5, math.hypot(goal[0] - self.car.x,
                                                   goal[1] - self.car.y)))
        px = self.car.x + reach * math.cos(heading) - s.x
        py = self.car.y + reach * math.sin(heading) - s.y
        lx = px * math.cos(s.yaw) + py * math.sin(s.yaw)
        return lx > s.half_x
