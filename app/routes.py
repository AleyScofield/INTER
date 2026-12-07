from datetime import datetime, timezone
from math import isfinite
from flask import Blueprint, jsonify, render_template, request
from sqlalchemy import update
from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.exc import IntegrityError
from . import db
from .models import Device, Product, StockEvent, ensure_default_product

api = Blueprint("main", __name__)

REQUIRED = {
    "device_id": str, "event_id": str, "boot_id": str, "seq": int,
    "t_ms": int, "delta_weight_g": (int, float),
    "delta_count": int, "status": str,
}

def validate_payload(data):
    if not isinstance(data, dict):
        return "JSON body must be an object."
    for key, expected in REQUIRED.items():
        if key not in data:
            return f"Missing required field: {key}"
        value = data[key]
        if isinstance(expected, tuple):
            if isinstance(value, bool) or not isinstance(value, expected):
                return f"Field '{key}' must be numeric."
        elif expected is int:
            if isinstance(value, bool) or not isinstance(value, int):
                return f"Field '{key}' must be an integer."
        elif not isinstance(value, expected):
            return f"Field '{key}' must be a string."
    for key, limit in (("device_id", 80), ("event_id", 160), ("boot_id", 80)):
        if not data[key].strip() or len(data[key]) > limit:
            return f"Field '{key}' must contain between 1 and {limit} characters."
    if any(not 0 <= data[key] <= 0xFFFFFFFF for key in ("seq", "t_ms")):
        return "Fields 'seq' and 't_ms' must be unsigned 32-bit integers."
    if data["status"] not in ("normal", "uncertain"):
        return "Field 'status' must be 'normal' or 'uncertain'."
    device_ts = data.get("device_ts")
    if device_ts is not None:
        if not isinstance(device_ts, str) or len(device_ts) > 64:
            return "Field 'device_ts' must be an ISO-8601 timestamp or null."
        if device_ts.strip():
            try:
                parsed = datetime.fromisoformat(device_ts.replace("Z", "+00:00"))
                if parsed.utcoffset() is None:
                    raise ValueError
                parsed.astimezone(timezone.utc)
            except (ValueError, OverflowError):
                return "Field 'device_ts' must be an ISO-8601 timestamp with a time zone."
    weight = data["delta_weight_g"]
    if abs(weight) > 100000 or not isfinite(weight):
        return "delta_weight_g is outside the accepted safety range."
    if abs(data["delta_count"]) > 10000:
        return "delta_count is outside the accepted safety range."
    return None

@api.get("/")
def dashboard():
    ensure_default_product()
    return render_template("dashboard.html")

@api.get("/health")
def health():
    return jsonify({"ok": True, "service": "smart-shelf-cen1-api"}), 200

@api.get("/api/v1/stock")
def stock():
    product = ensure_default_product()
    return jsonify({
        "product_id": product.product_id,
        "product_name": product.name,
        "unit_weight_g": product.unit_weight_g,
        "current_stock": product.current_stock,
    }), 200

@api.get("/api/v1/events")
def list_events():
    limit = request.args.get("limit", default=50, type=int)
    limit = max(1, min(limit or 50, 200))
    rows = StockEvent.query.order_by(StockEvent.id.desc()).limit(limit).all()
    return jsonify([{
        "event_id": e.event_id, "device_id": e.device_id, "boot_id": e.boot_id,
        "seq": e.seq, "device_ts": e.device_ts, "t_ms": e.t_ms,
        "received_at": e.received_at.replace(tzinfo=timezone.utc).isoformat(),
        "delta_weight_g": e.delta_weight_g,
        "delta_count": e.delta_count, "status": e.status,
        "applied_to_stock": e.applied_to_stock,
    } for e in rows]), 200

@api.post("/api/v1/events")
def receive_event():
    data = request.get_json(silent=True)
    error = validate_payload(data)
    if error:
        return jsonify({"ok": False, "error": error}), 400

    # Idempotency: replayed event_id returns 2xx but is never applied twice.
    existing = StockEvent.query.filter_by(event_id=data["event_id"]).first()
    if existing:
        return jsonify({"ok": True, "duplicate": True, "event_id": existing.event_id,
                        "applied_to_stock": existing.applied_to_stock}), 200

    # A second uniqueness guard protects device_id + boot_id + seq collisions.
    seq_existing = StockEvent.query.filter_by(
        device_id=data["device_id"], boot_id=data["boot_id"], seq=data["seq"]
    ).first()
    if seq_existing:
        return jsonify({"ok": False, "error": "Sequence collision with a different event_id."}), 409

    received_at = datetime.now(timezone.utc)
    device_values = {"device_id": data["device_id"], "last_seen_at": received_at}
    if db.engine.dialect.name == "sqlite":
        statement = sqlite_insert(Device).values(**device_values)
        statement = statement.on_conflict_do_update(
            index_elements=[Device.device_id], set_={"last_seen_at": received_at}
        )
    else:
        statement = mysql_insert(Device).values(**device_values)
        statement = statement.on_duplicate_key_update(last_seen_at=received_at)

    raw_timestamp = data.get("device_ts")
    device_ts = None
    if raw_timestamp and raw_timestamp.strip():
        device_ts = datetime.fromisoformat(raw_timestamp.replace("Z", "+00:00"))
        device_ts = device_ts.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")

    applied = data["status"] == "normal"
    event = StockEvent(
        device_id=data["device_id"], event_id=data["event_id"], boot_id=data["boot_id"],
        seq=data["seq"], device_ts=device_ts, t_ms=data["t_ms"],
        received_at=received_at,
        delta_weight_g=float(data["delta_weight_g"]), delta_count=data["delta_count"],
        status=data["status"], applied_to_stock=applied,
    )
    try:
        db.session.execute(statement)
        db.session.add(event)
        db.session.flush()
        if applied:
            db.session.execute(
                update(Product).where(Product.product_id == 1)
                .values(current_stock=Product.current_stock + data["delta_count"])
            )
        current_stock = db.session.get(Product, 1).current_stock
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        # Concurrent replay may race the first request; acknowledge only if event now exists.
        existing = StockEvent.query.filter_by(event_id=data["event_id"]).first()
        if existing:
            return jsonify({"ok": True, "duplicate": True, "event_id": existing.event_id,
                            "applied_to_stock": existing.applied_to_stock}), 200
        return jsonify({"ok": False, "error": "Conflicting event identity."}), 409

    return jsonify({"ok": True, "duplicate": False, "event_id": event.event_id,
                    "applied_to_stock": applied,
                    "current_stock": current_stock}), 201
