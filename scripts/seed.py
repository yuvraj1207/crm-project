import argparse
from datetime import datetime, timedelta
import random

from sqlalchemy.orm import Session

from app.db.database import SessionLocal, init_db
from app.db.models import AgentDraft, Customer, Order, OrderStatusHistory
from app.services import sync_service

FIRST_NAMES = [
    "Aarav", "Asha", "Liam", "Maya", "Noah", "Priya", "Ethan", "Zara", "Lucas", "Ananya",
    "Oliver", "Sofia", "Mateo", "Diya", "Henry", "Chloe", "Kabir", "Elena", "Julian", "Nora",
    "Rohan", "Hannah", "Leo", "Meera", "Caleb", "Aria", "Vikram", "Clara", "Isaac", "Nadia",
    "Sebastian", "Tanya", "Adrian", "Kiran", "Samuel", "Elena", "Dev", "Lydia", "Owen", "Rhea",
    "Felix", "Sana", "Miles", "Ira", "Gideon", "Tara", "Aryan", "Ruby", "Jasper", "Leila",
    "Nikhil", "Iris", "Theo", "Kavya", "Hugo",
]

LAST_NAMES = [
    "Patel", "Sharma", "Bennett", "Kulkarni", "Mercer", "Nair", "Brooks", "Kapoor", "Hayes", "Verma",
    "Foster", "Rao", "Coleman", "Desai", "reed", "Iyer", "Wallace", "Mehta", "Carter", "Sinha",
    "Hughes", "Joshi", "Griffin", "Menon", "Price", "Bhat", "Russell", "Gupta", "Howard", "Malhotra",
    "Long", "Choudhary", "Simmons", "Agarwal", "Perry", "Saxena", "Powell", "Bansal", "Butler", "Khanna",
    "Barnes", "Chopra", "Ross", "Srivastava", "Henderson", "Tiwari", "Jenkins", "Mishra", "Patterson", "Bose",
    "Sanders", "Goel", "Bryant", "Das", "Morales",
]

STATUS_FLOWS = {
    "pending": ["pending"],
    "processing": ["pending", "processing"],
    "completed": ["pending", "processing", "completed"],
    "cancelled": ["pending", "cancelled"],
    "refunded": ["pending", "processing", "completed", "refunded"],
}


def seed_demo_data(db: Session) -> dict[str, int]:
    """Idempotently insert realistic customers, orders, status history, and sample drafts.

    Existing records are never deleted or overwritten.
    """
    rng = random.Random(42)
    base_time = datetime(2026, 10, 1, 9, 0, 0)

    existing_customer_ids = {row[0] for row in db.query(Customer.id).all()}
    existing_emails = {row[0].lower() for row in db.query(Customer.email).all()}

    customers_added = 0
    seeded_customer_ids: list[int] = []

    for idx in range(55):
        customer_id = 1001 + idx
        first = FIRST_NAMES[idx % len(FIRST_NAMES)]
        last = LAST_NAMES[idx % len(LAST_NAMES)].capitalize()
        email = f"{first.lower()}.{last.lower()}.{customer_id}@example.com"
        seeded_customer_ids.append(customer_id)

        if customer_id in existing_customer_ids or email.lower() in existing_emails:
            continue

        modified_at = base_time + timedelta(days=idx, hours=rng.randint(0, 12))
        db.add(
            Customer(
                id=customer_id,
                email=email,
                first_name=first,
                last_name=last,
                date_modified=modified_at,
            )
        )
        existing_customer_ids.add(customer_id)
        existing_emails.add(email.lower())
        customers_added += 1

    db.flush()

    # Ensure we only assign orders to customers that actually exist in DB
    valid_customer_ids = sorted(existing_customer_ids)
    existing_order_ids = {row[0] for row in db.query(Order.id).all()}
    statuses = ["pending", "processing", "completed", "cancelled", "refunded"]

    orders_added = 0
    history_added = 0

    for idx in range(120):
        order_id = 2001 + idx
        # Distribute across seeded customers (2-3 orders per customer)
        customer_id = seeded_customer_ids[idx % len(seeded_customer_ids)]
        if customer_id not in existing_customer_ids:
            customer_id = valid_customer_ids[idx % len(valid_customer_ids)]

        final_status = statuses[idx % len(statuses)]
        total_amount = f"{rng.uniform(18.50, 485.00):.2f}"
        order_start = base_time + timedelta(days=(idx % 58), hours=rng.randint(1, 10))
        flow = STATUS_FLOWS[final_status]
        last_modified = order_start + timedelta(hours=6 * (len(flow) - 1))

        if order_id in existing_order_ids:
            continue

        db.add(
            Order(
                id=order_id,
                customer_id=customer_id,
                status=final_status,
                total=total_amount,
                date_modified=last_modified,
            )
        )
        db.flush()

        for step_idx, hist_status in enumerate(flow):
            db.add(
                OrderStatusHistory(
                    order_id=order_id,
                    status=hist_status,
                    changed_at=order_start + timedelta(hours=6 * step_idx),
                )
            )
            history_added += 1

        existing_order_ids.add(order_id)
        orders_added += 1

    # Seed sample AI support drafts idempotently
    sample_drafts = [
        (
            seeded_customer_ids[0],
            "Hi, can you check the current status of my recent order?",
            "Hi Aarav, thanks for reaching out! Your recent order is currently being processed and we will notify you as soon as it ships.",
            "pending_approval",
        ),
        (
            seeded_customer_ids[1],
            "I would like to request a refund for my damaged item.",
            "Hi Asha, I am sorry to hear your item arrived damaged. I have flagged your request for our support team to review and process promptly.",
            "pending_approval",
        ),
        (
            seeded_customer_ids[2],
            "Just wanted to confirm my delivery address was updated.",
            "Hi Liam, thank you for confirming. Your profile details are up to date in our system.",
            "approved",
        ),
    ]
    existing_draft_keys = {
        (row[0], row[1])
        for row in db.query(AgentDraft.customer_id, AgentDraft.message_text).all()
    }
    drafts_added = 0
    for cust_id, msg, draft_text, draft_status in sample_drafts:
        if cust_id in existing_customer_ids and (cust_id, msg) not in existing_draft_keys:
            db.add(
                AgentDraft(
                    customer_id=cust_id,
                    message_text=msg,
                    draft_text=draft_text,
                    status=draft_status,
                    created_at=datetime.now(),
                )
            )
            drafts_added += 1

    db.commit()
    return {
        "customers_added": customers_added,
        "orders_added": orders_added,
        "history_added": history_added,
        "drafts_added": drafts_added,
        "total_customers": db.query(Customer).count(),
        "total_orders": db.query(Order).count(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed CRM database.")
    parser.add_argument(
        "--from-woocommerce",
        action="store_true",
        help="Sync from configured WooCommerce API instead of seeding local demo data.",
    )
    args = parser.parse_args()

    init_db()
    db = SessionLocal()
    try:
        if args.from_woocommerce:
            customers = sync_service.sync_customers(db)
            orders = sync_service.sync_orders(db)
            print(f"WooCommerce sync finished: customers={customers}, orders={orders}")
        else:
            summary = seed_demo_data(db)
            print(f"Seed finished: {summary}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
