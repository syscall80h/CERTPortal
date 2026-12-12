"""Operator commands. Run inside the API container: `certportal <command>`."""

import argparse
import getpass
import sys

from app.auth import break_glass
from app.config import get_settings
from app.db import get_sessionmaker
from app.services import audit
from app.services.crypto import generate_key


def _set_break_glass_password(_: argparse.Namespace) -> int:
    password = getpass.getpass("New break-glass password: ")
    if password != getpass.getpass("Repeat: "):
        print("Passwords do not match.", file=sys.stderr)
        return 1
    with get_sessionmaker()() as db:
        try:
            account = break_glass.set_password(db, password)
        except ValueError as error:
            print(error, file=sys.stderr)
            return 1
        audit.record(db, "break_glass.password_set", None, None, via="cli", account=account.username)
        db.commit()
    print("Break-glass password set. Existing break-glass sessions were closed.")
    return 0


def _generate_key(_: argparse.Namespace) -> int:
    print(generate_key())
    return 0


def _seed_demo(_: argparse.Namespace) -> int:
    if get_settings().env != "development":
        print("seed-demo only runs with CERTPORTAL_ENV=development.", file=sys.stderr)
        return 1
    from app.services.demo_seed import seed

    with get_sessionmaker()() as db:
        seed(db)
        db.commit()
    print("Demo data loaded.")
    return 0


def _sync_worker(args: argparse.Namespace) -> int:
    import logging
    import time

    from app.services.integrations.sync import Runtime, run_cycle

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    log = logging.getLogger("certportal.sync")
    interval = get_settings().sync_interval_minutes * 60
    runtime = Runtime()
    while True:
        started = time.monotonic()
        try:
            with get_sessionmaker()() as db:
                done, purged = run_cycle(db, runtime)
            log.info("synchronised %d connections, purged %d old audit events", done, purged)
        except Exception:
            # The database may be restarting: log and try again at the next cycle.
            log.exception("synchronisation cycle failed")
        if args.once:
            return 0
        time.sleep(max(0.0, interval - (time.monotonic() - started)))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="certportal")
    commands = parser.add_subparsers(dest="command", required=True)
    break_glass_parser = commands.add_parser("break-glass", help="Manage the break-glass account")
    break_glass_commands = break_glass_parser.add_subparsers(dest="action", required=True)
    break_glass_commands.add_parser("set-password", help="Set or rotate the password").set_defaults(run=_set_break_glass_password)
    commands.add_parser("generate-key", help="Print a new key for CERTPORTAL_SECRET_KEY").set_defaults(run=_generate_key)
    commands.add_parser("seed-demo", help="Load demo data (development only)").set_defaults(run=_seed_demo)
    worker = commands.add_parser("sync-worker", help="Read the configured tools every CERTPORTAL_SYNC_INTERVAL_MINUTES")
    worker.add_argument("--once", action="store_true", help="Run one cycle and exit")
    worker.set_defaults(run=_sync_worker)
    args = parser.parse_args(argv)
    return args.run(args)


if __name__ == "__main__":
    raise SystemExit(main())
