"""Exercise the running Flask server with firmware-shaped JSON."""
import json
import sys
from pathlib import Path
from urllib.request import Request, urlopen
from uuid import uuid4

base_url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5001"


def get(path):
    with urlopen(base_url + path, timeout=5) as response:
        return json.load(response)


def post(event):
    request = Request(
        base_url + "/api/v1/events",
        data=json.dumps(event).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urlopen(request, timeout=5) as response:
        return response.status, json.load(response)


initial = get("/api/v1/stock")["current_stock"]
normal = json.loads(Path(__file__).with_name("sample_event.json").read_text())
boot = uuid4().hex[:6]
normal.update(boot_id=boot, event_id=f"shelf-01-{boot}-0001")
uncertain = {
    **normal,
    "event_id": f"shelf-01-{boot}-0002",
    "seq": 2,
    "t_ms": 16250,
    "delta_weight_g": -30,
    "delta_count": -1,
    "status": "uncertain",
}
for label, event, expected in [
    ("normal", normal, (201, False, True)),
    ("uncertain", uncertain, (201, False, False)),
    ("duplicate", normal, (200, True, True)),
]:
    status, result = post(event)
    assert (status, result["duplicate"], result["applied_to_stock"]) == expected
    assert get("/api/v1/stock")["current_stock"] == initial + 1
    print(label, status, json.dumps(result))

events = [row for row in get("/api/v1/events") if row["boot_id"] == boot]
assert len(events) == 2 and all(row["device_ts"] is None for row in events)
with urlopen(base_url + "/", timeout=5) as response:
    assert response.status == 200 and b"Smart Shelf" in response.read()
print(f"OK: dashboard HTTP 200, {len(events)} new rows, stock {initial} -> {initial + 1}")
