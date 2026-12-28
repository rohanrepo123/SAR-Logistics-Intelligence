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
  Shipment,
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
  ["shipment_month", "All months", CalendarDays],
  ["zone", "All zones", MapPin],
  ["sales_rep_group", "All sales reps", UserRound],
  ["shipment_type", "All load types", Container],
  ["tradelane", "All trade lanes", Route],
] as const;
const dimensions = {
  sales_rep_group: "Sales rep",
  zone: "Zone",
  customer_group: "Customer",
  tradelane: "Trade lane",
  shipment_type: "Load type",
};

function Ranking({ rows }: { rows: Shipment[] }) {
  const [by, setBy] = useState<keyof typeof dimensions>("sales_rep_group");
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
                      {
                        [
                          "Shipments",
                          "Revenue",
                          "Cost",
                          "Gross profit",
                          "GP %",
                        ][i]
                      }{" "}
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

function Trend({ rows }: { rows: Shipment[] }) {
  const [metric, setMetric] = useState<"revenue" | "gp">("revenue");
  const series = grouped(rows, "shipment_month")
    .filter((r) => r.name !== "Unresolved")
    .sort((a, b) => a.name.localeCompare(b.name));
  const zones = grouped(rows, "zone").sort((a, b) => b[metric] - a[metric]);
  const pending = totals(rows.filter((r) => r.shipment_month === "Unresolved"));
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
            {pending.count} unresolved dates · {money(pending.revenue)} included
            outside the monthly chart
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
  const rows = data.rows.filter((r) =>
    filters.every(([k]) => !chosen[k] || chosen[k] === r[k]),
  );
  const stats = totals(rows);
  const exceptions = rows.filter((r) => r.review_reasons || r.gp_paise < 0);
  const matches = (review ? exceptions : rows).filter((r) =>
    [r.shipment_id, r.customer_group, r.sales_rep_group, r.review_reasons]
      .join(" ")
      .toLowerCase()
      .includes(query.toLowerCase()),
  );
  const cards = [
    ["Revenue", compact(stats.revenue), IndianRupee, money(stats.revenue)],
    ["Gross profit", compact(stats.gp), ChartNoAxesCombined, money(stats.gp)],
    ["GP margin", stats.margin, Percent, "Gross profit ÷ revenue"],
    ["Shipments", stats.count, Package, "Unique shipment IDs"],
  ] as const;
  return (
    <>
      <div className="title">
        <div>
          <h1>Sales overview</h1>
          <p>Shipment revenue and profitability · INR</p>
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
              onChange={(e) => set({ ...chosen, [k]: e.target.value })}
            >
              <option value="">{label}</option>
              {[...new Set(data.rows.map((r) => r[k]))].sort().map((v) => (
                <option key={v} value={v}>
                  {k === "shipment_month" ? month(v) : v}
                </option>
              ))}
            </select>
            <ChevronDown size={14} />
          </label>
        ))}
        <button onClick={() => set({})}>
          <RotateCcw size={15} />
          Reset
        </button>
      </div>
      {!rows.length ? (
        <section className="panel p-10 text-center">
          No shipments match these filters.{" "}
          <button onClick={() => set({})}>Clear filters</button>
        </section>
      ) : (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-5">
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
              <h2>Shipment records</h2>
              <label className="search">
                <Search size={15} />
                <input
                  aria-label="Search shipments"
                  placeholder="Search ID, customer or rep"
                  value={query}
                  onChange={(e) => search(e.target.value)}
                />
              </label>
              <button aria-pressed={review} onClick={() => setReview(!review)}>
                <TriangleAlert size={15} />
                Exceptions ({exceptions.length})
              </button>
            </div>
            <div className="scroll max-h-96">
              <table>
                <thead>
                  <tr>
                    {[
                      "Shipment",
                      "Month",
                      "Customer",
                      "Sales rep",
                      "Trade lane",
                      "Revenue",
                      "GP",
                      "Review",
                    ].map((x) => (
                      <th key={x}>{x}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {matches.map((r) => (
                    <tr key={r.shipment_id}>
                      <td>{r.shipment_id}</td>
                      <td>{month(r.shipment_month)}</td>
                      <td>{r.customer_group}</td>
                      <td>{r.sales_rep_group}</td>
                      <td>{r.tradelane}</td>
                      <td>{money(r.revenue_paise / 100)}</td>
                      <td>{money(r.gp_paise / 100)}</td>
                      <td>
                        {[
                          words(r.review_reasons),
                          r.gp_paise < 0 ? "negative GP" : "",
                        ]
                          .filter(Boolean)
                          .join(", ") || "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {!matches.length && <p className="p-6">No matching records.</p>}
            </div>
          </section>
        </>
      )}
    </>
  );
}

function Quality({ data }: { data: DataSet }) {
  return (
    <>
      <div className="title">
        <div>
          <h1>Data quality</h1>
          <p>
            Full workbook · {data.examples.length} flagged source rows ·{" "}
            {data.rows.filter((x) => x.review_reasons).length} shipments
            awaiting review
          </p>
        </div>
      </div>
      <section className="panel mb-5">
        <div className="panelHead">
          <h2>Financial reconciliation</h2>
        </div>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                {[
                  "Stage",
                  "Rows",
                  "Revenue",
                  "Cost",
                  "Gross profit",
                  "GP %",
                ].map((h) => (
                  <th key={h}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.summary.map((s) => (
                <tr key={s.stage}>
                  <td>{s.stage}</td>
                  <td>{s.rows}</td>
                  <td>{money(s.revenue_inr)}</td>
                  <td>{money(s.cost_inr)}</td>
                  <td>{money(s.gp_inr)}</td>
                  <td>{s.gp_pct == null ? "—" : s.gp_pct.toFixed(2) + "%"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="note">
          Both stages include INR text amounts and calculate GP from revenue
          less cost. Each identical shipment counts once in the final totals.
        </p>
      </section>
      <section className="panel mb-5 p-5">
        <h2>Impact on the original figures</h2>
        <p>
          Adding numeric revenue cells alone gives{" "}
          {money(data.summary[0].revenue_inr - data.textRevenue)}. Reading the
          text amounts restores {money(data.textRevenue)} before duplicate
          removal.
        </p>
        <p>
          Populated GP cells total{" "}
          {money(data.summary[0].gp_inr - data.missingGP)}. Revenue less cost
          recovers {money(data.missingGP)} on rows with missing GP.
        </p>
        <p>
          Ask branches to confirm dates, customer names, sales owners and
          unusual origin codes. These shipments stay in financial totals.
        </p>
      </section>
      <section className="panel mb-5">
        <div className="panelHead">
          <h2>Findings and decisions</h2>
        </div>
        {data.issues
          .filter((i) => i.source_rows)
          .map((i) => (
            <details key={i.issue}>
              <summary>
                {words(i.issue)} · {i.source_rows} source rows
              </summary>
              <p>{i.decision}</p>
              <p>
                Excel examples:{" "}
                {data.examples
                  .filter((x) => x.issues.split(", ").includes(i.issue))
                  .slice(0, 3)
                  .map((x) => x.shipment_id + " (row " + x.excel_row + ")")
                  .join(", ")}
              </p>
            </details>
          ))}
      </section>
      <section className="panel p-6">
        <h2>Coverage limits</h2>
        <p>
          Shipment date, zone and load type are available. Booking date, branch,
          transport mode and direction need confirmation. Invoice dates, payment
          dates and delivery status are missing, so collection time, overdue
          invoices and delivered jobs without invoices are unavailable.
        </p>
      </section>
    </>
  );
}
function App() {
  const [page, change] = useState(0);
  const [data, save] = useState<DataSet>();
  const [error, fail] = useState("");
  useEffect(() => {
    request<DataSet>("shipments")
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
        {data && <div hidden={page !== 0}><Dashboard data={data} /></div>}
        {page === 2 ? (
          <Enquiries />
        ) : error ? (
          <p role="alert">{error}</p>
        ) : !data ? (
          <p>Loading shipments…</p>
        ) : page === 1 && (
          <Quality data={data} />
        )}
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
