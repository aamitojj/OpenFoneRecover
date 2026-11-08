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
    parser = argparse.ArgumentParser(description="Read-only iOS utilities plus explicitly confirmed experimental signed ERASE; no account unlocking.")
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
    for command in ('restore-prepare','restore-run','downgrade-prepare','downgrade-run'):
        p=sub.add_parser(command,help='Experimental signed ERASE session; run requires separate interactive confirmation')
        p.add_argument('ipsw');p.add_argument('--ecid',required=True,help='Explicit 0x ECID of the selected Recovery/DFU device; always verified by fresh read-only observation')
        p.add_argument('--backup',choices=['yes','no','unknown'],default='unknown')
        p.add_argument('--current-ios',default='',help='Optional USER-REPORTED current iOS for downgrade context; never an observed fact')
    for command in ('activation-status','activation-prepare','activation-run'):
        p=sub.add_parser(command,help='Normal Apple activation diagnostics/retry; run requires separate data-transfer consent')
        p.add_argument('--udid',required=True)
    sub.add_parser('carrier-guidance',help='Official carrier/SIM/MDM distinctions; no unlock requests')
    p=sub.add_parser('jailbreak-check',help='Offline documented compatibility checker ONLY; no exploit execution')
    for option in ('product','chip','ios','build','host','mode'):p.add_argument('--'+option,default='')
    sub.add_parser("capabilities")
    sub.add_parser("gui")
    p = sub.add_parser("fixture", help="Generate clearly synthetic test data in a NEW directory")
    p.add_argument("output")
    args = parser.parse_args(argv)
    try:
        if args.command=='activation-status':
            from .activation import diagnostics
            data=diagnostics(args.udid)
        elif args.command in ('activation-prepare','activation-run'):
            from .activation import prepare_activation,activation_phrase,activation_consent,execute_activation
            if args.command=='activation-run' and not sys.stdin.isatty():raise ValueError('Interactive terminal and separate Apple-data consent required')
            session=prepare_activation(args.udid)
            if args.command=='activation-prepare':data={'status':'PREPARED_NOT_EXECUTED','target':session.target.public(),'backend':session.backend.version,'notice':'Separate normal Apple data-transfer consent still required'}
            else:
                print('Device activation data will be sent to Apple. No account bypass or credentials collected. Type exactly:\n'+activation_phrase(session),file=sys.stderr)
                data=execute_activation(session,activation_consent(session,input('Acknowledgement: ')))
                print(json.dumps(data,indent=2));return 0 if data['status']=='ACTIVATED_REPORTED_AFTER_RETRY' else 3
        elif args.command=='carrier-guidance':
            from .activation import carrier_guidance
            data=carrier_guidance()
        elif args.command=='jailbreak-check':
            from .jailbreak import check_compatibility
            try:chip=int(args.chip,16) if args.chip.startswith('0x') else None
            except ValueError:chip=None
            data=check_compatibility(args.product,chip,args.ios,args.build,args.host,args.mode)
        elif args.command in ('restore-prepare','restore-run','downgrade-prepare','downgrade-run'):
            from .restore import probe_backend,observe_target,prepare_erase,confirmation_text,consent_for,execute_erase,canonical_ecid
            if args.command.endswith('-run') and not sys.stdin.isatty():raise ValueError('Interactive terminal required for separate destructive consent; no --yes or stdin piping')
            backend=probe_backend();target,mode=observe_target(canonical_ecid(args.ecid),backend)
            plan=prepare_recovery(inspect_ipsw(args.ipsw),target,'erase',args.backup)
            if args.command.startswith('downgrade-'):
                from .downgrade import prepare_downgrade
                session=prepare_downgrade(plan,args.current_ios,'user-entered' if args.current_ios else 'unknown',probe=lambda:backend)
            else:session=prepare_erase(plan,probe=lambda:backend)
            if args.command.endswith('-prepare'):
                data={'status':'PREPARED_NOT_EXECUTED','notice':'Verified restore backend available for this preparation; restore-run must independently reprepare and confirm. Apple authorization UNKNOWN. Installed EXE is GUI-only; terminal commands use the Python package.', 'native_tools':{'verified_manifest_files':len(backend.native_files),'delivery':'verified adjacent native stack' if backend.native_files and backend.native_directory else 'external backend; no bundled manifest in this session','interface':'frozen GUI' if getattr(sys,'frozen',False) else 'Python package CLI'},'backend_version':backend.version,'backend_sha256':backend.sha256,'operation':session.intent,'current_version_context':dict(session.version_context),'plan':plan.summary()}
            else:
                print('REAL ERASE: irreversible loss, possibly no backup. Activation Lock may remain. No repair guarantee. Do not unplug/force-close.\nSelected firmware: '+plan.firmware.path+'\nType EXACT acknowledgement:\n'+confirmation_text(session),file=sys.stderr)
                consent=consent_for(session,input('Acknowledgement: '))
                data=execute_erase(session,consent,on_event=lambda message:print(message,file=sys.stderr))
                print(json.dumps(data,indent=2));return 0 if data['returncode']==0 else 3
        elif args.command == "firmware-inspect":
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
