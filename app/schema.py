from . import db
from .models import StockEvent


def upgrade_sqlite():
    """Upgrade the starter SQLite schema while preserving existing rows and IDs."""
    if db.engine.dialect.name != "sqlite":
        return

    with db.engine.connect() as connection:
        connection.exec_driver_sql("BEGIN IMMEDIATE")
        columns = connection.exec_driver_sql("PRAGMA table_info(stock_events)").mappings().all()
        timestamp = next((column for column in columns if column["name"] == "device_ts"), None)
        if timestamp and timestamp["notnull"]:
            connection.exec_driver_sql(
                "ALTER TABLE stock_events RENAME TO stock_events_legacy"
            )
            connection.exec_driver_sql("DROP INDEX IF EXISTS ix_stock_events_event_id")
            StockEvent.__table__.create(connection)
            names = ", ".join(column.name for column in StockEvent.__table__.columns)
            connection.exec_driver_sql(
                f"INSERT INTO stock_events ({names}) SELECT {names} FROM stock_events_legacy"
            )
            connection.exec_driver_sql("DROP TABLE stock_events_legacy")
        connection.commit()
