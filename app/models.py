from datetime import datetime, timezone
from . import db

class Device(db.Model):
    __tablename__ = "devices"
    device_id = db.Column(db.String(80), primary_key=True)
    last_seen_at = db.Column(db.DateTime(timezone=True), nullable=True)

class Product(db.Model):
    __tablename__ = "products"
    product_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    unit_weight_g = db.Column(db.Float, nullable=False, default=50.0)
    current_stock = db.Column(db.Integer, nullable=False, default=0)

class StockEvent(db.Model):
    __tablename__ = "stock_events"
    id = db.Column(db.Integer, primary_key=True)
    device_id = db.Column(db.String(80), db.ForeignKey("devices.device_id"), nullable=False)
    event_id = db.Column(db.String(160), unique=True, nullable=False, index=True)
    boot_id = db.Column(db.String(80), nullable=False)
    seq = db.Column(db.BigInteger, nullable=False)
    device_ts = db.Column(db.String(64), nullable=True)
    t_ms = db.Column(db.BigInteger, nullable=False)
    delta_weight_g = db.Column(db.Float, nullable=False)
    delta_count = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(20), nullable=False)
    applied_to_stock = db.Column(db.Boolean, nullable=False, default=False)
    received_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    __table_args__ = (
        db.UniqueConstraint("device_id", "boot_id", "seq", name="uq_device_boot_seq"),
    )

def ensure_default_product():
    product = db.session.get(Product, 1)
    if product is None:
        product = Product(product_id=1, name="50 g çelik somun (geçici SKU)", unit_weight_g=50.0, current_stock=0)
        db.session.add(product)
        db.session.commit()
    return product
