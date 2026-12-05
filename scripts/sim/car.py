"""Car motion: a clamped kinematic bicycle with one grip scalar."""

import math

G = 9.81


class Car:
    def __init__(self, x=0.0, y=0.0, yaw=0.0, max_speed=3.0, accel=2.0,
                 wheelbase=0.5, max_steer=0.5, grip=1.0):
        self.x, self.y, self.yaw, self.speed = x, y, yaw, 0.0
        self.max_speed, self.accel = max_speed, accel
        self.wheelbase, self.max_steer, self.grip = wheelbase, max_steer, grip

    def step(self, target_speed, steer, dt):
        """Advance dt seconds towards a target speed and steering angle."""
        target = max(-self.max_speed, min(self.max_speed, target_speed))
        # Grip scales what the tyres can deliver, for both accel and braking.
        dv = self.accel * self.grip * dt
        self.speed += max(-dv, min(dv, target - self.speed))
        steer = max(-self.max_steer, min(self.max_steer, steer))
        # Lateral acceleration is limited by grip: v^2 * tan(steer) / L.
        t = math.tan(steer)
        limit = self.grip * G * self.wheelbase
        if abs(t) * self.speed ** 2 > limit:
            t = math.copysign(limit / max(self.speed ** 2, 1e-9), t)
        self.yaw += self.speed / self.wheelbase * t * dt
        self.x += self.speed * math.cos(self.yaw) * dt
        self.y += self.speed * math.sin(self.yaw) * dt
