// Step 3: the interview. Only Aria on screen (no question text, no answer box), with Back, Submit and Repeat,
// plus the candidate's own camera tile with Mute and Video. Aria asks out loud, the candidate answers out loud,
// then Aria says whether the answer was correct before asking the next question.
import { useEffect, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useAuth } from "../App.jsx";
import { api } from "../api.js";
import { Aria } from "../components/aria.js";
import { AnamAria } from "../components/anam.js";

const SR = typeof window !== "undefined" ? (window.SpeechRecognition || window.webkitSpeechRecognition) : null;
const VERDICT_LINE = { "Correct": "That's correct.", "Partly correct": "That's partly correct.", "Incorrect": "That's not correct." };

export default function InterviewRoom() {
  const { id } = useParams();
  const { user } = useAuth();
  const nav = useNavigate();
  const avatarEl = useRef(null), ariaRef = useRef(null), anamRef = useRef(null), videoRef = useRef(null), selfRef = useRef(null);
  const recRef = useRef(null), heard = useRef(""), qRef = useRef(null), alive = useRef(true), mediaCfg = useRef(null);
  const [phase, setPhase] = useState("loading");   // loading | asking | ready | listening | sending | done
  const [status, setStatus] = useState("Connecting to Aria…");
  const [speaking, setSpeaking] = useState(false);
  const [anamLive, setAnamLive] = useState(false);
  const [anamErr, setAnamErr] = useState("");
  const [videoUrl, setVideoUrl] = useState(null);
  const [name, setName] = useState("Aria");
  const [progress, setProgress] = useState({ index: 0, total: 0 });
  const [muted, setMuted] = useState(false);
  const [cam, setCam] = useState(false);
  const [camErr, setCamErr] = useState("");
  const [typed, setTyped] = useState("");
  const [leave, setLeave] = useState(false);
  const [secs, setSecs] = useState(0);

  // ---------- Aria's voice and face ----------
  const getMedia = async () => (mediaCfg.current ||= await api("/api/media/config").catch(() => ({ video_enabled: false, max_wait: 25 })));
  async function say(text) {
    if (!alive.current) return;
    const cfg = await getMedia();
    if (anamRef.current?.client) { try { await anamRef.current.say(text); return; } catch {} }
    let clip = null;
    try { clip = await api("/api/media/say", { body: { text } }); } catch {}
    if (clip?.video && clip.video !== "off" && cfg.video_enabled) {
      const until = Date.now() + (cfg.max_wait || 25) * 1000;
      let st = clip.video === "ready" ? { status: "ready", url: `/api/media/video/${clip.id}/file` } : null;
      while (!st || st.status === "pending") {
        if (Date.now() > until) break;
        await new Promise(r => setTimeout(r, 1200));
        st = await api(`/api/media/video/${clip.id}`).catch(() => ({ status: "failed" }));
      }
      if (st?.status === "ready") { try { await playVideo(st.url); return; } catch {} }
    }
    if (clip?.audio) { try { await ariaRef.current?.speakAudio(clip.audio, text); return; } catch {} }
    await (ariaRef.current?.speak(text) || Promise.resolve());
  }
  function playVideo(url) {
    return new Promise((resolve, reject) => {
      setVideoUrl(url); setSpeaking(true);
      setTimeout(() => {
        const v = videoRef.current; if (!v) return reject(new Error("no video"));
        v.onended = () => { setSpeaking(false); setVideoUrl(null); resolve(); };
        v.onerror = () => { setSpeaking(false); setVideoUrl(null); reject(new Error("video failed")); };
        v.play().catch(e => { setSpeaking(false); setVideoUrl(null); reject(e); });
      }, 50);
    });
  }
  async function ask(text) {
    qRef.current = text; setPhase("asking"); setStatus(`${nameRef.current} is asking…`);
    await say(text);
    if (!alive.current) return;
    setPhase("ready"); setStatus(SR ? "Tap “Answer” and speak. You can also ask me anything." : "Type your answer, then press Submit.");
  }
  const nameRef = useRef("Aria");

  // ---------- start ----------
  useEffect(() => {
    alive.current = true;
    const aria = new Aria(); ariaRef.current = aria;
    const off = aria.onState(s => setSpeaking(s === "speaking"));
    aria.load(avatarEl.current, () => {}).catch(() => {});
    (async () => {
      const cfg = await getMedia();
      if (cfg.anam_enabled) {
        const a = new AnamAria(); anamRef.current = a; a.onState(s => setSpeaking(s === "speaking"));
        try { await a.start("anamvid", id); if (alive.current) { setAnamLive(true); nameRef.current = a.name; setName(a.name); } }
        catch (e) { console.warn("Anam avatar unavailable", e); setAnamErr(e?.message || String(e)); a.dispose(); anamRef.current = null; }
      }
      try {
        const r = await api(`/api/my/interviews/${id}/start`, { method: "POST" });
        setProgress({ index: r.index, total: r.total });
        ask(r.question);
      } catch (e) { if (e.status === 409) nav(`/report/${id}`, { replace: true }); else setStatus(e.message); }
    })();
    const t = setInterval(() => setSecs(s => s + 1), 1000);
    return () => { alive.current = false; clearInterval(t); off(); aria.dispose(); anamRef.current?.dispose(); recRef.current?.abort?.(); stopCam(); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  // ---------- answering ----------
  function listen() {
    if (muted) { setStatus("You're muted. Press Mute again to unmute, then answer."); return; }
    ariaRef.current?.stop(); anamRef.current?.stop();
    heard.current = "";
    const rec = new SR(); rec.lang = "en-IN"; rec.continuous = true; rec.interimResults = false; recRef.current = rec;
    rec.onresult = e => { for (let i = e.resultIndex; i < e.results.length; i++) if (e.results[i].isFinal) heard.current += " " + e.results[i][0].transcript.trim(); };
    rec.onerror = e => { if (e.error === "not-allowed") { setStatus("Microphone blocked. Allow the microphone in the browser, then tap Answer."); setPhase("ready"); } };
    rec.onend = () => { if (recRef.current === rec && phaseRef.current === "listening") { try { rec.start(); } catch {} } };   // keep listening through pauses
    try { rec.start(); setPhase("listening"); setStatus("Listening… press Submit when you finish."); } catch { setStatus("Couldn't start the microphone. Try again."); }
  }
  const phaseRef = useRef(phase); phaseRef.current = phase;
  function stopListening() {
    return new Promise(resolve => {
      const rec = recRef.current; recRef.current = null;
      if (!rec) return resolve();
      rec.onend = () => resolve(); setTimeout(resolve, 1500);
      try { rec.stop(); } catch { resolve(); }
    });
  }
  async function submit() {
    if (phase === "ready" && SR) return listen();
    if (phase !== "listening" && !(phase === "ready" && !SR)) return;
    setPhase("sending"); await stopListening();
    const answer = (SR ? heard.current : typed).trim();
    if (!answer) { setPhase("ready"); setStatus("I didn't catch anything. Tap “Answer” and try again."); return; }
    setTyped(""); setStatus(`${nameRef.current} is checking your answer…`);
    try {
      const r = await api(`/api/my/interviews/${id}/answer`, { body: { answer, mode: SR ? "voice" : "text" } });
      if (r.chat) {                       // the candidate asked Aria something: she answers, the same question stays open
        setPhase("asking"); setStatus(`${nameRef.current} is answering your question…`);
        await say(r.reply);
        if (!alive.current) return;
        setPhase("ready"); setStatus(SR ? "Your turn. Tap “Answer” and speak your answer, or ask me something." : "Type your answer, then press Submit.");
        return;
      }
      const line = VERDICT_LINE[r.verdict];
      if (r.done) {
        setPhase("done"); setStatus("Interview complete");
        await say(`${line ? line + " " : ""}Thank you, ${user.fullName.split(" ")[0]}. That's the end of our interview. Your feedback is ready.`);
        nav(`/report/${id}`);
        return;
      }
      setProgress({ index: r.index, total: r.total });
      setPhase("asking");
      if (line) { setStatus(line); await say(line); }
      ask(r.question);
    } catch (e) { setPhase("ready"); setStatus(e.message); }
  }
  function repeat() { if (qRef.current && (phase === "ready" || phase === "asking")) { ariaRef.current?.stop(); anamRef.current?.stop(); ask(qRef.current); } }

  // ---------- camera & mic ----------
  async function toggleCam() {
    if (cam) { stopCam(); return; }
    try {
      const s = await navigator.mediaDevices.getUserMedia({ video: { width: 640, height: 480 }, audio: false });
      if (selfRef.current) selfRef.current.srcObject = s; setCam(true); setCamErr("");
    } catch { setCamErr("Camera blocked"); }
  }
  function stopCam() { const s = selfRef.current?.srcObject; s?.getTracks?.().forEach(t => t.stop()); if (selfRef.current) selfRef.current.srcObject = null; setCam(false); }
  async function toggleMute() {
    const m = !muted; setMuted(m);
    if (m && phase === "listening") { await stopListening(); setPhase("ready"); setStatus("Muted. Press Mute again to unmute."); }
  }

  const mm = `${String(Math.floor(secs / 60)).padStart(2, "0")}:${String(secs % 60).padStart(2, "0")}`;
  const btnLabel = { loading: "Connecting…", asking: `${name} is asking…`, ready: SR ? "Answer" : "Submit", listening: "Submit answer", sending: "Checking…", done: "Finished" }[phase];
  const initials = (user.fullName || "?").split(" ").map(x => x[0]).join("").slice(0, 2).toUpperCase();

  return (
    <section className="studio">
      <div className={`callroom ${speaking ? "speaking" : ""} ${phase === "listening" ? "listening" : ""}`}>
        <div className="stage3d">
          <div className="avatar3d" ref={avatarEl} />
          <video id="anamvid" className="talkvid" autoPlay playsInline style={{ display: anamLive ? "block" : "none" }} />
          {videoUrl && <video ref={videoRef} className="talkvid" src={videoUrl} playsInline />}
          <div className="badge"><i />{name}</div>
          <div className="ctime"><i />{mm}</div>
          <div className="pip">
            <video ref={selfRef} autoPlay muted playsInline style={{ display: cam ? "block" : "none" }} />
            {!cam && <div className="pipoff"><span className="pipav">{initials}</span><span>{camErr || "Camera off"}</span></div>}
            <div className="pipname">{muted && "🔇 "}You</div>
          </div>
          <div className="frame" />
          {anamErr && <div className="anamerr" role="status">Live avatar couldn't start: {anamErr}</div>}
        </div>

        <div className="dock">
        <div className="status" aria-live="polite">{status}</div>
        {progress.total > 0 && <div className="progress" aria-hidden="true"><i style={{ width: `${Math.min(100, ((progress.index - 1) / progress.total) * 100)}%` }} /></div>}
        {!SR && phase === "ready" && <textarea className="typed" value={typed} onChange={e => setTyped(e.target.value)} placeholder="Voice input isn't available in this browser. Type your answer here." />}

        <div className="callbar">
          <button type="button" className={`rb ${muted ? "off" : ""}`} onClick={toggleMute} aria-pressed={muted}>{muted ? "🔇" : "🎤"}<em>{muted ? "Unmute" : "Mute"}</em></button>
          <button type="button" className={`rb ${cam ? "" : "off"}`} onClick={toggleCam} aria-pressed={cam}>{cam ? "📷" : "🚫"}<em>Video</em></button>
        </div>
        <div className="ansrow">
          <button className="btn" onClick={() => setLeave(true)} disabled={phase === "sending"}>← Back</button>
          <button className="btn" onClick={repeat} disabled={!(phase === "ready" || phase === "asking") || !qRef.current}>↻ Repeat</button>
          <button className={`btn primary ansbtn ${phase === "listening" ? "rec" : ""}`} onClick={submit} disabled={!["ready", "listening"].includes(phase)}>
            {phase === "listening" && <span className="dot" />}{btnLabel}
          </button>
        </div>
        </div>
      </div>

      {leave && (
        <div className="modal" role="dialog" aria-modal="true" aria-label="Leave the interview?">
          <div className="panel stack">
            <h3>Leave the interview?</h3>
            <p className="hint" style={{ margin: 0 }}>Your answers so far are saved. You can start a new interview from the resume step.</p>
            <div className="row" style={{ justifyContent: "flex-end" }}>
              <button className="btn" onClick={() => setLeave(false)}>Stay</button>
              <button className="btn primary" onClick={() => nav("/start")}>Leave</button>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
