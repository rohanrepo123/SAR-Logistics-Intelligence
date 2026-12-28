// Exercise the compiled app using a disposable CRM file, including an API restart.
import { chromium } from "playwright-core";
import assert from "node:assert/strict";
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
  const page = await browser.newPage();
  page.setDefaultTimeout(6000);
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const button = (name) => page.getByRole("button", { name, exact: true });
  await page.goto(address);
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
