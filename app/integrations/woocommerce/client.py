import httpx

from app.config import get_settings


class WooCommerceClient:
    def __init__(self, base_url: str | None = None, timeout: float = 10.0):
        self.base_url = (base_url or get_settings().woocommerce_base_url).rstrip("/")
        self.timeout = timeout

    def _get(self, path: str, params: dict | None = None):
        response = httpx.get(f"{self.base_url}{path}", params=params, timeout=self.timeout)
        response.raise_for_status()
        return response.json()

    def list_customers(self) -> list[dict]:
        return self._get("/wp-json/wc/v3/customers")

    def get_customer(self, customer_id: int) -> dict:
        return self._get(f"/wp-json/wc/v3/customers/{customer_id}")

    def list_orders(self) -> list[dict]:
        return self._get("/wp-json/wc/v3/orders")

    def get_order(self, order_id: int) -> dict:
        return self._get(f"/wp-json/wc/v3/orders/{order_id}")