"""Synthetic, two-hour observations on a fixed UTC-03:00 study calendar."""
from datetime import date, datetime, time, timedelta, timezone
from math import cos, pi, tau
from typing import NamedTuple

from .common import number

START = date(2023, 1, 1)
END = date(2026, 1, 1)
LOCAL_TIME = timezone(timedelta(hours=-3))
HOURS = range(0, 24, 2)
HEAT_START = date(2025, 2, 10)
HEAT_END = date(2025, 2, 16)
PROBE_FAILURE = date(2025, 2, 12)
VERSION = 1
SCALES = {
    "small": {"stations": 4, "days": (END - START).days},
    "medium": {"stations": 16, "days": (END - START).days},
    "large": {"stations": 96, "days": (END - START).days},
}


class Site(NamedTuple):
    name: str
    latitude: float
    longitude: float
    elevation: int
    mean_temperature: float
    seasonal_amplitude: float
    daily_amplitude: float
    wet_bias: float
    heat_anomaly: float


SITES = (
    Site("coast", -25.480, -48.310, 15, 23.0, 3.1, 3.2, 0.12, 0),
    Site("interior", -23.410, -51.390, 300, 24.0, 4.2, 5.1, -0.08, 8.7),
    Site("plateau", -25.650, -50.210, 880, 20.7, 4.9, 4.4, 0, 7.2),
    Site("highland", -27.990, -49.710, 1450, 16.0, 5.6, 4.0, 0.05, 0),
)


def stations(seed, config):
    for index in range(config["stations"]):
        replicate, site_index = divmod(index, len(SITES))
        site = SITES[site_index]
        yield (
            index + 1, f"MET-{index + 1:03d}", site.name,
            round(site.latitude + 0.006 * replicate, 3),
            round(site.longitude - 0.009 * replicate, 3),
            site.elevation + 5 * replicate,
        )


def daily_phase(hour):
    if 6 <= hour <= 14:
        return -cos(pi * (hour - 6) / 8)
    return cos(pi * ((hour - 14) % 24) / 16)


def calendar(seed, days):
    for index in range(days):
        day = START + timedelta(days=index)
        year_length = (date(day.year + 1, 1, 1) - date(day.year, 1, 1)).days
        season = cos(tau * (day - date(day.year, 1, 20)).days / year_length)
        front = number(seed, "weather-front", index, 1000) / 1000
        air_mass = (number(seed, "weather-air-mass", index // 3, 41) - 20) / 10
        timestamps = tuple(datetime.combine(day, time(hour), LOCAL_TIME).isoformat() for hour in HOURS)
        yield index, day, season, front, air_mass, timestamps


def observations(seed, config):
    days = tuple(calendar(seed, config["days"]))
    phases = tuple(map(daily_phase, HOURS))
    for station_id in range(1, config["stations"] + 1):
        site = SITES[(station_id - 1) % len(SITES)]
        local_offset = (number(seed, "weather-local-offset", station_id, 17) - 8) / 10
        for index, day, season, front, air_mass, timestamps in days:
            key = f"{station_id}:{index}"
            heat = site.heat_anomaly if HEAT_START <= day <= HEAT_END else 0
            # Shared weather on most days, with occasional localized rain.
            rain_draw = front / 0.84 if front < 0.84 else number(seed, "weather-local-front", key, 1000) / 1000
            wet_day = rain_draw < 0.40 + 0.20 * season + site.wet_bias and heat == 0
            rain_start = 3 + number(seed, "weather-rain-start", key, 6)
            rain_end = rain_start + 2 + number(seed, "weather-rain-length", key, 3)
            moisture = (number(seed, "weather-moisture", key, 81) - 40) / 10

            for slot, (hour, phase, observed_at) in enumerate(zip(HOURS, phases, timestamps)):
                if hour == 0 and index % 41 == station_id % 41:
                    continue

                rain = wet_day and rain_start <= slot < rain_end
                slot_key = f"{key}:{slot}"
                precipitation = round(1 + (season + 1) + number(seed, "weather-rain", slot_key, 101) / 10, 1) if rain else 0
                jitter = (number(seed, "weather-temperature", slot_key, 15) - 7) / 10
                temperature = (
                    site.mean_temperature + local_offset + site.seasonal_amplitude * season
                    + site.daily_amplitude * phase + air_mass + heat + jitter - 1.4 * rain
                )
                humidity = 76 + 38 * site.wet_bias + 3 * season + moisture + 16 * rain
                humidity -= 1.85 * (temperature - site.mean_temperature)
                humidity = round(min(99, max(15, humidity)), 1)
                quality = "ok"
                if hour == 8 and index % 37 == station_id % 37:
                    quality, precipitation = "rain_missing", None
                elif hour == 2 and (index % 47 == station_id % 47 or (station_id == 2 and day == PROBE_FAILURE)):
                    quality, temperature = "temperature_error", 96 + number(seed, "weather-bad-probe", slot_key, 61) / 10

                yield station_id, observed_at, round(temperature, 1), humidity, precipitation, quality


TABLES = {
    "stations": (stations, "station_id, station_code, setting, latitude_deg, longitude_deg, elevation_m"),
    "observations": (observations, "station_id, observed_at, temperature_c, relative_humidity_pct, precipitation_mm, quality"),
}
