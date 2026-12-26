# P24 — Data Warehouse Starter Pack: Full Documentation

I am Muhammad Hashir. I built this project as a sample delivery for a service I offer distributors and wholesalers: take their sales, purchase, and product files, build a small warehouse they can actually query, and prove the money agrees from the raw file to the fact table to the workbook.

This document explains the whole project in order. It covers the problem, the data, the build, the warehouse design, the calculations, the checks, and the limits. Every number in this document comes from the code or the sample data in this repo. I checked each number before writing it.

One warning first. The client in this sample, "Khan Traders", is a fictional wholesale distributor in Lahore. All three source files are SAMPLE data. I generated them with a script in this repo, including 8 planted defects in the sales file. No real business, supplier, or shop is involved. The warehouse method is the real product here. The numbers only prove that the method works.

## 1. Overview

This project turns three CSV files into a working data warehouse.

The inputs are a sales file, a purchases file, and a product master. The outputs are:

- A SQLite warehouse with a star schema: two fact tables, four dimension tables, three staging models, one intermediate model, and two mart tables.
- A data-quality report that lists every rejected line, why it was rejected, and how to fix it at the source.
- Six processed CSV files: the two fact tables, the two marts, and sales rollups by category and by month.
- A machine-readable JSON file with the results of 16 data-quality tests.
- An Excel health workbook with 5 sheets, where every money total is a live formula.

The sample covers 6 months, Thursday 1 January to Tuesday 30 June 2026, which is 181 days. There are 600 raw sale lines, 180 purchase lines, and 40 products in 8 categories. After cleaning, 592 sale lines load into the warehouse. They cover 241 orders and 25 customer shops.

The key design choice is rejection, never silent repair. A bad line is dropped by the staging models and counted. It is never edited into a good line behind the owner's back. The raw file is never touched. Every rejected line keeps its raw line number, so the owner can find it in the original file and fix the entry process that produced it.

The second design choice is that the same money must agree three ways. The raw files, the warehouse tables, and the workbook formulas must all give the same totals. Sixteen SQL data-quality tests and a 201-check verification suite enforce that agreement. A mistake in any one path shows up as a failure.

The tools are plain on purpose:

- SQL in SQLite, through Python's built-in `sqlite3` module. No database server.
- Python 3.12 with openpyxl 3.1.2 for the workbook, pinned in `requirements.txt`.
- CSV files as the client sends them. The scripts never log in to any accounting software or business system.

There is no server, no paid service, and no external API in this project. The whole warehouse rebuilds from the three CSV files with one command.

## 2. Business problem

A distributor running on three spreadsheets cannot answer simple questions. Where is the money? What is sitting in stock? Who do I depend on?

The sales file has duplicate lines, negative quantities, and products that do not exist. Nobody knows what is actually in stock, because purchases and sales live in different files. The biggest supplier's share of spend is a guess. Every report is typed by hand, so every report can quietly disagree with the last one.

The business question behind this project is:

> "A warehouse I can actually query — where is my money, what is sitting in stock, and who do I depend on?"

That gave me five requirements for the build:

1. **Clean facts, with the dirt named.** Sale and purchase facts that hold only genuine lines, and a report that names every rejected line and its reason.
2. **One star schema.** Facts joined to product, customer, supplier, and date dimensions, so any question is one query, not a new spreadsheet.
3. **Stock and supplier marts.** Stock on hand per product, valued at cost, and spend per supplier with its share, because those are the two questions spreadsheets answer worst.
4. **Tests that run every time.** Data-quality tests as SQL files, so next month's files are checked the same way as this month's.
5. **A health workbook the owner can read.** Row counts, test pass rate, and money totals as live formulas, so the owner can see the warehouse is healthy without reading SQL.

One more requirement sits under all five: the owner must be able to trust the answer. That is why the money reconciles from raw file to staging to fact to workbook, to the rupee, and why the checks prove it instead of claiming it.

## 3. What it delivers

The deliverables are the warehouse itself, a data-quality report, and a live Excel health workbook, backed by six processed CSV files and a JSON test file.

An honest note on where the files live. The workbook (`outputs/warehouse_health_SAMPLE.xlsx`) is committed to this GitHub repo, so it can be opened straight from a clone. The warehouse database (`data/processed/warehouse.db`) is the one binary file that is not committed: it is built locally by the scripts and excluded by `.gitignore`, because it rebuilds exactly from the raw CSV files. The repo carries the raw data, the processed CSV files, the workbook, the report, the JSON, every SQL model, and every script needed to rebuild the database. Section 10 gives the rebuild steps, and section 13 lists exactly what is in the repo and what is local-only.

**The warehouse** (`data/processed/warehouse.db`, built locally) holds 15 tables: 3 raw landing tables, 3 staging tables, 1 intermediate table, 4 dimensions, 2 facts, and 2 marts. The headline numbers it proves:

- **Sales.** 592 clean sale lines, 241 orders, 25 shops, 7,930 units sold. Sales gross PKR 27,211,450. Gross profit PKR 2,339,510. Margin 8.60%.
- **Purchases.** 180 purchase lines, 8 suppliers, 10,355 units bought. Purchase spend PKR 32,640,300.
- **Inventory.** 2,425 units in stock across 40 products, valued at PKR 7,724,910 at cost. All 40 products are OK. None is LOW or OUT.
- **Data quality.** 8 of 600 raw sale lines rejected (1.3%): 2 duplicates, 3 with quantity zero or less, 2 with unknown products, 1 with a wrong line total. All 16 data-quality tests pass.
- **Biggest category.** Cooking Oil & Ghee, PKR 5,510,600 of sales, at the thinnest margin, 6.95%.
- **Biggest supplier.** Noor Oil Mills, PKR 6,852,460, which is 20.99% of all purchase spend.
- **Best and weakest months.** January at PKR 5,881,460 and February at PKR 3,159,800.
- **Top product and top customer.** Cooking Oil (16 L tin) at PKR 1,869,000. Khan General Store (Ravi Road) at PKR 2,068,240.

**The data-quality report** (`outputs/dq_report.md`, in this repo) carries the headline numbers, all 16 test results, every defect with its raw line numbers and its fix, and the reconciliation: raw gross PKR 27,321,100 minus rejected PKR 109,650 equals clean gross PKR 27,211,450.

