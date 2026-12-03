import { useEffect, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useAuth } from "../App.jsx";
import { api } from "../api.js";
import { Aria } from "../components/aria.js";
import { AnamAria } from "../components/anam.js";

const SR = typeof window !== "undefined" ? (window.SpeechRecognition || window.webkitSpeechRecognition) : null;

export default function InterviewRoom() {
  const { id } = useParams();
  const { user } = useAuth();
  const nav = useNavigate();
  const stageRef = useRef(null), avatarEl = useRef(null), ariaRef = useRef(null), recRef = useRef(null), convoRef = useRef(null), usedVoice = useRef(false);
  const [avatar, setAvatar] = useState("loading"); // loading | ready | failed
  const [loadPct, setLoadPct] = useState(0);
  const [speaking, setSpeaking] = useState(false);
  const [listening, setListening] = useState(false);
  const [msgs, setMsgs] = useState([]);
  const [q, setQ] = useState(null);          // { question, index, total }
  const [answer, setAnswer] = useState("");
  const [partial, setPartial] = useState("");
  const [status, setStatus] = useState("Getting ready…");
  const [busy, setBusy] = useState(true);
  const [captions, setCaptions] = useState(true);
  const [caption, setCaption] = useState("");
  const [done, setDone] = useState(false);
  const [media, setMedia] = useState({ video_enabled: false, max_wait: 25 });
  const [videoUrl, setVideoUrl] = useState(null);      // talking video currently playing
  const [preparing, setPreparing] = useState(false);   // waiting for the talking video
  const videoRef = useRef(null);
  const anamRef = useRef(null);                        // live Anam avatar, when configured
  const [anamLive, setAnamLive] = useState(false);
  const [name, setNameState] = useState("Aria");     // interviewer shown for this interview
  const nameRef = useRef("Aria"); const setName = n => { nameRef.current = n; setNameState(n); };

  // load avatar + first question
  useEffect(() => {
    let alive = true;
    const aria = new Aria(); ariaRef.current = aria;
    const off = aria.onState(s => { setSpeaking(s === "speaking"); if (s !== "speaking") setCaption(""); });
    aria.load(avatarEl.current, p => alive && setLoadPct(p)).then(() => alive && setAvatar("ready")).catch(e => { console.warn(e); alive && setAvatar("failed"); });
    // Live Anam avatar (optional): connect before the first question; if it fails, the photo avatar is used.
    const anamReady = getMedia().then(async cfg => {
      if (!cfg.anam_enabled || !alive) return;
      const a = new AnamAria(); anamRef.current = a;
      a.onState(s => setSpeaking(s === "speaking"));
      try { await a.start("anamvid", id); if (alive) { setAnamLive(true); setName(a.name); } }
      catch (e) { console.warn("Anam avatar unavailable", e); a.dispose(); anamRef.current = null; }
    });
    anamReady.then(() => api(`/api/my/interviews/${id}/start`, { method: "POST" })).then(r => {
      if (!alive) return;
      setMsgs((r.history || []).flatMap(h => [{ who: "ai", text: h.q }, { who: "me", text: h.a }]));
      ask(r);
    }).catch(e => { setStatus(e.message); if (e.status === 409) nav(`/report/${id}`); });
    return () => { alive = false; off(); aria.dispose(); anamRef.current?.dispose(); recRef.current?.abort?.(); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  useEffect(() => { if (convoRef.current) convoRef.current.scrollTop = 1e9; }, [msgs]);

  const mediaCfg = useRef(null);   // loaded once, before Aria's first sentence
  const getMedia = async () => { if (!mediaCfg.current) mediaCfg.current = await api("/api/media/config").catch(() => ({ video_enabled: false, max_wait: 25 })); setMedia(mediaCfg.current); return mediaCfg.current; };

  // Aria speaks: 1) talking video (free SadTalker service) if it's ready in time,
  // 2) otherwise the animated photo with the free neural voice, 3) otherwise the browser's own voice.
  async function say(text) {
    if (captions) setCaption(text);
    const cfg = await getMedia();
    if (anamRef.current?.client) {                     // live Anam avatar speaks with its own voice
      try { await anamRef.current.say(text); return; } catch {}
    }
    let clip = null;
    try { clip = await api("/api/media/say", { body: { text } }); } catch {}
    if (clip?.video && clip.video !== "off" && cfg.video_enabled) {
      setPreparing(true);
      const until = Date.now() + (cfg.max_wait || 25) * 1000;
      let st = clip.video === "ready" ? { status: "ready", url: `/api/media/video/${clip.id}/file` } : null;
      while (!st || st.status === "pending") {
        if (Date.now() > until) break;
        await new Promise(r => setTimeout(r, 1200));
        st = await api(`/api/media/video/${clip.id}`).catch(() => ({ status: "failed" }));
      }
      setPreparing(false);
      if (st?.status === "ready") {
        try { await playVideo(st.url); return; } catch {}
      }
    }
    if (clip?.audio) { try { await ariaRef.current?.speakAudio(clip.audio, text); return; } catch {} }
    return ariaRef.current?.speak(text) || Promise.resolve();
  }
  function playVideo(url) {
    return new Promise((resolve, reject) => {
      setVideoUrl(url); setSpeaking(true);
      setTimeout(() => {
        const v = videoRef.current; if (!v) return reject(new Error("no video element"));
        v.onended = () => { setSpeaking(false); setVideoUrl(null); resolve(); };
        v.onerror = () => { setSpeaking(false); setVideoUrl(null); reject(new Error("video failed")); };
        v.play().catch(err => { setSpeaking(false); setVideoUrl(null); reject(err); });
      }, 50);
    });
  }
  function ask(r) {
    setQ(r); setMsgs(m => [...m, { who: "ai", text: r.question }]); setBusy(false);
    setStatus(`${nameRef.current} is asking…`);
    say(r.question).then(() => setStatus("Your turn: answer by voice or type"));
  }

  function toggleMic() {
    if (!SR) return;
    if (listening) { recRef.current?.stop(); return; }
    ariaRef.current?.stop(); anamRef.current?.stop();
    const rec = new SR(); rec.lang = "en-IN"; rec.continuous = true; rec.interimResults = true; recRef.current = rec;
    let base = answer.trim();
    rec.onstart = () => { setListening(true); ariaRef.current?.setListening(true); setStatus("Listening…"); };
    rec.onresult = e => {
      let interim = "";
      for (let i = e.resultIndex; i < e.results.length; i++) {
        const t = e.results[i][0].transcript;
        if (e.results[i].isFinal) { base = (base ? base + " " : "") + t.trim(); usedVoice.current = true; } else interim += t;
      }
      setAnswer(base); setPartial(interim);
    };
    rec.onerror = e => { if (e.error === "not-allowed") setStatus("Microphone blocked. Please type your answer."); };
    rec.onend = () => { setListening(false); setPartial(""); ariaRef.current?.setListening(false); setStatus("Press Submit when you're done"); };
    try { rec.start(); } catch {}
  }

  async function submit() {
    if (busy) return;
    if (listening) recRef.current?.stop();
    const a = answer.trim();
    if (!a) { setStatus("Please answer first. You can type “skip” to move on."); return; }
    ariaRef.current?.stop(); anamRef.current?.stop(); if (videoRef.current) videoRef.current.pause(); setVideoUrl(null); setBusy(true);
    setMsgs(m => [...m, { who: "me", text: a }]); setAnswer(""); setPartial("");
    const mode = usedVoice.current ? "voice" : "text"; usedVoice.current = false;
    setStatus(`${nameRef.current} is thinking…`);
    try {
      const r = await api(`/api/my/interviews/${id}/answer`, { body: { answer: a, mode } });
      if (r.done) {
        setDone(true);
        const bye = `Thank you, ${user.fullName.split(" ")[0]}. That's the end of our interview. Here is your feedback.`;
        setMsgs(m => [...m, { who: "ai", text: bye }]); setStatus("Done");
        await say(bye);
        nav(`/report/${id}`);
      } else ask(r);
    } catch (e) { setStatus(e.message); setBusy(false); }
  }

  const pct = q ? Math.min(100, ((done ? q.total : q.index - 1) / q.total) * 100) : 0;
  return (
    <section>
      <div className="room">
        <div ref={stageRef} className={`panel stage ${speaking ? "speaking" : ""} ${listening ? "listening" : ""}`}>
          <div className="stage3d">
            <div className="ring" />
            <div className="avatar3d" ref={avatarEl} />
            <video id="anamvid" className="talkvid" autoPlay playsInline style={{ display: anamLive ? "block" : "none" }} />
            {videoUrl && <video ref={videoRef} className="talkvid" src={videoUrl} playsInline />}
            {preparing && <div className="loading">{name} is getting ready…</div>}
            {avatar === "loading" && !videoUrl && <div className="loading">Loading Aria… {loadPct}%</div>}
            {avatar === "failed" && <div className="loading">Aria's picture could not load. Voice still works.</div>}
            {captions && caption && <div className="caption">{caption}</div>}
          </div>
          <div><h3>{name}</h3><div className="hint">Interviewer</div></div>
          <div className="status" aria-live="polite">{status}</div>
          <div className="progress" aria-hidden="true"><i style={{ width: pct + "%" }} /></div>
          <div className="hint">{done ? "Interview complete" : q ? `Question ${q.index} of ${q.total}` : ""}</div>
          <div className="row" style={{ justifyContent: "center" }}>
            <button className="btn" onClick={() => q && say(q.question)}>Repeat question</button>
            <button className="btn" aria-pressed={captions} onClick={() => { setCaptions(!captions); setCaption(""); }}>{captions ? "Captions on" : "Captions off"}</button>
          </div>
        </div>
        <div className="panel" style={{ minWidth: 0 }}>
          <div className="convo" ref={convoRef} aria-live="polite">
            {msgs.map((m, i) => <div key={i} className={`msg ${m.who === "ai" ? "ai" : "me"}`}><small>{m.who === "ai" ? name : user.fullName}</small>{m.text}</div>)}
          </div>
          {!done && (
            <div className="answer">
              <label htmlFor="answer">Your answer</label>
              <textarea id="answer" value={answer} onChange={e => setAnswer(e.target.value)} placeholder="Press “Answer by voice” and speak, or type here" />
              <div className="partial">{partial}</div>
              <div className="row">
                {SR && <button className={`btn mic ${listening ? "on" : ""}`} onClick={toggleMic}>{listening ? "Stop listening" : "Answer by voice"}</button>}
                <button className="btn primary" onClick={submit} disabled={busy}>Submit answer</button>
              </div>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
