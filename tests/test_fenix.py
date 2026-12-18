"""Pruebas sin conexión del contrato del webhook, la inyección de fallas y el stub de notificaciones."""

import asyncio
import json
import logging
import time

import httpx
import pytest
from botocore.exceptions import ClientError

from fenix.services import demo, notifications, receiver
from fenix.utils.crypto import signature, verify
from fenix.utils.errors import PermanentError, RetryableError, ValidationError
from fenix.utils.logging_json import JSONFormatter
from tests.stubs import FakeTelegramResponse, install_telegram_stub


SECRET = "test-secret-long-enough-for-hmac"


def valid_inventory() -> dict:
    return {
        "node-01": {
            "type": "ec2",
            "group_id": "grupo-01",
            "id": "i-test-001",
            "security_group_id": "sg-test-001",
            "expected_tags": {
                "ManagedBy": "ppa2",
                "Project": "fenix",
                "GroupId": "grupo-01",
                "Owner": "grupo-01",
                "Name": "fenix-grupo-01-node",
            },
            "status": "ready",
        }
    }


def signed_header(body: bytes, timestamp: int | None = None) -> str:
    timestamp = int(time.time()) if timestamp is None else timestamp
    return f"t={timestamp},v1={signature(SECRET, timestamp, body)}"


def post(body: bytes, headers=None):
    async def request():
        transport = httpx.ASGITransport(app=receiver.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.post("/webhook", content=body, headers=headers or {})

    return asyncio.run(request())


def forbidden_client(_service: str):
    raise AssertionError("cloud client must not be created")


def use_demo_client(monkeypatch, expected_service: str, fake) -> None:
    def choose(service: str):
        if service != expected_service:
            raise AssertionError("inject_fault requested an unexpected cloud service")
        return fake

    monkeypatch.setattr(demo, "client", choose)


def write_inventory(tmp_path, inventory: dict) -> str:
    path = tmp_path / "inventory.json"
    path.write_text(json.dumps(inventory), encoding="utf-8")
    return str(path)


def bucket_inventory() -> dict:
    inventory = valid_inventory()
    inventory["bucket-01"] = {
        "type": "s3",
        "group_id": "grupo-01",
        "id": "fenix-grupo-01-demo",
        "expected_tags": {
            "ManagedBy": "ppa2",
            "Project": "fenix",
            "GroupId": "grupo-01",
            "Owner": "grupo-01",
        },
        "status": "ready",
    }
    return inventory


def configure_receiver(monkeypatch, published=None):
    monkeypatch.setenv("WEBHOOK_SECRET", SECRET)
    monkeypatch.setenv("QUEUE_PREFIX", "fenix-grupo-01")
    monkeypatch.setattr(receiver, "load", lambda _path: valid_inventory())
    monkeypatch.setattr(receiver, "queue_url", lambda _prefix: "local-queue-url")
    monkeypatch.setattr(
        receiver,
        "publish",
        lambda _url, event: (published.append(event) or "message-001") if published is not None else "message-001",
    )


@pytest.mark.base
def test_signature_authenticates_raw_bytes_and_rejects_ambiguous_headers():
    body = b'{"x":1}'
    header = signed_header(body, timestamp=1000)
    verify(SECRET, header, body, now=1000)
    with pytest.raises(ValidationError):
        verify(SECRET, header, b'{"x": 1}', now=1000)
    with pytest.raises(ValidationError):
        verify(SECRET, header + ",t=1000", body, now=1000)
    with pytest.raises(ValidationError):
        verify(SECRET, header, body, now=1301)


@pytest.mark.base
@pytest.mark.parametrize(
    "header_mode",
    ["missing", "malformed", "wrong", "stale"],
)
def test_signature_failures_return_401_without_publishing(monkeypatch, header_mode):
    published = []
    configure_receiver(monkeypatch, published)
    body = b'{"schema_version":1}'
    if header_mode == "missing":
        headers = {}
    elif header_mode == "malformed":
        headers = {"X-Webhook-Signature": "v1=not-a-signature"}
    elif header_mode == "wrong":
        valid = signed_header(body)
        wrong = "1" if valid[-1] == "0" else "0"
        headers = {"X-Webhook-Signature": valid[:-1] + wrong}
    else:
        old = int(time.time()) - 301
        headers = {"X-Webhook-Signature": signed_header(body, old)}
    response = post(body, headers)
    assert response.status_code == 401
    assert published == []


@pytest.mark.base
def test_duplicate_signature_headers_return_401(monkeypatch):
    published = []
    configure_receiver(monkeypatch, published)
    body = b"{}"
    signed = signed_header(body)
    response = post(
        body,
        [("X-Webhook-Signature", signed), ("X-Webhook-Signature", signed)],
    )
    assert response.status_code == 401
    assert published == []


@pytest.mark.base
def test_signed_invalid_json_is_400_and_signed_list_is_422(monkeypatch):
    published = []
    configure_receiver(monkeypatch, published)
    invalid_json = b"{bad"
    response = post(invalid_json, {"X-Webhook-Signature": signed_header(invalid_json)})
    assert response.status_code == 400

    array = b"[]"
    response = post(array, {"X-Webhook-Signature": signed_header(array)})
    assert response.status_code == 422
    assert published == []


@pytest.mark.base
def test_valid_signed_event_returns_202_only_after_publish_confirmation(monkeypatch):
    published = []
    configure_receiver(monkeypatch, published)
    body = (
        b'{"schema_version":1,"event_id":"evt-node-001","event_type":"instance.stopped",'
        b'"resource_id":"node-01","occurred_at":"2026-10-22T18:00:00Z","simulate_failures":0}'
    )
    response = post(body, {"X-Webhook-Signature": signed_header(body)})
    assert response.status_code == 202
    assert response.json() == {
        "status": "accepted",
        "event_id": "evt-node-001",
        "message_id": "message-001",
    }
    assert published[0]["event_id"] == "evt-node-001"


@pytest.mark.base
def test_published_event_logs_observed_latency_ms(monkeypatch, caplog):
    published = []
    configure_receiver(monkeypatch, published)

    class MockClock:
        readings = iter((12.0, 12.125))

        @classmethod
        def perf_counter(cls):
            return next(cls.readings)

    monkeypatch.setattr(receiver, "time", MockClock)
    body = (
        b'{"schema_version":1,"event_id":"evt-node-001","event_type":"instance.stopped",'
        b'"resource_id":"node-01","occurred_at":"2026-10-22T18:00:00Z","simulate_failures":0}'
    )
    with caplog.at_level(logging.INFO, logger=receiver.logger.name):
        response = post(body, {"X-Webhook-Signature": signed_header(body)})

    assert response.status_code == 202
    assert published[0]["event_id"] == "evt-node-001"
    records = [record for record in caplog.records if record.name == receiver.logger.name]
    assert len(records) == 1
    assert records[0].getMessage() == "webhook_published"
    assert records[0].latency_ms == pytest.approx(125.0)
    formatted = json.loads(JSONFormatter().format(records[0]))
    assert formatted["latency_ms"] == pytest.approx(125.0)
    assert formatted["event_id"] == "evt-node-001"
    assert formatted["message_id"] == "message-001"


@pytest.mark.base
def test_invalid_utf8_duplicate_keys_and_oversized_body_are_rejected(monkeypatch):
    published = []
    configure_receiver(monkeypatch, published)
    invalid_utf8 = b"\xff"
    assert post(
        invalid_utf8,
        {"X-Webhook-Signature": signed_header(invalid_utf8)},
    ).status_code == 400
    duplicate = b'{"schema_version":1,"schema_version":1}'
    assert post(duplicate, {"X-Webhook-Signature": signed_header(duplicate)}).status_code == 400
    assert post(b"x" * 16_385).status_code == 413
    assert published == []


@pytest.mark.base
@pytest.mark.parametrize(
    "event",
    [
        b'{"schema_version":1,"event_id":"evt-001","event_type":"instance.stopped","resource_id":"arbitrary","occurred_at":"2026-10-22T18:00:00Z","simulate_failures":0}',
        b'{"schema_version":1,"event_id":"evt-001","event_type":"instance.stopped","resource_id":"node-01","occurred_at":"2026-10-22T18:00:00Z","simulate_failures":0,"extra":true}',
    ],
)
def test_bad_alias_and_extra_event_fields_return_422_without_publish(monkeypatch, event):
    published = []
    configure_receiver(monkeypatch, published)
    response = post(event, {"X-Webhook-Signature": signed_header(event)})
    assert response.status_code == 422
    assert published == []


@pytest.mark.base
def test_sqs_failure_returns_503_without_false_acceptance(monkeypatch):
    configure_receiver(monkeypatch)

    def unavailable(_url, _event):
        raise ClientError(
            {"Error": {"Code": "ServiceUnavailable", "Message": "not exposed"}},
            "SendMessage",
        )

    monkeypatch.setattr(receiver, "publish", unavailable)
    body = (
        b'{"schema_version":1,"event_id":"evt-node-001","event_type":"instance.stopped",'
        b'"resource_id":"node-01","occurred_at":"2026-10-22T18:00:00Z","simulate_failures":0}'
    )
    response = post(body, {"X-Webhook-Signature": signed_header(body)})
    assert response.status_code == 503


class FakeEC2:
    def __init__(self, state="running", tags=None, *, confirm=True, terminal=False):
        self.state = state
        self.tags = dict(tags if tags is not None else valid_inventory()["node-01"]["expected_tags"])
        self.confirm = confirm
        self.terminal = terminal
        self.describe_calls = 0
        self.stop_calls = []

    def describe_instances(self, *, InstanceIds):
        self.describe_calls += 1
        if self.describe_calls > 1:
            if self.terminal:
                self.state = "terminated"
            elif self.confirm:
                self.state = "stopped"
        instance = {
            "InstanceId": InstanceIds[0],
            "State": {"Name": self.state},
            "Tags": [{"Key": key, "Value": value} for key, value in self.tags.items()],
        }
        return {"Reservations": [{"Instances": [instance]}]}

    def stop_instances(self, *, InstanceIds):
        self.stop_calls.append(tuple(InstanceIds))
        self.state = "stopping"


class FakeS3:
    def __init__(self, tags=None, *, missing_tag_set=False):
        self.tags = dict(tags or {})
        self.missing_tag_set = missing_tag_set
        self.put_calls = 0

    def get_bucket_tagging(self, *, Bucket):
        if self.missing_tag_set:
            raise ClientError(
                {"Error": {"Code": "NoSuchTagSet", "Message": "no tags"}},
                "GetBucketTagging",
            )
        return {
            "TagSet": [
                {"Key": key, "Value": value} for key, value in sorted(self.tags.items())
            ]
        }

    def put_bucket_tagging(self, *, Bucket, Tagging):
        self.put_calls += 1
        self.tags = {item["Key"]: item["Value"] for item in Tagging["TagSet"]}


@pytest.mark.base
@pytest.mark.parametrize("alias", ["node-99", "bucket-99", "", None])
def test_f02_inject_fault_rejects_unknown_alias_before_cloud_access(monkeypatch, alias):
    monkeypatch.setattr(demo, "client", forbidden_client)
    with pytest.raises(ValidationError):
        demo.inject_fault(alias)


@pytest.mark.base
def test_f02_inject_fault_requires_ready_owned_inventory(monkeypatch, tmp_path):
    inventory = valid_inventory()
    inventory["node-01"]["status"] = "provisioning"
    monkeypatch.setattr(demo, "INVENTORY_PATH", write_inventory(tmp_path, inventory))
    monkeypatch.setattr(demo, "client", forbidden_client)
    with pytest.raises(ValidationError):
        demo.inject_fault("node-01")


@pytest.mark.base
def test_f02_inject_fault_rejects_foreign_expected_owner_before_stop(monkeypatch, tmp_path):
    inventory = valid_inventory()
    inventory["node-01"]["expected_tags"]["Owner"] = "otro-grupo"
    monkeypatch.setattr(demo, "INVENTORY_PATH", write_inventory(tmp_path, inventory))
    ec2 = FakeEC2(tags=inventory["node-01"]["expected_tags"])
    use_demo_client(monkeypatch, "ec2", ec2)
    with pytest.raises(PermanentError):
        demo.inject_fault("node-01")
    assert ec2.stop_calls == []


@pytest.mark.base
def test_f02_inject_fault_rejects_cloud_tags_from_another_group(monkeypatch, tmp_path):
    inventory = valid_inventory()
    monkeypatch.setattr(demo, "INVENTORY_PATH", write_inventory(tmp_path, inventory))
    foreign = dict(inventory["node-01"]["expected_tags"])
    foreign["Owner"] = "otro-grupo"
    ec2 = FakeEC2(tags=foreign)
    use_demo_client(monkeypatch, "ec2", ec2)
    with pytest.raises(PermanentError):
        demo.inject_fault("node-01")
    assert ec2.stop_calls == []


@pytest.mark.base
def test_f02_inject_fault_stops_owned_ec2_once_and_confirms_state(monkeypatch, tmp_path):
    inventory = valid_inventory()
    monkeypatch.setattr(demo, "INVENTORY_PATH", write_inventory(tmp_path, inventory))
    ec2 = FakeEC2()
    use_demo_client(monkeypatch, "ec2", ec2)
    sleeps = []
    monkeypatch.setattr(demo.time, "sleep", sleeps.append)

    demo.inject_fault("node-01")

    assert ec2.stop_calls == [("i-test-001",)]
    assert ec2.state == "stopped"
    assert sleeps == []

    demo.inject_fault("node-01")
    assert ec2.stop_calls == [("i-test-001",)]


@pytest.mark.base
def test_f02_inject_fault_reports_terminal_ec2_state(monkeypatch, tmp_path):
    inventory = valid_inventory()
    monkeypatch.setattr(demo, "INVENTORY_PATH", write_inventory(tmp_path, inventory))
    ec2 = FakeEC2(terminal=True)
    use_demo_client(monkeypatch, "ec2", ec2)
    monkeypatch.setattr(demo.time, "sleep", lambda _seconds: None)
    with pytest.raises(PermanentError, match="terminal state"):
        demo.inject_fault("node-01")


@pytest.mark.base
def test_f02_inject_fault_bounds_stop_confirmation_polling(monkeypatch, tmp_path):
    inventory = valid_inventory()
    monkeypatch.setattr(demo, "INVENTORY_PATH", write_inventory(tmp_path, inventory))
    ec2 = FakeEC2(confirm=False)
    use_demo_client(monkeypatch, "ec2", ec2)
    sleeps = []
    monkeypatch.setattr(demo.time, "sleep", sleeps.append)
    with pytest.raises(PermanentError, match="not confirmed"):
        demo.inject_fault("node-01")
    assert len(sleeps) == 10


@pytest.mark.base
def test_f03_inject_fault_removes_only_bucket_owner_tag_and_is_idempotent(monkeypatch, tmp_path):
    inventory = bucket_inventory()
    monkeypatch.setattr(demo, "INVENTORY_PATH", write_inventory(tmp_path, inventory))
    expected = dict(inventory["bucket-01"]["expected_tags"])
    s3 = FakeS3({**expected, "Department": "test-lab"})
    use_demo_client(monkeypatch, "s3", s3)

    demo.inject_fault("bucket-01")

    assert s3.tags == {
        **{key: value for key, value in expected.items() if key != "Owner"},
        "Department": "test-lab",
    }
    assert s3.put_calls == 1

    demo.inject_fault("bucket-01")
    assert s3.put_calls == 1


@pytest.mark.base
def test_f03_inject_fault_rejects_bucket_owner_from_another_group(monkeypatch, tmp_path):
    inventory = bucket_inventory()
    monkeypatch.setattr(demo, "INVENTORY_PATH", write_inventory(tmp_path, inventory))
    expected = dict(inventory["bucket-01"]["expected_tags"])
    s3 = FakeS3({**expected, "Owner": "otro-grupo"})
    use_demo_client(monkeypatch, "s3", s3)
    with pytest.raises(PermanentError, match="another group"):
        demo.inject_fault("bucket-01")
    assert s3.put_calls == 0


@pytest.mark.base
def test_f03_inject_fault_requires_verifiable_bucket_ownership(monkeypatch, tmp_path):
    inventory = bucket_inventory()
    monkeypatch.setattr(demo, "INVENTORY_PATH", write_inventory(tmp_path, inventory))
    s3 = FakeS3(missing_tag_set=True)
    use_demo_client(monkeypatch, "s3", s3)
    with pytest.raises(PermanentError, match="ownership cannot be verified"):
        demo.inject_fault("bucket-01")
    assert s3.put_calls == 0


@pytest.mark.base
def test_f03_inject_fault_rejects_bucket_name_outside_group(monkeypatch, tmp_path):
    inventory = bucket_inventory()
    inventory["bucket-01"]["id"] = "fenix-otro-grupo-demo"
    monkeypatch.setattr(demo, "INVENTORY_PATH", write_inventory(tmp_path, inventory))
    monkeypatch.setattr(demo, "client", forbidden_client)
    with pytest.raises(PermanentError, match="does not match the group inventory"):
        demo.inject_fault("bucket-01")


@pytest.mark.base
def test_f14_notify_stub_simulates_429_without_real_telegram_http(monkeypatch):
    stub = install_telegram_stub(
        monkeypatch,
        [FakeTelegramResponse(429, headers={"Retry-After": "90"})],
    )

    with pytest.raises(RetryableError) as failure:
        notifications.notify("repair complete")

    assert failure.value.retry_after == 30
    assert len(stub.calls) == 1
    url, kwargs = stub.calls[0]
    assert url == "https://api.telegram.org/bot123456:stub-token-never-sent/sendMessage"
    assert kwargs["json"] == {"chat_id": "-100123456", "text": "repair complete"}
    assert kwargs["timeout"] == (2, 5)
    assert kwargs["allow_redirects"] is False


@pytest.mark.base
def test_f14_notify_stub_permanent_failure_is_not_retried(monkeypatch):
    stub = install_telegram_stub(
        monkeypatch,
        [
            FakeTelegramResponse(
                400,
                payload={"ok": False, "error_code": 400, "description": "Bad Request"},
            )
        ],
    )

    with pytest.raises(PermanentError) as failure:
        notifications.notify("repair complete")

    assert "Bad Request" not in str(failure.value)
    assert len(stub.calls) == 1
