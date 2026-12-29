"""Audit tables, including the source-to-operating reconciliation."""

import pandas as pd
from .cleaning import fields, cutoff, rates

amounts = ["revenue_minor", "cost_minor", "gp_minor"]


def financials(frame):
    sums = frame.groupby("currency")[amounts].sum()
    if not (sums.revenue_minor - sums.cost_minor).equals(sums.gp_minor):
        raise ValueError("Currency reconciliation failed")
    result = sums.div(100).rename(columns=lambda c: c.removesuffix("_minor"))
    result.insert(0, "rows", frame.groupby("currency").size())
    result["gp_pct"] = 100 * sums.gp_minor / sums.revenue_minor.replace(0, float("nan"))
    return result


def date_audit(frame):
    booking, invoice, payment = (frame[f] for f in fields)
    days = (payment - invoice).dt.days
    return {
        "first_booking": str(booking.min().date()),
        "last_booking": str(booking.max().date()),
        "invoice_before_booking": int((invoice < booking).sum()),
        "payment_before_invoice": int((payment < invoice).sum()),
        "payment_before_booking": int((payment < booking).sum()),
        "paid_pairs": days.count(),
        "mean_days_diagnostic": days.mean(),
        "unpaid_over_60_at_2026_12_15": int(
            (invoice.notna() & payment.isna() & (cutoff - invoice).dt.days.gt(60)).sum()
        ),
    }


def headline(frame):
    rev = int(frame.revenue_paise.sum())
    cost = int(frame.cost_paise.sum())
    gp = int(frame.gp_paise.sum())
    if rev - cost != gp:
        raise ValueError("GP mismatch")
    return [
        len(frame),
        rev / 100,
        cost / 100,
        gp / 100,
        100 * gp / rev if rev else None,
    ]


