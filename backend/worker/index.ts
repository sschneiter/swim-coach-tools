// Worker in front of the Python container.
// - Optional shared password (HTTP Basic auth, any username). Off unless set with:
//     npx wrangler secret put APP_PASSWORD   (remove: npx wrangler secret delete APP_PASSWORD)
// - Sends every request to ONE container instance ("main"), because uploaded
//   PDFs live on that container's disk between the upload and highlight steps.
import { DurableObject } from "cloudflare:workers";
import { adminPage } from "./admin";
import { logError, logEvent, metaOf, summarize, withVisitorCookie } from "./telemetry";

interface Env {
  SWIM_APP: DurableObjectNamespace<SwimApp>;
  APP_PASSWORD?: string;
  // Service account JSON for Google Cloud Vision (reads photos and scans):
  //   npx wrangler secret put GOOGLE_VISION_SA_JSON < secrets/vision-sa.json
  GOOGLE_VISION_SA_JSON?: string;
  // Usage stats and error log (worker/schema.sql).
  DB?: D1Database;
  // Password for /admin (any username):  npx wrangler secret put ADMIN_PASSWORD
  ADMIN_PASSWORD?: string;
  // Git version of this deploy, set by deploy.sh (wrangler deploy --var APP_VERSION:<sha>).
  APP_VERSION?: string;
}

const PORT = 8080;
const INACTIVITY_TIMEOUT_MS = 15 * 60 * 1000; // sleep after 15 idle minutes

export class SwimApp extends DurableObject<Env> {
  private starting: Promise<void> | undefined;
  private monitoring: Promise<void> | undefined;

  constructor(ctx: DurableObjectState, env: Env) {
    super(ctx, env);
    const container = ctx.container;
    if (container?.running) {
      void ctx.blockConcurrencyWhile(() => container.setInactivityTimeout(INACTIVITY_TIMEOUT_MS));
      this.observeExit();
    }
  }

  async fetch(request: Request): Promise<Response> {
    this.starting ??= this.startAndWaitForPort().finally(() => {
      this.starting = undefined;
    });
    await this.starting;
    const url = new URL(request.url);
    url.protocol = "http:";
    url.host = "container";
    const forwarded = new Request(url, request);
    forwarded.headers.delete("host");
    return this.ctx.container!.getTcpPort(PORT).fetch(forwarded);
  }

  private versionChecked = false;

  private async startAndWaitForPort(): Promise<void> {
    const container = this.ctx.container!;
    if (container.running && !this.versionChecked && this.env.APP_VERSION) {
      // This object restarts on every deploy, but a container still running the previous
      // image keeps serving the old site until it sleeps. The container reports the git
      // version it was built from on /health; if that isn't the version just deployed,
      // restart it so the new version goes live on this request. Checked once per object start.
      this.versionChecked = true;
      try {
        const running = await this.runningVersion();
        console.log(`Container version check: running=${running || "?"} deployed=${this.env.APP_VERSION}`);
        if (running !== this.env.APP_VERSION) {
          await container.destroy("new version deployed");
          for (let i = 0; i < 50 && container.running; i++) await scheduler.wait(200);
        }
      } catch (e) {
        console.error("Container version check failed:", e);
      }
    }
    if (!container.running) {
      // Internet is on only so the container can reach Google Cloud Vision.
      const env: Record<string, string> = {};
      if (this.env.GOOGLE_VISION_SA_JSON) env.GOOGLE_VISION_SA_JSON = this.env.GOOGLE_VISION_SA_JSON;
      container.start({ image: container.images.base, instance: "basic", enableInternet: true, env });
    }
    this.observeExit();
    await container.setInactivityTimeout(INACTIVITY_TIMEOUT_MS);
    if (await this.waitForHealth(150)) return;
    // Running but not answering for 30 seconds: restart it once.
    console.error("Container not answering; restarting it");
    try {
      await container.destroy("not answering health checks");
      for (let i = 0; i < 50 && container.running; i++) await scheduler.wait(200);
    } catch (e) {
      console.error("Container destroy failed:", e);
    }
    if (!container.running) {
      const env: Record<string, string> = {};
      if (this.env.GOOGLE_VISION_SA_JSON) env.GOOGLE_VISION_SA_JSON = this.env.GOOGLE_VISION_SA_JSON;
      container.start({ image: container.images.base, instance: "basic", enableInternet: true, env });
      this.observeExit();
      await container.setInactivityTimeout(INACTIVITY_TIMEOUT_MS);
    }
    if (await this.waitForHealth(300)) return;
    throw new Error("Container did not become ready on port 8080");
  }

  /** The git version the running container reports on /health ("" if it doesn't say). */
  private async runningVersion(): Promise<string> {
    const port = this.ctx.container!.getTcpPort(PORT);
    for (let attempt = 0; attempt < 25; attempt++) {
      try {
        const r = await port.fetch("http://container/health", { signal: AbortSignal.timeout(2000) });
        if (r.ok) {
          const body = (await r.json()) as { version?: string };
          return String(body.version ?? "");
        }
        await r.body?.cancel();
      } catch {
        // not answering yet
      }
      await scheduler.wait(200);
    }
    return "";
  }

