"""Notebook audit tables and quality report."""

import pandas as pd
from .cleaning import margin


def summary(frame):
    revenue = int(frame.revenue_paise.sum())
    cost = int(frame.cost_paise.sum())
    gp = int(frame.gp_paise.sum())
    if gp != revenue - cost:
        raise ValueError("Financial totals do not reconcile")
    return dict(
        rows=len(frame),
        revenue_inr=revenue / 100,
        cost_inr=cost / 100,
        gp_inr=gp / 100,
        gp_pct=margin(gp, revenue),
    )


def coverage(frame):
    groups = {
        "Unassigned sales rep": frame.sales_rep.isna(),
        "Unknown customer": frame.customer.isna(),
        "Unresolved date": frame.shipment_date.isna(),
        "Origin code needs review": frame.route_review,
    }
    review = pd.DataFrame(groups)
    review["Any open question"] = review.any(axis=1)
    return pd.DataFrame({k: summary(frame.loc[v]) for k, v in review.items()}).T


def review_queue(data, issues):
    reasons = [
        "ambiguous_date",
        "invalid_date",
        "missing_customer",
        "missing_rep",
        "route_length",
        "gp_disagreement",
    ]
    pending = issues.loc[data.index, reasons]
    queue = data.loc[
        pending.any(axis=1), ["shipment_id", "revenue_paise", "gp_paise"]
    ].copy()
    queue["review_reasons"] = pending.loc[queue.index].apply(
        lambda row: ", ".join(row.index[row.astype(bool)]), axis=1
    )
    return queue


