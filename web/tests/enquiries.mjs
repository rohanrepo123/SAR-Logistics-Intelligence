// Exercise the compiled app using a disposable CRM file, including an API restart.
import { chromium } from "playwright-core";
import assert from "node:assert/strict";
import { randomUUID } from "node:crypto";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { mkdirSync, mkdtempSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { setTimeout as pause } from "node:timers/promises";

const root = fileURLToPath(new URL("../../", import.meta.url));
const local = join(root, ".local");
mkdirSync(local, { recursive: true });
const temp = mkdtempSync(join(local, "browser-check-"));
const env = {
  ...process.env,
  SAR_REVIEW_PASSWORD: randomUUID(),
  TEMP: temp,
  TMP: temp,
  TMPDIR: temp,
  DATABASE_URL: "",
  SAR_DB: join(temp, "test.sqlite3"),
};
let server, browser;
async function start() {
  server = spawn(
    process.env.SAR_PYTHON || "python",
    [
      "-B",
      "-m",
      "uvicorn",
      "api.main:app",
      "--host",
      "127.0.0.1",
      "--port",
      "0",
    ],
    { cwd: root, env, windowsHide: true },
  );
  let log = "";
  server.stderr.on("data", (chunk) => {
    log += chunk;
  });
  server.on("error", (e) => {
    log += e.message;
  });
  for (let i = 0; i < 150; i++) {
    const endpoint = log.match(/http:\/\/127\.0\.0\.1:\d+/);
    if (endpoint) return endpoint[0];
    if (server.exitCode !== null) break;
    await pause(100);
  }
  throw Error("Could not start isolated API. " + log.slice(-500));
}
async function stop() {
  if (server && server.exitCode === null && server.pid) {
    const stopped = once(server, "exit");
    server.kill();
    await stopped;
  }
}
try {
  const address = await start();
  browser = await chromium.launch({ channel: "chrome", headless: true, env });
  const httpCredentials = {username:"reviewer", password:env.SAR_REVIEW_PASSWORD};
  const page = await browser.newPage({httpCredentials});
  page.setDefaultTimeout(6000);
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const button = (name) => page.getByRole("button", { name, exact: true });
  await page.goto(address);
  const metrics = page.locator(".metric strong");
  await metrics.first().waitFor();
  assert.deepEqual(await metrics.allTextContents(), [
    "₹36.14 Cr",
    "₹5.13 Cr",
    "14.20%",
    "1385",
    "42.66 d",
  ]);
  const filters = page.locator(".filters select");
  assert.equal(await filters.count(), 6);
  for (const [idx, expected] of [
    [0, 1],
    [1, 4],
    [2, 12],
    [3, 30],
    [4, 2],
    [5, 2],
  ]) {
    if (idx)
      assert.equal(
        await filters.nth(idx).locator("option").count(),
        expected + 1,
      );
    await filters.nth(idx).selectOption(idx ? { index: 1 } : "Unresolved");
    assert(Number(await metrics.nth(3).innerText()) < 1385);
    if (!idx) assert.equal(await metrics.nth(3).innerText(), "1");
    await button("Reset").click();
  }
  const ranking = page.getByLabel("Group performance by");
  for (const dimension of ["branch", "zone", "salesperson"]) {
    await ranking.selectOption(dimension);
    assert.equal(
      await page.locator("table").first().locator("tbody tr").count(),
      { branch: 12, zone: 4, salesperson: 30 }[dimension],
    );
  }
  await button("Exceptions (209)").click();
  for (const count of [20, 175, 18]) {
    await page
      .locator("button[aria-pressed]")
      .filter({ hasText: "(" + count + ")" })
      .click();
    assert.equal(
      await page.locator("table").last().locator("tbody tr").count(),
      count,
    );
  }
  const csv = page.waitForEvent("download");
  await button("Export CSV").click();
  const chunks = [];
  for await (const chunk of await (await csv).createReadStream())
    chunks.push(chunk);
  assert.equal(Buffer.concat(chunks).toString().trim().split("\n").length, 19);
  await button("Data quality").click();
  await page.locator("details summary").first().click();
  assert.equal(await page.locator("details").count(), 15);
  console.log(
    "PASS: five freight KPIs, six filters, rankings, all three exception views, CSV and quality report",
  );
  await button("Enquiries").click();
  const { today } = await (
    await page.request.get(address + "/api/enquiries")
  ).json();
  const shifted = (days) =>
    new Date(Date.parse(today) + days * 86400000).toISOString().slice(0, 10);
  for (const [customer, offset] of [
    ["Example A", -1],
    ["Example B", 0],
    ["Example C", 1],
  ]) {
    await button("New enquiry").click();
    const fields = {
      customer,
      contact: "Test desk",
      origin: "Port A",
      destination: "Port B",
      volume: "5 CBM",
      follow_up: shifted(offset),
    };
    for (const [name, value] of Object.entries(fields))
      await page.locator("form input[name=" + name + "]").fill(value);
    await page.locator("form select").selectOption("Air");
    await button("Save enquiry").click();
    await page.getByText(customer, { exact: true }).waitFor();
  }
  for (const [view, name] of [
    ["Overdue", "Example A"],
    ["Due today", "Example B"],
    ["Upcoming", "Example C"],
  ]) {
    await button(view + " (1)").click();
    assert.equal(await page.locator("tbody tr:visible").count(), 1);
    await page.getByText(name, { exact: true }).waitFor();
  }
  await button("All (3)").click();
  for (const [customer, stage] of [
    ["Example A", "Quoted"],
    ["Example B", "Lost"],
    ["Example A", "Won"],
  ]) {
    await page.getByLabel("Stage for " + customer).selectOption(stage);
    await page.waitForFunction(
      ([name, value]) => {
        const element = document.querySelector(
          'select[aria-label="Stage for ' + name + '"]',
        );
        return element && !element.disabled && element.value === value;
      },
      [customer, stage],
    );
  }
  await button("Closed (2)").click();
  assert.equal(await page.locator("tbody tr:visible").count(), 2);
  await page.close();
  await stop();
  const fresh = await browser.newPage({
    httpCredentials,
    viewport: { width: 390, height: 844 },
  });
  await fresh.goto(await start());
  await fresh.getByRole("button", { name: "Enquiries", exact: true }).click();
  await fresh.getByText("All (3)", { exact: true }).waitFor();
  for (const [customer, stage] of [
    ["Example A", "Won"],
    ["Example B", "Lost"],
    ["Example C", "New"],
  ]) {
    assert.equal(
      await fresh.getByLabel("Stage for " + customer).inputValue(),
      stage,
    );
  }
  assert.deepEqual(errors, []);
  console.log(
    "PASS: created 3 enquiries, checked follow-ups and closure, verified stages in a fresh browser context after API restart.",
  );
} finally {
  await browser?.close();
  await stop();
}
