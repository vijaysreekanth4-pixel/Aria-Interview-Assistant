// Small fetch wrapper. The session is an httpOnly cookie set by the backend.
export async function api(url, { body, method, form } = {}) {
  const opts = { method: method || (body || form ? "POST" : "GET"), credentials: "include", headers: {} };
  if (form) opts.body = form;
  else if (body) { opts.headers["Content-Type"] = "application/json"; opts.body = JSON.stringify(body); }
  const r = await fetch(url, opts);
  const data = await r.json().catch(() => ({}));
  if (!r.ok) {
    let msg = typeof data.detail === "string" ? data.detail : "";
    if (!msg && Array.isArray(data.detail)) {            // a required field was left empty
      const names = data.detail.map(d => String(d.loc?.[d.loc.length - 1] || "").replace(/_/g, " ")).filter(Boolean);
      msg = names.length ? `Please fill in: ${[...new Set(names)].join(", ")}.` : "Please fill in all the required fields.";
    }
    if (!msg) msg = r.status >= 500 ? "The server had a problem. Please try again in a minute." : "Something went wrong. Please try again.";
    const err = new Error(msg); err.status = r.status; throw err;
  }
  return data;
}
