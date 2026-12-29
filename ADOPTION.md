# Client Adoption Kit (Day 17)

This guide explains how a new B2B distributor or wholesaler can adopt the **Receivables Follow-up Agent** in about an hour — **without editing Python code**.

All business-specific settings live in YAML (`config/client.yaml`), loaded at runtime by `app/config.py`.

---

## Quick-Start Onboarding (~1 Hour)

1. **Copy and edit the client config**
   - Update `config/client.yaml` with the business name, city, contact hours, credit terms, channels, reminder tone, escalation owner, and approval policy.
   - Or keep multiple profiles side by side and select one with `CLIENT_CONFIG_PATH=<path>`.
2. **Load customer & invoice data**
   - Export unpaid invoices, customers, payments, and payment promises from **Tally** or **Zoho Books**.
   - Map fields to the format documented in `DATA_SCHEMA.md` and save to `data/sample.json` (or the configured `data_source.path`).
3. **Configure environment variables (`.env`)**
   - Copy `.env.example` to `.env` and fill in `LLM_MODEL` and the provider API key (leave `LLM_MODEL` empty for deterministic offline demo mode).
   - Optionally add `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, and `LANGFUSE_HOST` for Langfuse tracing.
   - Optionally set `CLIENT_CONFIG_PATH=config/client.yaml`.
4. **Verify before go-live**
   ```bash
   pytest -q
   python evals/run_evals.py
   ```
5. **Deploy with Docker**
   ```bash
   docker compose up --build -d
   curl http://localhost:8000/health
   curl http://localhost:8000/client
   ```
6. **Connect messaging channels**
   - Web chat UI is live at `http://localhost:8000/` out of the box.
   - Telegram bot uses `TELEGRAM_BOT_TOKEN` (`python -m app.telegram_bot`).
   - Production WhatsApp Cloud API and Razorpay/UPI webhooks can replace the demo reminder/link tools once approved by the client.

---

## `config/client.yaml` Field Reference

| Field | Purpose | Example |
|---|---|---|
| `client_name` | Business display name injected into agent context and `/client` | `"Sri Lakshmi Agro Distributors"` |
| `business_type` | Industry description | `"B2B agro-inputs distributor"` |
| `city` | Primary operating city | `"Hyderabad"` |
| `language` | Preferred customer communication language | `"en"` |
| `timezone` | Business timezone | `"Asia/Kolkata"` |
| `contact_hours` | Allowed outreach window | `"09:00-20:00"` |
| `currency` | Invoice currency code | `"INR"` |
| `data_source` | Accounting export type and file path | `{ type: tally_export, path: data/sample.json }` |
| `credit_terms` | Default credit window and allowed range (days) | `{ default_days: 30, allowed_range_days: [30, 90] }` |
| `ageing_buckets` | Overdue bucket labels | `["0-30 days", "31-60 days", "61-90 days", "Above 90 days"]` |
| `channels` | Primary and secondary outreach channels | `{ primary: whatsapp, secondary: email }` |
| `reminder_tone` | Default tone (`polite`, `formal`, etc.) | `"polite"` |
| `bucket_tones` | Tone progression per ageing bucket | `"0-30 days": friendly`, `"61-90 days": firm_owner_review` |
| `escalation` | Approval threshold (days overdue), sales alert days, owner name/email | `overdue_days_requiring_approval: 61` |
| `payment_provider` | Payment link mode | `"razorpay_upi_demo"` |
| `greeting` | Client-branded greeting text | `"Hello! I am the Receivables Assistant for ..."` |
| `needs_approval` | Tool names that always pause for human approval | `[send_message, send_reminder]` |

### Safe Fallbacks

- If `CLIENT_CONFIG_PATH` points to a missing or unreadable file, `app/config.py` logs a warning and falls back to safe defaults (`DEFAULT_CLIENT_CONFIG`) rather than crashing.
- If `needs_approval` is omitted or empty in a custom YAML, baseline protection (`send_message`, `send_reminder`) is enforced automatically.

---

## Connecting Tally / Zoho Books Exports

Map each client export to the schema in `DATA_SCHEMA.md`:

- **Customers:** `customer_id`, `customer_name`, `email`, `phone`, `city`
- **Invoices:** `invoice_id`, `customer_id`, `amount_inr`, `paid_amount_inr`, `due_date`, `status`
- **Payments:** `payment_id`, `invoice_id`, payment amount/date fields
- **Payment promises:** `promise_id`, `invoice_id`, `customer_id`, `promised_date`, `promise_status`, `note`

---

## Second-Client Swap Test

To prove the agent works for a completely different business with **zero code changes**, this repo includes two client configs:

| Setting | Client 1 (`config/client.yaml`) | Client 2 (`config/client_second.yaml`) |
|---|---|---|
| `client_name` | Sri Lakshmi Agro Distributors | Deccan Electricals Wholesale |
| `business_type` | B2B agro-inputs distributor | B2B electrical supplies wholesaler |
| `city` | Hyderabad | Pune |
| `language` | `en` | `en-IN` |
| `contact_hours` | `09:00-20:00` | `10:00-18:30` |
| `data_source.type` | `tally_export` | `zoho_books_export` |
| `credit_terms.default_days` | `30` days (`[30, 90]`) | `45` days (`[15, 60]`) |
| `channels.primary` | `whatsapp` | `email` |
| `reminder_tone` | `polite` | `formal` |
| `escalation.owner_name` | Ravi Kumar (`61+` days) | Meera Deshmukh (`45+` days) |
| `needs_approval` | `send_message`, `send_reminder` | `send_message`, `send_reminder`, **`create_payment_link`** |

### Verified Runtime Behavior Change (Same Code, Config Swap Only)

Switching `CLIENT_CONFIG_PATH=config/client_second.yaml` changes:

1. **System prompt context (`format_client_context`):** Switches from Hyderabad / Ravi Kumar / polite / WhatsApp to Pune / Meera Deshmukh / formal / email.
2. **API profile (`GET /client`):** Returns Client 2's name, city, channels, tone, and approval list.
3. **Human-in-the-loop graph policy (`build_graph`):**
   - For **Client 1**, `"create payment link for INV001"` runs immediately (`pending_action = None`).
   - For **Client 2**, the exact same query **pauses for owner approval** (`pending_action = "create_payment_link"`) and executes only after approval (`approved = True`).

### Run the Swap Test Yourself

```powershell
# Run automated swap tests
pytest tests/test_client_adoption.py -q

# Or switch the active client when running the API
$env:CLIENT_CONFIG_PATH = "config/client_second.yaml"
uvicorn app.api:app --reload
# Check http://localhost:8000/client
```

### Latest Verification Results

- `pytest -q`: **63 passed** (includes 5 Day 17 client adoption & swap tests)
- `python evals/run_evals.py`: **32/32 passed (100%)**, avg latency **35.63 ms**
- `ruff check app evals tests`: **All checks passed**

---

## Go-Live Checklist

- [ ] `config/client.yaml` updated with real client details (no placeholders left)
- [ ] `needs_approval` reviewed with the business owner (include `send_message`, `send_reminder`, and any client-specific risky tools)
- [ ] Client invoice/customer export validated against `DATA_SCHEMA.md`
- [ ] `.env` configured locally or in the cloud host (never committed to Git)
- [ ] `GET /health` returns `{"ok": true}`
- [ ] `GET /client` matches the active client profile
- [ ] Test reminder & approval flow completed end-to-end before live outreach
