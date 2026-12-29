"""Validated plan execution against only bundled synthetic fixtures."""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timedelta, timezone
from importlib.resources import files
import json
from pathlib import Path
from typing import Any, Callable

IST = timezone(timedelta(hours=5, minutes=30), name="IST")
MAX_PLAN_BYTES = 128 * 1024


class WorkflowError(ValueError):
    """An invalid plan, provider route, or argument."""


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = {}
    for key, value in pairs:
        if key in result:
            raise WorkflowError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise WorkflowError("Non-finite JSON numbers are not allowed")


def parse_json(text: str) -> Any:
    if len(text.encode("utf-8")) > MAX_PLAN_BYTES:
        raise WorkflowError("Plan exceeds 128 KiB")
    try:
        return json.loads(text, object_pairs_hook=_strict_object, parse_constant=_reject_constant)
    except json.JSONDecodeError as exc:
        raise WorkflowError(f"Invalid JSON at line {exc.lineno}, column {exc.colno}") from exc
    except RecursionError as exc:
        raise WorkflowError("JSON is nested too deeply") from exc


def packaged(name: str) -> Any:
    return parse_json(files("agentic_workflows").joinpath("data").joinpath(name).read_text(encoding="utf-8"))


def read_plan(path: Path) -> Any:
    try:
        with path.open("rb") as handle:
            raw = handle.read(MAX_PLAN_BYTES + 1)
        if len(raw) > MAX_PLAN_BYTES:
            raise WorkflowError("Plan exceeds 128 KiB")
        return parse_json(raw.decode("utf-8"))
    except (OSError, UnicodeError) as exc:
        raise WorkflowError("Plan must be a readable UTF-8 JSON file") from exc


def _fields(value: Any, names: set[str], label: str) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) != names:
        raise WorkflowError(f"{label} must contain exactly: {', '.join(sorted(names))}")
    return value


def _string(value: Any, label: str, limit: int = 300) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise WorkflowError(f"{label} must be a nonempty string (max {limit} characters)")
    return value.strip()


def _date(value: Any, label: str) -> datetime:
    text = _string(value, label, 64)
    # Require a date and explicit clock time; do not silently accept date-only input.
    if "T" not in text:
        raise WorkflowError(f"{label} must be an ISO-8601 date and time (use T)")
    try:
        date = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as exc:
        raise WorkflowError(f"{label} is not a valid ISO-8601 datetime") from exc
    # Legacy prototype used India time. Make the interpretation explicit.
    if date.tzinfo is None:
        date = date.replace(tzinfo=IST)
    try:
        return date.astimezone(timezone.utc)
    except (ValueError, OverflowError) as exc:
        raise WorkflowError(f"{label} is outside the supported datetime range") from exc


def _window(args: dict[str, Any]) -> tuple[datetime, datetime]:
    start, end = _date(args["start"], "start"), _date(args["end"], "end")
    if not start < end:
        raise WorkflowError("end must be after start")
    return start, end


def _utc(value: datetime) -> str:
    return value.isoformat().replace("+00:00", "Z")


def _overlaps(data: dict, start: datetime, end: datetime) -> list[dict]:
    records = []
    for event in data["calendar"]:
        other_start, other_end = _window(event)
        if other_start < end and start < other_end:
            records.append({"title": event["title"], "start_utc": _utc(other_start), "end_utc": _utc(other_end)})
    return records


def _calendar_search(args: dict, data: dict) -> dict:
    start, end = _window(args)
    return {"start_utc": _utc(start), "end_utc": _utc(end), "events": _overlaps(data, start, end)}


def _calendar_plan(args: dict, data: dict) -> dict:
    start, end = _window(args)
    conflicts = _overlaps(data, start, end)
    return {"status": "conflict" if conflicts else "preview_only", "title": args["title"],
            "start_utc": _utc(start), "end_utc": _utc(end), "conflicts": conflicts, "created": False}


def _mail_search(args: dict, data: dict) -> dict:
    needle = args["query"].casefold()
    return {"matches": deepcopy([row for row in data["mail"] if needle in
                                (row["from"] + " " + row["subject"] + " " + row["body"]).casefold()])}


def _mail_plan(args: dict, data: dict) -> dict:
    return {"status": "preview_only", "draft": deepcopy(args), "sent": False}


