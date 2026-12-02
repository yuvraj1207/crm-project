from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api import auth, customers, database, orders, users
from app.config import get_settings
from app.db.database import get_db, init_db

STATIC_DIR = Path(__file__).resolve().parent / "static"

SPA_ROUTES = {
    "/",
    "/login",
    "/dashboard",
    "/customers",
    "/orders",
    "/database",
    "/users",
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="CRM for WooCommerce", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.middleware("http")
async def spa_navigation_middleware(request: Request, call_next):
    if (
        request.method == "GET"
        and request.url.path in SPA_ROUTES
        and "text/html" in request.headers.get("accept", "").lower()
        and not request.headers.get("authorization")
    ):
        return FileResponse(STATIC_DIR / "index.html")
    return await call_next(request)


@app.get("/", include_in_schema=False)
def frontend():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    settings = get_settings()
    return {
        "status": "ok",
        "database": "ok",
        "llm_configured": bool(settings.llm_api_key),
        "email_integration_configured": False,
    }


app.include_router(auth.router)
app.include_router(users.router)
app.include_router(customers.router)
app.include_router(orders.router)
app.include_router(database.router)
