import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../App.jsx";
import { api } from "../api.js";

const LABEL = { invited: "Not started", in_progress: "In progress", completed: "Completed" };

export default function CandidateHome() {
  const { user } = useAuth();
  const nav = useNavigate();
  const [list, setList] = useState(null);
  useEffect(() => { api("/api/my/interviews").then(setList).catch(() => setList([])); }, []);

  return (
    <section className="stack">
      <div>
        <h2>Hi {user.fullName.split(" ")[0]}, your interviews</h2>
        <p className="hint" style={{ margin: "4px 0 0" }}>Find a quiet place, allow the microphone, and answer out loud like a normal interview. You can also type.</p>
      </div>
      {list === null ? <p className="hint">Loading…</p> : !list.length ? (
        <div className="notice">No interview is assigned to {user.email} yet. If you were shortlisted, check that you signed up with the same email you applied with.</div>
      ) : (
        <div className="cards">
          {list.map(x => (
            <div className="ivcard" key={x.id}>
              <span className={`st ${x.status}`}>{LABEL[x.status]}</span>
              <h3>{x.role}</h3>
              <div className="hint">{x.level} · {x.questions} questions · about {Math.round(x.questions * 2.5)} minutes</div>
              {x.status === "completed"
                ? <button className="btn primary" onClick={() => nav(`/report/${x.id}`)}>View my feedback</button>
                : <button className="btn primary" onClick={() => nav(`/interview/${x.id}`)}>{x.status === "in_progress" ? `Continue (${x.answered} answered)` : "Start interview"}</button>}
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
