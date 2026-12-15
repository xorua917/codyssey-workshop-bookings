"""Reproduce the SQLite lab from the SQL files using the standard library."""

import argparse
from contextlib import closing
import csv
import io
from pathlib import Path
import sqlite3


ROOT = Path(__file__).resolve().parent

CONSTRAINT_PROBES = (
    ("PRIMARY KEY", "INSERT INTO learners VALUES (1, '시험 회원', 'pk-probe@example.invalid');"),
    ("FOREIGN KEY", "INSERT INTO bookings VALUES (390, 999, 201, 1, 32000, 'pending');"),
    ("NOT NULL", "INSERT INTO learners VALUES (91, NULL, 'required-probe@example.invalid');"),
    ("UNIQUE", "INSERT INTO learners VALUES (92, '시험 회원', 'member01@example.invalid');"),
)

INDEX_SQL = "CREATE INDEX idx_bookings_seat_count ON bookings (seat_count DESC);"

EXISTS_SQL = """\
SELECT w.workshop_id, w.title
FROM workshops AS w
WHERE EXISTS (
    SELECT 1
    FROM sessions AS s
    WHERE s.workshop_id = w.workshop_id
      AND s.starts_at >= '2026-12-01 00:00' AND s.starts_at < '2027-01-01 00:00'
)
ORDER BY w.workshop_id;"""


def load(db):
    """Load the production schema and sample in order on an empty SQLite database."""
    for name in ("schema.sql", "sample_data.sql"):
        db.executescript((ROOT / name).read_text(encoding="utf-8"))
    if db.execute("PRAGMA foreign_keys").fetchone() != (1,):
        raise RuntimeError("외래 키 검사가 활성화되지 않았습니다.")


def statements():
    """Read the ten statements in queries.sql without treating result comments as SQL."""
    current = []
    for line in (ROOT / "queries.sql").read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("--"):
            continue
        current.append(line)
        sql = "\n".join(current)
        if sqlite3.complete_statement(sql):
            yield sql
            current.clear()
    if current:
        raise ValueError("queries.sql에 세미콜론으로 끝나지 않은 SQL 문이 있습니다.")


def fetch(db, sql):
    cursor = db.execute(sql)
    return tuple(column[0] for column in cursor.description), cursor.fetchall()


def table_text(result):
    columns, rows = result
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter="|", lineterminator="\n")
    writer.writerow(columns)
    writer.writerows(tuple("NULL" if value is None else value for value in row) for row in rows)
    return buffer.getvalue() + f"rows={len(rows)}"


def query_results(db):
    """Exercise both writes inside a transaction so the same examples can be rerun."""
    db.execute("BEGIN")
    try:
        return [fetch(db, sql) for sql in statements()]
    finally:
        db.rollback()


def normalization(db):
    """Compare the same email update in repeated rows and in a separate parent row."""
    db.executescript("""
        CREATE TEMP TABLE flat_bookings (
            booking_id INTEGER PRIMARY KEY, learner_id INTEGER NOT NULL,
            session_id INTEGER NOT NULL, contact_email TEXT NOT NULL
        );
        INSERT INTO flat_bookings
        SELECT b.booking_id, b.learner_id, b.session_id, l.contact_email
        FROM bookings AS b INNER JOIN learners AS l ON l.learner_id = b.learner_id
        WHERE b.learner_id = 1;
    """)
    flat = "SELECT booking_id, session_id, contact_email FROM flat_bookings ORDER BY booking_id;"
    initial = fetch(db, flat)
    db.execute("UPDATE flat_bookings SET contact_email = 'updated01@example.invalid' WHERE booking_id = 304;")
    inconsistent = fetch(db, flat)
    db.executescript("""
        CREATE TEMP TABLE split_learners (
            learner_id INTEGER PRIMARY KEY, contact_email TEXT NOT NULL UNIQUE
        );
        CREATE TEMP TABLE split_bookings (
            booking_id INTEGER PRIMARY KEY,
            learner_id INTEGER NOT NULL REFERENCES split_learners (learner_id),
            session_id INTEGER NOT NULL
        );
        INSERT INTO split_learners
        SELECT learner_id, contact_email FROM learners WHERE learner_id = 1;
        INSERT INTO split_bookings
        SELECT booking_id, learner_id, session_id FROM flat_bookings;
        UPDATE split_learners SET contact_email = 'updated01@example.invalid' WHERE learner_id = 1;
    """)
    normalized = fetch(db, """
        SELECT b.booking_id, b.session_id, l.contact_email
        FROM split_bookings AS b INNER JOIN split_learners AS l ON l.learner_id = b.learner_id
        ORDER BY b.booking_id;
    """)
    return initial, inconsistent, normalized


