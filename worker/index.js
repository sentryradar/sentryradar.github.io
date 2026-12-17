const ALLOWED_ORIGINS = new Set([
  "https://sentryradar.github.io",
  "http://localhost:4173",
  "http://127.0.0.1:4173"
]);

function corsHeaders(origin) {
  const allowOrigin = ALLOWED_ORIGINS.has(origin) ? origin : "https://sentryradar.github.io";
  return {
    "Access-Control-Allow-Origin": allowOrigin,
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
    "Content-Type": "application/json; charset=utf-8",
    "Cache-Control": "no-store"
  };
}

function getKstDay() {
  const now = new Date(Date.now() + 9 * 60 * 60 * 1000);
  return now.toISOString().slice(0, 10);
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const origin = request.headers.get("Origin") || "";
    const headers = corsHeaders(origin);

    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers });
    }

    if (url.pathname !== "/visit") {
      return new Response(JSON.stringify({ error: "Not Found" }), { status: 404, headers });
    }

    const day = getKstDay();

    if (request.method === "POST") {
      await env.DB.batch([
        env.DB.prepare(
          "INSERT INTO visitor_counts (day, count) VALUES (?1, 1) ON CONFLICT(day) DO UPDATE SET count = count + 1"
        ).bind(day),
        env.DB.prepare(
          "INSERT INTO total_counter (id, count) VALUES (1, 1) ON CONFLICT(id) DO UPDATE SET count = count + 1"
        )
      ]);
    } else if (request.method !== "GET") {
      return new Response(JSON.stringify({ error: "Method Not Allowed" }), { status: 405, headers });
    }

    const [todayRow, totalRow] = await env.DB.batch([
      env.DB.prepare("SELECT count FROM visitor_counts WHERE day = ?1").bind(day),
      env.DB.prepare("SELECT count FROM total_counter WHERE id = 1")
    ]);

    const today = todayRow.results?.[0]?.count ?? 0;
    const total = totalRow.results?.[0]?.count ?? 0;

    return new Response(JSON.stringify({ day, today, total }), { status: 200, headers });
  }
};