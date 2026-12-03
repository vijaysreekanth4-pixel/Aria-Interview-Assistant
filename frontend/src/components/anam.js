// Aria as a live Anam avatar (real-time video of a human-looking face talking).
// The browser never sees the API key: the backend swaps it for a short-lived session token.
// Anam's own LLM is off (CUSTOMER_CLIENT_V1); Aria only says what our interviewer decides, via talk().
import { createClient, AnamEvent } from "@anam-ai/js-sdk";
import { api } from "../api.js";

export class AnamAria {
  constructor() { this.client = null; this.listeners = []; this.waiter = null; }
  onState(fn) { this.listeners.push(fn); return () => { this.listeners = this.listeners.filter(f => f !== fn); }; }
  emit(s) { this.listeners.forEach(f => f(s)); }

  async start(videoId, interviewId) {
    const { sessionToken, name } = await api("/api/media/anam/session", { body: { interview_id: Number(interviewId) || null } });
    this.name = name || "Aria";
    // Our own speech-to-text handles the candidate's answers, so Anam never asks for the microphone.
    this.client = createClient(sessionToken, { disableInputAudio: true });
    this.client.addListener(AnamEvent.MESSAGE_HISTORY_UPDATED, msgs => {
      const last = msgs[msgs.length - 1];
      if (last?.role === "persona") this.finish();          // Aria finished a sentence
    });
    this.client.addListener(AnamEvent.CONNECTION_CLOSED, () => { this.finish(); this.client = null; });
    const ready = new Promise((res, rej) => {
      this.client.addListener(AnamEvent.SESSION_READY, res);
      setTimeout(() => rej(new Error("Anam session timed out")), 25000);
    });
    await this.client.streamToVideoElement(videoId);
    await ready;
  }

  // Speak a line; resolves when Aria has finished saying it (or after a safety timeout).
  say(text) {
    if (!this.client) return Promise.reject(new Error("Anam not connected"));
    this.finish();
    this.emit("speaking");
    const words = text.split(/\s+/).length, maxMs = 4000 + words * 600;   // ~100 wpm worst case
    return new Promise(resolve => {
      const t = setTimeout(() => this.finish(), maxMs);
      this.waiter = () => { clearTimeout(t); this.waiter = null; this.emit("idle"); resolve(); };
      this.client.talk(text).catch(() => this.finish());
    });
  }
  finish() { if (this.waiter) this.waiter(); }
  stop() { try { this.client?.interruptPersona?.(); } catch {} this.finish(); }
  dispose() { this.finish(); try { this.client?.stopStreaming(); } catch {} this.client = null; }
}
