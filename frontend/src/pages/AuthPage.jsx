// Sign in / Sign up / Forgot password — glass card on an animated flowing-blue-lines background.
import { useState } from "react";
import { useAuth } from "../App.jsx";
import { api } from "../api.js";

const I = {
  mail: <svg viewBox="0 0 24 24" className="ic"><rect x="3" y="5" width="18" height="14" rx="2.5" /><path d="M3.5 7l8.5 6 8.5-6" /></svg>,
  lock: <svg viewBox="0 0 24 24" className="ic fill"><rect x="5" y="10.5" width="14" height="10" rx="2.2" /><path d="M8 10.5V7.8a4 4 0 0 1 8 0v2.7" className="sk" /></svg>,
  user: <svg viewBox="0 0 24 24" className="ic"><circle cx="12" cy="8" r="4" /><path d="M4.5 20.5c.8-3.8 3.8-6 7.5-6s6.7 2.2 7.5 6" /></svg>,
  phone: <svg viewBox="0 0 24 24" className="ic"><path d="M6.6 3.5h2.6l1.5 4-2 1.3a11 11 0 0 0 6.5 6.5l1.3-2 4 1.5v2.6a2 2 0 0 1-2.2 2A16.5 16.5 0 0 1 4.6 5.7a2 2 0 0 1 2-2.2z" /></svg>,
  check: <svg viewBox="0 0 24 24" className="ic"><path d="M12 3l7 3v5c0 4.5-3 8.3-7 10-4-1.7-7-5.5-7-10V6z" /><path d="M8.5 12l2.5 2.5 4.5-5" /></svg>,
};
const EyeIcon = ({ open }) => open
  ? <svg viewBox="0 0 24 24"><path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z" /><circle cx="12" cy="12" r="3" /></svg>
  : <svg viewBox="0 0 24 24"><path d="M3 3l18 18M10.6 5.1A9.9 9.9 0 0 1 12 5c6.4 0 10 7 10 7a17 17 0 0 1-3.2 4.2M6.1 6.1A16.6 16.6 0 0 0 2 12s3.6 7 10 7a9.6 9.6 0 0 0 4.5-1.1M9.9 9.9a3 3 0 0 0 4.2 4.2" /></svg>;

function Field({ icon, id, label, type = "text", value, onChange, auto, onKey, inputMode }) {
  const [show, setShow] = useState(false);
  const isPass = type === "password";
  return (
    <div className="fld">
      {icon}
      <input id={id} type={isPass && show ? "text" : type} placeholder={label} aria-label={label} autoComplete={auto}
        inputMode={inputMode} value={value} onChange={onChange} onKeyUp={onKey} />
      {isPass && <button type="button" className="eye" onClick={() => setShow(s => !s)} aria-label={show ? "Hide password" : "Show password"} title={show ? "Hide password" : "Show password"}><EyeIcon open={show} /></button>}
    </div>
  );
}

function strength(p) {
  let s = 0;
  if (p.length >= 8) s++;
  if (/[0-9]/.test(p)) s++;
  if (/[^A-Za-z0-9]/.test(p)) s++;
  if (p.length >= 12 && /[A-Z]/.test(p) && /[a-z]/.test(p)) s++;
  return p ? Math.max(1, s) : 0;
}
const SLABEL = ["8+ characters, with a number and a symbol", "Weak", "Fair", "Good", "Strong"];

