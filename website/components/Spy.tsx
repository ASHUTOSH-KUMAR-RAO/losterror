"use client";

import { useEffect } from "react";

/** Marks the section being read in every list of contents. */
export function Spy() {
  useEffect(() => {
    const links = [...document.querySelectorAll<HTMLAnchorElement>("nav[data-spy] a")];
    const headings = [...new Set(links.map((a) => a.hash.slice(1)))].flatMap((id) => document.getElementById(id) ?? []);
    const mark = () => {
      // The last heading above the upper third, or the very last at the page's end.
      const ended = scrollY + innerHeight >= document.documentElement.scrollHeight - 2;
      const current = ended ? headings.at(-1) : headings.filter((h) => h.getBoundingClientRect().top < innerHeight / 3).at(-1);
      for (const a of links) {
        if (current && a.hash === `#${current.id}`) a.setAttribute("aria-current", "location");
        else a.removeAttribute("aria-current");
      }
    };
    mark();
    addEventListener("scroll", mark, { passive: true });
    return () => removeEventListener("scroll", mark);
  }, []);
  return null;
}
