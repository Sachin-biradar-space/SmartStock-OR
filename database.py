"""SQLite database management layer for SmartStock OR."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple

import pandas as pd

DB_PATH = Path(__file__).resolve().parent / "smartstock.db"

DEFAULT_SETTINGS: Dict[str, float] = {
    "available_budget": 150000.0,  # ₹1,50,000.00
    "storage_capacity": 250.0,     # 250 storage units
    "low_stock_threshold": 20.0,   # Low-stock alert threshold
}


@contextmanager
def get_connection(db_path: Path = DB_PATH) -> Iterator[sqlite3.Connection]:
    """Context manager for SQLite database connection with row access by column name."""
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path = DB_PATH) -> None:
    """Initialize database tables and default configuration settings.

    NOTE: Does NOT automatically seed dummy products. Starts with an empty
    product catalog to support user-entered records and explicit dataset imports.
    """
    with get_connection(db_path) as conn:
        # Check if legacy products table exists without product_id column
        table_info = conn.execute("PRAGMA table_info(products)").fetchall()
        col_names = [row["name"] for row in table_info]
        if table_info and "product_id" not in col_names:
            # Upgrade / Migrate legacy schema cleanly
            conn.execute("DROP TABLE IF EXISTS optimization_results")
            conn.execute("DROP TABLE IF EXISTS optimization_runs")
            conn.execute("DROP TABLE IF EXISTS products")

        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id TEXT NOT NULL UNIQUE,
                product_name TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'General',
                purchase_cost REAL NOT NULL CHECK(purchase_cost >= 0),
                selling_price REAL NOT NULL CHECK(selling_price >= 0),
                storage_requirement REAL NOT NULL CHECK(storage_requirement >= 0),
                maximum_demand INTEGER NOT NULL CHECK(maximum_demand >= 0),
                current_stock INTEGER NOT NULL DEFAULT 0 CHECK(current_stock >= 0),
                supplier_name TEXT DEFAULT '',
                description TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS inventory_movements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                product_id TEXT NOT NULL,
                product_name TEXT NOT NULL,
                movement_type TEXT NOT NULL,
                quantity_changed INTEGER NOT NULL,
                previous_stock INTEGER NOT NULL,
                new_stock INTEGER NOT NULL,
                notes TEXT DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS import_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                source_filename TEXT NOT NULL,
                file_type TEXT NOT NULL,
                total_rows INTEGER NOT NULL,
                imported_rows INTEGER NOT NULL,
                skipped_rows INTEGER NOT NULL,
                status TEXT NOT NULL,
                notes TEXT DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS optimization_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                run_name TEXT NOT NULL,
                budget REAL NOT NULL,
                storage_capacity REAL NOT NULL,
                selected_categories TEXT NOT NULL,
                total_products_considered INTEGER NOT NULL,
                status TEXT NOT NULL,
                total_profit REAL NOT NULL,
                total_cost REAL NOT NULL,
                expected_revenue REAL NOT NULL,
                remaining_budget REAL NOT NULL,
                total_storage_used REAL NOT NULL,
                remaining_storage REAL NOT NULL,
                budget_utilization_pct REAL NOT NULL,
                storage_utilization_pct REAL NOT NULL,
                is_applied INTEGER NOT NULL DEFAULT 0,
                applied_at TEXT
            );

            CREATE TABLE IF NOT EXISTS optimization_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id INTEGER NOT NULL,
                product_id TEXT NOT NULL,
                product_name TEXT NOT NULL,
                category TEXT NOT NULL,
                purchase_cost REAL NOT NULL,
                selling_price REAL NOT NULL,
                unit_profit REAL NOT NULL,
                storage_requirement REAL NOT NULL,
                current_stock INTEGER NOT NULL,
                remaining_demand INTEGER NOT NULL,
                recommended_purchase_qty INTEGER NOT NULL,
                total_investment REAL NOT NULL,
                expected_revenue REAL NOT NULL,
                expected_profit REAL NOT NULL,
                storage_used REAL NOT NULL,
                FOREIGN KEY (run_id) REFERENCES optimization_runs(id) ON DELETE CASCADE
            );
            """
        )

        for key, val in DEFAULT_SETTINGS.items():
            conn.execute(
                "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)",
                (key, val),
            )


