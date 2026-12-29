const CACHE = "astra-shell-v1";
const shell = ["", "style.css", "app.js", "risk.js", "community.js", "voice.js", "capture.js",
  "manifest.webmanifest", "icon-192.png", "icon-512.png"].map(path => "/app/" + path);
self.addEventListener("install", event => event.waitUntil(
  caches.open(CACHE).then(cache => cache.addAll(shell.map(path =>
    new Request(path, {credentials:"omit", cache:"reload", redirect:"error"}))))
));
self.addEventListener("activate", event => event.waitUntil((async () => {
  for (const key of await caches.keys()) {
    if (key.startsWith("astra-shell-") && key !== CACHE) await caches.delete(key);
  }
  await clients.claim();
})()));

async function receive(request) {
  const reject = () => new Response("Invalid share. Open Cyber Astra and paste public text or a link.", {
    status:400, headers:{"Cache-Control":"no-store","Content-Type":"text/plain"}
  });
  if (request.headers.get("content-type")?.split(";")[0] !== "application/x-www-form-urlencoded") return reject();
  const body = await request.text();
  if (body.length > 24000) return reject();
  const fields = new URLSearchParams(body);
  for (const key of fields.keys()) {
    if (!["url","text"].includes(key) || fields.getAll(key).length > 1) return reject();
  }
  const url = fields.get("url")?.trim();
  const text = fields.get("text")?.trim();
  const value = url || text;
  if (!value || value.length > 2000 || /[\x00-\x08\x0b-\x1f\x7f\ufffd]/.test(value) ||
      (url && text && text !== url)) return reject();
  if (url || /^[a-z][\w+.-]*:/i.test(value)) {
    if (value.length > 1800 || !/^https?:\/\/[a-z0-9.-]+(?:\/[a-z0-9._/-]*)?$/i.test(value)) return reject();
    try {
      const host = new URL(value).hostname;
      if (!/^[a-z0-9.-]+\.[a-z]{2,24}$/i.test(host) || /\.(local|internal|localhost|lan|home)$/i.test(host)) return reject();
    } catch { return reject(); }
  }
  // Never persist the POST body or put it in a query string.
  const page = await (await caches.open(CACHE)).match("/app/");
  if (!page) return reject();
  const html = (await page.text()).replace("<html ", '<html data-shared="' + encodeURIComponent(value) + '" ');
  return new Response(html, {headers:{"Content-Type":"text/html;charset=utf-8","Cache-Control":"no-store"}});
}
self.addEventListener("fetch", event => {
  const request = event.request, url = new URL(request.url);
  if (url.origin !== location.origin || url.search) return;
  if (url.pathname === "/app/share" && request.method === "POST") {
    event.respondWith(receive(request));
  } else if (request.method === "GET" && shell.includes(url.pathname)) {
    event.respondWith(caches.open(CACHE).then(async cache => (await cache.match(request)) || fetch(request)));
  }
});
