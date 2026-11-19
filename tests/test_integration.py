"""End-to-end tests of every page and form against a real PostgreSQL.

Each test loads sql/schema.sql and sql/insert_data.sql into a throwaway
schema, runs the Flask app on it, and drops the schema afterwards. Point
these variables at a database you can create schemas in, such as a local
PostgreSQL; never at the class server:

    TEST_DB_USER, TEST_DB_PASSWORD, TEST_DB_HOST, TEST_DB_PORT, TEST_DB_NAME

The tests are skipped when TEST_DB_USER is not set.
"""

import os
import unittest
from pathlib import Path
from unittest.mock import patch

from sqlalchemy import URL, create_engine, text

import player_routes
import server

SQL_DIR = Path(__file__).resolve().parent.parent / "sql"
SCHEMA = "w4111_integration_test"


@unittest.skipUnless(os.environ.get("TEST_DB_USER"), "TEST_DB_USER is not set")
class IntegrationTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        settings = dict(
            DB_USER=os.environ["TEST_DB_USER"],
            DB_PASSWORD=os.environ.get("TEST_DB_PASSWORD", ""),
            DB_HOST=os.environ.get("TEST_DB_HOST", "127.0.0.1"),
            DB_PORT=os.environ.get("TEST_DB_PORT", "5432"),
            DB_NAME=os.environ.get("TEST_DB_NAME", "postgres"),
            DB_SCHEMA=SCHEMA,
        )
        cls.environment = patch.dict(os.environ, settings)
        cls.environment.start()
        cls.admin = create_engine(URL.create(
            "postgresql+psycopg2",
            username=settings["DB_USER"],
            password=settings["DB_PASSWORD"],
            host=settings["DB_HOST"],
            port=int(settings["DB_PORT"]),
            database=settings["DB_NAME"],
        ))

    @classmethod
    def tearDownClass(cls):
        with cls.admin.begin() as conn:
            conn.execute(text(f"DROP SCHEMA IF EXISTS {SCHEMA} CASCADE"))
        cls.admin.dispose()
        server.get_engine.cache_clear()
        cls.environment.stop()

    def setUp(self):
        with self.admin.begin() as conn:
            conn.execute(text(f"DROP SCHEMA IF EXISTS {SCHEMA} CASCADE"))
            conn.execute(text(f"CREATE SCHEMA {SCHEMA}"))
            conn.execute(text(f"SET search_path TO {SCHEMA}"))
            conn.exec_driver_sql((SQL_DIR / "schema.sql").read_text())
            conn.exec_driver_sql((SQL_DIR / "insert_data.sql").read_text())
        server.get_engine.cache_clear()
        player_routes._stat_has_team_column = None
        self.client = server.app.test_client()

    def tearDown(self):
        server.get_engine().dispose()

    # helpers

    def sql(self, query, **params):
        with self.admin.connect() as conn:
            conn.execute(text(f"SET search_path TO {SCHEMA}"))
            return conn.execute(text(query), params).scalar()

    def page(self, path, status=200):
        response = self.client.get(path)
        self.assertEqual(response.status_code, status, path)
        return response.get_data(as_text=True)

    def post(self, path, **form):
        return self.client.post(path, data=form)

    def notice_of(self, response):
        self.assertEqual(response.status_code, 302)
        return response.location.split("notice=")[-1]

    # every page

    def test_every_page_loads(self):
        for path in [
            "/players", "/players/1", "/players/1/snapshot?season=2026&week=6",
            "/players/compare?player_id=1&player_id=4", "/teams", "/teams/1",
            "/games", "/games/3", "/stats", "/stats?mode=weekly_top",
            "/leagues", "/managers", "/rosters", "/rosters/1",
            "/rosters/rankings", "/rosters/1/snapshots", "/snapshots/1",
            "/rosters/create", "/db-check",
        ]:
            with self.subTest(path=path):
                self.page(path)
        for path in ["/players/999", "/teams/999", "/games/999", "/rosters/999", "/snapshots/999"]:
            with self.subTest(path=path):
                self.assertIn("Page not found", self.page(path, 404))

    def test_hostile_query_strings_never_crash(self):
        for path in [
            "/players?q=%25", "/players?q=_", "/players?q=%27%3B+DROP+TABLE+player%3B+--",
            "/players?team_id=abc&season=xyz&week_from=99&week_to=-5&sort=1;drop",
            "/players?season=99999999999999999999&team_id=99999999999999999999",
            "/players/compare?player_id=x&player_id=99999999999999999999",
            "/stats?mode=bogus&top_n=999&min_points=-5",
            "/rosters/1?sort=1;drop&position=%27",
        ]:
            with self.subTest(path=path):
                self.page(path)
        self.assertEqual(self.sql("SELECT COUNT(*) FROM player"), 10)

    # NFL pages

    def test_player_search_matches_names_literally(self):
        self.assertIn("No players match", self.page("/players?q=%25"))
        html = self.page("/players?q=allen")
        self.assertIn("Josh Allen", html)
        self.assertNotIn("Patrick Mahomes", html)

    def test_player_averages_match_part2_query(self):
        html = self.page("/players?sort=avg")
        self.assertLess(html.index("Josh Allen"), html.index("Joe Burrow"))
        self.assertIn("28.55", html)

    def test_game_log_range_last_n_and_running_total(self):
        html = self.page("/players/1?week_from=2&week_to=6&last_n=2")
        self.assertIn("41.8", html)   # season to date after week 4 includes week 1
        self.assertIn("66.7", html)
        self.assertNotIn("2026-09-14", html)  # week 1 is outside the range

    def test_snapshot_shows_week_and_ranks(self):
        html = self.page("/players/1/snapshot?season=2026&week=6")
        self.assertIn("Questionable", html)
        self.assertIn("#6 of 10", html)
        self.assertIn("No game recorded", self.page("/players/1/snapshot?season=2026&week=2"))

    def test_record_stat_line_enforces_rules(self):
        response = self.post("/players/add", name="George Kittle", position="TE",
                             team_id="1", health_status="Healthy", current_fantasy_points="180")
        self.assertEqual(self.notice_of(response), "player_added")
        kittle = self.sql("SELECT player_id FROM player WHERE name = 'George Kittle'")

        line = dict(yards="77", touchdowns="1", health="Healthy", fantasy_points="14.7")
        self.assertEqual(self.notice_of(self.post("/games/3/stats/add", player_id=kittle, **line)), "stat_added")
        self.assertEqual(self.notice_of(self.post("/games/3/stats/add", player_id=kittle, **line)), "duplicate_stat")
        self.assertEqual(self.notice_of(self.post("/games/3/stats/add", player_id="2", **line)), "wrong_team")
        self.assertEqual(self.sql("SELECT team_id FROM player_statistics WHERE player_id = :p", p=kittle), 1)
        self.assertIn("George Kittle", self.page("/games/3"))

        stat_id = self.sql("SELECT stat_id FROM player_statistics WHERE player_id = :p", p=kittle)
        self.assertEqual(self.notice_of(self.post(f"/games/3/stats/{stat_id}/delete")), "stat_deleted")
        self.assertEqual(self.sql("SELECT COUNT(*) FROM player_statistics"), 26)

    def test_bad_form_values_save_nothing(self):
        line = dict(player_id="1", yards="1", touchdowns="0", health="Healthy", fantasy_points="1")
        for field, value in [("yards", "abc"), ("health", "DROP TABLE"), ("fantasy_points", "nan"),
                             ("touchdowns", "99"), ("player_id", "99999999999999999999")]:
            with self.subTest(field=field):
                response = self.post("/games/1/stats/add", **{**line, field: value})
                self.assertIn(self.notice_of(response), ("invalid", "wrong_team"))
        for form in [dict(name="", position="QB", team_id="1", health_status="Healthy"),
                     dict(name="X", position="QB", team_id="99999999999999999999", health_status="Healthy"),
                     dict(name="X", position="QB", team_id="999", health_status="Healthy")]:
            self.assertIn(self.notice_of(self.post("/players/add", **form)), ("invalid", "bad_team"))
        self.assertEqual(self.sql("SELECT COUNT(*) FROM player"), 10)
        self.assertEqual(self.sql("SELECT COUNT(*) FROM player_statistics"), 26)

    def test_trade_keeps_past_games_under_old_team(self):
        response = self.post("/players/1/update", health_status="Out", team_id="7")
        self.assertEqual(self.notice_of(response), "player_updated")
        self.assertEqual(self.sql("SELECT team_id FROM player WHERE player_id = 1"), 7)
        html = self.page("/players/1")
        self.assertIn("San Francisco 49ers</td>", html)  # Played For column
        self.assertIn("Currently on", self.page("/players/1/snapshot?week=6"))

    def test_compare_marks_leaders(self):
        html = self.page("/players/compare?player_id=1&player_id=4&week_from=1&week_to=6")
        self.assertIn("<strong>618</strong>", html)   # Allen leads in yards
        self.assertIn("<strong>66.7</strong>", html)  # McCaffrey leads in points
        self.assertNotIn("<strong>394</strong>", html)
        # When every player is tied there is no leader to mark.
        tied = self.page("/players/compare?player_id=2&player_id=3&week_from=1&week_to=6")
        self.assertIn("<td>3</td>", tied)
        self.assertNotIn("<strong>3</strong>", tied)

    def test_works_without_stat_team_column(self):
        self.sql("SELECT 1")
        with self.admin.begin() as conn:
            conn.execute(text(f"ALTER TABLE {SCHEMA}.player_statistics DROP COLUMN team_id"))
        player_routes._stat_has_team_column = None
        for path in ["/players/1", "/players/1/snapshot?week=6", "/teams/1", "/games/3", "/stats"]:
            with self.subTest(path=path):
                self.page(path)
        self.post("/games/1/stats/4/delete")
        line = dict(player_id="2", yards="312", touchdowns="3", health="Healthy", fantasy_points="27.5")
        self.assertEqual(self.notice_of(self.post("/games/1/stats/add", **line)), "stat_added")

    def test_demo_data_loads_and_follows_the_rules(self):
        with self.admin.begin() as conn:
            conn.execute(text(f"SET search_path TO {SCHEMA}"))
            conn.exec_driver_sql((SQL_DIR / "demo_data.sql").read_text())
        self.assertEqual(self.sql("SELECT COUNT(*) FROM player"), 30)
        # Every stat line belongs to a team that played in that game.
        self.assertEqual(self.sql("""
            SELECT COUNT(*)
            FROM player_statistics ps
            JOIN game g ON g.game_id = ps.game_id
            WHERE ps.team_id NOT IN (g.home_team_id, g.away_team_id)
        """), 0)
        self.page("/teams/3")
        self.page("/games/9")

    # fantasy pages

    def test_roster_lifecycle(self):
        response = self.post("/rosters/create", roster_name="Test Roster",
                             team_name="Test Team", manager_id="1", league_id="7")
        self.assertEqual(response.status_code, 302)
        roster = self.sql("SELECT roster_id FROM fantasy_roster WHERE team_name = 'Test Team'")
        self.assertIn("Test Team", self.page("/rosters"))

        self.assertEqual(self.post(f"/rosters/{roster}/add", player_id="1").status_code, 302)
        self.assertIn("Christian McCaffrey", self.page(f"/rosters/{roster}"))

        # Roster 1 is in league 1, where player 4 is already on roster 2.
        response = self.post("/rosters/1/add", player_id="4")
        self.assertEqual(response.status_code, 409)
        self.assertIn("Could not save", response.get_data(as_text=True))

        self.assertEqual(self.post(f"/rosters/{roster}/remove", player_id="1").status_code, 302)
        self.assertEqual(self.post(f"/rosters/{roster}/delete").status_code, 302)
        self.assertEqual(self.sql("SELECT COUNT(*) FROM fantasy_roster WHERE roster_id = :r", r=roster), 0)

    def test_roster_snapshot_and_delete_protection(self):
        response = self.post("/rosters/1/snapshots/create", season="2026", week="6")
        self.assertEqual(response.status_code, 302)
        snapshot = self.sql("SELECT MAX(snapshot_id) FROM roster_snapshot")
        self.assertEqual(self.sql("SELECT COUNT(*) FROM snapshot_player WHERE snapshot_id = :s", s=snapshot), 3)
        self.assertIn("Total Fantasy Points", self.page(f"/snapshots/{snapshot}"))

        self.assertEqual(self.post("/rosters/1/snapshots/create", season="2026", week="40").status_code, 400)
        response = self.post("/rosters/1/delete")
        self.assertEqual(response.status_code, 409)
        self.assertIn("historical snapshots", response.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
