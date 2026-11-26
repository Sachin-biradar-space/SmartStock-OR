"""Dataset management, file parsing, validation, templates, and export utilities."""

from __future__ import annotations

import io
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
import pandas as pd

import database as db

MANDATORY_COLUMNS = [
    "product_id",
    "product_name",
    "category",
    "purchase_cost",
    "selling_price",
    "storage_requirement",
    "maximum_demand",
    "current_stock",
]

OPTIONAL_COLUMNS = ["supplier_name", "description"]
EXPECTED_COLUMNS = MANDATORY_COLUMNS + OPTIONAL_COLUMNS

NUMERIC_COLUMNS = {
    "purchase_cost": float,
    "selling_price": float,
    "storage_requirement": float,
    "maximum_demand": int,
    "current_stock": int,
}


def normalize_columns(columns: List[str]) -> Dict[str, str]:
    """Map flexible header variations to canonical column names."""
    mapping: Dict[str, str] = {}
    for col in columns:
        clean = str(col).strip().lower().replace(" ", "_").replace("-", "_")
        if clean in EXPECTED_COLUMNS:
            mapping[col] = clean
        elif clean in ("id", "sku", "productid", "item_code", "code"):
            mapping[col] = "product_id"
        elif clean in ("name", "product", "item_name", "title"):
            mapping[col] = "product_name"
        elif clean in ("cat", "category_name", "type"):
            mapping[col] = "category"
        elif clean in ("cost", "buying_price", "purchase_price", "unit_cost"):
            mapping[col] = "purchase_cost"
        elif clean in ("price", "sale_price", "mrp", "unit_price"):
            mapping[col] = "selling_price"
        elif clean in ("storage", "storage_req", "space_requirement", "space", "volume"):
            mapping[col] = "storage_requirement"
        elif clean in ("demand", "max_demand", "forecast_demand", "total_demand"):
            mapping[col] = "maximum_demand"
        elif clean in ("stock", "qty_on_hand", "available_stock", "inventory"):
            mapping[col] = "current_stock"
        elif clean in ("supplier", "vendor", "distributor"):
            mapping[col] = "supplier_name"
        elif clean in ("desc", "details", "notes"):
            mapping[col] = "description"
    return mapping


