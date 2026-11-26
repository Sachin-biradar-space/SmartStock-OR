# SmartStock OR – Intelligent Inventory & Purchasing Optimization System Using Linear Programming

**SmartStock OR** is a premium, enterprise SaaS-style **Operations Research (OR)** inventory intelligence platform built with **Python, Streamlit, PuLP (COIN-OR CBC Solver), SQLite, Pandas, Plotly, and Openpyxl**.

Designed for executive business demonstrations and academic evaluation, SmartStock OR formulates and solves **Mixed-Integer Linear Programs (MILP)** to find the exact profit-maximizing procurement quantities under working capital (budget), warehouse storage capacity, and local demand limits. All pricing and financial metrics are denominated in **Indian Rupees (INR - ₹)** using the Indian numbering format (e.g., `₹1,50,000.00`).

---

## 1. Design System & SaaS Architecture

Inspired by modern enterprise analytics platforms like **Linear**, **Stripe**, and **Vercel**:

- **Color Palette:** Deep Navy (`#172554`), Royal Blue (`#2563EB`), Accent Cyan (`#06B6D4`), Page Surface (`#F5F7FB`), and Card White (`#FFFFFF`).
- **Cards & Surfaces:** Rounded corners (12–16px), subtle border strokes (`#E2E8F0`), and soft elevation shadows.
- **Top Navigation Bar:** Persistent shell header displaying page breadcrumbs, live SQLite connection status (pulse dot), catalog size, live date, and user role avatar pill.
- **Sidebar Organization:** Clean grouped navigation across 5 core sections:

```text
OVERVIEW
└── Dashboard

INVENTORY
├── Products
├── Inventory Management
└── Dataset Import

OPTIMIZATION
├── LPP Optimization
├── Mathematical Model
└── Optimization History

ANALYTICS
├── Reports & Analytics
└── Database Explorer

INFORMATION
├── OR Theory
└── About Project
```

---

## 2. Comprehensive Module Overview

### 1. Dashboard (The Star of the Platform)

- **Hero Welcome Banner:** Gradient accent banner with immediate call-to-action ("Run New Optimization →").
- **Hero KPI Cards:**
  1. **Total Products** (with category count context)
  2. **Total Inventory Value** (valued at purchase cost in ₹, with retail context)
  3. **Potential Optimization Profit** (live ILP solver value in ₹)
  4. **Low Stock Products** (items at or below safety stock threshold)
- **Analytics Visualizations:**
  - Inventory Distribution by Category (Plotly donut chart)
  - Catalog Stock Status (Plotly horizontal bar chart: Healthy vs. Low vs. Out of Stock)
- **Product Profitability Analysis:** Interactive Cost vs. Selling Price vs. Unit Profit chart with category filter.
- **Inventory Alerts & Attention Watchlist:** Colored status badges (`Healthy`, `Low Stock`, `Out of Stock`) and replenishment shortfalls.
- **Quick Action Tiles:** 5 interactive workflow triggers with one-click navigation.

### 2. Products

- Master product catalog table with real-time search, category filtering, and multi-field sorting.
- Drawers / dialogs for **Add Product** (with live profit margin calculation), **Edit Product**, and **Delete Product** (with confirmation safeguard).
- Product Details Inspector to review technical parameters of individual SKUs.

### 3. Dataset Import

- **Step-Based SaaS Workflow:**
  - **STEP 01 – Upload or Select Dataset:** One-click inspection of the official 25-product Excel benchmark (`SmartStock_OR_Indian_Inventory_Dataset.xlsx`) or custom Excel/CSV file uploader.
  - **STEP 02 – Preview & Validate:** Summary cards for total, valid, invalid, and duplicate records; preview valid data and examine invalid row reasons.
  - **STEP 03 – Confirm Import:** Option to skip or update duplicate SKUs, explicit confirmation checkbox, and commit to SQLite.
  - **STEP 04 – Summary & Audit History:** Log of past imports, 3-sheet Excel & CSV template downloads, and full database export.

### 4. Inventory Management

- **Key Conceptual Distinction:**
  - $\text{Current Stock}$: Physical units present in warehouse.
  - $\text{Remaining Demand}$: $\max(0, \text{Maximum Demand} - \text{Current Stock})$.
  - $\text{Recommended Purchase Quantity } (x_i^*)$: Additional units determined by ILP optimization.
- Low-stock and out-of-stock alert tables with shortfall calculations.
- Stock adjustment drawer (Add, Deduct, Set Exact with non-negative validation).
- Bulk editable stock table (`st.data_editor`) saving in one database transaction.
- Movement audit log tracking before/after counts, delta, and reference notes.

### 5. LPP Optimization (Integer Linear Programming)

- Page Title: **AI-Driven Inventory Optimization** (powered by the COIN-OR CBC MILP solver).
- Prominent configuration cards for **Purchasing Budget (₹)**, **Storage Capacity**, and **Category Scope**.
- Prominent gradient trigger: **`⚡ RUN OPTIMIZATION`**.
- Solver status validation (`Optimal`, `Infeasible`, `Unbounded`).
- 4 Result KPI cards: Maximum Expected Profit ($Z^*$), Recommended Purchase Cost, Expected Revenue, and Total Units Purchased.
- Visualizations: Recommended Purchase Quantities by Product and Budget/Storage Utilization Gauges.
- Product-wise purchasing recommendation table.
- Safe warehouse fulfillment action: Apply recommended purchases to current stock with confirmation and **duplicate-application protection**.

### 6. Mathematical Model

