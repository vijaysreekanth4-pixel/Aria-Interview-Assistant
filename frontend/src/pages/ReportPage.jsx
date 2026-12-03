import { useEffect, useState } from "react";
import Stepper from "../components/Stepper.jsx";
import { Link, useParams } from "react-router-dom";
import { api } from "../api.js";
import ReportView from "../components/ReportView.jsx";

export default function ReportPage({ forHR }) {
  const { id } = useParams();
  const [r, setR] = useState(null);
  const [err, setErr] = useState("");
  useEffect(() => {
    api(forHR ? `/api/hr/interviews/${id}/report` : `/api/my/interviews/${id}/report`).then(setR).catch(e => setErr(e.message));
  }, [id, forHR]);
  return (
    <section className="stack">
      {!forHR && <Stepper step={4} />}
      <div className="row" style={{ justifyContent: "space-between" }}>
        <Link className="linkbtn" to={forHR ? "/hr" : "/start"}>← Back</Link>
        {!forHR && <Link className="btn primary" to="/start">Start a new interview</Link>}
      </div>
      {err ? <div className="notice">{err}</div> : !r ? <p className="hint">Loading report…</p> : <ReportView r={r} forHR={forHR} />}
    </section>
  );
}