def rejected_inputs(db):
    """Keep the real SQLite exception message for each invalid insert."""
    rejected = []
    for name, sql in CONSTRAINT_PROBES:
        try:
            db.execute(sql)
        except sqlite3.IntegrityError as error:
            rejected.append((name, str(error)))
        else:
            db.rollback()
            raise RuntimeError(f"{name} 예제가 잘못된 입력을 허용했습니다.")
    db.rollback()
    return rejected


def counts(db):
    return fetch(db, """
        SELECT 'learners' AS table_name, COUNT(*) AS row_count FROM learners
        UNION ALL SELECT 'workshops', COUNT(*) FROM workshops
        UNION ALL SELECT 'sessions', COUNT(*) FROM sessions
        UNION ALL SELECT 'bookings', COUNT(*) FROM bookings;
    """)


def index_comparison(db, sql):
    """Use the exact same query on the same data, adding only the experiment's index."""
    # SQLite's EXPLAIN QUERY PLAN shows how the engine reaches each result.
    before = (fetch(db, "EXPLAIN QUERY PLAN " + sql), fetch(db, sql))
    db.execute("SAVEPOINT index_trial")
    try:
        db.execute(INDEX_SQL)
        after = (fetch(db, "EXPLAIN QUERY PLAN " + sql), fetch(db, sql))
    finally:
        db.execute("ROLLBACK TO index_trial")
        db.execute("RELEASE index_trial")
    return before, after


def observation_sections(db, foreign_keys_before):
    initial, inconsistent, normalized = normalization(db)
    foreign_keys_after, = db.execute("PRAGMA foreign_keys").fetchone()
    yield "row-counts", table_text(counts(db))
    yield "flat-before", table_text(initial)
    yield "flat-after", table_text(inconsistent)
    yield "normalized-after", table_text(normalized)
    yield "foreign-keys", f"foreign_keys before={foreign_keys_before}\nforeign_keys after={foreign_keys_after}"
    for (label, sql), (_, message) in zip(CONSTRAINT_PROBES, rejected_inputs(db)):
        yield label, f"{sql}\n{message}"


def bonus_sections(db):
    queries = list(statements())
    before, after = index_comparison(db, queries[1])
    for label, (plan, result) in (("without-index", before), ("with-index", after)):
        yield label, f"{table_text(plan)}\n\n{table_text(result)}"
    yield "join", table_text(fetch(db, queries[3]))
    yield "exists", table_text(fetch(db, EXISTS_SQL))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", nargs="?", choices=("queries", "observations", "bonuses"), default="queries")
    args = parser.parse_args()
    if sqlite3.sqlite_version_info < (3, 37, 0):
        parser.error(f"SQLite 3.37 이상이 필요합니다. 현재 {sqlite3.sqlite_version}")

    with closing(sqlite3.connect(":memory:")) as db:
        foreign_keys_before, = db.execute("PRAGMA foreign_keys").fetchone()
        load(db)
        if args.mode == "queries":
            sections = ((f"Q{i:02d}", table_text(result)) for i, result in enumerate(query_results(db), 1))
        elif args.mode == "observations":
            sections = observation_sections(db, foreign_keys_before)
        else:
            sections = bonus_sections(db)
        for label, text in sections:
            print(f"[{label}]\n{text}\n")


if __name__ == "__main__":
    main()
