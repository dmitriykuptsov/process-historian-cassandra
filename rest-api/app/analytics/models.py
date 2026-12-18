from datetime import datetime

from app import db


class AnalyticsJob(db.Model):
    __tablename__ = "AnalyticsJobs"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    owner = db.Column(db.String(100), nullable=False, index=True)
    schedule_id = db.Column(db.Integer, nullable=True, index=True)
    analysis_type = db.Column(db.String(32), nullable=False)
    tags_json = db.Column(db.Text, nullable=False)
    parameters_json = db.Column(db.Text, nullable=False)
    start_at = db.Column(db.DateTime, nullable=False)
    end_at = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="queued")
    results_json = db.Column(db.Text, nullable=True)
    error = db.Column(db.String(1000), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    started_at = db.Column(db.DateTime, nullable=True)
    finished_at = db.Column(db.DateTime, nullable=True)


class AnalyticsSchedule(db.Model):
    __tablename__ = "AnalyticsSchedules"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    owner = db.Column(db.String(100), nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False)
    analysis_type = db.Column(db.String(32), nullable=False)
    tags_json = db.Column(db.Text, nullable=False)
    parameters_json = db.Column(db.Text, nullable=False)
    lookback_minutes = db.Column(db.Integer, nullable=False)
    interval_minutes = db.Column(db.Integer, nullable=False)
    enabled = db.Column(db.Boolean, nullable=False, default=True)
    next_run_at = db.Column(db.DateTime, nullable=False)
    last_run_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
