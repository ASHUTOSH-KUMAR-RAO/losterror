"use client";

import { useEffect } from "react";

/** Loads GSAP and Lenis after the page is up and starts the scroll scenes. */
export function Scenes({ broken, fixed }: { broken: string[]; fixed: string[] }) {
  useEffect(() => {
    let dead = false;
    let stop: (() => void) | undefined;
    // Lenis only smooths the wheel, so touch screens do not need it.
    const plain = matchMedia("(prefers-reduced-motion: reduce), (pointer: coarse)").matches;
    void Promise.all([import("gsap"), import("gsap/ScrollTrigger"), import("@/lib/engine"), plain ? null : import("lenis")]).then(
      async ([{ gsap }, { ScrollTrigger }, { scenes }, smooth]) => {
        // Start-up is split into short tasks, so input is never blocked for long.
        const breathe = () => new Promise((next) => setTimeout(next));
        await breathe();
        if (dead) return;
        gsap.registerPlugin(ScrollTrigger);
        await breathe();
        if (dead) return;
        const lenis = smooth ? new smooth.default({ lerp: 0.1, anchors: { offset: -69 } }) : null;
        const tick = (time: number) => lenis?.raf(time * 1000);
        lenis?.on("scroll", ScrollTrigger.update);
        gsap.ticker.add(tick);
        const stopScenes = scenes(gsap, ScrollTrigger, { broken, fixed });
        stop = () => {
          stopScenes();
          gsap.ticker.remove(tick);
          lenis?.destroy();
        };
      },
    );
    return () => {
      dead = true;
      stop?.();
    };
  }, [broken, fixed]);
  return null;
}
