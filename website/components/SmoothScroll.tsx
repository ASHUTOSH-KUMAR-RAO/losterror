"use client";

import { useEffect } from "react";
import { loadGsap, REDUCED } from "@/lib/motion";

/** Lenis, stepped by GSAP's ticker so ScrollTrigger stays in step with it. */
export function SmoothScroll() {
  useEffect(() => {
    // Lenis only smooths the wheel, so touch screens do not need to load it.
    if (matchMedia(`${REDUCED}, (pointer: coarse)`).matches) return;
    let dead = false;
    let stop: (() => void) | undefined;
    void Promise.all([import("lenis"), loadGsap(), import("gsap/ScrollTrigger")]).then(
      ([{ default: Lenis }, gsap, { ScrollTrigger }]) => {
        if (dead) return;
        const lenis = new Lenis({ lerp: 0.12, anchors: { offset: -69 } });
        lenis.on("scroll", ScrollTrigger.update);
        const tick = (time: number) => lenis.raf(time * 1000);
        gsap.ticker.add(tick);
        stop = () => {
          gsap.ticker.remove(tick);
          lenis.destroy();
        };
      },
    );
    return () => {
      dead = true;
      stop?.();
    };
  }, []);
  return null;
}
