# AI-Agentic-Workflows

A Python showcase for multi-agent task coordination, typed tool calls and provider integration across productivity, databases, financial research and starter weather/time examples. The historical source uses Google ADK, LangChain, LangGraph, and MCP. The maintained **local fixture route** exercises the workflow safely without API keys, authentication, model charges, databases, real mail or calendar events.

## Run locally first

Use Python 3.10 or newer. The local workflow package has **no runtime dependencies** beyond the standard library.

```sh
git clone https://github.com/AbinashBalaraman/AI-Agentic-Workflows.git
cd AI-Agentic-Workflows
python -m agentic_workflows demo
python -m agentic_workflows tools
python -m agentic_workflows calendar --start 2026-01-12T10:00 --end 2026-01-12T12:00
```

Optionally install the package into a virtual environment to use its console command (activate the environment appropriate for your OS first):

```sh
python -m venv .venv
python -m pip install .
agentic-workflows demo
```

The root `requirements.txt` deliberately has no third-party runtime packages; package installation uses a normal setuptools build backend. Run directly from checkout for a fully offline runtime with no installation.

The demo is an explicit prewritten synthetic plan, **not a live LLM reasoning or benchmark result**. A coordinator validates the complete plan before dispatching to named calendar/mail, database, finance and starter tools, and reports a structured result for each step. Read-only tool results use bundled invented data. Calendar event proposals, mail drafts and database changes remain previews; fixture records are never modified. No live API request, external write, event, email or trade is submitted.

### Supply a custom local plan

```json
{
  "version": 1,
  "goal": "Review synthetic availability",
  "steps": [
    {
      "id": "schedule",
      "tool": "calendar.search",
      "args": {"start": "2026-01-12T10:00", "end": "2026-01-12T11:00"}
    },
    {
      "id": "draft-slot",
      "tool": "calendar.plan_event",
      "args": {"title": "Mock slot", "start": "2026-01-12T10:30", "end": "2026-01-12T11:00"}
    }
  ]
}
```

Save as a local JSON file and run:

```sh
python -m agentic_workflows validate my-plan.json
python -m agentic_workflows run my-plan.json
```

Required fields, tool allowlist, argument types, unique step IDs and ISO-8601 time ranges are checked before any tool runs. A timestamp with no offset is explicitly interpreted as India Standard Time (UTC+05:30), and output dates use UTC. Intervals are half-open, so a slot beginning exactly when an existing appointment ends is available. The fixture calendar is dated January 12, 2026; it is not your real agenda. Do not supply personal inbox, calendar, database, market or credential data to the demo.

Run `python -m unittest discover -s tests -v` to verify the local behavior. The [local runner guide](docs/LOCAL-RUNNER.md) describes the fixture contract, limitations, history and live integration gates.

## Historical provider prototypes (not invoked by the local runner)

| Path | Original scope | Current boundary |
| --- | --- | --- |
| `multi_tool_agent/agent.py` | ADK starter with weather and current-time tools | Existing source; live ADK/model not qualified in this candidate. |
| `multi_tool_agent/ADK_Multi_Agent/` | ADK MasterAgent delegating Redis/MongoDB, calendar/mail and yfinance tools | Contains historical provider prototypes. Do not run or import against real services until each adapter, dependency, write control and authorization is verified. |
| `YahooFinance_LLM_Agents/main.py` | LangGraph stock search/news; additional ticker attribute tool functions | Empty function/syntax repaired; direct entry requires explicit live opt-in and an authorized OpenAI key. Only search and news remain registered in the historical live loop. No live request tested. |
| `GoogleFinance/test.py` | LangGraph, Google Finance/SerpAPI and Scholar research | Historical prototype, dependency/API/auth gates not verified. |
| `Langchain_google_calender/` | Historical Microsoft 365 calendar prototype identified in the old README | Unresolved gitlink, no recoverable content in a normal parent clone. Preserved exactly; use the local fixture calendar route instead. Related Microsoft calendar prototype source exists in the ADK module, but is not equivalent to the missing linked commit. |
| `multi_tool_agent/ADK_Multi_Agent/Gcalendar_langchchain server/` | Historical LangGraph/A2A Google Calendar service | Separate prototype; authorized provider OAuth and tool/write qualification required. |
| `ClaudeClient/` | FastMCP stdio tools for MongoDB CRUD and Tavily search | Historical source; requires an independently authorized local DB and search provider. Not run here. |

### Live provider gate

`agentic-workflows --provider live demo` deliberately fails before any provider SDK is imported or credential is requested. Live integration is a separate, unqualified route. The historical scripts may authenticate, issue provider requests, expose write tools, create drafts or send mail if enabled. Their runnable/provider-initializing entry points now require `AI_AGENTIC_ENABLE_LIVE=1` as an explicit opt-in; it does **not** provide credentials, authorize a destructive tool call, or establish readiness. Never enable it merely to run local tests.

Keep provider dependencies in separate environments. The older `multi_tool_agent/requirement.txt` and `YahooFinance_LLM_Agents/requirements.text` are UTF-16 historical dependency snapshots, not complete tested root installers. Several per-module `pyproject.toml` files are skeletons. Before any live execution, qualify current ADK/LangChain/LangGraph/MCP and provider package versions, exact model/API availability, scope and auth, then test against approved synthetic/sandbox data. Libraries historically imported include Google ADK/GenAI, LiteLLM, O365, LangChain community and provider adapters, LangGraph, yfinance, SerpAPI, pymongo, requests, FastMCP and python-dotenv.

Never commit credentials, real account data, OAuth tokens or API keys. The root local runner does not load `.env` or token files. Example fixture JSON is explicitly synthetic. No real event or message sending, financial advice/trades, database mutations, deployment or release was qualified in this review candidate.

## License

The original repository README identifies the project as MIT licensed. This candidate does not change that declaration; the retrieved source tree does not include a standalone license file.
