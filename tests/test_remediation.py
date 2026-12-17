"""Offline unit tests for the convergent remediation branches and S3 crash-resume."""

import pytest
from botocore.exceptions import ClientError

from fenix.services import remediation
from fenix.utils.errors import PermanentError, RetryableError
from fenix.utils.state import load, save


def ownership_tags() -> dict:
    return {
        "ManagedBy": "ppa2",
        "Project": "fenix",
        "GroupId": "grupo-01",
        "Owner": "grupo-01",
    }


def bucket_resource(**overrides) -> dict:
    resource = {
        "type": "s3",
        "group_id": "grupo-01",
        "id": "fenix-grupo-01-demo",
        "expected_tags": ownership_tags(),
        "status": "ready",
    }
    resource.update(overrides)
    return resource


def instance_resource() -> dict:
    return {
        "type": "ec2",
        "group_id": "grupo-01",
        "id": "i-test-001",
        "security_group_id": "sg-test-001",
        "expected_tags": {**ownership_tags(), "Name": "fenix-grupo-01-node"},
        "status": "ready",
    }


class FakeS3:
    """In-memory S3 tag store that can apply or ignore tag writes."""

    def __init__(self, tags, *, apply_put=True, tag_set_error=None):
        self.tags = dict(tags)
        self.apply_put = apply_put
        self.tag_set_error = tag_set_error
        self.get_calls = 0
        self.put_calls = 0

    def get_bucket_tagging(self, **_kwargs):
        self.get_calls += 1
        if self.tag_set_error is not None:
            raise self.tag_set_error
        return {
            "TagSet": [
                {"Key": key, "Value": value} for key, value in self.tags.items()
            ]
        }

    def put_bucket_tagging(self, **kwargs):
        self.put_calls += 1
        if self.apply_put:
            self.tags = {
                item["Key"]: item["Value"] for item in kwargs["Tagging"]["TagSet"]
            }


class FakeEC2:
    """EC2 fake that replays a state sequence and counts start calls."""

    def __init__(self, states):
        self.states = list(states)
        self.start_calls = 0

    def describe_instances(self, **kwargs):
        state = self.states.pop(0) if len(self.states) > 1 else self.states[0]
        tags = instance_resource()["expected_tags"]
        return {
            "Reservations": [
                {
                    "Instances": [
                        {
                            "InstanceId": kwargs["InstanceIds"][0],
                            "State": {"Name": state},
                            "Tags": [
                                {"Key": key, "Value": value}
                                for key, value in tags.items()
                            ],
                        }
                    ]
                }
            ]
        }

    def start_instances(self, **_kwargs):
        self.start_calls += 1
        return {}


@pytest.mark.base
def test_repair_bucket_already_converged_returns_already_ok_without_put(monkeypatch):
    fake_s3 = FakeS3(ownership_tags())
    monkeypatch.setattr(remediation, "client", lambda _service: fake_s3)

    assert remediation._repair_bucket(bucket_resource()) == "already_ok"
    assert fake_s3.put_calls == 0


@pytest.mark.base
def test_repair_bucket_restores_missing_owner_with_single_put(monkeypatch):
    current = {key: value for key, value in ownership_tags().items() if key != "Owner"}
    fake_s3 = FakeS3(current)
    monkeypatch.setattr(remediation, "client", lambda _service: fake_s3)

    assert remediation._repair_bucket(bucket_resource()) == "repaired"
    assert fake_s3.put_calls == 1
    assert fake_s3.tags["Owner"] == "grupo-01"


@pytest.mark.base
def test_repair_bucket_preserves_unrelated_tags_while_merging_expected(monkeypatch):
    current = {**ownership_tags(), "Department": "finance"}
    expected = {**ownership_tags(), "Environment": "demo"}
    fake_s3 = FakeS3(current)
    monkeypatch.setattr(remediation, "client", lambda _service: fake_s3)

    assert remediation._repair_bucket(bucket_resource(expected_tags=expected)) == "repaired"
    assert fake_s3.put_calls == 1
    assert fake_s3.tags["Department"] == "finance"
    assert fake_s3.tags["Environment"] == "demo"


