import json
import math
from datetime import datetime, timedelta, timezone

from flask import Blueprint, jsonify, request

from app import config_, db
from app.analytics.models import AnalyticsJob, AnalyticsSchedule
from app.analytics.tasks import run_analytics_job
from app.api.models import SensorPermissions, Sensors
from app.utils.utils import get_subject, is_valid_session


mod_analytics = Blueprint("analytics", __name__, url_prefix="/api/analytics")
ALLOWED_ANALYSES = {"spike", "rolling_zscore", "flatline", "bounds"}
MAX_TAGS_PER_JOB = 10
MAX_RANGE = timedelta(days=31)
MAX_INTERVAL_MINUTES = 365 * 24 * 60
MAX_LOOKBACK_MINUTES = 31 * 24 * 60


def _parse_datetime(value):
    if not isinstance(value, str) or not value:
        raise ValueError("Start and end times are required.")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)
    return parsed


def _job_payload(job):
    results = json.loads(job.results_json) if job.results_json else None
    if results:
        for source in results.get("sources", []):
            anomalies = source.get("anomalies", [])
            source["anomalies_truncated"] = len(anomalies) > 20
            source["anomalies"] = anomalies[:20]
    return {
        "id": job.id,
        "schedule_id": job.schedule_id,
        "analysis_type": job.analysis_type,
        "tags": json.loads(job.tags_json),
        "parameters": json.loads(job.parameters_json),
        "start": job.start_at.isoformat() + "Z",
        "end": job.end_at.isoformat() + "Z",
        "status": job.status,
        "results": results,
        "error": job.error,
        "created_at": job.created_at.isoformat() + "Z",
        "started_at": job.started_at.isoformat() + "Z" if job.started_at else None,
        "finished_at": job.finished_at.isoformat() + "Z" if job.finished_at else None,
    }


def _schedule_payload(schedule):
    return {
        "id": schedule.id,
        "name": schedule.name,
        "analysis_type": schedule.analysis_type,
        "tags": json.loads(schedule.tags_json),
        "parameters": json.loads(schedule.parameters_json),
        "lookback_minutes": schedule.lookback_minutes,
        "interval_minutes": schedule.interval_minutes,
        "enabled": schedule.enabled,
        "next_run_at": schedule.next_run_at.isoformat() + "Z",
        "last_run_at": schedule.last_run_at.isoformat() + "Z" if schedule.last_run_at else None,
        "created_at": schedule.created_at.isoformat() + "Z",
    }


def _validate_selected_tags(tags, username):
    if not isinstance(tags, list) or not tags or len(tags) > MAX_TAGS_PER_JOB:
        raise ValueError(f"Select between 1 and {MAX_TAGS_PER_JOB} tags.")
    tags = list(dict.fromkeys(tag for tag in tags if isinstance(tag, str)))
    if not tags or len(tags) > MAX_TAGS_PER_JOB:
        raise ValueError(f"Select between 1 and {MAX_TAGS_PER_JOB} tags.")

    sensors = db.session.query(Sensors).filter(Sensors.tag.in_(tags)).all()
    sensors_by_tag = {sensor.tag: sensor for sensor in sensors}
    if len(sensors_by_tag) != len(tags):
        raise ValueError("One or more selected tags do not exist.")
    allowed_permissions = {
        permission.tag
        for permission in db.session.query(SensorPermissions)
        .filter(
            SensorPermissions.username == username,
            SensorPermissions.tag.in_(tags),
            SensorPermissions.allowed.is_(True),
        )
        .all()
    }
    for tag in tags:
        sensor = sensors_by_tag[tag]
        if sensor.owner != username and not sensor.is_public_read and tag not in allowed_permissions:
            raise PermissionError(f"You do not have access to tag '{tag}'.")
    return tags


def _validated_analysis(data, username):
    analysis_type = data.get("analysis_type")
    if not isinstance(analysis_type, str) or analysis_type not in ALLOWED_ANALYSES:
        raise ValueError("Select a supported analysis type.")
    tags = _validate_selected_tags(data.get("tags"), username)
    submitted_parameters = data.get("parameters", {})
    if submitted_parameters is None:
        submitted_parameters = {}
    if not isinstance(submitted_parameters, dict):
        raise ValueError("Analysis parameters must be an object.")
    parameters = _validate_parameters(analysis_type, submitted_parameters)
    return analysis_type, tags, parameters


