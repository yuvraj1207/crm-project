from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import customers, orders, webhooks
from app.db.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="CRM for WooCommerce", lifespan=lifespan)
app.include_router(customers.router)
app.include_router(webhooks.router)
app.include_router(orders.router)