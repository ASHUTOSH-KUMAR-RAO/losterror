"use client";

import { useRef, useState } from "react";
import { clamp, ease, PIN_TALL, useScrub } from "@/lib/motion";
import { REPO } from "@/lib/site";

export function PullRequest({ workflow }: { workflow: string }) {
  const section = useRef<HTMLElement>(null);
  const card = useRef<HTMLDivElement>(null);
  const clear = useRef<HTMLDivElement>(null);
  const [stage, setStage] = useState(2);

  // Tilt in, block the merge, then the fix knocks the report apart.
  useScrub(
    section,
    card,
    (p) => {
      const pr = card.current;
      if (!pr) return;
      const tilt = 1 - ease(p, 0, 0.14);
      pr.style.transform = `perspective(1500px) rotateX(${tilt * 30}deg) rotateY(${tilt * -18}deg)`;
      setStage(p > 0.18 ? 2 : p > 0.1 ? 1 : 0);
      pr.querySelectorAll<HTMLElement>(".fal").forEach((e, i) => {
        const q = clamp((p - 0.48 - i * 0.05) / 0.16);
        const side = i % 2 ? 1 : -1;
        e.classList.toggle("go", q > 0);
        e.style.translate = q ? `${side * q * (24 + ((i * 7) % 40))}px ${q * q * innerHeight}px` : "";
        e.style.rotate = q ? `${side * q * (10 + ((i * 5) % 18))}deg` : "";
        e.style.visibility = q >= 1 ? "hidden" : "";
      });
      // The empty comment frame goes once its lines have fallen.
      pr.querySelector<HTMLElement>("[data-comment]")!.style.borderColor = p > 0.84 ? "transparent" : "";
      if (clear.current) clear.current.style.opacity = String(ease(p, 0.88, 0.97));
    },
    { pin: PIN_TALL, rest: 0.3, start: "top 75%", end: "bottom 15%" },
  );

  return (
    <section ref={section} id="action" className="pad pin-pr plus overflow-clip" aria-labelledby="action-title">
      <div className="sticky-in">
        <div className="wrap grid items-center gap-10 md:grid-cols-[1fr_1.15fr] md:gap-12">
          <div>
            <h2 id="action-title">Catch it in the pull request</h2>
            <p className="lead mt-4 mb-6">
              Add the GitHub Action. It keeps one comment up to date on every push. An error fails the job, so a required
              check stops the merge.
            </p>
            <div className="term">
              <p>.github/workflows/losterror.yml</p>
              <pre className="!leading-[1.5] !text-[11px]">{workflow}</pre>
            </div>
          </div>
          <div ref={card} className="pr">
            <h3 className="fal text-[22px] leading-tight">Add streaming to the chat endpoint</h3>
            <p className="pr-row fal">
              <span aria-hidden="true" className={`h-4 w-4 shrink-0 ${stage ? "rounded-sm bg-error" : "animate-spin rounded-full border-3 border-[#bdaeb1] border-t-ink"}`} />
              {stage ? "LostError 0.1.0: 2 finding(s), 0 file(s) not checked." : "losterror is scanning..."}
            </p>
            <div data-comment className={`grid gap-3 rounded border border-[#cdbfc2] p-4 text-[15px] leading-snug transition-[opacity,transform] duration-500 ${stage === 2 ? "" : "translate-y-5 opacity-0"}`}>
              <p className="fal"><b>github-actions</b> commented</p>
              <p className="fal text-[19px] leading-tight font-bold">❌ LostError: 2 silent failures in this pull request</p>
              <p className="fal"><b>API error</b> → <code>app.py:21</code> → <b>swallowed</b> → user sees half an answer or none</p>
              <p className="fal">
                <b>Fix:</b> Send the client an error event from the handler, or re-raise. (
                <a href={`${REPO}/blob/main/docs/rules/LE001.md`} className="underline">LE001</a>, error)
              </p>
              <p className="fal"><b>token limit</b> → <code>app.py:19</code> → <b>reason dropped</b> → user sees half an answer</p>
              <p className="fal">
                <b>Fix:</b> Check finish_reason or stop_reason and tell the caller it was cut off. (
                <a href={`${REPO}/blob/main/docs/rules/LE003.md`} className="underline">LE003</a>, warning)
              </p>
            </div>
            <p className={`fal flex min-h-12 items-center justify-center rounded-sm font-bold ${stage ? "bg-[#dccfd2] text-[#5a4f52]" : "bg-[#2c7075] text-white"}`}>
              {stage ? "Merging is blocked" : "Merge pull request"}
            </p>
            <div ref={clear} className="clear" aria-hidden="true">
              <b className="text-[clamp(34px,4vw,56px)] leading-none font-extrabold tracking-tight">
                Fixed.
                <br />0 findings.
              </b>
              <span className="rounded-sm bg-[#2c7075] px-6 py-3 font-bold text-white">Merge pull request</span>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
