"use client";

import { useRef, type ReactNode } from "react";
import { useMotion } from "@/lib/motion";
import type { Samples } from "@/lib/samples";
import { REPO } from "@/lib/site";

const words = "To cancel your plan, open Settings, choose Billing, and then".split(" ");

export function Rules({ findings }: { findings: Samples["findings"] }) {
  const list = useRef<HTMLDivElement>(null);
  const said = (rule: string) => findings.find((f) => f.head.includes(rule));

  // Each card shrinks a little as the next one slides over it.
  useMotion((gsap) => {
    const cards = [...(list.current?.children ?? [])] as HTMLElement[];
    cards.slice(0, -1).forEach((card, i) => {
      gsap.to(card, {
        scale: 0.93 + i * 0.015,
        ease: "none",
        scrollTrigger: { trigger: cards[i + 1], start: "top bottom", end: `top ${106 + i * 18}px`, scrub: true },
      });
    });
  });

  const card = (i: number, id: string, title: string, text: ReactNode, sim: ReactNode, tone: string, planned = false) => (
    <article className={`card ${tone}`} style={{ "--i": i } as React.CSSProperties}>
      <div className="flex flex-col justify-between gap-6 p-[clamp(20px,4vw,48px)]">
        <p className="font-mono text-[13px]">
          {planned ? (
            <>
              {id} <span className="ml-2 rounded-sm border border-dashed border-rose px-2 py-0.5 text-rose">Planned</span>
            </>
          ) : (
            <a href={`${REPO}/blob/main/docs/rules/${id}.md`} className="inline-flex min-h-6 items-center underline underline-offset-4">
              {id}
            </a>
          )}
        </p>
        <div>
          <h3 className="text-[clamp(28px,3.4vw,48px)] leading-[1.04]">{title}</h3>
          <p className="mt-3.5 max-w-[27em] text-[17px] leading-normal">{text}</p>
          {said(id) && <p className="mt-4 font-mono text-[12px] leading-relaxed">{said(id)!.head}</p>}
        </div>
      </div>
      <div className="sim" aria-hidden="true">{sim}</div>
    </article>
  );

  return (
    <section id="rules" className="pad plus" aria-labelledby="rules-title">
      <div className="wrap">
        <h2 id="rules-title">
          Two rules today.
          <br />One more planned.
        </h2>
        <div ref={list} className="mt-12 grid gap-7">
          {card(
            0,
            "LE003",
            "Cut off, but looks complete",
            "The stream stops at the token limit and nobody checks why. Half an answer passes as a whole one.",
            <>
              <div className="pane !border-cream !bg-cream text-ink">
                <small className="mb-1.5 block text-sm">The answer</small>
                <div className="typed min-h-[4.5em] text-[19px] leading-normal">
                  {words.map((w, n) => (
                    <span key={n} style={{ "--n": n } as React.CSSProperties}>{w} </span>
                  ))}
                </div>
              </div>
              <p className="flex flex-wrap gap-2.5 font-mono text-xs">
                <span className="rounded-sm border border-line2 px-3 py-2">Shown as: done</span>
                <span className="rounded-sm bg-error px-3 py-2 text-ink">Really: length</span>
              </p>
            </>,
            "bg-cream text-ink",
          )}
          {card(
            1,
            "LE001",
            "Caught, then kept quiet",
            "A FastAPI stream catches the OpenAI or Anthropic error and only logs it. The person using your app is never told.",
            <>
              <div className="pane log font-mono text-xs">
                <small className="mb-1.5 block text-muted">Your server log</small>
                <div className="text-error">ERROR 429 rate limit</div>
                <div className="text-error">ERROR 429 rate limit</div>
              </div>
              <div className="pane !border-cream !bg-cream text-ink">
                <small className="mb-1.5 block text-sm">Their screen</small>
                <span className="dots"><i /><i /><i /></span>
              </div>
            </>,
            "bg-[#352d2f]",
          )}
          {card(
            2,
            "LE002",
            "Sent, but nobody listens",
            "The server sends an error event and the React client has no handler for it. LostError does not check this yet: it reads Python only.",
            <div className="evs">
              <span className="ev">token</span>
              <span className="ev">done</span>
              <span className="ev">error</span>
              <div className="ears">
                <span className="top-2">on token</span>
                <span className="top-16">on done</span>
                <span className="top-31 text-muted">no handler</span>
              </div>
            </div>,
            "bg-surface",
            true,
          )}
        </div>
      </div>
    </section>
  );
}
