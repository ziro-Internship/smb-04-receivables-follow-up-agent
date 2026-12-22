# Data Card (Day 4)

## What
This dataset represents a small business receivables follow-up system. It contains synthetic customer, invoice, payment, reminder, and payment promise records for testing the AI Receivables Follow-up Agent.

## How made
Generated using `scripts/generate_data.py` with Python Faker (`en_IN` locale) and random Python data generation.

- Seed: 42
- Command: `python scripts/generate_data.py --rows 200`
- Faker generates Indian-style names.
- Synthetic email addresses use the `example.com` domain.
- Cities include Hyderabad, Bengaluru, Chennai, Pune, Mumbai, Delhi, Vijayawada, Visakhapatnam, Guntur, and Kochi.
- No external LLM was used.

## Rows

| Table | Records |
|---|---:|
| Customers | 200 |
| Invoices | 200 |
| Payments | 88 |
| Reminders | 163 |
| Payment Promises | 163 |

## Real data?
No. The dataset is generated for testing and demonstration only. It does not intentionally use real customer records. Contact details must never be used to contact anyone.

## Known gaps
- The dataset is synthetic and does not represent actual business transactions.
- Customer and invoice scenarios are randomly generated.
- Only a limited set of Indian cities is included.
- Reminder messages are not fully generated; only reminder details and statuses are stored.
- Payment promise statuses are simulated and are not verified against actual payments.
- Real business workflows, customer responses, and payment gateway integrations are not included.

## Intended use
This dataset can be used to test invoice tracking, overdue payment identification, reminder preparation, payment promise tracking, and human approval workflows for the AI agent.