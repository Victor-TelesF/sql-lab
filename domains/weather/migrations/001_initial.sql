CREATE SCHEMA weather;

CREATE TABLE weather.stations (
    station_id integer PRIMARY KEY CHECK (station_id > 0),
    station_code text NOT NULL UNIQUE CHECK (station_code ~ '^MET-[0-9]{3}$'),
    setting text NOT NULL CHECK (setting IN ('coast', 'interior', 'plateau', 'highland')),
    latitude_deg numeric(6,3) NOT NULL CHECK (latitude_deg BETWEEN -90 AND 90),
    longitude_deg numeric(6,3) NOT NULL CHECK (longitude_deg BETWEEN -180 AND 180),
    elevation_m integer NOT NULL CHECK (elevation_m BETWEEN 0 AND 3000)
);

CREATE TABLE weather.observations (
    station_id integer NOT NULL REFERENCES weather.stations,
    observed_at timestamptz NOT NULL CHECK (
        extract(epoch FROM observed_at - TIMESTAMPTZ '2023-01-01 03:00+00') % 7200 = 0
    ),
    temperature_c numeric(4,1) NOT NULL,
    relative_humidity_pct numeric(4,1) NOT NULL CHECK (relative_humidity_pct BETWEEN 0 AND 100),
    precipitation_mm numeric(4,1) CHECK (precipitation_mm BETWEEN 0 AND 150),
    quality text NOT NULL,
    PRIMARY KEY (station_id, observed_at),
    CHECK (
        (quality = 'ok' AND temperature_c BETWEEN -50 AND 60 AND precipitation_mm IS NOT NULL)
        OR (quality = 'rain_missing' AND temperature_c BETWEEN -50 AND 60 AND precipitation_mm IS NULL)
        OR (quality = 'temperature_error' AND temperature_c BETWEEN 90 AND 120 AND precipitation_mm IS NOT NULL)
    )
);
