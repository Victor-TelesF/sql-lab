CREATE SCHEMA ocean;

CREATE TABLE ocean.points (
    point_id integer PRIMARY KEY CHECK (point_id > 0),
    transect integer NOT NULL CHECK (transect > 0),
    location text NOT NULL CHECK (location IN ('mouth', 'channel', 'inner')),
    latitude_deg numeric(7,4) NOT NULL CHECK (latitude_deg BETWEEN -90 AND 90),
    longitude_deg numeric(7,4) NOT NULL CHECK (longitude_deg BETWEEN -180 AND 180),
    bottom_depth_m numeric(4,1) NOT NULL CHECK (bottom_depth_m > 8)
);

CREATE TABLE ocean.levels (
    point_id integer NOT NULL REFERENCES ocean.points,
    observed_at timestamptz NOT NULL CHECK (mod(extract(epoch FROM observed_at), 120) = 0),
    level_m numeric(5,3) NOT NULL CHECK (level_m BETWEEN -3 AND 3),
    PRIMARY KEY (point_id, observed_at)
);

CREATE TABLE ocean.currents (
    point_id integer NOT NULL REFERENCES ocean.points,
    depth_m smallint NOT NULL CHECK (depth_m IN (2, 8)),
    observed_at timestamptz NOT NULL CHECK (mod(extract(epoch FROM observed_at), 120) = 0),
    east_m_s numeric(6,4) NOT NULL CHECK (east_m_s BETWEEN -2 AND 2),
    north_m_s numeric(6,4) NOT NULL CHECK (north_m_s BETWEEN -2 AND 2),
    speed_m_s numeric(6,4) NOT NULL CHECK (speed_m_s > 0 AND speed_m_s <= 2),
    direction_deg numeric(5,2) NOT NULL CHECK (direction_deg >= 0 AND direction_deg < 360),
    PRIMARY KEY (point_id, depth_m, observed_at)
);
