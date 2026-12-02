from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    pass


settings = get_settings()
engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    from datetime import datetime

    from app.core.security import hash_password
    from app.db import models  # noqa: F401  (registers the tables)

    Base.metadata.create_all(bind=engine)

    # Safe incremental column migration for existing SQLite databases
    with engine.begin() as conn:
        cols = {
            row[1]
            for row in conn.execute(text("PRAGMA table_info(agent_drafts)")).fetchall()
        }
        if "created_by_user_id" not in cols:
            conn.execute(
                text(
                    "ALTER TABLE agent_drafts ADD COLUMN created_by_user_id INTEGER REFERENCES users(id)"
                )
            )

    # Ensure default demo accounts exist idempotently
    db = SessionLocal()
    try:
        defaults = [
            ("admin", "admin@crm.local", "System Administrator", "admin", "Admin@123"),
            ("manager", "manager@crm.local", "Operations Manager", "manager", "Manager@123"),
            ("agent", "agent@crm.local", "Support Agent", "support_agent", "Agent@123"),
        ]
        for username, email, full_name, role, raw_pw in defaults:
            existing = (
                db.query(models.User)
                .filter((models.User.username == username) | (models.User.email == email))
                .first()
            )
            if existing is None:
                db.add(
                    models.User(
                        username=username,
                        email=email,
                        full_name=full_name,
                        role=role,
                        password_hash=hash_password(raw_pw),
                        is_active=True,
                        created_at=datetime.now(),
                    )
                )
        db.commit()
    finally:
        db.close()