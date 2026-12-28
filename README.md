# Shipment data preparation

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
