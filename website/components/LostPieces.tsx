"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";
import { plus } from "@/lib/engine/plus";
const REDUCED = "(prefers-reduced-motion: reduce)";

const PIECES = [
  ["4", 1, "#FFA8C5", "#1A1718"], ["0", 1, "#FF6A3D", "#1A1718"], ["4", 1, "#F3ECEC", "#1A1718"],
  ["L", 0.5, "#352D2F", "#FFA8C5"], ["O", 0.5, "#FFA8C5", "#1A1718"], ["S", 0.5, "#7CC7C9", "#1A1718"],
  ["T", 0.5, "#352D2F", "#F3ECEC"], ["?", 0.42, "#FF6A3D", "#1A1718"], ["{", 0.36, "#352D2F", "#FFA8C5"],
  ["}", 0.36, "#352D2F", "#FFA8C5"], ["<", 0.36, "#F3ECEC", "#1A1718"], [">", 0.36, "#F3ECEC", "#1A1718"],
  [";", 0.3, "#7CC7C9", "#1A1718"], ["!", 0.3, "#FF6A3D", "#1A1718"],
] as const;

/** Blocks that fall, stack and can be thrown about. */
export function LostPieces({ children }: { children: ReactNode }) {
  const box = useRef<HTMLDivElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const [round, setRound] = useState(0);

  useEffect(() => {
    const host = box.current;
    if (!host) return;
    const still = matchMedia(REDUCED).matches;
    let W = host.clientWidth;
    let H = host.clientHeight;
    const unit = Math.min(W / 4.4, H * 0.3, 230);
    let held: { i: number; x: number; y: number } | null = null;
    const pattern = plus(canvas.current!, still);

    const bodies = PIECES.map(([char, scale, bg, fg], i) => {
      const s = unit * scale;
      const e = document.createElement("div");
      e.className = "body";
      e.textContent = char;
      e.style.cssText = `width:${s}px;height:${s}px;background:${bg};color:${fg};font-size:${s * 0.78}px`;
      host.append(e);
      const b = {
        e, s,
        x: W * (i < 3 ? 0.22 + i * 0.28 : 0.08 + ((i * 0.37) % 1) * 0.84),
        y: still ? H - s / 2 - (i > 2 ? unit * 1.05 : 0) : -s - i * 70,
        vx: still ? 0 : (Math.random() - 0.5) * 4,
        vy: 0,
        a: still ? 0 : (Math.random() - 0.5) * 2,
        w: still ? 0 : (Math.random() - 0.5) * 0.06,
      };
      e.onpointerdown = (v) => {
        e.setPointerCapture(v.pointerId);
        e.style.zIndex = "5";
        held = { i, x: v.clientX, y: v.clientY };
        b.vx = b.vy = 0;
      };
      e.onpointermove = (v) => {
        if (held?.i !== i) return;
        const dx = v.clientX - held.x;
        const dy = v.clientY - held.y;
        b.x += dx;
        b.y += dy;
        b.vx = b.vx * 0.5 + dx * 0.5;
        b.vy = b.vy * 0.5 + dy * 0.5;
        held = { i, x: v.clientX, y: v.clientY };
        if (still) paint();
      };
      e.onpointerup = e.onpointercancel = () => {
        held = null;
        e.style.zIndex = "";
      };
      return b;
    });

    function paint() {
      for (const b of bodies) b.e.style.transform = `translate(${b.x - b.s / 2}px,${b.y - b.s / 2}px) rotate(${b.a}rad)`;
    }

    function step() {
      bodies.forEach((b, i) => {
        if (held?.i === i) return;
        b.vy += 0.62;
        b.vx *= 0.992;
        b.x += b.vx;
        b.y += b.vy;
        b.a += b.w;
        const h = b.s / 2;
        if (b.x < h) [b.x, b.vx] = [h, Math.abs(b.vx) * 0.6];
        if (b.x > W - h) [b.x, b.vx] = [W - h, -Math.abs(b.vx) * 0.6];
        if (b.y > H - h) {
          b.y = H - h;
          b.vy = Math.abs(b.vy) < 1.6 ? 0 : -b.vy * 0.42;
          b.vx *= 0.93;
          b.w = b.w * 0.8 + (b.vx / b.s) * 0.35;
          b.a += (Math.round(b.a / (Math.PI / 2)) * (Math.PI / 2) - b.a) * 0.14;
        }
      });
      for (let pass = 0; pass < 3; pass++) {
        for (let i = 0; i < bodies.length; i++) {
          for (let j = i + 1; j < bodies.length; j++) {
            const a = bodies[i]!;
            const b = bodies[j]!;
            const dx = b.x - a.x;
            const dy = b.y - a.y;
            const d = Math.hypot(dx, dy) || 1;
            const overlap = (a.s + b.s) * 0.54 - d;
            if (overlap <= 0) continue;
            const nx = dx / d;
            const ny = dy / d;
            const wa = held?.i === i ? 0 : held?.i === j ? 1 : b.s ** 2 / (a.s ** 2 + b.s ** 2);
            const wb = 1 - wa;
            a.x -= nx * overlap * wa;
            a.y -= ny * overlap * wa;
            b.x += nx * overlap * wb;
            b.y += ny * overlap * wb;
            const v = (b.vx - a.vx) * nx + (b.vy - a.vy) * ny;
            if (v >= 0) continue;
            a.vx += nx * v * 1.35 * wa;
            a.vy += ny * v * 1.35 * wa;
            b.vx -= nx * v * 1.35 * wb;
            b.vy -= ny * v * 1.35 * wb;
          }
        }
      }
      for (const b of bodies) b.y = Math.min(b.y, H - b.s / 2);
    }

    let frame = 0, last = 0, owed = 0;
    function loop(t: number) {
      frame = requestAnimationFrame(loop);
      owed = Math.min(50, owed + (t - (last || t)));
      last = t;
      for (; owed >= 16; owed -= 16) step();
      paint();
      pattern.draw(t, 0);
    }
    if (still) {
      paint();
      pattern.draw(0, 0);
    } else frame = requestAnimationFrame(loop);

    const resized = () => {
      W = host.clientWidth;
      H = host.clientHeight;
      for (const b of bodies) [b.x, b.y] = [Math.min(b.x, W - b.s / 2), Math.min(b.y, H - b.s / 2)];
      paint();
    };
    addEventListener("resize", resized);
    return () => {
      cancelAnimationFrame(frame);
      pattern.stop();
      removeEventListener("resize", resized);
      bodies.forEach((b) => b.e.remove());
    };
  }, [round]);

  return (
    <main id="main" className="nf">
      <canvas ref={canvas} id="plus" aria-hidden="true" />
      <div ref={box} className="absolute inset-0" aria-hidden="true" />
      <div className="msg">
        <div className="wrap">
          {children}
          <button type="button" className="btn ml-3 max-[420px]:mt-3 max-[420px]:ml-0" onClick={() => setRound(round + 1)}>
            Throw them again
          </button>
        </div>
      </div>
    </main>
  );
}