export default function AuthPage() {
  const { setUser } = useAuth();
  const [mode, setMode] = useState("login");          // login | signup | forgot
  const [err, setErr] = useState("");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [caps, setCaps] = useState(false);
  const [shake, setShake] = useState(false);
  const [f, setF] = useState({ login: "", password: "", remember: true, first: "", last: "", email: "", phone: "", pass: "", pass2: "" });
  const set = k => e => setF({ ...f, [k]: e.target.type === "checkbox" ? e.target.checked : e.target.value });
  const capsKey = e => setCaps(!!e.getModifierState?.("CapsLock"));
  const go = m => { setMode(m); setErr(""); setNote(""); };
  const fail = m => { setErr(m); setShake(true); setTimeout(() => setShake(false), 400); };

  async function login(e) {
    e.preventDefault(); setErr("");
    if (!f.login.trim() || !f.password) return fail("Enter your email (or phone) and password.");
    setBusy(true);
    try { const r = await api("/api/auth/login", { body: { login: f.login, password: f.password, remember: f.remember } }); setUser(r.user); }
    catch (e2) { fail(e2.message); } finally { setBusy(false); }
  }
  async function signup(e) {
    e.preventDefault(); setErr("");
    if (!f.first.trim() || !f.last.trim()) return fail("Enter your first and last name.");
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(f.email.trim())) return fail("Enter a valid email address.");
    if (f.phone && !/^\+?[0-9]{10,15}$/.test(f.phone.replace(/[\s\-()]/g, ""))) return fail("Enter a valid phone number (10-15 digits).");
    if (f.pass.length < 8) return fail("Password must be at least 8 characters.");
    if (f.pass !== f.pass2) return fail("Passwords don't match.");
    setBusy(true);
    try {
      const r = await api("/api/auth/signup", { body: { firstName: f.first, lastName: f.last, email: f.email, phone: f.phone, password: f.pass, confirmPassword: f.pass2 } });
      setUser(r.user);
    } catch (e2) { fail(e2.message); } finally { setBusy(false); }
  }
  const social = name => setNote(`${name} sign-in isn't switched on for this app yet. Please use your email and password.`);

  const s = strength(f.pass);
  const titles = { login: ["Welcome Back!", "Sign in to continue your journey", "Login"],
    signup: ["Join Aria", "Create your account to start your AI interview", "Sign Up"],
    forgot: ["Forgot Password?", "We'll help you get back in", "Reset Password"] }[mode];

  return (
    <section className="scene">
      <div className={`acard ${shake ? "shake" : ""}`}>

        <div className="formside">
          <div className="logo">
            <svg viewBox="0 0 40 40" aria-hidden="true"><defs><linearGradient id="c1" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#4C7DFF" /><stop offset="1" stopColor="#7B3CFF" /></linearGradient></defs>
              <path d="M20 3l15 8.5v17L20 37 5 28.5v-17z" fill="url(#c1)" /><path d="M20 3l15 8.5L20 20 5 11.5z" fill="#8FB0FF" opacity=".9" /><path d="M20 20v17l15-8.5v-17z" fill="#5A2FD6" opacity=".55" /></svg>
            <h2>{titles[2]}</h2>
          </div>
          <p className="lsub">{titles[1]}</p>

          {mode === "login" && (
            <form className="cf" onSubmit={login} noValidate key="login">
              <Field icon={I.mail} id="l-id" label="Email Address or Phone Number" value={f.login} onChange={set("login")} auto="username" />
              <Field icon={I.lock} id="l-pass" label="Password" type="password" value={f.password} onChange={set("password")} auto="current-password" onKey={capsKey} />
              {caps && <div className="caps">Caps Lock is on</div>}
              <div className="opts">
                <label className="check"><input type="checkbox" checked={f.remember} onChange={set("remember")} />Remember me</label>
                <button type="button" className="lk" onClick={() => go("forgot")}>Forgot Password?</button>
              </div>
              <div className="err" role="alert">{err}</div>
              <button className="gbtn" type="submit" disabled={busy}>{busy ? <i className="spin" /> : <svg viewBox="0 0 24 24"><path d="M4 12h15M13 6l6 6-6 6" /></svg>}Sign In</button>
            </form>
          )}

          {mode === "signup" && (
            <form className="cf" onSubmit={signup} noValidate key="signup">
              <Field icon={I.user} id="s-first" label="First Name" value={f.first} onChange={set("first")} auto="given-name" />
              <Field icon={I.user} id="s-last" label="Last Name" value={f.last} onChange={set("last")} auto="family-name" />
              <Field icon={I.mail} id="s-email" label="Email Address" type="email" value={f.email} onChange={set("email")} auto="email" />
              <Field icon={I.phone} id="s-phone" label="Phone Number" type="tel" inputMode="tel" value={f.phone} onChange={set("phone")} auto="tel" />
              <Field icon={I.lock} id="s-pass" label="Password" type="password" value={f.pass} onChange={set("pass")} auto="new-password" onKey={capsKey} />
              <div className="meter" data-s={s}><i /><i /><i /><i /></div>
              <div className="meterlbl">{SLABEL[s]}</div>
              <Field icon={I.check} id="s-pass2" label="Confirm Password" type="password" value={f.pass2} onChange={set("pass2")} auto="new-password" onKey={capsKey} />
              {caps && <div className="caps">Caps Lock is on</div>}
              <p className="fhint">Use the email HR shortlisted you with, so your interview shows up.</p>
              <div className="err" role="alert">{err}</div>
              <button className="gbtn" type="submit" disabled={busy}>{busy ? <i className="spin" /> : <svg viewBox="0 0 24 24"><path d="M12 5v14M5 12h14" /></svg>}Create Account</button>
            </form>
          )}

          {mode === "forgot" && (
            <div className="cf" key="forgot">
              <p className="fhint">For your security, passwords are reset by the HR team.</p>
              <ol className="steps">
                <li>Contact the HR person who invited you to the interview.</li>
                <li>Tell them the email you signed up with.</li>
                <li>They'll give you a temporary password. Sign in with it.</li>
              </ol>
              <button className="gbtn" type="button" onClick={() => go("login")}><svg viewBox="0 0 24 24"><path d="M20 12H5M11 6l-6 6 6 6" /></svg>Back to Sign In</button>
            </div>
          )}

          {mode !== "forgot" && <>
            <div className="or"><span>or continue with</span></div>
            <div className="social">
              {["Google", "GitHub", "LinkedIn"].map(n => <button key={n} type="button" className="sbtn" onClick={() => social(n)}>{n}</button>)}
            </div>
            <div className="socnote" role="status">{note}</div>
          </>}
          {mode === "login" && <p className="alt">Don't have an account? <button type="button" className="lk" onClick={() => go("signup")}>Sign Up</button></p>}
          {mode === "signup" && <p className="alt">Already have an account? <button type="button" className="lk" onClick={() => go("login")}>Sign In</button></p>}
        </div>
      </div>
    </section>
  );
}
