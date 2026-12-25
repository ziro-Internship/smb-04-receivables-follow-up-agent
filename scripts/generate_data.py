
"""Generate synthetic receivables data using Faker and Gemini."""

import argparse
import json
import os
import random
import re
from datetime import date, timedelta
from pathlib import Path

from dotenv import load_dotenv
from faker import Faker
from langchain.chat_models import init_chat_model

CITIES = [
    "Hyderabad", "Bengaluru", "Chennai", "Pune", "Mumbai",
    "Delhi", "Vijayawada", "Visakhapatnam", "Guntur", "Kochi"
]


def make_data(n=50, seed=42):
    """Generate the five original synthetic receivables tables."""
    fake = Faker("en_IN")
    Faker.seed(seed)
    random.seed(seed)

    customers = []
    invoices = []
    payments = []
    reminders = []
    promises = []

    today = date.today()

    for i in range(1, n + 1):
        customers.append({
            "customer_id": f"C{i:03}",
            "customer_name": fake.name(),
            "email": f"customer{i}@example.com",
            "phone": f"PHONE_PLACEHOLDER_{i:03}",
            "city": random.choice(CITIES)
        })

    for i in range(1, n + 1):
        invoice_id = f"INV{i:03}"
        customer_id = random.choice(customers)["customer_id"]

        invoice_date = today - timedelta(days=random.randint(15, 120))
        due_date = invoice_date + timedelta(days=30)

        amount = random.randrange(5000, 50001, 500)
        paid = random.choice([0, 0, 0, amount // 2, amount])

        if paid == amount:
            status = "paid"
        elif paid > 0:
            status = "partially_paid"
        elif due_date < today:
            status = "overdue"
        else:
            status = "unpaid"

        invoices.append({
            "invoice_id": invoice_id,
            "customer_id": customer_id,
            "invoice_date": invoice_date.isoformat(),
            "due_date": due_date.isoformat(),
            "amount_inr": amount,
            "paid_amount_inr": paid,
            "status": status
        })

        if paid > 0:
            payments.append({
                "payment_id": f"PAY{len(payments) + 1:03}",
                "invoice_id": invoice_id,
                "payment_date": (
                    invoice_date + timedelta(days=15)
                ).isoformat(),
                "amount_inr": paid,
                "payment_method": random.choice(
                    ["Bank Transfer", "UPI", "NEFT", "Cheque"]
                )
            })

        if status in ["unpaid", "overdue", "partially_paid"]:
            reminders.append({
                "reminder_id": f"REM{len(reminders) + 1:03}",
                "invoice_id": invoice_id,
                "reminder_channel": random.choice(["WhatsApp", "Email"]),
                "reminder_date": today.isoformat(),
                "message_status": random.choice(
                    ["draft", "pending_approval", "approved", "sent"]
                ),
                "approved_by": "Owner"
            })

            promises.append({
                "promise_id": f"PR{len(promises) + 1:03}",
                "invoice_id": invoice_id,
                "promised_date": (
                    today + timedelta(days=random.randint(1, 15))
                ).isoformat(),
                "promised_amount_inr": amount - paid,
                "promise_status": random.choice(
                    ["pending", "fulfilled", "missed"]
                )
            })

    return {
        "customers": customers,
        "invoices": invoices,
        "payments": payments,
        "reminders": reminders,
        "payment_promises": promises
    }


def parse_llm_response(content):
    """Convert a Gemini response into a list of JSON records."""
    if isinstance(content, list):
        content = "".join(
            item.get("text", "")
            for item in content
            if isinstance(item, dict) and item.get("type") == "text"
        )

    if not isinstance(content, str):
        raise TypeError(
            "Gemini returned an unsupported response format."
        )

    content = re.sub(r"^```(?:json)?\s*", "", content.strip())
    content = re.sub(r"\s*```$", "", content)

    start = content.find("[")
    end = content.rfind("]")

    if start == -1 or end == -1:
        raise ValueError("Gemini response did not contain a JSON list.")

    records = json.loads(content[start:end + 1])

    if not isinstance(records, list):
        raise TypeError("Gemini response must be a JSON list.")

    return records


def generate_conversations(data, batch_size=20):
    """Generate fictional reminder messages and customer replies with Gemini."""
    load_dotenv()

    model_name = os.getenv("LLM_MODEL", "").strip()

    if not model_name:
        raise ValueError(
            "LLM_MODEL is missing. Configure Gemini in your .env file."
        )

    if not os.getenv("GOOGLE_API_KEY"):
        raise ValueError(
            "GOOGLE_API_KEY is missing. Check your .env configuration."
        )

    model = init_chat_model(model_name)

    customers = {
        customer["customer_id"]: customer
        for customer in data["customers"]
    }

    invoices = {
        invoice["invoice_id"]: invoice
        for invoice in data["invoices"]
    }

    inputs = []

    for reminder in data["reminders"]:
        invoice = invoices[reminder["invoice_id"]]
        customer = customers[invoice["customer_id"]]

        inputs.append({
            "invoice_id": invoice["invoice_id"],
            "customer_id": customer["customer_id"],
            "customer_name": customer["customer_name"],
            "city": customer["city"],
            "amount_due_inr": (
                invoice["amount_inr"] - invoice["paid_amount_inr"]
            ),
            "status": invoice["status"],
            "channel": reminder["reminder_channel"]
        })

    conversations = []

    for start in range(0, len(inputs), batch_size):
        batch = inputs[start:start + batch_size]

        prompt = f"""
You are creating fictional training data for an Indian small-business
receivables follow-up assistant.

Generate exactly one conversation for each input invoice.

For every invoice, create:
1. A polite, professional payment reminder message.
2. A realistic fictional customer reply.

Use natural Indian business English. Customer replies should vary naturally,
for example:
- "I will make the payment by Friday."
- "Sir, I have already made the UPI payment."
- "Please give me one more week."
- "I will check with our accounts team."
- "We have made a partial payment."

Do not claim that a payment was verified.
Do not invent payment transaction IDs.
Do not use real personal contact details.
Keep reminder messages respectful and suitable for WhatsApp or email.

Return ONLY a valid JSON array. No markdown or explanation.

Each object must contain:
- invoice_id
- reminder_message
- customer_reply
- response_type

response_type must be one of:
will_pay, already_paid, extension_requested, checking_payment,
partial_payment, payment_dispute.

Input invoices:
{json.dumps(batch, ensure_ascii=False)}
"""

        response = model.invoke(prompt)
        generated = parse_llm_response(response.content)

        if len(generated) != len(batch):
            raise ValueError(
                f"Expected {len(batch)} conversations but Gemini "
                f"returned {len(generated)}."
            )

        expected_ids = {item["invoice_id"] for item in batch}
        seen_ids = set()

        for item in generated:
            if not isinstance(item, dict):
                raise TypeError(
                    "A generated conversation is not an object."
                )

            invoice_id = item.get("invoice_id")

            if invoice_id not in expected_ids or invoice_id in seen_ids:
                raise ValueError(
                    f"Invalid or duplicate invoice ID: {invoice_id}"
                )

            for field in [
                "reminder_message",
                "customer_reply",
                "response_type"
            ]:
                if (
                    not isinstance(item.get(field), str)
                    or not item[field].strip()
                ):
                    raise ValueError(
                        f"Missing or invalid {field} for {invoice_id}."
                    )

            allowed_types = {
                "will_pay",
                "already_paid",
                "extension_requested",
                "checking_payment",
                "partial_payment",
                "payment_dispute"
            }

            if item["response_type"] not in allowed_types:
                raise ValueError(
                    f"Invalid response type for {invoice_id}."
                )

            source = next(
                record for record in batch
                if record["invoice_id"] == invoice_id
            )

            conversations.append({
                "conversation_id": f"CONV{len(conversations) + 1:03}",
                "invoice_id": invoice_id,
                "customer_id": source["customer_id"],
                "customer_name": source["customer_name"],
                "city": source["city"],
                "channel": source["channel"],
                "reminder_message": item["reminder_message"].strip(),
                "customer_reply": item["customer_reply"].strip(),
                "response_type": item["response_type"],
                "generated_by": "Gemini",
                "model": model_name
            })

            seen_ids.add(invoice_id)

        print(
            f"Generated conversations: "
            f"{len(conversations)}/{len(inputs)}"
        )

    return conversations


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--rows", type=int, default=50)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--batch-size", type=int, default=20)
    args = parser.parse_args()

    if args.rows < 1 or args.batch_size < 1:
        parser.error("--rows and --batch-size must be positive.")

    output = Path(__file__).resolve().parents[1] / "data" / "sample.json"
    output.parent.mkdir(parents=True, exist_ok=True)

    data = make_data(args.rows, args.seed)
    data["customer_conversations"] = generate_conversations(
        data,
        args.batch_size
    )

    output.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(f"\nSynthetic data generated successfully: {output}")

    for table, records in data.items():
        print(f"{table}: {len(records)} records")