def _positive_integer(data, field, label, maximum):
    value = data.get(field)
    if isinstance(value, bool):
        raise ValueError(f"{label} must be a whole number.")
    if isinstance(value, float) and not value.is_integer():
        raise ValueError(f"{label} must be a whole number.")
    try:
        value = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"{label} must be a whole number.")
    if value < 1 or value > maximum:
        raise ValueError(f"{label} must be between 1 and {maximum} minutes.")
    return value


def _schedule_configuration(data, username):
    if not isinstance(data, dict):
        raise ValueError("A JSON object is required.")
    name = data.get("name", "Scheduled analysis")
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 100:
        raise ValueError("Schedule name must be between 1 and 100 characters.")
    analysis_type, tags, parameters = _validated_analysis(data, username)
    lookback_minutes = _positive_integer(
        data, "lookback_minutes", "Reading lookback", MAX_LOOKBACK_MINUTES
    )
    interval_minutes = _positive_integer(
        data, "interval_minutes", "Run interval", MAX_INTERVAL_MINUTES
    )
    return {
        "name": name.strip(),
        "analysis_type": analysis_type,
        "tags_json": json.dumps(tags),
        "parameters_json": json.dumps(parameters),
        "lookback_minutes": lookback_minutes,
        "interval_minutes": interval_minutes,
    }


def _validate_parameters(analysis_type, data):
    if analysis_type in ("spike", "rolling_zscore"):
        threshold = float(data.get("threshold", 3.5 if analysis_type == "spike" else 3.0))
        if not math.isfinite(threshold) or threshold <= 0 or threshold > 20:
            raise ValueError("Threshold must be greater than 0 and at most 20.")
        result = {"threshold": threshold}
        if analysis_type == "rolling_zscore":
            window = int(data.get("window", 12))
            if window < 3 or window > 1000:
                raise ValueError("Rolling window must be between 3 and 1000 readings.")
            result["window"] = window
        return result
    if analysis_type == "flatline":
        repeats = int(data.get("min_repeats", 5))
        if repeats < 3 or repeats > 10000:
            raise ValueError("Minimum repeats must be between 3 and 10000.")
        return {"min_repeats": repeats}

    low = data.get("min_value")
    high = data.get("max_value")
    low = float(low) if low not in (None, "") else None
    high = float(high) if high not in (None, "") else None
    if low is None and high is None:
        raise ValueError("Enter a minimum value, maximum value, or both.")
    if (low is not None and not math.isfinite(low)) or (high is not None and not math.isfinite(high)):
        raise ValueError("Bounds must be finite numbers.")
    if low is not None and high is not None and low >= high:
        raise ValueError("Minimum value must be lower than maximum value.")
    return {"min_value": low, "max_value": high}


@mod_analytics.route("/tags/", methods=["GET"])
def get_available_tags():
    if not is_valid_session(request, config_):
        return jsonify({"auth_fail": True}), 401
    username = get_subject(request, config_)
    sensors = db.session.query(Sensors).all()
    permissions = {
        permission.tag
        for permission in db.session.query(SensorPermissions)
        .filter(SensorPermissions.username == username, SensorPermissions.allowed.is_(True))
        .all()
    }
    result = []
    for sensor in sensors:
        if sensor.owner == username:
            access = "owned"
        elif sensor.tag in permissions:
            access = "shared"
        elif sensor.is_public_read:
            access = "public"
        else:
            continue
        result.append({"tag": sensor.tag, "description": sensor.description or "", "unit": sensor.unit or "", "access": access})
    return jsonify({"result": result})