**The health workbook** (`outputs/warehouse_health_SAMPLE.xlsx`, in this repo and rebuilt by `src/build_workbook.py`) has 5 sheets: Health, Sales by category, Inventory value, Supplier spend, and Method. Every total row is a SUM formula. Every margin and share is a division formula. The Health sheet's money totals point at the TOTAL cells of the detail sheets. Section 8 describes each sheet.

**The processed CSV files** (`data/processed/`, in this repo) hold the two fact tables (592 and 180 rows), the inventory mart (40 rows), the supplier spend mart (8 rows), and sales by category (8 rows) and by month (6 rows).

**Checks.** `src/checks.py` runs 201 checks over the files, the raw data, the warehouse, the workbook formulas, a LibreOffice recalculation of the workbook, and the numbers stated in the README and the DQ report. All 201 pass on the sample. Section 9 lists what they cover.

**Package note.** `PACKAGE-NOTE.md` describes how I sell this as a service, with three tiers. That file is about the offer, not the build, so I only mention it here and in the file list.

What this project does not deliver is just as clear. It does not run the client's business systems or pull exports from their software. It does not change prices or costs. It is not a live dashboard that updates itself. It is a warehouse and a workbook the client re-runs on next month's files. Section 12 covers these limits in full.

## 4. Data

The three source files sit in `data/raw/`. They are in this repo. They are SAMPLE files for the fictional Khan Traders, dated 1 January to 30 June 2026.

I generated the files with `src/generate_data.py`. The script uses random seed 20261120. Re-running it reproduces the identical CSV files. I verified this in a clean copy: the regenerated files are byte-identical to the ones in the repo. Anyone can regenerate the data and get the same numbers I report here.

The generator is built to behave the way a real distributor's files usually behave, so the warehouse has a realistic shape to handle. The design, stated openly:

- **40 products in 8 categories.** Rice & Grains (5), Flour & Atta (5), Sugar & Sweeteners (4), Cooking Oil & Ghee (6), Pulses & Lentils (7), Spices & Masala (6), Tea & Beverages (4), and Household & Cleaning (3). Each product has one supplier, a unit, a standard cost price, and a sell price at or above cost.
- **8 suppliers and 25 customer shops**, all fictional, with Lahore area names for the shops.
- **592 valid sale lines** across 241 orders. Each order has 1 to 4 lines, each line a different product, sold to one shop on one date. Quantities run higher on cheap products and lower on expensive ones.
- **8 planted defects** shuffled into the sales file, so the data-quality tests have something real to catch. Section 7 lists them exactly.
- **180 purchase lines**, 4 or 5 per product. Purchased quantity per product is 115% to 145% of sold quantity, so no product ever ends with negative stock. The purchase unit cost moves about 3% around the product master's standard cost. The largest deviation in the sample is 3.04%.
- **Dates are drawn uniformly** across the 181 days. There is no seasonal weighting in the generator. January coming out as the best month is the sample's own random shape, not a designed season and not a finding about any real market.

I state the generator's shape openly for a reason. The sample is designed so the defects are exactly 8, stock never goes negative, and one supplier holds about a fifth of spend. The warehouse then finds that pattern. On a real client's files, the pattern will be whatever their data says, and the same models will report it. The method is the product. The pattern in the sample is illustrative, not evidence about any real distributor.

### The sales file

`data/raw/sales_SAMPLE.csv` holds 600 lines: 592 clean and 8 planted defects. It has 7 columns:

| Column | Meaning |
|---|---|
| `order_id` | Order key, ORD-0001 onwards. An order can have several lines. |
| `sale_date` | Sale day, `YYYY-MM-DD`. |
| `customer_id` | The shop that bought, CUS-01 to CUS-25. |
| `product_code` | PRD-001 to PRD-040. Must exist in the product master. |
| `qty` | Units sold on this line. Must be above zero. |
| `unit_price_pkr` | Sell price per unit in PKR, from the product master. |
| `line_total_pkr` | Must equal `qty × unit_price_pkr`. |

Clean sale dates run from 2026-01-01 to 2026-06-29, across 128 distinct days inside the 181-day window. The raw gross of all 600 lines is PKR 27,321,100. The clean gross of the 592 staged lines is PKR 27,211,450. The PKR 109,650 difference is exactly the 8 rejected lines.

### The purchases file

`data/raw/purchases_SAMPLE.csv` holds 180 lines with no planted defects. It has 7 columns: `po_id`, `purchase_date`, `supplier_id`, `product_code`, `qty`, `unit_cost_pkr`, and `total_cost_pkr`, where the total must equal quantity times unit cost. Purchase dates run from 2026-01-01 to 2026-06-30. Every purchase order has exactly one line in this sample, so the PO count and the PO line count are the same number, 180. The mart counts them separately, so a real file with multi-line orders still works. Every purchase line's supplier matches the product master's supplier for that product.

### The product master

`data/raw/products_SAMPLE.csv` holds 40 products. It has 7 columns: `product_code`, `product_name`, `category`, `supplier_id`, `unit`, `cost_price_pkr`, and `sell_price_pkr`. The cost price is the standard cost. Gross profit and inventory value both use it, and section 7 states what that means.

The customer and supplier masters are not CSV files. They are small reference lists the client keeps outside the transaction exports, so they live as VALUES in `sql/load_dimensions.sql`: 25 shops with name and area, and 8 suppliers with name and city. Section 12 states what that means for a real client.

`data/README.md` in this repo holds the data dictionary, the planted defects with line numbers, and the known quirks. This section repeats the essentials so the document stands alone.

For a real client, I replace the three CSV files with their exports in the same columns and skip the generator. The customer and supplier lists, the date range, and some test expectations are written into the SQL for the sample, so those must be updated first. Sections 10 and 12 explain this plainly.

## 5. Architecture / pipeline

The pipeline is dbt-style, in plain SQL files. Each model does one job, and one Python script runs them in order.

