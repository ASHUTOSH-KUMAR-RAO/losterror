"use client";

import { animate } from "motion/mini";
import { useRef } from "react";
import { COMMAND } from "@/lib/site";

const spread = (n: number) => (Math.random() - 0.5) * n;

function letters(el: HTMLElement, text: string) {
  el.textContent = "";
  return [...text].map((c) => {
    const i = document.createElement("i");
    i.textContent = c;
    el.append(i);
    return i;
  });
}

/** The command's letters scatter and regroup, and a burst of pieces flies out. */
export function CopyButton() {
  const label = useRef<HTMLSpanElement>(null);
  const live = useRef<HTMLSpanElement>(null);
  const busy = useRef(false);

  async function copy(button: HTMLButtonElement) {
    const span = label.current!;
    try {
      await navigator.clipboard.writeText(COMMAND);
    } catch {
      // No clipboard permission: select the command rather than claim success.
      getSelection()?.selectAllChildren(span);
      live.current!.textContent = "Press copy to copy the selected command";
      return;
    }
    if (busy.current) return;
    busy.current = true;
    const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
    const swap = (text: string) => {
      if (still) {
        span.textContent = text;
        return;
      }
      const old = span.children.length ? ([...span.children] as HTMLElement[]) : letters(span, span.textContent ?? "");
      old.forEach((c, i) =>
        animate(c, { transform: ["none", `translate(${spread(70)}px,${spread(80)}px) rotate(${spread(300)}deg)`], opacity: [1, 0] }, { duration: 0.38, delay: i * 0.009, ease: [0.5, 0, 0.8, 0.4] }),
      );
      setTimeout(() => {
        letters(span, text).forEach((c, i) => {
          c.style.opacity = "0";
          animate(c, { transform: [`translate(${spread(60)}px,${spread(70)}px) rotate(${spread(260)}deg)`, "none"], opacity: [0, 1] }, { duration: 0.62, delay: i * 0.014, ease: [0.2, 1.3, 0.4, 1] });
        });
      }, 430);
    };
    button.style.width = `${button.offsetWidth}px`;
    span.style.width = `${span.offsetWidth}px`;
    button.classList.add("on");
    live.current!.textContent = "Command copied";
    swap("Copied. Go find them");
    if (!still) burst(button);
    setTimeout(() => {
      swap(COMMAND);
      button.classList.remove("on");
      live.current!.textContent = "";
    }, 2600);
    setTimeout(() => {
      busy.current = false;
      button.style.width = span.style.width = "";
    }, 3700);
  }

  return (
    <>
      <button type="button" className="btn copy" aria-label={`Copy command: ${COMMAND}`} onClick={(e) => void copy(e.currentTarget)}>
        <span ref={label}>{COMMAND}</span>
        <b aria-hidden="true">
          <i>Copy</i>
          <i>Copied</i>
        </b>
      </button>
      <span ref={live} className="sr" aria-live="polite" />
    </>
  );
}

function burst(button: HTMLButtonElement) {
  const r = button.getBoundingClientRect();
  const cx = r.left + r.width / 2;
  const cy = r.top + r.height / 2;
  for (let i = 0; i < 22; i++) {
    const a = (i / 22) * 6.283 + Math.random() * 0.3;
    const x = Math.cos(a) * (r.width * 0.5 + 30 + Math.random() * 70);
    const y = Math.sin(a) * (60 + Math.random() * 80);
    const eye = i % 3 === 0;
    const d = document.createElement("div");
    d.className = "bit";
    if (eye) d.innerHTML = '<svg viewBox="0 0 96 64" width="34" style="margin:-4px -10px;color:#FFA8C5"><path d="M40 7L11 32L40 57M56 7L85 32L56 57" fill="none" stroke="currentColor" stroke-width="11"/><rect x="37" y="21" width="22" height="22" fill="#FF6A3D"/></svg>';
    else d.style.background = i % 2 ? "#FF6A3D" : "#FFA8C5";
    d.style.left = `${cx}px`;
    d.style.top = `${cy}px`;
    document.body.append(d);
    const z = eye ? 0 : 240;
    d.animate(
      [
        { transform: `translate(${x * 0.5}px,${y * 0.2}px) scale(.2)`, opacity: 0 },
        { transform: `translate(${x}px,${y}px) rotate(${z}deg)`, opacity: 1, offset: 0.32, easing: "cubic-bezier(.3,0,.7,.4)" },
        { transform: `translate(${x * 1.08}px,${y + 8}px) rotate(${z * 1.3}deg)`, opacity: 1, offset: 0.6, easing: "cubic-bezier(.6,0,.9,.4)" },
        { transform: `translate(${x * 0.12}px,0) rotate(${z * 2}deg) scale(.2)`, opacity: 0 },
      ],
      { duration: 1500, easing: "cubic-bezier(.1,.8,.3,1)", fill: "both" },
    ).onfinish = () => d.remove();
  }
}
