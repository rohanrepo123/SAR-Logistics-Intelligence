# SAR Logistics Intelligence

Open **Dashboard** to compare sales reps and zones by revenue and gross profit. Use **Exceptions** to see the shipments that need investigation. **Data quality** shows examples and reconciles headline figures. **Enquiries** lists follow-ups and tracks each lead through New, Quoted, Won and Lost.

## Source coverage and decisions

The brief describes about 1,500 freight jobs in a three-month CSV. The supplied workbook has 200 rows, spans a longer period and asks for a spreadsheet summary. I followed the web deliverable in the brief and used the fields available in the workbook.

| Stage | Rows | Revenue (INR) | Cost (INR) | Gross profit (INR) | GP % |
|---|---:|---:|---:|---:|---:|
| Parsed source | 200 | 88,248,592.01 | 59,955,657.77 | 28,292,934.24 | 32.06% |
| Unique shipments | 198 | 87,492,275.16 | 59,398,372.15 | 28,093,903.01 | 32.11% |

- Eight text amounts restored ₹3,989,557.13 to the numeric revenue subtotal. Two identical copies inflated revenue by ₹756,316.85 and GP by ₹199,031.23. I kept the first copy with an audit trail. Conflicting versions of one ID stop the import.
- All 196 supplied GP values matched revenue less cost. Four blank cells accounted for ₹517,044.25 of calculated GP before duplicate removal.
- Six dates admit two readings. The monthly chart covers 192 shipments. ₹2,753,932.19 remains in overall revenue under Unresolved.
- Six shipments lack a sales rep and two lack a customer. Grouping labels keep their amounts visible. I kept distinct zone codes for the same city because the workbook lacks a branch mapping.
- The 36 shipments awaiting confirmation remain in financial totals. The quality page shows affected rows, decisions and checks that require booking, billing, payment or delivery details.

## First run from a fresh checkout

Use Python 3.13, Node 22.12+ and pnpm. Obtain the workbook separately from the assignment owner. Keep the source, exports, executed notebook and CRM database private.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-api.txt
.venv\Scripts\python.exe -m shipments "D:\path\to\assignment.xlsx" outputs\phase2
pnpm --dir web install --frozen-lockfile
pnpm --dir web build
.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Open [the local app](http://127.0.0.1:8000). The API loads the snapshot at startup. See the [AI usage log](AI_USAGE.md) for development and review examples.

For hosting, access decisions and final checks, see the [deployment checklist](DEPLOYMENT.md).

## Local operations app

The verified snapshot belongs in outputs/phase2. To create it for the first time, follow the workbook instructions below. Use SAR_DATA to select a different snapshot directory. Restart the API after a snapshot change.

The current D: installation already has the frontend build and local API dependencies. From D:\SAR in PowerShell, start the app and open http://127.0.0.1:8000.

```powershell
$env:PYTHONNOUSERSITE = '1'
$env:PYTHONPATH = 'D:\SAR\.local\api'
$env:PATH = 'D:\Anaconda;D:\Anaconda\Library\bin;D:\Anaconda\Scripts;' + $env:PATH
$env:TEMP = $env:TMP = 'D:\SAR\.local\tmp'
D:\Anaconda\python.exe -B -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

For a fresh setup, install requirements-api.txt into a project Python environment and use that interpreter. Build the static UI from web with Node 22.12+ and pnpm using `pnpm install --frozen-lockfile` and `pnpm build`. FastAPI serves web/dist and the API together. For UI development, `pnpm dev` proxies API requests to port 8000.

The dashboard calculates margin from summed gross profit and revenue. Month filters use shipment dates. Unresolved dates stay in total KPIs, with a separate filter for review. Zone labels come from the workbook. The data quality page reconciles the full source workbook independently of the current selection.

Enquiries persist in .local/crm.sqlite3 by default. SAR_DB overrides that path. Open follow-ups use India time and exclude Won and Lost. This local version shares a single enquiry list. For production I would use Supabase PostgreSQL with a server-side DATABASE_URL and a restricted database role. The PostgreSQL adapter creates the table and enables row-level security. Before multi-user use, add Supabase Auth, store a verified owner ID, enforce ownership on reads and writes, and test isolation with two accounts. The current endpoints have no login. Keep the app on loopback while using private data.

## Prepare the snapshot

Run from D:\SAR in PowerShell. The local Anaconda environment already contains the packages in requirements-test.txt. The command reads the original workbook and writes a new snapshot. Choose a fresh destination for each run. The pipeline rejects an existing destination and publishes the directory only after reloading and checking the CSVs.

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

## Verify against Phase 1

With SAR_WORKBOOK set to the original assignment file, run the following from the same shell. The comparison runs the notebook in a fresh kernel with temporary exports, then compares all six files byte for byte. The fixed baseline applies to the original workbook. Leave SAR_WORKBOOK unset to run just the synthetic tests.

```powershell
$env:JUPYTER_RUNTIME_DIR = 'D:\SAR\.local\runtime'
$env:JUPYTER_CONFIG_DIR = 'D:\SAR\.local\config'
$env:JUPYTER_DATA_DIR = 'D:\SAR\.local\data'
$env:IPYTHONDIR = 'D:\SAR\.local\ipython'
$env:MPLCONFIGDIR = 'D:\SAR\.local\mpl'
$env:XDG_CACHE_HOME = 'D:\SAR\.local\cache'
D:\Anaconda\python.exe -B -m unittest discover -s tests -v
```

Install requirements-test.txt for the full suite. Set SAR_DATA to the original cleaned directory for the API totals check. With both private inputs available the suite runs 12 tests. For a synthetic-only run, leave both SAR_WORKBOOK and SAR_DATA unset. The notebook assumes a D: working directory and Python kernel.

## Browser check

Build web/dist, install Chrome and set SAR_DATA to the snapshot directory. The test starts its own loopback API and creates a separate SQLite database under .local. It creates three sample enquiries, checks the date filters, changes stages and restarts the server before opening a fresh mobile session.

```powershell
$env:SAR_PYTHON = (Resolve-Path .venv\Scripts\python.exe).Path
$env:SAR_DATA = (Resolve-Path outputs\phase2).Path
pnpm --dir web test:browser
```

## With another week

1. Ask two branches to confirm the six dates, the origin code and missing owners. Measure how the corrections change monthly and salesperson rankings.
2. Request the job extract described in the brief. Check invoice and payment chronology and agree on the ageing cutoff before adding collections KPIs.
3. Add per-owner access and test it across two accounts. Observe a zonal head using the filters and exceptions in a timed review.