```text
src/generate_data.py ──▶ data/raw/*.csv (3 SAMPLE files, seed 20261120)
                              │
                              ▼
src/build_warehouse.py ──▶ raw_sales / raw_purchases / raw_products
        │                   (600 / 180 / 40 rows, exactly as received)
        │                          │
        │                          ▼
        │                   stg_sales / stg_purchases / stg_products
        │                   (592 / 180 / 40 rows, defects rejected)
        │                          │
        │                          ▼
        │                   int_sales_enriched (592 rows, economics added)
        │                   load_dimensions ──▶ dim_date (181), dim_product (40),
        │                                       dim_customer (25), dim_supplier (8)
        │                          │
        │                          ▼
        │                   fact_sales (592) + fact_purchases (180)
        │                   mart_inventory (40) + mart_supplier_spend (8)
        │                          │
        │                          ▼
        │                   data/processed/*.csv (6 export files)
        ▼
src/run_tests.py ──────▶ 16 SQL tests ──▶ outputs/test_results.json
src/build_workbook.py ─▶ outputs/warehouse_health_SAMPLE.xlsx (5 sheets)
src/checks.py ─────────▶ 201 checks over files, data, warehouse,
                         workbook formulas, LibreOffice recalc, and reports
```

**Step 1: generate.** `src/generate_data.py` writes the three SAMPLE CSV files and prints the counts. It is only needed to reproduce the sample. A real client's exports take its place, and this step is skipped.

**Step 2: build the warehouse.** `src/build_warehouse.py` first checks that every input file exists, so a missing file fails cleanly and leaves the previous warehouse in place. It then applies `sql/schema.sql`, loads the three CSV files into the raw landing tables with a `raw_line_no` on every row, and runs the eight SQL models in order: the three staging models, the intermediate model, the dimension loader, the fact loader, and the two marts. It prints the rejection breakdown, the row count of every table, and the four headline money totals. Finally it exports the six processed CSV files.

**Step 3: run the tests.** `src/run_tests.py` runs every SQL file in `sql/tests/` against the warehouse. Each test returns its violating rows, so zero rows means PASS. It prints PASS or FAIL per test and writes `outputs/test_results.json`. It exits with a failure code if any test fails.

**Step 4: build the workbook.** `src/build_workbook.py` reads the warehouse and the test JSON and builds the 5-sheet workbook. Every total-row position is computed from the data, not assumed from the sample, so a client file with a different number of categories, products, or suppliers still gets Health totals pointing at the real TOTAL rows.

**Step 5: check.** `src/checks.py` recomputes everything from the raw CSV files and compares the warehouse, the workbook formulas, a LibreOffice recalculation, and the stated report figures against that recompute. It exits with a failure code if any check fails. Section 9 gives the details.

One design point runs through the build. Nothing is typed into a report by hand where a script can compute it. The build log, the test JSON, the processed CSV files, and the workbook totals all come from the data. There is one honest exception: `outputs/dq_report.md` is a written report, not generated by a script. Its figures are verified against the warehouse by the checks, but the file itself does not rebuild when the data changes. Section 12 states that plainly.

## 6. Database design

The database is SQLite. It is built by `src/build_warehouse.py` from `sql/schema.sql` and the model files. The database file, `data/processed/warehouse.db`, is local-only and not in this repo, because it is fully rebuildable from the raw CSV files and the scripts. The schema and every model are in the repo, in `sql/`.

The design is a star schema with a staging layer in front of it. There are 15 tables in four layers.

**Raw landing tables** mirror the CSV files exactly, plus `raw_line_no`, the CSV row number, so a rejected line can always be traced back to the client's file:

- `raw_sales` — 600 rows. Order, date, customer, product, quantity, unit price, line total.
- `raw_purchases` — 180 rows. Purchase order, date, supplier, product, quantity, unit cost, total cost.
- `raw_products` — 40 rows. Product, name, category, supplier, unit, cost price, sell price.

**Staging tables** hold the cleaned rows. They are built by `sql/stg_sales.sql`, `sql/stg_purchases.sql`, and `sql/stg_products.sql`:

- `stg_sales` — 592 rows, one per genuine sale line. `sale_line_id` equals the raw line number.
- `stg_purchases` — 180 rows, one per purchase line. `po_line_id` equals the raw line number.
- `stg_products` — 40 rows, one per product.

**Intermediate table** `int_sales_enriched` — 592 rows. Clean sale lines joined to the product master, with product name, category, supplier, cost of goods, gross profit, and margin percent added. This is the table the category rollup reads.

**Dimension tables** hold the reference data:

- `dim_date` — 181 rows, one per day from 2026-01-01 to 2026-06-30. Date key, year, month, month name, quarter, day of week (0 is Sunday), day name, and a weekend flag. It is generated with a recursive CTE in `sql/load_dimensions.sql`, so the calendar is complete even on days with no sales.
- `dim_product` — 40 rows, one per product. Code, name, category, supplier, unit, cost price, sell price.
- `dim_customer` — 25 rows, one per shop. ID, name, area, city.
- `dim_supplier` — 8 rows, one per supplier. ID, name, city.

**Fact tables** hold the transactions:

- `fact_sales` — 592 rows, one per clean sale line. `sale_line_id` is the primary key and equals the raw line number. Order, date, customer, and product keys, quantity, unit price, line total, cost price, gross profit, and margin percent. Foreign keys point at `dim_date`, `dim_customer`, and `dim_product`.
- `fact_purchases` — 180 rows, one per purchase-order line. `po_line_id` is the primary key. Purchase order, date, supplier, and product keys, quantity, unit cost, and total cost. Foreign keys point at `dim_date`, `dim_supplier`, and `dim_product`.

**Mart tables** hold the answers the business queries:

- `mart_inventory` — 40 rows, one per product. Purchased quantity, sold quantity, stock quantity, stock value at cost, and stock status.
- `mart_supplier_spend` — 8 rows, one per supplier. PO lines, PO count, products supplied, total spend, and share percent.

Two design points matter.

First, `dim_product` is SCD Type 1. There is one row per product, and a price change overwrites the old price. No price history is kept. That is a stated policy, not an accident. If the client later needs history, the dimension becomes Type 2 with `valid_from` and `valid_to`, and only the loader changes. Test t13 enforces the Type 1 shape: exactly 40 rows and 40 distinct product codes.

