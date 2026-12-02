import httpx

from app.config import get_settings
from app.core.retry import retry_call


def is_retryable_http_error(exc: Exception) -> bool:
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code >= 500
    return isinstance(exc, httpx.RequestError)


class WooCommerceClient:
    def __init__(
        self,
        base_url: str | None = None,
        consumer_key: str | None = None,
        consumer_secret: str | None = None,
        timeout: float = 10.0,
        attempts: int = 3,
        base_delay: float = 0.5,
        transport: httpx.BaseTransport | None = None,
    ):
        settings = get_settings()
        self.base_url = (base_url or settings.woocommerce_base_url).rstrip("/")
        self.consumer_key = (
            settings.woocommerce_consumer_key if consumer_key is None else consumer_key
        )
        self.consumer_secret = (
            settings.woocommerce_consumer_secret if consumer_secret is None else consumer_secret
        )
        self.timeout = timeout
        self.attempts = attempts
        self.base_delay = base_delay
        self.transport = transport

    def _auth(self) -> tuple[str, str] | None:
        if self.consumer_key and self.consumer_secret:
            return (self.consumer_key, self.consumer_secret)
        return None

    def _fetch(self, path: str, params: dict | None = None):
        with httpx.Client(
            base_url=self.base_url,
            auth=self._auth(),
            timeout=self.timeout,
            transport=self.transport,
        ) as client:
            response = client.get(path, params=params)
            response.raise_for_status()
            return response.json()

    def _get(self, path: str, params: dict | None = None):
        return retry_call(
            lambda: self._fetch(path, params),
            attempts=self.attempts,
            base_delay=self.base_delay,
            retry_on=(httpx.HTTPError,),
            should_retry=is_retryable_http_error,
        )

    def list_customers(self) -> list[dict]:
        return self._get("/wp-json/wc/v3/customers")

    def get_customer(self, customer_id: int) -> dict:
        return self._get(f"/wp-json/wc/v3/customers/{customer_id}")

    def list_orders(self) -> list[dict]:
        return self._get("/wp-json/wc/v3/orders")

    def get_order(self, order_id: int) -> dict:
        return self._get(f"/wp-json/wc/v3/orders/{order_id}")
