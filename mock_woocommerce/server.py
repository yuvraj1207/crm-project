import json
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException

FIXTURES_PATH = Path(__file__).parent / "fixtures.json"
FIXTURES = json.loads(FIXTURES_PATH.read_text(encoding="utf-8"))

app = FastAPI(title="Mock WooCommerce")
state = {"outage": os.getenv("MOCK_OUTAGE") == "1"}


def check_outage() -> None:
    if state["outage"]:
        raise HTTPException(status_code=503, detail="Mock outage is on")


def find_by_id(items: list[dict], item_id: int) -> dict:
    for item in items:
        if item["id"] == item_id:
            return item
    raise HTTPException(status_code=404, detail="Not found")


@app.post("/_control/outage")
def set_outage(enabled: bool):
    state["outage"] = enabled
    return {"outage": enabled}


@app.get("/wp-json/wc/v3/customers")
def list_customers():
    check_outage()
    return FIXTURES["customers"]


@app.get("/wp-json/wc/v3/customers/{customer_id}")
def get_customer(customer_id: int):
    check_outage()
    return find_by_id(FIXTURES["customers"], customer_id)


@app.get("/wp-json/wc/v3/orders")
def list_orders():
    check_outage()
    return FIXTURES["orders"]


@app.get("/wp-json/wc/v3/orders/{order_id}")
def get_order(order_id: int):
    check_outage()
    return find_by_id(FIXTURES["orders"], order_id)