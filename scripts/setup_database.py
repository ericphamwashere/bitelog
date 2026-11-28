"""Create a NEW BiteLog database and load the Phase 03 schema + sample data
(database/phase03: the Phase 02 scripts with cuisine_name corrected).

    python scripts/setup_database.py                 # creates "bitelog" if it does not exist
    python scripts/setup_database.py --name bitelog_dev

Connection settings come from .env / environment variables (see .env.example).
It never modifies an existing database: if the name is taken it stops.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv  # noqa: E402

from bitelog.db import conninfo_from_env  # noqa: E402
from bitelog.dbsetup import build_database, with_dbname  # noqa: E402

import psycopg  # noqa: E402


def main() -> int:
    load_dotenv()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--name", default="bitelog", help="database to create (default: bitelog)")
    args = parser.parse_args()

    admin = conninfo_from_env()
    try:
        notices = build_database(admin, args.name)
    except FileExistsError as exc:
        print(f"Stopped: {exc}. Your existing data was left alone.")
        return 1
    except psycopg.Error as exc:
        print(f"Database error: {exc}")
        return 2

    for n in notices:
        print("NOTICE:", n)
    with psycopg.connect(with_dbname(admin, args.name)) as conn:
        for table in ["users", "restaurants", "cuisines", "dishes", "reviews",
                      "restaurant_cuisine", "saved_restaurant", "follow"]:
            count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]  # fixed table names
            print(f"  {table:<20} {count:>4} rows")
    print(f"Done. Set BITELOG_DB_NAME={args.name} in .env and run: python run.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
