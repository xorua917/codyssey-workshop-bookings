-- SQLite: foreign_keys is set per connection, before BEGIN.
-- STRICT (SQLite 3.37+) enforces the declared storage types.
PRAGMA foreign_keys = ON;

BEGIN;

CREATE TABLE learners (
    learner_id    INTEGER PRIMARY KEY,
    display_name  TEXT NOT NULL CHECK (length(trim(display_name)) > 0),
    contact_email TEXT NOT NULL UNIQUE
) STRICT;

CREATE TABLE workshops (
    workshop_id  INTEGER PRIMARY KEY,
    workshop_code TEXT NOT NULL UNIQUE,
    title        TEXT NOT NULL,
    category     TEXT NOT NULL,
    base_fee_krw INTEGER NOT NULL CHECK (base_fee_krw >= 0)
) STRICT;

CREATE TABLE sessions (
    session_id  INTEGER PRIMARY KEY,
    workshop_id INTEGER NOT NULL REFERENCES workshops (workshop_id) ON DELETE RESTRICT,
    -- SQLite stores local workshop dates as canonical ISO text for ordering and ranges.
    starts_at   TEXT NOT NULL CHECK (
        strftime('%Y-%m-%d %H:%M', starts_at, '+0 days') IS NOT NULL
        AND strftime('%Y-%m-%d %H:%M', starts_at, '+0 days') = starts_at
    ),
    seat_limit  INTEGER NOT NULL CHECK (seat_limit > 0),
    UNIQUE (workshop_id, starts_at)
) STRICT;

CREATE TABLE bookings (
    booking_id    INTEGER PRIMARY KEY,
    learner_id    INTEGER NOT NULL REFERENCES learners (learner_id) ON DELETE RESTRICT,
    session_id    INTEGER NOT NULL REFERENCES sessions (session_id) ON DELETE RESTRICT,
    seat_count    INTEGER NOT NULL CHECK (seat_count > 0),
    unit_fee_krw  INTEGER NOT NULL CHECK (unit_fee_krw >= 0),
    booking_state TEXT NOT NULL CHECK (booking_state IN ('confirmed', 'pending', 'cancelled')),
    UNIQUE (learner_id, session_id)
) STRICT;

COMMIT;