@mod_analytics.route("/jobs/", methods=["GET", "POST"])
def jobs():
    if not is_valid_session(request, config_):
        return jsonify({"auth_fail": True}), 401
    username = get_subject(request, config_)

    if request.method == "GET":
        jobs = (
            db.session.query(AnalyticsJob)
            .filter(AnalyticsJob.owner == username)
            .order_by(AnalyticsJob.created_at.desc())
            .limit(20)
            .all()
        )
        return jsonify({"result": [_job_payload(job) for job in jobs]})

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "A JSON object is required."}), 400
    try:
        analysis_type, tags, parameters = _validated_analysis(data, username)
        start = _parse_datetime(data.get("start", ""))
        end = _parse_datetime(data.get("end", ""))
        if start >= end:
            raise ValueError("The end time must be later than the start time.")
        if end - start > MAX_RANGE:
            raise ValueError("Choose a time range of 31 days or less.")
    except (TypeError, ValueError) as error:
        return jsonify({"error": str(error)}), 400
    except PermissionError as error:
        return jsonify({"error": str(error)}), 403

    job = AnalyticsJob(
        owner=username,
        analysis_type=analysis_type,
        tags_json=json.dumps(tags),
        parameters_json=json.dumps(parameters),
        start_at=start,
        end_at=end,
        status="queued",
    )
    db.session.add(job)
    db.session.commit()
    try:
        run_analytics_job.delay(job.id)
    except Exception as error:
        job.status = "failed"
        job.error = "Could not queue analytics job. Check the Celery broker."
        job.finished_at = datetime.utcnow()
        db.session.commit()
        return jsonify({"error": job.error, "job": _job_payload(job)}), 503
    return jsonify({"result": _job_payload(job)}), 202


@mod_analytics.route("/schedules/", methods=["GET", "POST"])
def schedules():
    if not is_valid_session(request, config_):
        return jsonify({"auth_fail": True}), 401
    username = get_subject(request, config_)

    if request.method == "GET":
        schedules = (
            db.session.query(AnalyticsSchedule)
            .filter(AnalyticsSchedule.owner == username)
            .order_by(AnalyticsSchedule.created_at.desc())
            .limit(100)
            .all()
        )
        return jsonify({"result": [_schedule_payload(schedule) for schedule in schedules]})

    try:
        configuration = _schedule_configuration(request.get_json(silent=True), username)
    except PermissionError as error:
        return jsonify({"error": str(error)}), 403
    except (TypeError, ValueError) as error:
        return jsonify({"error": str(error)}), 400

    now = datetime.utcnow()
    schedule = AnalyticsSchedule(
        owner=username,
        enabled=True,
        next_run_at=now + timedelta(minutes=configuration["interval_minutes"]),
        **configuration,
    )
    db.session.add(schedule)
    db.session.commit()
    return jsonify({"result": _schedule_payload(schedule)}), 201


@mod_analytics.route("/schedules/<int:schedule_id>/", methods=["PUT", "PATCH", "DELETE"])
def update_schedule(schedule_id):
    if not is_valid_session(request, config_):
        return jsonify({"auth_fail": True}), 401
    username = get_subject(request, config_)
    schedule = (
        db.session.query(AnalyticsSchedule)
        .filter(AnalyticsSchedule.id == schedule_id, AnalyticsSchedule.owner == username)
        .first()
    )
    if schedule is None:
        return jsonify({"error": "Schedule not found."}), 404

    if request.method == "DELETE":
        db.session.delete(schedule)
        db.session.commit()
        return jsonify({"result": True})

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "A JSON object is required."}), 400

    if request.method == "PATCH":
        enabled = data.get("enabled")
        if not isinstance(enabled, bool):
            return jsonify({"error": "Enabled must be true or false."}), 400
        schedule.enabled = enabled
        if enabled:
            schedule.next_run_at = datetime.utcnow() + timedelta(minutes=schedule.interval_minutes)
        db.session.commit()
        return jsonify({"result": _schedule_payload(schedule)})

    try:
        configuration = _schedule_configuration(data, username)
    except PermissionError as error:
        return jsonify({"error": str(error)}), 403
    except (TypeError, ValueError) as error:
        return jsonify({"error": str(error)}), 400

    for field, value in configuration.items():
        setattr(schedule, field, value)
    schedule.next_run_at = datetime.utcnow() + timedelta(minutes=schedule.interval_minutes)
    db.session.commit()
    return jsonify({"result": _schedule_payload(schedule)})
