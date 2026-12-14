"""Celery worker & beat configuration for Phase 4 automation tasks.

When Celery/Redis is available in the environment, tasks run asynchronously via
Celery workers. In local Windows development or pytest without a broker, the
backend falls back cleanly to in-process execution via `app.automation`.
"""
from datetime import date, datetime, timezone
from uuid import UUID

from app.automation import emit_event, process_event
from app.core.config import get_settings
from app.database.session import SessionLocal

try:
    from celery import Celery
    from celery.schedules import crontab
except ImportError:  # pragma: no cover - optional in local dev without celery installed
    Celery = None
    crontab = None

settings = get_settings()
celery_app = None

if Celery is not None:  # pragma: no cover
    celery_app = Celery("hrflow", broker=settings.redis_url, backend=settings.redis_url)
    celery_app.conf.beat_schedule = {
        "daily-internship-expiry-check": {
            "task": "app.worker.daily_internship_expiry_check_task",
            "schedule": crontab(hour=8, minute=0),
        }
    }

    @celery_app.task(name="app.worker.process_domain_event_task", bind=True, max_retries=3)
    def process_domain_event_task(self, event_id: str) -> int:
        with SessionLocal() as db:
            runs = process_event(db, UUID(event_id))
            db.commit()
            return len(runs)

    @celery_app.task(name="app.worker.daily_internship_expiry_check_task")
    def daily_internship_expiry_check_task() -> int:
        today = date.today().isoformat()
        with SessionLocal() as db:
            event, _ = emit_event(
                db,
                event_type="internship.expiry_check",
                aggregate_type="schedule",
                aggregate_id=today,
                payload={"run_date": today, "triggered_at": datetime.now(timezone.utc).isoformat()},
                idempotency_key=f"internship.expiry_check:{today}",
            )
            runs = process_event(db, event.id)
            db.commit()
            return len(runs)