@pytest.mark.base
def test_repair_bucket_rejects_conflicting_expected_tag_without_put(monkeypatch):
    current = {**ownership_tags(), "Department": "finance"}
    expected = {**ownership_tags(), "Department": "engineering"}
    fake_s3 = FakeS3(current)
    monkeypatch.setattr(remediation, "client", lambda _service: fake_s3)

    with pytest.raises(PermanentError):
        remediation._repair_bucket(bucket_resource(expected_tags=expected))
    assert fake_s3.put_calls == 0


@pytest.mark.base
def test_repair_bucket_missing_tag_set_fails_ownership_verification_without_put(monkeypatch):
    error = ClientError(
        {"Error": {"Code": "NoSuchTagSet", "Message": "tag set not found"}},
        "GetBucketTagging",
    )
    fake_s3 = FakeS3({}, tag_set_error=error)
    monkeypatch.setattr(remediation, "client", lambda _service: fake_s3)

    with pytest.raises(PermanentError):
        remediation._repair_bucket(bucket_resource())
    assert fake_s3.put_calls == 0


@pytest.mark.base
def test_repair_bucket_rejects_merged_tag_count_above_limit_without_put(monkeypatch):
    current = {**ownership_tags(), **{f"Extra{i}": "value" for i in range(47)}}
    assert len(current) == 51
    fake_s3 = FakeS3(current)
    monkeypatch.setattr(remediation, "client", lambda _service: fake_s3)

    with pytest.raises(PermanentError):
        remediation._repair_bucket(bucket_resource())
    assert fake_s3.put_calls == 0


@pytest.mark.base
def test_repair_bucket_retries_when_post_put_tags_do_not_converge(monkeypatch):
    current = {key: value for key, value in ownership_tags().items() if key != "Owner"}
    fake_s3 = FakeS3(current, apply_put=False)
    monkeypatch.setattr(remediation, "client", lambda _service: fake_s3)

    with pytest.raises(RetryableError):
        remediation._repair_bucket(bucket_resource())
    assert fake_s3.put_calls == 1


@pytest.mark.base
@pytest.mark.parametrize(
    "resource",
    (
        {},
        {"type": "s3", "group_id": "grupo-01", "expected_tags": ownership_tags(), "status": "ready"},
        {"type": "s3", "group_id": "grupo-01", "id": "fenix-grupo-01-demo", "status": "ready"},
        {"type": "s3", "group_id": "grupo-01", "id": "", "expected_tags": ownership_tags(), "status": "ready"},
    ),
)
def test_repair_bucket_rejects_incomplete_inventory_record_without_client_call(monkeypatch, resource):
    client_calls = []
    monkeypatch.setattr(remediation, "client", lambda service: client_calls.append(service))

    with pytest.raises(PermanentError):
        remediation._repair_bucket(resource)
    assert client_calls == []


@pytest.mark.base
def test_repair_instance_running_is_already_ok_without_start(monkeypatch):
    fake_ec2 = FakeEC2(["running"])
    monkeypatch.setattr(remediation, "client", lambda _service: fake_ec2)

    assert remediation._repair_instance(instance_resource()) == "already_ok"
    assert fake_ec2.start_calls == 0


@pytest.mark.base
def test_repair_instance_pending_is_retryable_without_start(monkeypatch):
    fake_ec2 = FakeEC2(["pending"])
    monkeypatch.setattr(remediation, "client", lambda _service: fake_ec2)

    with pytest.raises(RetryableError):
        remediation._repair_instance(instance_resource())
    assert fake_ec2.start_calls == 0


@pytest.mark.base
def test_repair_instance_terminated_is_permanent_without_start(monkeypatch):
    fake_ec2 = FakeEC2(["terminated"])
    monkeypatch.setattr(remediation, "client", lambda _service: fake_ec2)

    with pytest.raises(PermanentError):
        remediation._repair_instance(instance_resource())
    assert fake_ec2.start_calls == 0


@pytest.mark.base
def test_repair_instance_starts_stopped_instance_and_converges(monkeypatch):
    fake_ec2 = FakeEC2(["stopped", "running"])
    monkeypatch.setattr(remediation, "client", lambda _service: fake_ec2)

    assert remediation._repair_instance(instance_resource()) == "repaired"
    assert fake_ec2.start_calls == 1


