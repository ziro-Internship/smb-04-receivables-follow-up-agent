# Day 15 - Eval Report v2 & Tracing

## Overview

In Day 15, optional **Langfuse tracing** was integrated across the agent graph, API, Telegram bot, and evaluation runner, and the scripted evaluation suite was expanded to cover **all 13 tools**, approval guardrails, phrasing variants, and edge cases.

### Summary Comparison

| Version | Suite Size | Passed | Failed | Pass Rate | Avg Latency |
|---|---:|---:|---:|---:|---:|
| Day 14 (Eval Report v1) | 22 | 22 | 0 | 100% | N/A |
| Day 15 (v2, before fixes) | 32 | 25 | 7 | 78% | 64.01 ms |
| **Day 15 (v2, after fixes)** | **32** | **32** | **0** | **100%** | **40.30 ms** |

Automated unit test suite (`pytest -q`): **58 passed** (up from 51).
Lint check (`ruff check app evals tests`): **All checks passed**.

## Langfuse Tracing Setup

A dedicated tracing helper was added at `app/tracing.py`:

- **Opt-in Langfuse callbacks (`get_langfuse_callbacks`):** Reads `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, and `LANGFUSE_HOST` (or `LANGFUSE_BASE_URL`). Supports Langfuse SDK v3-v5 (`langfuse.langchain.CallbackHandler`) and falls back to v2 (`langfuse.callback.CallbackHandler`) if needed. Gracefully returns `[]` when keys are missing or placeholder values are detected so CI and offline runs never break.
- **Shared run configuration (`build_run_config`):** Attaches `thread_id` (`langfuse_session_id`), `user_id`, `run_name`, `tags`, and callbacks uniformly across:
  - `app/api.py` (`/chat` and `/approve`)
  - `app/telegram_bot.py` (`handle_message` and `handle_approval`)
  - `evals/run_evals.py` (every scripted eval case)
- **Callback propagation in `app/graph.py`:** Updated `agent(state, config)` and `_invoke_model(...)` so LangChain/Langfuse callbacks flow through `model_with_retry` into live chat models while remaining compatible with lightweight mock LLMs (`OfflineLLM`, `FlakyLLM`).
- **Local trace collector (`LocalTraceCollector`):** Captures in-memory span counts, tool spans, error counts, and per-case latencies during evaluation runs and writes structured output to `evals/traces.json`.
- **Safe flush (`flush_langfuse`):** Flushes buffered Langfuse events at the end of `evals/run_evals.py` without failing the run.

### Enabling Live Langfuse Cloud Traces

Add your keys to `.env` (never commit `.env`):

```env
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_HOST=https://cloud.langfuse.com
```

Note: This report was generated in **local trace collector mode** (`LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` are not currently set in `.env`) using deterministic `OfflineLLM`. Once Langfuse keys are added to `.env`, running the API, Telegram bot, or `python evals/run_evals.py` streams full traces to your Langfuse project automatically.

## Failures Found & Fixes Applied

Expanding `evals/conversations.yaml` from 22 to 32 unique cases (removing the duplicate `"find Hyderabad"` case and adding coverage for the newly introduced receivables tools and phrasing/edge cases) uncovered **7 real failures**:

| Failed Case (Before) | Failure Observed | Root Cause | Fix Applied |
|---|---|---|---|
| `send-reminder-colon-syntax` | Called `send_message` instead of pausing on `send_reminder` | `app/graph.py` shortcut regex matched `send reminder: INV001` as recipient `"reminder"` | Excluded reminder prefixes (`reminder`, `payment reminder`, `a reminder`, `a payment reminder`) from the `send_message` shortcut in `app/graph.py` |
| `outstanding-bills-all` | No tool called | `OfflineLLM` lacked routing for `get_outstanding_bills` | Added `outstanding bills/invoices` route in `app/llm.py` before generic invoice lookup |
| `compute-ageing-all` | No tool called | `OfflineLLM` lacked routing for `compute_ageing` | Added `ageing`/`aging`/`how overdue` route in `app/llm.py` (empty args for full summary) |
| `compute-ageing-single` | Called `lookup_invoice` instead of `compute_ageing` | Generic invoice routing ran before ageing routing | Moved `compute_ageing` route ahead of `lookup_invoice` and extracted `invoice_id` |
| `create-payment-link-unpaid` | Called `lookup_payment` instead of `create_payment_link` | Generic `payment` match captured `"payment link"` queries | Added `create_payment_link` route ahead of `lookup_payment` in `app/llm.py` |
| `create-payment-link-paid` | Called `lookup_payment` instead of `create_payment_link` | Same root cause as above | Fixed by the same `create_payment_link` route; verified `"fully paid"` reply |
| `log-promise-to-pay` | Called `search_payment_promises` instead of `log_promise_to_pay` | Promise search route ran before promise logging | Added `log_promise_to_pay` route ahead of `search_payment_promises`, parsing `invoice_id` and `YYYY-MM-DD` date |

In addition, `evals/run_evals.py` now supports `isolate_data: true` so `log-promise-to-pay` tests against a temporary copy of `data/sample.json` without mutating the repository dataset.

## Test Coverage (32 Cases)

- Customer lookup by city (`Hyderabad`, `Bengaluru`) and customer name (`Aryan Maharaj`)
- Invoice lookup by invoice ID, customer ID, future due invoice, and partially paid invoice
- Invoice document retrieval (`get_invoice_document`)
- Payment transaction lookup by payment ID and invoice ID (`lookup_payment`)
- Payment promise search (`search_payment_promises`) and logging (`log_promise_to_pay`)
- Outstanding bills listing (`get_outstanding_bills`)
- Ageing calculation for all buckets and for a single invoice with argument verification (`compute_ageing`)
- Demo payment link generation for unpaid and already-paid invoices (`create_payment_link`)
- Reminder drafting for unpaid and already-paid invoices (`draft_reminder`)
- Human-in-the-loop approval gates for `send_message`, `send_reminder`, and `"send reminder: INV001"` syntax
- Invoice status searches (`unpaid`, `paid`, `overdue`)
- Small talk, whitespace-only/empty message handling, and unknown request fallback

## Detailed Results (Eval Report v2)

Generated by `python evals/run_evals.py` (full trace spans saved in `evals/traces.json` and mirrored in `evals/report.md`):

- Total cases: **32**
- Passed: **32**
- Failed: **0**
- Pass rate: **100%**
- Average latency: **40.30 ms**
- Tracing mode: **local trace collector only (LANGFUSE keys not set)**

All 32 cases passed with 0 tool/chain errors recorded by `LocalTraceCollector`.

## How to Run

From the project root:

```bash
pip install -r requirements.txt
pytest -q
python evals/run_evals.py
ruff check app evals tests
```
