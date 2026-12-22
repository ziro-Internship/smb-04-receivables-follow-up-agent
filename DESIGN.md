
# Agent Design (Days 5-8)

## Graph

```mermaid
flowchart TD
    A([START]) --> B[Agent]
    B --> C{Tool call required?}
    C -->|No| H([END])
    C -->|Safe tool| D[Tools]
    D --> B
    C -->|send_message or send_reminder| E[Human Approval]
    E -->|Approved| F[Execute Tool]
    E -->|Rejected| G[Cancel Action]
    F --> B
    G --> B
```

## State

| Key | What it holds |
|---|---|
| messages | Conversation history between the user and agent |
| pending_action | A risky tool call waiting for human approval |
| approved | Human decision to allow or reject the action |

## Tools

| Tool | What it does | Needs approval? |
|---|---|---|
| lookup_record | Searches synthetic customer data by name or city | No |
| lookup_invoice | Finds invoices by invoice ID or customer ID | No |
| search_invoices | Searches invoices by payment status | No |
| get_outstanding_bills | Lists invoices with outstanding balances | No |
| compute_ageing | Calculates the number of days an invoice is overdue | No |
| draft_reminder | Prepares a payment reminder without sending it | No |
| lookup_payment | Finds payment records | No |
| search_payment_promises | Finds recorded payment promises | No |
| get_invoice_document | Retrieves invoice and customer details | No |
| send_message | Processes a demo message action | Yes |
| send_reminder | Processes a demo payment reminder action | Yes |

## Human Approval Points

- The agent must request human approval before using the send_message tool.
- The agent must request human approval before using the send_reminder tool.
- The owner must approve reminders for accounts that are 61 or more days overdue.
- The human reviewer checks the customer, invoice, outstanding amount, and reminder content.
- The agent must wait for approval before executing a protected action.
- If the action is rejected, it must not be executed.
- Reminder drafting does not require approval because it does not send a message.
- The current demo implementation requires approval for every send_reminder action, which also protects accounts overdue by 61 or more days.

## Data and Safety Rules

- Use synthetic customer, invoice, payment, and payment-promise data.
- Calculate outstanding balance using invoice amount minus paid amount.
- Calculate ageing using the invoice due date.
- Never invent customer details, invoice numbers, or payment information.
- Never share one customer's private information with another customer.
- Never send a message without human approval.
- Never claim a real email or WhatsApp message was sent by the demo tools.
- Never perform risky actions without authorization.
- Always respect a human rejection.

## What the Agent Must Never Do

- Send reminders or messages without approval.
- Make up financial information.
- Ignore a human rejection.
- Claim that a demo action completed a real-world message delivery.
- Perform unauthorized actions.