import React, { useEffect, useState } from "react";
import { Plus, X, Inbox } from "lucide-react";
import { request } from "./model";

type Entry = {
  id: string;
  customer: string;
  contact: string;
  mode: string;
  origin: string;
  destination: string;
  volume: string;
  follow_up: string;
  stage: string;
};
type List = { today: string; rows: Entry[] };
const fields = {
  customer: "Customer",
  contact: "Contact",
  origin: "Origin",
  destination: "Destination",
  volume: "Expected volume",
  follow_up: "Follow-up date",
};
export default function Enquiries() {
  const [list, set] = useState<List>();
  const [filter, choose] = useState("All");
  const [modal, open] = useState(false);
  const [busy, wait] = useState(false);
  const [error, fail] = useState("");
  const load = () => request<List>("enquiries").then(set);
  useEffect(() => {
    load().catch((e) => fail(e.message));
  }, []);
  async function save(id: string, body: object) {
    wait(true);
    fail("");
    try {
      await request("enquiries" + id, id ? "PATCH" : "POST", body);
      open(false);
      if (!id) choose("All");
      await load();
    } catch (e) {
      fail((e as Error).message);
    } finally {
      wait(false);
    }
  }
  const status = (r: Entry) =>
    ["Won", "Lost"].includes(r.stage)
      ? "Closed"
      : r.follow_up === list?.today
        ? "Due today"
        : r.follow_up < (list?.today || "")
          ? "Overdue"
          : "Upcoming";
  const rows = list?.rows || [];
  const selected = rows.filter((r) => filter === "All" || filter === status(r));
  const warning = error && <p role="alert">{error}</p>;
  return (
    <>
      <div className="title">
        <div>
          <h1>Enquiries</h1>
          <p>Follow-ups · {list?.today} · India Standard Time</p>
        </div>
        <button className="primary" disabled={!list} onClick={() => open(true)}>
          <Plus size={16} />
          New enquiry
        </button>
      </div>
      {!modal && warning}
      <div className="flex gap-2 flex-wrap mb-5">
        {["All", "Overdue", "Due today", "Upcoming", "Closed"].map((k) => (
          <button key={k} aria-pressed={k === filter} onClick={() => choose(k)}>
            {k} ({rows.filter((r) => k === "All" || status(r) === k).length})
          </button>
        ))}
      </div>
      <section className="panel scroll">
        <table>
          <thead>
            <tr>
              {[
                "Customer",
                "Contact",
                "Mode",
                "Route",
                "Expected volume",
                "Follow-up",
                "Stage",
              ].map((k) => (
                <th key={k}>{k}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {selected.map((r) => (
              <tr key={r.id}>
                <td>{r.customer}</td>
                <td>{r.contact}</td>
                <td>{r.mode}</td>
                <td>
                  {r.origin} → {r.destination}
                </td>
                <td>{r.volume}</td>
                <td>
                  {r.follow_up}{" "}
                  <span
                    className={
                      status(r) === "Overdue" ? "text-red-700" : "text-teal-700"
                    }
                  >
                    {status(r)}
                  </span>
                </td>
                <td>
                  <select
                    aria-label={"Stage for " + r.customer}
                    disabled={busy}
                    value={r.stage}
                    onChange={(e) =>
                      save("/" + r.id, { stage: e.target.value })
                    }
                  >
                    {["New", "Quoted", "Won", "Lost"].map((s) => (
                      <option key={s}>{s}</option>
                    ))}
                  </select>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {!selected.length && (
          <div className="p-12 text-center">
            <Inbox className="mx-auto mb-3" />
            {!list
              ? "Loading enquiries…"
              : rows.length
                ? "No enquiries in this view."
                : "Add your first enquiry to start tracking follow-ups."}
          </div>
        )}
      </section>
      {modal && (
        <div
          className="overlay"
          onKeyDown={(e) => {
            if (e.key === "Escape" && !busy) open(false);
          }}
        >
          <form
            role="dialog"
            aria-modal="true"
            aria-label="New enquiry"
            className="panel p-6"
            onSubmit={(e) => {
              e.preventDefault();
              save("", Object.fromEntries(new FormData(e.currentTarget)));
            }}
          >
            <div className="flex justify-between mb-5">
              <h2>New enquiry</h2>
              <button
                aria-label="Close"
                type="button"
                disabled={busy}
                onClick={() => open(false)}
              >
                <X size={17} />
              </button>
            </div>
            <div className="grid sm:grid-cols-2 gap-4">
              {Object.entries(fields).map(([name, label]) => (
                <label key={name}>
                  {label}
                  <input
                    autoFocus={name === "customer"}
                    required
                    maxLength={150}
                    name={name}
                    type={name === "follow_up" ? "date" : "text"}
                    placeholder={name === "volume" ? "e.g. 20 CBM" : undefined}
                  />
                </label>
              ))}
              <label>
                Mode
                <select name="mode">
                  <option>Sea</option>
                  <option>Air</option>
                </select>
              </label>
            </div>
            {warning}
            <button className="primary mt-6 ml-auto" disabled={busy}>
              Save enquiry
            </button>
          </form>
        </div>
      )}
    </>
  );
}
