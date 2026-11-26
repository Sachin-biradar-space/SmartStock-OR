"""SmartStock OR - Intelligent Inventory and Purchasing Optimization System Using Linear Programming.

A premium SaaS-style Operations Research inventory intelligence platform.
Built with Python, Streamlit, PuLP (COIN-OR CBC Solver), SQLite, Pandas, Plotly, and Openpyxl.
All currency values are in Indian Rupees (INR - ₹).
"""

from __future__ import annotations

import io
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import data_manager as dm
import database as db
import optimizer as opt
from utils import (
    ACCENT_CYAN,
    AMBER,
    BLUE,
    BORDER_COLOR,
    CARD_BG,
    DANGER_RED,
    GREEN,
    INDIGO,
    LIGHT_BLUE,
    PRIMARY_NAVY,
    RED,
    SECONDARY_BLUE,
    SKY,
    SUCCESS_EMERALD,
    TEXT_MAIN,
    TEXT_MUTED,
    WARNING_AMBER,
    base_chart_layout,
    format_inr,
    format_inr_compact,
    inject_custom_css,
    render_empty_state,
    render_hero_banner,
    render_kpi_card,
    render_page_header,
    render_section_header,
    render_status_badge,
    render_topbar,
    reset_page_scroll,
)

# ---------------------------------------------------------------------------
# Streamlit Application Configuration
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="SmartStock OR | Inventory Intelligence Platform",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

BUNDLED_DATASET_NAME = "SmartStock_OR_Indian_Inventory_Dataset.xlsx"
BUNDLED_DATASET_PATH = Path(__file__).resolve().parent / BUNDLED_DATASET_NAME


# ---------------------------------------------------------------------------
# Helper: Navigate to Page
# ---------------------------------------------------------------------------
def navigate_to(page_name: str) -> None:
    st.session_state["nav_page"] = page_name
    st.session_state["scroll_to_top"] = True
    st.rerun()


