import { $, $$, at, E, font, mix } from "./util";

const CAPTIONS = [
  [0, "Someone asks your app how to cancel their plan."],
  [0.13, "The question reaches your server."],
  [0.26, "The model hits its token limit and stops mid-answer."],
  [0.39, "Your server never asks why. The reason is lost."],
  [0.55, "So half an answer sits there, looking complete."],
  [0.66, "LostError reads the code and points at that loop."],
  [0.82, "Three added lines, and the user is told it was cut off."],
] as const;
export const STORY = CAPTIONS.map(([, text]) => text).join(" ");

const LAYOUTS = {
  wide: { view: "0 0 1120 400", chat: [10, 40, 330, 300], server: [730, 40, 380, 300], a: [340, 215], b: [730, 215], m: [535, 215], eye: [535, 62], beam: "M513 72H557L660 372H410Z", fall: 1 },
  tall: { view: "0 0 360 600", chat: [10, 4, 340, 218], server: [10, 322, 340, 274], a: [225, 222], b: [225, 322], m: [225, 272], eye: [70, 272], beam: "M82 254V290L330 320V224Z", fall: 0.32 },
} as const;
/* The pieces the reason breaks into: place, offset when broken, spin. */
const BITS = [0, 1].flatMap((j) => [0, 1, 2, 3, 4].map((i) => [i * 20 - 50, j * 25 - 25, (i - 2) * 30 + (j ? 12 : -9), 80 + ((i * 37 + j * 23) % 60), (i - 2) * 48 + j * 35] as const));

/** A line of code for a phone: indents halved, broken at a space or before a dot. */
function wrap(line: string) {
  const pad = (line.length - line.trimStart().length) / 2;
  const rows: string[] = [];
  let row = " ".repeat(pad);
  for (const part of line.trim().split(/(?<= )|(?=\.[a-z_])/)) {
    if (row.trim() && (row + part).trimEnd().length > 36) {
      rows.push(row.trimEnd());
      row = " ".repeat(pad + 2);
    }
    row += part;
  }
  return [...rows, row];
}

