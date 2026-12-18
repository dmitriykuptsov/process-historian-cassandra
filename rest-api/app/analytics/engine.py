import math
import statistics
from math import fsum
from datetime import timedelta, timezone

from cassandra import ConsistencyLevel
from cassandra.cluster import Cluster
from cassandra.query import SimpleStatement

from app import config_ as config


MAX_POINTS_PER_TAG = 100000
MAX_ANOMALIES_PER_TAG = 500


def read_series(session, statement, tag, start, end):
    points = []
    # The ingest endpoint derives the bucket using the writer's local timezone.
    # Include adjacent partitions so UTC requests also find points around midnight.
    bucket = start.date() - timedelta(days=1)
    last_bucket = end.date() + timedelta(days=1)
    truncated = False
    while bucket <= last_bucket:
        rows = session.execute(
            statement,
            (tag, bucket.strftime("%Y-%m-%d"), start, end),
        )
        for row in rows:
            timestamp = row.ts
            if timestamp.tzinfo is None:
                timestamp = timestamp.replace(tzinfo=timezone.utc)
            value = float(row.value)
            if math.isfinite(value):
                points.append((timestamp, value))
            if len(points) >= MAX_POINTS_PER_TAG:
                truncated = True
                break
        if truncated:
            break
        bucket += timedelta(days=1)
    points.sort(key=lambda point: point[0])
    return points, truncated


def _event(point, score, reason):
    timestamp, value = point
    return {
        "timestamp": timestamp.astimezone(timezone.utc).isoformat(),
        "value": value,
        "score": round(float(score), 3),
        "reason": reason,
    }


def analyze_points(points, analysis_type, parameters):
    if analysis_type == "spike":
        return _spikes(points, float(parameters.get("threshold", 3.5)))
    if analysis_type == "rolling_zscore":
        return _rolling_deviations(
            points,
            int(parameters.get("window", 12)),
            float(parameters.get("threshold", 3.0)),
        )
    if analysis_type == "flatline":
        return _flatlines(points, int(parameters.get("min_repeats", 5)))
    if analysis_type == "bounds":
        return _bounds(
            points,
            parameters.get("min_value"),
            parameters.get("max_value"),
        )
    raise ValueError("Unsupported analysis type")


def _spikes(points, threshold):
    values = [point[1] for point in points]
    if len(values) < 3:
        return []
    median = statistics.median(values)
    deviations = [abs(value - median) for value in values]
    mad = statistics.median(deviations)
    if mad:
        scores = [0.6745 * (value - median) / mad for value in values]
    else:
        spread = statistics.pstdev(values)
        scores = [(value - median) / spread if spread else 0 for value in values]
    return [
        _event(point, score, "Robust deviation from the series median")
        for point, score in zip(points, scores)
        if abs(score) >= threshold
    ][:MAX_ANOMALIES_PER_TAG]


def _rolling_deviations(points, window, threshold):
    anomalies = []
    baseline_values = [value for _, value in points[:window]]
    total = fsum(baseline_values)
    total_squares = fsum(value * value for value in baseline_values)
    for index in range(window, len(points)):
        mean = total / window
        variance = max(0.0, total_squares / window - mean * mean)
        spread = math.sqrt(variance)
        deviation = abs(points[index][1] - mean)
        score = deviation / spread if spread else (float("inf") if deviation else 0)
        if score >= threshold:
            anomalies.append(
                _event(points[index], score if math.isfinite(score) else 999999, "Deviation from prior rolling window")
            )
            if len(anomalies) >= MAX_ANOMALIES_PER_TAG:
                break
        removed = points[index - window][1]
        added = points[index][1]
        total += added - removed
        total_squares += added * added - removed * removed
    return anomalies


def _flatlines(points, min_repeats):
    anomalies = []
    run_start = 0
    for index in range(1, len(points) + 1):
        if index < len(points) and points[index][1] == points[run_start][1]:
            continue
        run_length = index - run_start
        if run_length >= min_repeats:
            event = _event(points[run_start], run_length, f"Same reading repeated {run_length} times")
            event["repeat_count"] = run_length
            anomalies.append(event)
        if len(anomalies) >= MAX_ANOMALIES_PER_TAG or index >= len(points):
            break
        run_start = index
    return anomalies


def _bounds(points, min_value, max_value):
    anomalies = []
    for point in points:
        value = point[1]
        below = min_value is not None and value < float(min_value)
        above = max_value is not None and value > float(max_value)
        if below or above:
            bound = float(min_value) if below else float(max_value)
            reason = "Below configured minimum" if below else "Above configured maximum"
            anomalies.append(_event(point, abs(value - bound), reason))
            if len(anomalies) >= MAX_ANOMALIES_PER_TAG:
                break
    return anomalies


def run_analysis(tags, analysis_type, parameters, start, end):
    cluster = Cluster(config["CASSANDRA_NODES"])
    try:
        session = cluster.connect(config["CASSANDRA_KEYSPACE"])
        statement = SimpleStatement(
            "SELECT ts, value FROM ph WHERE tag = %s AND date_bucket = %s "
            "AND ts >= %s AND ts <= %s",
            consistency_level=ConsistencyLevel.QUORUM,
        )
        sources = []
        for tag in tags:
            points, truncated = read_series(session, statement, tag, start, end)
            anomalies = analyze_points(points, analysis_type, parameters)
            sources.append({
                "tag": tag,
                "measurement_count": len(points),
                "anomaly_count": len(anomalies),
                "truncated": truncated,
                "anomalies": anomalies,
            })
    finally:
        cluster.shutdown()
    return {
        "analysis_type": analysis_type,
        "start": start.replace(tzinfo=timezone.utc).isoformat(),
        "end": end.replace(tzinfo=timezone.utc).isoformat(),
        "source_count": len(tags),
        "anomaly_count": sum(source["anomaly_count"] for source in sources),
        "sources": sources,
    }
