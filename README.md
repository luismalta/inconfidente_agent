# inconfidente-agent

![Python](https://img.shields.io/badge/python-3.12.3-blue)
![LangGraph](https://img.shields.io/badge/LangGraph-1.0-orange)

LangGraph-based **Text-to-SQL agents** that answer natural-language questions
over a Brazilian municipal public-finance database (Minas Gerais). Given a
question in Portuguese, an agent produces a PostgreSQL query, executes it, and
self-corrects on errors.

This package is a **library**: every agent exposes a uniform
`run_workflow(question: str) -> State` entry point and is consumed by the
[`inconfidente_benchmark`](../inconfidente_benchmark) evaluation framework. A
small `main.py` is provided for ad-hoc, single-question runs.

## Features

- **Multiple agent strategies** behind one interface — from a single-call
  baseline to the full DIN-SQL pipeline with schema linking, question routing,
  and error correction.
- **Pluggable LLM providers** — Ollama, and any OpenAI- or Anthropic-compatible
  endpoint (local LM Studio by default, or the real Anthropic API).
- **Tool-augmented execution** — agents can introspect the schema, list the
  available cities, and run SQL against the live database.
- **Configurable context** — `context_mode` controls how much schema/domain
  information is injected into prompts (`full`, `ddl_only`, `enxuto`).
- **Typed state** — every workflow returns a `State` `TypedDict` with the
  generated `query`, the execution `result`, and error bookkeeping.

## Agents

All production agents extend `AgentInterface` and share the same
`run_workflow` / `State` contract.

| Agent              | Module                          | Strategy |
|--------------------|---------------------------------|----------|
| `Din`              | `agents/din_agent.py`           | DIN-SQL pipeline: schema linking → question classification (easy / non-nested / nested) → SQL generation on the matching route → self-correction → execution with error correction (up to 3 retries). |
| `DinFinetuned`     | `agents/din_finetuned_agent.py` | Same pipeline, tuned for a fine-tuned model that emits structured output. |
| `ReactAgent`       | `agents/react_agent.py`         | ReAct loop: an LLM with bound tools (`execute_sql`, `get_schemas_info`, `get_available_cities`) iterates until it stops calling tools. |
| `Raw`              | `agents/raw_agent.py`           | Single call — question + schema → SQL, no pipeline. Baseline for the floor of the task. |
| `DinAblation`      | `agents/din_ablation.py`        | `Din` subclass that toggles individual pipeline stages off via flags, to measure each stage's contribution. |
| `DinTeacherCapture`| `agents/din_teacher_capture.py` | `Din` subclass that records the model's per-stage reasoning into an instance buffer, used to capture chain-of-thought traces for distillation. |

`agents/legacy_agents/` holds older zero-shot / few-shot / CoT implementations.
They are kept for reference and are **not** used by the benchmark.

## Project structure

```
.
├── example.env                          # Template for DB credentials
├── pyproject.toml                       # Manifest (deps, scripts, tooling)
├── src/inconfidente_agent/
│   ├── main.py                          # Ad-hoc single-question runner
│   ├── state.py                         # State TypedDict (workflow I/O)
│   ├── agents/
│   │   ├── agent_interface.py           # Abstract base: LLM init + providers
│   │   ├── din_agent.py                 # Din (DIN-SQL pipeline)
│   │   ├── din_finetuned_agent.py       # DinFinetuned
│   │   ├── din_ablation.py              # DinAblation
│   │   ├── din_teacher_capture.py       # DinTeacherCapture
│   │   ├── raw_agent.py                 # Raw baseline
│   │   ├── react_agent.py               # ReactAgent
│   │   └── legacy_agents/               # Zero/few-shot (unused by benchmark)
│   ├── prompts/                         # Prompt templates, one per DIN stage
│   ├── response_parsers/                # Pydantic parsers for structured output
│   ├── tools/postgres.py                # execute_sql, get_schemas_info, get_available_cities
│   ├── db_connections/                  # PostgreSQL / Snowflake connections
│   ├── external_knowledge/              # DOMAIN_CONTEXT (city maps, table notes)
│   └── mcp_servers/                     # MCP server wrappers
└── logs/                                # Runtime logs (git-ignored)
```

## Prerequisites

- **Python 3.12.3** (exact version required)
- **uv** package manager ([install](https://docs.astral.sh/uv/getting-started/installation/))
- A **PostgreSQL** database reachable via the `DB_*` variables below, holding
  the schema the agents query (`receita`, `detalhes_despesa`, `item_despesa`,
  `fatura_despesa`).
- An **LLM endpoint**: an Ollama server, or an OpenAI/Anthropic-compatible
  server such as LM Studio (default `http://localhost:1234`).

## Configuration

Copy `example.env` to `.env` and fill in the database connection:

```dotenv
DB_USER=...
DB_PASSWORD=...
DB_HOST=localhost
DB_PORT=5432
DB_NAME=inconfidente_llm
```

To talk to the **real Anthropic API** (instead of the local endpoint), set
`ANTHROPIC_API_KEY` and construct the agent with `provider="anthropic"` and
`real_api=True`.

## Usage

### As a library

```python
from inconfidente_agent.agents.din_agent import Din

agent = Din(provider="ollama", model="qwen3:14b", temperature=0.0)
state = agent.run_workflow("Quantas licitações houve em Tiradentes em 2025?")

print(state["query"])    # generated SQL
print(state["result"])   # execution result
print(state["error"])    # bool
```

Provider selection (via `AgentInterface`):

| provider    | backend                                    | default endpoint            |
|-------------|--------------------------------------------|-----------------------------|
| `ollama`    | `ChatOllama`                               | local Ollama                |
| `openai`    | OpenAI-compatible (`init_chat_model`)      | `http://localhost:1234/v1`  |
| `anthropic` | `ChatAnthropic` (OpenAI-compatible)        | `http://localhost:1234`     |

`context_mode` (constructor kwarg) controls the content injected into
`{schemas_info}`:

- `full` *(default)* — DDL + `DOMAIN_CONTEXT`
- `ddl_only` — raw DDL only
- `enxuto` — `DOMAIN_CONTEXT` only (no DDL)

### Ad-hoc run

`main.py` runs a single hard-coded question (edit the file to change it):

```bash
uv sync
uv run inconfidente-agent      # runs src/inconfidente_agent/main.py
```

## The `State` contract

`run_workflow` returns a `State` `TypedDict`. The fields most consumers read:

| field                     | meaning                                        |
|---------------------------|------------------------------------------------|
| `query`                   | the generated SQL                              |
| `result`                  | the execution result                           |
| `error` / `error_message` | whether execution failed, and why              |
| `question_category`       | DIN classification (easy / non-nested / nested)|
| `schema_linking_output`   | linked tables/columns                          |
| `correction_attempts`     | number of error-correction retries             |

## Database schema note

The expense tables use a **three-column composite key**; the `ano` column is
`VARCHAR` and must always be compared as a string:

```sql
detalhes_despesa.numero    = item_despesa.numero_despesa
detalhes_despesa.ano       = item_despesa.ano_despesa   -- VARCHAR: WHERE ano = '2025'
detalhes_despesa.municipio = item_despesa.municipio
```

The same pattern applies to `fatura_despesa`.

## Development

```bash
uv run ruff check src/
uv run ruff format src/
```
