"""Four days of idealized semidiurnal tide and rotary currents on synthetic transects."""
from math import atan2, cos, degrees, hypot, radians, sin

from .common import number, timestamp

VERSION = 1
SCALES = {
    "small": {"transects": 1, "days": 4},
    "medium": {"transects": 6, "days": 4},
    "large": {"transects": 40, "days": 4},
}
LOCATIONS = ("mouth", "channel", "inner")
# Each step advances the synthetic tide by one degree in two minutes.
LAG_STEPS = (0, 15, 35)
ELLIPTICITY = (1.0, 0.65, 0.35)


def points(seed, config):
    for transect in range(1, config["transects"] + 1):
        for position, location in enumerate(LOCATIONS):
            yield (3 * transect - 2 + position, transect, location,
                   round(-23 - 0.03 * transect, 4), round(-44 - 0.04 * position, 4),
                   (24, 16, 12)[position])


def cycles(seed, config):
    for point, transect, location, *_ in points(seed, config):
        position = LOCATIONS.index(location)
        phase = number(seed, "ocean-phase", transect, 360) + LAG_STEPS[position]
        amplitude = (1.05 + number(seed, "ocean-range", transect, 36) / 100) * (1 - 0.15 * position)
        speed = (0.8 + number(seed, "ocean-flow", transect, 31) / 100) * (1 - 0.12 * position)
        yield point, position, phase, amplitude, speed


def levels(seed, config):
    times = [timestamp(2 * step) for step in range(config["days"] * 720)]
    for point, _, phase, amplitude, _ in cycles(seed, config):
        cycle = [round(amplitude * cos(radians(step - phase)), 3) for step in range(360)]
        for step, instant in enumerate(times):
            yield point, instant, cycle[step % 360]


def currents(seed, config):
    times = [timestamp(2 * step) for step in range(config["days"] * 720)]
    for point, position, phase, _, speed in cycles(seed, config):
        for depth, delay, factor in ((2, 0, 1.0), (8, 5, 0.65)):
            cycle = []
            for step in range(360):
                angle = radians(step - phase - delay)
                east = speed * factor * ELLIPTICITY[position] * sin(angle)
                north = speed * factor * cos(angle)
                direction = round(degrees(atan2(east, north)) % 360, 2) % 360
                cycle.append((round(east, 4), round(north, 4), round(hypot(east, north), 4), direction))
            for step, instant in enumerate(times):
                yield point, depth, instant, *cycle[step % 360]


TABLES = {
    "points": (points, "point_id, transect, location, latitude_deg, longitude_deg, bottom_depth_m"),
    "levels": (levels, "point_id, observed_at, level_m"),
    "currents": (currents, "point_id, depth_m, observed_at, east_m_s, north_m_s, speed_m_s, direction_deg"),
}
