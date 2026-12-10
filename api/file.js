// RBS CDN unified file endpoint with multi-storage fallback.
// GET /cdn/covers/<slug>.jpg  (rewritten to /api/file?path=covers/<slug>.jpg)
// Fallback chain: Vercel static (same deployment) -> jsDelivr/GitHub -> Google Drive -> chacha-vm -> Telegram vault.
// Manifest (data/manifest.json) maps each path to per-storage locators.
import manifest from "../data/manifest.json" with { type: "json" };

const JSDELIVR = "https://cdn.jsdelivr.net/gh/datellmlab/rbs-cdn@main/public";
const VM_BASE = process.env.VM_CDN_BASE || "https://chacha-vm.tail8c9c34.ts.net/cdn";

async function tryFetch(url) {
  try {
    const r = await fetch(url, { redirect: "follow" });
    if (r.ok) return r;
  } catch (_) {}
  return null;
}

export default async function handler(req, res) {
  const path = (req.query.path || "").toString().replace(/^\/+/, "");
  if (!path || path.includes("..")) return res.status(400).json({ error: "bad path" });
  const entry = manifest.files?.[path];

  const candidates = [];
  candidates.push(`${JSDELIVR}/${path}`);
  if (entry?.drive_id) candidates.push(`https://lh3.googleusercontent.com/d/${entry.drive_id}=w1600`);
  candidates.push(`${VM_BASE}/${path}`);
  if (entry?.telegram_file_id && process.env.TELEGRAM_BOT_TOKEN) {
    try {
      const g = await fetch(`https://api.telegram.org/bot${process.env.TELEGRAM_BOT_TOKEN}/getFile?file_id=${entry.telegram_file_id}`).then(r => r.json());
      if (g.ok) candidates.push(`https://api.telegram.org/file/bot${process.env.TELEGRAM_BOT_TOKEN}/${g.result.file_path}`);
    } catch (_) {}
  }

  for (const url of candidates) {
    const r = await tryFetch(url);
    if (r) {
      const buf = Buffer.from(await r.arrayBuffer());
      res.setHeader("Content-Type", r.headers.get("content-type") || entry?.mime || "application/octet-stream");
      res.setHeader("Cache-Control", "public, max-age=31536000, immutable");
      res.setHeader("X-CDN-Source", new URL(url).hostname);
      return res.status(200).send(buf);
    }
  }
  return res.status(404).json({ error: "not found in any storage", path });
}
