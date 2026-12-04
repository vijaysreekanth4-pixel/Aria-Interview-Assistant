// Step 1: drop your resume.  Step 2: choose a role (suggested from the resume).  Then the interview starts.
import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api.js";
import Stepper from "../components/Stepper.jsx";
import { unlockAudio } from "../components/aria.js";

export default function StartPage() {
  const nav = useNavigate();
  const [step, setStep] = useState(1);
  const [resume, setResume] = useState(null);      // { name, text, words, roles }
  const [role, setRole] = useState(null);
  const [busy, setBusy] = useState("");
  const [err, setErr] = useState("");
  const [drag, setDrag] = useState(false);
  const fileRef = useRef(null);

  async function readFile(file) {
    if (!file) return;
    if (!/\.(pdf|docx|txt)$/i.test(file.name)) return setErr("Please use a PDF, DOCX or TXT file.");
    if (file.size > 8 * 1024 * 1024) return setErr("That file is too big (max 8 MB).");
    setErr(""); setBusy("Reading your resume…");
    const fd = new FormData(); fd.append("resume_file", file);
    try { const r = await api("/api/my/resume", { form: fd }); setResume(r); setRole(null); setStep(2); }
    catch (e) { setErr(e.message); } finally { setBusy(""); }
  }
  async function start() {
    if (!role) return setErr("Choose a role to continue.");
    unlockAudio();   // this click lets Aria's voice play in the interview
    setErr(""); setBusy("Preparing your interview…");
    try {
      const r = await api("/api/my/interviews", { body: { resume_text: resume.text, title: role.title, domain: role.domain, skills: role.skills } });
      nav(`/interview/${r.id}`);
    } catch (e) { setErr(e.message); setBusy(""); }
  }

  return (
    <section className="studio">
      <Stepper step={step} />
      {step === 1 && (
        <div className="panel stack">
          <div
            className={`drop ${drag ? "over" : ""}`} role="button" tabIndex={0}
            onClick={() => fileRef.current?.click()} onKeyDown={e => (e.key === "Enter" || e.key === " ") && fileRef.current?.click()}
            onDragOver={e => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)}
            onDrop={e => { e.preventDefault(); setDrag(false); readFile(e.dataTransfer.files[0]); }}>
            <div className="ic"><svg viewBox="0 0 24 24"><path d="M12 16V4M7 9l5-5 5 5" /><path d="M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3" /></svg></div>
            <h2>{busy || "Drop your resume here"}</h2>
            <p className="hint">or click to choose a file · PDF, DOCX or TXT</p>
            <input ref={fileRef} type="file" accept=".pdf,.docx,.txt" hidden onChange={e => readFile(e.target.files[0])} />
          </div>
          <div className="err" role="alert">{err}</div>
        </div>
      )}
      {step === 2 && resume && (
        <div className="panel stack">
          <div className="row" style={{ justifyContent: "space-between" }}>
            <h2>Choose the role</h2>
            <button className="btn" onClick={() => { setStep(1); setErr(""); }}>← Change resume</button>
          </div>
          <p className="hint" style={{ margin: 0 }}>Resume: {resume.name} · {resume.words} words. Roles that match your resume are on top.</p>
          <div className="roles">
            {resume.roles.map(r => (
              <button key={r.title} type="button" className="role" aria-pressed={role?.title === r.title} onClick={() => { setRole(r); setErr(""); }}>
                {r.recommended && <span className="match">{r.match}%</span>}
                {r.recommended && <span className="why">Recommended{r.why ? ` · ${r.why}` : ""}</span>}
                <b>{r.title}</b><small>{r.skills}</small>
              </button>
            ))}
          </div>
          <div className="err" role="alert">{err}</div>
          <button className="btn primary big" onClick={start} disabled={!!busy || !role}>{busy || (role ? `Start interview · ${role.title}` : "Choose a role to continue")}</button>
        </div>
      )}
    </section>
  );
}
