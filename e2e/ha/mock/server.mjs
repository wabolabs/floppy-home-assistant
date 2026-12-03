import { createServer } from "node:http";

const PORT = Number(process.env.PORT || 8787);
const API_KEY = process.env.FLOPPY_API_KEY || "e2e-api-key";
const PUBLIC_URL = process.env.PUBLIC_URL || "http://mock:8787";
const poster = (slug) => `${PUBLIC_URL}/poster/${slug}.svg`;

const now = new Date();
const at = (days, hour, minute = 0) => {
  const value = new Date(now);
  value.setUTCDate(value.getUTCDate() + days);
  value.setUTCHours(hour, minute, 0, 0);
  return value.toISOString();
};

const shows = {
  0: [
    {
      item: {
        media_id: "81723",
        media_type: "tv",
        source: "tmdb",
        title: "The Gilded Age",
        localized_title: "The Gilded Age",
        image: poster("gilded-age"),
        synopsis: "Old money and new ambitions collide in 1880s New York.",
        runtime_minutes: 60,
        url: "/details/tmdb/tv/81723",
      },
      next_episode: {
        season_number: 4,
        episode_number: 6,
        air_date: at(2, 21),
        image: poster("gilded-age"),
        url: "/details/tmdb/tv/81723",
      },
    },
  ],
  1: [
    {
      item: {
        media_id: "5842658",
        media_type: "tv",
        source: "tmdb",
        title: "Chicago Med",
        localized_title: "Chicago Med",
        image: poster("chicago-med"),
        synopsis: "The team treats a complicated case.",
        runtime_minutes: 60,
        url: "/details/tmdb/tv/5842658",
      },
      next_episode: {
        season_number: 12,
        episode_number: 8,
        air_date: at(1, 20),
        image: poster("chicago-med"),
        url: "/details/tmdb/tv/5842658",
      },
    },
  ],
  2: [],
  3: [],
  4: [],
};

const calendar = {
  results: [
    {
      item: {
        media_id: "5842658",
        media_type: "episode",
        source: "tmdb",
        title: "Chicago Med",
        season_number: 12,
        episode_number: 8,
        release_datetime: at(1, 20),
        runtime_minutes: 60,
        image: poster("chicago-med"),
        synopsis: "The team treats a complicated case.",
        url: "/details/tmdb/tv/5842658",
      },
    },
    {
      item: {
        media_id: "81723",
        media_type: "episode",
        source: "tmdb",
        title: "The Gilded Age",
        season_number: 4,
        episode_number: 6,
        release_datetime: at(2, 21),
        runtime_minutes: 60,
        image: poster("gilded-age"),
        synopsis: "Old money and new ambitions collide.",
        url: "/details/tmdb/tv/81723",
      },
    },
    {
      item: {
        media_id: "2912",
        media_type: "episode",
        source: "tmdb",
        title: "Jeopardy!",
        season_number: 43,
        episode_number: 57,
        release_datetime: at(0, 23),
        runtime_minutes: 30,
        image: poster("jeopardy"),
        synopsis: "The Emmy-winning quiz show.",
        url: "/details/tmdb/tv/2912",
      },
    },
  ],
};

const history = {
  results: [
    {
      item: {
        media_id: "2912",
        media_type: "episode",
        title: "Show #9659",
        season_number: 43,
        episode_number: 56,
        watched_at: at(-1, 20),
      },
      show: { title: "Jeopardy!" },
      display_title: "Show #9659",
      episode_code: "S43E56",
      played_at_local: at(-1, 20),
    },
    {
      item: {
        media_id: "603",
        media_type: "movie",
        title: "The Matrix",
        watched_at: at(-2, 21),
      },
      show: { title: "The Matrix" },
      display_title: "The Matrix",
      played_at_local: at(-2, 21),
    },
  ],
};

const nowPlaying = {
  active: true,
  item: {
    media_id: "5842658",
    media_type: "episode",
    title: "Chicago Med",
    series_title: "Chicago Med",
    season_number: 12,
    episode_number: 8,
    position_seconds: 300,
    duration_seconds: 1800,
    image: poster("chicago-med"),
    url: "/details/tmdb/tv/5842658",
  },
};

const progress = {
  results: [
    {
      media_id: "5842658",
      media_type: "episode",
      title: "Chicago Med",
      season_number: 12,
      episode_number: 8,
      position_seconds: 300,
      duration_seconds: 1800,
    },
  ],
};

