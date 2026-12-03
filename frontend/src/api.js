// Small fetch wrapper. The session is an httpOnly cookie set by the backend.
export async function api(url, { body, method, form } = {}) {
  const opts = { method: method || (body || form ? "POST" : "GET"), credentials: "include", headers: {} };
  if (form) opts.body = form;
  else if (body) { opts.headers["Content-Type"] = "application/json"; opts.body = JSON.stringify(body); }
  const r = await fetch(url, opts);
  const data = await r.json().catch(() => ({}));
  if (!r.ok) {
    const msg = typeof data.detail === "string" ? data.detail : "Something went wrong. Please try again.";
    const err = new Error(msg); err.status = r.status; throw err;
  }
  return data;
}
