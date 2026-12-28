"""Input validation shared by both tabs."""
import math


def _finite(name, value):
    """Convert to float and reject non-numeric or non-finite values."""
    try:
        v = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be a number, got {value!r}.")
    if not math.isfinite(v):
        raise ValueError(f"{name} must be finite, got {value!r}.")
    return v


def check_input(speed, angle_deg, height, time_step=None, allow_downward=False):
    """Validate raw widget values and return floats.

    Speed must be in (0, 30]; angle in [0, 90] degrees (or [-90, 90] when
    allow_downward is True, used by the drag integrator for a downward launch
    from a raised start); height in [0, 20] m; time_step, when given, in
    [0.1, 1.0] s. Raises ValueError with a readable message otherwise.
    """
    s = _finite("Launch speed", speed)
    a = _finite("Launch angle", angle_deg)
    h = _finite("Starting height", height)
    if not 0.0 < s <= 30.0:
        raise ValueError(f"Launch speed must be above 0 and at most 30 m/s, got {s:g}.")
    lo = -90.0 if allow_downward else 0.0
    if not lo <= a <= 90.0:
        raise ValueError(f"Launch angle must be between {lo:g} and 90 degrees, got {a:g}.")
    if not 0.0 <= h <= 20.0:
        raise ValueError(f"Starting height must be between 0 and 20 m, got {h:g}.")
    if time_step is None:
        return s, a, h
    dt = _finite("Time step", time_step)
    if not 0.1 <= dt <= 1.0:
        raise ValueError(f"Time step must be between 0.1 and 1.0 s, got {dt:g}.")
    return s, a, h, dt