Second, the fact keys carry the raw line number. `fact_sales.sale_line_id` is the line's row number in the client's sales file. Any fact row can be traced back to the exact line it came from, and any rejected line can be found the same way. That traceability is what makes the rejection report useful instead of decorative.

The honest limits of the schema: there are no indexes, because 592 fact rows do not need them. There are no CHECK constraints on quantities or totals in the fact tables; the staging guards do that work. Foreign keys are declared, and the build turns enforcement on, but SQLite only enforces them on connections that ask, so a later connection can still insert a bad key. Section 12 notes these limits.

## 7. Transformation & analysis logic

This section lists every cleaning rule and every calculation, so the logic can be checked against the CSV files.

### Staging: the rejection guards

`sql/stg_sales.sql` keeps a raw sale line only if it passes all four guards:

1. **Quantity above zero.** A sale cannot sell zero or a negative amount. This rejects 3 lines.
2. **Known product.** The product code must exist in the product master. This rejects 2 lines, PRD-888 and PRD-999.
3. **Correct line total.** The recorded total must equal quantity times unit price. This rejects 1 line, recorded PKR 500 too high.
4. **Not an exact duplicate.** Lines identical on order, date, customer, product, quantity, and both prices keep only the first occurrence, the lowest raw line number. This rejects 2 lines.

The 8 rejected lines, exactly as planted and exactly as found:

| Defect | Raw lines | Detail |
|---|---|---|
| Duplicate lines (2) | 30 & 391; 441 & 598 | ORD-0095, PRD-035, qty 12, PKR 58,800 entered twice. ORD-0206, PRD-003, qty 8, PKR 34,400 entered twice. |
| Quantity zero or less (3) | 37, 48, 338 | ORD-0243 qty −1 (PKR −1,300). ORD-0244 qty −2 (PKR −11,800). ORD-0242 qty 0 (PKR 0). |
| Unknown product (2) | 215, 297 | ORD-0246 references PRD-888. ORD-0245 references PRD-999. Neither exists in the master. |
| Wrong line total (1) | 175 | ORD-0247, PRD-023, qty 3 × PKR 6,350 = PKR 19,050, recorded as PKR 19,550. |

Nothing is silently fixed. The duplicate copy is dropped, never merged, because two identical lines might be two real deliveries and only the client can confirm that. A negative quantity is rejected, because a return belongs in its own file with its own reason code, not as a negative sale. An unknown product is rejected until it is added to the master. A wrong total is rejected, so a typed total can never reach the fact table.

`sql/stg_purchases.sql` applies the same guards to purchases: positive quantity, known product, total equals quantity times unit cost. The sample purchase file has no defects, so all 180 lines pass. `sql/stg_products.sql` guards the product master: cost and sell prices must be positive, and sell price must be at or above cost, because a product sold below cost is a data error until the owner confirms it. All 40 products pass.

The reconciliation, to the rupee: raw gross PKR 27,321,100 minus rejected PKR 109,650 equals clean gross PKR 27,211,450. The rejected amount breaks down as duplicates PKR 93,200, bad quantities PKR −13,100, unknown products PKR 10,000, and the wrong total PKR 19,550.

### The economics

`sql/int_sales_enriched.sql` joins each clean sale line to the product master and adds three calculations:

- **Cost of goods** = quantity × cost price. The cost price is the product master's standard cost, not the per-order purchase cost, which moves about 3% around it. So gross profit is the margin on the price list, not on each individual purchase.
- **Gross profit** = line total − cost of goods.
- **Margin percent** = gross profit ÷ line total × 100, rounded to 2 decimals, per line.

Across the sample: sales gross PKR 27,211,450, cost of goods PKR 24,871,940, gross profit PKR 2,339,510, margin 8.60%. That is a wholesale margin: thin, high volume. The join is an inner join on purpose. A sale line whose product is missing from the master cannot reach this model, because staging already rejected it. A silent NULL cost would be worse than a failed build.

### Inventory

`sql/mart_inventory.sql` computes stock per product over the whole period:

- **Stock quantity** = purchased quantity − sold quantity.
- **Stock value** = stock quantity × cost price, the standard cost from `dim_product`.
- **Stock status**, stated openly: stock at zero or less is OUT. Stock below 10% of what was bought in the period is LOW. Anything else is OK.

Across the sample: 10,355 units bought, 7,930 sold, 2,425 in stock, valued at PKR 7,724,910. All 40 products are OK. The lowest stock ratio is 13.3% of purchased quantity, above the 10% LOW line. That follows from the generator buying 115% to 145% of what was sold. The biggest stock value is Cooking Oil (16 L tin): 68 units, PKR 669,800.

One honest cross-check: purchase spend PKR 32,640,300 minus cost of goods PKR 24,871,940 is PKR 7,768,360, which is PKR 43,450 more than the inventory value of PKR 7,724,910. The difference is real and explained. Purchases were paid at actual order costs, about 3% around standard cost. Inventory is valued at standard cost. The two numbers measure different things, and the gap is the price movement.

### Supplier spend

`sql/mart_supplier_spend.sql` groups purchase facts by supplier:

- **Total spend** = sum of purchase line totals.
- **Share percent** = supplier spend ÷ total purchase spend × 100, rounded to 2 decimals.
- **PO lines** counts lines. **PO count** counts distinct purchase orders. **Products supplied** counts distinct products. In this sample PO lines and PO count are both 180, because every order has one line.

Noor Oil Mills is the biggest at PKR 6,852,460 and 20.99% of spend. The top two suppliers together take 38.01% of all spend. That concentration is the dependency to watch first.

### Rollups

Two rollups are exported as CSV files by the build. Sales by category groups the enriched lines by category: lines, units, gross, and gross profit, biggest first. Sales by month groups fact lines by the first 7 characters of the sale date. The workbook computes the same category figures from the warehouse and derives margin percent as a live formula, so the SQL and the workbook must agree.

### The same logic in the workbook