# ---------------------------------------------------------------------------
# Settings Operations
# ---------------------------------------------------------------------------
def get_setting(key: str, default: float = 0.0, db_path: Path = DB_PATH) -> float:
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return float(row["value"]) if row is not None else default


def set_setting(key: str, value: float, db_path: Path = DB_PATH) -> None:
    with get_connection(db_path) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
            (key, float(value)),
        )


# ---------------------------------------------------------------------------
# Product Operations (CRUD)
# ---------------------------------------------------------------------------
def validate_product_fields(
    product_id: str,
    product_name: str,
    purchase_cost: float,
    selling_price: float,
    storage_requirement: float,
    maximum_demand: int,
    current_stock: int = 0,
) -> Optional[str]:
    """Validate all numeric constraints and mandatory strings."""
    if not product_id or not str(product_id).strip():
        return "Product ID cannot be empty."
    if not product_name or not str(product_name).strip():
        return "Product Name cannot be empty."
    if purchase_cost < 0:
        return "Purchase cost must be non-negative (>= 0)."
    if selling_price < 0:
        return "Selling price must be non-negative (>= 0)."
    if storage_requirement < 0:
        return "Storage requirement must be non-negative (>= 0)."
    if maximum_demand < 0:
        return "Maximum demand cannot be negative."
    if current_stock < 0:
        return "Current stock cannot be negative."
    return None


def get_all_products(
    category: Optional[str] = None,
    search: Optional[str] = None,
    sort_by: Optional[str] = None,
    ascending: bool = True,
    db_path: Path = DB_PATH,
) -> pd.DataFrame:
    """Retrieve product records with derived columns: unit_profit, profit_margin_pct, remaining_demand."""
    query = """
        SELECT
            id,
            product_id,
            product_name,
            category,
            purchase_cost,
            selling_price,
            ROUND(selling_price - purchase_cost, 2) AS unit_profit,
            CASE
                WHEN selling_price > 0 THEN ROUND(((selling_price - purchase_cost) / selling_price) * 100.0, 2)
                ELSE 0.0
            END AS profit_margin_pct,
            storage_requirement,
            maximum_demand,
            current_stock,
            CASE
                WHEN (maximum_demand - current_stock) > 0 THEN (maximum_demand - current_stock)
                ELSE 0
            END AS remaining_demand,
            supplier_name,
            description,
            created_at,
            updated_at
        FROM products
        WHERE 1=1
    """
    params: List[Any] = []

    if category and category != "All Categories":
        query += " AND category = ?"
        params.append(category)

    if search and search.strip():
        term = f"%{search.strip()}%"
        query += " AND (product_id LIKE ? OR product_name LIKE ? OR supplier_name LIKE ? OR description LIKE ?)"
        params.extend([term, term, term, term])

    allowed_sort = {
        "product_id": "product_id",
        "product_name": "product_name",
        "category": "category",
        "purchase_cost": "purchase_cost",
        "selling_price": "selling_price",
        "unit_profit": "unit_profit",
        "profit_margin_pct": "profit_margin_pct",
        "storage_requirement": "storage_requirement",
        "maximum_demand": "maximum_demand",
        "current_stock": "current_stock",
        "remaining_demand": "remaining_demand",
    }
    col = allowed_sort.get(sort_by, "id")
    order = "ASC" if ascending else "DESC"
    query += f" ORDER BY {col} {order}"

    with get_connection(db_path) as conn:
        df = pd.read_sql_query(query, conn, params=params)
    return df


def get_product_by_id(product_id: str, db_path: Path = DB_PATH) -> Optional[Dict[str, Any]]:
    """Fetch single product record by product_id."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT
                id, product_id, product_name, category, purchase_cost, selling_price,
                ROUND(selling_price - purchase_cost, 2) AS unit_profit,
                CASE WHEN selling_price > 0 THEN ROUND(((selling_price - purchase_cost) / selling_price) * 100.0, 2) ELSE 0.0 END AS profit_margin_pct,
                storage_requirement, maximum_demand, current_stock,
                CASE WHEN (maximum_demand - current_stock) > 0 THEN (maximum_demand - current_stock) ELSE 0 END AS remaining_demand,
                supplier_name, description, created_at, updated_at
            FROM products
            WHERE product_id = ?
            """,
            (str(product_id).strip(),),
        ).fetchone()
        return dict(row) if row is not None else None