def parse_and_validate_dataset(
    file_bytes_or_path: bytes | str | Path | io.BytesIO,
    filename: str,
    existing_product_ids: Optional[Set[str]] = None,
) -> Dict[str, Any]:
    """Inspect and validate an uploaded CSV or Excel dataset.

    Returns a comprehensive audit dict with:
        - raw_df: original parsed dataframe
        - valid_df: records ready for import
        - invalid_df: records with errors (and reasons)
        - errors: high-level error strings
        - internal_duplicates: duplicate IDs found inside the file
        - existing_duplicates: IDs that already exist in SQLite
        - is_valid: whether at least one valid record exists
    """
    if existing_product_ids is None:
        existing_df = db.get_all_products()
        existing_product_ids = set(existing_df["product_id"].astype(str)) if not existing_df.empty else set()

    errors: List[str] = []
    df_raw = pd.DataFrame()

    # 1. Parse File
    try:
        lower_name = filename.lower()
        if lower_name.endswith(".xlsx") or lower_name.endswith(".xls"):
            # Check sheet names first
            excel_file = pd.ExcelFile(file_bytes_or_path)
            sheet_to_use = "Products" if "Products" in excel_file.sheet_names else excel_file.sheet_names[0]
            df_raw = excel_file.parse(sheet_to_use)
        elif lower_name.endswith(".csv"):
            if isinstance(file_bytes_or_path, bytes):
                df_raw = pd.read_csv(io.BytesIO(file_bytes_or_path))
            elif isinstance(file_bytes_or_path, io.BytesIO):
                df_raw = pd.read_csv(file_bytes_or_path)
            else:
                df_raw = pd.read_csv(file_bytes_or_path)
        else:
            return {
                "is_valid": False,
                "errors": ["Unsupported file format. Please upload a .xlsx or .csv file."],
                "raw_df": df_raw,
                "valid_df": pd.DataFrame(),
                "invalid_df": pd.DataFrame(),
                "internal_duplicates": [],
                "existing_duplicates": [],
            }
    except Exception as exc:
        return {
            "is_valid": False,
            "errors": [f"Failed to read file: {exc}"],
            "raw_df": df_raw,
            "valid_df": pd.DataFrame(),
            "invalid_df": pd.DataFrame(),
            "internal_duplicates": [],
            "existing_duplicates": [],
        }

    if df_raw.empty:
        return {
            "is_valid": False,
            "errors": ["The uploaded file is empty."],
            "raw_df": df_raw,
            "valid_df": pd.DataFrame(),
            "invalid_df": pd.DataFrame(),
            "internal_duplicates": [],
            "existing_duplicates": [],
        }

    # 2. Normalize and check headers
    col_mapping = normalize_columns(list(df_raw.columns))
    df_renamed = df_raw.rename(columns=col_mapping).copy()

    missing_cols = [c for c in MANDATORY_COLUMNS if c not in df_renamed.columns]
    if missing_cols:
        errors.append(f"Missing mandatory column(s): {', '.join(missing_cols)}")
        return {
            "is_valid": False,
            "errors": errors,
            "raw_df": df_raw,
            "valid_df": pd.DataFrame(),
            "invalid_df": pd.DataFrame(),
            "internal_duplicates": [],
            "existing_duplicates": [],
        }

    # Ensure optional columns exist with empty defaults if omitted
    for opt_col in OPTIONAL_COLUMNS:
        if opt_col not in df_renamed.columns:
            df_renamed[opt_col] = ""

    # 3. Row-by-Row Validation
    valid_rows: List[Dict[str, Any]] = []
    invalid_rows: List[Dict[str, Any]] = []
    seen_ids: Set[str] = set()
    internal_duplicates: List[str] = []
    existing_duplicates: List[str] = []

    for idx, row in df_renamed.iterrows():
        row_num = idx + 2  # 1-based header offset
        row_issues: List[str] = []

        raw_pid = str(row.get("product_id", "")).strip()
        raw_name = str(row.get("product_name", "")).strip()

        if not raw_pid or raw_pid.lower() == "nan":
            row_issues.append("Missing Product ID")
        if not raw_name or raw_name.lower() == "nan":
            row_issues.append("Missing Product Name")

        # Internal duplicate check
        if raw_pid in seen_ids:
            row_issues.append(f"Duplicate Product ID in file: '{raw_pid}'")
            internal_duplicates.append(raw_pid)
        else:
            seen_ids.add(raw_pid)

        # Existing database check
        if raw_pid in existing_product_ids:
            existing_duplicates.append(raw_pid)

        # Numeric conversions and constraints
        cost: float = 0.0
        price: float = 0.0
        storage: float = 0.0
        demand: int = 0
        stock: int = 0

        try:
            cost = float(row.get("purchase_cost", 0.0))
            if cost < 0:
                row_issues.append("Purchase cost must be >= 0")
        except (ValueError, TypeError):
            row_issues.append("Invalid purchase cost (must be a number)")

        try:
            price = float(row.get("selling_price", 0.0))
            if price < 0:
                row_issues.append("Selling price must be >= 0")
        except (ValueError, TypeError):
            row_issues.append("Invalid selling price (must be a number)")

        try:
            storage = float(row.get("storage_requirement", 1.0))
            if storage < 0:
                row_issues.append("Storage requirement must be >= 0")
        except (ValueError, TypeError):
            row_issues.append("Invalid storage requirement (must be a number)")

        try:
            demand = int(row.get("maximum_demand", 0))
            if demand < 0:
                row_issues.append("Maximum demand must be >= 0")
        except (ValueError, TypeError):
            row_issues.append("Invalid maximum demand (must be an integer)")

        try:
            stock = int(row.get("current_stock", 0))
            if stock < 0:
                row_issues.append("Current stock must be >= 0")
        except (ValueError, TypeError):
            row_issues.append("Invalid current stock (must be an integer)")

        category = str(row.get("category", "General")).strip()
        if not category or category.lower() == "nan":
            category = "General"

        supplier = str(row.get("supplier_name", "")).strip()
        if supplier.lower() == "nan":
            supplier = ""

        desc = str(row.get("description", "")).strip()
        if desc.lower() == "nan":
            desc = ""

        record_clean = {
            "row_number": row_num,
            "product_id": raw_pid,
            "product_name": raw_name,
            "category": category,
            "purchase_cost": round(cost, 2),
            "selling_price": round(price, 2),
            "storage_requirement": round(storage, 4),
            "maximum_demand": demand,
            "current_stock": stock,
            "supplier_name": supplier,
            "description": desc,
        }

        if row_issues:
            record_clean["validation_errors"] = "; ".join(row_issues)
            invalid_rows.append(record_clean)
        else:
            valid_rows.append(record_clean)

    valid_df = pd.DataFrame(valid_rows)
    invalid_df = pd.DataFrame(invalid_rows)

    return {
        "is_valid": len(valid_rows) > 0,
        "raw_df": df_renamed,
        "valid_df": valid_df,
        "invalid_df": invalid_df,
        "errors": errors,
        "internal_duplicates": list(set(internal_duplicates)),
        "existing_duplicates": list(set(existing_duplicates)),
        "total_rows": len(df_renamed),
        "valid_count": len(valid_rows),
        "invalid_count": len(invalid_rows),
    }


