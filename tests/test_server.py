"""Unit tests for server setup, using a mocked database connection.

These run without PostgreSQL. tests/test_integration.py covers the pages
against a real database.
"""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from flask.cli import load_dotenv
from sqlalchemy.exc import OperationalError

import server


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.environment = patch.dict(os.environ, {}, clear=True)
        self.environment.start()
        self.client = server.app.test_client()
        server.get_engine.cache_clear()

    def tearDown(self):
        server.get_engine.cache_clear()
        self.environment.stop()

    def database(self, results=()):
        os.environ.update(DB_USER="test_user", DB_PASSWORD="test-only:@/?")
        engine = MagicMock()
        conn = engine.connect.return_value
        conn.execute.return_value.scalar_one.side_effect = list(results)
        return engine, conn

    def test_local_settings_load_into_environment(self):
        with tempfile.TemporaryDirectory() as directory:
            settings = Path(directory) / "local-settings.txt"
            settings.write_text("DB_USER=test_user\nDB_PASSWORD='test-only:#@/?'\n")
            self.assertTrue(load_dotenv(path=settings, load_defaults=False))
        self.assertEqual(os.environ["DB_PASSWORD"], "test-only:#@/?")
        with patch("server.create_engine") as create_engine:
            server.get_engine()
        self.assertEqual(create_engine.call_args.args[0].password, "test-only:#@/?")

    def test_existing_environment_takes_precedence_over_local_settings(self):
        os.environ["DB_PASSWORD"] = "injected-test-only-value"
        with tempfile.TemporaryDirectory() as directory:
            settings = Path(directory) / "local-settings.txt"
            settings.write_text("DB_PASSWORD=file-test-only-value\n")
            load_dotenv(path=settings, load_defaults=False)
        self.assertEqual(os.environ["DB_PASSWORD"], "injected-test-only-value")

    def test_development_server_requests_dotenv_loading(self):
        with patch("flask.cli.load_dotenv") as loader:
            with patch("flask.cli.show_server_banner"):
                with patch("werkzeug.serving.run_simple") as run_simple:
                    server.app.run(host="127.0.0.1", port=8111)
        loader.assert_called_once()
        run_simple.assert_called_once()

    def test_home_redirects_without_connecting(self):
        with patch("server.get_engine") as get_engine:
            response = self.client.get("/")
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.location.endswith("/rosters"))
        get_engine.assert_not_called()

    def test_static_asset_does_not_connect(self):
        with patch("server.get_engine") as get_engine:
            response = self.client.get("/static/style.css")
            self.assertEqual(response.status_code, 200)
            response.close()
        get_engine.assert_not_called()

    def test_pages_without_configuration_show_styled_503(self):
        for path in ("/players", "/rosters"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 503)
                self.assertIn(b"not configured", response.data)
                self.assertIn(b'class="site"', response.data)

    def test_unknown_page_is_styled_404(self):
        response = self.client.get("/no-such-page")
        self.assertEqual(response.status_code, 404)
        self.assertIn(b"Page not found", response.data)
        self.assertIn(b'class="site"', response.data)

    def test_missing_configuration_database_check_is_503(self):
        response = self.client.get("/db-check")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json, {"database": "unavailable"})

    def test_database_check_uses_bound_parameter_and_effective_schema(self):
        engine, conn = self.database([1, True])
        with patch("server.get_engine", return_value=engine):
            response = self.client.get("/db-check")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["select_1"], 1)
        self.assertTrue(response.json["current_schema_accessible"])
        query, params = conn.execute.call_args_list[0].args
        self.assertEqual(str(query), "SELECT :value")
        self.assertEqual(params, {"value": 1})
        self.assertIn("current_schema()", str(conn.execute.call_args_list[1].args[0]))
        conn.close.assert_called_once()

    def test_schema_is_bound_and_quoted(self):
        engine, conn = self.database([1, True])
        os.environ["DB_SCHEMA"] = 'assigned"schema'
        with patch("server.get_engine", return_value=engine):
            response = self.client.get("/db-check")
        self.assertEqual(response.status_code, 200)
        query, params = conn.execute.call_args_list[0].args
        self.assertIn("quote_ident(:schema)", str(query))
        self.assertEqual(params, {"schema": 'assigned"schema'})
        conn.commit.assert_called_once()

    def test_connection_failure_is_safe(self):
        engine, conn = self.database()
        engine.connect.side_effect = OperationalError("SELECT 1", {}, Exception("private-test-only-detail"))
        with patch("server.get_engine", return_value=engine):
            with self.assertLogs(server.app.logger, level="WARNING") as logs:
                response = self.client.get("/db-check")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json, {"database": "unavailable"})
        self.assertNotIn("private-test-only-detail", "\n".join(logs.output))

    def test_query_failure_rolls_back_and_closes(self):
        engine, conn = self.database()
        conn.execute.side_effect = OperationalError("SELECT 1", {}, Exception("private-test-only-detail"))
        with patch("server.get_engine", return_value=engine):
            with self.assertLogs(server.app.logger, level="WARNING") as logs:
                response = self.client.get("/db-check")
        self.assertEqual(response.status_code, 503)
        conn.rollback.assert_called_once()
        conn.close.assert_called_once()
        self.assertNotIn("private-test-only-detail", "\n".join(logs.output))

    def test_url_and_pool_configuration(self):
        self.database()
        with patch("server.create_engine") as create_engine:
            server.get_engine()
            server.get_engine()
        create_engine.assert_called_once()
        args, options = create_engine.call_args
        self.assertEqual(args[0].password, "test-only:@/?")
        self.assertEqual(args[0].host, "127.0.0.1")
        self.assertEqual(args[0].port, 5454)
        self.assertEqual(options["pool_size"], 1)
        self.assertEqual(options["max_overflow"], 0)
        self.assertTrue(options["pool_pre_ping"])


if __name__ == "__main__":
    unittest.main()