def _kv_get(args: dict, data: dict) -> dict:
    key = args["key"]
    return {"key": key, "found": key in data["kv"], "value": data["kv"].get(key)}


def _kv_plan_set(args: dict, data: dict) -> dict:
    return {"status": "preview_only", "old": _kv_get(args, data), "proposed": args["value"], "written": False}


def _kv_plan_delete(args: dict, data: dict) -> dict:
    return {"status": "preview_only", "old": _kv_get(args, data), "written": False}


def _finance_quote(args: dict, data: dict) -> dict:
    result = data["stocks"].get(args["symbol"].upper())
    return {"quote": deepcopy(result), "fixture_only": True, "not_live_market_data": True}


def _weather(args: dict, data: dict) -> dict:
    return {"weather": deepcopy(data["weather"].get(args["city"])), "fixture_only": True}


def _clock(args: dict, data: dict) -> dict:
    return {"as_of_utc": _utc(_date(data["clock"]["as_of"], "fixture clock")), "fixture_only": True}


# Coordinator validates all steps before dispatching by tool name. A future,
# explicitly authorized planner could supply the same plan without changing tools.
# No arbitrary Python, dynamic imports, network clients or live mutations.
TOOLS: dict[str, tuple[str, dict[str, int], Callable[[dict, dict], dict]]] = {
    "calendar.search": ("calendar", {"start":64,"end":64}, _calendar_search),
    "calendar.plan_event": ("calendar", {"title":200,"start":64,"end":64}, _calendar_plan),
    "mail.search": ("calendar/mail", {"query":300}, _mail_search),
    "mail.plan_draft": ("calendar/mail", {"to":254,"subject":200,"body":3000}, _mail_plan),
    "kv.get": ("database", {"key":200}, _kv_get),
    "kv.plan_set": ("database", {"key":200,"value":1000}, _kv_plan_set),
    "kv.plan_delete": ("database", {"key":200}, _kv_plan_delete),
    "finance.quote": ("finance", {"symbol":24}, _finance_quote),
    "weather.get": ("starter", {"city":100}, _weather),
    "time.get": ("starter", {}, _clock),
}


def validate(plan: Any) -> dict:
    plan = _fields(plan, {"version", "goal", "steps"}, "plan")
    if type(plan["version"]) is not int or plan["version"] != 1:
        raise WorkflowError("Only plan version 1 is supported")
    goal = _string(plan["goal"], "goal", 1500)
    if not isinstance(plan["steps"], list) or not 1 <= len(plan["steps"]) <= 30:
        raise WorkflowError("Provide 1–30 plan steps")
    ids: set[str] = set()
    steps = []
    for raw in plan["steps"]:
        step = _fields(raw, {"id","tool","args"}, "step")
        ident = _string(step["id"], "step id", 64)
        if ident in ids:
            raise WorkflowError(f"Duplicate step id: {ident}")
        ids.add(ident)
        name = _string(step["tool"], "tool", 64)
        if name not in TOOLS:
            raise WorkflowError(f"Unsupported tool: {name}; live writes and sends are not available")
        _, spec, _ = TOOLS[name]
        raw_args = _fields(step["args"], set(spec), f"{name} args")
        args = {key: _string(raw_args[key], key, limit) for key, limit in spec.items()}
        if name.startswith("calendar."):
            _window(args)
        if name == "mail.plan_draft" and not args["to"].endswith("@example.invalid"):
            raise WorkflowError("Fixture draft recipients must end in @example.invalid")
        steps.append({"id":ident,"tool":name,"args":args})
    return {"version":1,"goal":goal,"steps":steps}


def execute(plan: Any, provider: str = "fixture") -> dict:
    if provider != "fixture":
        raise WorkflowError("Live providers are not enabled. A real adapter, authorization and credentials must be configured separately; no live action was taken.")
    checked = validate(plan)
    data = packaged("fixtures.json")
    rows = []
    for step in checked["steps"]:
        owner, _, tool = TOOLS[step["tool"]]
        rows.append({"id":step["id"],"agent":owner,"tool":step["tool"],"result":tool(step["args"],data)})
    return {"provider":"fixture","goal":checked["goal"],"live_actions":0,"results":rows}
