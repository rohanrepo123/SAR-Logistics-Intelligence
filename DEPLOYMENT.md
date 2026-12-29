# Release checklist for the assignment

## Decide what the reviewer may see

The browser receives all shipment rows from /api/jobs, including customer and rep names. An unlisted link still gives access to anyone who has it. The private snapshot and credentials stay outside Git. Confirm the permitted audience before providing a hosted snapshot. For a private review, apply access controls to both the frontend and the API. For a public demonstration, agree on an approved release dataset and label the scope in the app.

## Prepare the three services

1. **Supabase PostgreSQL.** Provision a dedicated database or schema for the review. Put the PostgreSQL connection string in the API service's DATABASE_URL secret. The current startup code creates sar_enquiries and enables row-level security. Its database role needs the corresponding table creation and ownership privileges. The app currently uses one shared list. Enabling database RLS alone cannot distinguish salespeople using a shared server connection.
2. **Render API.** Use the repository root with Python 3.13. Install dependencies with `python -m pip install -r requirements-api.txt`. Supply the approved snapshot privately and set SAR_DATA to its directory. The API reads jobs_working.csv, financial_impact_inr.csv, excluded_duplicates.csv, job_exceptions.csv, job_quality.md at startup. Use `python -m uvicorn api.main:app --host 0.0.0.0 --port $PORT`. A missing or mismatched snapshot can prevent startup. Verify the first query reads the expected database after a restart.
3. **Vercel frontend.** Set the root to web, install with `pnpm install --frozen-lockfile`, build with `pnpm build` and serve dist. Proxy /api/:path* to the actual Render HTTPS origin with the same path. The browser requests relative URLs. Verify GET, POST and PATCH through the reviewer URL. Keep database credentials server-side.

## Verify the live build

- Open the reviewer link in a fresh browser. Confirm that the expected access policy applies to the site and direct API requests.
- Compare revenue, cost, GP and shipment counts to the **approved** financial summary. Check the unresolved month and one filter combination. Download the filtered CSV and reconcile it with the table.
- Open the quality page and expand an issue. Confirm that example rows correspond to the release workbook.
- Use sample enquiries only. Check yesterday, today and tomorrow in India time. Confirm Won and Lost leave open follow-ups. Revisit after a restart and check that the stages persist.
- Record the live URL and release commit. Share the repository with the reviewer if it is private. Include the README and AI log links in the submission and verify the recipient and deadline from the original invitation.

## Evidence available locally

The private workbook suite passed 16 Python tests, including notebook equivalence and API totals. Chrome checks covered the dashboard, exceptions, export, quality page and enquiry tracker. The restart test used SQLite. PostgreSQL persistence, hosted routing and remote access controls require live verification.
