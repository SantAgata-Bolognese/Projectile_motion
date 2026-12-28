"""Closed-form ideal projectile kinematics (flat ground at y=0, no drag).

Never imports Bokeh. The default gravity is g = 9.8 m/s^2; every function
accepts an optional g so the Compare tab can use Moon and Mars values.
"""
import math

import numpy as np

from engine.check_input import check_input

G = 9.8
SWEEP_STEP_DEG = 0.5

# Surface gravity per planet, m/s^2. Moon and Mars are standard approximations.
PLANET_G = {"Earth": 9.8, "Moon": 1.62, "Mars": 3.71}


def planet_gravity(name):
    """Return g for a planet name, or raise ValueError with a readable message."""
    if not isinstance(name, str) or name not in PLANET_G:
        raise ValueError(f"Planet must be one of Earth, Moon, Mars; got {name!r}.")
    return PLANET_G[name]


def _components(speed, angle_deg):
    """Return (vx, vy) for a launch speed and angle in degrees."""
    theta = math.radians(angle_deg)
    return speed * math.cos(theta), speed * math.sin(theta)


def flight_time(speed, angle_deg, height, g=G):
    """Time until landing on y=0: T = (vy + sqrt(vy^2 + 2 g h)) / g.

    The square root form stays valid at h=0, where it reduces to 2 vy / g.
    A zero-speed or zero-angle launch from h=0 returns 0 so no division
    by zero occurs.
    """
    _, vy = _components(speed, angle_deg)
    disc = vy * vy + 2.0 * g * height
    if disc <= 0.0:
        return 0.0
    return (vy + math.sqrt(disc)) / g


def range_m(speed, angle_deg, height, g=G):
    """Horizontal range R = vx * T in metres."""
    vx, _ = _components(speed, angle_deg)
    return vx * flight_time(speed, angle_deg, height, g=g)


def peak_height(speed, angle_deg, height, g=G):
    """Maximum height H = h + vy^2 / (2 g) in metres."""
    _, vy = _components(speed, angle_deg)
    return height + max(vy, 0.0) ** 2 / (2.0 * g)


def apex_time(speed, angle_deg, g=G):
    """Time to reach the highest point, vy / g, floored at 0."""
    _, vy = _components(speed, angle_deg)
    return max(vy, 0.0) / g


def trajectory(speed, angle_deg, height, n=200, g=G):
    """Sample the path from launch to landing.

    Returns (t, x, y) with t strictly increasing from 0 to T. For a
    degenerate path (flight time 0) the arrays have a single point.
    """
    T = flight_time(speed, angle_deg, height, g=g)
    vx, vy = _components(speed, angle_deg)
    if T <= 0.0:
        t = np.zeros(1)
    else:
        t = np.linspace(0.0, T, n)
    x = vx * t
    y = height + vy * t - 0.5 * g * t * t
    # Pin the landing point exactly onto the ground to avoid round-off.
    if T > 0.0:
        y[-1] = 0.0
    return t, x, y


def velocity_at(speed, angle_deg, t, g=G):
    """Velocity components at times t: vx constant, vy = v sin(theta) - g t."""
    t = np.asarray(t, dtype=float)
    vx, vy0 = _components(speed, angle_deg)
    return np.full_like(t, vx), vy0 - g * t


def equal_time_dots(speed, angle_deg, height, dt, g=G):
    """Positions at t = k*dt up to the flight time.

    The landing point is included when it falls exactly on a step or when
    the path ends between steps (it is then appended as the final dot).
    Returns (t, x, y) arrays.
    """
    T = flight_time(speed, angle_deg, height, g=g)
    vx, vy0 = _components(speed, angle_deg)
    if T <= 0.0:
        return np.zeros(1), np.zeros(1), np.zeros(1)
    k_max = int(math.floor(T / dt + 1e-12))
    t = np.arange(0, k_max + 1) * dt
    if t[-1] < T - 1e-12:
        t = np.append(t, T)
    else:
        t[-1] = min(t[-1], T)
    x = vx * t
    y = height + vy0 * t - 0.5 * g * t * t
    y[-1] = 0.0 if abs(t[-1] - T) < 1e-12 else y[-1]
    return t, x, y


def range_sweep(speed, height, step_deg=SWEEP_STEP_DEG, g=G):
    """Range against launch angle on a fixed grid from 0 to 90 degrees."""
    angles = np.round(np.arange(0.0, 90.0 + 1e-9, step_deg), 10)
    ranges = np.array([range_m(speed, a, height, g=g) for a in angles])
    return angles, ranges


def best_angle(speed, height, g=G):
    """Best launch angle in degrees, refined analytically.

    The analytic maximiser of range from height h is
    atan(v / sqrt(v^2 + 2 g h)); it equals 45 degrees only when h = 0.
    """
    return math.degrees(math.atan(speed / math.sqrt(speed * speed + 2.0 * g * height)))


class Engine:
    """Thin wrapper exposing the module functions to the tabs. Holds no state."""

    G = G
    SWEEP_STEP_DEG = SWEEP_STEP_DEG
    PLANET_G = PLANET_G

    check_input = staticmethod(check_input)
    planet_gravity = staticmethod(planet_gravity)
    flight_time = staticmethod(flight_time)
    range_m = staticmethod(range_m)
    peak_height = staticmethod(peak_height)
    apex_time = staticmethod(apex_time)
    trajectory = staticmethod(trajectory)
    velocity_at = staticmethod(velocity_at)
    equal_time_dots = staticmethod(equal_time_dots)
    range_sweep = staticmethod(range_sweep)
    best_angle = staticmethod(best_angle)