The workbook holds values for the detail rows and live formulas for everything derived. Total rows are SUM formulas over the detail rows. Category margin is `=E/D` on every row including the total. Supplier share divides each spend by the TOTAL spend cell. The Health sheet's four money totals point at the TOTAL cells of the detail sheets, and the test pass rate divides passed by run. Only SUM and division are used, so LibreOffice recalculates every formula cleanly. Section 9 describes how that recalculation is verified.

## 8. Outputs

The project produces ten output files. Nine are in this repo. One — the warehouse database — is built locally by the scripts and is not committed, because it is binary and rebuildable. I state which is which for every file, so nobody clones the repo and wonders where anything is.

**In this repo:**

- **`outputs/dq_report.md`** — the findings report. Headline numbers, all 16 test results, every defect with its raw line numbers and its fix, and the reconciliation. This file is written, not generated by a script. Its figures are verified by the checks, but it does not rebuild itself when the data changes.
- **`outputs/test_results.json`** — the machine-readable test results. Passed count, total count, and one entry per test with status, violation count, and detail. Written by `src/run_tests.py` on every run.
- **Six processed CSV files** in `data/processed/`:
  - `fact_sales.csv` — 592 clean sale lines with cost price, gross profit, and margin percent.
  - `fact_purchases.csv` — 180 purchase lines.
  - `mart_inventory.csv` — 40 products with purchased, sold, stock, stock value, and status.
  - `mart_supplier_spend.csv` — 8 suppliers with spend and share, biggest first.
  - `sales_by_category.csv` — 8 category rows with lines, units, gross, and profit.
  - `sales_by_month.csv` — 6 month rows with lines, units, gross, and profit.

- **`outputs/warehouse_health_SAMPLE.xlsx`** — the deliverable workbook, about 12 KB, committed in this repo so it opens straight from a clone. Five sheets:
  - *Health* — row counts for 12 tables, data-quality tests passed and run, the pass rate as a live formula, raw sale lines rejected, and the four money totals as live formulas pointing at the detail sheets.
  - *Sales by category* — 8 categories with lines, units, gross, profit, a live margin formula on every row, and a SUM total row. Total margin 8.60%.
  - *Inventory value* — 40 products by stock value, biggest first, with purchased, sold, stock, value, status, and a SUM total row. Total PKR 7,724,910.
  - *Supplier spend* — 8 suppliers with PO lines, POs, products supplied, spend, a live share formula on every row, and a SUM total row. Total PKR 32,640,300, shares summing to 100%.
  - *Method* — how every number is made, with the sample's own counts computed from the warehouse, so a reader can check each figure.

**Built locally, not in this repo:**

- **`data/processed/warehouse.db`** — the SQLite warehouse described in section 6, about 312 KB in my local copy. The `.gitignore` excludes `*.db`, because the database rebuilds from the scripts.


One gap in the outputs, stated plainly: the workbook has no month sheet, no customer sheet, and no product sales sheet. Month detail lives in `sales_by_month.csv`. Customer and product sales live in the warehouse, where they are one query away. The workbook shows health, category, inventory, and supplier views only.

## 9. Data-quality checks

There are two layers of checking. Sixteen SQL data-quality tests guard the warehouse. A 201-check verification suite guards everything, including the tests.

### The 16 data-quality tests

Each test is one SQL file in `sql/tests/`. It returns its violating rows, so zero rows means PASS. I ran them on the sample and all 16 pass.

**Raw file defects, found exactly (t01–t04).** Exactly 2 duplicate lines, 3 lines with quantity zero or less, 2 lines with an unknown product, and 1 line with a wrong total. These four tests pin the sample's planted defects. On a real client's file they must be adjusted to that file's expected counts, as section 10 states. Test t01 counts extra duplicate lines, not duplicate groups, so a line entered three times counts as 2.

**Staging is clean (t05–t08).** No duplicate line survives into staging. Every staged line has positive quantity. Every staged line references a known product. Every staged line total equals quantity times unit price.

**Fact grain and reconciliation (t09–t11, t16).** `fact_sales` has one row per staged sale line, 592. No NULL keys. Fact gross equals staged gross, PKR 27,211,450. Purchase fact total equals staged purchase total, PKR 32,640,300.

**Dimensions and dates (t12–t14).** `dim_date` covers 2026-01-01 to 2026-06-30 with exactly 181 days and no gaps. `dim_product` holds exactly one row per product, the SCD Type 1 shape. No fact sale date falls outside January to June 2026.

**Inventory (t15).** No product has negative stock. In this sample purchases cover sales for every product, so a negative stock would mean the load is wrong, not the business.

### The 201-check verification suite

`src/checks.py` holds 201 checks. I ran it on the sample and all 201 pass. The expected values are recomputed from the raw CSV files, and every other artefact is compared against that recompute. If the data changes, the checks fail loudly instead of silently disagreeing with the report.

The checks fall into these groups:

**Files present (43 checks).** The three raw CSV files, the schema and all eight SQL models, all five Python scripts, the workbook, `requirements.txt`, and `.gitignore` exist. Exactly 16 DQ test files exist, each one present. All six processed CSV exports exist.

**Raw counts and planted defects (11 checks).** 600 sale lines, 180 purchase lines, 40 products, matching the warehouse raw tables. The four defect types found exactly: 2, 3, 2, and 1, totalling 8.

**Staging and row counts (17 checks).** Staging holds 592, 180, and 40 rows. Rejected sale lines equal 8. No staged line is a duplicate, non-positive, unknown-product, or wrong-total. Facts, dimensions, the intermediate table, and both marts hold their exact row counts: 592, 180, 40, 25, 8, 181, 592, 40, and 8.

**Grain (4 checks).** One fact row per staged line. 592 distinct sale line IDs. No NULL keys. No duplicate fact lines.

**Money reconciliation (5 checks).** Sales gross PKR 27,211,450, gross profit PKR 2,339,510, purchase spend PKR 32,640,300, and inventory value PKR 7,724,910 each reconcile between the fact or mart table and an independent recompute from the raw CSV files. Margin is 8.60%.

