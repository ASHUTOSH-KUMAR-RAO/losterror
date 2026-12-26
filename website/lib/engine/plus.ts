/** The plus pattern: one layer behind every section, drifting at the footer. */
export function plus(canvas: HTMLCanvasElement, still: boolean) {
  const g = canvas.getContext("2d")!;
  let W = 0, H = 0, x = -999, y = -999, tx = -999, ty = -999, drift = 0, speed = 0, last = 0;
  const size = () => {
    const d = Math.min(devicePixelRatio || 1, 1.5);
    W = innerWidth;
    H = innerHeight;
    canvas.width = W * d;
    canvas.height = H * d;
    g.setTransform(d, 0, 0, d, 0, 0);
  };
  const move = (e: PointerEvent) => {
    tx = e.clientX;
    ty = e.clientY;
    if (x < -900) [x, y] = [tx, ty];
  };
  size();
  addEventListener("resize", size);
  addEventListener("pointermove", move, { passive: true });

  return {
    /** `near` is how close the footer's word is, from 0 to 1. */
    draw(t: number, near: number) {
      const S = W < 700 ? 38 : 46;
      const R = W < 700 ? 120 : 190;
      const dt = Math.min(50, t - (last || t));
      last = t;
      speed += ((still ? 0 : near) - speed) * 0.1;
      drift += dt * 0.045 * speed;
      x += (tx - x) * 0.22;
      y += (ty - y) * 0.22;
      g.clearRect(0, 0, W, H);
      g.lineCap = "butt";
      const ox = ((drift % S) + S) % S;
      const oy = ((((still ? 0 : -scrollY) - drift * 0.6) % S) + S) % S;
      const close: [number, number, number][] = [];
      g.strokeStyle = "#ADA2A4";
      g.lineWidth = 1.5;
      const shades = [new Path2D(), new Path2D(), new Path2D()];
      for (let j = oy - S / 2; j < H + S / 2; j += S) {
        for (let i = ox - S / 2; i < W + S / 2; i += S) {
          const v = still ? 1 : Math.floor((Math.sin(i * 0.008 + j * 0.011 + t * 0.0009) * 0.5 + 0.5) * 2.99);
          const d = Math.hypot(i - x, j - y);
          if (d < R) {
            close.push([i, j, 1 - d / R]);
            continue;
          }
          const path = shades[v]!;
          path.moveTo(i - 4, j);
          path.lineTo(i + 4, j);
          path.moveTo(i, j - 4);
          path.lineTo(i, j + 4);
        }
      }
      shades.forEach((path, b) => {
        g.globalAlpha = 0.24 + b * 0.085 + speed * 0.08;
        g.stroke(path);
      });
      g.strokeStyle = "#FFA8C5";
      for (const [i, j, n] of close) {
        const l = 4 + n * 5;
        const a = n * 1.57;
        const c = Math.cos(a) * l;
        const s = Math.sin(a) * l;
        g.globalAlpha = 0.2 + n * 0.6;
        g.lineWidth = 1.3 + n * 1.2;
        g.beginPath();
        g.moveTo(i - c, j - s);
        g.lineTo(i + c, j + s);
        g.moveTo(i + s, j - c);
        g.lineTo(i - s, j + c);
        g.stroke();
      }
      g.globalAlpha = 1;
    },
    stop() {
      removeEventListener("resize", size);
      removeEventListener("pointermove", move);
    },
  };
}
