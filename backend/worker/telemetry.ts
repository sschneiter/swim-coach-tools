// Usage stats and error log, written to D1 (see schema.sql).
// Privacy: visitors get a random id in a first-party cookie; swimmer names are never stored.

export const VISITOR_COOKIE = "hsh_vid";

export interface Meta {
  visitor: string;
  newVisitor: boolean;
  country: string | null;
  region: string | null;
  city: string | null;
  device: string;
  referrer: string | null;
}

export function deviceOf(ua: string): string {
  if (/bot|crawl|spider|preview|monitor/i.test(ua)) return "Bot";
  if (/curl|python-requests|wget|httpie/i.test(ua)) return "Script";
  if (/iPhone/i.test(ua)) return "iPhone";
  if (/iPad/i.test(ua)) return "iPad";
  if (/Android/i.test(ua)) return /Mobile/i.test(ua) ? "Android phone" : "Android tablet";
  if (/CrOS/i.test(ua)) return "Chromebook";
  if (/Macintosh/i.test(ua)) return "Mac";
  if (/Windows/i.test(ua)) return "Windows";
  return "Other";
}

function cookie(request: Request, name: string): string | null {
  const m = (request.headers.get("Cookie") || "").match(new RegExp(`(?:^|;\\s*)${name}=([A-Za-z0-9-]+)`));
  return m ? m[1] : null;
}

export function metaOf(request: Request): Meta {
  const existing = cookie(request, VISITOR_COOKIE);
  const cf = (request as unknown as { cf?: Record<string, string> }).cf || {};
  let referrer: string | null = null;
  try {
    const ref = request.headers.get("Referer");
    if (ref) {
      const host = new URL(ref).host;
      if (!host.endsWith("heatsheethelper.com") && !host.endsWith("workers.dev")) referrer = host;
    }
  } catch {
    // ignore malformed referrers
  }
  return {
    visitor: existing || crypto.randomUUID(),
    newVisitor: !existing,
    country: cf.country || null,
    region: cf.region || null,
    city: cf.city || null,
    device: deviceOf(request.headers.get("User-Agent") || ""),
    referrer,
  };
}

export function withVisitorCookie(response: Response, meta: Meta): Response {
  if (!meta.newVisitor) return response;
  const r = new Response(response.body, response);
  r.headers.append(
    "Set-Cookie",
    `${VISITOR_COOKIE}=${meta.visitor}; Path=/; Max-Age=31536000; Secure; HttpOnly; SameSite=Lax`,
  );
  return r;
}

export async function logEvent(
  db: D1Database | undefined,
  meta: Meta,
  e: { type: string; path?: string; status?: number; ms?: number; meet?: string | null; data?: unknown },
): Promise<void> {
  if (!db || meta.device === "Bot") return;
  try {
    await db
      .prepare(
        `INSERT INTO events (visitor, type, path, status, ms, country, region, city, device, referrer, meet, data)
         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
      )
      .bind(
        meta.visitor, e.type, e.path ?? null, e.status ?? null, e.ms ?? null,
        meta.country, meta.region, meta.city, meta.device, meta.referrer,
        e.meet ? String(e.meet).slice(0, 160) : null,
        e.data === undefined ? null : JSON.stringify(e.data).slice(0, 2000),
      )
      .run();
  } catch (err) {
    console.error("logEvent failed:", err);
  }
}

export async function logError(
  db: D1Database | undefined,
  meta: Meta,
  e: { source: string; path?: string; status?: number; message: string; detail?: string | null },
): Promise<void> {
  console.error(`[${e.source}] ${e.status ?? ""} ${e.path ?? ""} ${e.message}`);
  if (!db) return;
  try {
    await db
      .prepare(
        `INSERT INTO errors (visitor, source, path, status, message, detail, country, device)
         VALUES (?, ?, ?, ?, ?, ?, ?, ?)`,
      )
      .bind(
        meta.visitor, e.source, e.path ?? null, e.status ?? null,
        e.message.slice(0, 500), e.detail ? e.detail.slice(0, 2000) : null,
        meta.country, meta.device,
      )
      .run();
  } catch (err) {
    console.error("logError failed:", err);
  }
}

type Json = Record<string, unknown>;

// What to record for each API call. Counts only: no swimmer names.
export function summarize(path: string, body: Json | null, requestJson: Json | null): {
  type: string; meet?: string | null; data?: unknown;
} | null {
  if (path === "/v1/upload") {
    return {
      type: "pdf_upload",
      meet: (body?.meet_title as string) || null,
      data: body && {
        pages: body.pages, swimmers: (body.swimmers as unknown[])?.length,
        teams: (body.teams as unknown[])?.length, scanned: body.all_scanned, seconds: body.seconds,
      },
    };
  }
  if (path === "/v1/convert/start") return { type: "convert_start", data: body && { files: body.files } };
  if (path === "/v1/convert" || (path.startsWith("/v1/convert/job/") && body?.stage === "done")) {
    const result = (path === "/v1/convert" ? body : (body?.result as Json)) || {};
    const c = (result.converted as Json) || {};
    return {
      type: "convert_done",
      meet: (result.meet_title as string) || null,
      data: {
        pages_in: c.pages_in, events: c.events, entries: c.entries,
        checks: (c.checks as unknown[])?.length, swimmers: (result.swimmers as unknown[])?.length,
        teams: (result.teams as unknown[])?.length,
      },
    };
  }
  if (path === "/v1/highlight") {
    const sels = ((requestJson?.selections as Json[]) || []);
    const summary = ((body?.summary as Json[]) || []);
    return {
      type: "highlight",
      data: {
        swimmers: sels.filter((s) => s.kind === "swimmer").length,
        teams: sels.filter((s) => s.kind === "team").length,
        not_found: summary.filter((s) => s.rows === 0).length,
        rows: summary.reduce((n, s) => n + (Number(s.rows) || 0), 0),
      },
    };
  }
  if (path.startsWith("/v1/result/")) return { type: "download", data: { kind: "highlighted" } };
  if (path.startsWith("/v1/clean/")) return { type: "download", data: { kind: "clean" } };
  if (/^\/v1\/convert\/[a-f0-9]+\/header$/.test(path)) return { type: "header_edit" };
  return null;
}