**Per-category, per-supplier, per-month, per-product (71 checks).** Each of the 8 categories reconciles between the intermediate table and the fact-plus-dimension join, and the category grosses sum to the total. The best margins are Household & Cleaning first and Flour & Atta second. Each of the 8 suppliers reconciles between the mart and the purchase facts, spends sum to the total, and purchase unit costs stay within 3.5% of master cost. Each of the 6 months reconciles between fact and staging. Each of the 40 products has non-negative stock with value equal to stock times cost. All 40 statuses are OK, and total stock is 2,425 units.

**Date dimension and SCD (9 checks).** 181 days, correct start and end, no gaps, every fact sale date exists in `dim_date`, no sale date outside the period, one row per product, 25 distinct shops, 8 distinct suppliers.

**Workbook structure and formulas (16 checks).** The workbook exists with its 5 sheets. The Health sheet carries live-formula money totals. Every category margin cell is a live `=E/D` formula. Every supplier share cell divides by the TOTAL spend cell. Every TOTAL cell is a SUM over all data rows. The Health money formulas point at the detail TOTAL rows. The workbook builder hardcodes no sample row positions or counts. One check mutates a throwaway copy of the warehouse with a third copy of a duplicated line and confirms test t01 then fails with "found 3", proving t01 counts extra lines.

**LibreOffice recalculated values (11 checks).** The workbook is recalculated headlessly in LibreOffice and the calculated values are read back. Health totals are PKR 27,211,450, PKR 2,339,510, PKR 32,640,300, and PKR 7,724,910. The pass rate is 100%. Category, inventory, and supplier TOTAL cells match. Supplier shares sum to 100%. No cell in any sheet holds an error value. If LibreOffice is not installed, these 11 checks fail with a clear message instead of being skipped, so a run without LibreOffice reports 190 of 201 and names the reason.

**Repo hygiene and report agreement (14 checks).** `.gitignore` excludes `*.db`. The warehouse exists locally. The README states the six verified figures. The DQ report states the five verified figures and records all four defect types.

Beyond the scripts, I verified the rebuild by hand for this document. I copied only the files in this repo to a clean folder, then ran the README steps: generate, build the warehouse, run the tests, build the workbook, run the checks. The regenerated raw CSV files, all six processed CSV files, and the test JSON came out byte-identical to the copies in the repo. All 16 tests and all 201 checks passed in the clean copy too.

What the checks do not cover, I should state. They pin the SAMPLE's expected values, so on a real client's file they fail by design until the expected numbers are updated. They need the local warehouse database: without it built first, they stop cleanly and name the command to run. (The workbook ships in the repo, so a fresh clone already has it.) They check that the README and DQ report contain the verified figures as text. They do not read every number in those reports. And there is no test for an unknown customer or supplier, because staging does not guard those keys. Section 12 explains what happens instead.

## 10. How to run / reproduce

From a fresh clone of this repo, five steps reproduce the sample:

1. Clone the repo and move into its folder: `git clone https://github.com/mhkh-stock/p24-data-warehouse-starter-pack` then `cd p24-data-warehouse-starter-pack`. The clone already contains the raw SAMPLE CSV files, the processed CSV files, the DQ report, and the test JSON. It does not contain the warehouse database or the workbook. Those are built in step 3.
2. Install the pinned dependency: `python3 -m pip install -r requirements.txt` (openpyxl 3.1.2, verified with Python 3.12). The warehouse, tests, and generator need only Python's standard library.
3. Run the pipeline: `python3 src/build_warehouse.py`, then `python3 src/run_tests.py`, then `python3 src/build_workbook.py`. This rebuilds the warehouse, the six processed CSV files, the test JSON, and the 5-sheet workbook. To also regenerate the SAMPLE data itself, run `python3 src/generate_data.py` first. Seed 20261120 makes the CSV files identical to the ones in the repo.
4. Run the checks: `python3 src/checks.py`. Expect "201/201 checks passed". The checks recalculate the workbook in LibreOffice, so `soffice` must be installed for the full 201. Without it, 11 recalc checks fail with a message naming the reason, and the run reports 190 of 201.
5. Open `outputs/warehouse_health_SAMPLE.xlsx` and read the Health sheet. It shows 592 clean sale lines, 8 rejected, 16 of 16 tests passed, and sales gross PKR 27,211,450. Then read `outputs/dq_report.md` for the defect detail.

For a real client, replace the three CSV files in `data/raw/` with their exports in the same columns and skip `generate_data.py`. Then update the written-in sample values before trusting the outputs: the customer and supplier lists and the `dim_date` range in `sql/load_dimensions.sql`; the planted-defect counts in tests t01 to t04; the period and product count in tests t12 to t14; the workbook title, which names Khan Traders; and the expected values in `src/checks.py`. The staging models, the intermediate model, the marts, and the workbook formulas then run unchanged. Until the checks' expected values are updated, they will fail on client data by design. That failure is the reminder to update them, not a sign the warehouse is wrong.

## 11. Results

These results describe the SAMPLE data. They show what the warehouse surfaces. They are not claims about any real distributor, and the generator was shaped so these patterns could appear, as section 4 states openly.

**The sales file is 98.7% clean, and the 1.3% is fixable at entry.** 592 of 600 lines load. The 8 rejected lines are 2 duplicates, 3 quantities of zero or less, 2 products that do not exist, and 1 total typed PKR 500 too high. Every one of them is an entry-process failure, not a business event. A product list to pick from, a sheet that computes the line total itself, and a refusal of zero or negative quantities would remove three of the four defect types at the source. That is recommendation 1, and it is first for a reason.

**Sales gross PKR 27,211,450 at an 8.60% wholesale margin.** Gross profit is PKR 2,339,510 on 7,930 units across 241 orders and 25 shops. The average order is about PKR 112,911, with about 2.5 lines and 32.9 units per order. The margin is thin because Khan Traders is a distributor. Volume carries the business.

**Cooking Oil & Ghee earns the most and keeps the least.** It is the biggest category at PKR 5,510,600, a fifth of all sales, at the thinnest margin, 6.95%. The best margins sit in the smallest categories: Household & Cleaning at 10.06% on PKR 1,968,700, and Flour & Atta at 10.03% on PKR 2,267,610. Flour & Atta also moves the most units, 1,484, at the lowest ticket. Pulses & Lentils is second by sales at PKR 4,722,380 with the most lines, 104.