def get_categories(db_path: Path = DB_PATH) -> List[str]:
    """Return distinct categories present in the database."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT DISTINCT category FROM products WHERE category IS NOT NULL AND category != '' ORDER BY category ASC"
        ).fetchall()
        return [row["category"] for row in rows]


def add_product(
    product_id: str,
    product_name: str,
    category: str,
    purchase_cost: float,
    selling_price: float,
    storage_requirement: float,
    maximum_demand: int,
    current_stock: int = 0,
    supplier_name: str = "",
    description: str = "",
    db_path: Path = DB_PATH,
) -> Tuple[bool, str]:
    """Insert a new product and log initial inventory movement."""
    pid = str(product_id).strip()
    pname = str(product_name).strip()
    pcat = str(category).strip() or "General"
    err = validate_product_fields(
        pid, pname, purchase_cost, selling_price, storage_requirement, maximum_demand, current_stock
    )
    if err:
        return False, err

    now = datetime.now().isoformat(timespec="seconds")
    try:
        with get_connection(db_path) as conn:
            conn.execute(
                """
                INSERT INTO products (
                    product_id, product_name, category, purchase_cost, selling_price,
                    storage_requirement, maximum_demand, current_stock,
                    supplier_name, description, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    pid,
                    pname,
                    pcat,
                    round(float(purchase_cost), 2),
                    round(float(selling_price), 2),
                    round(float(storage_requirement), 4),
                    int(maximum_demand),
                    int(current_stock),
                    str(supplier_name).strip(),
                    str(description).strip(),
                    now,
                    now,
                ),
            )
            # Log movement
            if int(current_stock) > 0:
                conn.execute(
                    """
                    INSERT INTO inventory_movements (
                        timestamp, product_id, product_name, movement_type,
                        quantity_changed, previous_stock, new_stock, notes
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        now,
                        pid,
                        pname,
                        "Initial Stock",
                        int(current_stock),
                        0,
                        int(current_stock),
                        "Initial stock registration upon product creation",
                    ),
                )
        return True, f"Product '{pname}' ({pid}) added successfully."
    except sqlite3.IntegrityError:
        return False, f"A product with Product ID '{pid}' already exists in the database."
    except sqlite3.Error as exc:
        return False, f"Database error while adding product: {exc}"


def update_product(
    product_id: str,
    product_name: str,
    category: str,
    purchase_cost: float,
    selling_price: float,
    storage_requirement: float,
    maximum_demand: int,
    supplier_name: str = "",
    description: str = "",
    db_path: Path = DB_PATH,
) -> Tuple[bool, str]:
    """Update editable product specifications (excluding stock which is handled via inventory)."""
    pid = str(product_id).strip()
    pname = str(product_name).strip()
    pcat = str(category).strip() or "General"
    err = validate_product_fields(
        pid, pname, purchase_cost, selling_price, storage_requirement, maximum_demand, 0
    )
    if err:
        return False, err

    now = datetime.now().isoformat(timespec="seconds")
    try:
        with get_connection(db_path) as conn:
            cur = conn.execute(
                """
                UPDATE products
                SET product_name = ?,
                    category = ?,
                    purchase_cost = ?,
                    selling_price = ?,
                    storage_requirement = ?,
                    maximum_demand = ?,
                    supplier_name = ?,
                    description = ?,
                    updated_at = ?
                WHERE product_id = ?
                """,
                (
                    pname,
                    pcat,
                    round(float(purchase_cost), 2),
                    round(float(selling_price), 2),
                    round(float(storage_requirement), 4),
                    int(maximum_demand),
                    str(supplier_name).strip(),
                    str(description).strip(),
                    now,
                    pid,
                ),
            )
            if cur.rowcount == 0:
                return False, f"Product '{pid}' not found."
        return True, f"Product '{pname}' ({pid}) updated successfully."
    except sqlite3.Error as exc:
        return False, f"Database error while updating product: {exc}"


def delete_product(product_id: str, db_path: Path = DB_PATH) -> Tuple[bool, str]:
    """Delete a product by product_id with inventory log."""
    pid = str(product_id).strip()
    now = datetime.now().isoformat(timespec="seconds")
    try:
        with get_connection(db_path) as conn:
            row = conn.execute(
                "SELECT product_name, current_stock FROM products WHERE product_id = ?",
                (pid,),
            ).fetchone()
            if row is None:
                return False, f"Product '{pid}' not found."

            pname = row["product_name"]
            c_stock = row["current_stock"]

            conn.execute("DELETE FROM products WHERE product_id = ?", (pid,))
            conn.execute(
                """
                INSERT INTO inventory_movements (
                    timestamp, product_id, product_name, movement_type,
                    quantity_changed, previous_stock, new_stock, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    now,
                    pid,
                    pname,
                    "Product Deletion",
                    -c_stock,
                    c_stock,
                    0,
                    f"Product {pid} deleted from catalog",
                ),
            )
        return True, f"Product '{pname}' ({pid}) was permanently deleted."
    except sqlite3.Error as exc:
        return False, f"Database error while deleting product: {exc}"


