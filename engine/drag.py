"""Numerical quadratic-drag projectile (Explore tab only).

The closed-form engine in engine/projectile.py is the reference for k=0 and is
not changed. Here the ODE is integrated with scipy's RK45 so that air drag can
be added. Force per unit mass is -k*s*v with s = |v|, so drag grows with the
square of speed. Never imports Bokeh.
"""
import math

import numpy as np
from scipy.integrate import solve_ivp

from engine.check_input import check_input
from engine.projectile import flight_time, range_m, peak_height, G

K_MIN = 0.0
K_MAX = 0.05
N_PATH_POINTS = 300
RTOL = 1e-8
ATOL = 1e-10
# Relative tolerance used by predict_direction, matching the design.
PREDICT_RTOL = 1e-6


def validate_drag_k(k):
    """Return drag_k as a float in [0, 0.05]; raise ValueError otherwise."""
    try:
        v = float(k)
    except (TypeError, ValueError):
        raise ValueError(f"Air resistance must be a number, got {k!r}.")
    if not math.isfinite(v):
        raise ValueError(f"Air resistance must be finite, got {k!r}.")
    if not K_MIN <= v <= K_MAX:
        raise ValueError(f"Air resistance must be between 0 and {K_MAX:g} 1/m, got {v:g}.")
    return v


def _rhs(k):
    """Right-hand side of the drag ODE for state (x, y, vx, vy)."""
    def f(t, s):
        vx, vy = s[2], s[3]
        speed = math.hypot(vx, vy)
        return [vx, vy, -k * speed * vx, -G - k * speed * vy]
    return f


def _solve(v0, angle_deg, h0, k):
    """Integrate from launch to landing; return the solver result and ideal flight time."""
    theta = math.radians(angle_deg)
    vx0, vy0 = v0 * math.cos(theta), v0 * math.sin(theta)
    # Ideal flight time is only a scale for the time cap; a downward launch
    # from a raised start is still valid, so use a generous fallback.
    try:
        t_ideal = flight_time(v0, angle_deg, h0)
    except (ValueError, ZeroDivisionError):
        t_ideal = 0.0
    t_cap = 10.0 * t_ideal + 5.0

    def landing(t, s):
        return s[1]
    landing.terminal = True
    landing.direction = -1  # only a downward crossing of y=0, so a start at y=0 is ignored

    def apex(t, s):
        return s[3]
    apex.terminal = False
    apex.direction = 0

    sol = solve_ivp(_rhs(k), (0.0, t_cap), [0.0, h0, vx0, vy0],
                    method="RK45", rtol=RTOL, atol=ATOL,
                    events=[landing, apex], dense_output=True)
    if not sol.success:
        raise RuntimeError(f"Solver failed: {sol.message}")
    if len(sol.t_events[0]) == 0:
        raise RuntimeError("No landing found within the time cap; check the inputs.")
    return sol, t_ideal


def _apex_point(sol, h0):
    """Apex (x, y) from the apex event, or the start point when there is no upward phase."""
    if len(sol.t_events[1]) > 0 and sol.t_events[1][0] > 0.0:
        te = sol.t_events[1][0]
        s = sol.sol(te)
        return float(s[0]), float(s[1])
    # No apex (downward launch or h0 > 0 with a downward angle): report the start.
    return 0.0, float(h0)


def drag_trajectory(v0, angle_deg, h0, k):
    """Numerical trajectory with quadratic drag.

    Returns a dict with x, y (about N_PATH_POINTS samples), range_m,
    max_height_m, flight_time_s, apex_x, apex_y, landing_speed, mirror_x,
    mirror_y. The mirror is the ascent reflected about the apex x, for the
    mirror guide, sampled on the same ODE grid as the path so that with k=0
    it coincides with the descent. Raises ValueError on bad input,
    RuntimeError on no landing.
    """
    v0, angle_deg, h0 = check_input(v0, angle_deg, h0, allow_downward=True)[:3]
    k = validate_drag_k(k)
    sol, _t_ideal = _solve(v0, angle_deg, h0, k)
    te_land = sol.t_events[0][0]
    s_land = sol.sol(te_land)
    x_land, landing_speed = float(s_land[0]), math.hypot(s_land[2], s_land[3])
    ax, ay = _apex_point(sol, h0)

    t = np.linspace(0.0, te_land, N_PATH_POINTS)
    s = sol.sol(t)
    x, y = s[0].copy(), s[1].copy()
    # Pin the landing exactly onto the ground.
    x[-1], y[-1] = x_land, 0.0

    # Mirror guide: reflect the ascent about the apex x. Ascent samples are the
    # path points before the apex; the reflected x is evaluated on the path
    # grid so the mirror and descent share sampling exactly at k=0.
    if len(sol.t_events[1]) > 0 and sol.t_events[1][0] > 0.0:
        t_apex = sol.t_events[1][0]
        n_asc = max(2, int(np.sum(t <= t_apex)))
        mirror_x = 2.0 * ax - x[:n_asc][::-1]
        mirror_y = y[:n_asc][::-1]
    else:
        mirror_x = np.array([ax])
        mirror_y = np.array([ay])

    return {
        "x": x.tolist(),
        "y": y.tolist(),
        "range_m": x_land,
        "max_height_m": ay,
        "flight_time_s": te_land,
        "apex_x": ax,
        "apex_y": ay,
        "landing_speed": landing_speed,
        "mirror_x": mirror_x.tolist(),
        "mirror_y": mirror_y.tolist(),
    }


def readouts_with_and_without_air(v0, angle_deg, h0, k):
    """Range, maximum height and flight time with air, without air, and differences."""
    v0, angle_deg, h0 = check_input(v0, angle_deg, h0)[:3]
    k = validate_drag_k(k)
    traj = drag_trajectory(v0, angle_deg, h0, k)
    R0 = range_m(v0, angle_deg, h0)
    H0 = peak_height(v0, angle_deg, h0)
    T0 = flight_time(v0, angle_deg, h0)
    R1, H1, T1 = traj["range_m"], traj["max_height_m"], traj["flight_time_s"]
    return {
        "range_air": R1, "range_no_air": R0, "range_diff": R1 - R0,
        "height_air": H1, "height_no_air": H0, "height_diff": H1 - H0,
        "time_air": T1, "time_no_air": T0, "time_diff": T1 - T0,
    }


def predict_direction(v0, angle_deg, h0, k):
    """Direction of change with air for range, height and time: 'up', 'down' or 'same'.

    Compares with air against no air using a relative tolerance of 1e-6, so
    k=0 gives 'same' for every quantity.
    """
    r = readouts_with_and_without_air(v0, angle_deg, h0, k)
    out = {}
    for name in ("range", "height", "time"):
        a, b = r[f"{name}_air"], r[f"{name}_no_air"]
        tol = PREDICT_RTOL * max(abs(b), 1.0)
        if abs(a - b) <= tol:
            out[name] = "same"
        elif a > b:
            out[name] = "up"
        else:
            out[name] = "down"
    return out
