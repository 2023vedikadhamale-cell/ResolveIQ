const base = (
  import.meta.env?.VITE_API_BASE_URL || "http://127.0.0.1:8000"
).replace(/\/$/, "");
export async function api(path, options = {}) {
  const url = base + (path === "/health" ? "" : "/api/v1") + path;
  let response;
  try {
    response = await fetch(url, options);
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw Error("Cannot reach ResolveIQ. Check the backend connection.");
  }
  if (response.status === 204) return null;
  const data = await response.json().catch(() => null);
  if (!response.ok && !(path === "/health" && data?.status === "degraded")) {
    const detail = data?.detail;
    throw Error(
      Array.isArray(detail)
        ? detail.map((e) => e.loc.slice(1).join(".") + " " + e.msg).join(", ")
        : detail || "Request failed (" + response.status + ")",
    );
  }
  if (!data) throw Error("Empty API response");
  return data;
}
export const send = (path, body, method = "POST") =>
  api(path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
export const transitions = {
  Open: ["Assigned"],
  Assigned: ["In Progress"],
  "In Progress": ["Resolved"],
  Resolved: ["In Progress", "Closed"],
  Closed: [],
};
export const needsNote = (from, to) =>
  from !== to &&
  (to === "Resolved" || (from === "Resolved" && to === "In Progress"));
export const fmt = (n, d = 2) =>
  n == null ? "—" : n.toLocaleString("en-US", { maximumFractionDigits: d });
export const pct = (n) => (n == null ? "—" : fmt(n * 100) + "%");
export const human = (s) =>
  s.replaceAll("_", " ").replace(/^./, (c) => c.toUpperCase());
