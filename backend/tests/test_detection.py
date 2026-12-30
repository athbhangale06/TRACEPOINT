from datetime import datetime, timedelta, timezone
from uuid import uuid4

from app.models.log_entry import LogEntry
from app.services.detection import detect_patterns, fingerprint, normalize_message
from tests.conftest import TestSessionLocal, client


def make_log(minutes_ago: int, message: str, service: str = "checkout-api", severity: str = "ERROR") -> LogEntry:
    return LogEntry(
        id=uuid4(),
        service_name=service,
        environment="production",
        severity=severity,
        message=message,
        occurred_at=datetime.now(timezone.utc) - timedelta(minutes=minutes_ago),
        attributes={},
    )


def test_normalization_groups_variable_values() -> None:
    first = "Request 123 failed for user 8f14e45f-ea9d-4f9d-ae9d-123456789abc"
    second = "Request 456 failed for user 8f14e45f-ea9d-4f9d-ae9d-abcdefabcdef"
    assert normalize_message(first) == normalize_message(second)
    assert fingerprint("checkout-api", first) == fingerprint("checkout-api", second)


def test_recurring_errors_are_separated_by_environment() -> None:
    production = make_log(2, "Database unavailable", service="catalog-api")
    staging = make_log(3, "Database unavailable", service="catalog-api")
    staging.environment = "staging"
    result = detect_patterns(
        [production, staging],
        recurrence_threshold=2,
        now=datetime.now(timezone.utc),
    )
    recurring = [item for item in result.detections if item.detection_type == "RECURRING_ERROR"]
    assert recurring == []


def test_detects_recurring_error_with_evidence() -> None:
    logs = [
        make_log(2, "Payment provider timed out for request 123"),
        make_log(3, "Payment provider timed out for request 456"),
        make_log(4, "Payment provider timed out for request 789"),
    ]
    result = detect_patterns(logs, now=datetime.now(timezone.utc))
    recurring = [item for item in result.detections if item.detection_type == "RECURRING_ERROR"]
    assert len(recurring) == 1
    assert recurring[0].occurrences == 3
    assert len(recurring[0].evidence_log_ids) == 3


def test_does_not_flag_below_recurrence_threshold() -> None:
    logs = [make_log(2, "Database connection failed"), make_log(3, "Database connection failed")]
    result = detect_patterns(logs, recurrence_threshold=3, now=datetime.now(timezone.utc))
    assert not any(item.detection_type == "RECURRING_ERROR" for item in result.detections)


def test_detects_error_volume_spike_against_previous_window() -> None:
    now = datetime.now(timezone.utc)
    logs = [make_log(2 + index % 4, f"Unique error {index}") for index in range(6)]
    logs += [make_log(18 + index % 4, f"Earlier error {index}") for index in range(2)]
    result = detect_patterns(logs, window_minutes=15, spike_minimum=5, spike_ratio=2, now=now)
    spike = [item for item in result.detections if item.detection_type == "ERROR_VOLUME_SPIKE"]
    assert len(spike) == 1
    assert spike[0].occurrences == 6
    assert spike[0].baseline_occurrences == 2
    assert spike[0].observed_ratio == 3.0


def test_does_not_flag_spike_below_minimum_count() -> None:
    logs = [make_log(2, "Error one"), make_log(3, "Error two")]
    result = detect_patterns(logs, spike_minimum=5, now=datetime.now(timezone.utc))
    assert not any(item.detection_type == "ERROR_VOLUME_SPIKE" for item in result.detections)


def test_detection_endpoint_returns_empty_state() -> None:
    response = client.get("/api/v1/detections")
    assert response.status_code == 200
    assert response.json()["total"] == 0
    assert response.json()["detections"] == []


def test_detection_endpoint_validates_rule_parameters() -> None:
    response = client.get("/api/v1/detections", params={"window_minutes": 0})
    assert response.status_code == 422

def test_ignores_future_dated_events() -> None:
    now = datetime.now(timezone.utc)
    future_log = LogEntry(
        id=uuid4(),
        service_name="checkout-api",
        environment="production",
        severity="ERROR",
        message="Future event",
        occurred_at=now + timedelta(minutes=5),
        attributes={},
    )
    result = detect_patterns(
        [future_log],
        recurrence_threshold=2,
        spike_minimum=2,
        now=now,
    )
    assert result.total == 0
