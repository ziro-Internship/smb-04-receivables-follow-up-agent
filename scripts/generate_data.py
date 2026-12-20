"""Generate synthetic receivables data for the AI agent."""

import argparse
import json
import random
from pathlib import Path
from datetime import date, timedelta

from faker import Faker

CITIES = [
    "Hyderabad", "Bengaluru", "Chennai", "Pune", "Mumbai",
    "Delhi", "Vijayawada", "Visakhapatnam", "Guntur", "Kochi"
]


def make_data(n=50, seed=42):
    fake = Faker("en_IN")
    Faker.seed(seed)
    random.seed(seed)

    customers = []
    invoices = []
    payments = []
    reminders = []
    promises = []

    today = date.today()

    # Generate customers
    for i in range(1, n + 1):
        customers.append({
            "customer_id": f"C{i:03}",
            "customer_name": fake.name(),
            "email": f"customer{i}@example.com",
            "phone": f"9{random.randint(100000000, 999999999)}",
            "city": random.choice(CITIES)
        })

    # Generate invoices and related records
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

        # Generate payment records
        if paid > 0:
            payments.append({
                "payment_id": f"PAY{len(payments) + 1:03}",
                "invoice_id": invoice_id,
                "payment_date": (invoice_date + timedelta(days=15)).isoformat(),
                "amount_inr": paid,
                "payment_method": random.choice(
                    ["Bank Transfer", "UPI", "NEFT", "Cheque"]
                )
            })

        # Generate reminders for unpaid or overdue invoices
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

        # Generate payment promises
        if status in ["unpaid", "overdue", "partially_paid"]:
            promises.append({
                "promise_id": f"PR{len(promises) + 1:03}",
                "invoice_id": invoice_id,
                "promised_date": (today + timedelta(days=random.randint(1, 15))).isoformat(),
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--rows", type=int, default=50)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    output = Path(__file__).resolve().parents[1] / "data" / "sample.json"
    output.parent.mkdir(exist_ok=True)

    data = make_data(args.rows, args.seed)

    output.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(f"Synthetic data generated successfully: {output}")
    for table, records in data.items():
        print(f"{table}: {len(records)} records")