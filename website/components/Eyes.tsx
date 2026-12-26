"use client";

import { useEffect, useRef } from "react";
import { clamp, REDUCED } from "@/lib/motion";

const WORDS = ["finish_reason: length", "half an answer", "429 rate limit", "stream closed", "timeout", "except: pass", "empty reply", "overloaded"];
const SPOTS = [[0.04, 0.06], [0.3, 0.05], [0.56, 0.08], [0.8, 0.05], [0.74, 0.2], [0.86, 0.33], [0.72, 0.45], [0.84, 0.58], [0.7, 0.72], [0.86, 0.84], [0.05, 0.93], [0.32, 0.95], [0.58, 0.92], [0.8, 0.95], [0.5, 0.15], [0.55, 0.85]] as const;
type Box = { l: number; r: number; t: number; b: number };

/** A field of eyes that open and look around near the pointer. */
export function Eyes() {
  const canvas = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const c = canvas.current;
    const host = c?.parentElement;
    const g = c?.getContext("2d");
    if (!c || !host || !g) return;
    const still = matchMedia(REDUCED).matches;
    // Read once per resize: asking for a computed style each frame is costly.
    let mono = "500 13px monospace";
    let W = 0, H = 0, x = 0, y = 0, tx = 0, ty = 0, on = false, visible = true, frame = 0, last = 0;
    let quiet: Box[] = [];
    let words: { s: string; m: number; X: number; Y: number }[] = [];

    function size() {
      const d = Math.min(devicePixelRatio || 1, 2);
      const r = host!.getBoundingClientRect();
      W = r.width;
      H = r.height;
      c!.width = W * d;
      c!.height = H * d;
      g!.setTransform(d, 0, 0, d, 0, 0);
      quiet = [...host!.querySelectorAll("[data-quiet]")].map((e) => {
        const q = e.getBoundingClientRect();
        return { l: q.left - r.left - 14, r: q.right - r.left + 14, t: q.top - r.top - 16, b: q.bottom - r.top + 16 };
      });
      mono = `500 13px ${getComputedStyle(document.body).getPropertyValue("--f-mono") || "monospace"}`;
      g!.font = mono;
      words = [];
      SPOTS.forEach(([a, b], i) => {
        const s = WORDS[i % WORDS.length]!;
        const m = g!.measureText(s).width;
        const X = Math.min(a * W, W - m - 18) + 4;
        const Y = b * H;
        if (quiet.some((q) => X < q.r && X + m > q.l && Y + 16 > q.t && Y - 16 < q.b)) return;
        if (words.some((o) => Math.abs(o.Y - Y) < 34 && X < o.X + o.m + 24 && X + m + 24 > o.X)) return;
        words.push({ s, m, X, Y });
      });
      if (!x) {
        x = tx = W * 0.8;
        y = ty = H * 0.3;
      }
      draw(900);
    }

    function draw(t: number) {
      const S = W < 700 ? 34 : 42;
      const R = W < 700 ? 135 : 210;
      g!.clearRect(0, 0, W, H);
      g!.lineCap = g!.lineJoin = "round";
      // Shut eyes look alike, so they are stroked together in three shades.
      const shut = [new Path2D(), new Path2D(), new Path2D()];
      for (let j = S / 2; j < H + S / 2; j += S) {
        for (let i = S / 2; i < W + S / 2; i += S) {
          const d = Math.hypot(i - x, j - y) / R;
          const n = d >= 1 ? 0 : (1 - d * d) ** 2;
          const v = Math.sin(i * 0.009 + j * 0.012 + t * 0.0009) * 0.5 + 0.5;
          const open = Math.min(1, n * 1.9);
          const dim = quiet.some((q) => i > q.l && i < q.r && j > q.t && j < q.b) ? 0.3 : 1;
          if (!n && dim === 1) {
            const lid = shut[Math.min(2, Math.floor(v * 3))]!;
            lid.moveTo(i - S * 0.27, j);
            lid.quadraticCurveTo(i, j + S * 0.16, i + S * 0.27, j);
            continue;
          }
          g!.globalAlpha = (0.2 + v * 0.14 + n * 0.62) * dim;
          g!.strokeStyle = g!.fillStyle = open > 0.05 ? "#FFA8C5" : "#ADA2A4";
          g!.lineWidth = 1.5 + n;
          const l = S * 0.27 + n * 3;
          const h = S * 0.28 * open;
          g!.beginPath();
          g!.moveTo(i - l, j);
          g!.quadraticCurveTo(i, j + Math.max(S * 0.16, h), i + l, j);
          if (h > 1) g!.quadraticCurveTo(i, j - h, i - l, j);
          g!.stroke();
          if (h > 2) {
            let best = 32000, ax = x - i, ay = y - j;
            for (const w of words) {
              const dx = clamp(i, w.X, w.X + w.m) - i;
              const dy = w.Y - j;
              if (dx * dx + dy * dy < best) [best, ax, ay] = [dx * dx + dy * dy, dx, dy];
            }
            const z = Math.hypot(ax, ay) || 1;
            g!.beginPath();
            g!.arc(i + (ax / z) * S * 0.1, j + (ay / z) * S * 0.05, h * 0.36, 0, Math.PI * 2);
            g!.fill();
          }
        }
      }
      g!.strokeStyle = "#ADA2A4";
      g!.lineWidth = 1.5;
      shut.forEach((lids, i) => {
        g!.globalAlpha = 0.22 + i * 0.047;
        g!.stroke(lids);
      });
      g!.font = mono;
      g!.textBaseline = "middle";
      for (const w of words) {
        const d = Math.hypot(clamp(x, w.X, w.X + w.m) - x, w.Y - y) / R;
        const n = d >= 1 ? 0 : (1 - d * d) ** 2;
        if (n < 0.02) continue;
        g!.globalAlpha = Math.min(1, n * 1.7);
        g!.fillStyle = "#FF6A3D";
        g!.fillRect(w.X - 9, w.Y - 15, w.m + 18, 30);
        g!.fillStyle = "#1A1718";
        g!.fillText(w.s, w.X, w.Y + 1);
      }
      g!.globalAlpha = 1;
    }

    // 30 frames a second, only while the hero is on screen.
    function loop(t: number) {
      frame = requestAnimationFrame(loop);
      if (!visible || t - last < 32) return;
      last = t;
      if (!on) {
        tx = W * (0.5 + 0.42 * Math.sin(t * 0.00036));
        ty = H * (0.5 + 0.44 * Math.sin(t * 0.00055 + 1));
      }
      x += (tx - x) * 0.18;
      y += (ty - y) * 0.18;
      draw(t);
    }

    const move = (e: PointerEvent) => {
      const r = host.getBoundingClientRect();
      on = true;
      tx = e.clientX - r.left;
      ty = e.clientY - r.top;
      if (still) {
        x = tx;
        y = ty;
        draw(900);
      }
    };
    const leave = () => (on = false);
    const up = (e: PointerEvent) => {
      if (e.pointerType !== "mouse") on = false;
    };
    host.addEventListener("pointermove", move);
    host.addEventListener("pointerdown", move);
    host.addEventListener("pointerleave", leave);
    host.addEventListener("pointercancel", leave);
    host.addEventListener("pointerup", up);
    const seen = new IntersectionObserver(([e]) => (visible = !!e?.isIntersecting));
    seen.observe(host);
    const resized = new ResizeObserver(size);
    resized.observe(host);
    void document.fonts.ready.then(size);
    // The first paint and hydration come first.
    const wait = window.setTimeout(() => {
      if (!still) frame = requestAnimationFrame(loop);
    }, 1500);

    return () => {
      window.clearTimeout(wait);
      cancelAnimationFrame(frame);
      seen.disconnect();
      resized.disconnect();
      host.removeEventListener("pointermove", move);
      host.removeEventListener("pointerdown", move);
      host.removeEventListener("pointerleave", leave);
      host.removeEventListener("pointercancel", leave);
      host.removeEventListener("pointerup", up);
    };
  }, []);

  return <canvas ref={canvas} className="eyes" aria-hidden="true" />;
}