/** The pinned diagram. `draw` takes scroll progress from 0 to 1. */
export function story(broken: string[], fixed: string[]) {
  const svg = $<SVGSVGElement>("#scene");
  const caption = $("#cap");
  const bar = $("#bar");
  const added = fixed.filter((line) => !broken.includes(line));
  const narrow = matchMedia("(max-width: 860px)");
  let layout: (typeof LAYOUTS)[keyof typeof LAYOUTS] = LAYOUTS.wide;
  let T: Record<string, SVGElement> = {};
  let bits: SVGElement[] = [];
  let words: SVGElement[] = [];
  let code: SVGElement[] = [];
  let last = -1;
  let shown = -1;

  const escape = (s: string) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;");

  function build() {
    layout = narrow.matches ? LAYOUTS.tall : LAYOUTS.wide;
    const [cx, cy, cw, ch] = layout.chat;
    const [sx, sy, sw, sh] = layout.server;
    const [ax, ay] = layout.a;
    const [bx, by] = layout.b;
    const mono = font("--f-mono");
    const text = (x: number, y: number, size: number, fill: string, s: string, extra = "") =>
      `<text x="${x}" y="${y}" font-size="${size}" fill="${fill}" ${extra}>${escape(s)}</text>`;
    const answer = ["To cancel your plan, open", "Settings, choose Billing,", "and then"];
    let word = 0;
    const reply = answer
      .map((line, row) => `<text x="${cx + 18}" y="${cy + 126 + row * 23}" font-size="18" fill="#1A1718">${line.split(" ").map((w) => `<tspan data-word="${word++}">${w} </tspan>`).join("")}</text>`)
      .join("");
    // Fixed lines in file order; the added ones stay hidden until the fix.
    const tall = layout === LAYOUTS.tall;
    const source = fixed
      .map((line) => {
        const rows = tall ? wrap(line) : [line];
        const texts = rows.map((row) => `<text x="${sx + 16}" font-size="10.5" fill="#CDC2C4" xml:space="preserve" style="font-stretch:75%" font-family="${mono.replace(/"/g, "'")}">${escape(row)}</text>`);
        return `<g data-line><rect x="${sx + 8}" width="${sw - 16}" height="${rows.length * 19}" opacity="0"/>${texts.join("")}</g>`;
      })
      .join("");
    svg.setAttribute("viewBox", layout.view);
    svg.innerHTML = `<path d="M${ax} ${ay}L${bx} ${by}" stroke="#5A4F52" stroke-width="4" stroke-dasharray="4 13" stroke-linecap="round"/><path id="bm" d="${layout.beam}" fill="#FFA8C5"/>
<rect x="${cx}" y="${cy}" width="${cw}" height="${ch}" rx="8" fill="#F3ECEC"/><path d="M${cx} ${cy + 44}h${cw}" stroke="#D3C6C9" stroke-width="1.5"/>${text(cx + 18, cy + 29, 17, "#1A1718", "What the user sees", 'font-weight="700"')}
<g id="qq"><rect x="${cx + cw - 232}" y="${cy + 56}" width="214" height="40" rx="5" fill="#1A1718"/>${text(cx + cw - 125, cy + 82, 16, "#F3ECEC", "How do I cancel my plan?", 'text-anchor="middle"')}</g>
<g id="an">${reply}</g>
<g id="ok"><rect x="${cx + 18}" y="${cy + 184}" width="238" height="28" rx="3" fill="#7CC7C9"/>${text(cx + 28, cy + 203, 15, "#1A1718", "[cut off at the token limit]", 'font-weight="700"')}</g>
<g id="sv"><rect x="${sx}" y="${sy}" width="${sw}" height="${sh}" rx="8" fill="#252021" stroke="#6B5F62" stroke-width="1.5"/><path d="M${sx} ${sy + 44}h${sw}" stroke="#6B5F62" stroke-width="1.5"/>${text(sx + 18, sy + 29, 17, "#F3ECEC", "Your server, app.py", 'font-weight="700"')}${source}</g>
<circle id="pk" r="11" fill="#FFA8C5"/><g id="bl">${BITS.map(() => '<rect width="20.6" height="25.6" fill="#FF6A3D"/>').join("")}</g><text id="tx" font-size="23" font-weight="600" fill="#1A1718" text-anchor="middle" font-family="${mono.replace(/"/g, "'")}">length</text>
<path id="ey" fill="#1A1718" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/><circle id="pu" fill="#FFA8C5"/>`;
    T = Object.fromEntries(["bm", "qq", "an", "ok", "sv", "pk", "tx", "ey", "pu"].map((id) => [id, $<SVGElement>(`#${id}`, svg)]));
    bits = $$<SVGElement>("#bl rect", svg);
    words = $$<SVGElement>("[data-word]", svg);
    code = $$<SVGElement>("[data-line]", svg);
    // Set the code as large as the longest real line allows.
    const texts = $$<SVGTextElement>("[data-line] text", svg);
    const widest = Math.max(...texts.map((t) => t.getComputedTextLength()));
    const size = Math.min(tall ? 14.5 : 13, (10.5 * (sw - 28)) / widest);
    texts.forEach((t) => t.setAttribute("font-size", size.toFixed(2)));
    last = -1;
  }

  function draw(p: number) {
    if (Math.abs(p - last) < 0.0002) return;
    last = p;
    const [ax, ay] = layout.a;
    const [bx, by] = layout.b;
    const [mx, my] = layout.m;
    const [, sy] = layout.server;
    const q = E(p, 0.005, 0.07);
    at(T.qq!, { opacity: q, transform: `translate(0 ${(1 - q) * 18})` });
    const g = E(p, 0.14, 0.25);
    at(T.pk!, { cx: mix(ax, bx, g), cy: mix(ay, by, g), opacity: p > 0.137 && p < 0.253 ? 1 : 0 });
    // The answer streams in, then stops where the model stopped.
    const said = E(p, 0.16, 0.3) * words.length;
    words.forEach((w, i) => w.setAttribute("opacity", i < said - 0.01 ? "1" : "0"));
    const done = E(p, 0.9, 0.95);
    at(T.ok!, { opacity: done, transform: `translate(0 ${(1 - done) * 18})` });
    const shake = p > 0.26 && p < 0.33 ? Math.sin(p * 760) * 6 * (1 - (p - 0.26) / 0.07) : 0;
    at(T.sv!, { transform: `translate(${shake} 0)` });

    const found = E(p, 0.71, 0.76) * (1 - E(p, 0.83, 0.87));
    const fix = E(p, 0.77, 0.82);
    // Rows above each line: all of them, and those there before the fix.
    let all = 0;
    let old = 0;
    code.forEach((line, i) => {
      const isNew = added.includes(fixed[i]!);
      const flagged = fixed[i]!.includes("async for");
      const [box, ...texts] = [...line.children] as SVGElement[];
      const y = sy + 66 + (isNew ? all : old + (all - old) * fix) * 19;
      all += texts.length;
      if (!isNew) old += texts.length;
      at(box!, { y: y - 13, fill: isNew ? "#7CC7C9" : "#FF6A3D", opacity: isNew ? fix : flagged ? found : 0 });
      texts.forEach((text, k) => at(text, { y: y + k * 19, fill: (isNew && fix > 0.5) || (flagged && found > 0.5) ? "#1A1718" : "#CDC2C4", opacity: isNew ? fix : 1 }));
    });

    const tall = layout === LAYOUTS.tall;
    const ox = tall ? 0 : 78;
    const oy = tall ? -24 : 0;
    const a1 = E(p, 0.39, 0.48);
    const a2 = E(p, 0.825, 0.905);
    const born = E(p, 0.26, 0.31);
    const X = mix(mix(bx - (tall ? 0 : -ox), mx, a1), ax - (tall ? 0 : 62), a2);
    const Y = mix(mix(by - oy, my, a1), ay - (tall ? 30 : 0), a2);
    const apart = E(p, 0.48, 0.56) * (1 - E(p, 0.72, 0.8));
    const held = 1 - E(p, 0.885, 0.915);
    const alpha = (1 - 0.86 * E(p, 0.52, 0.6) * (1 - E(p, 0.68, 0.74))) * born * held;
    bits.forEach((r, i) => {
      const [a, b, u, v, w] = BITS[i]!;
      const k = 0.4 + 0.6 * born;
      at(r, { transform: `translate(${X + a * k + u * apart} ${Y + b * k + v * apart * layout.fall}) rotate(${w * apart} 10 12) scale(${k})`, opacity: alpha });
    });
    at(T.tx!, { x: X, y: Y + 8, opacity: Math.max(0, 1 - apart * 5) * born * held });
    const o = E(p, 0.64, 0.71);
    const [ex, ey] = layout.eye;
    const s = tall ? 0.9 : 1.1;
    const l = 54 * s;
    at(T.ey!, { d: `M${ex - l} ${ey}Q${ex} ${ey + (20 + o * 26) * s} ${ex + l} ${ey}Q${ex} ${ey + (20 - o * 66) * s} ${ex - l} ${ey}Z`, stroke: o > 0.05 ? "#FFA8C5" : "#6B5F62" });
    const look = E(p, 0.82, 0.9);
    at(T.pu!, { r: 14 * s * o, cx: ex + (tall ? 14 : mix(0, -16, look)), cy: ey + (tall ? mix(0, -8, look) : 4) });
    at(T.bm!, { opacity: 0.17 * E(p, 0.68, 0.73) * (1 - E(p, 0.81, 0.86)) });

    let c = 0;
    CAPTIONS.forEach(([from], i) => {
      if (p >= from) c = i;
    });
    if (c !== shown) {
      shown = c;
      caption.textContent = CAPTIONS[c]![1];
      caption.classList.remove("sw");
      void caption.offsetWidth;
      caption.classList.add("sw");
    }
    bar.style.transform = `scaleX(${p})`;
  }

  const rebuild = () => {
    const p = Math.max(0, last);
    build();
    draw(p);
  };
  narrow.addEventListener("change", rebuild);
  build();
  void document.fonts.ready.then(rebuild);
  return { draw, stop: () => narrow.removeEventListener("change", rebuild) };
}
