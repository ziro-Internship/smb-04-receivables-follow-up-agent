# SMB-04 · Receivables Follow-up Agent

An AI-powered receivables assistant that helps distributors and small/medium businesses (SMBs) track unpaid invoices, calculate overdue ageing buckets, generate demo payment links, log payment promises, and prepare payment reminders — with **human-in-the-loop approval** before sending any protected message or reminder.

Built as part of the **Ziro.digital 20-Day AI Agent Internship**.

## Live Demo

- **Web Chat UI:** [https://receivables-follow-up-agent.onrender.com/](https://receivables-follow-up-agent.onrender.com/)
- **Health Check:** [https://receivables-follow-up-agent.onrender.com/health](https://receivables-follow-up-agent.onrender.com/health) (`{"ok":true}`)
- **Active Client Config:** [https://receivables-follow-up-agent.onrender.com/client](https://receivables-follow-up-agent.onrender.com/client)

> **Note:** Hosted on Render's free tier (Singapore region). If idle for ~15 minutes, the first load takes ~30–50 seconds to wake up. All customer data, reminders, and payment links run in safe **demo mode** using synthetic data.

---

## Who Uses It & The Problem

Distributors and B2B businesses sell goods on **30–90 day credit**. Manual payment follow-ups break down because:
- Owners hesitate to chase overdue payments and reminders get forgotten.
- Customer promises (like *"I'll pay next Friday"*) get lost in chats or spreadsheets.
- Overdue invoices are hard to prioritize by ageing bucket.
- Delayed collections tie up working capital.

**Primary users:** Business owners, finance managers, accounts executives, and sales reps.

---

## System Architecture

```mermaid
flowchart LR
    subgraph Channels["User Channels"]
        WEB["Web Chat UI (app/static/index.html)"]
        TG["Telegram Bot (app/telegram_bot.py)"]
        HTTP["REST Client (/chat, /approve, /client, /health)"]
    end

    subgraph Runtime["FastAPI Service (app/api.py)"]
        CFG["Client Config Loader (app/config.py)"]
        YAML["config/client.yaml or client_second.yaml"]
        GRAPH["LangGraph Workflow (app/graph.py)"]
        RAG["Doc Retrieval / RAG (app/retrieval.py)"]
        LLM["LLM Router (OfflineLLM or Gemini)"]
        HITL["Approval Gate (needs_approval)"]
        TOOLS["13 Receivables Tools (app/tools/)"]
        DATA["Synthetic Ledger (data/sample.json)"]
    end

    subgraph Obs["Observability & Ops"]
        TRACE["Tracing (app/tracing.py)"]
        LF["Langfuse Cloud (optional) / LocalTraceCollector"]
        DOCKER["Docker + Render (Dockerfile, docker-compose.yml)"]
    end

    WEB --> Runtime
    TG --> GRAPH
    HTTP --> Runtime
    YAML --> CFG
    CFG --> GRAPH
    CFG --> HTTP
    GRAPH --> RAG
    GRAPH --> LLM
    GRAPH --> HITL
    HITL -->|Approved or Safe| TOOLS
    TOOLS <--> DATA
    GRAPH --> TRACE
    TRACE --> LF
    DOCKER -.-> Runtime
```

### LangGraph Human-in-the-Loop Workflow

```mermaid
flowchart TD
    A(["START"]) --> B["Agent Node (RAG + Client Context + LLM Retry)"]
    B --> C{"Tool call required?"}
    C -->|No| H(["END"])
    C -->|Yes| D["Approval Node (check active client needs_approval)"]
    D -->|"Protected & not approved"| E["Pause: pending_action saved"]
    E --> H
    D -->|"Safe or human approved"| F["Tools Node (execute tool)"]
    F --> B
```

Every tool call passes through the `approval` node. If the tool is listed in the active client's `needs_approval` policy (for example `send_message` and `send_reminder`, or `create_payment_link` for stricter clients), execution pauses cleanly until a human approves or rejects.

---

## Key Features

- **Invoice & Customer Tracking:** Look up customers, invoices, customer documents, and filter by status (`unpaid`, `paid`, `overdue`).
- **Ageing Analysis:** Dynamically calculates overdue days and buckets outstanding invoices into `0-30 days`, `31-60 days`, `61-90 days`, `Above 90 days`, and `Not yet overdue`.
- **Payment & Promise Tracking:** Look up payment transactions, search existing promises, and record new promised payment dates (`log_promise_to_pay`).
- **Safe Demo Payment Links:** Generate test payment links (`payments.example.test`) for the exact outstanding balance — refusing links for already-paid invoices.
- **Reminder Drafting & Approval:** Draft reminders freely; require human approval before executing `send_reminder` or `send_message`.
- **Langfuse Tracing & Evals (Day 14–15):** Optional Langfuse SDK v3–v5 callback integration (`app/tracing.py`) plus `LocalTraceCollector` outputting per-case span/latency traces to `evals/traces.json`.
- **Production Docker Deployment (Day 16):** Non-root container user (`appuser`), `.dockerignore`, dynamic `${PORT:-8000}`, `/health` healthcheck, persistent `./data` volume, and Render blueprint (`render.yaml`).
- **Zero-Code Client Adoption (Day 17):** Swap business name, city, credit terms, channels, tone, escalation owner, and `needs_approval` rules purely via `CLIENT_CONFIG_PATH` YAML — verified with two client configs and automated swap tests (`ADOPTION.md`).

---

## Tools (13 Total)

| Tool | Purpose | Default Approval |
|---|---|---|
| `lookup_record` | Search customer records by name or city | No |
| `lookup_invoice` | Find invoices by invoice ID or customer ID | No |
| `search_invoices` | Search invoices by payment status | No |
| `get_invoice_document` | Retrieve invoice together with customer details | No |
| `get_outstanding_bills` | Retrieve all invoices with remaining balance | No |
| `compute_ageing` | Calculate overdue days or group all bills into ageing buckets | No |
| `lookup_payment` | Find payment transaction records | No |
| `search_payment_promises` | Search recorded payment promises | No |
| `log_promise_to_pay` | Record a customer's promised payment date and note | No |
| `create_payment_link` | Generate a demo payment link for exact balance | Configurable (`No` for Client 1, `Yes` for Client 2) |
| `draft_reminder` | Draft a payment reminder without sending | No |
| `send_message` | Process a demo message action after approval | **Yes** |
| `send_reminder` | Process a demo reminder action after approval | **Yes** |

---

## Technology Stack

- **Agent & LLM:** LangGraph, LangChain, Pydantic, `OfflineLLM` (default demo), Gemini (`langchain-google-genai`, optional)
- **API & Channels:** FastAPI, Uvicorn, Web Chat UI (HTML/JS), `python-telegram-bot`
- **Observability & Quality:** Langfuse (optional), Pytest, Ruff, YAML eval runner (`evals/run_evals.py`), GitHub Actions CI
- **Deployment & Config:** Docker, Docker Compose, Render, `config/client.yaml`

---

## Project Setup

### 1. Clone and install

```bash
git clone https://github.com/ziro-Internship/smb-04-receivables-follow-up-agent.git
cd smb-04-receivables-follow-up-agent
python -m venv .venv
.venv\Scripts\Activate.ps1   # Windows PowerShell
pip install -r requirements.txt
```

### 2. Configure environment (optional)

Copy `.env.example` to `.env`:
- Leave `LLM_MODEL` unset to run in deterministic offline mode (`OfflineLLM`), or set `LLM_MODEL=google_genai:gemini-2.5-flash` with `GOOGLE_API_KEY`.
- Add `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` to stream live traces to Langfuse Cloud.
- Set `CLIENT_CONFIG_PATH=config/client_second.yaml` to swap to the second client profile without editing code.

### 3. Run the app

**FastAPI + Web Chat UI:**
```bash
uvicorn app.api:app --reload
# Open http://localhost:8000
```

**Docker Compose:**
```bash
docker compose up --build -d
curl http://localhost:8000/health
curl http://localhost:8000/client
```

**Telegram bot (requires `TELEGRAM_BOT_TOKEN` in `.env`):**
```bash
python -m app.telegram_bot
```

---

## 5-Minute Live Demo Walkthrough

Try these commands one at a time at `https://receivables-follow-up-agent.onrender.com/` (or `http://localhost:8000`):

1. `compute ageing report` — groups unpaid bills into ageing buckets with counts and totals.
2. `check ageing for INV002` — calculates live overdue days and bucket (`31-60 days`).
3. `create payment link for INV001` — generates a safe demo URL for exact balance (`INR 40,000`).
4. `generate payment link for INV014` — paid-invoice guardrail refuses to generate a link.
5. `draft payment reminder for INV001` — drafts a reminder safely without asking approval.
6. `send reminder: INV001` → click **Reject** (cancels cleanly), then repeat → click **Approve** (`approved_demo_reminder_processed`).
7. `log promise for INV001 on 2027-01-15` — records a customer payment promise.
8. Open `/client` to show active YAML client configuration (`Sri Lakshmi Agro Distributors`, Hyderabad).

---

## Testing, Evals & CI

```bash
pytest -q
python evals/run_evals.py
ruff check app evals tests
```

### Latest Validation Results

| Check | Result |
|---|---:|
| Automated Python tests (`pytest -q`) | **63 passed** |
| Scripted evals — Day 15 before fixes | 25/32 passed (78%) |
| **Scripted evals — latest (`evals/run_evals.py`)** | **32/32 passed (100%)** |
| Ruff lint check (`app`, `evals`, `tests`) | **All checks passed** |
| GitHub Actions CI | **Passing** |

> **Honest note:** Scripted evaluations and the free-tier public demo run using deterministic `OfflineLLM` and synthetic sample data. Live reminders, payment links (`payments.example.test`), and Langfuse Cloud export are configured safely as demo/opt-in integrations.

---

## Repository Structure

| Path | Description |
|---|---|
| `app/api.py` | FastAPI server (`/chat`, `/approve`, `/health`, `/client`) |
| `app/graph.py` | LangGraph workflow, RAG injection, retry logic, and approval gate |
| `app/llm.py` | `OfflineLLM` rule-based router and live LLM loader |
| `app/config.py` | Client YAML loader (`CLIENT_CONFIG_PATH`) and prompt formatter |
| `app/tracing.py` | Optional Langfuse SDK v3–v5 callback wrapper + `LocalTraceCollector` |
| `app/retrieval.py` | Lightweight Markdown RAG retrieval |
| `app/telegram_bot.py` | Telegram channel with Approve/Reject inline buttons |
| `app/tools/` | 13 receivables, ageing, payment, promise, and messaging tools |
| `app/static/index.html` | Web chat demo interface |
| `config/client.yaml` | Primary client config (Hyderabad agro distributor) |
| `config/client_second.yaml` | Second client config for swap test (Pune electrical wholesaler) |
| `data/sample.json` | Synthetic customers, invoices, payments, and promises |
| `evals/` | 32-case `conversations.yaml`, `run_evals.py`, and `traces.json` |
| `tests/` | Unit, API, graph, tracing, and second-client swap tests (63 total) |
| `Dockerfile`, `docker-compose.yml`, `.dockerignore` | Hardened container build and local deployment |
| `render.yaml`, `DEPLOY.md` | Cloud Docker deployment blueprint and guide |
| `EVALS.md` | Eval Report v2 & Langfuse tracing report |
| `ADOPTION.md` | Client adoption kit and swap-test results |
| `PROBLEM.md`, `DESIGN.md`, `DATA_SCHEMA.md`, `DATA_CARD.md` | Core internship specs and design docs |

---

**Project:** SMB-04 Receivables Follow-up Agent
**Program:** Ziro.digital 20-Day AI Agent Internship
