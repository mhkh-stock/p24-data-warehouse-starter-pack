"""Build outputs/warehouse_health_SAMPLE.xlsx from the warehouse.

Sheets (every total is a live formula; only SUM / COUNT / division are
used, so no post-2007 functions — LibreOffice recalculates them cleanly):
  Health              — row counts per table, DQ test pass rate, money totals
                        (each money total is a formula pointing at the
                        TOTAL cell of its detail sheet)
  Sales by category   — one row per category, TOTAL row = SUM formulas, margin % = formula
  Inventory value     — one row per product, TOTAL row = SUM formulas
  Supplier spend      — one row per supplier, TOTAL row = SUM formulas, share % = formula

  Method              — definitions, so a reader can check every number

Every count, total-row position and Method-sheet figure is computed from
the warehouse, never typed from the sample — a client file with a
different number of categories, products or suppliers still gets Health
totals pointing at the real TOTAL rows.

Usage:  python3 src/build_workbook.py
"""
import json
import sqlite3
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "processed" / "warehouse.db"
OUT = ROOT / "outputs" / "warehouse_health_SAMPLE.xlsx"
TESTS_JSON = ROOT / "outputs" / "test_results.json"

TITLE_FILL = PatternFill("solid", fgColor="1F4E79")
TITLE_FONT = Font(bold=True, color="FFFFFF", size=12)
HDR_FILL = PatternFill("solid", fgColor="D9E2F3")
HDR_FONT = Font(bold=True)
TOTAL_FONT = Font(bold=True)
MONEY = '#,##0'
PCT = '0.00%'


def style_header(ws, row, ncols):
    for c in range(1, ncols + 1):
        cell = ws.cell(row=row, column=c)
        cell.fill = HDR_FILL
        cell.font = HDR_FONT


def total_row(ws, row, ncols, sum_cols, label="TOTAL"):
    ws.cell(row=row, column=1, value=label).font = TOTAL_FONT
    for col in sum_cols:
        letter = get_column_letter(col)
        ws.cell(row=row, column=col,
               value=f"=SUM({letter}2:{letter}{row - 1})").font = TOTAL_FONT


def money(cell):
    cell.number_format = MONEY