def build_reports(raw, clean, flags, money):
    extra = flags.excluded_copy
    totals = pd.DataFrame.from_dict(
        {
            "All source rows": summary(money),
            "Excluded copies": summary(money.loc[extra]),
            "Unique shipments": summary(clean),
        },
        orient="index",
    )

    actions = {
        "duplicate_group": "Link identical records by ID. Confirm one shipment per ID with operations.",
        "excluded_copy": "Exclude the later identical copy from totals. Retain the first.",
        "text_revenue": "Parse the INR amount to preserve revenue. Request numeric cells.",
        "text_date": "Parse unique calendar matches. Ask branches for ISO dates.",
        "ambiguous_date": "Confirm the month with operations. Keep in overall totals under Unresolved.",
        "invalid_date": "Request a valid date. Keep out of dated groups.",
        "zone_case": "Standardize capitalization and retain the location code.",
        "missing_customer": "Ask the branch for the customer. Keep the sale unattributed.",
        "missing_rep": "Ask the branch for the owner. Include in Unassigned.",
        "missing_gp": "Calculate from verified inputs. Ask finance to check the missing GP cells.",
        "gp_disagreement": "Keep both values and review with finance. Use calculated GP.",
        "negative_gp": "Retain and check the loss with sales.",
        "zero_revenue": "Keep GP and leave percentage blank. Check billing.",
        "route_length": "Verify the six-character origin against the route master. Preserve spelling.",
    }
    for field in ["revenue_paise", "cost_paise", "gp_pct"]:
        actions["extreme_" + field] = (
            "Review the amount or margin with finance. Retain the shipment."
        )
    if set(actions) != set(flags):
        raise ValueError("Review issue definitions")
    report = pd.DataFrame(
        [
            {
                "issue": key,
                "source_rows": int(mask.sum()),
                "unique_shipments": int(mask.loc[clean.index].sum()),
                "example_excel_rows": ", ".join(map(str, raw.index[mask][:3])),
                "decision": actions[key],
            }
            for key, mask in flags.items()
        ]
    )
    lookup = clean.set_index("shipment_id")[["shipment_date", "date_status", "zone"]]
    audit = raw.join(lookup, on="shipment_id").join(money)
    audit["zone_standard"] = audit.pop("zone")
    audit["included"] = ~extra
    audit["issues"] = flags.apply(
        lambda row: ", ".join(row.index[row.astype(bool)]), axis=1
    )
    flagged = audit.loc[flags.any(axis=1)].copy()

    queue = review_queue(clean, flags)
    impact = coverage(clean)
    numeric_only = pd.to_numeric(raw.revenue_raw, errors="coerce")
    monthly = clean.groupby("shipment_month").revenue_paise.sum() / 100
    review_notes = [
        "## Financial impact of import choices",
        "",
        f"Numeric-only import to final revenue changes the total by INR {clean.revenue_paise.sum()/100-numeric_only.sum():,.2f}.",
        f"Populated source GP to final GP changes the total by INR {(clean.gp_paise.sum()-money.reported_gp_paise.sum())/100:,.2f}.",
        f"Numeric revenue cells alone total INR {numeric_only.sum():,.2f}. "
        f"Parsing text restores INR {money.loc[numeric_only.isna(),'revenue_paise'].sum()/100:,.2f} before duplicate exclusions.",
        "Source GP is incomplete. The comparison uses the same GP formula for every row.",
        "",
        "## Open source questions",
        "",
        f"{len(queue)} shipments need review. All remain in overall financial totals. Issue counts overlap.",
        "Request original dates, ownership, customer names and confirmation of the origin code from the branches.",
        "Use Unassigned and Unknown customer for grouping only. Preserve the missing values in the underlying fields.",
        "",
        "Question | Shipments | Revenue (INR) | GP (INR)",
        "---|---:|---:|---:",
    ]
    for label, row in impact.iterrows():
        review_notes.append(
            f"{label} | {row.rows:.0f} | {row.revenue_inr:,.2f} | {row.gp_inr:,.2f}"
        )
    review_notes.extend(
        [
            "",
            f"## Findings across {len(flagged)} flagged source rows",
            "Counts overlap. Examples refer to Excel rows in flagged_records.csv.",
            "",
        ]
    )
    words = "zero one two three four five six seven eight nine".split()

    def count_label(number):
        return words[number] if number < len(words) else str(number)

    texts = int(flags.text_revenue.sum())
    blanks = int(raw.gp_raw.isna().sum())
    text_amounts = (
        "one text amount" if texts == 1 else f"the {count_label(texts)} text amounts"
    )
    missing = (
        "One blank accounts"
        if blanks == 1
        else f"{count_label(blanks).capitalize()} blanks account"
    )
    lines = [
        "# Shipment data quality",
        "",
        "Raw Data sheet. All financial amounts below are INR.",
        f"Revenue includes {text_amounts}. GP uses revenue less cost at both stages.",
        "One shipment per ID is provisional. Only exact copies are excluded.",
        "",
        "Stage | Rows | Revenue | Cost | GP | GP%",
        "---|---:|---:|---:|---:|---:",
    ]
    for stage, row in totals.iterrows():
        lines.append(
            f"{stage} | {row.rows:.0f} | {row.revenue_inr:,.2f} | {row.cost_inr:,.2f} | {row.gp_inr:,.2f} | {row.gp_pct:.2f}%"
        )
    lines.extend(
        [
            "",
            f"Supplied GP on {money.reported_gp_paise.count()} rows totals {money.reported_gp_paise.sum()/100:,.2f}. "
            f"{missing} for {money.loc[raw.gp_raw.isna(),'gp_paise'].sum()/100:,.2f} of calculated GP.",
            f"Unresolved month revenue is {monthly.get('Unresolved', 0):,.2f}.",
            "Confirm region and branch mappings, booking dates, transport mode and direction.",
            "Status, invoice and payment dates are unavailable for collections and delivery checks.",
            "",
        ]
    )
    lines.extend(review_notes)
    for issue in report.itertuples():
        if issue.source_rows:
            lines.append(
                f"- **{issue.issue.replace('_',' ')}** ({issue.source_rows} rows). "
                f"Examples {issue.example_excel_rows}. {issue.decision}"
            )
    zero = report.loc[report.source_rows.eq(0), "issue"]
    if len(zero):
        lines.extend(["", "Checks with zero findings include " + ", ".join(zero) + "."])
    return {
        "shipments_clean.csv": clean.reset_index(),
        "flagged_records.csv": flagged.reset_index(),
        "quality_issues.csv": report,
        "financial_summary.csv": totals.rename_axis("stage").reset_index(),
        "review_queue.csv": queue.reset_index(),
        "data_quality_report.md": "\n".join(lines),
    }
