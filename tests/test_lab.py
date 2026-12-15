from contextlib import closing
from pathlib import Path
import re
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree

from run_lab import (
    EXISTS_SQL, ROOT, bonus_sections, counts, fetch, index_comparison, load, normalization,
    observation_sections, query_results, rejected_inputs, statements, table_text,
)


def blocks(name):
    return dict(re.findall(
        r"^<!-- result:([^\n]+):start -->\n\n```text\n(.*?)\n```\n\n<!-- result:\1:end -->$",
        (ROOT / name).read_text(encoding="utf-8"), flags=re.MULTILINE | re.DOTALL,
    ))


class LabTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.foreign_keys_before, = self.db.execute("PRAGMA foreign_keys").fetchone()
        load(self.db)

    def test_schema_and_seed_create_a_persistent_database(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "workshop.db"
            with closing(sqlite3.connect(path)) as db:
                load(db)
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(counts(db)[1], [("learners", 10), ("workshops", 10), ("sessions", 12), ("bookings", 18)])
                self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_erd_covers_schema_columns_and_foreign_keys(self):
        svg = ElementTree.parse(ROOT / "erd.svg").getroot()
        labels = [element.text for element in svg.iter("{http://www.w3.org/2000/svg}text")]
        relationships = set()
        for table in ("learners", "workshops", "sessions", "bookings"):
            with self.subTest(table=table):
                self.assertIn(table, labels)
                columns = self.db.execute(f"PRAGMA table_info({table})").fetchall()
                self.assertTrue(all(column[1] in labels for column in columns))
                self.assertEqual([column[1] for column in columns if column[5]], [table[:-1] + "_id"])
                relationships.update((table, row[3], row[2], row[4]) for row in self.db.execute(f"PRAGMA foreign_key_list({table})"))
        self.assertEqual(relationships, {
            ("sessions", "workshop_id", "workshops", "workshop_id"),
            ("bookings", "learner_id", "learners", "learner_id"),
            ("bookings", "session_id", "sessions", "session_id"),
        })
        self.assertEqual(labels.count("0..N"), len(relationships))

    def test_parents_without_children_and_distinct_prices(self):
        self.assertIsNone(self.db.execute("SELECT 1 FROM bookings WHERE learner_id = 10 OR session_id = 212").fetchone())
        self.assertIsNone(self.db.execute("SELECT 1 FROM sessions WHERE workshop_id = 110").fetchone())
        self.assertEqual(self.db.execute("SELECT base_fee_krw FROM workshops WHERE workshop_id = 101").fetchone(), (32000,))
        self.assertEqual(self.db.execute("SELECT unit_fee_krw FROM bookings WHERE booking_id = 301").fetchone(), (30000,))

    def test_four_constraint_errors_and_no_partial_rows(self):
        self.assertEqual(self.db.execute("PRAGMA foreign_keys").fetchone(), (1,))
        self.assertEqual(rejected_inputs(self.db), [
            ("PRIMARY KEY", "UNIQUE constraint failed: learners.learner_id"),
            ("FOREIGN KEY", "FOREIGN KEY constraint failed"),
            ("NOT NULL", "NOT NULL constraint failed: learners.display_name"),
            ("UNIQUE", "UNIQUE constraint failed: learners.contact_email"),
        ])
        self.assertEqual(dict(counts(self.db)[1]), {"learners": 10, "workshops": 10, "sessions": 12, "bookings": 18})

    def test_check_constraints_and_parent_delete(self):
        for sql in (
            "UPDATE bookings SET seat_count = -1 WHERE booking_id = 301",
            "UPDATE bookings SET seat_count = 'many' WHERE booking_id = 301",
            "UPDATE bookings SET booking_state = 'unknown' WHERE booking_id = 301",
            "UPDATE sessions SET starts_at = '2026-02-30 14:00' WHERE session_id = 201",
            "DELETE FROM learners WHERE learner_id = 1",
        ):
            with self.subTest(sql=sql), self.assertRaises(sqlite3.IntegrityError):
                self.db.execute(sql)

    def test_normalization_resolves_the_same_update(self):
        initial, inconsistent, normalized = (rows for _, rows in normalization(self.db))
        self.assertEqual([row[0] for row in initial], [301, 304, 308])
        self.assertEqual([row[:2] for row in initial], [row[:2] for row in normalized])
        self.assertEqual({row[2] for row in initial}, {"member01@example.invalid"})
        self.assertEqual([row[0] for row in inconsistent if row[2] == "updated01@example.invalid"], [304])
        self.assertEqual({row[2] for row in normalized}, {"updated01@example.invalid"})

    def test_ten_queries_and_business_results(self):
        sql = list(statements())
        self.assertEqual(len(sql), 10)
        self.assertTrue(all(query.startswith("SELECT") for query in sql[:8]))
        self.assertTrue(sql[-2].startswith("UPDATE"))
        self.assertTrue(sql[-1].startswith("DELETE"))
        results = [rows for _, rows in query_results(self.db)]
        self.assertEqual([len(rows) for rows in results], [4, 3, 16, 7, 18, 12, 9, 6, 1, 1])
        self.assertEqual([row[0] for row in results[0]], [201, 202, 203, 204])
        self.assertEqual(results[4][-2:], [(211, None, None), (212, None, None)])
        self.assertEqual(results[5][0], (201, 2, 3, 3))
        self.assertEqual(results[6][0], (105, "천연색 손수건", 162000))
        self.assertEqual([row[0] for row in results[7]], [212, 206, 209, 202, 204, 211])
        self.assertEqual(results[8], [(316, 209, 2, "confirmed")])
        self.assertEqual(results[9], [(318, 211, "cancelled")])

    def test_writes_take_effect_and_lab_returns_to_initial_state(self):
        sql = list(statements())
        self.db.execute("BEGIN")
        fetch(self.db, sql[8])
        fetch(self.db, sql[9])
        self.assertEqual(self.db.execute("SELECT booking_state FROM bookings WHERE booking_id = 316").fetchone(), ("confirmed",))
        self.assertIsNone(self.db.execute("SELECT booking_id FROM bookings WHERE booking_id = 318").fetchone())
        self.assertEqual(fetch(self.db, sql[5])[1][8], (209, 2, 4, 6))
        self.db.rollback()
        self.assertEqual(query_results(self.db), query_results(self.db))
        self.assertEqual(self.db.execute("SELECT booking_state FROM bookings WHERE booking_id = 316").fetchone(), ("pending",))
        self.assertIsNotNone(self.db.execute("SELECT booking_id FROM bookings WHERE booking_id = 318").fetchone())

    def test_non_key_index_changes_plan_with_same_results(self):
        before, after = index_comparison(self.db, list(statements())[1])
        self.assertEqual(before[1], after[1])
        self.assertTrue(any("SCAN bookings" in row[3] for row in before[0][1]))
        self.assertTrue(any("SEARCH bookings USING INDEX idx_bookings_seat_count" in row[3] for row in after[0][1]))
        self.assertIsNone(self.db.execute("SELECT name FROM sqlite_schema WHERE name = 'idx_bookings_seat_count'").fetchone())

    def test_join_and_exists_give_identical_ordered_results(self):
        sql = list(statements())[3]
        self.assertEqual(fetch(self.db, sql), fetch(self.db, EXISTS_SQL))
        self.assertEqual(len(fetch(self.db, sql)[1]), 7)

    def test_sql_and_markdown_query_results_match_execution(self):
        actual = {f"Q{number:02d}": table_text(result) for number, result in enumerate(query_results(self.db), 1)}
        sql = (ROOT / "queries.sql").read_text(encoding="utf-8")
        sql_blocks = re.findall(r"^-- result:(Q\d{2}):start\n(.*?)\n-- result:\1:end$", sql, flags=re.MULTILINE | re.DOTALL)
        comments = {key: "\n".join(line.removeprefix("-- ") for line in lines.splitlines()) for key, lines in sql_blocks}
        self.assertEqual(actual, comments)
        self.assertEqual(actual, blocks("results.md"))

    def test_observations_and_bonus_snapshots_match_execution(self):
        actual = dict(observation_sections(self.db, self.foreign_keys_before))
        documented = blocks("observations.md")
        # The compiled default can vary, so compare the enabled state across builds.
        self.assertTrue(documented.pop("foreign-keys").endswith("foreign_keys after=1"))
        self.assertTrue(actual.pop("foreign-keys").endswith("foreign_keys after=1"))
        self.assertEqual(actual, documented)
        bonus = dict(bonus_sections(self.db))
        published = blocks("bonuses.md")
        self.assertEqual(published["join"], bonus["join"])
        self.assertEqual(published["exists"], bonus["exists"])
        for key in ("without-index", "with-index"):
            self.assertEqual(published[key].split("\n\n", 1)[1], bonus[key].split("\n\n", 1)[1])


if __name__ == "__main__":
    unittest.main()
