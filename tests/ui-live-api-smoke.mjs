import assert from "node:assert/strict";
import { chromium } from "playwright";

const baseUrl = process.env.BASE_URL;
assert.ok(baseUrl, "BASE_URL must target the current Vercel Preview deployment");
const browser = await chromium.launch({ headless: true, args: ["--enable-webgl", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"] });
const failures = [];
try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  page.on("pageerror", error => failures.push("pageerror: " + error.message));
  page.on("requestfailed", request => failures.push("requestfailed: " + request.url() + " " + (request.failure()?.errorText || "")));
  page.on("response", response => {
    const url = new URL(response.url());
    if (url.origin === new URL(baseUrl).origin && response.status() >= 500) {
      failures.push("HTTP " + response.status() + " " + url.pathname);
    }
  });

  await page.goto(baseUrl, { waitUntil: "networkidle", timeout: 60000 });
  await page.waitForFunction(() => window.__MITHALBACH_THREE_READY__ === true, { timeout: 45000 });
  await page.waitForFunction(() => document.querySelector("#service-state")?.dataset.state === "online", { timeout: 15000 });
  assert.match(await page.locator("#service-state").innerText(), /Calculation service reachable/);

  await page.locator("#field-submit").click();
  await page.waitForFunction(() => ["success", "error"].includes(document.querySelector("#field-status")?.dataset.state), { timeout: 30000 });
  assert.equal(await page.locator("#field-status").getAttribute("data-state"), "success", await page.locator("#field-status").innerText());
  const field = JSON.parse(await page.locator("#field-json").innerText());
  assert.ok(field.model_id, "live finite-prism endpoint must return a model ID");
  assert.match(field.input_sha256, /^[a-f0-9]{64}$/i, "live finite-prism endpoint must return an input hash");
  assert.equal(field.grid.field_B_T.length, 17, "live finite-prism endpoint must return the requested 17-row grid");
  assert.equal(field.grid.field_B_T[0].length, 17, "live finite-prism endpoint must return the requested 17-column grid");
  assert.ok(field.reproducibility?.solver, "live field result must expose solver provenance");

  await page.locator("#halbach-submit").click();
  await page.waitForFunction(() => ["success", "error"].includes(document.querySelector("#halbach-status")?.dataset.state), { timeout: 30000 });
  assert.equal(await page.locator("#halbach-status").getAttribute("data-state"), "success", await page.locator("#halbach-status").innerText());
  const halbach = JSON.parse(await page.locator("#halbach-json").innerText());
  assert.ok(halbach.model_id, "live Halbach endpoint must return a model ID");
  assert.match(halbach.input_sha256, /^[a-f0-9]{64}$/i, "live Halbach endpoint must return an input hash");
  assert.equal(halbach.optimized.magnetization_angles_rad.length, 6, "live Halbach endpoint must return six optimized magnetization angles");
  assert.ok(halbach.reproducibility?.evaluations > 0, "live Halbach result must expose actual evaluation count");

  assert.deepEqual(failures, []);
  console.log(JSON.stringify({ status: "PASS", environment: "vercel-preview", health: "online", fieldApi: "live POST passed", halbachApi: "live POST passed", provenance: "model IDs + SHA-256 + solver/evaluation metadata" }));
} finally {
  await browser.close();
}
