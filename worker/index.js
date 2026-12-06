// Play-Zähler für kingali.de. Speichert nur Zähler (Set, Side, Tag), keine IP, keine Cookies.
const ORIGINS = ["https://kingali.de", "https://www.kingali.de"];
const ID = /^\d{2}$/, SIDE = /^[AB]$/;

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    const origin = req.headers.get("Origin") || "";
    const cors = ORIGINS.includes(origin) ? { "Access-Control-Allow-Origin": origin } : {};

    if (url.pathname === "/hit" && req.method === "POST") {
      if (!cors["Access-Control-Allow-Origin"]) return new Response("", { status: 403 });
      let b; try { b = JSON.parse(await req.text()); } catch { return new Response("", { status: 400, headers: cors }); }
      if (!ID.test(b.set) || !SIDE.test(b.side)) return new Response("", { status: 400, headers: cors });
      const day = new Date().toISOString().slice(0, 10);
      for (const k of [`t:${b.set}:${b.side}`, `d:${day}:${b.set}:${b.side}`]) {
        const n = +(await env.PLAYS.get(k)) || 0;
        await env.PLAYS.put(k, String(n + 1));
      }
      return new Response("", { status: 204, headers: cors });
    }

    if (url.pathname === "/stats" && req.method === "GET") {
      if (!env.STATS_KEY || url.searchParams.get("k") !== env.STATS_KEY) return new Response("Not found", { status: 404 });
      const tot = {}, days = {};
      let cursor;
      do {
        const r = await env.PLAYS.list({ cursor });
        for (const { name } of r.keys) {
          const v = +(await env.PLAYS.get(name)) || 0, p = name.split(":");
          if (p[0] === "t") tot[`${p[1]} · SIDE ${p[2]}`] = v;
          else { days[p[1]] ??= {}; days[p[1]][`${p[2]}${p[3]}`] = v; days[p[1]].sum = (days[p[1]].sum || 0) + v; }
        }
        cursor = r.list_complete ? null : r.cursor;
      } while (cursor);
      const all = Object.values(tot).reduce((a, b) => a + b, 0);
      const rows = Object.entries(tot).sort().map(([k, v]) => `<tr><td>NR ${k}</td><td>${v}</td></tr>`).join("");
      const drows = Object.entries(days).sort().reverse().slice(0, 30).map(([d, o]) =>
        `<tr><td>${d}</td><td>${o.sum}</td><td class="m">${Object.entries(o).filter(([k]) => k !== "sum").map(([k, v]) => `${k} ${v}`).join(" · ")}</td></tr>`).join("");
      return new Response(`<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>KINGALI · Plays</title><style>body{margin:0;padding:2rem 1.2rem;background:#06060f;color:#c8d4ff;font:15px/1.5 system-ui,sans-serif}
main{max-width:560px;margin:auto}h1{font-size:2.6rem;margin:0}p{color:#7c86b8;margin:.2rem 0 2rem}table{width:100%;border-collapse:collapse;margin-bottom:2rem}
td{padding:.6rem 0;border-bottom:1px solid #1c1f3a}td:nth-child(2){text-align:right;font-variant-numeric:tabular-nums}.m{color:#7c86b8;font-size:.8rem;text-align:right}
h2{font-size:.7rem;letter-spacing:.25em;color:#7c86b8;font-weight:500}</style><main><h1>${all}</h1><p>Plays insgesamt (ab 30 s Hören, je Side und Seitenaufruf)</p>
<h2>JE SIDE</h2><table>${rows || "<tr><td>Noch keine Plays</td></tr>"}</table><h2>LETZTE 30 TAGE</h2><table>${drows}</table></main>`,
        { headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store" } });
    }
    return new Response("Not found", { status: 404 });
  },
};
