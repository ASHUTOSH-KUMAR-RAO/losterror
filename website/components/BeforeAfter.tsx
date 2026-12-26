"use client";

import { Slider } from "radix-ui";
import { useRef, useState } from "react";
import { clamp, useScrub } from "@/lib/motion";

export function BeforeAfter({ broken, fixed }: { broken: string[]; fixed: string[] }) {
  const section = useRef<HTMLElement>(null);
  const box = useRef<HTMLDivElement>(null);
  const touched = useRef(false);
  const [x, setX] = useState(50);

  // Scrolling sweeps the handle once, until the reader takes hold of it.
  useScrub(
    section,
    box,
    (p) => {
      if (!touched.current) setX(Math.round(clamp(94 - p * 88, 6, 94)));
    },
    { pin: "(max-width: 0px)", rest: 0.5, start: "top 70%", end: "top 12%" },
  );

  const side = (after: boolean) => (
    <div className={`side ${after ? "aft" : "bef"}`}>
      <span className="tag">{after ? "After" : "Before"}</span>
      <div className="app">
        <span className="self-end rounded bg-ink px-4 py-2 text-cream">How do I cancel my plan?</span>
        <span className="max-w-[21em] max-md:max-w-[75%]">
          To cancel your plan, open Settings, choose Billing, and then
        </span>
        {after && <span className="mark-fix !mx-0 w-fit rounded-sm !px-3 py-1 font-semibold">[cut off at the token limit]</span>}
      </div>
      <div className="code">
        <pre>
          {(after ? fixed : broken).map((line) => (
            <span
              key={line}
              className={after && !broken.includes(line) ? "mark-fix" : !after && line.includes("async for") ? "mark-err" : "block"}
            >
              {line}
            </span>
          ))}
        </pre>
      </div>
    </div>
  );

  return (
    <section ref={section} id="fix" className="pad plus" aria-labelledby="fix-title">
      <div className="wrap">
        <h2 id="fix-title">
          A few lines.
          <br />A very different app.
        </h2>
        <p className="lead mt-5">Drag the handle to see what your user sees, and the code behind it.</p>
        <div ref={box} className="ba mt-10" style={{ "--x": `${x}%` } as React.CSSProperties}>
          {side(false)}
          {side(true)}
          <div className="knob-line" aria-hidden="true" />
          <Slider.Root
            className="ba-slider flex items-center"
            value={[x]}
            min={0}
            max={100}
            onValueChange={([value]) => {
              touched.current = true;
              setX(value ?? 50);
            }}
          >
            <Slider.Track className="relative h-full grow">
              <Slider.Range />
            </Slider.Track>
            <Slider.Thumb className="ba-thumb" aria-label="Compare before and after" aria-valuetext={`${100 - x}% after`}>
              &lt;&gt;
            </Slider.Thumb>
          </Slider.Root>
        </div>
      </div>
    </section>
  );
}
