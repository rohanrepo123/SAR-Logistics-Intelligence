import React, { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
} from "recharts";
import {
  LayoutDashboard,
  ClipboardCheck,
  UsersRound,
  Download,
  CalendarDays,
  MapPin,
  UserRound,
  Container,
  Route,
  RotateCcw,
  ChevronDown,
  IndianRupee,
  ChartNoAxesCombined,
  Percent,
  Package,
  ArrowDownUp,
  Search,
  Layers3,
  TriangleAlert,
} from "lucide-react";
import {
  DataSet,
  Job,
  money,
  compact,
  month,
  words,
  totals,
  grouped,
  request,
  download,
} from "./model";
import Enquiries from "./Enquiries";
import "./style.css";

const tabs = ["Dashboard", "Data quality", "Enquiries"];
const icons = [LayoutDashboard, ClipboardCheck, UsersRound];
const filters = [
  ["booking_month", "All months", CalendarDays],
  ["zone", "All zones", MapPin],
  ["branch", "All branches", MapPin],
  ["salesperson", "All salespeople", UserRound],
  ["mode", "All modes", Container],
  ["direction", "All directions", Route],
] as const;
const dimensions = {
  salesperson: "Salesperson",
  zone: "Zone",
  branch: "Branch",
  customer: "Customer",
  mode: "Mode",
  direction: "Direction",
};

