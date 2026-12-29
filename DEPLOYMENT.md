# Private reviewer deployment

## Access

FastAPI serves web/dist and /api on the same origin. This keeps the browser sign-in in front of both the UI and every data endpoint. The review build uses one shared username, `reviewer`. Set SAR_REVIEW_PASSWORD to a unique high-entropy ASCII secret of at least 16 characters in the host's secret settings. Deliver it separately to the reviewer. Use HTTPS. Keep passwords out of URLs, browser build settings, logs and Git.

With SAR_HOSTED=1 or RENDER set, startup fails without a password. With no password in development, only loopback requests are allowed. The public /healthz endpoint returns a status only. A shared preview login gives access to the same enquiry list. Use test contact details. Rotate the secret and restart the service at the end of the review.

## Render reviewer preview

The Blueprint deploys one web service and a private PostgreSQL database. Keep the generated SAR_REVIEW_PASSWORD in Render. For a release run `python -m api.publish outputs/jobs-v1` locally and enter only its SHA-256 fingerprint in SAR_RELEASE_SHA256. Verify the protected HTTPS service address in the Render dashboard. Run `python -m api.publish outputs/jobs-v1 --origin https://YOUR-SERVICE.onrender.com` with that origin. The command checks for anonymous denial and transfers the reconciled API response directly over HTTPS. The service rejects any other payload and locks the import after the first write. It reloads the exact release from the database on startup. The private workbook stays on the local drive.

For the single shared preview, keep automatic deployments off. Check the proposed Git commit before approving any revision because a new build can access service environment values. The Free database has a 30-day lifetime. Save needed CRM data or change plans before it expires.

## Alternative private file mount

1. Confirm the assignment owner's permission to host the release dataset. The browser can read customer and sales names. Use a private mount at SAR_DATA containing jobs_working.csv, financial_impact_inr.csv, excluded_duplicates.csv, job_exceptions.csv, job_quality.md. The private files must exist before startup. Keep them out of web/dist.
2. Use the repository root. For a container host, build the checked-in Dockerfile. Set SAR_HOSTED=1, SAR_REVIEW_PASSWORD and SAR_DATA. The image uses port 8000 by default and reads /private/jobs. Run as UID 10001 with read access to the approved files and write access to the database volume if using SQLite. Use /healthz to check startup. The server verifies GP and row counts when it loads the snapshot.
3. For PostgreSQL, set DATABASE_URL in the server secret store to the dedicated review database. The adapter creates sar_enquiries and enables row-level security. The current connection needs table creation and ownership privileges. For the SQLite option set SAR_DB on a writable persistent volume. A temporary instance filesystem will lose enquiries across redeployments.
4. Use one HTTPS origin for the app and API. For a split frontend release, the client uses relative /api calls. Proxy them to the protected backend and verify both origins. A frontend-only restriction leaves the direct API reachable.

## Verify the live build

- Check that an anonymous request to /api/jobs, /api/enquiries and / returns HTTP 401. Confirm that the browser prompts for reviewer credentials and renders all three pages after sign-in.

- Open the reviewer link in a fresh browser. Confirm that the expected access policy applies to the site and direct API requests.
- Compare revenue, cost, GP and shipment counts to the **approved** financial summary. Check the unresolved month and one filter combination. Download the filtered CSV and reconcile it with the table.
- Open the quality page and expand an issue. Confirm that example rows correspond to the release workbook.
- Use sample enquiries only. Check yesterday, today and tomorrow in India time. Confirm Won and Lost leave open follow-ups. Revisit after a restart and check that the stages persist.
- Record the live URL and release commit. Share the repository with the reviewer if it is private. Include the README and AI log links in the submission and verify the recipient and deadline from the original invitation.

## Verification

All 20 Python tests passed locally, including independent notebook checks, protected snapshot import and restart. Chrome verified the authenticated dashboard, filters, export, rankings, exceptions and CRM stages on a disposable SQLite file.

The Render service accepted the approved 1,385-job release over HTTPS. After redeployment, /healthz returned 200, unauthenticated requests to /, /api/jobs and /api/enquiries returned 401 and the closed release route returned 409. PostgreSQL restored the released snapshot. A signed-in reviewer should still verify the hosted CRM and export using the sign-in stored in Render. The shared login is for the assignment only.
