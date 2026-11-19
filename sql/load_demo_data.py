"""Load sql/demo_data.sql into our class database.

Run from the project folder, with the Cloud SQL Auth Proxy running and
your .env filled in, exactly as for `python server.py`:

    python sql/load_demo_data.py

It uses the same DB_* settings as the app. The data goes in as one
transaction: if any of its IDs are already taken, nothing is inserted.
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, text
from sqlalchemy.exc import IntegrityError

HERE = Path(__file__).resolve().parent
load_dotenv(HERE.parent / ".env")

engine = create_engine(URL.create(
    "postgresql+psycopg2",
    username=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"],
    host=os.environ.get("DB_HOST", "127.0.0.1"),
    port=int(os.environ.get("DB_PORT", "5454")),
    database=os.environ.get("DB_NAME", "proj1part2"),
))

COUNTS = text("""
    SELECT (SELECT COUNT(*) FROM player) AS players,
           (SELECT COUNT(*) FROM player_statistics) AS stat_lines
""")

with engine.connect() as conn:
    schema = os.environ.get("DB_SCHEMA")
    if schema:
        conn.execute(text("SELECT set_config('search_path', quote_ident(:s), false)"), {"s": schema})

    before = conn.execute(COUNTS).one()
    print(f"Before: {before.players} players, {before.stat_lines} stat lines")

    try:
        conn.exec_driver_sql((HERE / "demo_data.sql").read_text())
        conn.commit()
    except IntegrityError as error:
        conn.rollback()
        print("Nothing was inserted, because some of these IDs already exist:")
        print(" ", str(error.orig).strip().splitlines()[-1])
        sys.exit(1)

    after = conn.execute(COUNTS).one()
    print(f"After:  {after.players} players, {after.stat_lines} stat lines")
