"""Shipment transformations extracted from the Phase 1 notebook."""

import re
from datetime import date, datetime
from decimal import Decimal
from numbers import Real

import pandas as pd


def duplicate_mask(frame):
    ids = frame.shipment_id
    if ids.isna().any() or not ids.astype("string").str.fullmatch(r"SHP\d+").all():
        raise ValueError("Missing or unexpected shipment ID")
    if frame.drop_duplicates().shipment_id.duplicated().any():
        raise ValueError("Conflicting versions of a shipment")
    return frame.duplicated()


def interpret_date(value):
    if isinstance(value, date) and pd.notna(value):
        return pd.Timestamp(value).normalize(), "native"
    candidates = set()
    if isinstance(value, str):
        for fmt in ("%d-%m-%Y", "%m-%d-%Y", "%d/%m/%Y", "%m/%d/%Y"):
            try:
                candidates.add(pd.Timestamp(datetime.strptime(value.strip(), fmt)))
            except ValueError:
                continue
    if len(candidates) == 1:
        return candidates.pop(), "parsed"
    return pd.NaT, "ambiguous" if candidates else "invalid"


def location(label):
    if (
        not isinstance(label, str)
        or label.count(" - ") != 1
        or not all(part.strip() for part in label.split(" - "))
    ):
        raise ValueError("Expected location code and city")
    code, city = label.split(" - ")
    return code.strip().upper(), city.strip().title()


def paise(value):
    if pd.isna(value):
        return None
    if isinstance(value, str):
        match = re.fullmatch(
            r"(?:INR\s+)?([+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?)", value.strip()
        )
        if not match:
            raise ValueError("Unrecognized INR amount")
        value = match.group(1).replace(",", "")
    elif isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError("Expected a numeric amount")
    amount = Decimal(str(value)) * 100
    if not amount.is_finite() or amount != amount.to_integral_value():
        raise ValueError("Review precision")
    return int(amount)


def margin(gp, revenue):
    return 100 * gp / revenue if revenue else None


def financials(frame):
    money = pd.DataFrame(index=frame.index)
    for source, target in [
        ("revenue_raw", "revenue_paise"),
        ("cost_raw", "cost_paise"),
        ("gp_raw", "reported_gp_paise"),
    ]:
        money[target] = pd.array([paise(v) for v in frame[source]], dtype="Int64")
    if money[["revenue_paise", "cost_paise"]].isna().any().any():
        raise ValueError("Incomplete revenue or cost")
    money["gp_paise"] = money.revenue_paise - money.cost_paise
    money["gp_delta_paise"] = money.reported_gp_paise - money.gp_paise
    money["gp_pct"] = 100 * money.gp_paise / money.revenue_paise.replace(0, pd.NA)
    return money


def extreme(values):
    low, high = values.quantile([0.25, 0.75])
    span = 1.5 * (high - low)
    return (values < low - span) | (values > high + span)


def clean_shipments(frame):
    if not frame.index.is_unique:
        raise ValueError("Source row numbers must be unique")
    copies = duplicate_mask(frame)
    frame = frame.copy()
    for field in ["customer", "sales_rep"]:
        frame[field] = frame[field].astype("string").str.strip().replace("", pd.NA)
    if not frame.containers.map(
        lambda n: isinstance(n, Real)
        and not isinstance(n, bool)
        and pd.notna(n)
        and n > 0
        and float(n).is_integer()
    ).all():
        raise ValueError("Invalid container count")
    if not frame.shipment_type.isin(["FCL", "LCL"]).all():
        raise ValueError("Unexpected shipment type")
    if not frame.tradelane.str.fullmatch(r"[A-Z]{5,6}-[A-Z]{5}", na=False).all():
        raise ValueError("Unexpected route format")
    amounts = financials(frame)
    calendar = pd.DataFrame(
        frame.date_raw.map(interpret_date).tolist(),
        index=frame.index,
        columns=["shipment_date", "date_status"],
    )
    zones = pd.DataFrame(
        frame.zone_raw.map(location).tolist(),
        index=frame.index,
        columns=["zone_code", "zone_city"],
    )
    if zones.groupby("zone_code").zone_city.nunique().gt(1).any():
        raise ValueError("Multiple cities for one location code")
    zone = zones.zone_code + " - " + zones.zone_city
    result = frame[
        [
            "shipment_id",
            "customer",
            "sales_rep",
            "tradelane",
            "shipment_type",
            "containers",
        ]
    ].copy()
    result["containers"] = result.containers.astype("int64")
    result["zone"] = zone
    result = result.join(calendar).join(amounts)
    result["shipment_month"] = result.shipment_date.dt.strftime("%Y-%m").fillna(
        "Unresolved"
    )
    flags = pd.DataFrame(
        {
            "duplicate_group": frame.shipment_id.duplicated(False),
            "excluded_copy": copies,
            "text_revenue": frame.revenue_raw.map(lambda x: isinstance(x, str)),
            "text_date": frame.date_raw.map(lambda x: isinstance(x, str)),
            "ambiguous_date": calendar.date_status.eq("ambiguous"),
            "invalid_date": calendar.date_status.eq("invalid"),
            "zone_case": frame.zone_raw.ne(zone),
            "missing_customer": frame.customer.isna(),
            "missing_rep": frame.sales_rep.isna(),
            "missing_gp": amounts.reported_gp_paise.isna(),
            "gp_disagreement": amounts.gp_delta_paise.ne(0).fillna(False),
            "negative_gp": amounts.gp_paise.lt(0),
            "zero_revenue": amounts.revenue_paise.eq(0),
            "route_length": frame.tradelane.str.match(r"[A-Z]{6}-"),
        }
    )
    clean = result.loc[~copies].copy()
    for field in ["revenue_paise", "cost_paise", "gp_pct"]:
        flags["extreme_" + field] = (
            extreme(clean[field]).reindex(frame.index, fill_value=False).fillna(False)
        )
    clean = clean.join(zones)
    clean["sales_rep_group"] = clean.sales_rep.fillna("Unassigned")
    clean["customer_group"] = clean.customer.fillna("Unknown customer")
    clean["gp_source"] = amounts.reported_gp_paise.isna().map(
        {True: "calculated", False: "matched"}
    )
    clean.loc[flags.gp_disagreement.loc[clean.index], "gp_source"] = "disputed"
    clean["route_review"] = flags.loc[clean.index, "route_length"]
    return clean, flags, amounts
