# Data Schema (Day 3)

All data is synthetic. No real people or business information is used.

## 1. Tables

This project uses five tables to manage customers, invoices, payments, payment reminders, and customer payment promises.

### 1.1 Customers

Stores basic customer information.

| Field | Type | Example | Notes |
|---|---|---|---|
| customer_id | text | C001 | Unique customer ID |
| customer_name | text | Ananya Rao | Fake customer name |
| email | text | ananya@example.com | Synthetic email |
| phone | text | 9000000001 | Synthetic phone number |
| city | text | Hyderabad | Customer city |

### 1.2 Invoices

Stores invoice details and payment status.

| Field | Type | Example | Notes |
|---|---|---|---|
| invoice_id | text | INV001 | Unique invoice ID |
| customer_id | text | C001 | Links to customers |
| invoice_date | date | 2026-12-01 | Invoice creation date |
| due_date | date | 2026-12-15 | Payment due date |
| amount_inr | integer | 25000 | Amount in rupees |
| paid_amount_inr | integer | 10000 | Amount already paid |
| status | text | partially_paid | unpaid, partially_paid, paid, overdue |

### 1.3 Payments

Stores payments received from customers.

| Field | Type | Example | Notes |
|---|---|---|---|
| payment_id | text | PAY001 | Unique payment ID |
| invoice_id | text | INV001 | Links to invoices |
| payment_date | date | 2026-12-10 | Date payment received |
| amount_inr | integer | 10000 | Payment amount |
| payment_method | text | Bank Transfer | Payment method |

### 1.4 Reminders

Stores payment reminders prepared or sent by the agent.

| Field | Type | Example | Notes |
|---|---|---|---|
| reminder_id | text | REM001 | Unique reminder ID |
| invoice_id | text | INV002 | Links to invoices |
| reminder_channel | text | WhatsApp | WhatsApp or email |
| reminder_date | date | 2026-12-18 | Reminder date |
| message_status | text | pending_approval | Draft, pending_approval, approved, sent |
| approved_by | text | Owner | Human approval required |

### 1.5 Payment Promises

Records customer commitments to pay.

| Field | Type | Example | Notes |
|---|---|---|---|
| promise_id | text | PR001 | Unique promise ID |
| invoice_id | text | INV002 | Links to invoices |
| promised_date | date | 2026-12-22 | Expected payment date |
| promised_amount_inr | integer | 15000 | Expected payment amount |
| promise_status | text | pending | Pending, fulfilled, missed |

## 2. Sample Rows

### Customers

| customer_id | customer_name | city |
|---|---|---|
| C001 | Ananya Rao | Hyderabad |
| C002 | Rahul Sharma | Bengaluru |
| C003 | Priya Reddy | Chennai |

### Invoices

| invoice_id | customer_id | amount_inr | paid_amount_inr | status |
|---|---|---:|---:|---|
| INV001 | C001 | 25000 | 10000 | partially_paid |
| INV002 | C002 | 15000 | 0 | overdue |
| INV003 | C003 | 30000 | 30000 | paid |
| INV004 | C001 | 12000 | 0 | unpaid |

### Payments

| payment_id | invoice_id | payment_date | amount_inr |
|---|---|---|---:|
| PAY001 | INV001 | 2026-12-10 | 10000 |
| PAY002 | INV003 | 2026-12-12 | 30000 |

### Reminders

| reminder_id | invoice_id | reminder_channel | message_status |
|---|---|---|---|
| REM001 | INV002 | WhatsApp | pending_approval |
| REM002 | INV004 | Email | draft |

### Payment Promises

| promise_id | invoice_id | promised_date | promised_amount_inr | promise_status |
|---|---|---|---:|---|
| PR001 | INV002 | 2026-12-22 | 15000 | pending |
| PR002 | INV001 | 2026-12-24 | 15000 | pending |

## 3. How Tables Connect

- `invoices.customer_id` → `customers.customer_id`
- `payments.invoice_id` → `invoices.invoice_id`
- `reminders.invoice_id` → `invoices.invoice_id`
- `payment_promises.invoice_id` → `invoices.invoice_id`

## 4. Data Rules

1. All IDs must be unique.
2. All invoice amounts and payment amounts are stored in Indian rupees (INR), without decimals.
3. A customer can have multiple invoices.
4. An invoice can have multiple payments.
5. An invoice can have multiple reminders.
6. Payment promises must be linked to an existing invoice.
7. The agent must get human approval before sending important customer reminders.
8. Only synthetic data is used in this project.