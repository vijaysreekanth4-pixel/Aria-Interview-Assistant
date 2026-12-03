import { useState } from "react";
import { useAuth } from "../App.jsx";
import { api } from "../api.js";

export default function AuthPage() {
  const { setUser } = useAuth();
  const [tab, setTab] = useState("login");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [f, setF] = useState({ login: "", password: "", fullName: "", username: "", email: "" });
  const set = k => e => setF({ ...f, [k]: e.target.value });

  async function submit(e) {
    e.preventDefault(); setErr(""); setBusy(true);
    try {
      const r = tab === "login"
        ? await api("/api/auth/login", { body: { login: f.login, password: f.password } })
        : await api("/api/auth/signup", { body: { fullName: f.fullName, username: f.username, email: f.email, password: f.password } });
      setUser(r.user);
    } catch (e2) { setErr(e2.message); } finally { setBusy(false); }
  }

  return (
    <section className="auth">
      <div className="panel stack">
        <div className="tabs" role="tablist">
          <button role="tab" aria-selected={tab === "login"} onClick={() => { setTab("login"); setErr(""); }}>Log in</button>
          <button role="tab" aria-selected={tab === "signup"} onClick={() => { setTab("signup"); setErr(""); }}>Sign up</button>
        </div>
        <form className="stack" onSubmit={submit} noValidate>
          {tab === "signup" && <>
            <div className="field"><label htmlFor="fullName">Full name</label><input id="fullName" autoComplete="name" value={f.fullName} onChange={set("fullName")} /></div>
            <div className="field"><label htmlFor="username">Username</label><input id="username" autoComplete="username" value={f.username} onChange={set("username")} /></div>
            <div className="field"><label htmlFor="email">Email</label><input id="email" type="email" autoComplete="email" value={f.email} onChange={set("email")} />
              <span className="hint">Use the email you applied with, so your interview shows up.</span></div>
          </>}
          {tab === "login" && <div className="field"><label htmlFor="login">Email or username</label><input id="login" autoComplete="username" value={f.login} onChange={set("login")} /></div>}
          <div className="field"><label htmlFor="password">Password</label>
            <input id="password" type="password" autoComplete={tab === "login" ? "current-password" : "new-password"} value={f.password} onChange={set("password")} />
            {tab === "signup" && <span className="hint">At least 8 characters.</span>}</div>
          <div className="err">{err}</div>
          <button className="btn primary" type="submit" disabled={busy}>{tab === "login" ? "Log in" : "Create account"}</button>
        </form>
      </div>
    </section>
  );
}
