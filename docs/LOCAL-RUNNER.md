# Local workflow recovery

## Source provenance

The original repository `fbdb15252dff952ae9064598a2e06241bcbac250` contains a gitlink `Langchain_google_calender` pinned to `497a87c3ab15fd76cc937b9edc2738d4c652ed57`. Its parent history has no `.gitmodules` mapping, and the gitlink object was not present in a normal clone. The separately named public `Langchain-Calendar-Integration` repository is empty. The exact linked prototype could not be recovered, so the gitlink is preserved, not expanded or replaced. No private repository was searched for its contents. The checked-in ADK Microsoft 365 prototype and Google Calendar service are historical, separate providers.

The new local package is a safe runnable demonstration of the documented coordinator/tool-delegation goal and calendar time conversion. It is not a reconstruction of the unavailable gitlink, nor a claim that the historical live prototypes are integrated.

## Contract

- `tools` lists named fixture tools, agent owners and arguments.
- `demo` executes the packaged example plan. `validate PLAN.json` performs schema/argument checking without running tools, and `run PLAN.json` executes only the allowlisted fixture tool adapters. A local `calendar --start ... --end ...` subcommand exercises the same coordinator and calendar search.
- Plan version 1 requires `goal` and 1–30 ordered steps, each containing a unique `id`, one allowlisted `tool` and exact string-valued `args`. Unknown fields/tools, invalid time ranges, duplicate keys, non-finite numbers, malformed/oversized JSON and duplicate step IDs fail before tool dispatch.
- Calendar searches and proposed event slots interpret naive timestamps as UTC+05:30, honor supplied offsets, return UTC times, and check half-open interval overlap against bundled fixtures. Conflicting slots are explicitly reported. Proposed slots never create events.
- Mail search and draft proposal operate on synthetic input only; draft recipients must end in `@example.invalid`. There is no send tool.
- Database get and proposed set/delete are in-memory read/preview operations; previews never mutate fixture data. Finance quote is a fictional DEMO record explicitly labeled not live market data. Starter time/weather data are fixed synthetic samples.
- No model requests, sockets, external authentication, real account data writes or network provider libraries in the local package. The coordinator is deterministic; a planner could later supply the same validated plan contract, but no real autonomous LLM behavior or cross-provider execution is demonstrated here.

## Provider qualification (not run)

Before enabling any historical live prototype, select the exact provider and approved account/sandbox, install a separately tested environment and verify exact model/tool APIs. Validate provider/auth expiry and explicit confirmation for each external write/send. Verify real calendar and mailbox behavior only after owner authorization; no test is a reason to send a real message or create a real appointment. Financial fixtures are not quotes, recommendations or trading. Do not paste credentials into logs, code, prompts or version control.

Tests use only synthetic data. Provider SDKs are not installed by the root package, and the legacy opt-in environment flag is not a substitute for proper authorization. The local fixture runner refuses its `live` route without touching any credentials or provider code.

## Candidate acceptance — 2026-12-29

Python 3.12.16 Linux: all 9 tests passed. The suite checks full-plan validation before dispatch, ISO and half-open calendar overlap, immutable fixture data, blocked live-provider route, no socket opening, console-style invocation and the deliberate opt-in gates for all 13 historical direct script paths. All 27 Python sources parsed, including Python 3.10 grammar. The Yahoo prototype's incomplete function declaration was repaired and its direct loop records user/assistant turns and displays a reply; it was only tested for syntax and the no-provider default, not live reasoning behavior.

Built the root wheel in an isolated environment and installed it from the local file without a package index or runtime dependencies. It contains both fixtures; all six packaged runtime files matched local source bytes. Actual installed `agentic-workflows demo` produced seven coordinator results, zero live actions, a proposed 10:30 IST slot converted to 05:00 UTC, and local-only mail/DB proposals. Installed `calendar` returned the expected empty adjacent slot, and `--provider live demo` refused before any provider connection. Observed wheel SHA-256: `82806944eb428fad09a4adef14cd9df194b645cc795a71317f9b86394898097f` (one local build; not a cross-platform golden hash).

The new CI workflow independently checks Python 3.10/3.12 with no submodule initialization, no live SDK installation, no credential access, no write token and no publication. Exact candidate CI remains a separate gate. No actual account, LLM service, live market data, mail, database, calendar, release or deployment operation was attempted.
