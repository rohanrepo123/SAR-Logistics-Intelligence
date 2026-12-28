export type Shipment = {
  shipment_id: string;
  shipment_month: string;
  zone: string;
  sales_rep_group: string;
  shipment_type: string;
  tradelane: string;
  customer_group: string;
  revenue_paise: number;
  cost_paise: number;
  gp_paise: number;
  review_reasons: string;
};
export type DataSet = {
  textRevenue: number;
  missingGP: number;
  rows: Shipment[];
  issues: {
    issue: string;
    source_rows: number;
    unique_shipments: number;
    decision: string;
  }[];
  summary: {
    stage: string;
    rows: number;
    revenue_inr: number;
    cost_inr: number;
    gp_inr: number;
    gp_pct: number | null;
  }[];
  examples: {
    excel_row: number;
    shipment_id: string;
    issues: string;
    included: boolean;
  }[];
};
export const money = (value: number) =>
  "₹" + value.toLocaleString("en-IN", { maximumFractionDigits: 2 });
export const compact = (value: number) =>
  Math.abs(value) >= 1e7
    ? "₹" + (value / 1e7).toFixed(2) + " Cr"
    : Math.abs(value) >= 1e5
      ? "₹" + (value / 1e5).toFixed(2) + " L"
      : money(value);
export const month = (key: string) =>
  /^\d{4}-\d{2}$/.test(key)
    ? new Date(key + "-01T00:00:00").toLocaleDateString("en-GB", {
        month: "short",
        year: "numeric",
      })
    : key;
export const words = (label: string) => label.replaceAll("_", " ");
export function totals(rows: Shipment[]) {
  const sum = (field: "revenue_paise" | "cost_paise" | "gp_paise") =>
    rows.reduce((sum, x) => sum + x[field], 0) / 100;
  const revenue = sum("revenue_paise"),
    gp = sum("gp_paise");
  return {
    count: rows.length,
    revenue,
    cost: sum("cost_paise"),
    gp,
    margin: revenue ? ((100 * gp) / revenue).toFixed(2) + "%" : "—",
  };
}
export function grouped(rows: Shipment[], key: keyof Shipment) {
  const groups = new Map<string, Shipment[]>();
  for (const r of rows) {
    const label = String(r[key]);
    if (!groups.has(label)) groups.set(label, []);
    groups.get(label)!.push(r);
  }
  return Array.from(groups, ([name, items]) => ({ name, ...totals(items) }));
}
export async function request<T>(
  path: string,
  method = "GET",
  payload?: unknown,
): Promise<T> {
  const response = await fetch("/api/" + path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok)
    throw Error(
      response.status === 422
        ? "Check the required fields and date."
        : "Could not complete the request. Check the local API.",
    );
  return response.json();
}
export function download(rows: Shipment[]) {
  const columns = [
    "shipment_id",
    "shipment_month",
    "zone",
    "sales_rep_group",
    "customer_group",
    "shipment_type",
    "tradelane",
    "revenue_inr",
    "cost_inr",
    "gp_inr",
    "gp_pct",
    "review_reasons",
  ];
  const quote = (v: string | number) =>
    typeof v === "number"
      ? v.toFixed(2)
      : '"' + (/^[=+@\-]/.test(v) ? "'" : "") + v.replaceAll('"', '""') + '"';
  const lines = rows.map((r) => {
    const t = totals([r]);
    return [
      r.shipment_id,
      r.shipment_month,
      r.zone,
      r.sales_rep_group,
      r.customer_group,
      r.shipment_type,
      r.tradelane,
      t.revenue,
      t.cost,
      t.gp,
      t.margin,
      r.review_reasons,
    ]
      .map(quote)
      .join(",");
  });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([[columns.join(","), ...lines].join("\r\n")], {
      type: "text/csv",
    }),
  );
  a.download = "shipment-selection.csv";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
