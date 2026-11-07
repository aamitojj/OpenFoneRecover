import argparse
from dataclasses import asdict
import json
import sys

from . import __version__
from .backup import Backup, BackupError
from .capabilities import CAPABILITIES
from .devices import discover
from .fixture import create_fixture
from .planner import CONDITIONS, build_plan
from .recovery_info import query_recovery
from .firmware import inspect_ipsw, prepare_recovery, DeviceIdentity, number, execute_recovery


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Read-only iOS backup inspection. No unlocking or device restore.")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("inspect", "list", "export"):
        p = sub.add_parser(name)
        p.add_argument("backup", help="Completed, unencrypted backup directory")
        if name == "list":
            p.add_argument("--search", default="", help="Literal substring in domain/path")
            p.add_argument("--domain", default=None)
        if name == "export":
            p.add_argument("--id", action="append", required=True, dest="ids")
            p.add_argument("--output", required=True, help="NEW directory outside backup; parent must exist")
    sub.add_parser("devices")
    sub.add_parser("recovery-info", help="Read-only installed irecovery -q; never switches modes")
    p = sub.add_parser("plan", help="Condition-specific official/manual guidance; no device actions")
    p.add_argument("--condition", choices=list(CONDITIONS), default="unknown")
    p.add_argument("--owner", choices=["yes", "no", "unknown"], default="unknown")
    p.add_argument("--backup", choices=["yes", "no", "unknown"], default="unknown")
    p.add_argument("--activated", choices=["yes", "no", "unknown"], default="unknown")
    p.add_argument("--priority", choices=["preserve-data", "restore-usability"], default="preserve-data")
    p.add_argument("--model", default="", help="Optional non-secret user-reported model")
    p.add_argument("--ios", default="", help="Optional user-reported iOS version")
    p = sub.add_parser("firmware-inspect", help="LOCAL read-only IPSW metadata + streaming SHA256; not signing validation")
    p.add_argument("ipsw")
    p = sub.add_parser("recovery-prepare", help="Device Recovery preflight only; no device actions or consent")
    p.add_argument("ipsw")
    p.add_argument("--product", default="", help="USER-ENTERED ProductType; not an observation")
    p.add_argument("--board", default="", help="USER-ENTERED hardware model, e.g. d221ap")
    p.add_argument("--chip-id", default="")
    p.add_argument("--board-id", default="")
    p.add_argument("--current-ios", default="")
    p.add_argument("--preference", choices=["keep", "erase"], default="keep")
    p.add_argument("--backup", choices=["yes", "no", "unknown"], default="unknown")
    sub.add_parser("recovery-execute", help="Explicitly DISABLED; always fails without invoking any backend")
    sub.add_parser("capabilities")
    sub.add_parser("gui")
    p = sub.add_parser("fixture", help="Generate clearly synthetic test data in a NEW directory")
    p.add_argument("output")
    args = parser.parse_args(argv)
    try:
        if args.command == "firmware-inspect":
            data = asdict(inspect_ipsw(args.ipsw))
        elif args.command == "recovery-prepare":
            target = DeviceIdentity(args.product, args.board, number(args.chip_id, True), number(args.board_id, True), current_version=args.current_ios)
            data = prepare_recovery(inspect_ipsw(args.ipsw), target, args.preference, args.backup).summary()
        elif args.command == "recovery-execute":
            execute_recovery()
        elif args.command == "plan":
            data = build_plan(args.condition, owner=args.owner, backup=args.backup, activated=args.activated, priority=args.priority, model=args.model, ios=args.ios)
        elif args.command == "recovery-info":
            data = query_recovery()
        elif args.command == "devices":
            data = discover()
        elif args.command == "capabilities":
            data = CAPABILITIES
        elif args.command == "fixture":
            data = {"synthetic": True, "ids": create_fixture(args.output)}
        elif args.command == "gui":
            from .gui import run
            return run()
        else:
            backup = Backup(args.backup)
            if args.command == "inspect":
                data = backup.summary()
            elif args.command == "list":
                data = [asdict(r) for r in backup.records(args.search, args.domain)]
            else:
                data = backup.export(args.ids, args.output)
        print(json.dumps(data, ensure_ascii=True, indent=2, default=str))
        return 0
    except (ValueError, OSError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