# ---------------------------------------------------------------------------
# PAGE 1: Dashboard
# ---------------------------------------------------------------------------
def render_dashboard() -> None:
    products_df = db.get_all_products()
    budget = db.get_setting("available_budget", 150000.0)
    storage_capacity = db.get_setting("storage_capacity", 250.0)
    low_stock_threshold = int(db.get_setting("low_stock_threshold", 20.0))

    render_topbar("Dashboard", "OVERVIEW", product_count=len(products_df))

    # Welcome Hero Banner with Action Button
    col_hero_left, col_hero_right = st.columns([3.2, 1.2])
    with col_hero_left:
        render_hero_banner(
            title="Good Morning, Welcome to SmartStock OR",
            subtitle="Optimize purchasing decisions. Maximize inventory profitability under real-world constraints.",
            eyebrow="⚡ INVENTORY INTELLIGENCE PLATFORM • INTEGER LINEAR PROGRAMMING",
        )
    with col_hero_right:
        st.markdown(
            f"""
            <div style="background: #FFFFFF; border: 1px solid {BORDER_COLOR}; border-radius: 16px; padding: 1.35rem 1.4rem; height: 100%; display: flex; flex-direction: column; justify-content: center; box-shadow: 0 4px 14px rgba(15, 23, 42, 0.04);">
                <div style="font-size: 0.76rem; font-weight: 700; color: {SECONDARY_BLUE}; text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 0.35rem;">Live Decision Engine</div>
                <div style="font-size: 1.05rem; font-weight: 800; color: {PRIMARY_NAVY}; margin-bottom: 0.75rem;">Run New Procurement Optimization</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Run New Optimization →", type="primary", use_container_width=True):
            navigate_to("LPP Optimization")

    if products_df.empty:
        render_empty_state(
            title="Your Inventory Database is Clean & Ready",
            message=(
                "SmartStock OR starts with an empty product catalog for clean demonstration. "
                "Import the official 25-product Indian inventory dataset with 1-click, "
                "or open Product Management to add items manually."
            ),
        )
        c1, c2 = st.columns(2)
        with c1:
            if st.button("📥 Import Official 25-Product Excel Dataset", type="primary", use_container_width=True):
                navigate_to("Dataset Import")
        with c2:
            if st.button("➕ Add Products Manually", use_container_width=True):
                navigate_to("Products")
        return

    # Real Metrics from SQLite
    total_products = len(products_df)
    total_categories = products_df["category"].nunique()
    total_inventory = int(products_df["current_stock"].sum())
    total_inv_val = float((products_df["current_stock"] * products_df["purchase_cost"]).sum())
    total_retail_val = float((products_df["current_stock"] * products_df["selling_price"]).sum())
    low_stock_items = products_df[products_df["current_stock"] <= low_stock_threshold]
    out_of_stock_items = products_df[products_df["current_stock"] == 0]

    # Live ILP Optimization Solver (PuLP CBC)
    live_opt = opt.solve_purchasing_lpp(products_df, budget, storage_capacity)
    opt_profit = live_opt.total_profit if live_opt.success else 0.0

    # 4 Modern SaaS KPI Cards
    render_section_header("Key Performance Indicators", "Real-time metrics calculated from your SQLite catalog and CBC solver")
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card(
            label="Total Products",
            value=f"{total_products}",
            subtitle=f"Across {total_categories} distinct categories",
            icon="📦",
            accent="navy",
        )
    with k2:
        render_kpi_card(
            label="Total Inventory Value",
            value=format_inr(total_inv_val),
            subtitle=f"Valuation at cost | Retail: {format_inr(total_retail_val)}",
            icon="💰",
            accent="blue",
        )
    with k3:
        profit_sub = (
            f"ILP Status: {live_opt.status} ({live_opt.total_units_purchased:,} recommended units)"
            if live_opt.success
            else "Configure constraints to compute optimal profit"
        )
        render_kpi_card(
            label="Potential Optimization Profit",
            value=format_inr(opt_profit),
            subtitle=profit_sub,
            icon="⚡",
            accent="green",
        )
    with k4:
        render_kpi_card(
            label="Low Stock Products",
            value=f"{len(low_stock_items)}",
            subtitle=f"{len(out_of_stock_items)} out of stock | Threshold ≤ {low_stock_threshold}",
            icon="⚠️",
            accent="amber" if len(low_stock_items) > 0 else "green",
        )

    st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

    # Analytics Section (Two Columns)
    render_section_header("Inventory & Category Analytics", "Visual distribution across warehouse categories and stock health")
    col_chart_left, col_chart_right = st.columns(2)

    with col_chart_left:
        # Donut Chart: Inventory Distribution by Category
        cat_df = products_df.groupby("category")["current_stock"].sum().reset_index()
        cat_df = cat_df.sort_values("current_stock", ascending=False)
        fig_cat = go.Figure(
            go.Pie(
                labels=cat_df["category"],
                values=cat_df["current_stock"],
                hole=0.55,
                marker={
                    "colors": [
                        PRIMARY_NAVY,
                        SECONDARY_BLUE,
                        ACCENT_CYAN,
                        SUCCESS_EMERALD,
                        INDIGO,
                        WARNING_AMBER,
                        "#94A3B8",
                    ]
                },
                textinfo="value",
                hovertemplate="<b>%{label}</b><br>Stock: %{value} units (%{percent})<extra></extra>",
            )
        )
        fig_cat.update_layout(
            title={
                "text": "<b>Inventory Distribution by Category</b>",
                "font": {"size": 13, "color": PRIMARY_NAVY, "family": "Plus Jakarta Sans, Inter, sans-serif"},
                "x": 0.03,
                "y": 0.96,
            },
            plot_bgcolor="#FFFFFF",
            paper_bgcolor="#FFFFFF",
            font={"color": "#334155", "size": 11, "family": "Plus Jakarta Sans, Inter, sans-serif"},
            height=380,
            margin={"l": 20, "r": 20, "t": 60, "b": 65},
            legend={
                "orientation": "h",
                "yanchor": "top",
                "y": -0.12,
                "xanchor": "center",
                "x": 0.5,
                "font": {"size": 11},
            },
        )
        st.plotly_chart(fig_cat, width="stretch")

    with col_chart_right:
        # Modern Stock Status Bar Chart
        healthy_count = len(products_df[products_df["current_stock"] > low_stock_threshold])
        low_count = len(low_stock_items) - len(out_of_stock_items)
        out_count = len(out_of_stock_items)

        status_df = pd.DataFrame(
            [
                {"Status": "Healthy Stock", "Count": healthy_count, "Color": SUCCESS_EMERALD},
                {"Status": "Low Stock", "Count": low_count, "Color": WARNING_AMBER},
                {"Status": "Out of Stock", "Count": out_count, "Color": DANGER_RED},
            ]
        )
        fig_stat = go.Figure(
            go.Bar(
                x=status_df["Count"],
                y=status_df["Status"],
                orientation="h",
                marker_color=status_df["Color"],
                text=status_df["Count"],
                textposition="outside",
                hovertemplate="<b>%{y}</b>: %{x} Products<extra></extra>",
            )
        )
        fig_stat.update_layout(**base_chart_layout("Catalog Health Overview (SKU Counts)", height=380))
        fig_stat.update_layout(
            showlegend=False,
            margin={"l": 85, "r": 25, "t": 60, "b": 65},
            title={"text": "<b>Catalog Health Overview (SKU Counts)</b>", "x": 0.03, "y": 0.96},
        )
        fig_stat.update_xaxes(title_text="Number of Products")
        st.plotly_chart(fig_stat, width="stretch")

    # Profitability Section with Category Filter
    render_section_header("Product Profitability Analysis", "Compare unit purchase cost, selling price, and net profit per unit in INR (₹)")
    cat_list = ["All Categories"] + sorted(products_df["category"].dropna().unique().tolist())
    sel_cat = st.selectbox("Filter Profitability Chart by Category", cat_list, key="dash_cat_select")

    filtered_for_chart = products_df if sel_cat == "All Categories" else products_df[products_df["category"] == sel_cat]

    fig_prof = go.Figure()
    fig_prof.add_trace(
        go.Bar(
            name="Purchase Cost (₹)",
            x=filtered_for_chart["product_name"],
            y=filtered_for_chart["purchase_cost"],
            marker_color=PRIMARY_NAVY,
            hovertemplate="<b>%{x}</b><br>Cost: ₹%{y:,.2f}<extra></extra>",
        )
    )
    fig_prof.add_trace(
        go.Bar(
            name="Selling Price (₹)",
            x=filtered_for_chart["product_name"],
            y=filtered_for_chart["selling_price"],
            marker_color=SECONDARY_BLUE,
            hovertemplate="<b>%{x}</b><br>Price: ₹%{y:,.2f}<extra></extra>",
        )
    )
    fig_prof.add_trace(
        go.Bar(
            name="Unit Profit (₹)",
            x=filtered_for_chart["product_name"],
            y=filtered_for_chart["unit_profit"],
            marker_color=SUCCESS_EMERALD,
            hovertemplate="<b>%{x}</b><br>Profit: ₹%{y:,.2f}<extra></extra>",
        )
    )
    fig_prof.update_layout(**base_chart_layout(f"Cost vs Selling Price vs Unit Profit ({sel_cat})", height=390), barmode="group")
    fig_prof.update_layout(
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.03, "xanchor": "right", "x": 1},
        margin={"l": 45, "r": 25, "t": 65, "b": 75},
        title={"text": f"<b>Cost vs Selling Price vs Unit Profit ({sel_cat})</b>", "x": 0.02, "y": 0.96},
    )
    fig_prof.update_xaxes(tickangle=-25)
    st.plotly_chart(fig_prof, width="stretch")

    # Inventory Alerts Section
    render_section_header("Inventory Alerts & Attention Required", "Items at or below safety stock requiring procurement action")
    if low_stock_items.empty:
        st.success(f"All {len(products_df)} products are currently above the safety threshold of {low_stock_threshold} units.")
    else:
        alert_view = low_stock_items[
            ["product_id", "product_name", "category", "current_stock", "maximum_demand", "purchase_cost"]
        ].copy()
        alert_view["Shortfall"] = (low_stock_threshold - alert_view["current_stock"]).clip(lower=0)
        alert_view["Status"] = alert_view["current_stock"].apply(
            lambda s: "Out of Stock" if s == 0 else "Low Stock"
        )
        alert_view.columns = [
            "SKU",
            "Product Name",
            "Category",
            "Current Stock",
            "Max Demand",
            "Cost per Unit",
            "Replenishment Shortfall",
            "Alert Status",
        ]
        alert_view["Cost per Unit"] = alert_view["Cost per Unit"].apply(lambda v: format_inr(v))
        st.dataframe(alert_view, width="stretch", hide_index=True)

    # Quick Actions Grid - Single Clickable SaaS Action Cards
    render_section_header("Quick Actions", "Direct navigation to core platform workflows")
    q1, q2, q3, q4, q5 = st.columns(5)
    with q1:
        st.markdown('<div class="qa-action-card" id="qa-card-add"></div>', unsafe_allow_html=True)
        if st.button(
            "➕  Add Product\n\nRegister new SKU with costs, demand limits & storage specs.",
            key="qa_btn_add",
            use_container_width=True,
        ):
            st.session_state["auto_open_add_product"] = True
            navigate_to("Products")

    with q2:
        st.markdown('<div class="qa-action-card" id="qa-card-import"></div>', unsafe_allow_html=True)
        if st.button(
            "📥  Import Dataset\n\nUpload or inspect official Indian Excel / CSV catalog files.",
            key="qa_btn_import",
            use_container_width=True,
        ):
            navigate_to("Dataset Import")

    with q3:
        st.markdown('<div class="qa-action-card" id="qa-card-inv"></div>', unsafe_allow_html=True)
        if st.button(
            "📋  Update Inventory\n\nAdjust warehouse quantities & audit movement history.",
            key="qa_btn_inv",
            use_container_width=True,
        ):
            navigate_to("Inventory Management")

    with q4:
        st.markdown('<div class="qa-action-card" id="qa-card-opt"></div>', unsafe_allow_html=True)
        if st.button(
            "⚡  LPP Optimizer\n\nSolve integer linear programming purchasing model via PuLP CBC.",
            key="qa_btn_opt",
            use_container_width=True,
        ):
            navigate_to("LPP Optimization")

    with q5:
        st.markdown('<div class="qa-action-card" id="qa-card-rep"></div>', unsafe_allow_html=True)
        if st.button(
            "📈  View Reports\n\nDownload executive CSV/Excel analytical reports & audit logs.",
            key="qa_btn_rep",
            use_container_width=True,
        ):
            navigate_to("Reports & Analytics")


# ---------------------------------------------------------------------------
# PAGE 2: Products (Product Management)
# ---------------------------------------------------------------------------
def render_product_management() -> None:
    products_df = db.get_all_products()
    existing_categories = db.get_categories()

    # Check if auto-open requested from Quick Actions
    auto_open = st.session_state.get("auto_open_add_product", False)
    if auto_open:
        st.session_state["auto_open_add_product"] = False

    render_topbar("Products", "INVENTORY", product_count=len(products_df))
    render_page_header(
        "Product Catalog & Specifications",
        "Manage SKU definitions, purchase costs, selling prices, storage footprint, and market demand ceilings in Indian Rupees (₹).",
    )

    # Action Drawers / Modals (Expanders for clean layout)
    with st.expander("➕ Register New Product", expanded=auto_open):
        with st.form("add_product_form", clear_on_submit=True):
            st.markdown("##### Product Identification & Classification")
            c1, c2, c3 = st.columns(3)
            with c1:
                auto_id = f"SKU{len(products_df) + 1:03d}" if not products_df.empty else "SKU001"
                product_id = st.text_input("Product ID (SKU) *", value=auto_id)
            with c2:
                product_name = st.text_input("Product Name *", placeholder="e.g., Basmati Rice")
            with c3:
                cat_options = existing_categories + ["+ Create New Category..."] if existing_categories else ["+ Create New Category..."]
                cat_choice = st.selectbox("Category", cat_options)
                if cat_choice == "+ Create New Category...":
                    category = st.text_input("New Category Name *", placeholder="e.g. Grocery")
                else:
                    category = cat_choice

            st.markdown("##### Pricing, Storage, and Demand Parameters (INR - ₹)")
            p1, p2, p3, p4 = st.columns(4)
            with p1:
                purchase_cost = st.number_input("Purchase Cost per Unit (₹) *", min_value=0.0, value=50.0, step=1.0, format="%.2f")
            with p2:
                selling_price = st.number_input("Selling Price per Unit (₹) *", min_value=0.0, value=75.0, step=1.0, format="%.2f")
            with p3:
                storage_req = st.number_input("Storage Footprint (units) *", min_value=0.01, value=1.0, step=0.1, format="%.2f")
            with p4:
                max_demand = st.number_input("Maximum Demand (units) *", min_value=0, value=100, step=5)

            st.markdown("##### Inventory & Supplier Information")
            s1, s2, s3 = st.columns([1, 1.5, 2])
            with s1:
                initial_stock = st.number_input("Initial Stock on Hand", min_value=0, value=20, step=1)
            with s2:
                supplier_name = st.text_input("Supplier Name", placeholder="e.g., Sri Lakshmi Traders")
            with s3:
                description = st.text_input("Description", placeholder="e.g., Premium long-grain aromatic rice")

            # Dynamic live preview calculation
            preview_profit = selling_price - purchase_cost
            preview_margin = ((preview_profit / selling_price) * 100.0) if selling_price > 0 else 0.0
            st.info(f"**Calculated Unit Profit:** {format_inr(preview_profit)} | **Profit Margin:** {preview_margin:.2f}% | **Remaining Demand:** {max(0, int(max_demand) - int(initial_stock))} units")

            submit_add = st.form_submit_button("Register Product to Database", type="primary")
            if submit_add:
                ok, msg = db.add_product(
                    product_id=product_id,
                    product_name=product_name,
                    category=category,
                    purchase_cost=purchase_cost,
                    selling_price=selling_price,
                    storage_requirement=storage_req,
                    maximum_demand=int(max_demand),
                    current_stock=int(initial_stock),
                    supplier_name=supplier_name,
                    description=description,
                )
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

    # Edit and Delete Expanders
    if not products_df.empty:
        col_m_edit, col_m_del = st.columns(2)
        with col_m_edit:
            with st.expander("✏️ Edit Existing Product", expanded=False):
                sku_options = {f"{r['product_id']} – {r['product_name']}": r["product_id"] for _, r in products_df.iterrows()}
                selected_edit_sku = st.selectbox("Select SKU to Edit", list(sku_options.keys()), key="prod_edit_select")
                target_prod = db.get_product_by_id(sku_options[selected_edit_sku])

                if target_prod:
                    with st.form(f"edit_form_{target_prod['product_id']}"):
                        e_name = st.text_input("Product Name", value=target_prod["product_name"])
                        e_cat = st.text_input("Category", value=target_prod["category"])
                        e_cost = st.number_input("Purchase Cost (₹)", min_value=0.0, value=float(target_prod["purchase_cost"]), format="%.2f")
                        e_price = st.number_input("Selling Price (₹)", min_value=0.0, value=float(target_prod["selling_price"]), format="%.2f")
                        e_storage = st.number_input("Storage Footprint", min_value=0.01, value=float(target_prod["storage_requirement"]), format="%.2f")
                        e_demand = st.number_input("Max Demand", min_value=0, value=int(target_prod["maximum_demand"]))
                        e_supp = st.text_input("Supplier", value=target_prod["supplier_name"] or "")
                        e_desc = st.text_input("Description", value=target_prod["description"] or "")

                        if st.form_submit_button("Save Changes", type="primary"):
                            ok, msg = db.update_product(
                                product_id=target_prod["product_id"],
                                product_name=e_name,
                                category=e_cat,
                                purchase_cost=e_cost,
                                selling_price=e_price,
                                storage_requirement=e_storage,
                                maximum_demand=int(e_demand),
                                supplier_name=e_supp,
                                description=e_desc,
                            )
                            if ok:
                                st.success(msg)
                                st.rerun()
                            else:
                                st.error(msg)

        with col_m_del:
            with st.expander("🗑️ Delete Product", expanded=False):
                del_options = {f"{r['product_id']} – {r['product_name']} (Stock: {r['current_stock']})": r["product_id"] for _, r in products_df.iterrows()}
                selected_del_sku = st.selectbox("Select SKU to Remove", list(del_options.keys()), key="prod_del_select")
                del_id = del_options[selected_del_sku]
                st.warning(f"Permanently remove **{del_id}** from database?")
                confirm_del = st.checkbox("Confirm deletion of this product", key="confirm_del_box")
                if st.button("Delete Product", type="primary", disabled=not confirm_del):
                    ok, msg = db.delete_product(del_id)
                    if ok:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

    # Modern Products Table with Toolbar
    render_section_header("Master Product Catalog", f"Total registered items: {len(products_df)}")
    if products_df.empty:
        render_empty_state()
        return

    # Filter Toolbar
    tb1, tb2, tb3, tb4 = st.columns([1.6, 1.2, 1.2, 1])
    with tb1:
        search_kw = st.text_input("🔍 Search SKU, Name, Supplier", placeholder="Filter catalog...")
    with tb2:
        cat_filter = st.selectbox("Category", ["All Categories"] + existing_categories)
    with tb3:
        sort_field = st.selectbox(
            "Sort Field",
            [
                ("product_id", "Product ID"),
                ("product_name", "Product Name"),
                ("purchase_cost", "Purchase Cost"),
                ("selling_price", "Selling Price"),
                ("unit_profit", "Unit Profit"),
                ("profit_margin_pct", "Profit Margin (%)"),
                ("current_stock", "Current Stock"),
                ("remaining_demand", "Remaining Demand"),
            ],
            format_func=lambda x: x[1],
        )
    with tb4:
        sort_order = st.radio("Order", ["Ascending", "Descending"], horizontal=True)

    filtered_df = db.get_all_products(
        category=cat_filter if cat_filter != "All Categories" else None,
        search=search_kw,
        sort_by=sort_field[0],
        ascending=(sort_order == "Ascending"),
    )

    # Formatted display table
    display_view = filtered_df[
        [
            "product_id",
            "product_name",
            "category",
            "purchase_cost",
            "selling_price",
            "unit_profit",
            "profit_margin_pct",
            "storage_requirement",
            "current_stock",
            "maximum_demand",
            "remaining_demand",
            "supplier_name",
        ]
    ].copy()

    display_view.columns = [
        "Product ID",
        "Product Name",
        "Category",
        "Cost (₹)",
        "Price (₹)",
        "Unit Profit (₹)",
        "Margin (%)",
        "Storage Footprint",
        "Current Stock",
        "Max Demand",
        "Remaining Demand",
        "Supplier",
    ]
    display_view["Cost (₹)"] = display_view["Cost (₹)"].apply(lambda v: format_inr(v))
    display_view["Price (₹)"] = display_view["Price (₹)"].apply(lambda v: format_inr(v))
    display_view["Unit Profit (₹)"] = display_view["Unit Profit (₹)"].apply(lambda v: format_inr(v))
    display_view["Margin (%)"] = display_view["Margin (%)"].apply(lambda v: f"{v:.2f}%")

    st.dataframe(display_view, width="stretch", hide_index=True)


# ---------------------------------------------------------------------------
# PAGE 3: Dataset Import
# ---------------------------------------------------------------------------
def render_dataset_management() -> None:
    existing_df = db.get_all_products()
    existing_ids = set(existing_df["product_id"].astype(str)) if not existing_df.empty else set()

    render_topbar("Dataset Import", "INVENTORY", product_count=len(existing_df))
    render_page_header(
        "Import Your Inventory Dataset",
        "Upload Excel or CSV files to populate your inventory database with automatic pre-import validation and duplicate checking.",
    )

    # SaaS Step-Based Flow Indicators
    st.markdown(
        """
        <div class="step-container">
            <div class="step-card">
                <div class="step-badge">01</div>
                <div>
                    <div class="step-title">Upload Dataset</div>
                    <div class="step-desc">Select Excel / CSV</div>
                </div>
            </div>
            <div class="step-card">
                <div class="step-badge">02</div>
                <div>
                    <div class="step-title">Preview &amp; Validate</div>
                    <div class="step-desc">Check duplicates &amp; bounds</div>
                </div>
            </div>
            <div class="step-card">
                <div class="step-badge">03</div>
                <div>
                    <div class="step-title">Confirm Import</div>
                    <div class="step-desc">Commit to SQLite</div>
                </div>
            </div>
            <div class="step-card">
                <div class="step-badge">04</div>
                <div>
                    <div class="step-title">Audit Summary</div>
                    <div class="step-desc">Verify in Dashboard</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # STEP 01: Official Dataset or Custom Upload
    st.markdown('<div class="saas-card">', unsafe_allow_html=True)
    st.markdown('<div class="saas-card-header">STEP 01 – Select Inventory Source</div>', unsafe_allow_html=True)
    st.markdown(
        "You can inspect and import the official **25-product Indian inventory benchmark** (`SmartStock_OR_Indian_Inventory_Dataset.xlsx`) "
        "or upload your own custom spreadsheet file."
    )

    c_b1, c_b2 = st.columns([1.5, 2])
    with c_b1:
        if st.button("🔍 Inspect Official 25-Product Excel Dataset", type="primary", use_container_width=True):
            if BUNDLED_DATASET_PATH.exists():
                st.session_state["dataset_audit"] = dm.parse_and_validate_dataset(
                    BUNDLED_DATASET_PATH, BUNDLED_DATASET_NAME, existing_ids
                )
                st.session_state["dataset_source_name"] = BUNDLED_DATASET_NAME
                st.session_state["dataset_file_type"] = "Excel (.xlsx)"
                st.success("Official benchmark dataset loaded for preview and validation below.")
            else:
                st.error(f"File '{BUNDLED_DATASET_NAME}' was not found in the workspace.")

    with c_b2:
        uploaded_file = st.file_uploader(
            "Or drop custom Excel (.xlsx) / CSV (.csv) file here",
            type=["xlsx", "xls", "csv"],
            key="saas_file_uploader",
        )
        if uploaded_file is not None:
            file_bytes = uploaded_file.getvalue()
            st.session_state["dataset_audit"] = dm.parse_and_validate_dataset(
                io.BytesIO(file_bytes), uploaded_file.name, existing_ids
            )
            st.session_state["dataset_source_name"] = uploaded_file.name
            st.session_state["dataset_file_type"] = "Excel" if uploaded_file.name.endswith(".xlsx") else "CSV"
            st.info(f"Custom file '{uploaded_file.name}' loaded for validation.")
    st.markdown("</div>", unsafe_allow_html=True)

    # STEP 02 & 03: Preview, Validation & Confirmation
    if "dataset_audit" in st.session_state:
        audit = st.session_state["dataset_audit"]
        source_name = st.session_state.get("dataset_source_name", "Uploaded File")
        file_type = st.session_state.get("dataset_file_type", "Excel")

        st.markdown('<div class="saas-card">', unsafe_allow_html=True)
        st.markdown(f'<div class="saas-card-header">STEP 02 &amp; 03 – Preview &amp; Validate: <code>{source_name}</code></div>', unsafe_allow_html=True)

        k1, k2, k3, k4 = st.columns(4)
        with k1:
            render_kpi_card("Total Rows Found", f"{audit['total_rows']}", "Parsed from file", icon="📄", accent="navy")
        with k2:
            render_kpi_card("Valid Records", f"{audit['valid_count']}", "Passed all checks", icon="✅", accent="green")
        with k3:
            render_kpi_card("Invalid Records", f"{audit['invalid_count']}", "Rejected records", icon="❌", accent="red" if audit["invalid_count"] > 0 else "navy")
        with k4:
            render_kpi_card("Existing Duplicates", f"{len(audit['existing_duplicates'])}", "Already in SQLite", icon="⚠️", accent="amber" if len(audit["existing_duplicates"]) > 0 else "navy")

        if audit["errors"]:
            for err in audit["errors"]:
                st.error(err)

        if audit["existing_duplicates"]:
            st.info(f"Duplicate Product IDs currently in SQLite: {', '.join(audit['existing_duplicates'][:12])}")

        if not audit["valid_df"].empty:
            st.markdown("##### Valid Records Preview (Ready for SQLite)")
            v_preview = audit["valid_df"].copy()
            v_preview["purchase_cost"] = v_preview["purchase_cost"].apply(lambda v: format_inr(v))
            v_preview["selling_price"] = v_preview["selling_price"].apply(lambda v: format_inr(v))
            st.dataframe(v_preview, width="stretch", hide_index=True)

        if not audit["invalid_df"].empty:
            st.markdown("##### Invalid Records Breakdown")
            st.dataframe(audit["invalid_df"], width="stretch", hide_index=True)

        # STEP 03: Confirmation Form
        if audit["valid_count"] > 0:
            st.markdown("##### STEP 03 – Confirm Database Import")
            with st.form("saas_import_confirm_form"):
                update_existing = st.checkbox(
                    "Update existing products if SKU is already present in database",
                    value=False,
                    help="If unchecked, duplicate SKUs will be safely skipped to avoid overwriting user edits.",
                )
                confirm_import = st.checkbox(
                    f"I confirm that I want to import {audit['valid_count']} valid records from '{source_name}' into SQLite.",
                    value=False,
                )
                submit_import = st.form_submit_button("🚀 Confirm & Import into SQLite", type="primary")

                if submit_import:
                    if not confirm_import:
                        st.error("Please tick the confirmation checkbox above before proceeding.")
                    else:
                        records = audit["valid_df"].to_dict(orient="records")
                        imported, skipped, errs = db.bulk_import_products(
                            records=records,
                            source_filename=source_name,
                            file_type=file_type,
                            update_existing=update_existing,
                        )
                        st.success(f"Successfully imported {imported} product records into SQLite! (Skipped: {skipped})")
                        st.session_state.pop("dataset_audit", None)
                        st.rerun()

        st.markdown("</div>", unsafe_allow_html=True)

    # STEP 04: Import History & Templates
    st.markdown('<div class="saas-card">', unsafe_allow_html=True)
    st.markdown('<div class="saas-card-header">STEP 04 – Audit Log &amp; Templates</div>', unsafe_allow_html=True)
    c_hist, c_temp = st.columns([1.5, 1])

    with c_hist:
        st.markdown("##### Recent Dataset Import History")
        hist_df = db.get_import_history(limit=10)
        if hist_df.empty:
            st.info("No import records yet.")
        else:
            st.dataframe(hist_df, width="stretch", hide_index=True)

    with c_temp:
        st.markdown("##### Templates & Export")
        st.download_button(
            "Download Excel Template (.xlsx)",
            data=dm.generate_excel_template(),
            file_name="smartstock_import_template.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            width="stretch",
        )
        st.download_button(
            "Download CSV Template (.csv)",
            data=dm.generate_csv_template(),
            file_name="smartstock_import_template.csv",
            mime="text/csv",
            width="stretch",
        )
        if not existing_df.empty:
            st.download_button(
                "Export Complete Database (Excel)",
                data=dm.export_database_to_excel(),
                file_name=f"smartstock_backup_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                width="stretch",
            )
    st.markdown("</div>", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# PAGE 4: Inventory Management
# ---------------------------------------------------------------------------
def render_inventory_management() -> None:
    products_df = db.get_all_products()
    render_topbar("Inventory Management", "INVENTORY", product_count=len(products_df))
    render_page_header(
        "Visual Inventory Control & Stock Audit",
        "Monitor current warehouse units, stock valuation in INR (₹), low-stock alert thresholds, and adjustments.",
    )

    if products_df.empty:
        render_empty_state()
        return

    threshold = int(db.get_setting("low_stock_threshold", 20.0))

    # Top KPI Cards
    total_stock = int(products_df["current_stock"].sum())
    low_stock_df = products_df[products_df["current_stock"] <= threshold]
    out_of_stock_df = products_df[products_df["current_stock"] == 0]
    inv_val_cost = float((products_df["current_stock"] * products_df["purchase_cost"]).sum())

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Total Registered SKUs", f"{len(products_df)}", "Active products in catalog", icon="📦", accent="navy")
    with k2:
        render_kpi_card("Total Stock on Hand", f"{total_stock:,} units", "Physical warehouse units", icon="🏭", accent="blue")
    with k3:
        render_kpi_card("Low Stock Items", f"{len(low_stock_df)}", f"At or below {threshold} units", icon="⚠️", accent="amber" if len(low_stock_df) > 0 else "green")
    with k4:
        render_kpi_card("Out of Stock Items", f"{len(out_of_stock_df)}", "Zero inventory available", icon="🔴", accent="red" if len(out_of_stock_df) > 0 else "green")

    st.markdown("<div style='height: 0.85rem;'></div>", unsafe_allow_html=True)

    # Conceptual Distinction Box
    st.markdown(
        f"""
        <div style="background: #FFFFFF; border: 1px solid {BORDER_COLOR}; border-left: 4px solid {SECONDARY_BLUE}; border-radius: 12px; padding: 1.1rem 1.35rem; margin-bottom: 1.25rem;">
            <div style="font-weight: 800; color: {PRIMARY_NAVY}; font-size: 0.95rem; margin-bottom: 0.35rem;">💡 Operations Research Conceptual Distinction</div>
            <div style="font-size: 0.86rem; color: #334155; line-height: 1.55;">
                • <b>Current Stock:</b> Physical units currently present in your warehouse.<br>
                • <b>Remaining Demand:</b> <code>max(0, Maximum Demand − Current Stock)</code> — The unfulfilled market demand ceiling.<br>
                • <b>Recommended Purchase Quantity (x<sub>i</sub>*):</b> The mathematically optimal additional units to procure, determined by Integer Linear Programming.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Stock Operations & Adjustment
    tab_overview, tab_adjust, tab_bulk, tab_movements = st.tabs(
        ["📊 Stock Health Overview", "🔧 Single SKU Adjustment", "📋 Bulk Stock Editor", "📜 Movement Audit Log"]
    )

    with tab_overview:
        # Stock overview table with health badges
        overview_df = products_df[
            [
                "product_id",
                "product_name",
                "category",
                "current_stock",
                "maximum_demand",
                "remaining_demand",
                "storage_requirement",
                "purchase_cost",
            ]
        ].copy()

        overview_df["Health Status"] = overview_df["current_stock"].apply(
            lambda s: "Out of Stock" if s == 0 else ("Low Stock" if s <= threshold else "Healthy Stock")
        )
        overview_df["Stock Valuation (₹)"] = (overview_df["current_stock"] * overview_df["purchase_cost"]).round(2)

        disp = overview_df[
            [
                "product_id",
                "product_name",
                "category",
                "current_stock",
                "Health Status",
                "maximum_demand",
                "remaining_demand",
                "Stock Valuation (₹)",
            ]
        ].copy()
        disp.columns = [
            "SKU",
            "Product Name",
            "Category",
            "Stock on Hand",
            "Health Status",
            "Max Demand",
            "Remaining Demand",
            "Stock Valuation (₹)",
        ]
        disp["Stock Valuation (₹)"] = disp["Stock Valuation (₹)"].apply(lambda v: format_inr(v))
        st.dataframe(disp, width="stretch", hide_index=True)

    with tab_adjust:
        st.markdown("##### Quick Stock Adjustment")
        sku_map = {f"{r['product_id']} – {r['product_name']} (Stock: {r['current_stock']} units)": r["product_id"] for _, r in products_df.iterrows()}
        target_sku_str = st.selectbox("Select SKU to Adjust", list(sku_map.keys()))
        t_id = sku_map[target_sku_str]
        cur_row = db.get_product_by_id(t_id)

        if cur_row:
            with st.form("stock_adj_form"):
                c1, c2, c3 = st.columns(3)
                with c1:
                    adj_type = st.radio("Action", ["Add Stock (+)", "Deduct Stock (-)", "Set Exact Stock"])
                with c2:
                    adj_amount = st.number_input("Quantity", min_value=0, value=10, step=1)
                with c3:
                    adj_notes = st.text_input("Reason / Reference Note", placeholder="e.g., Physical inventory count")

                if st.form_submit_button("Update Stock Level", type="primary"):
                    if adj_type == "Set Exact Stock":
                        ok, msg = db.set_exact_stock(t_id, int(adj_amount), notes=adj_notes)
                    elif adj_type == "Add Stock (+)":
                        ok, msg = db.adjust_stock(t_id, int(adj_amount), movement_type="Stock Addition", notes=adj_notes)
                    else:
                        ok, msg = db.adjust_stock(t_id, -int(adj_amount), movement_type="Stock Deduction", notes=adj_notes)

                    if ok:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

    with tab_bulk:
        st.markdown("##### Bulk Stock Table Editor")
        st.caption("Directly update stock quantities and save in one transaction:")
        bulk_df = products_df[["product_id", "product_name", "category", "current_stock", "maximum_demand"]].copy()

        edited_bulk = st.data_editor(
            bulk_df,
            width="stretch",
            hide_index=True,
            disabled=["product_id", "product_name", "category", "maximum_demand"],
            column_config={
                "product_id": st.column_config.TextColumn("SKU"),
                "product_name": st.column_config.TextColumn("Product Name"),
                "category": st.column_config.TextColumn("Category"),
                "current_stock": st.column_config.NumberColumn("Current Stock (Editable)", min_value=0, step=1, required=True),
                "maximum_demand": st.column_config.NumberColumn("Max Demand"),
            },
            key="saas_bulk_editor",
        )

        if st.button("Save All Bulk Updates", type="primary"):
            updates = [(str(r["product_id"]), int(r["current_stock"])) for _, r in edited_bulk.iterrows()]
            ok, msg = db.bulk_update_stock(updates)
            if ok:
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)

    with tab_movements:
        st.markdown("##### Stock Movement Audit Trail")
        movs = db.get_inventory_movements(limit=50)
        if movs.empty:
            st.info("No movements recorded yet.")
        else:
            st.dataframe(movs, width="stretch", hide_index=True)


# ---------------------------------------------------------------------------
# PAGE 5: LPP Optimization
# ---------------------------------------------------------------------------
def render_lpp_optimization() -> None:
    products_df = db.get_all_products()
    render_topbar("LPP Optimization", "OPTIMIZATION", product_count=len(products_df))
    render_page_header(
        "AI-Driven Inventory Optimization",
        "Find the most profitable purchasing combination using Linear Programming under budget, storage footprint, and market demand constraints.",
    )

    if products_df.empty:
        render_empty_state()
        return

    default_b = db.get_setting("available_budget", 150000.0)
    default_s = db.get_setting("storage_capacity", 250.0)
    categories = db.get_categories()

    # Prominent Input Configuration Cards
    st.markdown('<div class="saas-card">', unsafe_allow_html=True)
    st.markdown('<div class="saas-card-header">Optimization Parameters &amp; Constraints</div>', unsafe_allow_html=True)
    st.markdown('<div class="saas-card-subtitle">Configure purchasing capital and warehouse footprint to solve the Integer Linear Program.</div>', unsafe_allow_html=True)

    with st.form("saas_lpp_form"):
        c1, c2, c3 = st.columns([1.3, 1.3, 1.4])
        with c1:
            budget_val = st.number_input(
                "Purchasing Budget (₹) *",
                min_value=100.0,
                value=float(default_b),
                step=5000.0,
                format="%.2f",
                help="Maximum procurement capital available in Indian Rupees (₹).",
            )
        with c2:
            storage_val = st.number_input(
                "Available Storage Capacity (units) *",
                min_value=1.0,
                value=float(default_s),
                step=10.0,
                format="%.2f",
                help="Total warehouse physical space or volume capacity.",
            )
        with c3:
            cat_choice = st.multiselect(
                "Category Scope (Optional)",
                options=["All Categories"] + categories,
                default=["All Categories"],
                help="Select specific categories or optimize across all.",
            )

        run_btn = st.form_submit_button("⚡ RUN OPTIMIZATION", type="primary")

    st.markdown("</div>", unsafe_allow_html=True)

    chosen_cats = ["All Categories"] if not cat_choice or "All Categories" in cat_choice else cat_choice

    if run_btn:
        db.set_setting("available_budget", float(budget_val))
        db.set_setting("storage_capacity", float(storage_val))

        with st.spinner("Executing COIN-OR CBC Mixed-Integer Linear Programming Solver..."):
            result = opt.solve_purchasing_lpp(
                products_df=products_df,
                budget=budget_val,
                storage_capacity=storage_val,
                selected_categories=chosen_cats,
            )
        st.session_state["active_opt_result"] = result
    else:
        if "active_opt_result" not in st.session_state:
            result = opt.solve_purchasing_lpp(
                products_df=products_df,
                budget=default_b,
                storage_capacity=default_s,
                selected_categories=["All Categories"],
            )
            st.session_state["active_opt_result"] = result
        else:
            result = st.session_state["active_opt_result"]

    if not result.success:
        st.error(f"**Optimization Failed ({result.status}):** {result.message}")
        return

    for warn in result.warnings:
        st.warning(warn)

    # 4 Modern Results KPI Cards
    render_section_header("Optimization Solution Summary", f"Solver Status: {result.status} (COIN-OR CBC Engine)")
    r1, r2, r3, r4 = st.columns(4)
    with r1:
        render_kpi_card("Maximum Expected Profit", format_inr(result.total_profit), f"Objective Z* | CBC MILP", icon="⚡", accent="green")
    with r2:
        render_kpi_card("Recommended Purchase Cost", format_inr(result.total_cost), f"{result.budget_utilization_pct:.1f}% of {format_inr(result.budget)}", icon="💳", accent="navy")
    with r3:
        render_kpi_card("Expected Revenue", format_inr(result.expected_revenue), f"Remaining Budget: {format_inr(result.remaining_budget)}", icon="📈", accent="blue")
    with r4:
        render_kpi_card("Total Recommended Units", f"{result.total_units_purchased:,} units", f"Storage Footprint: {result.total_storage_used:.1f} / {result.storage_capacity:.1f}", icon="📦", accent="cyan")

    st.markdown("<div style='height: 0.85rem;'></div>", unsafe_allow_html=True)

    # Optimization Visualizations
    col_viz_left, col_viz_right = st.columns(2)
    rep_df = result.results_df

    with col_viz_left:
        # Recommended purchase quantity by product
        purchased_only = rep_df[rep_df["recommended_purchase_qty"] > 0].sort_values("recommended_purchase_qty", ascending=True)
        if not purchased_only.empty:
            fig_q = go.Figure(
                go.Bar(
                    x=purchased_only["recommended_purchase_qty"],
                    y=purchased_only["product_name"],
                    orientation="h",
                    marker_color=SECONDARY_BLUE,
                    text=purchased_only["recommended_purchase_qty"],
                    textposition="outside",
                    hovertemplate="<b>%{y}</b><br>Recommended Units: %{x}<extra></extra>",
                )
            )
            fig_q.update_layout(**base_chart_layout("Recommended Purchase Quantities by Product (x<sub>i</sub>*)"))
            st.plotly_chart(fig_q, width="stretch")
        else:
            st.info("Recommended purchase quantity is 0 for all products under the current constraints.")

    with col_viz_right:
        # Resource Utilization
        fig_gauges = go.Figure()
        fig_gauges.add_trace(
            go.Bar(
                name="Utilized (%)",
                y=["Purchasing Budget", "Storage Capacity"],
                x=[result.budget_utilization_pct, result.storage_utilization_pct],
                orientation="h",
                marker_color=SUCCESS_EMERALD,
                text=[f"{result.budget_utilization_pct:.1f}%", f"{result.storage_utilization_pct:.1f}%"],
                textposition="inside",
            )
        )
        fig_gauges.add_trace(
            go.Bar(
                name="Available (%)",
                y=["Purchasing Budget", "Storage Capacity"],
                x=[max(0.0, 100.0 - result.budget_utilization_pct), max(0.0, 100.0 - result.storage_utilization_pct)],
                orientation="h",
                marker_color="#E2E8F0",
                text=[f"{max(0.0, 100.0 - result.budget_utilization_pct):.1f}%", f"{max(0.0, 100.0 - result.storage_utilization_pct):.1f}%"],
                textposition="inside",
                textfont={"color": "#334155"},
            )
        )
        fig_gauges.update_layout(**base_chart_layout("Constraint Resource Utilization (%)"), barmode="stack")
        fig_gauges.update_xaxes(range=[0, 100])
        st.plotly_chart(fig_gauges, width="stretch")

    # Product-Wise Recommendation Table
    render_section_header("Purchasing Plan (Product-Wise Breakdown)", "Mathematically optimal integer procurement plan")
    p_view = rep_df[
        [
            "product_id",
            "product_name",
            "category",
            "purchase_cost",
            "selling_price",
            "unit_profit",
            "current_stock",
            "remaining_demand",
            "recommended_purchase_qty",
            "total_investment",
            "expected_revenue",
            "expected_profit",
        ]
    ].copy()
    p_view.columns = [
        "SKU",
        "Product Name",
        "Category",
        "Cost (₹)",
        "Price (₹)",
        "Unit Profit (₹)",
        "Current Stock",
        "Remaining Demand",
        "Recommended Purchase",
        "Total Investment (₹)",
        "Expected Revenue (₹)",
        "Expected Profit (₹)",
    ]
    p_view["Cost (₹)"] = p_view["Cost (₹)"].apply(lambda v: format_inr(v))
    p_view["Price (₹)"] = p_view["Price (₹)"].apply(lambda v: format_inr(v))
    p_view["Unit Profit (₹)"] = p_view["Unit Profit (₹)"].apply(lambda v: format_inr(v))
    p_view["Total Investment (₹)"] = p_view["Total Investment (₹)"].apply(lambda v: format_inr(v))
    p_view["Expected Revenue (₹)"] = p_view["Expected Revenue (₹)"].apply(lambda v: format_inr(v))
    p_view["Expected Profit (₹)"] = p_view["Expected Profit (₹)"].apply(lambda v: format_inr(v))

    st.dataframe(p_view, width="stretch", hide_index=True)

    # Final Actions: Save Scenario & Apply to Inventory
    st.markdown('<div class="saas-card">', unsafe_allow_html=True)
    st.markdown('<div class="saas-card-header">Scenario Actions &amp; Warehouse Fulfillment</div>', unsafe_allow_html=True)
    c_act1, c_act2 = st.columns(2)

    with c_act1:
        st.markdown("##### 💾 Save Run to History")
        run_name_inp = st.text_input("Run Label", value=f"Run_{datetime.now().strftime('%d%b_%H%M')}")
        if st.button("Save Scenario to History", type="primary"):
            r_id = db.save_optimization_run(
                run_name=run_name_inp,
                budget=result.budget,
                storage_capacity=result.storage_capacity,
                selected_categories=result.selected_categories,
                total_products_considered=result.total_products_considered,
                status=result.status,
                total_profit=result.total_profit,
                total_cost=result.total_cost,
                expected_revenue=result.expected_revenue,
                remaining_budget=result.remaining_budget,
                total_storage_used=result.total_storage_used,
                remaining_storage=result.remaining_storage,
                budget_utilization_pct=result.budget_utilization_pct,
                storage_utilization_pct=result.storage_utilization_pct,
                results_df=result.results_df,
            )
            st.session_state["saved_run_id"] = r_id
            st.success(f"Scenario saved as Run #{r_id} ({run_name_inp})!")

    with c_act2:
        st.markdown("##### 📥 Apply Recommended Purchases to Inventory")
        saved_id = st.session_state.get("saved_run_id")
        if not saved_id:
            st.caption("Please save the run on the left before committing to warehouse stock.")
        else:
            confirm_apply = st.checkbox(
                f"Confirm addition of +{result.total_units_purchased:,} recommended units from Run #{saved_id} into current inventory.",
                key="saas_confirm_apply",
            )
            if st.button("Apply Recommended Purchases", type="primary", disabled=not confirm_apply):
                ok, msg = db.apply_optimization_plan(saved_id)
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)
    st.markdown("</div>", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# PAGE 6: Mathematical Model
# ---------------------------------------------------------------------------
def render_mathematical_calculations() -> None:
    products_df = db.get_all_products()
    budget = db.get_setting("available_budget", 150000.0)
    storage_capacity = db.get_setting("storage_capacity", 250.0)

    render_topbar("Mathematical Model", "OPTIMIZATION", product_count=len(products_df))
    render_page_header(
        "Interactive Mathematical Specification",
        "Algorithmic formulation of the Integer Linear Program with live numerical substitutions from the active optimization solution.",
    )

    if products_df.empty:
        render_empty_state()
        return

    result: opt.OptimizationResult = st.session_state.get("active_opt_result")
    if result is None or not result.success:
        result = opt.solve_purchasing_lpp(products_df, budget, storage_capacity)

    # SaaS Model Spec Cards
    st.markdown("### Algorithmic Architecture Cards")
    c1, c2 = st.columns(2)

    with c1:
        st.markdown(
            f"""
            <div class="math-spec-card">
                <div class="math-spec-header">
                    <span>1. Decision Variables</span>
                    <span class="saas-badge optimal">x<sub>i</sub> ∈ ℤ<sub>≥0</sub></span>
                </div>
                <div style="font-size: 0.88rem; color: #334155;">
                    Let <code>x<sub>i</sub></code> denote the non-negative integer quantity of additional units to purchase for product <code>i</code>.
                </div>
            </div>
            <div class="math-spec-card">
                <div class="math-spec-header">
                    <span>2. Objective Function</span>
                    <span class="saas-badge optimal">Maximize Z</span>
                </div>
                <div style="font-size: 0.88rem; color: #334155;">
                    Maximize total profit across all catalog items:
                    <br><code>Z = Σ (Selling Price<sub>i</sub> − Purchase Cost<sub>i</sub>) × x<sub>i</sub></code>
                </div>
            </div>
            <div class="math-spec-card">
                <div class="math-spec-header">
                    <span>3. Purchasing Budget Constraint</span>
                    <span class="saas-badge optimal">Capital Cap</span>
                </div>
                <div style="font-size: 0.88rem; color: #334155;">
                    Total procurement spend cannot exceed available budget <code>B</code>:
                    <br><code>Σ Purchase Cost<sub>i</sub> × x<sub>i</sub> ≤ {format_inr(result.budget)}</code>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with c2:
        st.markdown(
            f"""
            <div class="math-spec-card">
                <div class="math-spec-header">
                    <span>4. Storage Capacity Constraint</span>
                    <span class="saas-badge optimal">Footprint Cap</span>
                </div>
                <div style="font-size: 0.88rem; color: #334155;">
                    Total warehouse footprint cannot exceed storage capacity <code>S</code>:
                    <br><code>Σ Storage Footprint<sub>i</sub> × x<sub>i</sub> ≤ {result.storage_capacity:,.2f} units</code>
                </div>
            </div>
            <div class="math-spec-card">
                <div class="math-spec-header">
                    <span>5. Demand Ceiling Constraints</span>
                    <span class="saas-badge optimal">Non-Exceedance</span>
                </div>
                <div style="font-size: 0.88rem; color: #334155;">
                    Purchases must not exceed unfulfilled market demand:
                    <br><code>0 ≤ x<sub>i</sub> ≤ max(0, Max Demand<sub>i</sub> − Current Stock<sub>i</sub>)</code>
                </div>
            </div>
            <div class="math-spec-card">
                <div class="math-spec-header">
                    <span>6. Integrality Restriction</span>
                    <span class="saas-badge optimal">Discrete Whole Units</span>
                </div>
                <div style="font-size: 0.88rem; color: #334155;">
                    Units are discrete physical items:
                    <br><code>x<sub>1</sub>, x<sub>2</sub>, ..., x<sub>n</sub> ∈ {{0, 1, 2, ...}}</code>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Live Numerical Substitution Walkthrough
    render_section_header("Live Numerical Substitutions", "Actual numbers evaluated by the CBC solver for the current solution")

    tab_glob, tab_sku = st.tabs(["📊 Global Formulation Proof", "🔍 Product Arithmetic Proofs"])

    with tab_glob:
        st.markdown("##### Formulated Objective Function")
        st.latex(result.objective_latex)

        st.markdown("##### Formulated System Constraints")
        for cl in result.constraints_latex:
            st.latex(cl)

        st.markdown("##### Balance Equations")
        st.markdown(
            f"""
            - **Procurement Investment:** `Investment = Σ c_i · x_i* = {format_inr(result.total_cost)}`
            - **Expected Revenue:** `Revenue = Σ r_i · x_i* = {format_inr(result.expected_revenue)}`
            - **Net Optimized Profit:** `Z* = Revenue − Investment = {format_inr(result.expected_revenue)} − {format_inr(result.total_cost)} = {format_inr(result.total_profit)}`
            - **Budget Balance:** `B − Investment = {format_inr(result.budget)} − {format_inr(result.total_cost)} = {format_inr(result.remaining_budget)}`
            - **Storage Balance:** `S − Storage Used = {result.storage_capacity:.2f} − {result.total_storage_used:.2f} = {result.remaining_storage:.2f} units`
            """
        )

    with tab_sku:
        filter_prod = st.selectbox(
            "Select SKU to Inspect Arithmetic Steps",
            ["Show All SKUs"] + [f"{c['product_id']} – {c['product_name']}" for c in result.step_by_step_calculations],
        )

        calcs = (
            result.step_by_step_calculations
            if filter_prod == "Show All SKUs"
            else [c for c in result.step_by_step_calculations if f"{c['product_id']} – {c['product_name']}" == filter_prod]
        )

        for calc in calcs:
            st.markdown(
                f"""
                <div style="background: #FFFFFF; border: 1px solid {BORDER_COLOR}; border-radius: 12px; padding: 1.15rem 1.35rem; margin-bottom: 0.85rem; box-shadow: 0 1px 3px rgba(15, 23, 42, 0.02);">
                    <div style="font-weight: 800; color: {PRIMARY_NAVY}; font-size: 1rem; margin-bottom: 0.35rem;">
                        {calc['product_id']} – {calc['product_name']} <span class="saas-badge category">{calc['category']}</span> &nbsp; Variable: <code>{calc['var_label']}</code>
                    </div>
                    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 0.5rem; font-size: 0.86rem; color: #334155; margin-top: 0.5rem;">
                        <div>• <b>Unit Profit:</b> <code>{calc['calc_profit']}</code></div>
                        <div>• <b>Profit Margin:</b> <code>{calc['calc_margin']}</code></div>
                        <div>• <b>Remaining Demand:</b> <code>{calc['calc_demand']}</code></div>
                        <div>• <b>Recommended Purchase:</b> <b style="color: {SECONDARY_BLUE};">{calc['recommended_purchase_qty']} units</b></div>
                        <div>• <b>Total Investment:</b> <code>{calc['calc_investment']}</code></div>
                        <div>• <b>Expected Revenue:</b> <code>{calc['calc_revenue']}</code></div>
                        <div>• <b>Expected Profit:</b> <b style="color: {SUCCESS_EMERALD};">{calc['calc_item_profit']}</b></div>
                        <div>• <b>Storage Footprint:</b> <code>{calc['calc_storage']}</code></div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )


# ---------------------------------------------------------------------------
# PAGE 7: Optimization History
# ---------------------------------------------------------------------------
def render_optimization_history() -> None:
    products_df = db.get_all_products()
    render_topbar("Optimization History", "OPTIMIZATION", product_count=len(products_df))
    render_page_header(
        "Historical Scenarios & Differential Auditing",
        "Browse saved Integer Linear Programming runs and perform side-by-side scenario comparisons.",
    )

    runs_df = db.get_optimization_runs(limit=50)
    if runs_df.empty:
        st.info("No saved optimization runs found. Execute an optimization in LPP Optimization to save a scenario.")
        return

    tab_runs, tab_compare = st.tabs(["📋 Historical Runs", "⚖️ Scenario Comparison"])

    with tab_runs:
        disp_runs = runs_df[
            [
                "id",
                "created_at",
                "run_name",
                "budget",
                "storage_capacity",
                "total_profit",
                "total_cost",
                "expected_revenue",
                "budget_utilization_pct",
                "is_applied",
            ]
        ].copy()
        disp_runs.columns = [
            "Run ID",
            "Timestamp",
            "Run Name",
            "Budget (₹)",
            "Storage",
            "Max Profit (₹)",
            "Investment (₹)",
            "Revenue (₹)",
            "Budget Used (%)",
            "Applied to Stock",
        ]
        disp_runs["Budget (₹)"] = disp_runs["Budget (₹)"].apply(lambda v: format_inr(v))
        disp_runs["Max Profit (₹)"] = disp_runs["Max Profit (₹)"].apply(lambda v: format_inr(v))
        disp_runs["Investment (₹)"] = disp_runs["Investment (₹)"].apply(lambda v: format_inr(v))
        disp_runs["Revenue (₹)"] = disp_runs["Revenue (₹)"].apply(lambda v: format_inr(v))
        disp_runs["Budget Used (%)"] = disp_runs["Budget Used (%)"].apply(lambda v: f"{v:.1f}%")
        disp_runs["Applied to Stock"] = disp_runs["Applied to Stock"].apply(lambda a: "✅ Yes" if a == 1 else "No")

        st.dataframe(disp_runs, width="stretch", hide_index=True)

        st.markdown("##### Inspect Run Details")
        run_choices = {f"Run #{r['id']} – {r['run_name']} ({r['created_at'][:16]})": r["id"] for _, r in runs_df.iterrows()}
        selected_run = st.selectbox("Select Run", list(run_choices.keys()))
        det = db.get_optimization_run_details(run_choices[selected_run])

        if det:
            st.dataframe(det["results_df"], width="stretch", hide_index=True)
            if st.button(f"Delete Run #{run_choices[selected_run]}"):
                ok, msg = db.delete_optimization_run(run_choices[selected_run])
                if ok:
                    st.success(msg)
                    st.rerun()

    with tab_compare:
        if len(runs_df) < 2:
            st.info("At least two saved optimization runs are required to perform a scenario comparison.")
        else:
            c1, c2 = st.columns(2)
            run_opts = {f"Run #{r['id']} – {r['run_name']}": r["id"] for _, r in runs_df.iterrows()}
            with c1:
                run_a_id = run_opts[st.selectbox("Scenario A (Baseline)", list(run_opts.keys()), index=0)]
            with c2:
                run_b_id = run_opts[st.selectbox("Scenario B (Comparison)", list(run_opts.keys()), index=1 if len(run_opts) > 1 else 0)]

            det_a = db.get_optimization_run_details(run_a_id)
            det_b = db.get_optimization_run_details(run_b_id)

            if det_a and det_b:
                comp_data = [
                    {"Metric": "Purchasing Budget (₹)", "Scenario A": format_inr(det_a["budget"]), "Scenario B": format_inr(det_b["budget"])},
                    {"Metric": "Storage Footprint Limit", "Scenario A": f"{det_a['storage_capacity']:.1f}", "Scenario B": f"{det_b['storage_capacity']:.1f}"},
                    {"Metric": "Procurement Investment (₹)", "Scenario A": format_inr(det_a["total_cost"]), "Scenario B": format_inr(det_b["total_cost"])},
                    {"Metric": "Expected Revenue (₹)", "Scenario A": format_inr(det_a["expected_revenue"]), "Scenario B": format_inr(det_b["expected_revenue"])},
                    {"Metric": "Maximum Expected Profit (₹)", "Scenario A": format_inr(det_a["total_profit"]), "Scenario B": format_inr(det_b["total_profit"])},
                    {"Metric": "Budget Utilization (%)", "Scenario A": f"{det_a['budget_utilization_pct']:.1f}%", "Scenario B": f"{det_b['budget_utilization_pct']:.1f}%"},
                ]
                st.table(pd.DataFrame(comp_data))

                # Product quantities comparison chart
                df_a = det_a["results_df"][["product_name", "recommended_purchase_qty"]].rename(columns={"recommended_purchase_qty": f"Run #{run_a_id}"})
                df_b = det_b["results_df"][["product_name", "recommended_purchase_qty"]].rename(columns={"recommended_purchase_qty": f"Run #{run_b_id}"})
                merged = pd.merge(df_a, df_b, on="product_name", how="outer").fillna(0)

                fig_c = go.Figure()
                fig_c.add_trace(go.Bar(name=f"Run #{run_a_id}", x=merged["product_name"], y=merged[f"Run #{run_a_id}"], marker_color=PRIMARY_NAVY))
                fig_c.add_trace(go.Bar(name=f"Run #{run_b_id}", x=merged["product_name"], y=merged[f"Run #{run_b_id}"], marker_color=SECONDARY_BLUE))
                fig_c.update_layout(**base_chart_layout("Purchasing Quantities Comparison (Units)"), barmode="group")
                fig_c.update_xaxes(tickangle=-25)
                st.plotly_chart(fig_c, width="stretch")


# ---------------------------------------------------------------------------
# PAGE 8: Reports & Analytics
# ---------------------------------------------------------------------------
def render_reports_and_analytics() -> None:
    products_df = db.get_all_products()
    render_topbar("Reports & Analytics", "ANALYTICS", product_count=len(products_df))
    render_page_header(
        "Executive Procurement Reports & Analytics",
        "Interactive Plotly visualizations, profit contribution analysis, and multi-format CSV / Excel exports in Indian Rupees (₹).",
    )

    if products_df.empty:
        render_empty_state()
        return

    budget = db.get_setting("available_budget", 150000.0)
    storage_capacity = db.get_setting("storage_capacity", 250.0)

    result: opt.OptimizationResult = st.session_state.get("active_opt_result")
    if result is None or not result.success:
        result = opt.solve_purchasing_lpp(products_df, budget, storage_capacity)

    rep_df = result.results_df

    render_section_header("Visual Performance Dashboards")
    c1, c2 = st.columns(2)
    with c1:
        # Profit contribution by product
        sorted_p = rep_df[rep_df["expected_profit"] > 0].sort_values("expected_profit", ascending=True)
        if not sorted_p.empty:
            fig_p = go.Figure(
                go.Bar(
                    x=sorted_p["expected_profit"],
                    y=sorted_p["product_name"],
                    orientation="h",
                    marker_color=SUCCESS_EMERALD,
                    text=[format_inr(v) for v in sorted_p["expected_profit"]],
                    textposition="outside",
                    hovertemplate="<b>%{y}</b><br>Profit Contribution: %{text}<extra></extra>",
                )
            )
            fig_p.update_layout(**base_chart_layout("Net Profit Contribution by Product (₹)"))
            st.plotly_chart(fig_p, width="stretch")
        else:
            st.info("No positive profit allocations under current constraints.")

    with c2:
        # Recommended Qty vs Remaining Demand
        fig_dem = go.Figure()
        fig_dem.add_trace(go.Bar(name="Recommended Purchase", x=rep_df["product_name"], y=rep_df["recommended_purchase_qty"], marker_color=SECONDARY_BLUE))
        fig_dem.add_trace(go.Bar(name="Remaining Demand Limit", x=rep_df["product_name"], y=rep_df["remaining_demand"], marker_color=LIGHT_BLUE))
        fig_dem.update_layout(**base_chart_layout("Purchase Recommendation vs Unfulfilled Demand Limit"), barmode="group")
        fig_dem.update_xaxes(tickangle=-25)
        st.plotly_chart(fig_dem, width="stretch")

    # Tabular Report & Downloads
    render_section_header("Detailed Product Purchasing Report")
    st.dataframe(rep_df, width="stretch", hide_index=True)

    c_d1, c_d2 = st.columns(2)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    with c_d1:
        st.download_button(
            "📥 Download Analytical Report (CSV)",
            data=rep_df.to_csv(index=False).encode("utf-8"),
            file_name=f"smartstock_report_{timestamp}.csv",
            mime="text/csv",
            type="primary",
            width="stretch",
        )
    with c_d2:
        xlsx_buf = io.BytesIO()
        with pd.ExcelWriter(xlsx_buf, engine="openpyxl") as writer:
            rep_df.to_excel(writer, sheet_name="Purchasing_Report", index=False)
            products_df.to_excel(writer, sheet_name="Catalog_Inventory", index=False)
        st.download_button(
            "📥 Download Analytical Report (Excel .xlsx)",
            data=xlsx_buf.getvalue(),
            file_name=f"smartstock_report_{timestamp}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            width="stretch",
        )


# ---------------------------------------------------------------------------
# PAGE 9: Database Explorer
# ---------------------------------------------------------------------------
def render_database_explorer() -> None:
    products_df = db.get_all_products()
    render_topbar("Database Explorer", "ANALYTICS", product_count=len(products_df))
    render_page_header(
        "SQLite Database Inspector & Maintenance",
        "Inspect raw relational tables, schemas, data types, and record counts. Export tables directly to CSV or Excel.",
    )

    stats = db.get_table_statistics()
    st.dataframe(pd.DataFrame(stats)[["Table Name", "Record Count", "Column Count", "Description"]], width="stretch", hide_index=True)

    st.markdown("---")
    c1, c2 = st.columns([1.5, 2.5])
    with c1:
        selected_tbl = st.selectbox("Inspect SQLite Table", [t["Table Name"] for t in stats])
    with c2:
        filter_text = st.text_input("Filter Records", placeholder="Search keywords...")

    data = db.query_table(selected_tbl, search=filter_text, limit=300)
    st.caption(f"Displaying **{len(data)}** records from table **`{selected_tbl}`**.")
    st.dataframe(data, width="stretch", hide_index=True)

    c_dl1, c_dl2 = st.columns(2)
    with c_dl1:
        if not data.empty:
            st.download_button(
                f"Download `{selected_tbl}` as CSV",
                data=data.to_csv(index=False).encode(),
                file_name=f"{selected_tbl}.csv",
                mime="text/csv",
                width="stretch",
            )
    with c_dl2:
        if not data.empty:
            buf = io.BytesIO()
            with pd.ExcelWriter(buf, engine="openpyxl") as writer:
                data.to_excel(writer, sheet_name=selected_tbl, index=False)
            st.download_button(
                f"Download `{selected_tbl}` as Excel",
                data=buf.getvalue(),
                file_name=f"{selected_tbl}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                width="stretch",
            )

    st.markdown("---")
    with st.expander("⚠️ Database Reset & Maintenance"):
        st.markdown("Wipe all product records, inventory movements, and optimization runs for clean demonstration.")
        confirm = st.checkbox("Confirm database reset", key="db_wipe_chk")
        if st.button("Wipe Product Database", type="primary", disabled=not confirm):
            ok, msg = db.clear_all_products()
            if ok:
                st.session_state.pop("active_opt_result", None)
                st.success(msg)
                st.rerun()


# ---------------------------------------------------------------------------
# PAGE 10: OR Theory
# ---------------------------------------------------------------------------
def render_or_theory() -> None:
    products_df = db.get_all_products()
    render_topbar("OR Theory", "INFORMATION", product_count=len(products_df))
    render_page_header(
        "Operations Research & Mathematical Foundations",
        "Foundational principles of Linear Programming, Integer Linear Programming (ILP), Branch-and-Cut algorithms, and discrete inventory optimization.",
    )

    st.markdown(
        f"""
        <div class="saas-card">
            <div class="saas-card-header">1. Introduction to Operations Research &amp; Management Science</div>
            <div style="font-size: 0.92rem; color: #334155; line-height: 1.6;">
                <b>Operations Research (OR)</b> is the scientific discipline of applying advanced mathematical modeling, statistical analysis, and algorithmic optimization to complex organizational decision-making. In supply chain and inventory management, OR models balance finite capital and physical space against stochastic market demands.
            </div>
        </div>

        <div class="saas-card">
            <div class="saas-card-header">2. The Canonical Linear Programming Problem (LPP)</div>
            <div style="font-size: 0.92rem; color: #334155; line-height: 1.6;">
                Linear Programming models an objective function and linear constraint relationships:
                <br><br>
                <code>Maximize Z = cᵀx &nbsp; subject to: &nbsp; Ax ≤ b, &nbsp; x ≥ 0</code>
                <br><br>
                Where <code>x</code> represents the vector of decision variables, <code>c</code> represents objective coefficients (unit profit), <code>A</code> is the technological matrix (costs, space), and <code>b</code> is the vector of resource limits (budget, warehouse capacity).
            </div>
        </div>

        <div class="saas-card">
            <div class="saas-card-header">3. Why Integer Linear Programming (ILP) is Mandatory for Inventory</div>
            <div style="font-size: 0.92rem; color: #334155; line-height: 1.6;">
                In standard continuous LP, decision variables can take fractional values (e.g. <code>x₁ = 14.73</code> bags of rice). In physical retail, products are discrete units.
                <br><br>
                <b>Why not just round?</b>
                <br>
                • Rounding up can violate budget or warehouse constraints (infeasible).<br>
                • Rounding down sacrifices optimal profit (sub-optimal).<br>
                • SmartStock OR enforces <code>xᵢ ∈ ℤ<sub>≥0</sub></code> and solves via COIN-OR CBC using <b>Branch-and-Bound with Gomory Cutting Planes</b> to guarantee mathematical optimality.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# PAGE 11: About Project
# ---------------------------------------------------------------------------
def render_about_project() -> None:
    products_df = db.get_all_products()
    render_topbar("About Project", "INFORMATION", product_count=len(products_df))
    render_page_header(
        "Academic Project Profile & Faculty Demonstration Guide",
        "Master of Computer Applications (MCA) Operations Research Project — SmartStock OR.",
    )

    st.markdown(
        f"""
        <div class="saas-card">
            <div class="saas-card-header">Academic Profile</div>
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 0.75rem; font-size: 0.88rem; color: #334155;">
                <div>• <b>Project Name:</b> SmartStock OR</div>
                <div>• <b>Subject:</b> Introduction to Operations Research</div>
                <div>• <b>Optimization Paradigm:</b> Integer Linear Programming (ILP)</div>
                <div>• <b>Solver:</b> COIN-OR CBC (via PuLP)</div>
                <div>• <b>Database:</b> SQLite 3 (Permanent Storage)</div>
                <div>• <b>Currency:</b> Indian Rupees (INR - ₹)</div>
            </div>
        </div>

        <div class="saas-card">
            <div class="saas-card-header">Faculty Live Demonstration Script (Step-by-Step)</div>
            <div style="font-size: 0.9rem; color: #334155; line-height: 1.65;">
                <b>STEP 01 – Executive Dashboard:</b> Showcase real-time KPIs, inventory valuation in ₹, and category breakdown.<br>
                <b>STEP 02 – Dataset Import:</b> Inspect <code>SmartStock_OR_Indian_Inventory_Dataset.xlsx</code>, review validation checks, and demonstrate duplicate protection.<br>
                <b>STEP 03 – Product Management:</b> Demonstrate product specifications, live profit margin calculations, and search/filtering.<br>
                <b>STEP 04 – Inventory Management:</b> Review physical stock vs unfulfilled remaining demand.<br>
                <b>STEP 05 – LPP Optimization:</b> Input budget (e.g., ₹1,50,000) and storage capacity (e.g., 250 units); click <b>⚡ RUN OPTIMIZATION</b>.<br>
                <b>STEP 06 – Solution Results:</b> Review optimal integer purchasing recommendations (x<sub>i</sub>*), maximum profit (Z*), and budget/storage utilization.<br>
                <b>STEP 07 – Mathematical Model:</b> Explain how the objective function and constraint equations produced the exact solution with numerical substitutions.<br>
                <b>STEP 08 – Warehouse Fulfillment:</b> Apply the recommended purchasing plan to current stock with single-execution protection.<br>
                <b>STEP 09 – Optimization History:</b> Compare two scenarios side-by-side with differential analytics.<br>
                <b>STEP 10 – Analytics &amp; Reports:</b> Export comprehensive reports in CSV and Excel.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Main Application Shell & Navigation
# ---------------------------------------------------------------------------
def main() -> None:
    db.init_db()
    inject_custom_css()

    if "nav_page" not in st.session_state:
        st.session_state["nav_page"] = "Dashboard"

    if "nav_collapsed" not in st.session_state:
        st.session_state["nav_collapsed"] = False

    # Scroll to top upon page navigation
    if st.session_state.get("scroll_to_top", False):
        reset_page_scroll()
        st.session_state["scroll_to_top"] = False

    # Define Navigation Structure
    NAV_SECTIONS = [
        ("OVERVIEW", "Dashboard", "📊 Dashboard"),
        ("INVENTORY", "Products", "📦 Products"),
        ("INVENTORY", "Inventory Management", "📋 Inventory Management"),
        ("INVENTORY", "Dataset Import", "📥 Dataset Import"),
        ("OPTIMIZATION", "LPP Optimization", "⚡ LPP Optimization"),
        ("OPTIMIZATION", "Mathematical Model", "📐 Mathematical Model"),
        ("OPTIMIZATION", "Optimization History", "📜 Optimization History"),
        ("ANALYTICS", "Reports & Analytics", "📈 Reports & Analytics"),
        ("ANALYTICS", "Database Explorer", "🗄️ Database Explorer"),
        ("INFORMATION", "OR Theory", "🧠 OR Theory"),
        ("INFORMATION", "About Project", "ℹ️ About Project"),
    ]

    label_to_page = {item[2]: item[1] for item in NAV_SECTIONS}
    page_to_label = {item[1]: item[2] for item in NAV_SECTIONS}

    with st.sidebar:
        is_collapsed = st.session_state["nav_collapsed"]

        # Compact Header: Brand Badge + Hamburger / Drawer Toggle
        col_brand, col_btn = st.columns([3.2, 1.1])
        with col_brand:
            st.markdown(
                f"""
                <div class="saas-brand">
                    <div class="saas-brand-logo">⚡</div>
                    <div class="saas-brand-text">
                        <span class="saas-brand-name">SmartStock OR</span>
                        <span class="saas-brand-tag">Inventory Intelligence</span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with col_btn:
            toggle_sym = "✕" if not is_collapsed else "☰"
            toggle_tip = "Collapse navigation" if not is_collapsed else "Expand navigation menu"
            if st.button(toggle_sym, key="sidebar_hamburger_btn", help=toggle_tip):
                st.session_state["nav_collapsed"] = not is_collapsed
                st.rerun()

        curr_page = st.session_state["nav_page"]
        curr_label = page_to_label.get(curr_page, "📊 Dashboard")
        all_labels = [item[2] for item in NAV_SECTIONS]
        try:
            curr_idx = all_labels.index(curr_label)
        except ValueError:
            curr_idx = 0

        # Active view badge indicator
        st.markdown(
            f"""
            <div class="sidebar-active-badge">
                <span class="indicator"></span>
                <span>Active: <b>{curr_label}</b></span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if is_collapsed:
            # Minimal navigation mode: Quick Switcher Selectbox
            st.caption("Quick Navigation")
            selected_label = st.selectbox(
                "Quick Navigation",
                options=all_labels,
                index=curr_idx,
                label_visibility="collapsed",
            )
            if selected_label != curr_label:
                navigate_to(label_to_page[selected_label])

            if st.button("📂 Expand Menu Drawer", key="btn_expand_drawer", use_container_width=True):
                st.session_state["nav_collapsed"] = False
                st.rerun()

            st.markdown("---")
            # Compact Status
            prods_count = len(db.get_all_products())
            b_val = db.get_setting("available_budget", 150000.0)
            st.markdown(
                f"""
                <div style="background: #F8FAFC; border: 1px solid {BORDER_COLOR}; border-radius: 8px; padding: 0.6rem; font-size: 0.72rem; color: #475569;">
                    <div>• <b>Catalog:</b> {prods_count} SKUs</div>
                    <div>• <b>Budget:</b> {format_inr(b_val)}</div>
                    <div>• <b>Engine:</b> PuLP / CBC</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            # Full navigation drawer
            selected_label = st.radio(
                "Navigation Menu",
                options=all_labels,
                index=curr_idx,
                label_visibility="collapsed",
            )
            if selected_label != curr_label:
                navigate_to(label_to_page[selected_label])

            if st.button("✕ Collapse Navigation", key="btn_collapse_drawer", use_container_width=True):
                st.session_state["nav_collapsed"] = True
                st.rerun()

            st.markdown("---")
            # Full System Health Footer
            prods_count = len(db.get_all_products())
            b_val = db.get_setting("available_budget", 150000.0)
            s_val = db.get_setting("storage_capacity", 250.0)

            st.markdown(
                f"""
                <div style="background: #F8FAFC; border: 1px solid {BORDER_COLOR}; border-radius: 10px; padding: 0.85rem; font-size: 0.76rem; color: #475569;">
                    <div style="font-weight: 700; color: {PRIMARY_NAVY}; margin-bottom: 0.4rem; text-transform: uppercase; letter-spacing: 0.04em;">System Status</div>
                    <div>• Catalog: <b>{prods_count} SKUs</b></div>
                    <div>• Active Budget: <b>{format_inr(b_val)}</b></div>
                    <div>• Storage Cap: <b>{s_val:.1f} units</b></div>
                    <div>• Engine: <b>PuLP / CBC MILP</b></div>
                    <div>• Currency: <b>INR (₹)</b></div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown("<div style='height: 0.5rem;'></div>", unsafe_allow_html=True)
        st.caption("SmartStock OR Enterprise v2.4 • Academic Edition")

    # Page Router
    active = st.session_state["nav_page"]
    if active == "Dashboard":
        render_dashboard()
    elif active == "Products":
        render_product_management()
    elif active == "Inventory Management":
        render_inventory_management()
    elif active == "Dataset Import":
        render_dataset_management()
    elif active == "LPP Optimization":
        render_lpp_optimization()
    elif active == "Mathematical Model":
        render_mathematical_calculations()
    elif active == "Optimization History":
        render_optimization_history()
    elif active == "Reports & Analytics":
        render_reports_and_analytics()
    elif active == "Database Explorer":
        render_database_explorer()
    elif active == "OR Theory":
        render_or_theory()
    elif active == "About Project":
        render_about_project()


if __name__ == "__main__":
    main()
