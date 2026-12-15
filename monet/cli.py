import argparse
import json
import sys

from . import Session, check, design, jump, load, replay, ring
from .schema import unique


def main():
    parser = argparse.ArgumentParser(prog="monet")
    parser.add_argument(
        "mode", choices=["check", "design", "jump", "ring", "replay", "play"]
    )
    parser.add_argument("directory", nargs="?", default="tests/fixture")
    parser.add_argument("--node")
    parser.add_argument("--debug", action="store_true")
    parser.add_argument("--stdin", action="store_true", help="read a save for ring")
    args = parser.parse_args()
    try:
        script = load(args.directory)
        if args.mode == "play":
            session = Session(script)
            for row in json.load(sys.stdin, object_pairs_hook=unique):
                session.apply(row)
            result = session.export()
        elif args.mode == "replay" or (args.mode == "ring" and args.stdin):
            session = replay(
                script, json.load(sys.stdin, object_pairs_hook=unique), args.debug
            )
            result = ring(session)
            if args.mode == "replay":
                result.update(stopped=session.stopped, stage=session.stage())
        else:
            report = check(script)
            if args.mode == "check":
                result = report
            elif args.mode == "design":
                result = design(script, report)
            else:
                session = jump(script, report, args.node or script.entry)
                result = ring(session) if args.mode == "ring" else session.export()
        print(json.dumps(result, ensure_ascii=False))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
