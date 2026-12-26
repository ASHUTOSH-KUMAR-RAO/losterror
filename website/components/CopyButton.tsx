"use client";

import { useAnimate } from "motion/react-mini";
import { useRef, useState } from "react";
import { COMMAND } from "@/lib/site";
import { REDUCED } from "@/lib/motion";

export function CopyButton() {
  const [state, setState] = useState<"Copy" | "Copied" | "Select it">("Copy");
  const [label, animate] = useAnimate<HTMLElement>();
  const timer = useRef<number>(undefined);

  async function copy() {
    let next: "Copied" | "Select it" = "Copied";
    try {
      await navigator.clipboard.writeText(COMMAND);
    } catch {
      // No clipboard permission: say so rather than claim success.
      next = "Select it";
    }
    setState(next);
    if (!matchMedia(REDUCED).matches && label.current) {
      animate(label.current, { opacity: [0, 1], transform: ["translateY(12px)", "none"] }, { duration: 0.35 });
    }
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => setState("Copy"), 2400);
  }

  return (
    <button type="button" className="btn btn-copy" onClick={copy}>
      <span className="select-all">{COMMAND}</span>
      <b ref={label} aria-live="polite">{state}</b>
    </button>
  );
}
