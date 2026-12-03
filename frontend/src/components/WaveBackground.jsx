// Animated background for the login page: deep navy, a twisting ribbon of thin glowing blue lines
// (lower-left → dips near the bottom → sweeps up to the top-right) and drifting light particles.
import { useEffect, useRef } from "react";

export default function WaveBackground() {
  const ref = useRef(null);
  useEffect(() => {
    const cv = ref.current, ctx = cv.getContext("2d");
    const still = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    let w = 0, h = 0, dpr = 1, raf = 0, dots = [];
    const resize = () => {
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      w = cv.clientWidth; h = cv.clientHeight;
      cv.width = w * dpr; cv.height = h * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      const n = Math.round(Math.min(160, (w * h) / 9000));
      dots = Array.from({ length: n }, () => {
        const t = Math.random();                       // most particles sit along the ribbon
        const near = Math.random() < 0.75;
        const [x, y] = near ? ribbonPoint(t, 0.5) : [Math.random(), Math.random()];
        return { x: x * w + (Math.random() - .5) * w * .18, y: y * h + (Math.random() - .5) * h * .22,
                 r: Math.random() * 1.6 + .4, a: Math.random() * .7 + .3, vx: .05 + Math.random() * .12, vy: -(.03 + Math.random() * .08),   // slow drift up and to the right
                  p: Math.random() * 6.3 };
      });
    };
    // centre line of the ribbon (0..1 in both axes); s shifts across the ribbon's width
    function ribbonPoint(t, s) {
      const x = -0.08 + t * 1.14;
      const base = 0.50 + 0.42 * Math.sin(Math.PI * Math.min(1, t * 1.25)) - 0.62 * Math.pow(t, 2.2);
      return [x, base + (s - .5) * 0.08];
    }
    const draw = (now) => {
      const time = now / 1000;
      ctx.globalCompositeOperation = "source-over";
      const bg = ctx.createRadialGradient(w * .62, h * .55, 0, w * .62, h * .55, Math.max(w, h) * .8);
      bg.addColorStop(0, "#0A1A4A"); bg.addColorStop(.55, "#061033"); bg.addColorStop(1, "#030923");
      ctx.fillStyle = bg; ctx.fillRect(0, 0, w, h);
      ctx.globalCompositeOperation = "lighter";

      // main ribbon: many thin lines that twist (width swells and pinches along the length)
      const lines = 70, steps = 90;
      for (let i = 0; i < lines; i++) {
        const s = i / (lines - 1);
        ctx.beginPath();
        for (let k = 0; k <= steps; k++) {
          const t = k / steps;
          const [x, y] = ribbonPoint(t, .5);
          const twist = Math.sin(t * Math.PI * 1.6 + time * .35 + 0.6) * (0.07 + 0.09 * Math.sin(Math.PI * t));
          const off = (s - .5) * twist * 2 + Math.sin(t * 9 + i * .15 + time * .5) * .004;
          const px = x * w + off * w * 0.18, py = (y + off) * h;
          k ? ctx.lineTo(px, py) : ctx.moveTo(px, py);
        }
        const edge = 1 - Math.abs(s - .5) * 2;
        ctx.strokeStyle = `rgba(${70 + 60 * edge | 0},${130 + 70 * edge | 0},255,${0.05 + 0.13 * edge})`;
        ctx.lineWidth = 0.8 + edge * 0.6;
        ctx.stroke();
      }
      // soft glow under the ribbon
      ctx.save(); ctx.filter = "blur(28px)"; ctx.lineWidth = Math.max(40, h * .07); ctx.strokeStyle = "rgba(40,90,255,.18)";
      ctx.beginPath(); for (let k = 0; k <= 60; k++) { const [x, y] = ribbonPoint(k / 60, .5); k ? ctx.lineTo(x * w, y * h) : ctx.moveTo(x * w, y * h); }
      ctx.stroke(); ctx.restore();

      // second, fainter ribbon from the upper-left falling into the first
      for (let i = 0; i < 26; i++) {
        const s = i / 25; ctx.beginPath();
        for (let k = 0; k <= 50; k++) {
          const t = k / 50, x = 0.22 + t * 0.2 + Math.sin(t * 2 + time * .3) * .02, y = 0.12 + t * 0.62;
          const off = (s - .5) * (0.03 + 0.05 * Math.sin(Math.PI * t + time * .4));
          k ? ctx.lineTo((x + off) * w, y * h) : ctx.moveTo((x + off) * w, y * h);
        }
        ctx.strokeStyle = `rgba(90,150,255,${0.025 + 0.05 * (1 - Math.abs(s - .5) * 2)})`; ctx.lineWidth = 1; ctx.stroke();
      }
      // particles
      for (const d of dots) {
        if (!still) { d.x += d.vx; d.y += d.vy; if (d.x < -5) d.x = w + 5; if (d.x > w + 5) d.x = -5; if (d.y < -5) d.y = h + 5; if (d.y > h + 5) d.y = -5; }
        const a = d.a * (0.6 + 0.4 * Math.sin(time * 1.5 + d.p));
        const g = ctx.createRadialGradient(d.x, d.y, 0, d.x, d.y, d.r * 4);
        g.addColorStop(0, `rgba(170,215,255,${a})`); g.addColorStop(1, "rgba(80,140,255,0)");
        ctx.fillStyle = g; ctx.beginPath(); ctx.arc(d.x, d.y, d.r * 4, 0, Math.PI * 2); ctx.fill();
      }
      if (!still) raf = requestAnimationFrame(draw);
    };
    resize(); raf = requestAnimationFrame(draw);
    const onResize = () => { resize(); if (still) draw(performance.now()); };
    window.addEventListener("resize", onResize);
    return () => { cancelAnimationFrame(raf); window.removeEventListener("resize", onResize); };
  }, []);
  return <canvas ref={ref} className="wavebg" aria-hidden="true" />;
}
