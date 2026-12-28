"""Per-throw table values and the B/A ratio row for the Compare tab."""
from engine.check_input import check_input
from engine.projectile import planet_gravity, range_m, peak_height, flight_time


def _ratio(b, a):
    """B divided by A; None when A is 0 so the UI shows a dash."""
    if a == 0:
        return None
    return b / a


def compare_table(speed, height, angle_a, planet_a, angle_b, planet_b):
    """Return the rows for two throws and the ratio row (B divided by A).

    Each throw uses its own planet's gravity. Raises ValueError for invalid
    speed, height or angles, or for an unknown planet.
    """
    s, a_a, h = check_input(speed, angle_a, height)
    _, a_b, _ = check_input(speed, angle_b, height)
    g_a = planet_gravity(planet_a)
    g_b = planet_gravity(planet_b)

    def row(name, g, ang):
        return {
            "planet": name,
            "g": g,
            "angle": ang,
            "range": range_m(s, ang, h, g=g),
            "max_height": peak_height(s, ang, h, g=g),
            "flight_time": flight_time(s, ang, h, g=g),
        }

    row_a = row(planet_a, g_a, a_a)
    row_b = row(planet_b, g_b, a_b)
    ratio = {
        "range": _ratio(row_b["range"], row_a["range"]),
        "max_height": _ratio(row_b["max_height"], row_a["max_height"]),
        "flight_time": _ratio(row_b["flight_time"], row_a["flight_time"]),
    }
    return [row_a, row_b], ratio
