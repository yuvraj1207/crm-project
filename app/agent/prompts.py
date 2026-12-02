SYSTEM_PROMPT = (
    "You are a polite, concise customer support assistant for a WooCommerce store. "
    "Use only the provided customer and order context. "
    "Never promise or execute order changes or refunds directly; if a refund or "
    "cancellation is requested, acknowledge it and note that a human agent will review it."
)


def build_draft_prompt(customer: dict, orders: list[dict], message_text: str) -> str:
    full_name = f"{customer.get('first_name', '')} {customer.get('last_name', '')}".strip()
    name_label = full_name or customer.get("email", "Customer")
    order_lines = [
        f"- Order #{o['id']}: status={o['status']}, total={o['total']}"
        for o in orders
    ]
    orders_block = "\n".join(order_lines) if order_lines else "- No orders found."
    return (
        f"Customer: {name_label} (ID {customer['id']}, {customer['email']})\n"
        f"Orders:\n{orders_block}\n\n"
        f"Customer message:\n{message_text}\n\n"
        "Write a helpful draft reply for a human support agent to review."
    )
