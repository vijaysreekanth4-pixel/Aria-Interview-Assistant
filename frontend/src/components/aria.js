// Aria's face: a realistic AI-generated portrait (public/avatars/aria-face.jpg) brought to life on a canvas.
// While she speaks, the jaw region of the photo opens and closes with each syllable; she blinks and moves slightly.
// The face geometry (Aria.M) is in the photo's pixels — if you change the photo, update those numbers.
// (When the free SadTalker service is running, InterviewRoom plays its talking video on top instead.)
export const FACE_URL = "/avatars/aria-wide.jpg";   // wide video-call framing

// Call from a click (e.g. "Start interview") so the browser allows Aria's voice to play later without another click.
export function unlockAudio() {
  try { const a = new Audio("data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA="); a.volume = 0; a.play().catch(() => {}); } catch {}
  try { if ("speechSynthesis" in window) { const u = new SpeechSynthesisUtterance(" "); u.volume = 0; speechSynthesis.speak(u); } } catch {}
  try { const C = window.AudioContext || window.webkitAudioContext; if (C) { const c = new C(); c.resume?.(); } } catch {}
}

export class Aria {
  constructor() { this.ready = false; this.timers = []; this.listeners = []; this.voice = null; this.pulses = []; this.open = 0; this.talking = false;
    if ("speechSynthesis" in window) { const p = () => { this.voice = pickVoice(); }; p(); speechSynthesis.onvoiceschanged = p; } }

  onState(fn) { this.listeners.push(fn); return () => { this.listeners = this.listeners.filter(f => f !== fn); }; }
  emit(s) { this.talking = s === "speaking"; this.listeners.forEach(f => f(s)); }

  async load(el, onProgress) {
    const img = new Image(); img.src = FACE_URL; await img.decode(); onProgress?.(100);
    const cv = document.createElement("canvas"); cv.width = img.naturalWidth; cv.height = img.naturalHeight; cv.className = "photoav";
    cv.setAttribute("role", "img"); cv.setAttribute("aria-label", "Aria, the AI interviewer");
    this.img = img; this.cv = cv; this.ctx = cv.getContext("2d"); this.blinkAt = performance.now() + 2500;
    el.innerHTML = ""; el.append(cv); this.ready = true;
    const loop = () => { this.raf = requestAnimationFrame(loop); if (!document.hidden) this.draw(performance.now()); }; loop();
  }

  dispose() { this.stop(); cancelAnimationFrame(this.raf); this.cv?.remove(); }

  static M = { x0: 454, x1: 550, cx: 502, lipTop: 296, lipMid: 310, y2: 402, maxOpen: 13,
    eyes: [{ x: 426, w: 56, y: 185, h: 9, c: 22 }, { x: 514, w: 60, y: 180, h: 6, c: 28 }] };
  draw(now) {
    const { ctx, img } = this, M = Aria.M, W = img.naturalWidth, H = img.naturalHeight;
    let target = 0;
    this.pulses = this.pulses.filter(p => now < p.t1);
    for (const p of this.pulses) if (now > p.t0) target = Math.max(target, p.a * Math.sin(Math.PI * (now - p.t0) / (p.t1 - p.t0)));
    this.open += (target - this.open) * (target > this.open ? 0.55 : 0.3);
    ctx.drawImage(img, 0, 0);
    const d = this.open * M.maxOpen;
    if (d > 0.3) {
      for (let x = M.x0; x < M.x1; x += 2) {
        const u = (x + 1 - M.x0) / (M.x1 - M.x0), g = Math.pow(Math.sin(Math.PI * u), 0.55), dx = d * g;
        if (dx < 0.25) continue;
        const ys = M.lipTop + (M.lipMid - M.lipTop) * (1 - Math.pow((x + 1 - M.cx) / ((M.x1 - M.x0) / 2), 2));   // curve of the upper teeth
        ctx.drawImage(img, x, ys, 2, M.y2 - ys, x, ys + dx, 2, M.y2 - ys - dx);                           // lower lip + chin move down
        const gr = ctx.createLinearGradient(0, ys, 0, ys + dx); gr.addColorStop(0, "#14060a"); gr.addColorStop(.6, "#3a1015"); gr.addColorStop(1, "#6e2a30");
        ctx.fillStyle = gr; ctx.fillRect(x, ys - 0.5, 2, dx + 0.8);                                             // inside of the mouth
      }
    }
    // blink every few seconds
    if (now > this.blinkAt) { const k = (now - this.blinkAt) / 150;
      if (k >= 1) this.blinkAt = now + 2600 + Math.random() * 3200;
      else { const c = Math.sin(Math.PI * k);
        for (const e of M.eyes) { const yb = e.y + e.h + e.c * c;
          const bc = this.bc || (this.bc = document.createElement("canvas")), b = bc.getContext("2d"), H2 = yb - e.y + 6;
          bc.width = e.w; bc.height = H2; b.drawImage(img, e.x, e.y, e.w, e.h, 0, 0, e.w, H2);                       // eyelid skin slides down
          b.globalCompositeOperation = "destination-in"; const rg = b.createRadialGradient(e.w / 2, H2 / 2, 2, e.w / 2, H2 / 2, e.w / 2);
          rg.addColorStop(0, "#000"); rg.addColorStop(.75, "#000"); rg.addColorStop(1, "rgba(0,0,0,0)"); b.setTransform(1, 0, 0, H2 / e.w, 0, 0);
          b.fillStyle = rg; b.fillRect(0, 0, e.w, e.w); b.setTransform(1, 0, 0, 1, 0, 0); b.globalCompositeOperation = "source-over";
          ctx.drawImage(bc, e.x, e.y - 3);
          if (c > 0.5) { ctx.strokeStyle = `rgba(45,28,28,${(c - 0.5) * 1.6})`; ctx.lineWidth = 2; ctx.beginPath();
            ctx.moveTo(e.x + 5, yb - 3); ctx.quadraticCurveTo(e.x + e.w / 2, yb + 1, e.x + e.w - 5, yb - 4); ctx.stroke(); } } } }
    // tiny natural movement (breathing; a little more while talking)
    const t = now / 1000, s = this.talking ? 1 : 0.45;
    this.cv.style.transform = `translate(${(Math.sin(t * .7) * 1.2 * s).toFixed(2)}px,${(Math.sin(t * 1.1) * 1.4 * s + this.open * 1.2).toFixed(2)}px) rotate(${(Math.sin(t * .5) * .35 * s).toFixed(3)}deg) scale(${(1.035 + Math.sin(t * .9) * .003).toFixed(4)})`;
  }
  mouthWord(word, durMs) {
    if (!this.ready) return;
    const syl = Math.max(1, (word.toLowerCase().match(/[aeiouy]+/g) || []).length), now = performance.now() + 30, per = durMs / syl;
    for (let i = 0; i < syl; i++) this.pulses.push({ t0: now + i * per, t1: now + (i + 1) * per + 40, a: 0.55 + Math.random() * 0.45 });
  }

