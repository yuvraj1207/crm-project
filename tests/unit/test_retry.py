import httpx
import pytest

from app.core.retry import retry_call
from app.integrations.woocommerce.client import WooCommerceClient


def test_retry_call_succeeds_after_transient_failures():
    calls = {"n": 0}

    def flaky():
        calls["n"] += 1
        if calls["n"] < 3:
            raise RuntimeError("temporary")
        return "ok"

    result = retry_call(flaky, attempts=3, base_delay=0.001, retry_on=(RuntimeError,))
    assert result == "ok"
    assert calls["n"] == 3


def test_woocommerce_client_retries_5xx_and_network_errors_but_not_4xx():
    attempts_503 = {"n": 0}

    def handler_503(request: httpx.Request) -> httpx.Response:
        attempts_503["n"] += 1
        if attempts_503["n"] < 3:
            return httpx.Response(503, json={"error": "outage"})
        return httpx.Response(200, json=[{"id": 1, "email": "a@example.com"}])

    client_503 = WooCommerceClient(
        base_url="https://store.example.com",
        consumer_key="ck",
        consumer_secret="cs",
        attempts=3,
        base_delay=0.001,
        transport=httpx.MockTransport(handler_503),
    )
    assert len(client_503.list_customers()) == 1
    assert attempts_503["n"] == 3

    attempts_400 = {"n": 0}

    def handler_400(request: httpx.Request) -> httpx.Response:
        attempts_400["n"] += 1
        return httpx.Response(400, json={"error": "bad request"})

    client_400 = WooCommerceClient(
        base_url="https://store.example.com",
        attempts=3,
        base_delay=0.001,
        transport=httpx.MockTransport(handler_400),
    )
    with pytest.raises(httpx.HTTPStatusError):
        client_400.list_customers()
    assert attempts_400["n"] == 1

    attempts_net = {"n": 0}

    def handler_net(request: httpx.Request) -> httpx.Response:
        attempts_net["n"] += 1
        if attempts_net["n"] < 2:
            raise httpx.ConnectError("network down", request=request)
        return httpx.Response(200, json=[])

    client_net = WooCommerceClient(
        base_url="https://store.example.com",
        attempts=3,
        base_delay=0.001,
        transport=httpx.MockTransport(handler_net),
    )
    assert client_net.list_orders() == []
    assert attempts_net["n"] == 2