  private async waitForHealth(attempts: number): Promise<boolean> {
    const port = this.ctx.container!.getTcpPort(PORT);
    for (let attempt = 0; attempt < attempts; attempt++) {
      try {
        const r = await port.fetch("http://container/health", { signal: AbortSignal.timeout(2000) });
        await r.body?.cancel();
        if (r.ok) return true;
      } catch {
        // not listening yet
      }
      await scheduler.wait(200);
    }
    return false;
  }

  private observeExit(): void {
    if (this.monitoring) return;
    this.monitoring = this.ctx
      .container!.monitor()
      .then(() => console.log("Container exited"))
      .catch((e: unknown) => console.error("Container failed:", e))
      .finally(() => {
        this.monitoring = undefined;
      });
    this.ctx.waitUntil(this.monitoring);
  }
}

function authorized(request: Request, password: string): boolean {
  const header = request.headers.get("Authorization") || "";
  if (!header.startsWith("Basic ")) return false;
  try {
    const decoded = atob(header.slice(6));
    const given = decoded.slice(decoded.indexOf(":") + 1);
    if (given.length !== password.length) return false;
    let diff = 0;
    for (let i = 0; i < given.length; i++) diff |= given.charCodeAt(i) ^ password.charCodeAt(i);
    return diff === 0;
  } catch {
    return false;
  }
}

function basicAuthChallenge(realm: string): Response {
  return new Response("Password required.", {
    status: 401,
    headers: { "WWW-Authenticate": `Basic realm="${realm}", charset="UTF-8"` },
  });
}

export default {
  async fetch(request: Request, env: Env, ctx: ExecutionContext): Promise<Response> {
    const url = new URL(request.url);
    const meta = metaOf(request);

    // Stats and error log, behind its own password.
    if (url.pathname === "/admin") {
      if (!env.ADMIN_PASSWORD || !env.DB) return new Response("Not found", { status: 404 });
      if (!authorized(request, env.ADMIN_PASSWORD)) return basicAuthChallenge("Heat Sheet Helper admin");
      const days = Math.min(365, Math.max(1, Number(url.searchParams.get("days")) || 30));
      return adminPage(env.DB, days);
    }

    // Password is optional: with no APP_PASSWORD secret the site is open.
    // Turn the gate back on anytime with `npx wrangler secret put APP_PASSWORD`.
    if (env.APP_PASSWORD && !authorized(request, env.APP_PASSWORD)) {
      return basicAuthChallenge("Heat Sheet Helper");
    }

    // Errors the page reports from the browser (JavaScript errors, failed requests).
    if (url.pathname === "/api/error" && request.method === "POST") {
      const text = (await request.text()).slice(0, 4000);
      let body: Record<string, unknown> = {};
      try { body = JSON.parse(text); } catch { body = { message: text }; }
      ctx.waitUntil(logError(env.DB, meta, {
        source: "browser",
        path: String(body.page || "").slice(0, 200),
        status: Number(body.status) || undefined,
        message: String(body.message || "Unknown browser error"),
        detail: body.detail ? String(body.detail) : null,
      }));
      return withVisitorCookie(new Response(null, { status: 204 }), meta);
    }

    const tracked = url.pathname === "/" || url.pathname.startsWith("/v1/");
    const requestCopy = url.pathname === "/v1/highlight" ? request.clone() : null;
    const started = Date.now();
    let response: Response;
    try {
      response = await env.SWIM_APP.getByName("main").fetch(request);
    } catch (e) {
      ctx.waitUntil(logError(env.DB, meta, {
        source: "worker", path: url.pathname, status: 502,
        message: "Container request failed", detail: String((e as Error)?.stack || e),
      }));
      return new Response("The site is waking up or hit an error. Please retry in a few seconds.", { status: 502 });
    }
    const ms = Date.now() - started;
    if (!tracked) return withVisitorCookie(response, meta);

    // Technical detail from the server goes to the error log, never to the browser.
    const serverDetail = response.headers.get("x-hsh-error");
    if (serverDetail) {
      response = new Response(response.body, response);
      response.headers.delete("x-hsh-error");
    }

    if (response.status >= 400) {
      const copy = response.clone();
      ctx.waitUntil((async () => {
        let message = `HTTP ${response.status}`;
        try {
          const text = await copy.text();
          try { message = String((JSON.parse(text) as { detail?: unknown }).detail ?? text); } catch { message = text; }
        } catch { /* body unreadable */ }
        await logError(env.DB, meta, {
          source: "server", path: url.pathname, status: response.status,
          message: message.slice(0, 500), detail: serverDetail,
        });
      })());
    } else if (url.pathname === "/" && request.method === "GET") {
      ctx.waitUntil(logEvent(env.DB, meta, { type: "page_view", path: "/", status: response.status, ms }));
    } else {
      const isJson = (response.headers.get("Content-Type") || "").includes("application/json");
      const copy = isJson ? response.clone() : null;
      ctx.waitUntil((async () => {
        let body: Record<string, unknown> | null = null;
        let reqJson: Record<string, unknown> | null = null;
        try { if (copy) body = await copy.json(); } catch { /* not JSON */ }
        try { if (requestCopy) reqJson = await requestCopy.json(); } catch { /* not JSON */ }
        const s = summarize(url.pathname, body, reqJson);
        if (s) await logEvent(env.DB, meta, { ...s, path: url.pathname.replace(/[a-f0-9]{32}.*/, "…"), status: response.status, ms });
      })());
    }
    return withVisitorCookie(response, meta);
  },
};