| Category | Lines | Units | Gross sales | Gross profit | Margin |
|---|---|---|---|---|---|
| Cooking Oil & Ghee | 85 | 995 | PKR 5,510,600 | PKR 382,950 | 6.95% |
| Pulses & Lentils | 104 | 1,063 | PKR 4,722,380 | PKR 406,730 | 8.61% |
| Tea & Beverages | 69 | 945 | PKR 3,988,220 | PKR 349,020 | 8.75% |
| Spices & Masala | 86 | 1,066 | PKR 3,489,930 | PKR 333,680 | 9.56% |
| Rice & Grains | 76 | 649 | PKR 3,256,350 | PKR 288,650 | 8.86% |
| Flour & Atta | 67 | 1,484 | PKR 2,267,610 | PKR 227,340 | 10.03% |
| Sugar & Sweeteners | 54 | 799 | PKR 2,007,660 | PKR 153,010 | 7.62% |
| Household & Cleaning | 51 | 929 | PKR 1,968,700 | PKR 198,130 | 10.06% |
| **TOTAL** | **592** | **7,930** | **PKR 27,211,450** | **PKR 2,339,510** | **8.60%** |

**One supplier holds a fifth of the money.** Noor Oil Mills takes PKR 6,852,460, which is 20.99% of the PKR 32,640,300 purchase spend. Lahore Pulses Traders is second at PKR 5,554,250 and 17.02%. Together the top two take 38.01%. Noor Oil Mills supplies the Cooking Oil & Ghee category, which is both the biggest sales line and the thinnest margin. If that supplier raises prices or fails to deliver, the biggest revenue line is the one that hurts. That is recommendation 2: line up a second oil supplier before the next quarter.

**Stock is healthy on paper, and the paper is the whole period.** Inventory is 2,425 units valued at PKR 7,724,910 at cost. All 40 products are OK, none LOW or OUT. The biggest single holding is Cooking Oil (16 L tin) at PKR 669,800. But this stock figure is purchased minus sold across six months, with no opening stock. It says what should be on the shelf if the files are complete. It is not a physical count, and section 12 says so.

**January is the best month and February the weakest, in this sample only.** January gross is PKR 5,881,460 on 125 lines. February is PKR 3,159,800 on 72 lines. April is second at PKR 5,553,480. The generator draws dates uniformly, so this shape is the sample's own randomness. I would not advise a real client on it, and the report does not.

**The warehouse held up three ways.** All 16 data-quality tests pass. All 201 checks pass, including a LibreOffice recalculation of the workbook with zero error values. A clean rebuild from the repo files reproduced the data and every text output byte-identically. Raw, staging, fact, and workbook agree to the rupee.

If this were a real client's warehouse, my reading would be: fix the sales entry first, because 1.3% of lines should never have been typed; watch the Noor Oil Mills dependency second, because a fifth of spend on the thinnest-margin category is the risk; and push Household & Cleaning and Flour & Atta third, because an extra rupee there keeps the most profit. The next question would be whether the shelf count matches the mart. Warehouse data alone cannot answer that, and I would not pretend it can.

## 12. Limitations & honest notes

I keep this section blunt. A client should know the edges before paying, not after.

- **SAMPLE data only.** Khan Traders is fictional. The 600 sale lines, 180 purchase lines, and 40 products are generated, seed 20261120, with exactly 8 planted defects and purchases built to cover sales. The findings show the method working. They are not evidence about any real distributor.
- **Profit uses standard cost, not actual purchase cost.** Gross profit is line total minus quantity times the product master's cost price. Actual purchase costs move about 3% around standard cost, largest deviation 3.04% in the sample. So the 8.60% margin is the margin on the price list. A period where purchase prices rose would show the same margin here and a thinner one in the bank.
- **Inventory is arithmetic, not a count.** Stock is purchased minus sold over the whole period, valued at standard cost. There is no opening stock, no returns, no damage, no theft, and no timing. A product could have run out mid-period and been restocked, and this mart would still show OK. Test t15 checks only the end position. The mart says what the files imply. A physical count says what is there.
- **The LOW rule is a simple line.** Stock below 10% of what was bought in the period is LOW. That is a stated rule of thumb, not a reorder calculation. It ignores lead time, sales rate, and seasonality. In the sample every product sits above 13.3%, so nothing flags. A real client should set the line from their own lead times.
- **Customer and supplier masters are written into SQL.** The 25 shops and 8 suppliers live as VALUES in `sql/load_dimensions.sql`, and the date dimension range is written in as 2026-01-01 to 2026-06-30. A real client needs those lists and that range replaced. The workbook title also names Khan Traders, and its period label assumes the start and end fall in the same year.
- **Unknown customers and suppliers are not guarded.** Staging guards the product code, quantity, and totals. It does not check that a sale's customer exists in `dim_customer` or that a purchase's supplier exists in `dim_supplier`. On the sample every key matches. On a real file, an unknown customer or supplier, or a date outside the `dim_date` range, fails the fact load with a foreign-key error instead of being rejected and reported like the other defects. The build stops loudly. It does not produce a quiet wrong warehouse. But the fix is manual, and a guard belongs in staging.
- **A rejected product can drop its sales quietly.** Staging checks sale lines against the raw product list, while the enriched model joins against the cleaned product list. If a product is rejected by `stg_products`, for example sell price below cost, its sale lines pass staging and then fall out of the inner join. The build still succeeds. Test t09 then fails, because fact rows no longer equal staged lines. The failure is caught, but only by the test, not by the build log.
- **Duplicate means exactly identical.** Two lines with the same order, date, customer, product, quantity, and prices are treated as one genuine line and one copy. If a shop genuinely ordered the same product twice in one order at the same quantity, the second line is dropped. Only the client can confirm which case it is. The DQ report says this plainly.
- **Rejection counts can double-count on a real file.** The build log counts each defect type separately. In the sample the 8 lines each have exactly one defect, so the counts sum to 8. A real line that is both an unknown product and a wrong total would be counted twice in the breakdown, while the rejected total stays correct.
- **Types are trusted more than they should be.** Quantities and prices are cast to INTEGER in staging. A decimal quantity like 2.5 would be truncated to 2 by the cast, not rejected, despite a comment in the model suggesting it fails loudly. Dates are TEXT with no validity check, so a malformed date loads until a test or a join catches it. The sample files are clean integers and valid dates, so none of this fires here.
- **No price-change history.** `dim_product` is SCD Type 1. A price change overwrites the old price, and past margin calculations would use the new cost if the warehouse were rebuilt. The Type 2 upgrade path is documented, but it is not built.
- **The DQ report is static.** `outputs/dq_report.md` is a written file. No script regenerates it. Its figures are checked against the warehouse, so a stale figure fails the checks, but the defect table and wording must be updated by hand on a new file. The test JSON and the workbook do regenerate.
- **Workbook detail rows are values.** Only totals, margins, shares, and the pass rate are live formulas. The category, inventory, and supplier detail rows are snapshots from build time, and the Health row counts are values. Editing a detail cell updates the totals, which is useful for what-if work and dangerous if done by accident. Adding rows by hand falls outside the SUM ranges. The honest route for new data is to rebuild.
- **Checks and four tests pin the sample.** Tests t01 to t04 expect exactly 2, 3, 2, and 1 defects. Tests t12 to t14 expect the sample period and 40 products. The 201 checks pin the sample's money totals and even the workbook TOTAL row positions. On client data they fail by design until updated, as section 10 states. The full 201 also need LibreOffice installed; without it, 11 checks fail with a named reason.
- **Schema edges.** There are no indexes, no CHECK constraints in the fact tables, and foreign keys are enforced only on connections that turn enforcement on. At this scale none of that hurts. At a hundred times the rows, indexes and constraints stop being optional.
- **No returns, discounts, tax, or expenses.** The model knows gross sales, standard-cost profit, purchase spend, and stock. It does not know net profit. A distributor's real bottom line needs the expense file too, which is a bigger engagement.
- **The workbook file is committed, the database is not.** The `.gitignore` excludes `*.db`, the recalc scratch folder, and `__pycache__`. It does not exclude the workbook, which is committed on purpose so a clone can open the deliverable immediately; rebuild it with `src/build_workbook.py` after changing data so the committed copy stays current.

