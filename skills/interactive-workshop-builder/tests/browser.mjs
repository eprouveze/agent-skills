import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { mkdtemp, readFile, rm } from "node:fs/promises";
import { createRequire } from "node:module";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { createInterface } from "node:readline";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const { chromium } = require(process.env.WORKSHOP_PLAYWRIGHT_MODULE || "playwright");
const workspace = await mkdtemp(join(tmpdir(), "workshop-browser-"));
const serverPath = fileURLToPath(new URL("../scripts/serve.py", import.meta.url));
const server = spawn("python3", [serverPath, "--workspace", workspace, "--port", "0", "--no-open"],
  { stdio: ["ignore", "pipe", "inherit"] });
const closed = once(server, "close");
const output = createInterface({ input: server.stdout });
let browser;

try {
  const address = await Promise.race([
    once(output, "line").then(([line]) => line),
    closed.then(([code]) => { throw new Error("Server exited with code " + code); }),
  ]);
  browser = await chromium.launch(process.env.WORKSHOP_CHROME_PATH
    ? { executablePath: process.env.WORKSHOP_CHROME_PATH }
    : {});
  const page = await browser.newPage({ acceptDownloads: true });
  page.setDefaultTimeout(8000);
  const failure = [];
  page.on("pageerror", error => failure.push(error.message));
  await page.goto(address);
  await page.getByRole("button", { name: "Eligibility and quote routing" }).click();
  const ops = page.locator("section.card").filter({ hasText: "Operations" });
  await ops.getByRole("button", { name: "Concern" }).click();
  await ops.getByLabel("Working comment").fill("PRIVATE BROWSER NOTE");
  await page.getByLabel("Joint wording").fill("Trial direct quote requests.");
  await page.getByLabel("Status", { exact: true }).selectOption("agreed in principle");
  await page.getByLabel("Owner", { exact: true }).fill("Procurement");
  await page.getByLabel("Next action").fill("Define exceptions.");
  await page.getByLabel("Due date").fill("2030-01-15");

  const backupEvent = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download backup" }).click();
  const backup = await backupEvent;
  await backup.saveAs(join(workspace, "backup.json"));
  await page.reload();
  await page.getByLabel("Joint wording").waitFor();
  assert.equal(await page.getByLabel("Joint wording").inputValue(), "Trial direct quote requests.");
  await page.getByLabel("Joint wording").fill("Changed after backup");
  await page.getByRole("button", { name: "Save now" }).click();
  await page.getByRole("status").filter({ hasText: "Saved at" }).waitFor();

  page.once("dialog", dialog => dialog.accept());
  await page.locator("#restore-file").setInputFiles(join(workspace, "backup.json"));
  await page.getByRole("status").filter({ hasText: "Backup restored" }).waitFor();
  assert.equal(await page.getByLabel("Joint wording").inputValue(), "Trial direct quote requests.");
  const secondDay = page.locator("nav section").filter({ hasText: "Day 2" });
  await secondDay.getByRole("button", { name: "Overview and recap" }).click();
  await page.getByText("Carry-forward from earlier sessions").waitFor();
  assert.match(await page.locator("main").innerText(), /Trial direct quote requests/);
  await page.getByRole("button", { name: "Existing editions" }).click();
  await page.getByRole("heading", { name: "Existing editions" }).waitFor();
  await page.getByLabel("Joint wording").fill("Validate existing orders.");
  await page.getByLabel("Status", { exact: true }).selectOption("proposed");
  await page.getByRole("button", { name: "Owners and approval path" }).click();
  await page.getByRole("heading", { name: "Owners and approval path" }).waitFor();
  await page.getByLabel("Joint wording").fill("Read the Term Sheet together.");
  await page.getByLabel("Status", { exact: true }).selectOption("agreed in principle");
  await page.locator("#review").click();
  const dialog = page.getByRole("dialog");
  await dialog.waitFor();
  const preview = await dialog.locator("pre").innerText();
  assert.match(preview, /Trial direct quote requests/);
  assert.match(preview, /Validate existing orders/);
  assert.match(preview, /Read the Term Sheet together/);
  assert.match(preview, /Status: Open/);
  assert.doesNotMatch(preview, /PRIVATE BROWSER NOTE|Changed after backup/);
  const exportEvent = page.waitForEvent("download");
  await dialog.getByRole("button", { name: "Export Markdown" }).click();
  const exportFile = await exportEvent;
  await exportFile.saveAs(join(workspace, "term-sheet.md"));
  assert.equal((await readFile(join(workspace, "term-sheet.md"), "utf8")).trim(), preview.trim());
  assert.deepEqual(failure, []);
  console.log("Browser test passed: three perspectives, save, reload, backup, restore, recap, preview and export");
} finally {
  await browser?.close();
  output.close();
  server.kill();
  await closed;
  await rm(workspace, { recursive: true, force: true });
}
