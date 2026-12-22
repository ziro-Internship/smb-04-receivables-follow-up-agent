# Data Card (Day 4)

## 1. What

This dataset represents a small-business receivables follow-up system. It contains synthetic customer, invoice, payment, reminder, payment promise, and customer conversation records for testing the AI Receivables Follow-up Agent.

The dataset helps test invoice tracking, overdue payment identification, reminder generation, customer response handling, payment promise tracking, and human approval workflows.

## 2. How the Data Was Generated

The dataset was generated using Python Faker, Python random data generation, and Google's Gemini model.

### Python Faker

- Locale: `en_IN`
- Generates Indian-style customer names.
- Generates synthetic email addresses using the `example.com` domain.
- Generates customer information and local context.

### Python Random Generation

Python generates:
- Customer and invoice IDs.
- Invoice amounts and dates.
- Payment records and methods.
- Reminder records and simulated statuses.
- Payment promise dates and statuses.

### Gemini LLM Generation

Gemini generates realistic fictional business conversations, including:

- Payment reminder messages.
- Customer replies to payment reminders.
- Different customer response scenarios.

Examples of response scenarios:
- Customer promises to pay by Friday.
- Customer says payment has already been made.
- Customer requests an extension.
- Customer wants to check with the accounts team.
- Customer reports a partial payment.
- Customer disputes an invoice.

Model used: `google_genai:gemini-3.5-flash-lite`

Conversations are generated in batches of 20 using the configured Gemini API.

## 3. Reproducibility

- Random seed: `42`
- Faker locale: `en_IN`
- LLM provider: Google Gemini
- Model: `gemini-3.5-flash-lite`
- Generation script: `scripts/generate_data.py`

Command used:

```bash
python scripts/generate_data.py --rows 200 --seed 42 --batch-size 20
```

The Python-generated data uses a fixed seed. LLM-generated conversational text may vary between runs.

## 4. Dataset Size

| Table | Records |
|---|---:|
| Customers | 200 |
| Invoices | 200 |
| Payments | 88 |
| Reminders | 163 |
| Payment Promises | 163 |
| Customer Conversations | 163 |

Total: 977 records across six tables.

## 5. Data Fields and Relationships

The dataset contains six related tables:

1. Customers
2. Invoices
3. Payments
4. Reminders
5. Payment Promises
6. Customer Conversations

Customer conversations are linked to existing customers and invoices. Each reminder has one corresponding generated conversation.

Each conversation contains a reminder message, a fictional customer reply, a response category, and model-generation information.

## 6. Real or Synthetic Data?

No real customer or business records are used.

- All customer information is synthetic.
- Email addresses use the `example.com` domain.
- Phone numbers use non-dialable synthetic placeholders (for example, PHONE_PLACEHOLDER_001).
- Invoice and payment records are simulated.
- Reminder messages and customer replies are fictional Gemini-generated examples.

This dataset must not be used to contact real customers.

## 7. Limitations and Known Gaps

- The dataset does not represent actual business transactions.
- Customer conversations are synthetic and may not represent every real customer communication style.
- A customer reply claiming that payment was made does not verify an actual payment.
- Payment promise statuses are simulated and are not verified against actual payments.
- Reminder statuses such as approved or sent are simulated and do not prove that a real message was approved or delivered.
- Only a limited set of Indian cities is included.
- Real payment gateway and messaging integrations are not represented by this dataset.

## 8. Intended Use

This dataset is intended for development, testing, and demonstration of the AI Receivables Follow-up Agent.

It supports:

- Invoice and outstanding balance tracking.
- Overdue invoice identification.
- Payment reminder generation.
- Customer reply classification.
- Payment promise tracking.
- Human approval workflow testing.
- Synthetic conversational evaluation.

All important customer-facing actions must remain subject to human approval.