None of these limits break the core promise. The owner gets clean facts, named defects, stock and supplier answers, and money that reconciles from raw file to workbook, with tests that run the same way next month. The limits mark where this starter pack ends and a bigger engagement would begin.

## 13. File structure

The repo on GitHub holds 49 files, including this document and the workbook. One more file exists in my local copy only: the warehouse database. It is binary and rebuildable, so it stays out of the repo, and the scripts rebuild it. I mark it local-only below so the list is honest about both places.

```text
p24-data-warehouse-starter-pack/
├── README.md                  Project summary, headline numbers,
│                              and reproduce steps
├── DOCUMENTATION.md           This document
├── PACKAGE-NOTE.md            Service tiers and what is not included
├── LICENSE                    Licence file
├── requirements.txt           openpyxl, pinned
├── .gitignore                 Database and recalc-copy rules
├── data/
│   ├── README.md              Data dictionary, planted defects,
│   │                          and known quirks
│   ├── raw/
│   │   ├── sales_SAMPLE.csv       600 SAMPLE sale lines,
│   │   │                          592 clean + 8 defects
│   │   ├── purchases_SAMPLE.csv   180 SAMPLE purchase lines
│   │   └── products_SAMPLE.csv    40 SAMPLE products,
│   │                              8 categories
│   └── processed/
│       ├── fact_sales.csv         592 clean sale lines with
│       │                          profit and margin
│       ├── fact_purchases.csv     180 purchase lines
│       ├── mart_inventory.csv     40 products, stock and value
│       ├── mart_supplier_spend.csv 8 suppliers, spend and share
│       ├── sales_by_category.csv  8 category rows
│       ├── sales_by_month.csv     6 month rows
│       └── warehouse.db           SQLite warehouse, 15 tables
│                                  (local-only, rebuildable)
├── outputs/
│   ├── dq_report.md           Findings report: tests, defects,
│   │                          reconciliation
│   ├── test_results.json      Machine-readable test results
│   └── warehouse_health_SAMPLE.xlsx
│                              5-sheet live-formula workbook
│                              (in repo, rebuilt by script)
├── sql/
│   ├── schema.sql             Raw landing tables + star schema
│   ├── stg_sales.sql          Sales staging: 4 rejection guards
│   ├── stg_purchases.sql      Purchases staging guards
│   ├── stg_products.sql       Product master guards
│   ├── int_sales_enriched.sql Joins + COGS + profit + margin
│   ├── load_dimensions.sql    dim_product, dim_customer,
│   │                          dim_supplier, dim_date
│   ├── mart_sales.sql         Loads fact_sales + fact_purchases
│   ├── mart_inventory.sql     Stock per product + status rule
│   ├── mart_supplier_spend.sql Spend and share per supplier
│   └── tests/
│       ├── t01_raw_duplicate_lines.sql
│       ├── t02_raw_nonpositive_qty.sql
│       ├── t03_raw_unknown_product.sql
│       ├── t04_raw_wrong_line_total.sql
│       ├── t05_stg_no_duplicates.sql
│       ├── t06_stg_positive_qty.sql
│       ├── t07_stg_product_exists.sql
│       ├── t08_stg_totals_correct.sql
│       ├── t09_fact_grain.sql
│       ├── t10_fact_no_null_keys.sql
│       ├── t11_fact_totals_reconcile.sql
│       ├── t12_dim_date_coverage.sql
│       ├── t13_dim_product_scd_type1.sql
│       ├── t14_fact_no_stale_dates.sql
│       ├── t15_inventory_nonnegative.sql
│       └── t16_fact_purchases_reconcile.sql
└── src/
    ├── generate_data.py       Writes the SAMPLE CSV files,
    │                          seed 20261120
    ├── build_warehouse.py    Runs schema + models in order,
    │                          exports processed CSV files
    ├── run_tests.py           Runs the 16 SQL tests, writes
    │                          test_results.json
    ├── build_workbook.py      Builds the 5-sheet workbook with
    │                          live formulas
    └── checks.py              201 checks over data, warehouse,
                               workbook, recalc, and reports
```
