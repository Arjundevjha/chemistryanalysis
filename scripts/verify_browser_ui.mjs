#!/usr/bin/env node
/**
 * Real headless Google Chrome (CDP) interactive E2E & visual layout verification
 * for the H2 Chemistry (9729 / 9476) Archive web app.
 */
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import fs from "node:fs";

const WEB_DIR = "/Users/abc/Desktop/Study & School/H2_Chemistry/web";
const CHROME_BIN = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const NEXT_PORT = 3201;
const CDP_PORT = 9231;
const BASE_URL = `http://127.0.0.1:${NEXT_PORT}`;

const cleanEnv = { ...process.env };
for (const k of ["HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy", "ALL_PROXY", "all_proxy"]) {
  delete cleanEnv[k];
}
cleanEnv.NO_PROXY = "127.0.0.1,localhost";

async function waitForHttp(url, timeoutMs = 20000) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    try {
      const res = await fetch(url);
      if (res.ok) return res;
    } catch {
      // retry
    }
    await new Promise((r) => setTimeout(r, 250));
  }
  throw new Error(`Timed out waiting for ${url}`);
}

class CDPClient {
  constructor(wsUrl) {
    this.ws = new WebSocket(wsUrl);
    this.nextId = 1;
    this.pending = new Map();
    this.consoleErrors = [];
    this.pageExceptions = [];
  }
  async connect() {
    await new Promise((resolve, reject) => {
      this.ws.addEventListener("open", resolve, { once: true });
      this.ws.addEventListener("error", reject, { once: true });
    });
    this.ws.addEventListener("message", (ev) => {
      const msg = JSON.parse(ev.data.toString());
      if (msg.id && this.pending.has(msg.id)) {
        const { resolve, reject } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        if (msg.error) reject(new Error(msg.error.message));
        else resolve(msg.result);
      } else if (msg.method) {
        if (msg.method === "Runtime.consoleAPICalled" && msg.params.type === "error") {
          const text = (msg.params.args || []).map((a) => a.value ?? a.description ?? "").join(" ");
          this.consoleErrors.push(text);
        }
        if (msg.method === "Runtime.exceptionThrown") {
          this.pageExceptions.push(
            msg.params.exceptionDetails?.exception?.description ||
              msg.params.exceptionDetails?.text ||
              "Unknown exception"
          );
        }
        if (msg.method === "Log.entryAdded" && msg.params.entry?.level === "error") {
          this.consoleErrors.push(msg.params.entry.text);
        }
      }
    });
  }
  send(method, params = {}) {
    const id = this.nextId++;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }
  async eval(expression) {
    const res = await this.send("Runtime.evaluate", {
      expression,
      awaitPromise: true,
      returnByValue: true,
    });
    if (res.exceptionDetails) {
      throw new Error(`JS Eval Exception: ${res.exceptionDetails.exception?.description || res.exceptionDetails.text}`);
    }
    return res.result?.value;
  }
  close() {
    try { this.ws.close(); } catch { /* ignore */ }
  }
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function main() {
  const profileDir = `/tmp/chrome-h2chem-verify-${Date.now()}`;
  const nextProc = spawn("npx", ["next", "start", "-H", "127.0.0.1", "-p", String(NEXT_PORT)], {
    cwd: WEB_DIR,
    env: cleanEnv,
    stdio: ["ignore", "pipe", "pipe"],
  });

  let chromeProc = null;
  let cdp = null;

  try {
    await waitForHttp(BASE_URL, 20000);
    console.log(`[OK] H2 Chemistry Next.js server listening at ${BASE_URL}`);

    chromeProc = spawn(
      CHROME_BIN,
      [
        "--headless=new",
        "--disable-gpu",
        "--no-first-run",
        "--no-default-browser-check",
        `--remote-debugging-port=${CDP_PORT}`,
        `--user-data-dir=${profileDir}`,
        "--proxy-bypass-list=<-loopback>",
        "--window-size=1440,900",
        "about:blank",
      ],
      { env: cleanEnv, stdio: ["ignore", "pipe", "pipe"] }
    );

    const targetsRes = await waitForHttp(`http://127.0.0.1:${CDP_PORT}/json/list`, 15000);
    const targets = await targetsRes.json();
    const pageTarget = targets.find((t) => t.type === "page") || targets[0];
    assert.ok(pageTarget?.webSocketDebuggerUrl, "No CDP page target found");

    cdp = new CDPClient(pageTarget.webSocketDebuggerUrl);
    await cdp.connect();
    await cdp.send("Page.enable");
    await cdp.send("Runtime.enable");
    await cdp.send("Log.enable");
    await cdp.send("Emulation.setDeviceMetricsOverride", {
      width: 1440,
      height: 900,
      deviceScaleFactor: 2,
      mobile: false,
    });

    await cdp.send("Page.navigate", { url: BASE_URL });
    await sleep(2200);

    // 1. Desktop DOM, section order, 18 schools, 16 strategy cards, 6 SVG diagrams, 0 overflow
    const desktop = await cdp.eval(`(() => {
      const meth = document.getElementById('methodology');
      const strat = document.getElementById('strategies');
      const footer = document.querySelector('footer');
      const schools = document.querySelectorAll('section[id^="school-"]');
      const cards = document.querySelectorAll('#strategies section[id^="strategy-"]');
      const diagrams = [...document.querySelectorAll('#strategies [data-diagram-id]')].map(el => ({
        id: el.getAttribute('data-diagram-id'),
        w: Math.round(el.getBoundingClientRect().width),
        h: Math.round(el.getBoundingClientRect().height),
      }));
      return {
        methTop: meth?.getBoundingClientRect().top ?? -1,
        stratTop: strat?.getBoundingClientRect().top ?? -1,
        footerTop: footer?.getBoundingClientRect().top ?? -1,
        schoolCount: schools.length,
        cardCount: cards.length,
        diagrams,
        overflow: document.documentElement.scrollWidth - window.innerWidth,
        openSolutions: document.querySelectorAll('#strategies button[aria-expanded="true"]').length,
      };
    })()`);
    console.log("[H2 CHEM DESKTOP]", JSON.stringify(desktop));
    assert.ok(desktop.methTop > 0 && desktop.stratTop > desktop.methTop && desktop.footerTop > desktop.stratTop);
    assert.equal(desktop.schoolCount, 18, "Expected 18 school sections");
    assert.equal(desktop.cardCount, 16, "Expected 16 strategy cards");
    assert.equal(desktop.openSolutions, 32, "Expected 32 open worked solutions");
    assert.ok(desktop.overflow <= 1, `Desktop horizontal overflow: ${desktop.overflow}px`);
    assert.equal(desktop.diagrams.length, 6, `Expected 6 rendered Chemistry SVG diagrams, got ${desktop.diagrams.length}`);
    for (const d of desktop.diagrams) {
      assert.ok(d.w > 150 && d.h > 80, `SVG diagram ${d.id} collapsed: ${d.w}x${d.h}`);
    }

    // 2. Pillar & Paper filters + Search + Reset
    const filters = await cdp.eval(`(async () => {
      const tabs = [...document.querySelectorAll('#strategies [role="tab"]')];
      tabs.find(b => b.textContent.includes('Pillar I:')).click();
      await new Promise(r => setTimeout(r, 80));
      const p1Tab = document.querySelectorAll('#strategies section[id^="strategy-"]').length;
      tabs.find(b => b.textContent.includes('All (16)')).click();
      await new Promise(r => setTimeout(r, 80));

      const grp = document.querySelector('#strategies [aria-label="Filter strategies by paper"]');
      const pBtns = [...grp.querySelectorAll('button')];
      pBtns.find(b => b.textContent.trim() === 'P1').click();
      await new Promise(r => setTimeout(r, 80));
      const p1Ids = [...document.querySelectorAll('#strategies section[id^="strategy-"]')].map(e => e.id);
      pBtns.find(b => b.textContent.trim() === 'All').click();
      await new Promise(r => setTimeout(r, 80));

      const input = document.querySelector('#strategies input[type="search"]');
      const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
      setter.call(input, 'Born-Haber');
      input.dispatchEvent(new Event('input', { bubbles: true }));
      await new Promise(r => setTimeout(r, 100));
      const bhCount = document.querySelectorAll('#strategies section[id^="strategy-"]').length;
      setter.call(input, '');
      input.dispatchEvent(new Event('input', { bubbles: true }));
      await new Promise(r => setTimeout(r, 100));
      const resetCount = document.querySelectorAll('#strategies section[id^="strategy-"]').length;
      return { p1Tab, p1Len: p1Ids.length, p1HasS13: p1Ids.includes('strategy-S13'), bhCount, resetCount };
    })()`);
    console.log("[H2 CHEM FILTERS]", filters);
    assert.equal(filters.p1Tab, 4);
    assert.equal(filters.p1Len, 14, "P1 should show 14 strategies (all except S13, S14)");
    assert.equal(filters.p1HasS13, false);
    assert.ok(filters.bhCount >= 1);
    assert.equal(filters.resetCount, 16);

    // 3. Self-Test Mode toggle
    const selfTest = await cdp.eval(`(async () => {
      const getToggle = () => [...document.querySelectorAll('#strategies button')].find(
        b => b.textContent.includes('Hide All Solutions') || b.textContent.includes('Show All 32 Solutions')
      );
      getToggle().click();
      await new Promise(r => setTimeout(r, 100));
      const hiddenOpen = document.querySelectorAll('#strategies button[aria-expanded="true"]').length;
      getToggle().click();
      await new Promise(r => setTimeout(r, 100));
      const restoredOpen = document.querySelectorAll('#strategies button[aria-expanded="true"]').length;
      return { hiddenOpen, restoredOpen };
    })()`);
    console.log("[H2 CHEM SELF-TEST]", selfTest);
    assert.deepEqual(selfTest, { hiddenOpen: 0, restoredOpen: 32 });

    // 4. Mobile Viewport Check (390x844)
    await cdp.send("Emulation.setDeviceMetricsOverride", {
      width: 390,
      height: 844,
      deviceScaleFactor: 2,
      mobile: true,
    });
    await sleep(300);
    const mobileOverflow = await cdp.eval(`document.documentElement.scrollWidth - window.innerWidth`);
    console.log("[H2 CHEM MOBILE 390px OVERFLOW]", mobileOverflow);
    assert.ok(mobileOverflow <= 1, `Mobile horizontal overflow: ${mobileOverflow}px`);

    // 5. Zero Console / Runtime / Hydration Errors
    console.log("[H2 CHEM CONSOLE ERRORS]", cdp.consoleErrors.length, cdp.consoleErrors);
    console.log("[H2 CHEM PAGE EXCEPTIONS]", cdp.pageExceptions.length, cdp.pageExceptions);
    assert.equal(cdp.consoleErrors.length, 0, `Console errors: ${cdp.consoleErrors.join(" | ")}`);
    assert.equal(cdp.pageExceptions.length, 0, `Page exceptions: ${cdp.pageExceptions.join(" | ")}`);

    console.log("\nH2 CHEMISTRY REAL-BROWSER E2E & RESPONSIVE ASSERTIONS PASSED!");
  } finally {
    if (cdp) cdp.close();
    if (chromeProc) chromeProc.kill("SIGTERM");
    nextProc.kill("SIGTERM");
    await sleep(300);
    try { fs.rmSync(profileDir, { recursive: true, force: true }); } catch { /* ignore */ }
  }
}

main().catch((err) => {
  console.error("H2 CHEMISTRY BROWSER VERIFICATION FAILED:", err);
  process.exit(1);
});
