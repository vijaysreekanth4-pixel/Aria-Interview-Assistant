import { Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, PolarAngleAxis, PolarGrid, PolarRadiusAxis, Radar, RadarChart,
  ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

const VCOLOR = { "Correct": "var(--good)", "Partly correct": "var(--warn)", "Incorrect": "var(--bad)", "Not applicable": "var(--muted)" };
const VCLS = { "Correct": "ok", "Partly correct": "mid", "Incorrect": "no", "Not applicable": "na" };

function List({ items }) {
  return items?.length ? <ul className="clean">{items.map((x, i) => <li key={i}>{x}</li>)}</ul> : <p className="hint">None noted.</p>;
}
function HBar({ label, value, sub }) {
  const ok = value >= 0;
  return <div className="bar"><span>{label}{sub && <><br /><span className="hint">{sub}</span></>}</span>
    <span className="track"><i style={{ width: `${ok ? Math.max(0, Math.min(100, value)) : 0}%` }} /></span><b>{ok ? value : "–"}</b></div>;
}

export default function ReportView({ r, forHR }) {
  const T = r.turns || [];
  const graded = T.filter(t => t.correctness >= 0 && t.verdict !== "Not applicable");
  const avg = graded.length ? Math.round(graded.reduce((s, t) => s + t.correctness, 0) / graded.length) : -1;
  const count = k => T.filter(t => t.verdict === k).length;
  const grammarCount = T.reduce((s, t) => s + (t.grammar || []).length, 0);
  const voice = T.filter(t => t.mode === "voice");
  const fillers = voice.reduce((s, t) => s + (t.fillers || 0), 0), spoken = voice.reduce((s, t) => s + (t.words || 0), 0);
  const barData = T.map((t, i) => ({ name: `Q${i + 1}`, value: Math.max(0, t.correctness), verdict: t.verdict, focus: t.focus }));
  const pieData = ["Correct", "Partly correct", "Incorrect"].map(k => ({ name: k, value: count(k) })).filter(d => d.value);
  const radarData = (r.skill_scores || []).map(s => ({ skill: s.skill, score: s.score }));
  const rubricData = (r.rubric_criteria || []).map(c => {
    const sc = T.filter(t => t.verdict !== "Not applicable").flatMap(t => (t.rubric || []).filter(x => x.criterion === c).map(x => x.score));
    return { criterion: c, score: sc.length ? +(sc.reduce((a, b) => a + b, 0) / sc.length).toFixed(1) : 0 };
  }).filter(d => d.score > 0);
  const rec = ["Shortlist", "Hold", "Reject"].includes(r.recommendation) ? r.recommendation : null;

  return (
    <div className="panel stack">
      <div className="row" style={{ justifyContent: "space-between", alignItems: "flex-start" }}>
        <div><span className="tag">{forHR ? "HR report" : "Your feedback"}</span><h2 style={{ marginTop: 6 }}>{r.candidate}</h2>
          <div className="hint">{r.domain ? `${r.domain} · ` : ""}{r.role} · {r.level} · {new Date(r.date).toLocaleString()}{forHR && r.email ? ` · ${r.email}` : ""}</div></div>
        <div className="row" style={{ gap: 14 }}>
          <div style={{ textAlign: "right" }}><div className="score">{r.overall >= 0 ? r.overall : "–"}</div><div className="hint">overall, out of 100</div></div>
          {forHR && rec && <span className={`rec ${rec}`}>{rec}</span>}
        </div>
      </div>
      {forHR && r.summary && <p style={{ margin: 0 }}>{r.summary}</p>}

      <div className="fb-grid3">
        <div className="fb-card">
          <div className="row" style={{ justifyContent: "space-between" }}><b>Correctness by question</b>
            <span className="legend"><i className="b-ok" />Correct <i className="b-mid" />Partly <i className="b-no" />Incorrect <i className="b-na" />Intro/other</span></div>
          <div className="chart-box">
            <ResponsiveContainer>
              <BarChart data={barData} margin={{ top: 18, right: 8, left: -18, bottom: 0 }}>
                <CartesianGrid vertical={false} />
                <XAxis dataKey="name" tickLine={false} />
                <YAxis domain={[0, 100]} ticks={[0, 25, 50, 75, 100]} tickLine={false} />
                <Tooltip formatter={(v, _n, p) => [`${v}%  (${p.payload.verdict})`, p.payload.focus || "Correctness"]} />
                <Bar isAnimationActive={false} dataKey="value" radius={[4, 4, 0, 0]} maxBarSize={44} label={{ position: "top", className: "recharts-text" }}>
                  {barData.map((d, i) => <Cell key={i} fill={VCOLOR[d.verdict] || "var(--muted)"} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div className="fb-card stack">
          <div className="kpis">
            <div><span className="kpi">{avg >= 0 ? `${avg}%` : "–"}</span><span className="hint">avg. correctness</span></div>
            <div><span className="kpi">{count("Correct")}/{count("Partly correct")}/{count("Incorrect")}</span><span className="hint">correct / partly / wrong</span></div>
            <div><span className="kpi">{grammarCount}</span><span className="hint">grammar mistakes</span></div>
            <div><span className="kpi">{voice.length ? fillers : "–"}</span><span className="hint">filler words{voice.length ? ` (${spoken} spoken words)` : " (no voice answers)"}</span></div>
          </div>
          <div className="bars"><HBar label="Grammar" value={r.grammar} sub="out of 100" /><HBar label="Fluency & clarity" value={r.fluency} sub="out of 100" /></div>
          {r.language && <p style={{ margin: 0 }}>{r.language}</p>}
          <p className="hint" style={{ margin: 0 }}>Pronunciation is judged from the speech-to-text transcript (fluency, filler words, clarity), not from the audio itself.</p>
        </div>
      </div>

      <div className="fb-grid3">
        <div className="fb-card"><b>Skill scores</b>
          {radarData.length >= 3 ? (
            <div className="chart-box"><ResponsiveContainer>
              <RadarChart data={radarData} outerRadius="72%">
                <PolarGrid /><PolarAngleAxis dataKey="skill" /><PolarRadiusAxis domain={[0, 10]} tickCount={6} />
                <Radar isAnimationActive={false} dataKey="score" stroke="var(--accent)" fill="var(--accent)" fillOpacity={0.3} />
                <Tooltip />
              </RadarChart>
            </ResponsiveContainer></div>
          ) : <div className="bars" style={{ marginTop: 10 }}>{radarData.map(s => <HBar key={s.skill} label={s.skill} value={s.score * 10} sub={`${s.score}/10`} />)}</div>}
        </div>
        <div className="fb-card"><b>Answer results</b>
          {pieData.length ? <div className="chart-box"><ResponsiveContainer>
            <PieChart><Pie isAnimationActive={false} data={pieData} dataKey="value" nameKey="name" innerRadius="55%" outerRadius="80%" paddingAngle={2} >
              {pieData.map(d => <Cell key={d.name} fill={VCOLOR[d.name]} />)}</Pie><Tooltip /></PieChart>
          </ResponsiveContainer></div> : <p className="hint">No graded answers.</p>}
          {pieData.length > 0 && <div className="legend" style={{ justifyContent: "center" }}>{pieData.map(d =>
            <span key={d.name}><i className={`b-${VCLS[d.name]}`} />{d.name}: {d.value}</span>)}</div>}
        </div>
      </div>

      {rubricData.length > 0 && (
        <div className="fb-card"><div className="row" style={{ justifyContent: "space-between" }}><b>Rubric scores</b><span className="hint">average across technical answers, out of 5</span></div>
          <div className="chart-box"><ResponsiveContainer>
            <BarChart data={rubricData} layout="vertical" margin={{ top: 8, right: 24, left: 8, bottom: 0 }}>
              <CartesianGrid horizontal={false} />
              <XAxis type="number" domain={[0, 5]} ticks={[0, 1, 2, 3, 4, 5]} tickLine={false} />
              <YAxis type="category" dataKey="criterion" width={170} tickLine={false} />
              <Tooltip formatter={v => [`${v} / 5`, "Average"]} />
              <Bar isAnimationActive={false} dataKey="score" fill="var(--accent)" radius={[0, 4, 4, 0]} maxBarSize={22} label={{ position: "right", className: "recharts-text" }} />
            </BarChart>
          </ResponsiveContainer></div>
        </div>
      )}

      {r.improvements?.length > 0 && (
        <div className="fb-card"><b>How to improve, most important first</b>
          <ol style={{ margin: "8px 0 0", paddingLeft: 20 }}>{r.improvements.map((x, i) => <li key={i} style={{ marginBottom: 4 }}>{x}</li>)}</ol>
        </div>
      )}

      <div className="grid2"><div><h3>Strengths</h3><List items={r.strengths} /></div><div><h3>{forHR ? "Concerns" : "To improve"}</h3><List items={r.concerns} /></div></div>
      {forHR && r.next_round_focus?.length > 0 && <div><h3>Probe in next round</h3><List items={r.next_round_focus} /></div>}

      <h3>Every question with its answer</h3>
      <div className="stack">
        {T.map((t, i) => {
          const graded = t.verdict && t.verdict !== "Not applicable";
          const right = t.verdict === "Correct";
          return (
          <div className={`qa ${right ? "is-right" : graded ? "is-wrong" : ""}`} key={i}>
            <div className="row" style={{ justifyContent: "space-between" }}><b>Q{i + 1}{t.focus ? ` · ${t.focus}` : ""}</b>
              <span className="row" style={{ gap: 8 }}><span className="hint">{t.mode === "voice" ? "spoken" : "typed"}</span>
                {t.verdict && <span className={`pill p-${VCLS[t.verdict] || "na"}`}>{t.verdict === "Incorrect" ? "Wrong" : t.verdict}{graded && t.correctness >= 0 ? ` · ${t.correctness}%` : ""}</span>}</span></div>
            <div className="qtext">{t.q}</div>
            {right ? (
              <div className="ans ans-right"><span className="albl">✓ Your answer (correct)</span>{t.a}</div>
            ) : (<>
              <div className={`ans ${graded ? "ans-wrong" : ""}`}><span className="albl">Your answer</span>{t.a}</div>
              {graded && (t.model_answer || t.expected) && <div className="ans ans-right"><span className="albl">✓ Correct answer</span>{t.model_answer || t.expected}</div>}
            </>)}
            {t.feedback && <div><span className="hint">Feedback:</span> {t.feedback}</div>}
            {t.rubric?.length > 0 && t.verdict !== "Not applicable" && <div className="row" style={{ gap: 6 }}>
              {t.rubric.map(x => <span key={x.criterion} className="pill p-na" title={x.criterion}>{x.criterion}: {x.score}/5</span>)}</div>}
            {t.grammar?.length > 0 && <div className="gm"><span className="hint">Grammar:</span>{t.grammar.map((g, k) =>
              <div key={k}><s>{g.wrong}</s> → <b>{g.right}</b>{g.why && <span className="hint"> ({g.why})</span>}</div>)}</div>}
          </div>
          );
        })}
      </div>
    </div>
  );
}
