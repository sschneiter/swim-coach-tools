// /admin: usage stats and the error log, protected by the ADMIN_PASSWORD secret.

function esc(v: unknown): string {
  return String(v ?? "")
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

type Row = Record<string, unknown>;

async function all(db: D1Database, sql: string, ...args: unknown[]): Promise<Row[]> {
  const r = await db.prepare(sql).bind(...args).all<Row>();
  return r.results || [];
}

function table(title: string, cols: [string, string][], rows: Row[], note = ""): string {
  const head = cols.map(([, label]) => `<th>${esc(label)}</th>`).join("");
  const body = rows.length
    ? rows.map((r) => `<tr>${cols.map(([k]) => `<td>${esc(r[k])}</td>`).join("")}</tr>`).join("")
    : `<tr><td colspan="${cols.length}" class="muted">Nothing yet.</td></tr>`;
  return `<section><h2>${esc(title)}</h2>${note ? `<p class="muted">${esc(note)}</p>` : ""}
    <div class="scroll"><table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></div></section>`;
}

export async function adminPage(db: D1Database, days: number): Promise<Response> {
  const since = new Date(Date.now() - days * 86400_000).toISOString();
  const humans = `device NOT IN ('Bot','Script')`;

  const [totals] = await all(db, `
    SELECT COUNT(DISTINCT visitor) AS visitors,
      SUM(type='page_view') AS page_views,
      SUM(type='pdf_upload') AS pdf_uploads,
      SUM(type='convert_done') AS conversions,
      SUM(type='highlight') AS highlights,
      SUM(type='download') AS downloads
    FROM events WHERE ts >= ? AND ${humans}`, since);
  const [errCount] = await all(db, `SELECT COUNT(*) AS n FROM errors WHERE ts >= ?`, since);

  const daily = await all(db, `
    SELECT substr(ts,1,10) AS day, COUNT(DISTINCT visitor) AS visitors,
      SUM(type='page_view') AS page_views, SUM(type='pdf_upload') AS pdf_uploads,
      SUM(type='convert_done') AS conversions, SUM(type='highlight') AS highlights
    FROM events WHERE ts >= ? AND ${humans} GROUP BY day ORDER BY day DESC`, since);
  const meets = await all(db, `
    SELECT meet, COUNT(*) AS uploads, COUNT(DISTINCT visitor) AS people, MAX(substr(ts,1,10)) AS last_seen
    FROM events WHERE ts >= ? AND meet IS NOT NULL AND meet != '' AND ${humans}
    GROUP BY meet ORDER BY uploads DESC LIMIT 30`, since);
  const places = await all(db, `
    SELECT COALESCE(city,'?') || ', ' || COALESCE(region,'?') || ', ' || COALESCE(country,'?') AS place,
      COUNT(DISTINCT visitor) AS visitors, COUNT(*) AS actions
    FROM events WHERE ts >= ? AND ${humans} GROUP BY place ORDER BY visitors DESC LIMIT 25`, since);
  const devices = await all(db, `
    SELECT device, COUNT(DISTINCT visitor) AS visitors FROM events WHERE ts >= ?
    GROUP BY device ORDER BY visitors DESC`, since);
  const referrers = await all(db, `
    SELECT referrer, COUNT(DISTINCT visitor) AS visitors FROM events
    WHERE ts >= ? AND referrer IS NOT NULL AND ${humans} GROUP BY referrer ORDER BY visitors DESC LIMIT 15`, since);
  const recent = await all(db, `
    SELECT substr(ts,1,19) AS time, type, device, COALESCE(city,'') AS city, COALESCE(meet,'') AS meet,
      COALESCE(data,'') AS details, ms, substr(visitor,1,8) AS visitor
    FROM events WHERE ${humans} ORDER BY id DESC LIMIT 60`);
  const errors = await all(db, `
    SELECT substr(ts,1,19) AS time, source, status, path, message, COALESCE(detail,'') AS detail,
      device, substr(COALESCE(visitor,''),1,8) AS visitor
    FROM errors ORDER BY id DESC LIMIT 60`);

  const t = totals || {};
  const card = (label: string, v: unknown) =>
    `<div class="card"><div class="num">${esc(v ?? 0)}</div><div class="muted">${esc(label)}</div></div>`;
  const ranges = [7, 30, 90].map((d) =>
    d === days ? `<strong>${d} days</strong>` : `<a href="/admin?days=${d}">${d} days</a>`).join(" · ");

  const html = `<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Heat Sheet Helper stats</title>
<style>
:root { color-scheme: light dark; --bg:#f8fafc; --fg:#0f172a; --muted:#64748b; --card:#fff; --line:#e2e8f0; }
@media (prefers-color-scheme: dark) { :root { --bg:#0b1220; --fg:#e2e8f0; --muted:#94a3b8; --card:#111a2e; --line:#1f2a44; } }
body { margin:0; background:var(--bg); color:var(--fg); font:14px -apple-system, system-ui, sans-serif; }
main { max-width:1100px; margin:0 auto; padding:16px; }
h1 { font-size:20px; margin:8px 0 4px; } h2 { font-size:16px; margin:24px 0 8px; }
.muted { color:var(--muted); font-size:12px; }
.cards { display:grid; grid-template-columns:repeat(auto-fit,minmax(130px,1fr)); gap:10px; margin-top:12px; }
.card { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:12px; }
.num { font-size:24px; font-weight:600; }
.scroll { overflow-x:auto; background:var(--card); border:1px solid var(--line); border-radius:10px; }
table { border-collapse:collapse; width:100%; } th, td { text-align:left; padding:6px 10px; border-bottom:1px solid var(--line); vertical-align:top; }
th { font-size:12px; color:var(--muted); font-weight:600; } td { max-width:420px; overflow-wrap:anywhere; }
a { color:#2563eb; }
</style></head><body><main>
<h1>Heat Sheet Helper stats</h1>
<p class="muted">Last ${days} days (${ranges}). Visitors are anonymous browser ids; bots and scripts are left out. Times are UTC.</p>
<div class="cards">
${card("Visitors", t.visitors)}${card("Page views", t.page_views)}${card("PDF uploads", t.pdf_uploads)}
${card("Photo / scan conversions", t.conversions)}${card("Highlights made", t.highlights)}
${card("PDFs opened", t.downloads)}${card("Errors", errCount?.n)}
</div>
${table("By day", [["day", "Day"], ["visitors", "Visitors"], ["page_views", "Page views"], ["pdf_uploads", "PDF uploads"], ["conversions", "Conversions"], ["highlights", "Highlights"]], daily)}
${table("Meets people brought", [["meet", "Meet"], ["uploads", "Uploads"], ["people", "People"], ["last_seen", "Last seen"]], meets)}
${table("Where visitors are", [["place", "City, region, country"], ["visitors", "Visitors"], ["actions", "Actions"]], places, "Approximate, from Cloudflare's network location.")}
${table("Devices", [["device", "Device"], ["visitors", "Visitors"]], devices)}
${table("Sites that sent visitors", [["referrer", "Site"], ["visitors", "Visitors"]], referrers)}
${table("Recent errors", [["time", "Time"], ["source", "Source"], ["status", "Status"], ["path", "Path"], ["message", "Message"], ["detail", "Detail"], ["device", "Device"], ["visitor", "Visitor"]], errors)}
${table("Recent activity", [["time", "Time"], ["type", "Action"], ["device", "Device"], ["city", "City"], ["meet", "Meet"], ["details", "Details"], ["ms", "Server ms"], ["visitor", "Visitor"]], recent)}
</main></body></html>`;
  return new Response(html, { headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store" } });
}
