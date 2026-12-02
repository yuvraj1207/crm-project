from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.database import get_db
from app.integrations.woocommerce.signature import InvalidSignature
from app.schemas.webhook import WebhookAck
from app.services import sync_service

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


@router.post("/woocommerce", response_model=WebhookAck)
async def receive_woocommerce(
    request: Request,
    db: Session = Depends(get_db),
    signature: str | None = Header(default=None, alias="X-WC-Webhook-Signature"),
    event_id: str | None = Header(default=None, alias="X-WC-Webhook-Delivery-ID"),
    topic: str | None = Header(default=None, alias="X-WC-Webhook-Topic"),
):
    if not event_id or not topic:
        raise HTTPException(status_code=400, detail="Missing webhook headers")
    body = await request.body()
    try:
        status = sync_service.handle_webhook(
            db, get_settings().woocommerce_webhook_secret, body, signature, event_id, topic
        )
    except InvalidSignature:
        raise HTTPException(status_code=401, detail="Invalid signature")
    return WebhookAck(status=status)