def clear_all_products(db_path: Path = DB_PATH) -> Tuple[bool, str]:
    """Completely wipe products, inventory movements, and optimization runs upon confirmation."""
    now = datetime.now().isoformat(timespec="seconds")
    try:
        with get_connection(db_path) as conn:
            conn.execute("DELETE FROM optimization_results")
            conn.execute("DELETE FROM optimization_runs")
            conn.execute("DELETE FROM inventory_movements")
            conn.execute("DELETE FROM products")
            conn.execute(
                """
                INSERT INTO import_history (
                    timestamp, source_filename, file_type, total_rows,
                    imported_rows, skipped_rows, status, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (now, "DATABASE_RESET", "SYSTEM", 0, 0, 0, "CLEARED", "Database cleared by user"),
            )
        return True, "All products, inventory history, and optimization runs were cleared."
    except sqlite3.Error as exc:
        return False, f"Database error during catalog clear: {exc}"


# ---------------------------------------------------------------------------
# Inventory Operations
# ---------------------------------------------------------------------------
def adjust_stock(
    product_id: str,
    quantity_changed: int,
    movement_type: str,
    notes: str = "",
    db_path: Path = DB_PATH,
) -> Tuple[bool, str]:
    """Adjust inventory up or down by quantity_changed."""
    pid = str(product_id).strip()
    now = datetime.now().isoformat(timespec="seconds")
    try:
        with get_connection(db_path) as conn:
            row = conn.execute(
                "SELECT product_name, current_stock FROM products WHERE product_id = ?",
                (pid,),
            ).fetchone()
            if row is None:
                return False, f"Product '{pid}' not found."

            prev_stock = int(row["current_stock"])
            new_stock = prev_stock + int(quantity_changed)
            if new_stock < 0:
                return False, f"Cannot deduct {-quantity_changed} units; current stock is only {prev_stock} units."

            conn.execute(
                "UPDATE products SET current_stock = ?, updated_at = ? WHERE product_id = ?",
                (new_stock, now, pid),
            )
            conn.execute(
                """
                INSERT INTO inventory_movements (
                    timestamp, product_id, product_name, movement_type,
                    quantity_changed, previous_stock, new_stock, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    now,
                    pid,
                    row["product_name"],
                    movement_type,
                    int(quantity_changed),
                    prev_stock,
                    new_stock,
                    notes.strip() or f"Stock adjusted via {movement_type}",
                ),
            )
        return True, f"Stock for {row['product_name']} updated to {new_stock} units."
    except sqlite3.Error as exc:
        return False, f"Database error during stock adjustment: {exc}"


