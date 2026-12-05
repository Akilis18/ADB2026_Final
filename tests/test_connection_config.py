import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

from mysql.connector import Error

from scripts import test_connection


class ConfigTests(unittest.TestCase):
    def test_configuration(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / ".env"
            for port, valid in [("3306", True), ("0", False), ("65536", False), ("abc", False)]:
                with self.subTest(port=port):
                    path.write_text(
                        f"MYSQL_HOST=127.0.0.1\nMYSQL_PORT={port}\n"
                        "MYSQL_USER=test\nMYSQL_DATABASE=example\n"
                        "MYSQL_PASSWORD='${literal}'\n",
                        encoding="utf-8-sig",
                    )
                    if valid:
                        config = test_connection.load_config(path)
                        self.assertEqual(config["port"], 3306)
                        self.assertEqual(config["password"], "${literal}")
                    else:
                        with self.assertRaises(ValueError):
                            test_connection.load_config(path)
            path.write_text("MYSQL_PASSWORD=\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                test_connection.load_config(path)

    @patch.object(test_connection, "load_config", side_effect=FileNotFoundError)
    @patch("mysql.connector.connect")
    def test_missing_env_skips_connection(self, connect, load_config):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(test_connection.main(), 1)
        connect.assert_not_called()

    @patch.object(test_connection, "load_config", return_value={"database": "example"})
    @patch("mysql.connector.connect", side_effect=Error("secret error text", errno=1045))
    def test_authentication_failure_hides_driver_message(self, connect, load_config):
        with redirect_stdout(io.StringIO()) as output:
            self.assertEqual(test_connection.main(), 1)
        self.assertIn("rejected authentication", output.getvalue())
        self.assertNotIn("secret error text", output.getvalue())

    @patch.object(test_connection, "load_config", return_value={"database": "example"})
    @patch("mysql.connector.connect")
    def test_database_match_and_cleanup(self, connect, load_config):
        for database, expected_exit in [("example", 0), ("other", 1)]:
            with self.subTest(database=database):
                connection = Mock()
                connect.return_value = connection
                cursor = connection.cursor.return_value
                cursor.fetchone.side_effect = [(1,), ("9.3.0", database, "test", "host", 3306)]
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(test_connection.main(), expected_exit)
                cursor.close.assert_called_once()
                connection.close.assert_called_once()
