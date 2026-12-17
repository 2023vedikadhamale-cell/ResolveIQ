import { chromium } from "playwright-core";
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { mkdtempSync, rmSync } from "node:fs";
import { resolve } from "node:path";
import { tmpdir } from "node:os";
import { setTimeout as pause } from "node:timers/promises";

const dir = mkdtempSync(resolve(tmpdir(), "resolveiq-ui-"));
const server = spawn(
  resolve("../.venv/Scripts/python.exe"),
  ["-m", "uvicorn", "backend.app.main:app", "--port", "18173"],
  {
    cwd: resolve(".."),
    windowsHide: true,
    env: { ...process.env, RESOLVEIQ_DEMO_DB: resolve(dir, "test.db") },
  },
);
let browser;
try {
  browser = await chromium.launch({ channel: "chrome", headless: true });
  const page = await browser.newPage({
    viewport: { width: 1440, height: 960 },
  });
  page.setDefaultTimeout(18000);
  const errors = [];
  page.on("pageerror", (e) => {
    errors.push(e.message);
    console.error(e);
  });
  await page.route("**/api/v1/tickets**", async (route) => {
    if (server.exitCode !== null) return route.abort();
    const url = new URL(route.request().url());
    url.port = "18173";
    await route.fulfill({ response: await route.fetch({ url: url.href }) });
  });
  const wait = (text) =>
    page.getByText(text, { exact: true }).first().waitFor();
  const go = async (path) => {
    console.log(path);
    await page.locator('nav a[href="' + path + '"]').click();
  };
  const button = (name) =>
    page.getByRole("button", { name, exact: true }).first().click();
  await page.goto("http://127.0.0.1:5173");
  await wait("24,918");
  await page.locator(".recharts-surface").first().waitFor();
  await pause(800);
  if (process.env.PREVIEW)
    await page.screenshot({ path: "../backend/runtime/dashboard.png" });
  await go("/incidents");
  await page.getByLabel("Incident number").fill("INC0000045");
  await button("Apply filters");
  await button("INC0000045");
  await wait("Event timeline");
  await button("Close");
  await go("/analytics");
  await wait("Statistical analysis");
  await go("/lab");
  for (const [i, value] of [
    "O365",
    "true",
    "13.62 hours · 0.57 days",
  ].entries()) {
    await page.getByText("Run prediction", { exact: true }).nth(i).click();
    await wait(value);
  }
  await go("/models");
  await wait("Recorded SLA flag · Random forest");
  await go("/assistant");
  await wait("Knowledge assistant");
  await button("Outlook will not open.");
  await page.getByText(/KB-001 .*Outlook will not open/).first().waitFor();
  await page.getByLabel("Support question").fill("How do I bake banana bread?");
  await button("Send");
  await page.getByText(/enough relevant guidance/).waitFor();
  await button("Clear chat");
  await go("/system");
  await wait("Backend connected · healthy");
  await go("/tickets");
  await wait("No matching records.");
  await button("New ticket");
  await page.getByLabel("Title", { exact: true }).fill("Smoke printer");
  await page.getByLabel("Description").fill("Queue stuck");
  await button("Create ticket");
  await button("Smoke printer");
  await page.locator("dialog select[name=status]").selectOption("Assigned");
  await button("Save changes");
  await wait("DEMO-ENG-001");
  await button("Smoke printer");
  for (const state of ["In Progress", "Resolved", "In Progress"]) {
    const select = page.locator("dialog select[name=status]");
    await select.selectOption(state);
    const note = page.locator("dialog textarea[name=note]");
    if (await note.count()) await note.fill("Synthetic workflow check");
    await button("Save changes");
    await page.locator("dialog").waitFor({ state: "detached" });
    await page
      .locator("td .badge")
      .filter({ hasText: state })
      .first()
      .waitFor();
    await button("Smoke printer");
  }
  await button("Archive ticket");
  await button("Confirm archive");
  await wait("No matching records.");
  await go("/");
  await page.setViewportSize({ width: 375, height: 812 });
  await wait("24,918");
  await pause(500);
  assert(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  );
  await button("Toggle navigation");
  await go("/lab");
  await page.route("**/api/v1/dashboard", (route) => route.abort());
  await button("Toggle navigation");
  await go("/");
  await page.getByRole("alert").waitFor();
  assert.deepEqual(errors, []);
  console.log("Smoke passed");
} finally {
  await browser?.close();
  if (server.exitCode === null) {
    const cleanup = spawn(
      "taskkill.exe",
      ["/PID", String(server.pid), "/T", "/F"],
      { windowsHide: true },
    );
    await new Promise((done) => cleanup.on("exit", done));
  }
  rmSync(dir, { recursive: true, force: true });
}
