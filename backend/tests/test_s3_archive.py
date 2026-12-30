from datetime import datetime, timezone
from types import SimpleNamespace

from app.models.log_entry import LogEntry
from app.services import s3_archive
from tests.conftest import TestSessionLocal, client


class FakeS3Client:
    def __init__(self) -> None:
        self.uploads: list[dict] = []

    def put_object(self, **kwargs) -> None:
        self.uploads.append(kwargs)


def test_archive_uploads_real_logs_as_private_jsonl(monkeypatch) -> None:
    fake_s3 = FakeS3Client()
    monkeypatch.setattr(
        s3_archive,
        "get_settings",
        lambda: SimpleNamespace(s3_bucket="tracepoint-test-archive", aws_region="ap-south-1"),
    )
    monkeypatch.setattr(s3_archive.boto3, "client", lambda *args, **kwargs: fake_s3)

    db = TestSessionLocal()
    try:
        db.add(
            LogEntry(
                service_name="checkout-api",
                environment="production",
                severity="ERROR",
                message="Payment provider timeout",
                occurred_at=datetime(2026, 12, 30, 10, 0, tzinfo=timezone.utc),
                attributes={"attempt": 2},
            )
        )
        db.commit()
        result = s3_archive.archive_logs_to_s3(
            db,
            datetime(2026, 12, 30, 9, 0, tzinfo=timezone.utc),
            datetime(2026, 12, 30, 11, 0, tzinfo=timezone.utc),
        )
    finally:
        db.close()

    assert result["archived_count"] == 1
    assert result["bucket"] == "tracepoint-test-archive"
    assert str(result["object_key"]).endswith(".jsonl")
    assert len(fake_s3.uploads) == 1
    upload = fake_s3.uploads[0]
    assert upload["ServerSideEncryption"] == "AES256"
    assert upload["ContentType"] == "application/x-ndjson"
    assert b"Payment provider timeout" in upload["Body"]


def test_archive_returns_empty_result_without_upload(monkeypatch) -> None:
    fake_s3 = FakeS3Client()
    monkeypatch.setattr(
        s3_archive,
        "get_settings",
        lambda: SimpleNamespace(s3_bucket="tracepoint-test-archive", aws_region="ap-south-1"),
    )
    monkeypatch.setattr(s3_archive.boto3, "client", lambda *args, **kwargs: fake_s3)

    db = TestSessionLocal()
    try:
        result = s3_archive.archive_logs_to_s3(
            db,
            datetime(2026, 12, 30, 9, 0, tzinfo=timezone.utc),
            datetime(2026, 12, 30, 11, 0, tzinfo=timezone.utc),
        )
    finally:
        db.close()

    assert result["archived_count"] == 0
    assert result["object_key"] is None
    assert fake_s3.uploads == []


def test_archive_endpoint_requires_ingestion_key(monkeypatch) -> None:
    from app.core import security

    monkeypatch.setattr(
        security,
        "get_settings",
        lambda: SimpleNamespace(environment="production", ingest_api_key="archive-secret"),
    )
    response = client.post(
        "/api/v1/archives/logs",
        params={
            "start_time": "2026-12-30T09:00:00Z",
            "end_time": "2026-12-30T11:00:00Z",
        },
    )
    assert response.status_code == 401


def test_archive_endpoint_rejects_naive_timestamps() -> None:
    response = client.post(
        "/api/v1/archives/logs",
        params={
            "start_time": "2026-12-30T09:00:00",
            "end_time": "2026-12-30T11:00:00Z",
        },
    )
    assert response.status_code == 422
