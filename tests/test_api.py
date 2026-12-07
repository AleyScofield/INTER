import pytest
from app import create_app, db

@pytest.fixture()
def client():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
    with app.test_client() as client:
        yield client
    with app.app_context():
        db.session.remove()
        db.drop_all()

def payload(**overrides):
    data = {
        "device_id": "shelf-01", "event_id": "shelf-01-b1a2c3-0001",
        "boot_id": "b1a2c3", "seq": 1, "device_ts": "2026-11-30T11:00:00Z",
        "t_ms": 14250, "delta_weight_g": -50.0, "delta_count": -1, "status": "normal"
    }
    data.update(overrides)
    return data

def test_normal_event_updates_stock_once(client):
    r = client.post("/api/v1/events", json=payload())
    assert r.status_code == 201
    assert r.json["current_stock"] == -1
    duplicate = client.post("/api/v1/events", json=payload())
    assert duplicate.status_code == 200 and duplicate.json["duplicate"] is True
    assert client.get("/api/v1/stock").json["current_stock"] == -1

def test_uncertain_event_is_saved_but_not_applied(client):
    r = client.post("/api/v1/events", json=payload(status="uncertain", event_id="evt-uncertain"))
    assert r.status_code == 201
    assert r.json["applied_to_stock"] is False
    assert client.get("/api/v1/stock").json["current_stock"] == 0

def test_missing_field_rejected(client):
    data = payload()
    data.pop("boot_id")
    assert client.post("/api/v1/events", json=data).status_code == 400

def test_invalid_status_rejected(client):
    assert client.post("/api/v1/events", json=payload(status="maybe")).status_code == 400

def test_invalid_timestamp_rejected(client):
    assert client.post("/api/v1/events", json=payload(device_ts="not-a-date")).status_code == 400

def test_sequence_collision_rejected(client):
    assert client.post("/api/v1/events", json=payload()).status_code == 201
    r = client.post("/api/v1/events", json=payload(event_id="different-id"))
    assert r.status_code == 409

def test_health(client):
    assert client.get("/health").json["ok"] is True


@pytest.mark.parametrize("device_ts", [None, "", "  "])
def test_unsynchronized_event_time(client, device_ts):
    data = payload(device_ts=device_ts, t_ms=0xFFFFFFFF)
    assert client.post("/api/v1/events", json=data).status_code == 201
    event = client.get("/api/v1/events").json[0]
    assert event["device_ts"] is None
    assert event["t_ms"] == 0xFFFFFFFF
    assert event["received_at"].endswith("+00:00")


def test_missing_device_ts_is_accepted(client):
    data = payload()
    del data["device_ts"]
    assert client.post("/api/v1/events", json=data).status_code == 201
