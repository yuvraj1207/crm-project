import logging

import httpx
from sqlalchemy.orm import Session

from app.agent.prompts import SYSTEM_PROMPT, build_draft_prompt
from app.config import get_settings
from app.repositories import customer_repo, order_repo

logger = logging.getLogger(__name__)

ESCALATION_KEYWORDS = ("refund", "cancel", "chargeback", "damaged", "complaint", "escalate")


def get_customer(db: Session, customer_id: int) -> dict | None:
    customer = customer_repo.get_by_id(db, customer_id)
    if customer is None:
        return None
    return {
        "id": customer.id,
        "email": customer.email,
        "first_name": customer.first_name,
        "last_name": customer.last_name,
        "date_modified": customer.date_modified.isoformat() if customer.date_modified else None,
    }


def get_orders(db: Session, customer_id: int) -> list[dict]:
    orders = order_repo.list_by_customer(db, customer_id)
    return [
        {
            "id": order.id,
            "customer_id": order.customer_id,
            "status": order.status,
            "total": order.total,
            "date_modified": order.date_modified.isoformat() if order.date_modified else None,
        }
        for order in orders
    ]


def escalate(customer_id: int, reason: str) -> dict:
    logger.info("Escalation flagged for customer_id=%s: %s", customer_id, reason)
    return {"escalated": True, "customer_id": customer_id, "reason": reason}


def _template_reply(customer: dict, orders: list[dict], escalated: bool) -> str:
    name = customer.get("first_name") or customer.get("email") or "there"
    if orders:
        latest = orders[-1]
        order_summary = f"Your latest order (#{latest['id']}) is currently '{latest['status']}' (total {latest['total']})."
    else:
        order_summary = "I checked your account and do not see any orders on file yet."

    closing = (
        "I have flagged your request for a support specialist to review and follow up."
        if escalated
        else "Please let us know if you need any further details."
    )
    return f"Hi {name},\n\nThank you for reaching out. {order_summary} {closing}"


def _call_llm(
    prompt: str,
    api_key: str,
    base_url: str,
    model: str,
    transport: httpx.BaseTransport | None = None,
) -> str:
    url = f"{base_url.rstrip('/')}/chat/completions"
    with httpx.Client(timeout=15.0, transport=transport) as client:
        response = client.post(
            url,
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
            },
        )
        response.raise_for_status()
        data = response.json()
    return data["choices"][0]["message"]["content"].strip()


def draft_reply(
    customer: dict,
    orders: list[dict],
    message_text: str,
    escalated: bool = False,
    transport: httpx.BaseTransport | None = None,
) -> tuple[str, bool, str | None]:
    settings = get_settings()
    if not settings.llm_api_key:
        return (
            _template_reply(customer, orders, escalated),
            True,
            "LLM_API_KEY is not configured; used template fallback reply.",
        )

    prompt = build_draft_prompt(customer, orders, message_text)
    reply = _call_llm(
        prompt,
        api_key=settings.llm_api_key,
        base_url=settings.llm_base_url,
        model=settings.llm_model,
        transport=transport,
    )
    return reply, False, None