def main():
    for needed, hint in [(DB, "run python3 src/build_warehouse.py first"),
                         (TESTS_JSON, "run python3 src/run_tests.py first")]:
        if not needed.exists():
            print(f"{needed.name} not found — {hint}")
            sys.exit(1)
    conn = sqlite3.connect(DB)
    tests = json.loads(TESTS_JSON.read_text(encoding="utf-8"))

    # Detail rows first, so every TOTAL-row position below is computed
    # from the data instead of assuming the sample's row counts.
    cat_rows = conn.execute("""SELECT category, COUNT(*), SUM(qty),
        SUM(line_total_pkr), SUM(gross_profit_pkr)
        FROM int_sales_enriched GROUP BY category
        ORDER BY SUM(line_total_pkr) DESC""").fetchall()
    inv_rows = conn.execute("""SELECT product_code, product_name, category,
        purchased_qty, sold_qty, stock_qty, stock_value_pkr, stock_status
        FROM mart_inventory ORDER BY stock_value_pkr DESC""").fetchall()
    sup_rows = conn.execute("""SELECT supplier_name, po_lines, po_count,
        products_supplied, total_spend_pkr FROM mart_supplier_spend
        ORDER BY total_spend_pkr DESC""").fetchall()
    cat_total = 2 + len(cat_rows)
    inv_total = 2 + len(inv_rows)
    sup_total = 2 + len(sup_rows)
    first_day, last_day = conn.execute(
        "SELECT MIN(date_key), MAX(date_key) FROM dim_date").fetchone()
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
              "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    period = (f"{months[int(first_day[5:7]) - 1]}–"
              f"{months[int(last_day[5:7]) - 1]} {last_day[:4]}")
    wb = Workbook()

    # ---------- Health ----------
    ws = wb.active
    ws.title = "Health"
    ws["A1"] = "Khan Traders — Warehouse Health (SAMPLE)"
    ws["A1"].font = TITLE_FONT
    ws["A1"].fill = TITLE_FILL
    ws["A2"] = (f"{period} · SAMPLE demo data · every money total below is a "
                "live formula pointing at its detail sheet")
    ws["A3"] = "Table"
    ws["B3"] = "Rows"
    style_header(ws, 3, 2)
    counts = [
        ("raw_sales (as received)", "SELECT COUNT(*) FROM raw_sales"),
        ("raw_purchases (as received)", "SELECT COUNT(*) FROM raw_purchases"),
        ("raw_products (as received)", "SELECT COUNT(*) FROM raw_products"),
        ("stg_sales (clean sale lines)", "SELECT COUNT(*) FROM stg_sales"),
        ("stg_purchases (clean PO lines)", "SELECT COUNT(*) FROM stg_purchases"),
        ("stg_products (clean products)", "SELECT COUNT(*) FROM stg_products"),
        ("fact_sales", "SELECT COUNT(*) FROM fact_sales"),
        ("fact_purchases", "SELECT COUNT(*) FROM fact_purchases"),
        ("dim_product", "SELECT COUNT(*) FROM dim_product"),
        ("dim_customer", "SELECT COUNT(*) FROM dim_customer"),
        ("dim_supplier", "SELECT COUNT(*) FROM dim_supplier"),
        ("dim_date (days)", "SELECT COUNT(*) FROM dim_date"),
    ]
    r = 4
    for label, q in counts:
        ws.cell(row=r, column=1, value=label)
        ws.cell(row=r, column=2, value=conn.execute(q).fetchone()[0])
        r += 1
    r += 1  # blank
    ws.cell(row=r, column=1, value="Data-quality tests passed").font = TOTAL_FONT
    ws.cell(row=r, column=2, value=tests["passed"])
    pass_row = r
    r += 1
    ws.cell(row=r, column=1, value="Data-quality tests run").font = TOTAL_FONT
    ws.cell(row=r, column=2, value=tests["total"])
    total_row_tests = r
    r += 1
    ws.cell(row=r, column=1, value="Test pass rate").font = TOTAL_FONT
    c = ws.cell(row=r, column=2, value=f"=B{pass_row}/B{total_row_tests}")
    c.number_format = PCT
    c.font = TOTAL_FONT
    r += 1
    ws.cell(row=r, column=1, value="Raw sale lines rejected").font = TOTAL_FONT
    ws.cell(row=r, column=2, value=conn.execute(
        "SELECT COUNT(*) FROM raw_sales").fetchone()[0]
        - conn.execute("SELECT COUNT(*) FROM stg_sales").fetchone()[0])
    r += 2
    ws.cell(row=r, column=1, value="Money totals (live formulas)").font = TOTAL_FONT
    r += 1
    money_rows = [
        ("Sales gross, clean (PKR)", f"='Sales by category'!D{cat_total}"),
        ("Gross profit, clean (PKR)", f"='Sales by category'!E{cat_total}"),
        ("Purchase spend (PKR)", f"='Supplier spend'!E{sup_total}"),
        ("Inventory value at cost (PKR)", f"='Inventory value'!G{inv_total}"),
    ]
    for label, formula in money_rows:
        ws.cell(row=r, column=1, value=label).font = TOTAL_FONT
        c = ws.cell(row=r, column=2, value=formula)
        money(c)
        c.font = TOTAL_FONT
        r += 1
    ws.column_dimensions["A"].width = 42
    ws.column_dimensions["B"].width = 18

    # ---------- Sales by category ----------
    ws = wb.create_sheet("Sales by category")
    ws.append(["Category", "Sale lines", "Units sold", "Gross sales (PKR)",
               "Gross profit (PKR)", "Margin %"])
    style_header(ws, 1, 6)
    rows = cat_rows
    for row in rows:
        ws.append(list(row))
    for r in range(2, 2 + len(rows)):
        money(ws.cell(row=r, column=4))
        money(ws.cell(row=r, column=5))
        c = ws.cell(row=r, column=6, value=f"=E{r}/D{r}")
        c.number_format = PCT
    total = cat_total
    total_row(ws, total, 6, [2, 3, 4, 5])
    money(ws.cell(row=total, column=4))
    money(ws.cell(row=total, column=5))
    c = ws.cell(row=total, column=6, value=f"=E{total}/D{total}")
    c.number_format = PCT
    c.font = TOTAL_FONT
    for col, w in zip("ABCDEF", [24, 11, 11, 17, 18, 10]):
        ws.column_dimensions[col].width = w

    # ---------- Inventory value ----------
    ws = wb.create_sheet("Inventory value")
    ws.append(["Product code", "Product", "Category", "Purchased qty",
               "Sold qty", "Stock qty", "Stock value (PKR)", "Status"])
    style_header(ws, 1, 8)
    rows = inv_rows
    for row in rows:
        ws.append(list(row))
    for r in range(2, 2 + len(rows)):
        money(ws.cell(row=r, column=7))
    total = inv_total
    total_row(ws, total, 8, [4, 5, 6, 7])
    money(ws.cell(row=total, column=7))
    ws.cell(row=total, column=8, value="—")
    for col, w in zip("ABCDEFGH", [13, 34, 20, 14, 10, 10, 17, 8]):
        ws.column_dimensions[col].width = w

    # ---------- Supplier spend ----------
    ws = wb.create_sheet("Supplier spend")
    ws.append(["Supplier", "PO lines", "POs", "Products supplied",
               "Total spend (PKR)", "Share %"])
    style_header(ws, 1, 6)
    rows = sup_rows
    for row in rows:
        ws.append(list(row))
    for r in range(2, 2 + len(rows)):
        money(ws.cell(row=r, column=5))
        c = ws.cell(row=r, column=6, value=f"=E{r}/$E${sup_total}")
        c.number_format = PCT
    total = sup_total
    total_row(ws, total, 6, [2, 3, 4, 5])
    money(ws.cell(row=total, column=5))
    c = ws.cell(row=total, column=6, value=f"=SUM(F2:F{total - 1})")
    c.number_format = PCT
    c.font = TOTAL_FONT
    for col, w in zip("ABCDEF", [28, 10, 8, 17, 18, 10]):
        ws.column_dimensions[col].width = w

    # ---------- Method ----------
    ws = wb.create_sheet("Method")
    ws["A1"] = "Method — how every number is made"
    ws["A1"].font = TITLE_FONT
    ws["A1"].fill = TITLE_FILL
    clean_lines = conn.execute("SELECT COUNT(*) FROM stg_sales").fetchone()[0]
    raw_lines = conn.execute("SELECT COUNT(*) FROM raw_sales").fetchone()[0]
    dup_extra = raw_lines - conn.execute(
        """SELECT COUNT(*) FROM (SELECT DISTINCT order_id, sale_date,
           customer_id, product_code, qty, unit_price_pkr, line_total_pkr
           FROM raw_sales)""").fetchone()[0]
    bad_qty = conn.execute(
        "SELECT COUNT(*) FROM raw_sales WHERE qty <= 0").fetchone()[0]
    unknown_codes = [r[0] for r in conn.execute(
        """SELECT DISTINCT product_code FROM raw_sales
           WHERE product_code NOT IN (SELECT product_code FROM raw_products)
           ORDER BY product_code DESC""")]
    unknown = conn.execute(
        """SELECT COUNT(*) FROM raw_sales WHERE product_code
           NOT IN (SELECT product_code FROM raw_products)""").fetchone()[0]
    bad_total = conn.execute(
        """SELECT COUNT(*) FROM raw_sales
           WHERE line_total_pkr <> qty * unit_price_pkr""").fetchone()[0]
    notes = [
        "SAMPLE data: Khan Traders is a fictional wholesale distributor in Lahore.",
        f"The 3 source CSVs are demo data ({period}), clearly labelled SAMPLE.",
        f"Sales gross = SUM of line_total_pkr over the {clean_lines:,} clean sale lines.",
        "Gross profit = line_total - qty x cost price (standard cost from the product master).",
        "Margin % = gross profit / gross sales.",
        f"{raw_lines - clean_lines} raw sale lines were rejected by the staging models: "
        f"{dup_extra} duplicates, {bad_qty} qty <= 0,",
        f"{unknown} unknown products ({', '.join(unknown_codes)}), "
        f"{bad_total} wrong line total. See outputs/dq_report.md.",
        "Inventory value = stock qty x cost price. Stock = purchased qty - sold qty.",
        "Stock status: LOW when stock is under 10% of what was bought; OUT at zero or less.",
        "Supplier share % = supplier spend / total purchase spend.",
        "Rebuild the warehouse any time with: python3 src/build_warehouse.py",
        f"Re-run the tests with: python3 src/run_tests.py ({tests['total']} tests, all must pass).",
        "Verify everything with: python3 src/checks.py",
    ]
    for i, line in enumerate(notes, start=3):
        ws.cell(row=i, column=1, value=line)
    ws.column_dimensions["A"].width = 95

    conn.close()
    wb.save(OUT)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
