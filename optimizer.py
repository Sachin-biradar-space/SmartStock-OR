"""Linear Programming (ILP) purchasing optimization engine using PuLP and CBC solver."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import pandas as pd
import pulp

from utils import format_inr


@dataclass
class OptimizationResult:
    """Structured result of a SmartStock OR integer linear programming optimization."""

    success: bool
    status: str
    message: str
    budget: float
    storage_capacity: float
    selected_categories: str = "All Categories"
    total_products_considered: int = 0
    total_profit: float = 0.0
    total_cost: float = 0.0
    expected_revenue: float = 0.0
    remaining_budget: float = 0.0
    budget_utilization_pct: float = 0.0
    total_storage_used: float = 0.0
    remaining_storage: float = 0.0
    storage_utilization_pct: float = 0.0
    total_units_purchased: int = 0
    objective_latex: str = ""
    constraints_latex: List[str] = field(default_factory=list)
    objective_text: str = ""
    constraints_text: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    results_df: pd.DataFrame = field(default_factory=pd.DataFrame)
    step_by_step_calculations: List[Dict[str, Any]] = field(default_factory=list)


def _format_linear_expression_latex(terms: List[tuple[float, str]]) -> str:
    """Format (coefficient, latex_var) pairs into readable mathematical LaTeX."""
    if not terms:
        return "0"
    parts: List[str] = []
    for idx, (coeff, var_latex) in enumerate(terms):
        abs_c = abs(coeff)
        coeff_str = f"{abs_c:,.2f}".rstrip("0").rstrip(".") if abs_c % 1 != 0 else f"{int(abs_c):,}"
        if idx == 0:
            sign = "-" if coeff < 0 else ""
            parts.append(f"{sign}{coeff_str}{var_latex}")
        else:
            sign = " - " if coeff < 0 else " + "
            parts.append(f"{sign}{coeff_str}{var_latex}")
    return "".join(parts)


def _format_linear_expression_text(terms: List[tuple[float, str]]) -> str:
    """Format (coefficient, var_name) pairs into plain text linear equation."""
    if not terms:
        return "0"
    parts: List[str] = []
    for idx, (coeff, var_name) in enumerate(terms):
        abs_c = abs(coeff)
        coeff_str = f"{abs_c:.2f}".rstrip("0").rstrip(".") if abs_c % 1 != 0 else f"{int(abs_c)}"
        if idx == 0:
            sign = "-" if coeff < 0 else ""
            parts.append(f"{sign}{coeff_str}*{var_name}")
        else:
            sign = " - " if coeff < 0 else " + "
            parts.append(f"{sign}{coeff_str}*{var_name}")
    return "".join(parts)


def solve_purchasing_lpp(
    products_df: pd.DataFrame,
    budget: float,
    storage_capacity: float,
    selected_categories: Optional[List[str]] = None,
) -> OptimizationResult:
    """Solve the purchasing optimization Integer Linear Program using PuLP and CBC.

    Decision Variables:
        x_i >= 0, integer: Number of additional units to purchase for product i.

    Parameters:
        c_i = purchase_cost per unit (₹)
        r_i = selling_price per unit (₹)
        p_i = unit_profit = r_i - c_i (₹)
        s_i = storage_requirement per unit
        d_i = remaining_demand = max(0, maximum_demand_i - current_stock_i)
        B   = available purchasing budget (₹)
        S   = available warehouse storage capacity

    Objective Function:
        Maximize Z = sum_{i} p_i * x_i

    Constraints:
        1. Purchasing Budget:  sum_{i} c_i * x_i <= B
        2. Storage Capacity:   sum_{i} s_i * x_i <= S
        3. Remaining Demand:   0 <= x_i <= d_i   for each product i
        4. Integrality:        x_i in Z_{>= 0}
    """
    # 1. Input Validation
    if products_df is None or products_df.empty:
        return OptimizationResult(
            success=False,
            status="No Products",
            message="Product catalog is empty. Please add products or import a dataset first.",
            budget=float(budget or 0.0),
            storage_capacity=float(storage_capacity or 0.0),
        )

    if budget is None or budget <= 0:
        return OptimizationResult(
            success=False,
            status="Invalid Budget",
            message="Available purchasing budget must be greater than ₹0.00.",
            budget=float(budget or 0.0),
            storage_capacity=float(storage_capacity or 0.0),
        )

    if storage_capacity is None or storage_capacity <= 0:
        return OptimizationResult(
            success=False,
            status="Invalid Storage",
            message="Available warehouse storage capacity must be greater than 0 units.",
            budget=float(budget),
            storage_capacity=float(storage_capacity or 0.0),
        )

    # 2. Filter by Category if specified
    df = products_df.copy().reset_index(drop=True)
    cat_str = "All Categories"
    if selected_categories and "All Categories" not in selected_categories:
        df = df[df["category"].isin(selected_categories)].copy().reset_index(drop=True)
        cat_str = ", ".join(selected_categories)

    if df.empty:
        return OptimizationResult(
            success=False,
            status="No Products Selected",
            message=f"No products found matching the selected categories: {cat_str}.",
            budget=float(budget),
            storage_capacity=float(storage_capacity),
            selected_categories=cat_str,
        )

    # Ensure required columns
    required_cols = [
        "product_id",
        "product_name",
        "purchase_cost",
        "selling_price",
        "storage_requirement",
        "maximum_demand",
    ]
    missing = [c for c in required_cols if c not in df.columns]
    if missing:
        return OptimizationResult(
            success=False,
            status="Invalid Schema",
            message=f"Dataset is missing required columns: {', '.join(missing)}",
            budget=float(budget),
            storage_capacity=float(storage_capacity),
            selected_categories=cat_str,
        )

    if "current_stock" not in df.columns:
        df["current_stock"] = 0
    if "category" not in df.columns:
        df["category"] = "General"

    warnings: List[str] = []

    # 3. Formulate the PuLP Optimization Model
    model = pulp.LpProblem("SmartStock_OR_Purchasing_Optimization", pulp.LpMaximize)

    decision_vars: Dict[int, pulp.LpVariable] = {}
    var_labels: List[str] = []
    unit_profits: List[float] = []
    remaining_demands: List[int] = []

    obj_terms_latex: List[tuple[float, str]] = []
    obj_terms_text: List[tuple[float, str]] = []
    budget_terms_latex: List[tuple[float, str]] = []
    budget_terms_text: List[tuple[float, str]] = []
    storage_terms_latex: List[tuple[float, str]] = []
    storage_terms_text: List[tuple[float, str]] = []

    for i, row in df.iterrows():
        var_label = f"x_{i + 1}"
        var_latex = f"x_{{{i + 1}}}"
        var_labels.append(var_label)

        cost = float(row["purchase_cost"])
        price = float(row["selling_price"])
        profit = round(price - cost, 2)
        storage = float(row["storage_requirement"])
        max_dem = int(row["maximum_demand"])
        curr_stk = int(row["current_stock"])
        rem_dem = max(0, max_dem - curr_stk)

        unit_profits.append(profit)
        remaining_demands.append(rem_dem)

        # Non-negative integer decision variable x_i in {0, 1, 2, ...}
        var = pulp.LpVariable(f"x_{i + 1}", lowBound=0, cat=pulp.LpInteger)
        decision_vars[i] = var

        # Profit warning & loss prevention
        if profit <= 0:
            warnings.append(
                f"Product '{row['product_name']}' ({row['product_id']}) has zero or negative profit margin "
                f"({format_inr(profit)}/unit). Purchase quantity constrained to 0 to prevent business losses."
            )
            # Enforce x_i = 0 for loss-making items
            model += (var == 0, f"Zero_Purchase_Loss_Prevention_{var_label}")

        obj_terms_latex.append((profit, var_latex))
        obj_terms_text.append((profit, var_label))
        budget_terms_latex.append((cost, var_latex))
        budget_terms_text.append((cost, var_label))
        storage_terms_latex.append((storage, var_latex))
        storage_terms_text.append((storage, var_label))

    # Objective Function: Maximize Z = sum(p_i * x_i)
    model += (
        pulp.lpSum(unit_profits[i] * decision_vars[i] for i in range(len(df))),
        "Maximize_Total_Profit",
    )

    # Constraint 1: Budget Constraint sum(c_i * x_i) <= Budget
    model += (
        pulp.lpSum(float(df.loc[i, "purchase_cost"]) * decision_vars[i] for i in range(len(df)))
        <= float(budget),
        "Purchasing_Budget_Constraint",
    )

    # Constraint 2: Storage Capacity Constraint sum(s_i * x_i) <= Storage
    model += (
        pulp.lpSum(float(df.loc[i, "storage_requirement"]) * decision_vars[i] for i in range(len(df)))
        <= float(storage_capacity),
        "Storage_Capacity_Constraint",
    )

    # Constraint 3: Remaining Demand Constraints 0 <= x_i <= RemainingDemand_i
    for i in range(len(df)):
        model += (
            decision_vars[i] <= remaining_demands[i],
            f"Demand_Limit_{var_labels[i]}_{df.loc[i, 'product_id']}",
        )

    # 4. Mathematical Formulation Strings
    objective_latex = r"\text{Maximize } Z = " + _format_linear_expression_latex(obj_terms_latex)
    objective_text = "Maximize Z = " + _format_linear_expression_text(obj_terms_text)

    constraints_latex = [
        r"\text{Budget Constraint: } "
        + _format_linear_expression_latex(budget_terms_latex)
        + rf" \le {budget:,.2f}",
        r"\text{Storage Constraint: } "
        + _format_linear_expression_latex(storage_terms_latex)
        + rf" \le {storage_capacity:,.2f}",
    ]
    constraints_text = [
        f"Budget: {_format_linear_expression_text(budget_terms_text)} <= {budget:.2f}",
        f"Storage: {_format_linear_expression_text(storage_terms_text)} <= {storage_capacity:.2f}",
    ]

    demand_chunks = []
    for i in range(len(df)):
        demand_chunks.append(rf"0 \le x_{{{i + 1}}} \le {remaining_demands[i]}")
        constraints_text.append(f"Demand ({df.loc[i, 'product_id']}): 0 <= {var_labels[i]} <= {remaining_demands[i]}")

    for chunk_start in range(0, len(demand_chunks), 4):
        constraints_latex.append(
            r"\text{Demand Constraints: } " + r", \quad ".join(demand_chunks[chunk_start : chunk_start + 4])
        )
    constraints_latex.append(
        rf"x_1, \dots, x_{{{len(df)}}} \in \mathbb{{Z}}_{{\ge 0}} \quad \text{{(Integer Decision Variables)}}"
    )
    constraints_text.append(f"Integrality: x1..x{len(df)} must be non-negative integers")

    # 5. Solve with CBC Mixed-Integer Linear Programming Solver
    try:
        solver = pulp.PULP_CBC_CMD(msg=False)
        model.solve(solver)
    except pulp.PulpSolverError as exc:
        return OptimizationResult(
            success=False,
            status="Solver Error",
            message=f"PuLP CBC solver encountered an error: {exc}",
            budget=float(budget),
            storage_capacity=float(storage_capacity),
            selected_categories=cat_str,
            total_products_considered=len(df),
            objective_latex=objective_latex,
            constraints_latex=constraints_latex,
            objective_text=objective_text,
            constraints_text=constraints_text,
            warnings=warnings,
        )
    except Exception as exc:
        return OptimizationResult(
            success=False,
            status="Runtime Error",
            message=f"Unexpected optimization runtime error: {exc}",
            budget=float(budget),
            storage_capacity=float(storage_capacity),
            selected_categories=cat_str,
            total_products_considered=len(df),
            objective_latex=objective_latex,
            constraints_latex=constraints_latex,
            objective_text=objective_text,
            constraints_text=constraints_text,
            warnings=warnings,
        )

    status_str = pulp.LpStatus.get(model.status, "Unknown")
    if status_str != "Optimal":
        return OptimizationResult(
            success=False,
            status=status_str,
            message=(
                f"Solver terminated with non-optimal status: '{status_str}'. "
                "Please verify your budget, storage capacity, and product demand values."
            ),
            budget=float(budget),
            storage_capacity=float(storage_capacity),
            selected_categories=cat_str,
            total_products_considered=len(df),
            objective_latex=objective_latex,
            constraints_latex=constraints_latex,
            objective_text=objective_text,
            constraints_text=constraints_text,
            warnings=warnings,
        )

    # 6. Extract Exact Integer Optimal Solution & Computations
    rows_out: List[Dict[str, Any]] = []
    step_calcs: List[Dict[str, Any]] = []

    total_profit: float = 0.0
    total_cost: float = 0.0
    total_revenue: float = 0.0
    total_storage_used: float = 0.0
    total_units: int = 0

    for i, row in df.iterrows():
        raw_val = pulp.value(decision_vars[i])
        opt_qty = int(round(raw_val)) if raw_val is not None else 0
        opt_qty = max(0, opt_qty)

        cost = float(row["purchase_cost"])
        price = float(row["selling_price"])
        profit = round(price - cost, 2)
        storage = float(row["storage_requirement"])
        curr_stk = int(row["current_stock"])
        max_dem = int(row["maximum_demand"])
        rem_dem = remaining_demands[i]

        item_investment = round(opt_qty * cost, 2)
        item_revenue = round(opt_qty * price, 2)
        item_profit = round(opt_qty * profit, 2)
        item_storage = round(opt_qty * storage, 4)
        margin_pct = round((profit / price) * 100.0, 2) if price > 0 else 0.0

        total_cost += item_investment
        total_revenue += item_revenue
        total_profit += item_profit
        total_storage_used += item_storage
        total_units += opt_qty

        rows_out.append(
            {
                "product_id": str(row["product_id"]),
                "product_name": str(row["product_name"]),
                "category": str(row["category"]),
                "variable_label": var_labels[i],
                "purchase_cost": cost,
                "selling_price": price,
                "unit_profit": profit,
                "profit_margin_pct": margin_pct,
                "storage_requirement": storage,
                "current_stock": curr_stk,
                "maximum_demand": max_dem,
                "remaining_demand": rem_dem,
                "recommended_purchase_qty": opt_qty,
                "total_investment": item_investment,
                "expected_revenue": item_revenue,
                "expected_profit": item_profit,
                "storage_used": item_storage,
            }
        )

        # Exact step-by-step mathematical calculation records
        step_calcs.append(
            {
                "product_id": str(row["product_id"]),
                "product_name": str(row["product_name"]),
                "category": str(row["category"]),
                "var_label": var_labels[i],
                "purchase_cost": cost,
                "selling_price": price,
                "unit_profit": profit,
                "profit_margin_pct": margin_pct,
                "storage_requirement": storage,
                "current_stock": curr_stk,
                "maximum_demand": max_dem,
                "remaining_demand": rem_dem,
                "recommended_purchase_qty": opt_qty,
                "calc_profit": f"{format_inr(price)} − {format_inr(cost)} = {format_inr(profit)}",
                "calc_margin": f"({format_inr(profit)} / {format_inr(price)}) × 100 = {margin_pct:.2f}%",
                "calc_demand": f"{max_dem} − {curr_stk} = {rem_dem} units",
                "calc_investment": f"{opt_qty} × {format_inr(cost)} = {format_inr(item_investment)}",
                "calc_revenue": f"{opt_qty} × {format_inr(price)} = {format_inr(item_revenue)}",
                "calc_item_profit": f"{opt_qty} × {format_inr(profit)} = {format_inr(item_profit)}",
                "calc_storage": f"{opt_qty} × {storage:.2f} = {item_storage:.2f} units",
            }
        )

    total_profit = round(total_profit, 2)
    total_cost = round(total_cost, 2)
    total_revenue = round(total_revenue, 2)
    total_storage_used = round(total_storage_used, 4)

    rem_budget = round(max(0.0, float(budget) - total_cost), 2)
    rem_storage = round(max(0.0, float(storage_capacity) - total_storage_used), 4)

    budget_util = round((total_cost / float(budget)) * 100.0, 2) if budget > 0 else 0.0
    storage_util = (
        round((total_storage_used / float(storage_capacity)) * 100.0, 2)
        if storage_capacity > 0
        else 0.0
    )

    if total_units == 0:
        warnings.append(
            "Optimal purchasing quantity is 0 for all products. "
            "Budget or storage capacity may be insufficient to acquire a single profitable unit, "
            "or all products have 0 remaining demand."
        )

    results_df = pd.DataFrame(rows_out)

    return OptimizationResult(
        success=True,
        status="Optimal",
        message="Optimal purchasing plan found successfully via Integer Linear Programming.",
        budget=round(float(budget), 2),
        storage_capacity=round(float(storage_capacity), 4),
        selected_categories=cat_str,
        total_products_considered=len(df),
        total_profit=total_profit,
        total_cost=total_cost,
        expected_revenue=total_revenue,
        remaining_budget=rem_budget,
        budget_utilization_pct=budget_util,
        total_storage_used=total_storage_used,
        remaining_storage=rem_storage,
        storage_utilization_pct=storage_util,
        total_units_purchased=total_units,
        objective_latex=objective_latex,
        constraints_latex=constraints_latex,
        objective_text=objective_text,
        constraints_text=constraints_text,
        warnings=warnings,
        results_df=results_df,
        step_by_step_calculations=step_calcs,
    )
