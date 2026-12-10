const { test, expect } = require("@playwright/test");

const base = process.env.OPS_SMOKE_URL || "http://127.0.0.1:18000";
const token = process.env.OPS_TOKEN;

test.use({ launchOptions: process.env.OPS_CHROMIUM ? { executablePath: process.env.OPS_CHROMIUM } : {} });

test("rejects missing or invalid operator credentials without retaining stale evidence", async ({ page }) => {
  await page.goto(base);
  await page.getByRole("button", { name: "Refresh" }).click();
  await expect(page.getByRole("status")).toHaveText("Enter your operator token first.");
  await page.getByLabel("Operator token").fill("incorrect-fixture");
  await page.getByRole("button", { name: "Refresh" }).click();
  await expect(page.getByRole("status")).toHaveText("Operator token required");
  await expect(page.locator("#rows tr")).toHaveCount(0);
});

test("requires approval, sends one simulation, and immediately shows recovered state", async ({ page }) => {
  await page.goto(base);
  await page.getByLabel("Operator token").fill(token);
  await page.getByLabel("Service", { exact: true }).fill("dashboard-browser-fixture");
  await page.getByRole("button", { name: "Submit telemetry" }).click();
  const row = page.getByRole("row").filter({ hasText: "dashboard-browser-fixture" });
  const simulate = row.getByRole("button", { name: "Simulate" });
  await expect(row.getByText("Open", { exact: true })).toBeVisible();
  let requests = 0;
  page.on("request", (request) => {
    if (request.method() === "POST" && request.url().endsWith("/simulate")) ++requests;
  });
  page.once("dialog", (dialog) => dialog.dismiss());
  await simulate.click();
  await expect(simulate).toBeEnabled();
  expect(requests).toBe(0);
  page.once("dialog", (dialog) => dialog.accept());
  await simulate.click();
  await expect(row.getByText("Recovery simulated", { exact: true })).toBeVisible();
  await expect(simulate).toHaveCount(0);
  await expect(page.getByRole("status")).toHaveText("Recovery simulated. No real infrastructure changed.");
  expect(requests).toBe(1);
  await page.getByRole("button", { name: "Refresh" }).click();
  await expect(row.getByText("Recovery simulated", { exact: true })).toBeVisible();
  await expect(simulate).toHaveCount(0);
  expect(requests).toBe(1);
});