/** @type {Array<Record<string, unknown>>} */
const requests = [];

const send = (res, status, payload) => {
  const body = payload === null ? "" : JSON.stringify(payload);
  res.writeHead(status, {
    "content-type": "application/json",
    "content-length": Buffer.byteLength(body),
  });
  res.end(body);
};

const readBody = async (req) => {
  const chunks = [];
  for await (const chunk of req) chunks.push(chunk);
  const raw = Buffer.concat(chunks).toString("utf8");
  if (!raw) return null;
  try {
    return JSON.parse(raw);
  } catch {
    return raw;
  }
};

const server = createServer(async (req, res) => {
  const url = new URL(req.url, `http://${req.headers.host}`);
  const path = url.pathname;

  if (path === "/health") {
    send(res, 200, { ok: true });
    return;
  }
  if (path === "/__requests") {
    send(res, 200, requests);
    return;
  }
  if (path === "/__reset") {
    requests.length = 0;
    send(res, 200, { ok: true });
    return;
  }

  if (req.method === "GET" && path.startsWith("/poster/") && path.endsWith(".svg")) {
    const title = path.slice("/poster/".length, -4).replaceAll("-", " ").toUpperCase();
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="300" height="450"><rect width="300" height="450" fill="#1e3a5f"/><text x="150" y="235" text-anchor="middle" fill="white" font-family="Arial" font-size="28" font-weight="700">${title}</text></svg>`;
    res.writeHead(200, { "content-type": "image/svg+xml", "content-length": Buffer.byteLength(svg) });
    res.end(svg);
    return;
  }

  const authenticated = req.headers["x-api-key"] === API_KEY;
  requests.push({
    method: req.method,
    path,
    query: Object.fromEntries(url.searchParams),
    authenticated,
    body: await readBody(req),
  });

  if (!authenticated) {
    send(res, 401, { detail: "Invalid API key" });
    return;
  }

  if (req.method === "GET" && path === "/api/v1/calendar/") {
    send(res, 200, calendar);
    return;
  }
  if (req.method === "GET" && path === "/api/v1/media/tv/") {
    const status = url.searchParams.get("status");
    if (status !== null) {
      send(res, 200, {
        results: shows[status] || [],
        pagination: { next: null },
      });
      return;
    }
    if (url.searchParams.get("progress") === "not_caught_up") {
      send(res, 200, { results: [], pagination: { next: null } });
      return;
    }
    const library = [
      ...(shows[0] || []).map((row) => ({ ...row, status: 0, progress: 0 })),
      ...(shows[1] || []).map((row) => ({ ...row, status: 1, progress: 0 })),
    ];
    send(res, 200, { results: library, pagination: { next: null } });
    return;
  }
  if (req.method === "GET" && path === "/api/v1/media/movie/") {
    send(res, 200, {
      results: [
        {
          item: {
            media_id: "603",
            media_type: "movie",
            source: "tmdb",
            title: "The Matrix",
            image: poster("the-matrix"),
            url: "/details/tmdb/movie/603",
          },
          status: 1,
          progress: 35,
        },
      ],
      pagination: { next: null },
    });
    return;
  }
  if (req.method === "GET" && path.startsWith("/api/v1/media/")) {
    send(res, 200, { results: [], pagination: { next: null } });
    return;
  }
  if (req.method === "GET" && path === "/api/v1/history/") {
    send(res, 200, history);
    return;
  }
  if (req.method === "GET" && path === "/api/v1/playback/now-playing/") {
    send(res, 200, nowPlaying);
    return;
  }
  if (req.method === "GET" && path === "/api/v1/playback/progress/") {
    send(res, 200, progress);
    return;
  }
  if (
    ["POST", "DELETE"].includes(req.method) &&
    /^\/api\/v1\/media\/tv\/[^/]+\/[^/]+\/\d+\/episodes\/\d+\/watch\/$/.test(path)
  ) {
    send(res, 204, null);
    return;
  }
  if (req.method === "PUT" && path === "/api/v1/playback/progress/") {
    send(res, 204, null);
    return;
  }
  if (req.method === "POST" && path === "/api/v1/scrobble") {
    send(res, 204, null);
    return;
  }

  send(res, 404, { detail: "Not found" });
});

server.listen(PORT, "0.0.0.0", () => {
  console.log(`Floppy mock listening on ${PORT}`);
});