def set_exact_stock(
    product_id: str,
    new_stock: int,
    notes: str = "",
    db_path: Path = DB_PATH,
) -> Tuple[bool, str]:
    """Set exact stock level for a product."""
    if new_stock < 0:
        return False, "Stock quantity cannot be negative."
    pid = str(product_id).strip()
    now = datetime.now().isoformat(timespec="seconds")
    try:
        with get_connection(db_path) as conn:
            row = conn.execute(
                "SELECT product_name, current_stock FROM products WHERE product_id = ?",
                (pid,),
            ).fetchone()
            if row is None:
                return False, f"Product '{pid}' not found."

            prev_stock = int(row["current_stock"])
            diff = int(new_stock) - prev_stock

            conn.execute(
                "UPDATE products SET current_stock = ?, updated_at = ? WHERE product_id = ?",
                (int(new_stock), now, pid),
            )
            conn.execute(
                """
                INSERT INTO inventory_movements (
                    timestamp, product_id, product_name, movement_type,
                    quantity_changed, previous_stock, new_stock, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    now,
                    pid,
                    row["product_name"],
                    "Stock Adjustment",
                    diff,
                    prev_stock,
                    int(new_stock),
                    notes.strip() or f"Stock set to {new_stock} (delta: {diff:+d})",
                ),
            )
        return True, f"Stock for {row['product_name']} set to {new_stock} units."
    except sqlite3.Error as exc:
        return False, f"Database error setting exact stock: {exc}"


def bulk_update_stock(
    updates: List[Tuple[str, int]],
    notes: str = "Bulk stock update via Inventory Management",
    db_path: Path = DB_PATH,
) -> Tuple[bool, str]:
    """Apply multiple stock updates within a single database transaction."""
    now = datetime.now().isoformat(timespec="seconds")
    count = 0
    try:
        with get_connection(db_path) as conn:
            for pid, target_stock in updates:
                if target_stock < 0:
                    continue
                row = conn.execute(
                    "SELECT product_name, current_stock FROM products WHERE product_id = ?",
                    (pid,),
                ).fetchone()
                if row:
                    prev = int(row["current_stock"])
                    if prev != target_stock:
                        diff = target_stock - prev
                        conn.execute(
                            "UPDATE products SET current_stock = ?, updated_at = ? WHERE product_id = ?",
                            (target_stock, now, pid),
                        )
                        conn.execute(
                            """
                            INSERT INTO inventory_movements (
                                timestamp, product_id, product_name, movement_type,
                                quantity_changed, previous_stock, new_stock, notes
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                now,
                                pid,
                                row["product_name"],
                                "Bulk Stock Editor",
                                diff,
                                prev,
                                target_stock,
                                notes,
                            ),
                        )
                        count += 1
        return True, f"Updated stock quantities for {count} product(s)."
    except sqlite3.Error as exc:
        return False, f"Database error during bulk update: {exc}"


def get_inventory_movements(limit: int = 100, db_path: Path = DB_PATH) -> pd.DataFrame:
    """Retrieve recent inventory movement records ordered newest first."""
    with get_connection(db_path) as conn:
        df = pd.read_sql_query(
            """
            SELECT
                id,
                timestamp,
                product_id,
                product_name,
                movement_type,
                quantity_changed,
                previous_stock,
                new_stock,
                notes
            FROM inventory_movements
            ORDER BY id DESC
            LIMIT ?
            """,
            conn,
            params=(int(limit),),
        )
    return df


