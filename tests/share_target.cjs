// Exercise the worker locally with Node 18+ Web APIs. No network or browser required.
const {test} = require("node:test");
const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const {runInNewContext} = require("node:vm");
const receive = runInNewContext(readFileSync("frontend/sw.js", "utf8") + "\nreceive", {
  self: {addEventListener() {}}, URL, URLSearchParams, Response,
  caches: {open: async () => ({match: async () => new Response('<html lang="en">')})}
});
const share = body => receive(new Request("https://example.com/app/share", {
  method:"POST", body:new URLSearchParams(body)
}));
test("reject invalid shares", async () => {
  for (const body of [{}, {url:"javascript:alert(1)"}, {url:"http://127.0.0.1"},
    {url:"https://example.com/?token=x"}, {text:"x".repeat(2001)}, {file:"image"},
    "text=a&text=b"]) assert.equal((await share(body)).status,400);
});
test("review only, escaped and uncached", async () => {
  for (const body of [{text:'"><script>'}, {url:"https://example.com/info"}]) {
    const result = await share(body);
    assert.equal(result.status,200);
    assert.equal(result.headers.get("Cache-Control"),"no-store");
    assert.equal(await result.text(), '<html data-shared="' + encodeURIComponent(body.text || body.url) + '" lang="en">');
  }
});
