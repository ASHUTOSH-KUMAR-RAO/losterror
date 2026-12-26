"use client";

import { Slider } from "radix-ui";
import { useEffect, useRef, useState } from "react";
import { Lines } from "./Lines";

const clip = (v: number) => Math.max(4, Math.min(96, v));

export function BeforeAfter({ broken, fixed }: { broken: string[]; fixed: string[] }) {
  const box = useRef<HTMLDivElement>(null);
  const touched = useRef(false);
  const [x, setX] = useState(50);

  // Scrolling sweeps the handle until the reader takes hold of it.
  useEffect(() => {
    const el = box.current!;
    const sweep = (e: Event) => {
      if (!touched.current) setX(Math.round((e as CustomEvent<number>).detail * 10) / 10);
    };
    const release = () => (touched.current = false);
    el.addEventListener("sweep", sweep);
    el.addEventListener("release", release);
    return () => {
      el.removeEventListener("sweep", sweep);
      el.removeEventListener("release", release);
    };
  }, []);

  const side = (after: boolean) => (
    <div className={`side ${after ? "aft" : "bef"}`}>
      <span className="tag">{after ? "After" : "Before"}</span>
      <div className="app">
        <span className="bub">How do I cancel my plan?</span>
        <span className="ans">To cancel your plan, open Settings, choose Billing, and then</span>
        {after && <span className="ans"><b>[cut off at the token limit]</b></span>}
      </div>
      <div className="code">
        <pre>
          {(after ? fixed : broken).map((line) => (
            <span key={line} className={(after ? !broken.includes(line) : line.includes("async for")) ? "hl" : "block"}>
              {line}
            </span>
          ))}
        </pre>
      </div>
    </div>
  );

  return (
    <section className="pad pinb" id="fix" aria-labelledby="fix-title">
      <div className="wrap">
        <div className="fix-head">
          <Lines id="fix-title" lines={["A few lines.", "A very different app."]} />
          <div>
            <p className="lead">Drag the handle to see what your user sees, and the code behind it.</p>
            <ul>
              <li className="bg-[#ff6a3d]">Before: 2 findings</li>
              <li className="bg-[#7cc7c9]">After: 0 findings</li>
            </ul>
          </div>
        </div>
        <div className="ba" id="ba" ref={box} style={{ "--x": `${x}%` } as React.CSSProperties}>
          {side(false)}
          {side(true)}
          <div className="knob" aria-hidden="true">
            <span>
              <svg width="34" height="22" viewBox="0 0 34 22" fill="none" stroke="currentColor" strokeWidth="3.5">
                <path d="M12 3L4 11L12 19M22 3L30 11L22 19" />
              </svg>
            </span>
          </div>
          <Slider.Root
            className="ba-slider"
            value={[x]}
            min={0}
            max={100}
            onValueChange={([value]) => {
              touched.current = true;
              setX(clip(value ?? 50));
            }}
          >
            <Slider.Track className="track">
              <Slider.Range />
            </Slider.Track>
            <Slider.Thumb className="thumb" aria-label="Compare before and after" />
          </Slider.Root>
        </div>
      </div>
    </section>
  );
}
