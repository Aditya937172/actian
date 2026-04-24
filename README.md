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

Here is the content from the page, structured bullet-wise, with the "How To Run" section excluded:

**Vision**
- ActianExchange is an offline-first multi-agent crypto intelligence terminal where every market insight, agent report, and chat answer is grounded in Actian VectorAI memory instead of fragile live API dependencies.

**Project Description**
- ActianExchange is an offline-first crypto market intelligence terminal built for traders, analysts, and research workflows.
- It uses 6 specialist agents:
  - Market Agent for price structure and trend
  - Funding Agent for carry and crowding
  - Liquidation Agent for forced-flow pressure
  - Sentiment Agent for attention and discussion momentum
  - Narrative Agent for the dominant market story
  - Orderbook Agent for liquidity balance and wall pressure
- A frontdesk synthesis layer combines all 6 agents into one final desk decision so users get one clear view instead of scattered raw signals.
- The product supports three main workflows:
  - market overview for quick understanding
  - deep agent-level investigation through workspace panels
  - all-markets comparison for scanning opportunities
- Each market view includes:
  - desk signal
  - conviction level
  - supporting themes
  - chart-style evidence
  - per-agent reporting
  - chat-based follow-up analysis
- The goal is not just to show numbers, but to explain why a market setup looks bullish, bearish, or neutral in a structured way.
- The dashboard is designed to remain useful locally without depending on fragile live external APIs.

**How We Use Actian**
- Actian VectorAI is the core intelligence and retrieval layer of the project.
- We store crypto market documents in Actian with metadata such as:
  - symbol
  - agent
  - document type
  - verdict
  - report text
  - supporting payload
- We index multiple types of memory into Actian:
  - frontdesk summaries
  - current agent reports
  - agent reference documents
  - all-markets board summaries
  - system guidance documents for each specialist agent
- Every agent panel retrieves context from Actian before presenting its result.
- Retrieval is prioritized so each agent first uses:
  - same-symbol memory
  - same-agent memory
  - then broader semantically relevant documents
- This keeps each agent focused on its own niche instead of drifting into unrelated context.
- The main dashboard is also powered through Actian-backed data:
  - overview cards
  - per-market desk summaries
  - all-markets board
  - agent workspaces
- The chat system is Actian-grounded as well.
- When a user asks a question, the system retrieves relevant memory from Actian and uses that retrieval as the basis for the response.
- This makes the app:
  - explainable
  - retrieval-driven
  - locally usable
  - consistent across all screens
- In short, Actian is used for:
  - storing market intelligence
  - retrieving contextual evidence
  - grounding agent outputs
  - powering dashboard state
  - enabling offline-first behavior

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