function Ranking({ rows }: { rows: Job[] }) {
  const [by, setBy] = useState<keyof typeof dimensions>("salesperson");
  const [sort, setSort] = useState<
    "count" | "revenue" | "cost" | "gp" | "margin"
  >("revenue");
  const [descending, setDescending] = useState(true);
  const ranked = grouped(rows, by).sort((a, b) => {
    const number = (r: typeof a) =>
      sort === "margin" ? parseFloat(r.margin) : r[sort];
    return (number(b) - number(a)) * (descending ? 1 : -1);
  });
  return (
    <section className="panel mb-5">
      <div className="panelHead">
        <h2>Performance breakdown</h2>
        <select
          aria-label="Group performance by"
          value={by}
          onChange={(e) => setBy(e.target.value as typeof by)}
        >
          {Object.entries(dimensions).map(([k, v]) => (
            <option key={k} value={k}>
              {v}
            </option>
          ))}
        </select>
      </div>
      <div className="scroll">
        <table>
          <thead>
            <tr>
              <th>{dimensions[by]}</th>
              {(["count", "revenue", "cost", "gp", "margin"] as const).map(
                (k, i) => (
                  <th key={k}>
                    <button
                      onClick={() => {
                        setDescending(k !== sort || !descending);
                        setSort(k);
                      }}
                    >
                      {["Jobs", "Revenue", "Cost", "Gross profit", "GP %"][i]}{" "}
                      {k === sort ? (
                        descending ? (
                          "↓"
                        ) : (
                          "↑"
                        )
                      ) : (
                        <ArrowDownUp size={12} />
                      )}
                    </button>
                  </th>
                ),
              )}
            </tr>
          </thead>
          <tbody>
            {ranked.map((r) => (
              <tr key={r.name}>
                <td>{r.name}</td>
                <td>{r.count}</td>
                <td>{money(r.revenue)}</td>
                <td>{money(r.cost)}</td>
                <td>{money(r.gp)}</td>
                <td>{r.margin}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

function Trend({ rows }: { rows: Job[] }) {
  const [metric, setMetric] = useState<"revenue" | "gp">("revenue");
  const series = grouped(rows, "booking_month")
    .filter((r) => r.name !== "Unresolved")
    .sort((a, b) => a.name.localeCompare(b.name));
  const zones = grouped(rows, "zone").sort((a, b) => b[metric] - a[metric]);
  const pending = totals(rows.filter((r) => r.booking_month === "Unresolved"));
  const max = Math.max(...zones.map((z) => Math.abs(z[metric])), 1);
  return (
    <div className="grid lg:grid-cols-[1.7fr_1fr] gap-5 mb-5">
      <section className="panel flex flex-col">
        <div className="panelHead">
          <h2>Monthly performance</h2>
          <div className="flex gap-4 text-xs">
            <span>
              <i />
              Revenue
            </span>
            <span>
              <i className="profit" />
              Gross profit
            </span>
          </div>
        </div>
        {series.length ? (
          <div className="grow min-h-64 mx-3">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={series}
                margin={{ top: 8, right: 8, left: 0, bottom: 4 }}
                barGap={3}
              >
                <CartesianGrid
                  vertical={false}
                  strokeDasharray="4 4"
                  stroke="#e3e8ef"
                />
                <XAxis
                  dataKey="name"
                  axisLine={false}
                  tickLine={false}
                  tickFormatter={(s) =>
                    month(s).slice(0, 3) +
                    (s.endsWith("-01") ? " ’" + s.slice(2, 4) : "")
                  }
                  tickMargin={11}
                  minTickGap={6}
                />
                <YAxis
                  axisLine={false}
                  tickLine={false}
                  tickFormatter={(v) => "₹" + v / 100000 + "L"}
                  width={64}
                />
                <Tooltip
                  cursor={{ fill: "#f4f7fb" }}
                  labelFormatter={(v) => month(String(v))}
                  formatter={(v) => money(Number(v))}
                />
                <Bar
                  dataKey="revenue"
                  name="Revenue"
                  fill="#365fe4"
                  radius={[4, 4, 0, 0]}
                  maxBarSize={26}
                />
                <Bar
                  dataKey="gp"
                  name="Gross profit"
                  fill="#26b59b"
                  radius={[4, 4, 0, 0]}
                  maxBarSize={26}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        ) : (
          <p className="p-6">No confirmed month in this selection.</p>
        )}
        {!!pending.count && (
          <p className="note">
            <CalendarDays size={15} />
            {pending.count} with unresolved month · {money(pending.revenue)}{" "}
            included outside the monthly chart
          </p>
        )}
      </section>
      <section className="panel">
        <div className="panelHead">
          <h2>Zone performance</h2>
          <select
            aria-label="Zone metric"
            value={metric}
            onChange={(e) => setMetric(e.target.value as typeof metric)}
          >
            <option value="revenue">Revenue</option>
            <option value="gp">Gross profit</option>
          </select>
        </div>
        <div className="px-5 pb-4">
          {zones.map((z) => (
            <div className="zone" title={money(z[metric])} key={z.name}>
              <span>{z.name}</span>
              <div>
                <b
                  style={{
                    width: (Math.abs(z[metric]) / max) * 100 + "%",
                    background:
                      z[metric] < 0
                        ? "#be4937"
                        : metric === "gp"
                          ? "#26b59b"
                          : undefined,
                  }}
                />
              </div>
              <strong>{compact(z[metric])}</strong>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}

function Dashboard({ data }: { data: DataSet }) {
  const [chosen, set] = useState<Record<string, string>>({});
  const [review, setReview] = useState(false);
  const [query, search] = useState("");
  const [limit, show] = useState(50);
  const rows = data.rows.filter((r) =>
    filters.every(([k]) => !chosen[k] || chosen[k] === r[k]),
  );
  const stats = totals(rows);
  const exceptions = rows.filter((r) => r.exceptions);
  const [reason, selectReason] = useState("");
  const available = [
    ...new Set(exceptions.flatMap((r) => r.exceptions.split(", "))),
  ];
  const matches = (
    review
      ? exceptions.filter(
          (r) => !reason || r.exceptions.split(", ").includes(reason),
        )
      : rows
  ).filter((r) =>
    [
      r.job_no,
      r.customer,
      r.salesperson,
      r.review_reasons,
      r.exceptions,
      r.branch,
      r.origin,
      r.destination,
    ]
      .join(" ")
      .toLowerCase()
      .includes(query.toLowerCase()),
  );
  const cards = [
    ["Revenue", compact(stats.revenue), IndianRupee, money(stats.revenue)],
    ["Gross profit", compact(stats.gp), ChartNoAxesCombined, money(stats.gp)],
    ["GP margin", stats.margin, Percent, "Gross profit ÷ revenue"],
    ["Jobs", stats.count, Package, "Distinct jobs excluding cancellations"],
    [
      "Avg. payment time",
      stats.days,
      CalendarDays,
      stats.paid + " paid jobs · invoice to payment",
    ],
  ] as const;
  return (
    <>
      <div className="title">
        <div>
          <h1>Freight overview</h1>
          <p>
            Excludes cancellations · Estimated INR and dates · Ageing at 15 Dec
            2026
          </p>
        </div>
        <button
          className="primary"
          disabled={!matches.length}
          onClick={() => download(matches)}
        >
          <Download size={16} />
          Export CSV
        </button>
      </div>
      <div className="filters">
        {filters.map(([k, label, Icon]) => (
          <label key={k}>
            <Icon size={16} />
            <select
              aria-label={label}
              value={chosen[k] || ""}
              onChange={(e) => {
                set({ ...chosen, [k]: e.target.value });
                selectReason("");
                show(50);
              }}
            >
              <option value="">{label}</option>
              {[...new Set(data.rows.map((r) => r[k]))].sort().map((v) => (
                <option key={v} value={v}>
                  {k === "booking_month" ? month(v) : v}
                </option>
              ))}
            </select>
            <ChevronDown size={14} />
          </label>
        ))}
        <button
          onClick={() => {
            set({});
            show(50);
            selectReason("");
            search("");
            setReview(false);
          }}
        >
          <RotateCcw size={15} />
          Reset
        </button>
      </div>
      {!rows.length ? (
        <section className="panel p-10 text-center">
          No jobs match these filters.{" "}
          <button onClick={() => set({})}>Clear filters</button>
        </section>
      ) : (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-5 gap-4 mb-5">
            {cards.map(([name, value, Icon, title]) => (
              <section key={name} className="panel metric" title={title}>
                <div>
                  <span>{name}</span>
                  <strong>{value}</strong>
                </div>
                <em>
                  <Icon size={21} />
                </em>
              </section>
            ))}
          </div>
          <Trend rows={rows} />
          <Ranking rows={rows} />
          <section className="panel">
            <div className="panelHead flex-wrap">
              <h2>Job records</h2>
              <label className="search">
                <Search size={15} />
                <input
                  aria-label="Search jobs"
                  placeholder="Search job, customer or rep"
                  value={query}
                  onChange={(e) => {
                    show(50);
                    search(e.target.value);
                  }}
                />
              </label>
              <button
                aria-pressed={review}
                onClick={() => {
                  setReview(!review);
                  show(50);
                  selectReason("");
                  search("");
                }}
              >
                <TriangleAlert size={15} />
                Exceptions ({exceptions.length})
              </button>
            </div>
            {review && (
              <div className="px-5 pb-4 flex gap-2 flex-wrap">
                <button
                  aria-pressed={!reason}
                  onClick={() => {
                    selectReason("");
                    show(50);
                  }}
                >
                  All ({exceptions.length})
                </button>
                {available.map((x) => (
                  <button
                    key={x}
                    aria-pressed={x === reason}
                    onClick={() => {
                      selectReason(x);
                      show(200);
                    }}
                  >
                    {words(x)} (
                    {exceptions.filter((r) => r.exceptions.includes(x)).length})
                  </button>
                ))}
              </div>
            )}
            <div className="scroll max-h-96">
              <table>
                <thead>
                  <tr>
                    {[
                      "Job",
                      "Month",
                      "Customer",
                      "Salesperson",
                      "Branch",
                      "Route",
                      "Status",
                      "Invoice",
                      "Payment",
                      "Unpaid days",
                      "Revenue",
                      "GP",
                      "Review",
                    ].map((x) => (
                      <th key={x}>{x}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {matches.slice(0, limit).map((r) => (
                    <tr key={r.job_no}>
                      <td title={"Source checks: " + words(r.review_reasons)}>
                        {r.job_no}
                      </td>
                      <td>{month(r.booking_month)}</td>
                      <td>{r.customer}</td>
                      <td>{r.salesperson}</td>
                      <td>{r.branch}</td>
                      <td>
                        {r.origin} → {r.destination}
                      </td>
                      <td>{r.status}</td>
                      <td>{r.invoice_date || "—"}</td>
                      <td>{r.payment_date || "—"}</td>
                      <td>{r.unpaid_days ?? "—"}</td>
                      <td>{money(r.revenue_paise / 100)}</td>
                      <td>{money(r.gp_paise / 100)}</td>
                      <td>
                        {[
                          words(r.exceptions),
                          words(r.review_reasons)
                            .split(", ")
                            .filter(
                              (x) =>
                                ![
                                  "negative gp",
                                  "delivered no invoice",
                                  "foreign currency",
                                  "date interpretation changes",
                                  "invoice before booking",
                                  "payment before invoice",
                                  "payment before booking",
                                ].includes(x),
                            )
                            .join(", "),
                        ]
                          .filter(Boolean)
                          .join(", ") || "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {!matches.length && <p className="p-6">No matching records.</p>}
              {matches.length > limit && (
                <button
                  className="mx-auto p-4"
                  onClick={() => show(limit + 100)}
                >
                  Show more · {limit} of {matches.length}
                </button>
              )}
            </div>
          </section>
        </>
      )}
    </>
  );
}

function Quality({ data }: { data: DataSet }) {
  const [before, , unique, , after] = data.summary;
  return (
    <>
      <div className="title">
        <div>
          <h1>Data quality</h1>
          <p>
            Whole workbook · {before.jobs} rows · {unique.jobs} unique jobs ·{" "}
            {after.jobs} in operating totals
          </p>
        </div>
      </div>
      <section className="panel mb-5">
        <div className="panelHead">
          <h2>Revenue and GP reconciliation</h2>
        </div>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                {[
                  "Stage",
                  "Jobs",
                  "Revenue",
                  "Cost",
                  "Gross profit",
                  "GP %",
                ].map((k) => (
                  <th key={k}>{k}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.summary.map((r) => (
                <tr key={r.stage}>
                  <td>{r.stage}</td>
                  <td>{r.jobs}</td>
                  <td>{money(r.revenue_inr)}</td>
                  <td>{money(r.cost_inr)}</td>
                  <td>{money(r.gp_inr)}</td>
                  <td>{r.gp_pct == null ? "—" : r.gp_pct.toFixed(2) + "%"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="note">
          Deduct the copies and cancellations shown above. Revenue falls by{" "}
          {money(before.revenue_inr - after.revenue_inr)} and GP by{" "}
          {money(before.gp_inr - after.gp_inr)}.
        </p>
      </section>
      <section className="panel p-5 mb-5">
        <h2>Reporting assumptions</h2>
        <p>
          We estimated ₹83 per USD and ₹22.60 per AED using the ₹10 pattern in
          INR amounts. All 240 foreign values fit these rates. Finance
          confirmation is pending.
        </p>
        <p>
          Reversing day and month on suspect Excel dates reduced payments before
          invoice from 146 to zero. Eleven invoices still precede booking. One
          active job has an unresolved booking month. All-period totals retain
          it.
        </p>
        <p>
          Payment time uses nonnegative paid intervals. Unpaid invoices age from
          their invoice date to 15 December 2026, the latest observed payment in
          this interpretation. The ageing cutoff and the September–November
          booking window are provisional.
        </p>
        <p>
          Cancelled jobs remain in the audit. Branch rankings retain the
          submitted zone when a branch appears in multiple zones.
        </p>
      </section>
      <section className="panel">
        <div className="panelHead">
          <h2>Issues and branch follow-up</h2>
        </div>
        {data.issues.map((i) => (
          <details key={i.issue}>
            <summary>
              {i.issue} ({i.count})
            </summary>
            <p>{i.decision}</p>
            <p>Workbook rows: {i.examples || "—"}</p>
          </details>
        ))}
      </section>
    </>
  );
}
function App() {
  const [page, change] = useState(0);
  const [data, save] = useState<DataSet>();
  const [error, fail] = useState("");
  useEffect(() => {
    request<DataSet>("jobs")
      .then(save)
      .catch((e) => fail(e.message));
  }, []);
  return (
    <>
      <header>
        <div className="wrap">
          <div className="brand">
            <Layers3 size={31} strokeWidth={2.6} />
            SAR <span>Transport</span>
          </div>
          <nav>
            {tabs.map((t, i) => {
              const Icon = icons[i];
              return (
                <button
                  key={t}
                  aria-current={page === i ? "page" : undefined}
                  onClick={() => change(i)}
                >
                  <Icon size={17} />
                  {t}
                </button>
              );
            })}
          </nav>
          <div className="currency">₹ &nbsp; INR</div>
        </div>
      </header>
      <main className="wrap">
        {data && (
          <div hidden={page !== 0}>
            <Dashboard data={data} />
          </div>
        )}
        {page === 2 ? (
          <Enquiries />
        ) : error ? (
          <p role="alert">{error}</p>
        ) : !data ? (
          <p>Loading jobs…</p>
        ) : (
          page === 1 && <Quality data={data} />
        )}
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
