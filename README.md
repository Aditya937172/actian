# ActianExchange
> An offline-first multi-agent market intelligence terminal powered by Actian VectorAI DB.

## Quick Start

Run the project with Docker:

```bash
docker compose up --build
```

Then open:

```text
http://127.0.0.1:8000
```

On Windows, you can launch and open the browser automatically with:

```bat
start_dashboard.bat
```

ActianExchange is a local crypto intelligence terminal where every market view, agent report, and chat response is built from documents stored and retrieved in Actian VectorAI DB. There are no external market, news, alert, or model dependencies in the runtime path.

## What this project is now

ActianExchange is framed around three layers:

1. Decision layer
- A six-agent desk for market, funding, liquidation, sentiment, narrative, and orderbook analysis.

2. Memory layer
- Actian VectorAI DB stores desk playbooks, indexed live agent snapshots, and retrieval-ready local memory.

3. Offline operations layer
- The app works from local Actian-seeded crypto memory only, so the desk stays usable without external APIs or cloud services.

## Why Actian is core here

Actian VectorAI DB is not a sidecar in this project. It is used to:

- initialize a local memory corpus for every specialist agent
- store the local crypto market corpus used by the dashboard
- retrieve the nearest supporting memory blocks for every agent workspace
- ground the agent chat context with retrieved memory only
- keep the entire desk usable without external credentials

Every agent workspace now includes:

- the live agent verdict
- the direct agent explanation
- Actian retrieval blocks surfaced in the panel
- Actian-backed follow-up chat context

## Product workflow

1. The app seeds local crypto market documents into Actian VectorAI DB.
2. Each specialist agent queries Actian for its symbol-specific memory.
3. The desk builds its final signal from the retrieved agent records.
4. The UI displays the retrieved Actian evidence in the workspace rail.
5. Agent chat answers from the selected workspace plus Actian retrieval only.

## Stack

| Layer | Technology |
|---|---|
| App server | FastAPI |
| UI | Plain HTML/CSS/JS |
| Vector memory | Actian VectorAI DB |
| Embeddings | Deterministic local vector generation + vendored Actian SDK |
| Reporting | Actian-only retrieval-driven agent summaries |
| Market analytics | Local crypto market corpus stored in Actian |
| Packaging | Single-container Docker Compose |

## One-command local run

No local dependency installation is required beyond Docker Desktop.

## Included services

`docker compose up --build` starts one local container:

- `actianexchange`
  - embeds the Actian VectorAI DB server
  - starts the FastAPI app + static dashboard on port `8000`
  - stores VectorAI data in the mounted `./nexus/data` directory

## Key local files

- [Docker launcher](./docker-compose.yml)
- [Application image](./Dockerfile)
- [Windows one-click starter](./start_dashboard.bat)
- [FastAPI application entry](./actian-exchange/main.py)
- [Actian memory service](./actian-exchange/services/actian_memory.py)
- [Dashboard shell](./ui/index.html)
- [Dashboard behavior](./ui/script.js)

## Important routes

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Dashboard |
| GET | `/api/dashboard/overview` | Frontdesk overview |
| GET | `/api/dashboard/all-markets` | Market board |
| GET | `/api/dashboard/market/{symbol}` | Full desk payload for one symbol |
| POST | `/api/agent/ask` | Agent chat grounded in workspace + Actian retrieval |
| GET | `/api/health` | Health check |

## Offline-first behavior

The desk is fully local:

- crypto market records are seeded into Actian on startup
- agents retrieve only from Actian VectorAI DB
- chat answers are composed only from Actian retrieval
- no external API keys are required for normal local use

## Environment

The runtime only needs local Actian settings:

```env
VECTORAI_HOST=127.0.0.1
VECTORAI_PORT=50051
ACTIAN_COLLECTION_NAME=actianexchange_memory
```

No external API credentials are required for normal local use.

## Framing for demo / pitch

ActianExchange should be presented as:

- an AI market intelligence terminal
- with Actian VectorAI DB as the retrieval and memory core
- where every agent consults Actian memory before presenting its report
- and where the system stays usable offline because that memory is local

Short pitch:

> ActianExchange is a local multi-agent crypto desk where every signal, supporting chart, and follow-up answer is retrieved from Actian VectorAI DB.
