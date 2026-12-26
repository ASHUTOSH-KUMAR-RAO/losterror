"use client";

import { useRef, useState } from "react";
import { PIN_STORY, useScrub } from "@/lib/motion";
import type { Samples } from "@/lib/samples";

const CAPTIONS = [
  "Someone asks your app how to cancel their plan.",
  "Your server streams the answer as the model writes it.",
  "The model hits its token limit, and the stream just ends.",
  "The screen shows half an answer that looks complete.",
  "LostError points at the loop that never asks why it ended.",
  "Two added lines, and the user is told it was cut off.",
];
const AT = [0, 0.12, 0.34, 0.5, 0.64, 0.82];
const ANSWER = "To cancel your plan, open Settings, choose Billing, and then".split(" ");
const LAST = CAPTIONS.length - 1;

export function Story({ broken, fixed, finding }: { broken: string[]; fixed: string[]; finding: Samples["findings"][number] }) {
  const section = useRef<HTMLElement>(null);
  const stage = useRef<HTMLDivElement>(null);
  const bar = useRef<HTMLElement>(null);
  const [{ step, words }, set] = useState({ step: LAST, words: ANSWER.length });

  useScrub(
    section,
    stage,
    (p) => {
      const next = { step: AT.findLastIndex((at) => p >= at), words: Math.round(Math.min(1, Math.max(0, (p - 0.12) / 0.24)) * ANSWER.length) };
      set((now) => (now.step === next.step && now.words === next.words ? now : next));
      if (bar.current) bar.current.style.transform = `scaleX(${p})`;
    },
    { pin: PIN_STORY, start: "top 75%", end: "bottom 85%" },
  );

  const code = step === LAST ? fixed : broken;
  return (
    <section ref={section} id="story" className="pin-story plus" aria-labelledby="story-title">
      <p className="sr-only">{CAPTIONS.join(" ")}</p>
      <div className="sticky-in py-3 md:py-6">
        <div ref={stage} className="wrap">
          <h2 id="story-title" className="!text-[17px] !leading-snug !font-semibold !tracking-normal text-rose">
            The life of half an answer
          </h2>
          <p aria-hidden="true" className="mt-2 min-h-[2.3em] max-w-[20em] text-[clamp(23px,3.4vw,46px)] leading-[1.1] font-extrabold tracking-[-0.035em] text-balance">
            {CAPTIONS[step]}
          </p>
          <div className="story-grid mt-4 md:mt-7">
            <div className="panel bg-cream text-ink">
              <p className="border-[#d3c6c9]">What the user sees</p>
              <div className="flex min-h-[150px] flex-col gap-3 p-4 md:min-h-[270px] md:p-5">
                <span className="self-end rounded bg-ink px-4 py-2 text-cream">How do I cancel my plan?</span>
                <span className="max-w-[22em] md:text-[20px]">
                  {ANSWER.slice(0, words).join(" ")}
                </span>
                <span className={`reveal mark-fix w-fit !mx-0 rounded-sm !px-3 py-1 font-semibold ${step === LAST ? "" : "off"}`}>
                  [cut off at the token limit]
                </span>
              </div>
            </div>
            <div className="panel border border-line2 bg-surface">
              <p className="border-line2">Your server, app.py</p>
              <pre className="px-4 py-3">
                {code.map((line) => (
                  <span
                    key={line}
                    className={step === LAST && !broken.includes(line) ? "mark-fix" : step === 4 && line.includes("async for") ? "mark-err" : "block"}
                  >
                    {line}
                  </span>
                ))}
              </pre>
              <p className="flex min-h-[3.4em] flex-wrap items-center gap-2 px-4 pb-3 font-mono text-[12px]">
                <span className={`reveal rounded-sm bg-error px-2 py-1 text-ink ${step === 2 || step === 3 ? "" : "off hidden"}`}>
                  finish_reason: length
                </span>
                <span className={`reveal text-error ${step === 4 ? "" : "off hidden"}`}>{finding.head}</span>
              </p>
            </div>
          </div>
          <div className="mt-4 h-1 bg-line">
            <i ref={bar} className="block h-full origin-left bg-rose" />
          </div>
        </div>
      </div>
    </section>
  );
}
