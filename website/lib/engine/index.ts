import type { gsap as Gsap } from "gsap";
import type { ScrollTrigger as Trigger } from "gsap/ScrollTrigger";
import { eyes } from "./eyes";
import { plus } from "./plus";
import { story } from "./story";
import { $, $$, at, clamp, E, mix } from "./util";

/** Every scroll scene, driven by one loop. Returns how to take it down. */
export function scenes(gsap: typeof Gsap, ScrollTrigger: typeof Trigger, data: { broken: string[]; fixed: string[] }) {
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const cleanup: (() => void)[] = [];
  const listen = (name: string, handler: (e: Event) => void, target: EventTarget = window) => {
    target.addEventListener(name, handler, { passive: true });
    cleanup.push(() => target.removeEventListener(name, handler));
  };

  /* Smoothing toward each scroll value, as in the design. */
  const smooth: Record<string, number> = {};
  let settling = false;
  const ease = (key: string, goal: number, f = 0.12) => {
    const now = smooth[key];
    if (now === undefined || still || Math.abs(goal - now) < 0.0005) return (smooth[key] = goal);
    settling = true;
    return (smooth[key] = now + (goal - now) * f);
  };
  /** Progress of a pinned section: 0 as it sticks, 1 as it lets go. */
  const pinned = (trigger: Element, sticky: Element) => {
    const isSticky = () => getComputedStyle(sticky).position === "sticky";
    const st = ScrollTrigger.create({
      trigger,
      start: () => (isSticky() ? "top 69px" : "top 40%"),
      end: () => (isSticky() ? "bottom bottom" : "bottom 20%"),
    });
    cleanup.push(() => st.kill());
    return () => st.progress;
  };
  const near = (e: Element, vh: number) => {
    const r = e.getBoundingClientRect();
    return r.top < vh * 1.2 && r.bottom > -100;
  };

  const hero = $("#hero");
  const stage = $("#hs");
  const storySection = $("#story");
  const fix = $("#fix");
  const ba = $("#ba");
  const run = $("#run");
  const privacy = $("#privacy");
  const prw = $("#prw");
  const end = $("#end");
  const word = $("#word");

  const field = eyes(stage, still);
  const pattern = plus($<HTMLCanvasElement>("#plus"), still);
  const diagram = story(data.broken, data.fixed);
  cleanup.push(field.stop, pattern.stop, diagram.stop);

  /* Headings rise into place as they arrive. */
  document.documentElement.classList.add("js");
  const seen = new IntersectionObserver(
    (entries) =>
      entries.forEach((e) => {
        if (!e.isIntersecting) return;
        e.target.classList.remove("wait");
        seen.unobserve(e.target);
      }),
    { threshold: 0.2 },
  );
  $$(".rv").forEach((e) => {
    if (e.getBoundingClientRect().top > innerHeight) e.classList.add("wait");
    seen.observe(e);
  });
  cleanup.push(() => seen.disconnect());

  /* The hero: the orange block becomes the screen, then leaves. */
  const big = $<SVGSVGElement>("#big");
  const pupil = $<SVGGElement>("#pup");
  const block = $<SVGRectElement>("#pr0");
  const flood = $("#flood");
  const copy = $(".in", stage);
  const canvas = $<HTMLCanvasElement>("canvas", stage);
  let mx = 0, my = 0, ex = 0, ey = 0;
  listen("pointermove", (event) => {
    const e = event as PointerEvent;
    const r = big.getBoundingClientRect();
    mx = clamp((e.clientX - r.left - r.width / 2) / (innerWidth * 0.5), -1, 1);
    my = clamp((e.clientY - r.top - r.height / 2) / (innerHeight * 0.5), -1, 1);
  });
  function drawHero(p: number) {
    ex += (mx - ex) * 0.08;
    ey += (my - ey) * 0.08;
    if (Math.abs(mx - ex) + Math.abs(my - ey) > 0.01) settling = true;
    const k = E(p, 0.05, 0.44);
    const out = E(p, 0.75, 0.92);
    const c = E(p, 0.02, 0.2);
    const full = p > 0.45;
    pupil.setAttribute("transform", `translate(${ex * 5 * (1 - k)} ${ey * 6 * (1 - k)})`);
    at($<SVGPathElement>("#cl"), { transform: `translate(${-150 * k} 0)` });
    at($<SVGPathElement>("#cr"), { transform: `translate(${110 * k} 0)` });
    copy.style.opacity = String(1 - c);
    copy.style.transform = c ? `translateX(${-90 * c}px)` : "";
    copy.style.visibility = c > 0.98 ? "hidden" : "";
    stage.style.background = full ? "transparent" : "";
    canvas.style.visibility = big.style.visibility = full ? "hidden" : "";
    if (p < 0.03 || out >= 1) {
      flood.style.visibility = "hidden";
      return;
    }
    flood.style.visibility = "visible";
    const h = stage.getBoundingClientRect();
    const line = flood.firstElementChild as HTMLElement;
    if (!full) {
      const r = block.getBoundingClientRect();
      const g = 1 - k;
      flood.style.clipPath = `inset(${Math.max(0, (r.top - h.top) * g)}px ${Math.max(0, (h.right - r.right) * g)}px ${Math.max(0, (h.bottom - r.bottom) * g)}px ${Math.max(0, (r.left - h.left) * g)}px)`;
      line.style.transform = "";
    } else {
      line.style.transform = `scale(${1 - out})`;
      flood.style.clipPath = `inset(${h.height * 0.5 * out}px ${h.width * 0.5 * out}px)`;
    }
    ([...line.children] as HTMLElement[]).forEach((s, i) => {
      const t = E(p, 0.36 + i * 0.07, 0.52 + i * 0.07);
      s.style.opacity = String(t);
      s.style.transform = `translateY(${(1 - t) * 60}px) rotate(${(1 - t) * (i ? -5 : 5)}deg)`;
    });
  }
  const code = ["length", "429", "null", "529", "oops"];
  let shown = 0, progress = 0;
  if (!still) {
    const timer = setInterval(() => {
      const t = document.querySelector<SVGTextElement>("#pt");
      if (!t || progress > 0.1 || document.hidden) return;
      t.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 160, fill: "both" }).onfinish = () => {
        shown = (shown + 1) % code.length;
        t.textContent = code[shown]!;
        t.style.fontSize = code[shown] === "length" ? "5.2px" : "8.2px";
        t.animate([{ opacity: 0, transform: "translateY(5px)" }, { opacity: 1, transform: "none" }], { duration: 320, easing: "cubic-bezier(.2,.8,.2,1)", fill: "both" });
      };
    }, 1900);
    cleanup.push(() => clearInterval(timer));
  }

  /* Scenes melt into each other: the old one lifts away as the next rises. */
  const SCENES = [[storySection, $(".stage .wrap")], [fix, $("#fix .wrap")], [privacy, $(".ps")], [$("#action"), $(".act")]] as const;
  let overlaps: boolean[] = [];
  const measure = () => (overlaps = SCENES.map(([e]) => parseFloat(getComputedStyle(e).marginTop) < -50));
  measure();
  listen("resize", measure);
  function melt(vh: number) {
    SCENES.forEach(([section, inner], i) => {
      const q = section.getBoundingClientRect();
      if (q.top > vh * 1.2 || q.bottom < -vh * 0.2) return;
      let o = 1, y = 0;
      if (overlaps[i]) {
        const k = clamp((q.top - 69) / (vh * 0.2));
        o = 1 - k;
        y = -k * vh * 0.12;
      }
      if (overlaps[i + 1] && i !== 1) {
        const k = clamp((vh * 0.34 - (q.bottom - vh)) / (vh * 0.2));
        if (k > 0) {
          o = 1 - k;
          y = -k * vh * 0.1;
        }
      }
      inner.style.opacity = String(o);
      inner.style.visibility = o <= 0.001 ? "hidden" : "";
      inner.style.translate = y ? `0 ${y}px` : "";
    });
  }

  /* The laptop. */
  const lap = $("#lap");
  const screen = $("#scrn");
  const rows = [...$("#fl").children];
  const points = [...$("#pl").children];
  const chips = $("#chips");
  const lines = $$<SVGLineElement>("line", chips);
  const files = $$("i", chips);
  /* Where each flying file lands, as a share of the screen. */
  const spots = [[0.1, 0.2], [0.9, 0.24], [0.07, 0.47], [0.93, 0.52], [0.14, 0.74], [0.86, 0.78], [0.24, 0.32], [0.78, 0.36], [0.2, 0.6], [0.8, 0.64]] as const;
  function fit() {
    const ps = $(".ps");
    const wrap = $("#stg");
    const style = getComputedStyle(wrap);
    const gap = parseFloat(style.rowGap) || 0;
    const width = wrap.clientWidth - parseFloat(style.paddingLeft) * 2;
    const room = (still ? innerHeight : ps.clientHeight) - 28 - (wrap.firstElementChild as HTMLElement).offsetHeight - $("#pl").offsetHeight - 2 * gap;
    lap.style.setProperty("--fit", `${Math.max(150, Math.min(Math.min(width, ps.clientWidth * 0.76), room / 1.02))}px`);
  }
  fit();
  listen("resize", fit);
  void document.fonts.ready.then(fit);
  function laptop(p: number, t: number) {
    const L = lap.style;
    const f = E(p, 0.82, 0.95);
    const o = E(p, 0.03, 0.27) * (1 - f);
    L.setProperty("--o", o.toFixed(4));
    L.setProperty("--ry", `${(-48 * (1 - E(p, 0.03, 0.32)) + 46 * f + (still ? 0 : Math.sin(t * 0.0007) * 2.4)).toFixed(3)}deg`);
    const s = clamp((p - 0.62) / 0.15);
    const beam = $("#beam");
    beam.style.transform = `translateY(${s * screen.clientHeight}px)`;
    beam.style.opacity = s > 0 && s < 1 ? "1" : "0";
    rows.forEach((r, i) => r.classList.toggle("ok", s > (i + 1.6) / (rows.length + 2.2)));
    $("#cd").classList.toggle("on", s > 0.36);
    $("#res").classList.toggle("on", p > 0.78);
    const n = p > 0.73 ? 2 : p > 0.6 ? 1 : p > 0.42 ? 0 : -1;
    points.forEach((l, i) => {
      l.classList.toggle("on", still || i <= n);
      l.classList.toggle("cur", i === n);
    });
    if (p < 0.26 || p > 0.66) {
      chips.style.visibility = "hidden";
      return;
    }
    chips.style.visibility = "visible";
    const W = chips.clientWidth;
    const H = chips.clientHeight;
    const b = chips.getBoundingClientRect();
    const q = screen.getBoundingClientRect();
    const cx = q.left - b.left + q.width / 2;
    const cy = q.top - b.top + q.height / 2;
    files.forEach((chip, i) => {
      const [sx, sy] = spots[i]!;
      const a = E(p, 0.27 + i * 0.007, 0.39 + i * 0.007);
      const d = clamp((p - 0.47 - i * 0.009) / 0.075);
      const k = a * (1 - d * d * d);
      const w = chip.offsetWidth;
      const bob = still ? 0 : Math.sin(t * 0.0014 + i * 1.7) * 8 * k;
      const shake = d > 0 && d < 1 ? Math.sin(d * 40) * 3 * (1 - d) : 0;
      const X = mix(cx, clamp(sx * W, w / 2 + 8, W - w / 2 - 8), k) + shake;
      const Y = mix(cy, (W < 700 ? 0.36 + sy * 0.46 : sy) * H, k) - Math.sin(k * 3.14) * 46 + bob;
      const z = 0.25 + 0.75 * k;
      chip.style.opacity = String(clamp(k * 5));
      chip.style.transform = `translate(${X - w / 2}px,${Y - 18}px) rotate(${(i % 2 ? 1 : -1) * (1 - k) * 50 + (i % 2 ? 5 : -5) * k}deg) scale(${z})`;
      at(lines[i]!, { x1: cx, y1: cy, x2: X, y2: Y, "stroke-opacity": 0.55 * E(p, 0.43, 0.47) * clamp(k * 5) });
    });
  }

  /* The pull request: tilts in, blocks, then the fix knocks it apart. */
  const pr = $("#pr");
  const pieces = $$(".fal", pr);
  let state = -1;
  function pull(p: number, k: number) {
    pr.style.setProperty("--k", E(k, 0.05, 1).toFixed(4));
    const vh = innerHeight;
    pieces.forEach((e, i) => {
      const s = 0.4 + i * (0.43 / pieces.length);
      const q = clamp((p - s) / 0.15);
      const d = i % 2 ? 1 : -1;
      e.classList.toggle("go", q > 0);
      e.style.translate = q ? `${d * q * (26 + ((i * 7) % 40))}px ${q * q * vh * 1.02}px` : "";
      e.style.rotate = q ? `${d * (Math.min(1, q * 4) * 4 + q * (14 + ((i * 5) % 22)))}deg` : "";
      e.style.visibility = q >= 1 ? "hidden" : "";
    });
    $("#cmt").style.borderColor = p > 0.8 ? "transparent" : "";
    const c = E(p, 0.9, 0.97);
    const clear = $("#clr");
    clear.style.opacity = String(c);
    // Hidden outright, or Chromium can leave a stray strip under the card.
    clear.style.visibility = c > 0 ? "visible" : "hidden";
    clear.style.transform = `translateY(${(1 - c) * 26}px)`;
    const n = p > 0.17 ? 2 : p > 0.08 ? 1 : 0;
    if (n === state) return;
    state = n;
    pr.classList.toggle("s1", n > 0);
    pr.classList.toggle("s2", n > 1);
    $("#chk").textContent = n ? $("#chk").dataset.found! : "LostError is scanning...";
    $("#mrg").textContent = n ? "Merging is blocked" : "Merge pull request";
  }

  /* Positions change when fonts arrive or a question opens. */
  let changed = 3;
  let refresh = 0;
  const resized = new ResizeObserver(() => {
    changed = 3;
    clearTimeout(refresh);
    refresh = window.setTimeout(() => ScrollTrigger.refresh(), 150);
  });
  resized.observe(document.body);
  cleanup.push(() => {
    resized.disconnect();
    clearTimeout(refresh);
  });

  const heroAt = pinned(hero, stage);
  const storyAt = pinned(storySection, $(".stage"));
  const fixAt = pinned(fix, $("#fix > .wrap"));
  const lapAt = pinned(privacy, $(".ps"));
  const pullAt = pinned(prw, $(".prs"));
  const cards = $$(".card");
  const running = [...run.children] as HTMLElement[];
  const letters = [...word.children] as HTMLElement[];
  const hand = $("#hand");

  if (still) {
    // No pinning and no smoothing: draw each scene finished, once.
    diagram.draw(1);
    laptop(0.8, 0);
    pull(0.3, 1);
    ba.dispatchEvent(new CustomEvent("sweep", { detail: 50 }));
    const rest = () => pattern.draw(0, 0);
    rest();
    listen("scroll", rest);
    listen("pointermove", rest);
    return () => cleanup.forEach((f) => f());
  }

  // Layout is read only when something could have moved. The ambient drift of
  // the eyes and the pattern starts with the reader, or once loading is over.
  let calm = performance.now() + 4000;
  const touch = () => (changed = 3);
  const wake = () => {
    calm = 0;
    touch();
  };
  ["scroll", "resize"].forEach((name) => listen(name, touch));
  ["pointermove", "pointerdown", "keydown", "wheel", "touchstart"].forEach((name) => listen(name, wake));
  listen("click", touch);
  listen("transitionend", touch, document);
  listen("animationend", touch, document);
  void document.fonts.ready.then(touch);
  let count = 0;
  let covering = true;
  let swaying = false;
  let nearness = 0;

  function frame() {
    const t = performance.now();
    count++;
    const moved = changed > 0 || settling;
    if (changed > 0) changed--;
    if (moved) scroll(t);
    else if (swaying && t > calm) laptop(smooth.l!, t);
    if (t < calm) return;
    // Every other frame is enough for the slow sway of the eyes and pattern.
    if (count % 2) field.step(t);
    else if (!covering) pattern.draw(t, nearness);
  }

  function scroll(t: number) {
    settling = false;
    const vh = innerHeight;
    melt(vh);
    const top = hero.getBoundingClientRect();
    if (top.bottom > 0) {
      progress = ease("h", heroAt(), 0.14);
      drawHero(progress);
    }
    if (near(storySection, vh)) diagram.draw(Math.min(1, ease("s", storyAt(), 0.14) * 1.1));

    if (near(fix, vh)) {
      const tallPin = fix.offsetHeight > vh * 1.9;
      const r = ba.getBoundingClientRect();
      const g = tallPin ? fixAt() : clamp((0.72 - r.top / vh) / 0.6);
      ba.dispatchEvent(new CustomEvent("sweep", { detail: ease("b", mix(94, 6, E(g, 0.12, 0.86))) }));
    } else ba.dispatchEvent(new CustomEvent("release"));

    const strip = run.getBoundingClientRect();
    if (strip.top < vh && strip.bottom > 0) {
      const k = ease("r", (vh - strip.top) / (vh + strip.height), 0.1);
      running[0]!.style.transform = `translateX(${-k * 42}%)`;
      running[1]!.style.transform = `translateX(${-46 + k * 42}%)`;
    }
    cards.forEach((card, i) => {
      const next = cards[i + 1];
      if (!next) return;
      const k = clamp(1 - (next.getBoundingClientRect().top - card.getBoundingClientRect().top - 20) / card.offsetHeight);
      card.style.transform = `scale(${1 - k * 0.07})`;
    });
    swaying = near(privacy, vh);
    if (swaying) laptop(ease("l", lapAt(), 0.09), t);
    if (near(prw, vh)) pull(ease("p", pullAt()), ease("pk", clamp((vh - prw.getBoundingClientRect().top) / (vh - 69))));
    $$(".q").forEach((q, i) => {
      const y = q.offsetTop + q.offsetParent!.getBoundingClientRect().top;
      if (y < vh * 1.3) q.style.setProperty("--k", ease(`q${i}`, clamp((vh * 0.98 - y) / (vh * 0.3)), 0.14).toFixed(3));
    });
    const last = end.getBoundingClientRect();
    if (last.top < vh && last.bottom > 0) hand.style.setProperty("--w", String(E(clamp((vh * 0.84 - last.top) / (vh * 0.5)), 0.1, 1)));
    const w = word.getBoundingClientRect();
    if (w.top < vh * 1.1) {
      // The letters are all down by the time the page can scroll no further.
      const room = document.documentElement.scrollHeight - scrollY - vh;
      const k = ease("w", Math.max(clamp((vh - w.top) / (w.height * 1.02)), clamp(1 - room / 40)));
      letters.forEach((l, i) => l.style.setProperty("--k", E(k, i * 0.055, 0.5 + i * 0.055).toFixed(3)));
    }
    // The pattern is hidden while the hero covers the screen.
    covering = top.bottom >= vh && progress <= 0.45;
    nearness = clamp((vh - w.top + w.height * 1.2) / (vh * 0.5));
  }
  diagram.draw(0);
  gsap.ticker.add(frame);
  cleanup.push(() => gsap.ticker.remove(frame));
  return () => cleanup.forEach((f) => f());
}
