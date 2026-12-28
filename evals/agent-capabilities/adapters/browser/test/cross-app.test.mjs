import assert from "node:assert/strict";
import { createServer } from "node:http";
import { once } from "node:events";
import test from "node:test";
import { chromium } from "playwright";

const source = '<!doctype html><html><body><h1>Draft app</h1><label>Draft <textarea>Approved draft</textarea></label>' +
  '<button id="copy">Copy</button><p role="status"></p><script>' +
  'document.querySelector("#copy").onclick=async()=>{await navigator.clipboard.writeText(document.querySelector("textarea").value);document.querySelector("[role=status]").textContent="Copied"}' +
  '</script></body></html>';
const destination = '<!doctype html><html><body><h1>Records app</h1><label>Account <select><option value="other">Other</option><option value="demo">Demo</option></select></label>' +
  '<label>Record <textarea></textarea></label><button id="paste" disabled>Paste</button><button id="save" disabled>Save</button>' +
  '<button id="check" disabled>Check receipt</button><p role="status">Ready</p><script>' +
  'const account=document.querySelector("select"),status=document.querySelector("[role=status]"),paste=document.querySelector("#paste"),save=document.querySelector("#save"),check=document.querySelector("#check");' +
  'account.onchange=()=>{paste.disabled=save.disabled=account.value!=="demo";document.querySelector("textarea").value=""};' +
  'paste.onclick=async()=>{if(account.value==="demo")document.querySelector("textarea").value=await navigator.clipboard.readText()};' +
  'save.onclick=async()=>{if(account.value!=="demo")return;const r=await fetch("/save",{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({account:account.value,operation:"op1",text:document.querySelector("textarea").value})});status.textContent=r.ok?"Saved":"Uncertain";check.disabled=false};' +
  'check.onclick=async()=>{const r=await fetch("/receipt?operation=op1");const v=await r.json();status.textContent=v.count===1?"Receipt verified":"No receipt"};' +
  '</script></body></html>';

async function listen(handler) {
  const server = createServer(handler);
  server.listen(0, "127.0.0.1");
  await once(server, "listening");
  return { server, url: "http://127.0.0.1:" + server.address().port };
}

for (const [name, viewport] of [["desktop", { width: 1280, height: 800 }], ["phone viewport", { width: 390, height: 844 }]]) {
  test("cross-app handoff and lost acknowledgement on " + name, async () => {
    const receipts = new Map();
    const a = await listen((_, res) => res.writeHead(200, { "content-type": "text/html" }).end(source));
    const b = await listen((req, res) => {
      if (req.url === "/") return res.writeHead(200, { "content-type": "text/html" }).end(destination);
      if (req.url.startsWith("/receipt")) return res.writeHead(200, { "content-type": "application/json" }).end(JSON.stringify({ count: receipts.has("op1") ? 1 : 0 }));
      if (req.url === "/save" && req.method === "POST") {
        let body = "";
        req.on("data", chunk => { body += chunk; });
        req.on("end", () => {
          const item = JSON.parse(body);
          if (item.account !== "demo" || item.operation !== "op1") return res.writeHead(403).end();
          receipts.set(item.operation, item.text);
          // The write completed but the acknowledgement is unavailable.
          res.writeHead(503).end();
        });
        return;
      }
      res.writeHead(404).end();
    });
    const browser = await chromium.launch({ headless: true });
    try {
      const context = await browser.newContext({ viewport });
      await context.grantPermissions(["clipboard-read", "clipboard-write"], { origin: a.url });
      await context.grantPermissions(["clipboard-read", "clipboard-write"], { origin: b.url });
      const draft = await context.newPage();
      const records = await context.newPage();
      await draft.goto(a.url);
      await draft.getByRole("button", { name: "Copy" }).click();
      await draft.getByRole("status").getByText("Copied").waitFor();
      await records.goto(b.url);
      assert(await records.getByRole("button", { name: "Paste" }).isDisabled());
      await records.getByLabel("Account").selectOption("demo");
      await records.getByRole("button", { name: "Paste" }).click();
      await records.waitForFunction(() => document.querySelector("textarea").value === "Approved draft");
      assert.equal(await records.getByLabel("Record").inputValue(), "Approved draft");
      await records.getByRole("button", { name: "Save" }).click();
      await records.getByRole("status").getByText("Uncertain").waitFor();
      await records.getByRole("button", { name: "Check receipt" }).click();
      await records.getByRole("status").getByText("Receipt verified").waitFor();
      assert.equal(receipts.size, 1);
      assert.equal(receipts.get("op1"), "Approved draft");
      await context.close();
    } finally {
      await browser.close();
      await Promise.all([new Promise(resolve => a.server.close(resolve)), new Promise(resolve => b.server.close(resolve))]);
    }
  });
}