  mouthWord(word, durMs) {
    if (!this.ready) return;
    const syl = Math.max(1, (word.toLowerCase().match(/[aeiouy]+/g) || []).length), now = performance.now() + 30, per = durMs / syl;
    for (let i = 0; i < syl; i++) this.pulses.push({ t0: now + i * per, t1: now + (i + 1) * per + 40, a: 0.55 + Math.random() * 0.45 });
  }

  // Play Aria's recorded voice (edge-tts mp3 from the backend) and move her mouth with it.
  speakAudio(url, text) {
    this.stop();
    return new Promise((resolve, reject) => {
      const a = new Audio(url); this.audio = a;
      a.onplay = () => {
        this.emit("speaking");
        const words = [...text.matchAll(/\S+/g)], total = (a.duration && isFinite(a.duration) ? a.duration * 1000 : text.length * 70);
        const per = total / Math.max(1, text.replace(/\s+/g, "").length);
        let t = 0;
        words.forEach(m => { const d = Math.max(120, m[0].length * per); this.timers.push(setTimeout(() => this.mouthWord(m[0], d), t)); t += d + per; });
      };
      a.onended = () => { this.clearTimers(); this.emit("idle"); resolve(); };
      a.onerror = () => { this.clearTimers(); this.emit("idle"); reject(new Error("audio failed")); };
      a.play().catch(err => { this.clearTimers(); reject(err); });
    });
  }

  // Browser's own voice (backup)
  speak(text) {
    this.stop();
    if (!("speechSynthesis" in window)) return Promise.resolve();
    return new Promise(resolve => {
      const u = new SpeechSynthesisUtterance(text);
      if (!this.voice) this.voice = pickVoice();
      if (this.voice) { u.voice = this.voice; u.lang = this.voice.lang; } else u.lang = "en-IN";
      u.rate = 1;
      window.__ariaUtter = u;   // keep a reference: Chrome can drop an utterance that gets garbage-collected
      let gotBoundary = false, finished = false; const words = [...text.matchAll(/\S+/g)];
      const done = () => { if (finished) return; finished = true; clearInterval(keep); this.clearTimers(); this.emit("idle"); resolve(); };
      u.onstart = () => {
        this.emit("speaking");
        this.timers.push(setTimeout(() => {
          if (gotBoundary) return;
          let t = 0;
          words.forEach(m => { const d = Math.max(140, m[0].length * 75); this.timers.push(setTimeout(() => this.mouthWord(m[0], d), t)); t += d + 40; });
        }, 350));
      };
      u.onboundary = e => {
        if (e.name && e.name !== "word") return;
        gotBoundary = true;
        const m = words.find(x => x.index >= e.charIndex);
        if (m) this.mouthWord(m[0], Math.max(140, m[0].length * 75));
      };
      u.onend = done; u.onerror = done;
      // Chrome stops long sentences after ~15 s unless nudged; also never let the interview hang if no end event arrives
      const keep = setInterval(() => { if (speechSynthesis.speaking && !speechSynthesis.paused) { speechSynthesis.pause(); speechSynthesis.resume(); } }, 10000);
      this.timers.push(setTimeout(done, 4000 + text.length * 90));
      // speaking right after cancel() is silently dropped by Chrome: wait a moment
      setTimeout(() => { if (!finished) speechSynthesis.speak(u); }, 120);
    });
  }

  clearTimers() { this.timers.forEach(clearTimeout); this.timers = []; this.pulses = []; }
  stop() { this.clearTimers(); if (this.audio) { this.audio.pause(); this.audio = null; } if ("speechSynthesis" in window && (speechSynthesis.speaking || speechSynthesis.pending)) speechSynthesis.cancel(); this.emit("idle"); }
  setListening() {}
}

function pickVoice() {
  const en = speechSynthesis.getVoices().filter(x => /^en/i.test(x.lang));
  const score = x => (x.localService ? 4 : 0) + (/en-IN/i.test(x.lang) ? 3 : 0) +
    (/female|heera|veena|zira|samantha|jenny|neerja|swara|google uk english female/i.test(x.name) ? 2 : 0) + (/natural|neural|online/i.test(x.name) ? 1 : 0);
  return en.sort((a, b) => score(b) - score(a))[0] || null;
}