# ---------------------------------------------------------------------------
# Dataset Import Operations
# ---------------------------------------------------------------------------
def bulk_import_products(
    records: List[Dict[str, Any]],
    source_filename: str,
    file_type: str = "Excel",
    update_existing: bool = False,
    db_path: Path = DB_PATH,
) -> Tuple[int, int, List[str]]:
    """Import validated product records into SQLite.

    Returns:
        (imported_count, skipped_count, error_messages)
    """
    now = datetime.now().isoformat(timespec="seconds")
    imported = 0
    skipped = 0
    errors: List[str] = []

    with get_connection(db_path) as conn:
        for idx, rec in enumerate(records, start=1):
            pid = str(rec.get("product_id", "")).strip()
            pname = str(rec.get("product_name", "")).strip()
            cat = str(rec.get("category", "General")).strip() or "General"

            try:
                pcost = round(float(rec.get("purchase_cost", 0.0)), 2)
                sprice = round(float(rec.get("selling_price", 0.0)), 2)
                sreq = round(float(rec.get("storage_requirement", 1.0)), 4)
                mdemand = int(rec.get("maximum_demand", 0))
                cstock = int(rec.get("current_stock", 0))
            except (ValueError, TypeError) as conv_err:
                skipped += 1
                errors.append(f"Row {idx} ({pid}): Invalid numeric format ({conv_err}).")
                continue

            supplier = str(rec.get("supplier_name", "")).strip()
            desc = str(rec.get("description", "")).strip()

            val_err = validate_product_fields(
                pid, pname, pcost, sprice, sreq, mdemand, cstock
            )
            if val_err:
                skipped += 1
                errors.append(f"Row {idx} ({pid}): {val_err}")
                continue

            existing = conn.execute(
                "SELECT id, current_stock FROM products WHERE product_id = ?", (pid,)
            ).fetchone()

            if existing:
                if update_existing:
                    conn.execute(
                        """
                        UPDATE products
                        SET product_name = ?, category = ?, purchase_cost = ?,
                            selling_price = ?, storage_requirement = ?, maximum_demand = ?,
                            current_stock = ?, supplier_name = ?, description = ?, updated_at = ?
                        WHERE product_id = ?
                        """,
                        (
                            pname,
                            cat,
                            pcost,
                            sprice,
                            sreq,
                            mdemand,
                            cstock,
                            supplier,
                            desc,
                            now,
                            pid,
                        ),
                    )
                    imported += 1
                else:
                    skipped += 1
                    errors.append(f"Product ID '{pid}' already exists; skipped to prevent duplicate.")
            else:
                conn.execute(
                    """
                    INSERT INTO products (
                        product_id, product_name, category, purchase_cost, selling_price,
                        storage_requirement, maximum_demand, current_stock,
                        supplier_name, description, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        pid,
                        pname,
                        cat,
                        pcost,
                        sprice,
                        sreq,
                        mdemand,
                        cstock,
                        supplier,
                        desc,
                        now,
                        now,
                    ),
                )
                if cstock > 0:
                    conn.execute(
                        """
                        INSERT INTO inventory_movements (
                            timestamp, product_id, product_name, movement_type,
                            quantity_changed, previous_stock, new_stock, notes
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            now,
                            pid,
                            pname,
                            "Dataset Import",
                            cstock,
                            0,
                            cstock,
                            f"Imported from {source_filename}",
                        ),
                    )
                imported += 1

        status_text = "SUCCESS" if errors == [] else ("PARTIAL" if imported > 0 else "FAILED")
        conn.execute(
            """
            INSERT INTO import_history (
                timestamp, source_filename, file_type, total_rows,
                imported_rows, skipped_rows, status, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                now,
                source_filename,
                file_type,
                len(records),
                imported,
                skipped,
                status_text,
                f"Imported {imported} of {len(records)} records",
            ),
        )

    return imported, skipped, errors


def get_import_history(limit: int = 50, db_path: Path = DB_PATH) -> pd.DataFrame:
    """Retrieve dataset import audit log."""
    with get_connection(db_path) as conn:
        df = pd.read_sql_query(
            """
            SELECT
                id,
                timestamp,
                source_filename,
                file_type,
                total_rows,
                imported_rows,
                skipped_rows,
                status,
                notes
            FROM import_history
            ORDER BY id DESC
            LIMIT ?
            """,
            conn,
            params=(int(limit),),
        )
    return df


# ---------------------------------------------------------------------------
# Optimization Persistence Operations
# ---------------------------------------------------------------------------
def save_optimization_run(
    run_name: str,
    budget: float,
    storage_capacity: float,
    selected_categories: str,
    total_products_considered: int,
    status: str,
    total_profit: float,
    total_cost: float,
    expected_revenue: float,
    remaining_budget: float,
    total_storage_used: float,
    remaining_storage: float,
    budget_utilization_pct: float,
    storage_utilization_pct: float,
    results_df: pd.DataFrame,
    db_path: Path = DB_PATH,
) -> int:
    """Persist an optimization run header and its individual product recommendations."""
    now = datetime.now().isoformat(timespec="seconds")
    with get_connection(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO optimization_runs (
                created_at, run_name, budget, storage_capacity, selected_categories,
                total_products_considered, status, total_profit, total_cost,
                expected_revenue, remaining_budget, total_storage_used,
                remaining_storage, budget_utilization_pct, storage_utilization_pct,
                is_applied, applied_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, NULL)
            """,
            (
                now,
                run_name,
                float(budget),
                float(storage_capacity),
                selected_categories,
                int(total_products_considered),
                status,
                float(total_profit),
                float(total_cost),
                float(expected_revenue),
                float(remaining_budget),
                float(total_storage_used),
                float(remaining_storage),
                float(budget_utilization_pct),
                float(storage_utilization_pct),
            ),
        )
        run_id = int(cur.lastrowid)

        for _, row in results_df.iterrows():
            conn.execute(
                """
                INSERT INTO optimization_results (
                    run_id, product_id, product_name, category, purchase_cost,
                    selling_price, unit_profit, storage_requirement, current_stock,
                    remaining_demand, recommended_purchase_qty, total_investment,
                    expected_revenue, expected_profit, storage_used
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    str(row["product_id"]),
                    str(row["product_name"]),
                    str(row.get("category", "General")),
                    float(row["purchase_cost"]),
                    float(row["selling_price"]),
                    float(row["unit_profit"]),
                    float(row["storage_requirement"]),
                    int(row["current_stock"]),
                    int(row["remaining_demand"]),
                    int(row["recommended_purchase_qty"]),
                    float(row["total_investment"]),
                    float(row["expected_revenue"]),
                    float(row["expected_profit"]),
                    float(row["storage_used"]),
                ),
            )
        return run_id


def get_optimization_runs(limit: int = 50, db_path: Path = DB_PATH) -> pd.DataFrame:
    """Retrieve past optimization runs metadata."""
    with get_connection(db_path) as conn:
        df = pd.read_sql_query(
            """
            SELECT
                id,
                created_at,
                run_name,
                budget,
                storage_capacity,
                selected_categories,
                total_products_considered,
                status,
                total_profit,
                total_cost,
                expected_revenue,
                remaining_budget,
                total_storage_used,
                remaining_storage,
                budget_utilization_pct,
                storage_utilization_pct,
                is_applied,
                applied_at
            FROM optimization_runs
            ORDER BY id DESC
            LIMIT ?
            """,
            conn,
            params=(int(limit),),
        )
    return df


def get_optimization_run_details(run_id: int, db_path: Path = DB_PATH) -> Optional[Dict[str, Any]]:
    """Retrieve full details of a specific optimization run including product breakdown."""
    with get_connection(db_path) as conn:
        run_row = conn.execute(
            "SELECT * FROM optimization_runs WHERE id = ?", (int(run_id),)
        ).fetchone()
        if run_row is None:
            return None

        run_dict = dict(run_row)
        res_df = pd.read_sql_query(
            """
            SELECT
                product_id,
                product_name,
                category,
                purchase_cost,
                selling_price,
                unit_profit,
                storage_requirement,
                current_stock,
                remaining_demand,
                recommended_purchase_qty,
                total_investment,
                expected_revenue,
                expected_profit,
                storage_used
            FROM optimization_results
            WHERE run_id = ?
            ORDER BY expected_profit DESC, product_name ASC
            """,
            conn,
            params=(int(run_id),),
        )
        run_dict["results_df"] = res_df
        return run_dict


def delete_optimization_run(run_id: int, db_path: Path = DB_PATH) -> Tuple[bool, str]:
    """Delete an optimization run and cascade delete its results."""
    try:
        with get_connection(db_path) as conn:
            conn.execute("DELETE FROM optimization_results WHERE run_id = ?", (int(run_id),))
            conn.execute("DELETE FROM optimization_runs WHERE id = ?", (int(run_id),))
        return True, f"Optimization run #{run_id} was deleted."
    except sqlite3.Error as exc:
        return False, f"Database error deleting run: {exc}"


def apply_optimization_plan(run_id: int, db_path: Path = DB_PATH) -> Tuple[bool, str]:
    """Apply recommended purchase quantities to current inventory.

    Enforces that a plan cannot be applied twice to prevent accidental double-ordering.
    """
    now = datetime.now().isoformat(timespec="seconds")
    try:
        with get_connection(db_path) as conn:
            run_row = conn.execute(
                "SELECT is_applied, applied_at, run_name FROM optimization_runs WHERE id = ?",
                (int(run_id),),
            ).fetchone()

            if run_row is None:
                return False, f"Optimization run #{run_id} not found."

            if run_row["is_applied"]:
                return False, f"Optimization run #{run_id} was already applied on {run_row['applied_at']}. Cannot apply twice."

            rows = conn.execute(
                """
                SELECT product_id, product_name, recommended_purchase_qty
                FROM optimization_results
                WHERE run_id = ? AND recommended_purchase_qty > 0
                """,
                (int(run_id),),
            ).fetchall()

            if not rows:
                return False, "This optimization plan has 0 recommended purchases to apply."

            applied_count = 0
            total_units = 0
            for item in rows:
                pid = item["product_id"]
                pname = item["product_name"]
                qty = int(item["recommended_purchase_qty"])

                cur_row = conn.execute(
                    "SELECT current_stock FROM products WHERE product_id = ?", (pid,)
                ).fetchone()

                if cur_row:
                    prev_stock = int(cur_row["current_stock"])
                    new_stock = prev_stock + qty
                    conn.execute(
                        "UPDATE products SET current_stock = ?, updated_at = ? WHERE product_id = ?",
                        (new_stock, now, pid),
                    )
                    conn.execute(
                        """
                        INSERT INTO inventory_movements (
                            timestamp, product_id, product_name, movement_type,
                            quantity_changed, previous_stock, new_stock, notes
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            now,
                            pid,
                            pname,
                            "Optimization Plan Applied",
                            qty,
                            prev_stock,
                            new_stock,
                            f"Applied from Run #{run_id}: {run_row['run_name']}",
                        ),
                    )
                    applied_count += 1
                    total_units += qty

            conn.execute(
                "UPDATE optimization_runs SET is_applied = 1, applied_at = ? WHERE id = ?",
                (now, int(run_id)),
            )

        return True, f"Successfully applied purchasing plan: +{total_units} units added across {applied_count} products."
    except sqlite3.Error as exc:
        return False, f"Database error applying purchasing plan: {exc}"


