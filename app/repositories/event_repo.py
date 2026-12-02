from datetime import datetime

from sqlalchemy.orm import Session

from app.db.models import ProcessedEvent, SyncFailure


def is_processed(db: Session, event_id: str) -> bool:
    return db.query(ProcessedEvent).filter_by(event_id=event_id).first() is not None


def mark_processed(db: Session, event_id: str, event_type: str) -> None:
    db.add(
        ProcessedEvent(
            event_id=event_id,
            event_type=event_type,
            processed_at=datetime.now(),
        )
    )


def record_sync_failure(db: Session, entity_type: str, entity_id: str, message: str) -> None:
    db.add(
        SyncFailure(
            entity_type=entity_type,
            entity_id=entity_id,
            error_message=message,
            failed_at=datetime.now(),
        )
    )