from pydantic import BaseModel


class WebhookAck(BaseModel):
    status: str