# ---------------------------------------------------------------------------
# Database Explorer Helpers
# ---------------------------------------------------------------------------
def get_table_statistics(db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    """Get metadata for all tables in the SQLite database."""
    tables = [
        ("products", "Product master records, costs, pricing, demand limits"),
        ("inventory_movements", "Audit trail of all inventory additions, deductions, imports, and plan applications"),
        ("optimization_runs", "Saved linear programming optimization sessions, budget & capacity utilization"),
        ("optimization_results", "Product-wise recommended purchasing quantities and profit projections"),
        ("import_history", "Log of external Excel/CSV file upload and batch imports"),
        ("settings", "Global configuration keys (purchasing budget, storage capacity, alert thresholds)"),
    ]
    stats = []
    with get_connection(db_path) as conn:
        for tname, desc in tables:
            count = conn.execute(f"SELECT COUNT(*) FROM {tname}").fetchone()[0]
            col_info = conn.execute(f"PRAGMA table_info({tname})").fetchall()
            stats.append(
                {
                    "Table Name": tname,
                    "Record Count": count,
                    "Column Count": len(col_info),
                    "Description": desc,
                    "Columns": ", ".join(c["name"] for c in col_info),
                }
            )
    return stats


def query_table(
    table_name: str,
    search: Optional[str] = None,
    limit: int = 200,
    db_path: Path = DB_PATH,
) -> pd.DataFrame:
    """Safely query any application table for Database Explorer inspection."""
    allowed = {
        "products",
        "inventory_movements",
        "optimization_runs",
        "optimization_results",
        "import_history",
        "settings",
    }
    if table_name not in allowed:
        return pd.DataFrame()

    with get_connection(db_path) as conn:
        if search and search.strip():
            cols = [r["name"] for r in conn.execute(f"PRAGMA table_info({table_name})").fetchall()]
            text_cols = [c for c in cols if c in ("product_id", "product_name", "category", "supplier_name", "movement_type", "run_name", "status")]
            if text_cols:
                clause = " OR ".join(f"{c} LIKE ?" for c in text_cols)
                params = [f"%{search.strip()}%"] * len(text_cols)
                df = pd.read_sql_query(
                    f"SELECT * FROM {table_name} WHERE {clause} ORDER BY id DESC LIMIT ?",
                    conn,
                    params=(*params, int(limit)),
                )
                return df

        df = pd.read_sql_query(
            f"SELECT * FROM {table_name} ORDER BY id DESC LIMIT ?",
            conn,
            params=(int(limit),),
        )
    return df
