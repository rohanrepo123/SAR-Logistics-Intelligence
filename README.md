# Shipment data preparation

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
