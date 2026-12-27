
# SMB-04 · Receivables Follow-up Agent

An AI-powered receivables assistant that helps small and medium-sized businesses track outstanding invoices, monitor overdue payments, record customer payment promises, and prepare payment reminders.

Built as part of the **Ziro.digital 20-Day AI Agent Internship**.

## Who Uses It

This agent is designed for small and medium-sized businesses (SMBs) that sell products or services on credit.

Main users:
- Business owners
- Finance managers
- Accountants
- Accounts receivable employees

These users often rely on Excel, email, and WhatsApp to manage invoices and payment follow-ups.

## The Problem

Manual invoice tracking and payment follow-ups create several challenges:
- Payment reminders may be forgotten.
- Employees spend time checking due dates and contacting customers.
- Customer promises to pay may not be recorded.
- Overdue invoices are difficult to prioritize.
- Delayed payments affect business cash flow.

The agent helps organize receivables information and makes follow-up activities easier.

## Key Features

- **Invoice Tracking:** Find invoices and retrieve outstanding balances.
- **Payment Status:** Search paid and unpaid invoices.
- **Ageing Analysis:** Group outstanding invoices into:
  - 0–30 days
  - 31–60 days
  - 61–90 days
  - Above 90 days
  - Not yet overdue
- **Payment Tracking:** Look up payment transaction records.
- **Promise-to-Pay Tracking:** Record customer-promised payment dates and notes.
- **Reminder Drafting:** Prepare payment reminders for review.
- **Demo Payment Links:** Generate a demonstration payment URL using the exact outstanding invoice balance. These links do not process real payments.
- **Human Approval:** Require approval before protected message and reminder actions.

## How It Works

The agent receives a user request, decides whether a tool is needed, and uses the appropriate tool to retrieve or process information.

Safe information-retrieval tools can run directly. Protected message and reminder actions go through a human approval step.

```mermaid
flowchart TD
    A([START]) --> B[Agent]
    B --> C{Tool call required?}
    C -->|No| H([END])
    C -->|Safe tool| D[Tools]
    D --> B
    C -->|Protected action| E[Human Approval]
    E -->|Approved| F[Execute Tool]
    E -->|Rejected| G[Cancel Action]
    F --> B
    G --> B
```

## Tools

| Tool | Purpose |
|---|---|
| `lookup_record` | Search customer records |
| `lookup_invoice` | Find invoice records |
| `search_invoices` | Search invoices by payment status |
| `get_outstanding_bills` | Retrieve outstanding invoices |
| `compute_ageing` | Calculate overdue days and group invoices by ageing |
| `draft_reminder` | Prepare payment reminders |
| `lookup_payment` | Find payment transaction records |
| `search_payment_promises` | Search recorded payment promises |
| `log_promise_to_pay` | Record a customer's promised payment date |
| `create_payment_link` | Generate a demo payment link |
| `get_invoice_document` | Retrieve invoice and customer details |
| `send_message` | Process a demo message action after approval |
| `send_reminder` | Process a demo reminder action after approval |

## Safety and Human Approval

The agent follows human-in-the-loop principles.

- Protected message and reminder actions require human approval.
- Rejected actions must not be executed.
- Financial information must be verified using available tools.
- Outstanding balances are calculated using invoice amount minus paid amount.
- Synthetic data is used for demonstration.
- Demo tools do not claim real email or WhatsApp delivery.
- Demo payment links cannot process real payments.
- The agent must not invent invoice records, customer details, or payment information.

## Technology Stack

- Python
- LangChain
- LangGraph
- Pydantic
- Pytest
- Ruff
- YAML
- JSON

## Project Setup

### 1. Clone the repository

```bash
git clone https://github.com/ziro-Internship/smb-04-receivables-follow-up-agent.git
cd smb-04-receivables-follow-up-agent
```

### 2. Create a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Copy `.env.example` to `.env` if you need to configure a model provider and API key.

The project also supports its configured offline mode.

### 5. Run the agent

Terminal chat:

```bash
python -m app.graph
```

Run the API:

```bash
uvicorn app.api:app --reload
```

The API is available at:

`http://localhost:8000`

## Testing and Evaluation

Run the complete automated test suite:

```bash
pytest -q
```

Run scripted agent evaluations:

```bash
python evals/run_evals.py
```

The evaluation script generates a report at:

`evals/report.md`

### Latest Validation Results

| Check | Result |
|---|---:|
| Automated Python tests | 51 passed |
| Scripted evaluation conversations | 22/22 passed |
| Evaluation pass rate | 100% |
| Ruff checks on updated files | Passed |

**Evaluation note:** The scripted evaluation uses the local `OfflineLLM` setup. It is a deterministic local evaluation, not a live Gemini evaluation.

## Deployment

Docker deployment configuration is provided.

```bash
docker compose up --build
```

## Repository Structure

| Path | Description |
|---|---|
| `app/` | Agent application and tools |
| `app/tools/` | Invoice, payment, ageing, and reminder tools |
| `app/prompts/` | Agent system instructions |
| `tests/` | Automated tests |
| `evals/` | Scripted evaluation conversations and runner |
| `data/` | Synthetic sample data |
| `scripts/` | Data generation scripts |
| `PROBLEM.md` | Problem statement and user stories |
| `DESIGN.md` | Agent architecture and approval workflow |
| `DATA_SCHEMA.md` | Data structure and schema |
| `DATA_CARD.md` | Synthetic dataset documentation |
| `EVALS.md` | Evaluation documentation |
| `Dockerfile` | Container configuration |
| `docker-compose.yml` | Docker Compose configuration |

## Project Goal

The goal is to reduce manual receivables follow-up work, improve overdue invoice visibility, track customer payment promises, and keep humans in control of important customer communications.
---
**Project:** SMB-04 Receivables Follow-up Agent
**Program:** Ziro.digital 20-Day AI Agent Internship