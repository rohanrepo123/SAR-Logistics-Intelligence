export type Job = {
  job_no: string;
  booking_month: string;
  zone: string;
  branch: string;
  salesperson: string;
  mode: string;
  direction: string;
  customer: string;
  origin: string;
  destination: string;
  revenue_paise: number;
  cost_paise: number;
  gp_paise: number;
  status: string;
  invoice_date: string;
  payment_date: string;
  payment_days: number | null;
  unpaid_days: number | null;
  exceptions: string;
  review_reasons: string;
};
export type DataSet = {
  rows: Job[];
  issues: {
    issue: string;
    count: number;
    examples: string;
    decision: string;
  }[];
  summary: {
    stage: string;
    jobs: number;
    revenue_inr: number;
    cost_inr: number;
    gp_inr: number;
    gp_pct: number | null;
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
export function totals(rows: Job[]) {
  const sum = (field: "revenue_paise" | "cost_paise" | "gp_paise") =>
    rows.reduce((sum, x) => sum + x[field], 0) / 100;
  const intervals = rows.flatMap((r) =>
    r.payment_days === null ? [] : [r.payment_days],
  );
  const revenue = sum("revenue_paise"),
    gp = sum("gp_paise");
  return {
    count: rows.length,
    paid: intervals.length,
    days: intervals.length
      ? (intervals.reduce((a, b) => a + b, 0) / intervals.length).toFixed(2) +
        " d"
      : "—",
    revenue,
    cost: sum("cost_paise"),
    gp,
    margin: revenue ? ((100 * gp) / revenue).toFixed(2) + "%" : "—",
  };
}
export function grouped(rows: Job[], key: keyof Job) {
  const groups = new Map<string, Job[]>();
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
export function download(rows: Job[]) {
  const columns = [
    "job_no",
    "booking_month",
    "zone",
    "salesperson",
    "customer",
    "mode",
    "branch",
    "direction",
    "origin",
    "destination",
    "status",
    "invoice_date",
    "payment_date",
    "payment_days",
    "unpaid_days",
    "exceptions",
    "revenue_inr",
    "cost_inr",
    "gp_inr",
    "gp_pct",
    "review_reasons",
  ];
  const quote = (v: string | number) =>
    typeof v === "number"
      ? String(v)
      : '"' + (/^[=+@\-]/.test(v) ? "'" : "") + v.replaceAll('"', '""') + '"';
  const lines = rows.map((r) => {
    const t = totals([r]);
    return [
      r.job_no,
      r.booking_month,
      r.zone,
      r.salesperson,
      r.customer,
      r.mode,
      r.branch,
      r.direction,
      r.origin,
      r.destination,
      r.status,
      r.invoice_date,
      r.payment_date,
      r.payment_days ?? "",
      r.unpaid_days ?? "",
      r.exceptions,
      t.revenue.toFixed(2),
      t.cost.toFixed(2),
      t.gp.toFixed(2),
      t.revenue ? Number.parseFloat(t.margin) : "",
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
  a.download = "job-selection.csv";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