@pytest.mark.base
def test_repair_instance_start_to_pending_is_retryable(monkeypatch):
    fake_ec2 = FakeEC2(["stopped", "pending"])
    monkeypatch.setattr(remediation, "client", lambda _service: fake_ec2)

    with pytest.raises(RetryableError):
        remediation._repair_instance(instance_resource())
    assert fake_ec2.start_calls == 1


@pytest.mark.base
def test_repair_instance_start_to_stopped_is_retryable(monkeypatch):
    fake_ec2 = FakeEC2(["stopped", "stopped"])
    monkeypatch.setattr(remediation, "client", lambda _service: fake_ec2)

    with pytest.raises(RetryableError):
        remediation._repair_instance(instance_resource())
    assert fake_ec2.start_calls == 1


@pytest.mark.base
def test_repair_instance_start_to_unexpected_state_is_permanent(monkeypatch):
    fake_ec2 = FakeEC2(["stopped", "terminated"])
    monkeypatch.setattr(remediation, "client", lambda _service: fake_ec2)

    with pytest.raises(PermanentError):
        remediation._repair_instance(instance_resource())
    assert fake_ec2.start_calls == 1


@pytest.mark.base
def test_repair_rejects_inventory_record_without_status(monkeypatch):
    resource = bucket_resource()
    del resource["status"]
    client_calls = []
    monkeypatch.setattr(remediation, "client", lambda service: client_calls.append(service))

    with pytest.raises(PermanentError, match="Resource inventory record is not ready"):
        remediation.repair(resource, "bucket.tags_missing")

    assert client_calls == []


def bucket_inventory() -> dict:
    return {
        "bucket-01": {
            "type": "s3",
            "group_id": "grupo-01",
            "id": "fenix-grupo-01-demo",
            "expected_tags": ownership_tags(),
            "status": "ready",
        }
    }


def bucket_event(**overrides) -> dict:
    value = {
        "schema_version": 1,
        "event_id": "evt-bucket-001",
        "event_type": "bucket.tags_missing",
        "resource_id": "bucket-01",
        "occurred_at": "2026-10-22T18:00:00Z",
        "simulate_failures": 0,
    }
    value.update(overrides)
    return value


def configure_bucket_ledger(monkeypatch, tmp_path):
    inventory_path = tmp_path / "inventory.json"
    events_path = tmp_path / "events.json"
    save(str(inventory_path), bucket_inventory())
    monkeypatch.setattr(remediation, "INVENTORY_PATH", str(inventory_path))
    monkeypatch.setattr(remediation, "EVENTS_PATH", str(events_path))
    return events_path


@pytest.mark.base
def test_bucket_repair_converges_when_ledger_checkpoint_save_fails(monkeypatch, tmp_path):
    path = configure_bucket_ledger(monkeypatch, tmp_path)
    current = {key: value for key, value in ownership_tags().items() if key != "Owner"}
    fake_s3 = FakeS3(current)
    notifications_sent = []
    monkeypatch.setattr(remediation, "client", lambda _service: fake_s3)
    monkeypatch.setattr(remediation, "notify", notifications_sent.append)

    original_save = remediation.save
    checkpoint_failure = {"raised": False}

    def fail_repair_checkpoint_once(file_path, state):
        entry = state.get("evt-bucket-001") if isinstance(state, dict) else None
        if entry and entry.get("repair_done") is True and not checkpoint_failure["raised"]:
            checkpoint_failure["raised"] = True
            raise OSError("simulated ledger checkpoint failure")
        original_save(file_path, state)

    monkeypatch.setattr(remediation, "save", fail_repair_checkpoint_once)

    with pytest.raises(OSError, match="simulated ledger checkpoint failure"):
        remediation.handle(bucket_event())

    assert fake_s3.tags["Owner"] == "grupo-01"
    assert fake_s3.put_calls == 1
    assert notifications_sent == []
    assert load(str(path))["evt-bucket-001"]["repair_done"] is False

    remediation.handle(bucket_event())

    final = load(str(path))["evt-bucket-001"]
    assert fake_s3.put_calls == 1
    assert final["repair_done"] is True
    assert final["repair_result"] == "already_ok"
    assert final["notified"] is True
    assert final["status"] == "complete"
    assert len(notifications_sent) == 1
