import hashlib
import re
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from uuid import UUID

from app.models.log_entry import LogEntry
from app.schemas.detection import DetectionItem, DetectionResponse

_VARIABLE_PATTERNS = (
    (re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I), "<uuid>"),
    (re.compile(r"\b0x[0-9a-f]+\b", re.I), "<hex>"),
    (re.compile(r"\b\d+(?:\.\d+)?\b"), "<number>"),
)


def normalize_message(message: str) -> str:
    """Replace volatile values so equivalent errors share a stable fingerprint."""
    normalized = message.lower().strip()
    for pattern, replacement in _VARIABLE_PATTERNS:
        normalized = pattern.sub(replacement, normalized)
    return re.sub(r"\s+", " ", normalized)


def fingerprint(service_name: str, message: str) -> str:
    source = f"{service_name.lower()}:{normalize_message(message)}"
    return hashlib.sha256(source.encode("utf-8")).hexdigest()[:16]


def detect_patterns(
    logs: list[LogEntry],
    *,
    window_minutes: int = 15,
    recurrence_threshold: int = 3,
    spike_ratio: float = 3.0,
    spike_minimum: int = 5,
    now: datetime | None = None,
) -> DetectionResponse:
    """Produce deterministic recurring-error and error-volume spike detections."""
    current_time = now or datetime.now(timezone.utc)
    window_start = current_time - timedelta(minutes=window_minutes)
    baseline_start = current_time - timedelta(minutes=window_minutes * 2)

    current_logs = [
        log for log in logs
        if window_start <= _as_utc(log.occurred_at) <= current_time
        and log.severity in {"ERROR", "CRITICAL"}
    ]
    baseline_logs = [
        log for log in logs
        if baseline_start <= _as_utc(log.occurred_at) < window_start
        and log.severity in {"ERROR", "CRITICAL"}
    ]

    detections: list[DetectionItem] = []
    grouped: dict[tuple[str, str, str], list[LogEntry]] = defaultdict(list)
    for log in current_logs:
        grouped[(log.service_name, log.environment, fingerprint(log.service_name, log.message))].append(log)

    for (service_name, environment, key), events in grouped.items():
        if len(events) < recurrence_threshold:
            continue
        ordered = sorted(events, key=lambda item: _as_utc(item.occurred_at))
        detections.append(
            DetectionItem(
                detection_id=f"recurring-{service_name}-{environment}-{key}",
                detection_type="RECURRING_ERROR",
                title=f"Recurring error in {service_name}",
                service_name=service_name,
                environment=environment,
                severity="CRITICAL" if any(item.severity == "CRITICAL" for item in events) else "ERROR",
                summary=f"The same normalized error pattern occurred {len(events)} times in the last {window_minutes} minutes.",
                fingerprint=key,
                occurrences=len(events),
                baseline_occurrences=None,
                observed_ratio=None,
                first_seen=min(_as_utc(item.occurred_at) for item in events),
                last_seen=max(_as_utc(item.occurred_at) for item in events),
                sample_message=ordered[-1].message,
                evidence_log_ids=[item.id for item in sorted(events, key=lambda item: _as_utc(item.occurred_at), reverse=True)[:10]],
                rule="recurrence_count",
            )
        )

    current_counts = defaultdict(int)
    baseline_counts = defaultdict(int)
    for item in current_logs:
        current_counts[(item.service_name, item.environment)] += 1
    for item in baseline_logs:
        baseline_counts[(item.service_name, item.environment)] += 1

    for service_name, environment in sorted(current_counts):
        current_count = current_counts[(service_name, environment)]
        baseline_count = baseline_counts[(service_name, environment)]
        if current_count < spike_minimum:
            continue
        if baseline_count > 0 and current_count < baseline_count * spike_ratio:
            continue
        ratio = round(current_count / baseline_count, 2) if baseline_count else None
        evidence = [
            item for item in sorted(
                current_logs,
                key=lambda item: _as_utc(item.occurred_at),
                reverse=True,
            )
            if item.service_name == service_name and item.environment == environment
        ][:10]
        detections.append(
            DetectionItem(
                detection_id=f"error-spike-{service_name}-{environment}",
                detection_type="ERROR_VOLUME_SPIKE",
                title=f"Error volume increased in {service_name}",
                service_name=service_name,
                environment=environment,
                severity="CRITICAL" if any(item.severity == "CRITICAL" for item in evidence) else "ERROR",
                summary=(
                    f"{current_count} errors occurred in the current {window_minutes}-minute window, "
                    + (
                        f"compared with {baseline_count} in the previous window ({ratio}x)."
                        if baseline_count
                        else "with no errors in the previous comparison window."
                    )
                ),
                fingerprint=None,
                occurrences=current_count,
                baseline_occurrences=baseline_count,
                observed_ratio=ratio,
                first_seen=min(_as_utc(item.occurred_at) for item in evidence),
                last_seen=max(_as_utc(item.occurred_at) for item in evidence),
                sample_message=evidence[0].message,
                evidence_log_ids=[item.id for item in evidence],
                rule="error_volume_spike",
            )
        )

    detections.sort(key=lambda item: (item.severity != "CRITICAL", item.detection_type, item.service_name))
    return DetectionResponse(
        generated_at=current_time,
        window_minutes=window_minutes,
        detections=detections,
        total=len(detections),
    )


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)
