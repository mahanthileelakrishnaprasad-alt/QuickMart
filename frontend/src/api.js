export async function api(path, { method = "GET", body } = {}) {
  const t = localStorage.getItem("token");
  const r = await fetch("/api" + path, { method, headers: { "Content-Type": "application/json", ...(t ? { Authorization: "Token " + t } : {}) }, body: body ? JSON.stringify(body) : undefined });
  if (r.status === 204) return null;
  const data = await r.json().catch(() => null);
  if (!r.ok) throw data || { detail: r.statusText };
  if (data === null) throw { detail: "Backend did not return data. It may be waking up, so reload in 30 seconds." };
  return data;
}
export const err = (e) => typeof e === "string" ? e : Object.entries(e || {}).map(([k, v]) => `${k === "detail" || k === "non_field_errors" ? "" : k + ": "}${[].concat(v).map(x => typeof x === "object" ? JSON.stringify(x) : x).join(" ")}`).join(" | ") || "Something went wrong";
export const rupee = (n) => "₹" + Number(n).toLocaleString("en-IN", { maximumFractionDigits: 2 });
export const timeAgo = (iso) => { const s = (Date.now() - new Date(iso)) / 1000; return s < 60 ? "just now" : s < 3600 ? Math.floor(s / 60) + " min ago" : s < 86400 ? Math.floor(s / 3600) + " h ago" : Math.floor(s / 86400) + " d ago"; };
