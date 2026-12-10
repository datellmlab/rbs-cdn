// RBS CDN proxy fallback: jsDelivr -> Google Drive -> chacha-vm
const MANIFEST_URL = "https://cdn.jsdelivr.net/gh/datellmlab/rbs-cdn@main/data/manifest.json";
let manifestCache = null;
async function getManifest() {
  if (manifestCache) return manifestCache;
  const r = await fetch(MANIFEST_URL);
  manifestCache = await r.json();
  return manifestCache;
}
export async function onRequest(context) {
  const url = new URL(context.request.url);
  const path = url.pathname.replace(/^\/cdn\//, "");
  const candidates = [
    ["jsdelivr", `https://cdn.jsdelivr.net/gh/datellmlab/rbs-cdn@main/public/${path}`],
    ["vm", `https://chacha-vm.tail8c9c34.ts.net/cdn/${path}`],
  ];
  try {
    const m = await getManifest();
    const entry = m.files[path];
    if (entry && entry.urls && entry.urls.drive) candidates.splice(1, 0, ["drive", entry.urls.drive]);
  } catch (e) {}
  for (const [name, u] of candidates) {
    try {
      const r = await fetch(u, { headers: { "User-Agent": "rbs-cdn-pages-proxy" } });
      if (r.ok) {
        const headers = new Headers(r.headers);
        headers.set("X-CDN-Source", name);
        headers.set("Cache-Control", "public, max-age=31536000, immutable");
        headers.set("Access-Control-Allow-Origin", "*");
        return new Response(r.body, { status: 200, headers });
      }
    } catch (e) {}
  }
  return new Response("Not found in any storage", { status: 404 });
}
