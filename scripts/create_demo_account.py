"""Add the synthetic classroom demo account to a local *_demo database.

    python scripts/setup_database.py --name bitelog_demo
    python scripts/create_demo_account.py --name bitelog_demo

Safe to run again: it restores the documented demo password and changes no
other account. It refuses databases whose names don't end in "_demo" and
servers other than this computer.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import psycopg  # noqa: E402
from dotenv import load_dotenv  # noqa: E402

from bitelog.db import conninfo_from_env  # noqa: E402
from bitelog.dbsetup import with_dbname  # noqa: E402
from bitelog.demo import (DEMO_PASSWORD, DEMO_USERNAME, check_demo_target,  # noqa: E402
                          ensure_demo_account)


def main() -> int:
    load_dotenv()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--name", default="bitelog_demo", help="demo database (default: bitelog_demo)")
    args = parser.parse_args()

    target = with_dbname(conninfo_from_env(), args.name)
    try:
        check_demo_target(target)
        with psycopg.connect(target) as conn:
            status = ensure_demo_account(conn)
    except ValueError as exc:
        print(f"Stopped: {exc}. Nothing was changed.")
        return 1
    except psycopg.Error as exc:
        print(f"Database error: {exc}")
        print(f"Create the database first: python scripts/setup_database.py --name {args.name}")
        return 2

    print(f"Demo account {status} in {args.name!r} (demo only, ordinary user).")
    print(f"  Username: {DEMO_USERNAME}")
    print(f"  Password: {DEMO_PASSWORD}")
    print(f"Next: set BITELOG_DB_NAME={args.name}, then run: python run.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
