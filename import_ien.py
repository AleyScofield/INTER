"""Add the IEN analysis schema to a CEN-1 SQLite database."""
import argparse
import sqlite3
from pathlib import Path

from sqlalchemy import URL

from app import create_app

TABLES = (
    "scenarios", "lead_time_distribution", "policies", "assumptions",
    "abc_analysis", "demand_daily", "inventory_parameters", "eoq_rop_results",
    "simulation_results", "table_descriptions", "data_dictionary",
)
VIEWS = (
    "v_item_scenario_overview", "v_policy_summary", "v_best_policy_per_item",
    "v_abc_summary", "v_selected_items", "v_demand_daily_stats",
    "v_raf_stogu", "v_raf_olaylari",
)
INDEXES = ("idx_abc_class", "idx_abc_selected")


def quote(identifier):
    return '"' + identifier.replace('"', '""') + '"'


def import_analysis(source_path, target_path):
    if source_path == target_path or not source_path.is_file():
        raise ValueError("Provide an existing demo source and a different target database.")
    with sqlite3.connect(source_path.as_uri() + "?mode=ro", uri=True) as source:
        # The source is the versioned project demo. Copy only its IEN objects.
        definitions = dict(source.execute(
            "SELECT name, sql FROM sqlite_schema WHERE sql IS NOT NULL"
        ))
        missing = set(TABLES + VIEWS + INDEXES) - definitions.keys()
        if missing:
            raise ValueError("Source is missing: " + ", ".join(sorted(missing)))

    create_app({
        "SQLALCHEMY_DATABASE_URI": URL.create("sqlite", database=str(target_path))
    })
    with sqlite3.connect(target_path, uri=True) as target:
        target.execute("PRAGMA foreign_keys=ON")
        target.execute("ATTACH DATABASE ? AS ien", (source_path.as_uri() + "?mode=ro",))
        target.execute("BEGIN IMMEDIATE")
        existing = {name for (name,) in target.execute("SELECT name FROM main.sqlite_schema")}
        conflicts = existing.intersection(TABLES + VIEWS + INDEXES)
        if conflicts:
            raise ValueError("Target already contains IEN objects: " + ", ".join(sorted(conflicts)))
        for name in TABLES:
            target.execute(definitions[name])
            table = quote(name)
            target.execute(f"INSERT INTO main.{table} SELECT * FROM ien.{table}")
        target.execute("""
            UPDATE table_descriptions
            SET description_tr = CASE object_name
                WHEN 'v_raf_stogu' THEN 'CEN-1 güncel raf stoğu. on_hand_units eldeki adettir.'
                WHEN 'v_raf_olaylari' THEN 'CEN-1 olayları. applied_to_stock = 1 stoğa işlenmiştir.'
            END
            WHERE object_name IN ('v_raf_stogu', 'v_raf_olaylari')
        """)
        for name in INDEXES + VIEWS:
            # sqlite_schema keeps SQLite's generated view-column comment.
            target.execute(definitions[name].split("/*", 1)[0])
        violations = target.execute("PRAGMA main.foreign_key_check").fetchall()
        if violations:
            raise ValueError(f"Target foreign key check failed: {violations!r}")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=root / "docs/smart_shelf_ortak_demo.db")
    parser.add_argument("--target", type=Path, default=root / "instance/smart_shelf.db")
    args = parser.parse_args()
    try:
        import_analysis(args.source.resolve(), args.target.resolve())
    except (ValueError, sqlite3.Error) as error:
        parser.exit(1, f"Import failed: {error}\n")
    print(f"IEN analysis added to {args.target.resolve()}")
