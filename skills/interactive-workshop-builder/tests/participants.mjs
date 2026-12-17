import assert from "node:assert/strict";
import { execFileSync, spawn } from "node:child_process";
import { createHash, X509Certificate } from "node:crypto";
import { once } from "node:events";
import { mkdtemp, readFile, rm } from "node:fs/promises";
import { createRequire } from "node:module";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { createInterface } from "node:readline";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const { chromium, devices } = require(process.env.WORKSHOP_PLAYWRIGHT_MODULE || "playwright");
const address = process.env.WORKSHOP_TEST_PARTICIPANT_BIND || "127.0.0.1";
const jsQR = process.env.WORKSHOP_QR_DECODER ? require(process.env.WORKSHOP_QR_DECODER) : null;
const directory = await mkdtemp(join(tmpdir(), "workshop-two-clients-"));
const cert = join(directory, "test.pem");
const key = join(directory, "test-key.pem");
let server;
let closed;
let browser;

try {
  execFileSync("openssl", ["req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1",
    "-subj", "/CN=Fictional workshop test", "-addext", "subjectAltName=IP:" + address,
    "-keyout", key, "-out", cert], { stdio: "ignore" });
  const certificate = new X509Certificate(await readFile(cert));
  const pin = createHash("sha256").update(certificate.publicKey.export({ type: "spki", format: "der" })).digest("base64");

  const serverPath = fileURLToPath(new URL("../scripts/serve.py", import.meta.url));
  server = spawn("python3", [serverPath, "--workspace", directory, "--port", "0", "--no-open",
    "--participant-bind", address, "--participant-port", "0", "--tls-cert", cert, "--tls-key", key],
    { stdio: ["ignore", "pipe", "inherit"] });
  closed = once(server, "close");
  const output = createInterface({ input: server.stdout });
  const ready = new Promise(resolve => {
    const lines = [];
    output.on("line", line => { if (lines.push(line) === 2) resolve(lines); });
  });
  const [hostUrl, participantLine] = await Promise.race([
    ready,
    closed.then(([code]) => { throw new Error("Server exited with code " + code); }),
  ]);
  const participantUrl = participantLine.replace("Participant mode: ", "");
  assert.equal(new URL(participantUrl).hostname, address);

  browser = await chromium.launch({
    ...(process.env.WORKSHOP_CHROME_PATH ? { executablePath: process.env.WORKSHOP_CHROME_PATH } : {}),
    args: ["--ignore-certificate-errors-spki-list=" + pin, "--no-proxy-server",
      "--disable-background-timer-throttling", "--disable-renderer-backgrounding"],
  });
  const [host, first, second] = await Promise.all([
    browser.newPage(), browser.newPage({ viewport: { width: 1240, height: 900 } }),
    browser.newPage(devices["Pixel 7"]),
  ]);
  for (const page of [host, first, second]) page.setDefaultTimeout(12000);
  const problems = [];
  [host, first, second].forEach(page => page.on("pageerror", error => problems.push(error.message)));

  await host.addInitScript(() => { window.confirm = () => true; });
  await host.goto(hostUrl);
  await host.getByRole("button", { name: "Participant access" }).click();
  const invites = [];
  for (const perspective of ["Alder Supply • Commercial", "Harbor Works • Procurement"]) {
    await host.getByRole("button", { name: "Create link for " + perspective }).click();
    const link = host.getByRole("textbox", { name: perspective + " link" });
    await link.waitFor();
    const url = await link.inputValue();
    const qr = host.getByRole("img", { name: "Pairing QR code for " + perspective });
    await qr.waitFor();
    const pixels = await qr.evaluate(canvas => ({
      width: canvas.width, height: canvas.height,
      data: Array.from(canvas.getContext("2d").getImageData(0, 0, canvas.width, canvas.height).data),
    }));
    assert.ok(pixels.width > 150 && pixels.height === pixels.width);
    assert.ok(pixels.data.includes(0) && pixels.data.includes(255));
    if (jsQR) {
      const decoded = jsQR(Uint8ClampedArray.from(pixels.data), pixels.width, pixels.height);
      assert.equal(decoded?.data, url);
    }
    invites.push(url);
  }
  await host.getByRole("button", { name: "Close" }).click();

  await Promise.all([first.goto(invites[0]), second.goto(invites[1])]);
  await Promise.all([first, second].map(page => page.getByText("Waiting for the facilitator").waitFor()));
  await host.getByRole("button", { name: "Eligibility and quote routing" }).click();
  await Promise.all([first, second].map(page => page.getByRole("heading", { name: "Eligibility and quote routing" }).waitFor()));
  assert.equal(await first.getByText("Fictional agreement · clause 2").count(), 0);

  const rows = [[first, "support", "Alder concurrent submission"], [second, "concern", "Harbor concurrent submission"]];
  let arrived = 0;
  let release;
  const barrier = new Promise(resolve => { release = resolve; });
  await Promise.all(rows.map(async ([page, position, text]) => {
    await page.getByLabel("Your position").selectOption(position);
    await page.getByLabel("Your feedback").fill(text);
    await page.route("**/api/participant-feedback", async route => {
      if (++arrived === 2) release();
      await barrier;
      await route.continue();
    }, { times: 1 });
  }));
  await Promise.all(rows.map(([page]) => page.getByRole("button", { name: "Submit feedback" }).click()));
  await Promise.all(rows.map(([page]) => page.getByText("Feedback submitted to the facilitator").waitFor()));
  assert.equal(arrived, 2);

  await host.getByText(/Alder concurrent submission/).waitFor();
  await host.getByText(/Harbor concurrent submission/).waitFor();
  await host.locator('[data-perspective="supplier"]').getByText("Support", { exact: true }).waitFor();
  await host.locator('[data-perspective="buyer"]').getByText("Concern", { exact: true }).waitFor();
  const clientView = async page => page.evaluate(async () => (await fetch("/api/participant-view")).json());
  const [one, two] = await Promise.all([clientView(first), clientView(second)]);
  assert.equal(one.feedback.note, "Alder concurrent submission");
  assert.equal(two.feedback.note, "Harbor concurrent submission");
  assert.doesNotMatch(JSON.stringify(one), /Harbor concurrent submission/);
  assert.doesNotMatch(JSON.stringify(two), /Alder concurrent submission/);

  await second.getByLabel("Your feedback").fill("Harbor reconnect draft");
  await second.reload();
  await second.getByLabel("Your feedback").waitFor();
  assert.equal(await second.getByLabel("Your feedback").inputValue(), "Harbor reconnect draft");

  const roleChecks = await first.evaluate(async token => {
    const responses = await Promise.all([
      fetch("/api/backup"), fetch("/api/workshop"), fetch("/api/term-sheet"),
      fetch("/api/pair", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ token }) }),
      fetch("/api/participant-feedback", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ perspective: "buyer", topicId: "ordering", revision: 1, position: "", note: "Disallowed override" }) }),
    ]);
    return responses.map(response => response.status);
  }, new URLSearchParams(new URL(invites[0]).hash.slice(1)).get("invite"));
  assert.deepEqual(roleChecks, [404, 404, 404, 403, 400]);

  const backup = await host.evaluate(async () => (await fetch("/api/backup")).json());
  assert.deepEqual(backup.participantFeedback.map(row => row.note).sort(),
    ["Alder concurrent submission", "Harbor concurrent submission"]);
  const term = await host.evaluate(async () => (await fetch("/api/term-sheet")).text());
  assert.doesNotMatch(term, /concurrent submission/);
  const restored = await host.evaluate(async snapshot => {
    const response = await fetch("/api/restore", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ revision: snapshot.revision, backup: snapshot }),
    });
    return response.status;
  }, backup);
  assert.equal(restored, 200);
  const afterRestore = await clientView(first);
  assert.equal(afterRestore.feedback.note, "Alder concurrent submission");
  assert.ok(afterRestore.feedback.revision > one.feedback.revision);

  await host.getByRole("button", { name: "Participant access" }).click();
  await host.getByRole("button", { name: "End participant access" }).click();
  await host.getByText("Participant access ended. Existing submissions remain available.").waitFor();
  const revoked = await Promise.all([first, second].map(page => page.evaluate(async () =>
    (await fetch("/api/participant-view")).status)));
  assert.deepEqual(revoked, [401, 401]);
  assert.deepEqual(problems, []);
  console.log("Two independent HTTPS browser clients submitted concurrently. Both submissions persisted, stayed isolated, and reached the facilitator.");
} finally {
  await browser?.close();
  server?.kill();
  await closed;
  await rm(directory, { recursive: true, force: true });
}
