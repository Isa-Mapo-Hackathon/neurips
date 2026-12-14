// Run with Node 22 and a Chromium executable. No browser profile or network service is required.
const {spawn} = require("node:child_process");
const {once} = require("node:events");
const {mkdtemp, rm} = require("node:fs/promises");
const {tmpdir} = require("node:os");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const assert = require("node:assert/strict");

async function check() {
  const chrome = process.argv[2];
  if (!chrome) throw new Error("Usage: node tests/check_space.cjs CHROMIUM_EXECUTABLE");
  const profile = await mkdtemp(path.join(tmpdir(), "c4-render-"));
  const browser = spawn(chrome, [
    "--headless", "--no-first-run", "--disable-background-networking", "--disable-sync",
    "--disable-extensions", "--remote-debugging-pipe", "--user-data-dir=" + profile,
  ], {stdio: ["ignore", "ignore", "ignore", "pipe", "pipe"]});
  const closed = once(browser, "exit");
  const pending = new Map();
  let lastId = 0;
  let buffer = "";
  let sessionId;
  browser.stdio[4].setEncoding("utf8");
  browser.stdio[4].on("data", chunk => {
    buffer += chunk;
    let cut;
    while ((cut = buffer.indexOf("\0")) >= 0) {
      const reply = JSON.parse(buffer.slice(0, cut));
      buffer = buffer.slice(cut + 1);
      const channel = pending.get(reply.id);
      if (channel) {
        pending.delete(reply.id);
        if (reply.error) channel.reject(new Error(reply.error.message));
        else channel.resolve(reply.result);
      }
    }
  });
  function send(method, params = {}, session = sessionId) {
    const id = ++lastId;
    return new Promise((resolve, reject) => {
      pending.set(id, {resolve, reject});
      browser.stdio[3].write(JSON.stringify({id, method, params, sessionId: session}) + "\0");
    });
  }
  function evaluate(expression) {
    return send("Runtime.evaluate", {expression, returnByValue: true})
      .then(response => response.result.value);
  }
  const failPending = () => {
    for (const {reject} of pending.values()) reject(new Error("Chromium closed during test"));
    pending.clear();
  };
  browser.once("exit", failPending);
  browser.once("error", failPending);
  const watchdog = setTimeout(() => browser.kill(), 30000);
  try {
    const {targetId} = await send("Target.createTarget", {url: "about:blank"});
    ({sessionId} = await send("Target.attachToTarget", {targetId, flatten: true}));
    await send("Page.enable");
    await send("Accessibility.enable");
    const url = pathToFileURL(path.resolve(__dirname, "../submission/space/index.html")).href;
    for (const width of [320, 390, 1280]) {
      await send("Emulation.setDeviceMetricsOverride", {width, height: 900, deviceScaleFactor: 1, mobile: false});
      await send("Page.navigate", {url});
      while (!await evaluate("document.readyState === 'complete' && !!document.querySelector('.plotrow')")) {
        await new Promise(resolve => setTimeout(resolve, 50));
      }
      assert.deepEqual(await evaluate(`[
        document.documentElement.scrollWidth, innerWidth, document.querySelectorAll('.plotrow').length,
        document.querySelectorAll('#paired tbody tr').length,
        document.querySelectorAll('#logistic tbody tr').length,
        document.querySelector('#logistic tbody tr:last-child td:nth-child(3)').textContent]`), [width, width, 6, 6, 7, '2.475']);
      const study = require("../submission/space/results.json").logistic_sensitivity;
      for (const loss of ["pile", "mean10", "pile"]) {
        const data = await evaluate(`(() => {
          const choice = document.querySelector('input[name="loss"][value="${loss}"]');
          if (!choice) return null;
          choice.click();
          const values = nodes => [...nodes].filter(el => el.getClientRects().length)
            .map(el => el.textContent.trim());
          return {
            scores: values(document.querySelectorAll('.metrics .value')),
            rows: [...document.querySelectorAll('.plotrow')].map(row => [
              row.querySelector('strong').textContent,
              ...values(row.querySelectorAll('.track b'))
            ]),
            bars: [...document.querySelectorAll('.track i')].filter(el => el.getClientRects().length)
              .map(el => parseFloat(el.style.width)),
            fits: document.documentElement.scrollWidth === innerWidth
          };
        })()`);
        assert.ok(data, "Missing Logistic loss selector");
        const scores = row => [row.neuneu, row[loss], row.lcpfn];
        const display = row => scores(row).map(v => v.toFixed(3));
        assert.deepEqual(data.scores, display(study.equal_size));
        assert.deepEqual(data.rows, Object.entries(study.by_size).map(([size,row]) => [size,...display(row)]));
        const expected = Object.values(study.by_size).flatMap(row => scores(row).map(v => 100*v/5));
        assert.equal(data.bars.length, expected.length);
        data.bars.forEach((width, i) => assert.ok(Math.abs(width - expected[i]) < 0.001));
        assert.ok(data.fits);
      }
      for (const type of ["keyDown", "keyUp"]) {
        await send("Input.dispatchKeyEvent", {type, key: "Tab", code: "Tab", windowsVirtualKeyCode: 9});
      }
      assert.equal(await evaluate("document.activeElement.textContent"), "Skip to results");
      const {nodes} = await send("Accessibility.getFullAXTree");
      assert.equal(nodes.filter(node => node.role?.value === "table").length, 2);
      console.log(width + " px: chart, table, viewport and keyboard checks passed");
    }
  } finally {
    clearTimeout(watchdog);
    browser.kill();
    await closed;
    await rm(profile, {recursive: true, force: true});
  }
}

check().catch(error => { console.error(error.message); process.exitCode = 1; });
