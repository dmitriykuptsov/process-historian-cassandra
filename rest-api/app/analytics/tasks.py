import json
import os
from datetime import datetime, timedelta

from celery import Celery


celery_app = Celery(
    "process_historian_analytics",
    broker=os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0"),
)
celery_app.conf.update(
    accept_content=["json"],
    task_serializer="json",
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=3600,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    broker_connection_retry_on_startup=True,
    beat_schedule={
        "dispatch-due-analytics-schedules": {
            "task": "analytics.dispatch_due_schedules",
            "schedule": 30.0,
        },
    },
)


@celery_app.task(name="analytics.run_job")
def run_analytics_job(job_id):
    from app import app, db
    from app.analytics.engine import run_analysis
    from app.analytics.models import AnalyticsJob, AnalyticsSchedule

    with app.app_context():
        job = db.session.get(AnalyticsJob, job_id)
        if job is None:
            return
        job.status = "running"
        job.started_at = datetime.utcnow()
        db.session.commit()
        try:
            result = run_analysis(
                json.loads(job.tags_json),
                job.analysis_type,
                json.loads(job.parameters_json),
                job.start_at,
                job.end_at,
            )
            job.results_json = json.dumps(result)
            job.status = "completed"
            job.finished_at = datetime.utcnow()
            if job.schedule_id:
                schedule = db.session.get(AnalyticsSchedule, job.schedule_id)
                if schedule is not None:
                    schedule.last_run_at = job.finished_at
            db.session.commit()
        except Exception:
            db.session.rollback()
            job = db.session.get(AnalyticsJob, job_id)
            if job is not None:
                job.status = "failed"
                job.error = "Analysis failed. Check the analytics worker logs for details."
                job.finished_at = datetime.utcnow()
                if job.schedule_id:
                    schedule = db.session.get(AnalyticsSchedule, job.schedule_id)
                    if schedule is not None:
                        schedule.last_run_at = job.finished_at
                db.session.commit()
            raise
        finally:
            db.session.remove()


@celery_app.task(name="analytics.dispatch_due_schedules")
def dispatch_due_schedules():
    from app import app, db
    from app.analytics.models import AnalyticsJob, AnalyticsSchedule

    queued_count = 0
    with app.app_context():
        now = datetime.utcnow()
        jobs_to_queue = []
        due_schedules = (
            db.session.query(AnalyticsSchedule)
            .filter(AnalyticsSchedule.enabled.is_(True), AnalyticsSchedule.next_run_at <= now)
            .order_by(AnalyticsSchedule.next_run_at.asc())
            .limit(100)
            .with_for_update()
            .all()
        )

        for schedule in due_schedules:
            interval_seconds = schedule.interval_minutes * 60
            elapsed_seconds = max(0, (now - schedule.next_run_at).total_seconds())
            missed_intervals = int(elapsed_seconds // interval_seconds) + 1
            schedule.next_run_at += timedelta(seconds=missed_intervals * interval_seconds)

            active_job = (
                db.session.query(AnalyticsJob.id)
                .filter(
                    AnalyticsJob.schedule_id == schedule.id,
                    AnalyticsJob.status.in_(("queued", "running")),
                )
                .first()
            )
            job = None
            if active_job is None:
                job = AnalyticsJob(
                    owner=schedule.owner,
                    schedule_id=schedule.id,
                    analysis_type=schedule.analysis_type,
                    tags_json=schedule.tags_json,
                    parameters_json=schedule.parameters_json,
                    start_at=now - timedelta(minutes=schedule.lookback_minutes),
                    end_at=now,
                    status="queued",
                )
                db.session.add(job)

            if job is not None:
                jobs_to_queue.append(job)

        db.session.commit()
        for job in jobs_to_queue:
            try:
                run_analytics_job.delay(job.id)
                queued_count += 1
            except Exception:
                job.status = "failed"
                job.error = "Could not queue analytics job. Check the Celery broker."
                job.finished_at = datetime.utcnow()
                db.session.commit()

        db.session.remove()
    return queued_count
