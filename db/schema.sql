-- PitWall Analytics: схема БД (сумісна з PostgreSQL 16 та SQLite 3)
DROP TABLE IF EXISTS race_weather;
DROP TABLE IF EXISTS constructor_standings;
DROP TABLE IF EXISTS driver_standings;
DROP TABLE IF EXISTS lap_times;
DROP TABLE IF EXISTS pit_stops;
DROP TABLE IF EXISTS qualifying;
DROP TABLE IF EXISTS results;
DROP TABLE IF EXISTS races;
DROP TABLE IF EXISTS status;
DROP TABLE IF EXISTS constructors;
DROP TABLE IF EXISTS drivers;
DROP TABLE IF EXISTS circuits;

CREATE TABLE circuits (
    circuit_id   INTEGER PRIMARY KEY,
    circuit_ref  VARCHAR(64)  NOT NULL,
    name         VARCHAR(128) NOT NULL,
    location     VARCHAR(64),
    country      VARCHAR(64),
    lat          DOUBLE PRECISION,
    lng          DOUBLE PRECISION,
    alt          INTEGER
);

CREATE TABLE drivers (
    driver_id    INTEGER PRIMARY KEY,
    driver_ref   VARCHAR(64) NOT NULL,
    number       INTEGER,
    code         VARCHAR(3),
    forename     VARCHAR(64) NOT NULL,
    surname      VARCHAR(64) NOT NULL,
    dob          DATE,
    nationality  VARCHAR(64)
);

CREATE TABLE constructors (
    constructor_id   INTEGER PRIMARY KEY,
    constructor_ref  VARCHAR(64)  NOT NULL,
    name             VARCHAR(128) NOT NULL,
    nationality      VARCHAR(64)
);

CREATE TABLE status (
    status_id  INTEGER PRIMARY KEY,
    status     VARCHAR(64) NOT NULL
);

CREATE TABLE races (
    race_id     INTEGER PRIMARY KEY,
    year        INTEGER NOT NULL,
    round       INTEGER NOT NULL,
    circuit_id  INTEGER NOT NULL REFERENCES circuits(circuit_id),
    name        VARCHAR(128) NOT NULL,
    race_date   DATE NOT NULL,
    race_time   VARCHAR(16),
    UNIQUE (year, round)
);

CREATE TABLE results (
    result_id          INTEGER PRIMARY KEY,
    race_id            INTEGER NOT NULL REFERENCES races(race_id),
    driver_id          INTEGER NOT NULL REFERENCES drivers(driver_id),
    constructor_id     INTEGER NOT NULL REFERENCES constructors(constructor_id),
    car_number         INTEGER,
    grid               INTEGER,           -- стартова позиція (0 = старт з піт-лейну)
    position           INTEGER,           -- фінішна позиція (NULL = не класифікований)
    position_order     INTEGER NOT NULL,  -- порядок у протоколі
    points             DOUBLE PRECISION NOT NULL,
    laps               INTEGER,
    milliseconds       BIGINT,            -- час гонки, мс
    fastest_lap        INTEGER,
    fastest_lap_rank   INTEGER,
    fastest_lap_time   VARCHAR(16),       -- 'm:ss.SSS'
    fastest_lap_speed  DOUBLE PRECISION,  -- км/год
    status_id          INTEGER NOT NULL REFERENCES status(status_id)
);

CREATE TABLE qualifying (
    qualify_id      INTEGER PRIMARY KEY,
    race_id         INTEGER NOT NULL REFERENCES races(race_id),
    driver_id       INTEGER NOT NULL REFERENCES drivers(driver_id),
    constructor_id  INTEGER NOT NULL REFERENCES constructors(constructor_id),
    position        INTEGER,
    q1              VARCHAR(16),
    q2              VARCHAR(16),
    q3              VARCHAR(16)
);

CREATE TABLE pit_stops (
    race_id       INTEGER NOT NULL REFERENCES races(race_id),
    driver_id     INTEGER NOT NULL REFERENCES drivers(driver_id),
    stop          INTEGER NOT NULL,
    lap           INTEGER NOT NULL,
    local_time    VARCHAR(16),
    milliseconds  INTEGER,             -- тривалість проїзду піт-лейну, мс
    PRIMARY KEY (race_id, driver_id, stop)
);

CREATE TABLE lap_times (
    race_id       INTEGER NOT NULL REFERENCES races(race_id),
    driver_id     INTEGER NOT NULL REFERENCES drivers(driver_id),
    lap           INTEGER NOT NULL,
    position      INTEGER,
    milliseconds  INTEGER,             -- час кола, мс
    PRIMARY KEY (race_id, driver_id, lap)
);

CREATE TABLE driver_standings (
    driver_standings_id  INTEGER PRIMARY KEY,
    race_id              INTEGER NOT NULL REFERENCES races(race_id),
    driver_id            INTEGER NOT NULL REFERENCES drivers(driver_id),
    points               DOUBLE PRECISION NOT NULL,
    position             INTEGER,
    wins                 INTEGER NOT NULL
);

CREATE TABLE constructor_standings (
    constructor_standings_id  INTEGER PRIMARY KEY,
    race_id                   INTEGER NOT NULL REFERENCES races(race_id),
    constructor_id            INTEGER NOT NULL REFERENCES constructors(constructor_id),
    points                    DOUBLE PRECISION NOT NULL,
    position                  INTEGER,
    wins                      INTEGER NOT NULL
);

CREATE TABLE race_weather (
    race_id           INTEGER PRIMARY KEY REFERENCES races(race_id),
    temp_max_c        DOUBLE PRECISION,
    temp_min_c        DOUBLE PRECISION,
    precipitation_mm  DOUBLE PRECISION,
    wind_max_kmh      DOUBLE PRECISION,
    source            VARCHAR(32) NOT NULL DEFAULT 'open-meteo'
);

CREATE INDEX ix_results_race    ON results(race_id);
CREATE INDEX ix_results_driver  ON results(driver_id);
CREATE INDEX ix_results_constr  ON results(constructor_id);
CREATE INDEX ix_races_year      ON races(year);
CREATE INDEX ix_pit_race        ON pit_stops(race_id);
CREATE INDEX ix_dstand_race     ON driver_standings(race_id);
