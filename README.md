# SAR Logistics Intelligence

[Open the protected Render dashboard](https://sar-logistics-review.onrender.com) · [Data cleaning notebook](02_jobs_audit.ipynb) · [AI usage log](AI_USAGE.md)

Sign in with the reviewer credentials provided separately. On a cold start, allow about a minute for the first response. Enquiries use a shared review database. Enter only fictional contact information.

Use **Dashboard** to filter by booking month, zone, branch, salesperson, mode and direction. The performance table groups by zone, branch or salesperson and sorts by revenue or GP. Select **Exceptions** to inspect losses, overdue invoices and delivered jobs that need billing. CSV export follows the selected filters, record search and exception view. **Data quality** covers the whole workbook. **Enquiries** tracks sales follow-ups.

## Job dataset and financial bridge

The replacement workbook matches the PDF's job schema. [02_jobs_audit.ipynb](02_jobs_audit.ipynb) documents the assumptions. The job pipeline uses the original workbook directly. All INR values below use estimated FX.

| Stage | Jobs | Revenue (INR) | Cost (INR) | GP (INR) | GP % |
|---|---:|---:|---:|---:|---:|
| Source | 1,530 | 371,488,559.31 | 318,367,229.89 | 53,121,329.42 | 14.30% |
| Unique jobs | 1,500 | 363,708,359.41 | 312,142,159.96 | 51,566,199.45 | 14.18% |
| Excluding 115 cancellations | 1,385 | 361,354,159.41 | 310,037,159.96 | 51,316,999.45 | 14.20% |

- Exclude only later exact copies. A conflicting job number stops the run. Ten cancellations carry financial values. Branch finance should check reversals and any actual cancellation fees.
- The workbook implies ₹83 per USD and ₹22.60 per AED. All 240 foreign amounts round-trip through the observed ₹10 pattern. These are workbook estimates. Confirm the effective rates with finance. Calculations store integer paise and compute aggregate GP % from total GP divided by total revenue.
- Interpret text as day/month/year. For native Excel dates with day 9 through 12, trial a day/month reversal. This resolves 146 negative invoice-to-payment intervals. Eleven early invoices still need confirmation. One active booking falls outside September–November 2026. Its value stays under Unresolved.
- The mean of 449 valid paid intervals is 42.66 days. Use 15 December 2026, the latest interpreted payment, as a provisional reporting cutoff. There are 20 negative-GP jobs, 175 unpaid invoices older than 60 days and 18 delivered jobs without invoices. The three categories overlap on 209 distinct jobs.
- For all issues, example Excel row numbers, handling and branch follow-up, see **Data quality**. The private export job_quality.md contains the same review.

## First run from a fresh checkout

Use Python 3.13, Node 22.12+ and pnpm. Obtain the replacement workbook from the assignment owner. Keep the source, exports, executed notebook and CRM database private.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-api.txt
$env:SAR_JOBS_WORKBOOK = 'D:/AI Product Engineer Assignment_Dataset.xlsx'
.venv\Scripts\python.exe -m jobs $env:SAR_JOBS_WORKBOOK outputs\jobs-v1
pnpm --dir web install --frozen-lockfile
pnpm --dir web build
.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Open [the local app](http://127.0.0.1:8000). The API checks counts and totals before serving /api/jobs. The [AI usage log](AI_USAGE.md) and [deployment checklist](DEPLOYMENT.md) describe review and release steps.

## Local operations app

The verified job snapshot belongs in outputs/jobs-v1. Create it using the jobs command above. Use SAR_DATA to select a different snapshot directory. Restart the API after a snapshot change.

The current D: installation already has the frontend build and local API dependencies. From D:\SAR in PowerShell, start the app and open http://127.0.0.1:8000.

```powershell
$env:PYTHONNOUSERSITE = '1'
$env:PYTHONPATH = 'D:\SAR\.local\api'
$env:PATH = 'D:\Anaconda;D:\Anaconda\Library\bin;D:\Anaconda\Scripts;' + $env:PATH
$env:TEMP = $env:TMP = 'D:\SAR\.local\tmp'
D:\Anaconda\python.exe -B -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

For a fresh setup, install requirements-api.txt into a project Python environment and use that interpreter. Build the static UI from web with Node 22.12+ and pnpm using `pnpm install --frozen-lockfile` and `pnpm build`. FastAPI serves web/dist and the API together. For UI development, `pnpm dev` proxies API requests to port 8000.

The dashboard calculates margin from summed gross profit and revenue. Month filters use booking dates. Unresolved dates stay in total KPIs, with a separate filter for review. Zone labels come from the workbook. The data quality page reconciles the full source workbook independently of the current selection.

Enquiries persist in .local/crm.sqlite3 by default. SAR_DB overrides that path. Open follow-ups use India time and exclude Won and Lost. This local version shares a single enquiry list. For production I would use Supabase PostgreSQL with a server-side DATABASE_URL and a restricted database role. The PostgreSQL adapter creates the table and enables row-level security. Before multi-user use, add Supabase Auth, store a verified owner ID, enforce ownership on reads and writes, and test isolation with two accounts. The review build can require one shared browser sign-in for both the site and API. Set SAR_REVIEW_PASSWORD on the server and use the username reviewer over HTTPS. Use synthetic contact details in the shared enquiry list. See [reviewer setup](DEPLOYMENT.md) for the access boundary and restart checks.

## Earlier shipment regression fixture

Use this only for the old notebook comparison. The live app reads outputs/jobs-v1.

Run from D:\SAR in PowerShell. The local Anaconda environment already contains the packages in requirements-test.txt. The original shipment pipeline is retained for regression comparisons only. The command reads the earlier workbook and writes a new snapshot. Choose a fresh destination for each run. The pipeline rejects an existing destination and publishes the directory only after reloading and checking the CSVs.

```powershell
$env:PYTHONNOUSERSITE = '1'
$env:PATH = 'D:\Anaconda;D:\Anaconda\Library\bin;D:\Anaconda\Scripts;' + $env:PATH
$env:TEMP = $env:TMP = 'D:\SAR\.local\tmp'
New-Item -ItemType Directory -Force -Path $env:TEMP | Out-Null
$env:SAR_WORKBOOK = 'D:\Copy of AI Product Engr_Assignment_Dataset.xlsx'
D:\Anaconda\python.exe -B -m shipments $env:SAR_WORKBOOK outputs\phase2
```

Use shipments_clean.csv for analysis. The _paise columns store integer hundredths of an INR. Calculate aggregate margin from total GP and total revenue. Use sales_rep_group, customer_group and shipment_month for full attribution including unresolved values. The location code and city describe the workbook labels. Regional and branch mappings still require confirmation.

The financial summary reconciles source rows, excluded copies and retained shipments. The quality report explains decisions and links to Excel row numbers. The flagged file records every issue and the review queue lists open questions on included shipments. Keep exports and executed notebook outputs private.

## Regression checks

Set SAR_WORKBOOK to the earlier workbook, SAR_JOBS_WORKBOOK to the replacement file and SAR_DATA to the job snapshot. The job test runs 02_jobs_audit in a fresh kernel and compares all nine exports. The earlier shipment test runs independently. The comparison runs the notebook in a fresh kernel with temporary exports, then compares all six files byte for byte. The fixed baseline applies to the original workbook.

```powershell
$env:JUPYTER_RUNTIME_DIR = 'D:\SAR\.local\runtime'
$env:JUPYTER_CONFIG_DIR = 'D:\SAR\.local\config'
$env:JUPYTER_DATA_DIR = 'D:\SAR\.local\data'
$env:IPYTHONDIR = 'D:\SAR\.local\ipython'
$env:MPLCONFIGDIR = 'D:\SAR\.local\mpl'
$env:XDG_CACHE_HOME = 'D:\SAR\.local\cache'
D:\Anaconda\python.exe -B -m unittest discover -s tests -v
```

Install requirements-test.txt for the full suite. Set SAR_DATA to the job snapshot directory for the API totals check. With both workbooks and the job snapshot available the suite runs 20 tests. For a synthetic-only run, leave SAR_WORKBOOK, SAR_JOBS_WORKBOOK and SAR_DATA unset. The notebook assumes a D: working directory and Python kernel.

## Browser check

Build web/dist, install Chrome and set SAR_DATA to the snapshot directory. The test starts its own loopback API and creates a separate SQLite database under .local. It creates three sample enquiries, checks the date filters, changes stages and restarts the server before opening a fresh mobile session.

```powershell
$env:SAR_PYTHON = (Resolve-Path .venv\Scripts\python.exe).Path
$env:SAR_DATA = (Resolve-Path outputs\jobs-v1).Path
pnpm --dir web test:browser
```

## With another week

1. Confirm ambiguous native Excel dates and branch zone assignments, then compare monthly rankings.
2. Obtain finance-approved exchange rates, an explicit reporting cutoff and cancellation policy. Reconcile operating GP with the ledger.
3. Add per-owner access and test it across two accounts. Observe a zonal head using the filters and exceptions in a timed review.
