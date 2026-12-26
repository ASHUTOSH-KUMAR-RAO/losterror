import { clamp, font } from "./util";

const WORDS = ["finish_reason: length", "half an answer", "429 rate limit", "stream closed", "timeout", "except: pass", "empty reply", "overloaded", "error dropped", "null content", "retry failed", "no fallback"];
const SPOTS = [[0.04, 0.06], [0.3, 0.045], [0.56, 0.07], [0.8, 0.05], [0.74, 0.2], [0.86, 0.33], [0.72, 0.45], [0.84, 0.58], [0.7, 0.7], [0.86, 0.82], [0.05, 0.94], [0.32, 0.955], [0.58, 0.93], [0.8, 0.95], [0.02, 0.14], [0.5, 0.15], [0.03, 0.86], [0.55, 0.85]] as const;
type Box = { l: number; r: number; t: number; b: number };

/** The hero's field of eyes. Call `step` once a frame. */
export function eyes(host: HTMLElement, still: boolean) {
  const c = host.querySelector("canvas")!;
  const g = c.getContext("2d")!;
  const text = host.querySelector<HTMLElement>(".in")!;
  const big = host.querySelector<SVGElement>(".big")!;
  let W = 0, H = 0, x = 0, y = 0, tx = 0, ty = 0, on = false, visible = true, mono = "";
  let quiet: Box = { l: 0, r: 0, t: 0, b: 0 };
  let words: { s: string; m: number; X: number; Y: number }[] = [];

  function size() {
    const d = Math.min(devicePixelRatio || 1, 1.5);
    const r = host.getBoundingClientRect();
    W = r.width;
    H = r.height;
    c.width = W * d;
    c.height = H * d;
    g.setTransform(d, 0, 0, d, 0, 0);
    const kids = [...text.children].map((e) => e.getBoundingClientRect());
    quiet = {
      l: Math.min(...kids.map((k) => k.left)) - r.left - 16,
      r: Math.max(...kids.map((k) => k.right)) - r.left + 10,
      t: Math.min(...kids.map((k) => k.top)) - r.top - 18,
      b: Math.max(...kids.map((k) => k.bottom)) - r.top + 18,
    };
    mono = `500 13px ${font("--f-mono")}`;
    g.font = mono;
    const bb = big.getBoundingClientRect();
    const eye = { l: bb.left - r.left - 10, r: bb.right - r.left + 10, t: bb.top - r.top - 20, b: bb.bottom - r.top + 20 };
    words = [];
    SPOTS.forEach(([a, b], i) => {
      const s = WORDS[i % WORDS.length]!;
      const m = g.measureText(s).width;
      const X = Math.min(a * W, W - m - 18) + 4;
      const Y = b * H;
      if (X < quiet.r && X + m > quiet.l && Y + 16 > quiet.t && Y - 16 < quiet.b) return;
      if (X < eye.r && X + m > eye.l && Y > eye.t && Y < eye.b) return;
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
    g.clearRect(0, 0, W, H);
    g.lineCap = g.lineJoin = "round";
    // Shut eyes look nearly alike, so they are stroked together in a few shades.
    const shut = Array.from({ length: 8 }, () => new Path2D());
    for (let j = S / 2; j < H + S / 2; j += S) {
      for (let i = S / 2; i < W + S / 2; i += S) {
        const d = Math.hypot(i - x, j - y) / R;
        const n = d >= 1 ? 0 : (1 - d * d) ** 2;
        const v = Math.sin(i * 0.009 + j * 0.012 + t * 0.0009) * 0.5 + 0.5;
        const open = Math.min(1, n * 1.9);
        const dim = i > quiet.l && i < quiet.r && j > quiet.t && j < quiet.b;
        const l = S * 0.27 + n * 3;
        const h = S * 0.28 * open;
        if (!n) {
          const lid = shut[(dim ? 4 : 0) + Math.min(3, Math.floor(v * 4))]!;
          lid.moveTo(i - l, j);
          lid.quadraticCurveTo(i, j + S * 0.16, i + l, j);
          continue;
        }
        g.globalAlpha = (0.2 + v * 0.14 + n * 0.62) * (dim ? 0.3 : 1);
        g.strokeStyle = g.fillStyle = open > 0.05 ? "#FFA8C5" : "#ADA2A4";
        g.lineWidth = 1.5 + n;
        g.beginPath();
        g.moveTo(i - l, j);
        g.quadraticCurveTo(i, j + Math.max(S * 0.16, h), i + l, j);
        if (h > 1) g.quadraticCurveTo(i, j - h, i - l, j);
        g.stroke();
        if (h > 2) {
          let best = 32000, ax = x - i, ay = y - j;
          for (const w of words) {
            const dx = clamp(i, w.X, w.X + w.m) - i;
            const dy = w.Y - j;
            if (dx * dx + dy * dy < best) [best, ax, ay] = [dx * dx + dy * dy, dx, dy];
          }
          const z = Math.hypot(ax, ay) || 1;
          g.beginPath();
          g.arc(i + (ax / z) * S * 0.1, j + (ay / z) * S * 0.05, h * 0.36, 0, 6.283);
          g.fill();
        }
      }
    }
    g.strokeStyle = "#ADA2A4";
    g.lineWidth = 1.5;
    shut.forEach((lids, i) => {
      g.globalAlpha = (0.2 + ((i % 4) + 0.5) * 0.035) * (i > 3 ? 0.3 : 1);
      g.stroke(lids);
    });
    g.font = mono;
    g.textBaseline = "middle";
    for (const w of words) {
      const d = Math.hypot(clamp(x, w.X, w.X + w.m) - x, w.Y - y) / R;
      const n = d >= 1 ? 0 : (1 - d * d) ** 2;
      if (n < 0.02) continue;
      g.globalAlpha = Math.min(1, n * 1.7);
      g.fillStyle = "#FF6A3D";
      g.fillRect(w.X - 9, w.Y - 15, w.m + 18, 30);
      g.fillStyle = "#1A1718";
      g.fillText(w.s, w.X, w.Y + 1);
    }
    g.globalAlpha = 1;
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

  return {
    step(t: number) {
      if (!visible || still) return;
      if (!on) {
        tx = W * (0.5 + 0.42 * Math.sin(t * 0.00036));
        ty = H * (0.5 + 0.44 * Math.sin(t * 0.00055 + 1));
      }
      x += (tx - x) * 0.17;
      y += (ty - y) * 0.17;
      draw(t);
    },
    stop() {
      seen.disconnect();
      resized.disconnect();
    },
  };
}
