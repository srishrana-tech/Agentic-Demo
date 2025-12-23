// src/lib/backend.ts
const isHttps = window.location.protocol === "https:";
const WS_SCHEME = isHttps ? "wss" : "ws";
const HTTP_SCHEME = isHttps ? "https" : "http";

/**
 * Option B (no proxy):
 * You can specify either HOST/PORT *or* full BASE URLs.
 * If full bases are provided, they win over HOST/PORT.
 */
const HOST = import.meta.env.VITE_BACKEND_HOST ?? "localhost";
const PORT = import.meta.env.VITE_BACKEND_PORT ?? "9200";

export const HTTP_BASE =
  import.meta.env.VITE_API_BASE ?? `${HTTP_SCHEME}://${HOST}:${PORT}`;

export const WS_BASE =
  import.meta.env.VITE_WS_BASE ?? `${WS_SCHEME}://${HOST}:${PORT}`;