def build_reports(
    raw, copies, jobs, stored, candidate, flags, export, converted, view, exceptions
):
    active = view.in_operating_totals
    unique = converted.loc[~copies]
    trial_flags = flags[
        ["possible_early_invoice_after_trial", "possible_early_payment_after_trial"]
    ].copy()
    trial_flags.columns = ["invoice_before_booking", "payment_before_booking"]
    links = raw.loc[copies, ["job_no", "currency"]].copy()
    links["retained_row"] = links.job_no.map(
        jobs.reset_index().set_index("job_no").excel_row
    )
    stages = {
        "Source": raw,
        "Removed copies": raw.loc[copies],
        "Unique": jobs,
        "Non-cancelled scenario": jobs.loc[jobs.status.ne("Cancelled")],
    }
    bridge = pd.concat(
        {k: financials(v) for k, v in stages.items()}, names=["stage", "currency"]
    )
    scenarios = pd.DataFrame(
        {
            "Excel as stored": date_audit(stored),
            "Day/month swap trial": date_audit(candidate),
        }
    ).T
    summary = pd.DataFrame(
        {
            "jobs": flags.sum(),
            "sample_excel_rows": [
                ", ".join(map(str, jobs.index[m][:3])) for _, m in flags.items()
            ],
        }
    )
    tables = {
        "job_candidates": export.reset_index(),
        "excluded_duplicates": links.reset_index(),
        "currency_reconciliation": bridge.reset_index(),
        "date_scenarios": scenarios.rename_axis("scenario").reset_index(),
        "issue_counts": summary.rename_axis("issue").reset_index(),
    }
    populations = {
        "All rows at estimated FX": converted,
        "Less repeat copies": converted.loc[copies],
        "Distinct jobs": unique,
        "Less cancellations": unique.loc[~active],
        "Operating view": unique.loc[active],
    }
    impact = pd.DataFrame(
        {label: headline(frame) for label, frame in populations.items()},
        index=["jobs", "revenue_inr", "cost_inr", "gp_inr", "gp_pct"],
    ).T
    tables.update(
        {
            "jobs_working": view.reset_index(),
            "financial_impact_inr": impact.rename_axis("stage").reset_index(),
            "job_exceptions": view.loc[exceptions.any(axis=1)].reset_index(),
        }
    )
    paid = view.loc[active, "payment_days"].dropna()
    average = f"{paid.mean():.2f}" if len(paid) else "N/A"
    decisions = [
        (
            "Exact repeats",
            copies,
            "Exclude later copies after all fields agree. Ask operations to check repeat imports.",
        ),
        (
            "USD or AED",
            flags.foreign_currency,
            "Convert with the inferred workbook rates. Finance should supply approved rates and dates.",
        ),
        (
            "Date sensitivity",
            flags.date_interpretation_changes,
            "Keep both readings. Request ISO dates from the branches.",
        ),
        (
            "Early invoices as stored",
            flags.invoice_before_booking,
            "Compare both interpretations before investigating a billing sequence.",
        ),
        (
            "Early payments as stored",
            flags.payment_before_invoice,
            "The trial resolves these. Ask finance to verify imported day and month.",
        ),
        (
            "Payment before booking as stored",
            flags.payment_before_booking,
            "Check both dates against the job log.",
        ),
        (
            "Early invoice after trial",
            trial_flags.invoice_before_booking,
            "Keep and flag. Ask billing to verify the booking and invoice dates.",
        ),
        (
            "Early payment vs booking after trial",
            trial_flags.payment_before_booking,
            "Ask billing to confirm the original job dates.",
        ),
        (
            "Unresolved month",
            view.booking_month.eq("Unresolved"),
            "Keep outside monthly rankings pending confirmation.",
        ),
        (
            "Pune zone discrepancy",
            flags.zone_differs_from_branch_majority,
            "Keep submitted zone. Ask operations for the branch master.",
        ),
        (
            "Cancelled with amounts",
            flags.cancelled_with_amount,
            "Separate from operations. Ask finance about fees and reversals.",
        ),
        (
            "Negative GP",
            exceptions.negative_gp,
            "Retain losses. Ask sales to check pricing and costs.",
        ),
        (
            "Unpaid over 60 days",
            exceptions.unpaid_over_60,
            "Ask collections for settlement updates and confirm the cutoff.",
        ),
        (
            "Delivered without invoice",
            exceptions.delivered_no_invoice,
            "Ask billing for invoice references and dates.",
        ),
        (
            "In transit without invoice",
            flags.in_transit_no_invoice,
            "Keep pending. Confirm when billing is required.",
        ),
    ]
    lines = [
        "# Job quality review",
        "",
        "Working estimates in INR. GP equals revenue less cost. Margin uses total GP divided by total revenue.",
        "The workbook supports estimated rates of 83 INR/USD and 22.60 INR/AED through the ten-rupee pattern. Finance approval is pending.",
        "",
        "Stage | Rows | Revenue | Cost | GP | GP %",
        "---|---:|---:|---:|---:|---:",
    ]
    for label, row in impact.iterrows():
        lines.append(
            f"{label} | {row.jobs:.0f} | {row.revenue_inr:,.2f} | {row.cost_inr:,.2f} | {row.gp_inr:,.2f} | {row.gp_pct:.2f}%"
        )
    lines.extend(
        [
            "",
            "The two deduction lines show positive amounts to subtract. The operating view excludes cancelled jobs.",
            "Date assumptions affect timing and ageing. They have zero impact on all-period revenue and GP.",
            f"All {len(paid)} paid jobs contribute to the provisional average of {average} days. Ageing uses 15 December 2026.",
            "",
            "Issue | Count | Source rows (examples) | Handling and follow-up",
            "---|---:|---|---",
        ]
    )
    for title, mask, reason in decisions:
        examples = ", ".join(map(str, mask.index[mask][:3]))
        lines.append(f"{title} | {mask.sum()} | {examples} | {reason}")
    return tables, "\n".join(lines)
