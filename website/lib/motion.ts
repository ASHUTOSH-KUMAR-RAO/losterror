"use client";

import { useEffect, useRef, type RefObject } from "react";

export const REDUCED = "(prefers-reduced-motion: reduce)";
export const MOTION = "(prefers-reduced-motion: no-preference)";
/* These two match the pinning media queries in globals.css. */
export const PIN_STORY = "(min-width: 861px) and (min-height: 620px), (min-height: 760px)";
export const PIN_WIDE = "(min-width: 861px) and (min-height: 700px)";
export const PIN_TALL = "(min-width: 861px) and (min-height: 820px)";

export const clamp = (value: number, min = 0, max = 1) => Math.max(min, Math.min(max, value));
/** Smooth 0..1 as p goes from a to b. */
export const ease = (p: number, a: number, b: number) => {
  const t = clamp((p - a) / (b - a));
  return t * t * (3 - 2 * t);
};

let loading: Promise<typeof import("gsap")["gsap"]> | undefined;
/** GSAP and ScrollTrigger, fetched after the page is up. */
export function loadGsap() {
  loading ??= Promise.all([import("gsap"), import("gsap/ScrollTrigger")]).then(([core, trigger]) => {
    core.gsap.registerPlugin(trigger.ScrollTrigger);
    return core.gsap;
  });
  return loading;
}

type Setup = (gsap: typeof import("gsap")["gsap"], pinned: boolean) => void | (() => void);

/** Run a GSAP setup only while motion is allowed; redo it when `pin` changes. */
export function useMotion(setup: Setup, pin = "(min-width: 0px)") {
  const latest = useRef(setup);
  useEffect(() => {
    latest.current = setup;
  });
  useEffect(() => {
    let dead = false;
    let revert: (() => void) | undefined;
    void loadGsap().then((gsap) => {
      if (dead) return;
      const media = gsap.matchMedia();
      media.add({ motion: MOTION, pinned: pin, any: "(min-width: 0px)" }, (context) => {
        const { motion, pinned } = context.conditions ?? {};
        if (motion) return latest.current(gsap, !!pinned);
      });
      revert = () => media.revert();
    });
    return () => {
      dead = true;
      revert?.();
    };
  }, [pin]);
}

/**
 * Drive `draw` with scroll progress. Pinned, the trigger is the tall section;
 * otherwise it is the element itself. Without motion, nothing is called and the
 * server-rendered state stands, so render the finished state.
 */
export function useScrub(
  section: RefObject<HTMLElement | null>,
  element: RefObject<HTMLElement | null>,
  draw: (progress: number) => void,
  { pin, rest = 1, start = "top 80%", end = "bottom 60%" }: { pin: string; rest?: number; start?: string; end?: string },
) {
  useMotion((gsap, pinned) => {
    const trigger = pinned ? section.current : element.current;
    if (!trigger) return;
    const state = { p: 0 };
    const tween = gsap.to(state, {
      p: 1,
      ease: "none",
      onUpdate: () => draw(state.p),
      scrollTrigger: {
        trigger,
        start: pinned ? "top 69px" : start,
        end: pinned ? "bottom bottom" : end,
        scrub: 0.3,
      },
    });
    draw(tween.progress());
    return () => draw(rest);
  }, pin);
}
