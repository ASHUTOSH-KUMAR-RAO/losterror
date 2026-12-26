"use client";

import { useRef } from "react";
import { clamp, ease, PIN_WIDE, useScrub } from "@/lib/motion";
import type { Samples } from "@/lib/samples";

const POINTS = [
  ["No account, no telemetry.", "The losterror command makes no network calls."],
  ["Reads, never runs.", "Your files are parsed, not executed or imported."],
  ["No AI in the scanner.", "No API key. The same code gives the same result."],
] as const;

export function Privacy({ findings, summary }: { findings: Samples["findings"]; summary: string }) {
  const section = useRef<HTMLElement>(null);
  const lap = useRef<HTMLDivElement>(null);
  const screen = useRef<HTMLDivElement>(null);

  // The lid opens, then the scan prints line by line.
  useScrub(
    section,
    lap,
    (p) => {
      lap.current?.style.setProperty("--open", ease(p, 0, 0.4).toFixed(3));
      const lines = [...(screen.current?.children ?? [])] as HTMLElement[];
      lines.forEach((line, i) => {
        line.style.opacity = String(clamp((p - 0.42 - i * 0.09) / 0.06));
      });
    },
    { pin: PIN_WIDE, start: "top 90%", end: "bottom 60%" },
  );

  return (
    <section ref={section} id="privacy" className="pad pin-lap plus" aria-labelledby="privacy-title">
      <div className="sticky-in">
        <div className="wrap grid items-center gap-10 md:grid-cols-[1fr_1.5fr] md:gap-12">
          <div>
            <h2 id="privacy-title">Your code never leaves your laptop</h2>
            <ul className="mt-8 grid gap-4">
              {POINTS.map(([head, text]) => (
                <li key={head} className="border-l-4 border-rose pl-4 leading-snug text-soft">
                  <b className="block text-[18px] text-text">{head}</b>
                  {text}
                </li>
              ))}
            </ul>
          </div>
          <div ref={lap} className="lap">
            <div className="lap-lid">
              <div className="lap-screen">
                <p className="bg-[#383033] px-[2.5cqw] py-[1cqw] text-soft">losterror 0.1.0</p>
                <div ref={screen} className="grid gap-[1.6cqw] p-[2.5cqw]">
                  <p>$ uvx losterror@0.1.0 scan .</p>
                  {findings.map((f) => (
                    <p key={f.head}>
                      <span className={f.head.startsWith("error") ? "font-bold text-error" : "font-bold text-rose"}>{f.head}</span>
                      <br />
                      {f.message}
                    </p>
                  ))}
                  <p className="text-muted">{summary}</p>
                </div>
              </div>
            </div>
            <div className="lap-base" aria-hidden="true" />
          </div>
        </div>
      </div>
    </section>
  );
}