- Interactive algorithmic architecture cards for Decision Variables, Objective Function, Budget Constraint, Storage Constraint, Demand Ceilings, and Integrality.
- **Live Numerical Substitutions:** Real numbers from the active optimization run substituted into every equation.
- Product-level arithmetic cards demonstrating exact calculations:
  - $\text{Unit Profit} = \text{Selling Price} - \text{Purchase Cost}$
  - $\text{Profit Margin} = (\text{Unit Profit} / \text{Selling Price}) \times 100$
  - $\text{Remaining Demand} = \max(0, \text{Max Demand} - \text{Current Stock})$
  - $\text{Investment} = x_i^* \times \text{Purchase Cost}$
  - $\text{Expected Revenue} = x_i^* \times \text{Selling Price}$
  - $\text{Expected Profit} = x_i^* \times \text{Unit Profit}$

### 7. Optimization History

- Historical catalog of all saved optimization sessions.
- Detailed result viewer for past runs.
- **Side-by-Side Scenario Comparison Tool:** Compare metrics and product purchasing quantities across two runs with differential comparison tables and grouped Plotly bar charts.

### 8. Reports & Analytics

- Visual dashboards: Net profit contribution by product, purchase recommendation vs. unfulfilled demand limit, and constraint capacity utilization.
- Tabular report with one-click CSV and Excel (`.xlsx`) downloads.

### 9. Database Explorer

- Relational table viewer for `products`, `inventory_movements`, `optimization_runs`, `optimization_results`, `import_history`, and `settings`.
- Keyword filtering, row counting, schema inspection, and CSV/Excel downloads.
- Database reset tool for clean demonstration setups.

### 10. OR Theory

- Educational whitepaper covering Foundations of Operations Research, Canonical Linear Programming, Branch-and-Cut algorithms, and why **Integer Linear Programming (ILP)** is mandatory for physical discrete inventory.

### 11. About Project

- Academic MCA Project Profile, problem statement, objectives, tech stack, and system architecture diagram.
- **10-Step Faculty Live Demonstration Script** to guide presentation without internet dependency.

---

## 3. Mathematical Model Formulation

For a catalog of $n$ products ($i = 1, 2, \dots, n$):

### Decision Variables

$$x_i \in \mathbb{Z}_{\ge 0} \quad \text{(Integer number of additional units to purchase for product } i\text{)}$$

### Parameters

- $c_i$: Purchase cost per unit of product $i$ in Indian Rupees (₹)
- $r_i$: Selling price per unit of product $i$ in Indian Rupees (₹)
- $p_i = r_i - c_i$: Unit profit for product $i$ in Indian Rupees (₹)
- $s_i$: Storage footprint per unit of product $i$ (storage units)
- $D_i$: Maximum total market demand forecast for product $i$ (units)
- $I_i$: Current stock on hand for product $i$ (units)
- $d_i = \max(0, D_i - I_i)$: Remaining unfulfilled demand limit (units)
- $B$: Available purchasing budget in Indian Rupees (₹)
- $S$: Available warehouse storage capacity (storage units)

### Objective Function

$$\text{Maximize } Z = \sum_{i=1}^{n} p_i \cdot x_i$$

### Subject to Constraints

1. **Purchasing Budget Constraint:**
   $$\sum_{i=1}^{n} c_i \cdot x_i \le B$$

2. **Warehouse Storage Capacity Constraint:**
   $$\sum_{i=1}^{n} s_i \cdot x_i \le S$$

3. **Demand Non-Exceedance Constraints:**
   $$0 \le x_i \le d_i \quad \forall i \in \{1, 2, \dots, n\}$$

4. **Integrality Restrictions:**
   $$x_i \in \{0, 1, 2, \dots\} \quad \forall i \in \{1, 2, \dots, n\}$$

---

## 4. Installation & Execution

### Prerequisites

- Python 3.10+ (Tested on Python 3.11 and 3.14)

### Execution Commands

```powershell
# In Windows PowerShell:
.\.venv\Scripts\Activate.ps1
streamlit run app.py
```

```bash
# In Linux / macOS:
source .venv/bin/activate
streamlit run app.py
```

---

## 5. Faculty Live Demonstration Script (10 Steps)

1. **Step 01 – Executive Dashboard:** Show real-time KPI cards, inventory valuation in ₹, category distribution donut, and stock health overview.
2. **Step 02 – Dataset Import:** Inspect `SmartStock_OR_Indian_Inventory_Dataset.xlsx`, show the pre-import validation, zero invalid rows, and duplicate detection.
3. **Step 03 – Products:** Show master product table, search/filter, and live profit margin calculation.
4. **Step 04 – Inventory Management:** Explain physical stock on hand vs remaining unfulfilled demand.
5. **Step 05 – LPP Optimization:** Input budget (e.g., ₹1,50,000) and storage capacity (e.g., 250 units); click **`⚡ RUN OPTIMIZATION`**.
6. **Step 06 – Solution Results:** Highlight recommended purchasing quantities ($x_i^*$), maximum expected profit ($Z^*$), and resource utilization gauges.
7. **Step 07 – Mathematical Model:** Walk through the objective function and constraint equations with live numerical substitutions.
8. **Step 08 – Warehouse Fulfillment:** Click "Apply Recommended Purchases" to demonstrate transactional inventory updates and double-apply protection.
9. **Step 09 – Optimization History:** Compare two optimization scenarios side-by-side with differential analytics.
10. **Step 10 – Analytics & Reports:** Export complete analytical reports in CSV and Excel.