def generate_csv_template() -> bytes:
    """Generate sample CSV template matching the required column format."""
    sample_df = pd.DataFrame(
        [
            {
                "product_id": "SKU101",
                "product_name": "Sample Product A",
                "category": "Grocery",
                "purchase_cost": 50.0,
                "selling_price": 75.0,
                "storage_requirement": 1.0,
                "maximum_demand": 100,
                "current_stock": 20,
                "supplier_name": "Reliable Traders",
                "description": "Standard packaged sample item",
            },
            {
                "product_id": "SKU102",
                "product_name": "Sample Product B",
                "category": "Dairy",
                "purchase_cost": 40.0,
                "selling_price": 58.0,
                "storage_requirement": 0.5,
                "maximum_demand": 80,
                "current_stock": 15,
                "supplier_name": "Fresh Dairy Supply",
                "description": "Perishable dairy product",
            },
        ]
    )
    return sample_df.to_csv(index=False).encode("utf-8")


def generate_excel_template() -> bytes:
    """Generate official 3-sheet Excel template matching SmartStock_OR_Indian_Inventory_Dataset.xlsx."""
    wb = openpyxl.Workbook()
    wb.remove(wb.active)

    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="0F294A", end_color="0F294A", fill_type="solid")

    # Sheet 1: Products
    ws_prod = wb.create_sheet(title="Products")
    ws_prod.append(EXPECTED_COLUMNS)
    sample_rows = [
        ("SKU101", "Sample Product A", "Grocery", 50.0, 75.0, 1.0, 100, 20, "Reliable Traders", "Sample grocery item"),
        ("SKU102", "Sample Product B", "Dairy", 40.0, 58.0, 0.5, 80, 15, "Fresh Dairy Supply", "Sample dairy item"),
    ]
    for r in sample_rows:
        ws_prod.append(r)

    for col in range(1, len(EXPECTED_COLUMNS) + 1):
        cell = ws_prod.cell(row=1, column=col)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")

    # Sheet 2: Instructions
    ws_inst = wb.create_sheet(title="Instructions")
    instructions = [
        ("SMARTSTOCK OR – INVENTORY IMPORT TEMPLATE", ""),
        ("Currency", "All costs and prices must be in Indian Rupees (INR - ₹)."),
        ("Product ID", "Each product_id must be unique across your catalog."),
        ("Remaining Demand", "Remaining demand will be calculated automatically as maximum_demand - current_stock."),
        ("Storage Requirement", "Storage units consumed per unit of product."),
        ("Required Columns", "Keep the 10 column names in the Products sheet intact for automatic detection."),
    ]
    for row in instructions:
        ws_inst.append(row)
    ws_inst.cell(row=1, column=1).font = Font(name="Calibri", size=12, bold=True, color="0F294A")

    # Sheet 3: Data Dictionary
    ws_dict = wb.create_sheet(title="Data Dictionary")
    ws_dict.append(["Column Name", "Data Type", "Rule / Description"])
    rules = [
        ("product_id", "Text", "Unique identifier (e.g., SKU001)"),
        ("product_name", "Text", "Descriptive name of the product"),
        ("category", "Text", "Category e.g. Grocery, Dairy, Snacks"),
        ("purchase_cost", "Numeric (₹)", "Cost paid to acquire 1 unit (>= 0)"),
        ("selling_price", "Numeric (₹)", "Sale price per unit (>= 0)"),
        ("storage_requirement", "Numeric", "Warehouse capacity required per unit (>= 0)"),
        ("maximum_demand", "Integer", "Total market demand forecast (>= 0)"),
        ("current_stock", "Integer", "Units currently in warehouse (>= 0)"),
        ("supplier_name", "Text", "Distributor or supplier name"),
        ("description", "Text", "Optional item specifications"),
    ]
    for r in rules:
        ws_dict.append(r)
    for col in range(1, 4):
        ws_dict.cell(row=1, column=col).font = header_font
        ws_dict.cell(row=1, column=col).fill = header_fill

    # Set column widths
    for ws in [ws_prod, ws_inst, ws_dict]:
        for col in ws.columns:
            max_len = max(len(str(cell.value or "")) for cell in col)
            col_letter = openpyxl.utils.get_column_letter(col[0].column)
            ws.column_dimensions[col_letter].width = max(max_len + 3, 14)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def export_database_to_csv() -> bytes:
    """Export complete products table to CSV format."""
    df = db.get_all_products()
    return df.to_csv(index=False).encode("utf-8")


def export_database_to_excel() -> bytes:
    """Export complete SQLite database (Products, Movements, Optimization Runs) to Excel."""
    products_df = db.get_all_products()
    movements_df = db.get_inventory_movements(limit=500)
    runs_df = db.get_optimization_runs(limit=100)

    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        products_df.to_excel(writer, sheet_name="Products", index=False)
        movements_df.to_excel(writer, sheet_name="Inventory_Movements", index=False)
        runs_df.to_excel(writer, sheet_name="Optimization_Runs", index=False)

    return buf.getvalue()
