import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";

const LABEL = { invited: "Not started", in_progress: "In progress", completed: "Completed" };
const emptyJob = { domain: "Software Engineering", title: "", skills: "", description: "", level: "Junior", questions: "6" };

export default function HRDashboard() {
  const [jobs, setJobs] = useState([]);
  const [domains, setDomains] = useState([]);
  const [rows, setRows] = useState(null);
  const [job, setJob] = useState(emptyJob);
  const [jobMsg, setJobMsg] = useState({ err: "", ok: "" });
  const [inv, setInv] = useState({ jobId: "", name: "", email: "", resume: "" });
  const [file, setFile] = useState(null);
  const [invMsg, setInvMsg] = useState({ err: "", ok: "" });
  const [busy, setBusy] = useState(false);

  const load = () => Promise.all([api("/api/hr/jobs"), api("/api/hr/interviews")]).then(([j, r]) => {
    setJobs(j); setRows(r); setInv(v => ({ ...v, jobId: v.jobId || (j[0] ? String(j[0].id) : "") }));
  }).catch(() => setRows([]));
  useEffect(() => { load(); const t = setInterval(load, 15000); return () => clearInterval(t); }, []);
  useEffect(() => { api("/api/hr/domains").then(setDomains).catch(() => {}); }, []);
  const pickDomain = e => {
    const d = domains.find(x => x.name === e.target.value);
    setJob(j => ({ ...j, domain: e.target.value, skills: d ? d.skills.join(", ") : j.skills }));
  };
  const rubric = domains.find(x => x.name === job.domain)?.rubric || [];

  async function saveJob(e) {
    e.preventDefault(); setJobMsg({ err: "", ok: "" });
    if (!job.title.trim()) return setJobMsg({ err: "Enter the job role.", ok: "" });
    if (!job.skills.trim()) return setJobMsg({ err: "Enter at least one skill to assess.", ok: "" });
    try { await api("/api/hr/jobs", { body: { ...job, questions: +job.questions } }); setJob(emptyJob); setJobMsg({ err: "", ok: "Role saved." }); load(); }
    catch (e2) { setJobMsg({ err: e2.message, ok: "" }); }
  }
  async function shortlist(e) {
    e.preventDefault(); setInvMsg({ err: "", ok: "" });
    if (!inv.jobId) return setInvMsg({ err: "Add a role first.", ok: "" });
    if (!inv.name.trim()) return setInvMsg({ err: "Enter the candidate's name.", ok: "" });
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(inv.email.trim())) return setInvMsg({ err: "Enter the candidate's email address.", ok: "" });
    if (!file && inv.resume.trim().length < 30) return setInvMsg({ err: "Upload the resume file, or paste the resume text.", ok: "" });
    setBusy(true);
    const fd = new FormData();
    fd.append("job_id", inv.jobId); fd.append("candidate_name", inv.name); fd.append("email", inv.email);
    if (file) fd.append("resume_file", file); else fd.append("resume_text", inv.resume);
    try {
      await api("/api/hr/interviews", { form: fd });
      setInvMsg({ err: "", ok: `Shortlisted. Ask ${inv.name || "the candidate"} to sign up at this site with ${inv.email}.` });
      setInv(v => ({ ...v, name: "", email: "", resume: "" })); setFile(null); e.target.reset?.(); load();
    } catch (e2) { setInvMsg({ err: e2.message, ok: "" }); } finally { setBusy(false); }
  }
  const [rp, setRp] = useState({ email: "", err: "", temp: "" });
  async function resetPw(e) {
    e.preventDefault(); setRp(r => ({ ...r, err: "", temp: "" }));
    try { const r = await api("/api/hr/reset-password", { body: { email: rp.email } }); setRp({ email: "", err: "", temp: `${r.email} → temporary password: ${r.tempPassword}` }); }
    catch (e2) { setRp(r => ({ ...r, err: e2.message })); }
  }
  const sj = k => e => setJob({ ...job, [k]: e.target.value });
  const si = k => e => setInv({ ...inv, [k]: e.target.value });

  return (
    <section className="stack">
      <div className="hrgrid">
        <form className="panel stack" onSubmit={saveJob} noValidate>
          <h3>Add a role</h3>
          <div className="field"><label htmlFor="j-domain">Domain</label>
            <select id="j-domain" value={job.domain} onChange={pickDomain}>{(domains.length ? domains.map(d => d.name) : [job.domain]).map(x => <option key={x}>{x}</option>)}</select>
            {rubric.length > 0 && <span className="hint">Answers are scored on: {rubric.join(" · ")}</span>}</div>
          <div className="field"><label htmlFor="j-title">Job role</label><input id="j-title" value={job.title} onChange={sj("title")} placeholder="Junior Backend Developer (Python)" /></div>
          <div className="field"><label htmlFor="j-skills">Skills to assess <span className="hint">(comma separated)</span></label><input id="j-skills" value={job.skills} onChange={sj("skills")} placeholder="Python, REST APIs, SQL, Problem solving" /></div>
          <div className="field"><label htmlFor="j-desc">Job description</label><textarea id="j-desc" value={job.description} onChange={sj("description")} /></div>
          <div className="grid2">
            <div className="field"><label htmlFor="j-level">Difficulty</label><select id="j-level" value={job.level} onChange={sj("level")}>{["Fresher", "Junior", "Mid-level", "Senior"].map(x => <option key={x}>{x}</option>)}</select></div>
            <div className="field"><label htmlFor="j-n">Questions</label><select id="j-n" value={job.questions} onChange={sj("questions")}>{["4", "6", "8", "10"].map(x => <option key={x}>{x}</option>)}</select></div>
          </div>
          <div className="err">{jobMsg.err}</div><div className="ok">{jobMsg.ok}</div>
          <button className="btn primary" type="submit">Save role</button>
        </form>
        <form className="panel stack" onSubmit={shortlist} noValidate>
          <h3>Add a shortlisted candidate</h3>
          <div className="field"><label htmlFor="i-job">Role</label>
            <select id="i-job" value={inv.jobId} onChange={si("jobId")}>{jobs.length ? jobs.map(j => <option key={j.id} value={j.id}>{j.title} · {j.domain} ({j.level})</option>) : <option value="">Add a role first</option>}</select></div>
          <div className="grid2">
            <div className="field"><label htmlFor="i-name">Candidate name</label><input id="i-name" value={inv.name} onChange={si("name")} /></div>
            <div className="field"><label htmlFor="i-email">Candidate email</label><input id="i-email" type="email" value={inv.email} onChange={si("email")} /></div>
          </div>
          <div className="field"><label htmlFor="i-file">Resume (PDF, DOCX or TXT)</label><input id="i-file" type="file" accept=".pdf,.docx,.txt" onChange={e => setFile(e.target.files[0] || null)} /></div>
          {!file && <div className="field"><label htmlFor="i-resume">…or paste resume text</label><textarea id="i-resume" value={inv.resume} onChange={si("resume")} /></div>}
          <div className="err">{invMsg.err}</div><div className="ok">{invMsg.ok}</div>
          <button className="btn primary" type="submit" disabled={busy}>{busy ? "Reading resume…" : "Shortlist candidate"}</button>
          <p className="hint" style={{ margin: 0 }}>The resume is indexed into FAISS so Aria's questions come from it. The candidate signs up with this email and sees the interview straight away.</p>
        </form>
      </div>

      <form className="panel stack" onSubmit={resetPw} noValidate>
        <h3>Reset a candidate's password</h3>
        <p className="hint" style={{ margin: 0 }}>When a candidate forgets their password, enter their email. Give them the temporary password; they sign in with it.</p>
        <div className="row">
          <input aria-label="Candidate email" type="email" placeholder="candidate@email.com" value={rp.email} onChange={e => setRp({ ...rp, email: e.target.value })} style={{ flex: 1, minWidth: 200 }} />
          <button className="btn" type="submit">Reset password</button>
        </div>
        <div className="err">{rp.err}</div>{rp.temp && <div className="ok"><b>{rp.temp}</b></div>}
      </form>

      <div className="panel stack">
        <div className="row" style={{ justifyContent: "space-between" }}><h2>Candidates</h2>
          {rows && <span className="hint">{rows.length} candidates · {rows.filter(r => r.status === "completed").length} interviewed</span>}</div>
        {rows === null ? <p className="hint">Loading…</p> : !rows.length ? <div className="notice">No shortlisted candidates yet. Add a role, then shortlist a candidate.</div> : (
          <div className="table-wrap"><table>
            <thead><tr><th>Candidate</th><th>Role</th><th>Status</th><th>Score</th><th>Decision</th><th></th></tr></thead>
            <tbody>{rows.map(r => (
              <tr key={r.id}>
                <td><b>{r.candidateName}</b><br /><span className="hint">{r.email}</span></td><td>{r.role}</td>
                <td><span className={`st ${r.status}`}>{LABEL[r.status]}{r.status === "in_progress" ? ` ${r.answered}/${r.questions}` : ""}</span></td>
                <td>{r.overall ?? "–"}</td>
                <td>{r.recommendation ? <span className={`rec ${r.recommendation}`}>{r.recommendation}</span> : "–"}</td>
                <td>{r.status === "completed" && <Link className="linkbtn" to={`/hr/report/${r.id}`}>View report</Link>}</td>
              </tr>))}</tbody>
          </table></div>
        )}
      </div>
    </section>
  );
}
