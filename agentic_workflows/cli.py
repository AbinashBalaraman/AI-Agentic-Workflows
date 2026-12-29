"""Installable, offline CLI for the showcase's safe fixture route."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys

from .workflow import TOOLS, WorkflowError, execute, packaged, read_plan, validate


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", choices=["fixture","live"], default="fixture",
                        help="fixture is offline; live is deliberately unavailable")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo", help="execute the bundled synthetic multi-agent plan")
    sub.add_parser("tools", help="show available fixture tools and required arguments")
    run = sub.add_parser("run", help="validate and execute a local JSON plan")
    run.add_argument("plan", type=Path)
    check = sub.add_parser("validate", help="validate plan JSON without running tools")
    check.add_argument("plan", type=Path)
    calendar = sub.add_parser("calendar", help="read a fixture calendar range; naive times are IST")
    calendar.add_argument("--start", required=True)
    calendar.add_argument("--end", required=True)
    args = parser.parse_args(argv)
    try:
        if args.provider != "fixture":
            raise WorkflowError("Live providers are not enabled; no provider connection, credentials, or external action was attempted.")
        if args.command == "tools":
            result = {name:{"agent":owner,"args":list(spec)} for name,(owner,spec,_) in TOOLS.items()}
        elif args.command == "demo":
            result = execute(packaged("demo-plan.json"))
        elif args.command == "calendar":
            result = execute({"version":1,"goal":"Inspect synthetic calendar availability","steps":[
                {"id":"calendar","tool":"calendar.search","args":{"start":args.start,"end":args.end}}]})
        elif args.command == "validate":
            result = {"valid":True,"plan":validate(read_plan(args.plan))}
        else:
            result = execute(read_plan(args.plan))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except WorkflowError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
