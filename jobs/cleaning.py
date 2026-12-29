"""Job-specific rules from 02_jobs_audit. Rates and dates apply to this workbook only."""

from datetime import date, datetime

import numpy as np
import pandas as pd

from shipments.cleaning import paise


def repeated_rows(frame):
    if not frame.job_no.str.fullmatch(r"SAR\d+", na=False).all():
        raise ValueError("Invalid job number")
    if frame.drop_duplicates().job_no.duplicated().any():
        raise ValueError("Conflicting versions of one job")
    return frame.duplicated()


fields = ["booking_date", "invoice_date", "payment_date"]


def parse_date(x, swap=False):
    if pd.isna(x):
        return pd.NaT
    if isinstance(x, date):
        if swap and 9 <= x.day <= 12:
            return pd.Timestamp(x.year, x.day, x.month)
        return pd.Timestamp(x)
    return pd.Timestamp(datetime.strptime(x, "%d/%m/%Y"))


def findings(frame, dates):
    single = frame.groupby("branch").zone.value_counts().unstack(fill_value=0)
    usual = single.idxmax(axis=1)
    return pd.DataFrame(
        {
            "zone_differs_from_branch_majority": frame.zone.ne(frame.branch.map(usual)),
            "foreign_currency": frame.currency.ne("INR"),
            "cancelled_with_amount": frame.status.eq("Cancelled")
            & (frame.revenue_minor.ne(0) | frame.cost_minor.ne(0)),
            "negative_gp": frame.gp_minor.lt(0),
            "delivered_no_invoice": frame.status.eq("Delivered")
            & dates.invoice_date.isna(),
            "in_transit_no_invoice": frame.status.eq("In transit")
            & dates.invoice_date.isna(),
            "payment_without_invoice": dates.payment_date.notna()
            & dates.invoice_date.isna(),
            "invoice_before_booking": dates.invoice_date.lt(dates.booking_date),
            "payment_before_invoice": dates.payment_date.lt(dates.invoice_date),
            "payment_before_booking": dates.payment_date.lt(dates.booking_date),
        }
    )


rates = {"INR": 100, "AED": 2260, "USD": 8300}


def verify_rates(jobs):
    inr = jobs.loc[jobs.currency.eq("INR"), ["revenue_minor", "cost_minor"]]
    if not inr.mod(1000).eq(0).all().all():
        raise ValueError("Revisit FX assumptions: INR amounts changed")
    inferred = {"INR": 100}
    for unit, lower, upper in [("USD", 60, 120), ("AED", 15, 35)]:
        values = (
            jobs.loc[jobs.currency.eq(unit), ["revenue_minor", "cost_minor"]]
            .to_numpy(dtype="int64")
            .ravel()
        )
        grid = np.arange(lower * 100, upper * 100 + 1)
        # cents times rate in paise, compared to a multiple of 100,000
        residual = abs((values[:, None] * grid + 50000) % 100000 - 50000)
        scores = (2 * residual <= grid).sum(axis=0)
        choices = grid[scores == len(values)]
        if len(choices) != 1:
            raise ValueError("No unique FX candidate. Obtain rates from finance.")
        inferred[unit] = int(choices[0])

    if inferred != rates:
        raise ValueError("Inferred rates differ from the workbook assumptions")


def to_inr(minor, currency):
    scaled = int(minor) * rates[currency]
    return (1 if scaled >= 0 else -1) * ((abs(scaled) + 50) // 100)


def convert(frame):
    result = frame.copy()
    for key in ("revenue", "cost"):
        result[key + "_paise"] = [
            to_inr(v, c) for v, c in zip(frame[key + "_minor"], frame.currency)
        ]
    result["gp_paise"] = result.revenue_paise - result.cost_paise
    return result


cutoff = pd.Timestamp("2026-12-15")


def collection_flags(invoice, payment, as_of):
    unpaid = invoice.notna() & payment.isna()
    age = (as_of - invoice).dt.days.where(unpaid)
    elapsed = (payment - invoice).dt.days
    return age, age.gt(60), elapsed.where(elapsed.ge(0) & payment.le(as_of))


def prepare_jobs(raw):
    copies = repeated_rows(raw)
    if set(raw.currency) != {"INR", "USD", "AED"}:
        raise ValueError(
            "Check supported currency coverage before using inferred rates"
        )
    if not raw.status.isin(["Booked", "In transit", "Delivered", "Cancelled"]).all():
        raise ValueError("Unknown job status")
    if (
        not raw["mode"].isin(["Air", "Sea"]).all()
        or not raw.direction.isin(["Import", "Export"]).all()
    ):
        raise ValueError("Check mode and direction")
    frame = raw.copy()
    for key in ["revenue", "cost"]:
        if not frame[key].map(type).isin([float, int]).all():
            raise ValueError("Invalid amount in " + key)
        frame[key + "_minor"] = frame[key].map(paise)
    frame["gp_minor"] = frame.revenue_minor - frame.cost_minor
    raw = frame
    jobs = raw.loc[~copies].copy()
    verify_rates(jobs)
    stored = jobs[fields].apply(lambda col: col.map(parse_date))
    candidate = jobs[fields].apply(lambda col: col.map(lambda x: parse_date(x, True)))
    changed = stored.ne(candidate) & stored.notna()
    flags = findings(jobs, stored)
    trial_flags = findings(jobs, candidate)
    flags["date_interpretation_changes"] = changed.any(axis=1)
    flags["possible_early_invoice_after_trial"] = trial_flags.invoice_before_booking
    flags["possible_early_payment_after_trial"] = trial_flags.payment_before_booking
    export = jobs.join(stored.add_suffix("_stored")).join(
        candidate.add_suffix("_trial")
    )
    export["review_reasons"] = flags.apply(
        lambda row: ", ".join(row.index[row]), axis=1
    )
    converted = convert(raw)
    unique = converted.loc[~copies].copy()
    active = unique.status.ne("Cancelled")
    view = (
        unique.drop(columns=fields)
        .join(candidate)
        .join(stored.add_suffix("_stored"))
        .join(changed.add_suffix("_adjusted"))
    )
    view["in_operating_totals"] = active
    view["fx_inr_per_unit"] = view.currency.map(rates) / 100
    view["gp_pct"] = (
        100 * view.gp_paise / view.revenue_paise.where(view.revenue_paise.ne(0))
    )
    view["booking_month"] = view.booking_date.dt.strftime("%Y-%m").where(
        view.booking_date.between("2026-09-01", "2026-11-30"), "Unresolved"
    )
    view["unpaid_days"], late, view["payment_days"] = collection_flags(
        view.invoice_date, view.payment_date, cutoff
    )
    exceptions = pd.DataFrame(
        {
            "negative_gp": view.gp_paise.lt(0),
            "unpaid_over_60": late,
            "delivered_no_invoice": view.status.eq("Delivered")
            & view.invoice_date.isna(),
        }
    )
    exceptions.loc[~active, :] = False
    view["exceptions"] = exceptions.apply(lambda x: ", ".join(x.index[x]), axis=1)
    view["review_reasons"] = export.review_reasons
    return (
        raw,
        copies,
        jobs,
        stored,
        candidate,
        flags,
        export,
        converted,
        view,
        exceptions,
    )
