"""Run a read-only connectivity check against the configured local MySQL database."""

from contextlib import closing
from pathlib import Path

import mysql.connector
from dotenv import dotenv_values


ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


def load_config(path):
    with path.open(encoding="utf-8-sig") as stream:
        values = dotenv_values(stream=stream, interpolate=False)

    host = (values.get("MYSQL_HOST") or "").strip()
    user = (values.get("MYSQL_USER") or "").strip()
    database = (values.get("MYSQL_DATABASE") or "").strip()
    password = values.get("MYSQL_PASSWORD")
    if not all((host, user, database, password)):
        raise ValueError("Set MYSQL_HOST, MYSQL_USER, MYSQL_DATABASE, and MYSQL_PASSWORD.")
    if host.lower() not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("MYSQL_HOST must be a loopback address for M0.")

    port_text = (values.get("MYSQL_PORT") or "").strip()
    if not port_text.isascii() or not port_text.isdecimal() or len(port_text) > 5:
        raise ValueError("MYSQL_PORT must be an integer between 1 and 65535.")
    port = int(port_text)
    if not 1 <= port <= 65535:
        raise ValueError("MYSQL_PORT must be an integer between 1 and 65535.")

    return dict(host=host, port=port, user=user, password=password, database=database)


def main():
    try:
        config = load_config(ENV_FILE)
    except FileNotFoundError:
        print("[FAIL] Create the project .env from .env.example and enter local settings.")
        return 1
    except (OSError, UnicodeError):
        print("[FAIL] The project .env could not be read as UTF-8.")
        return 1
    except ValueError as error:
        print(f"[FAIL] {error}")
        return 1

    print("[PASS] Configuration validated.")
    try:
        with closing(mysql.connector.connect(**config, connection_timeout=5)) as connection:
            print("[PASS] MySQL connection successful.")
            with closing(connection.cursor()) as cursor:
                cursor.execute("SELECT 1")
                if cursor.fetchone() != (1,):
                    print("[FAIL] SELECT 1 returned an unexpected result.")
                    return 1
                cursor.execute("SELECT VERSION(), DATABASE(), CURRENT_USER(), @@hostname, @@port")
                version, database, user, hostname, port = cursor.fetchone()
                if database != config["database"]:
                    print("[FAIL] The selected database differs from MYSQL_DATABASE.")
                    return 1
    except mysql.connector.Error as error:
        if error.errno in {1044, 1045, 1698}:
            print("[FAIL] MySQL rejected authentication or database access.")
        elif error.errno == 1049:
            print("[FAIL] MySQL could not find the configured database.")
        else:
            print("[FAIL] MySQL connection or read-only query failed.")
        return 1

    print(f"MySQL version  : {version}")
    print(f"Database       : {database}")
    print(f"User           : {user}")
    print(f"Server hostname: {hostname}")
    print(f"Server port    : {port}")
    print("[PASS] SQL execution successful.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
