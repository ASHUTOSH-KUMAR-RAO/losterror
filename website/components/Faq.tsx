"use client";

import { Accordion } from "radix-ui";
import { useRef } from "react";
import { useMotion } from "@/lib/motion";
import { CodeEye } from "./CodeEye";

const QUESTIONS = [
  ["What does it check today?", "Python code that uses the OpenAI or Anthropic SDK, with two rules: LE003 for cut-off answers and LE001 for errors swallowed in FastAPI streams. JavaScript, TypeScript and React are planned, not available yet."],
  ["Does a clean result mean my app is safe?", "No. Each file is judged on its own and only streaming code is checked, so a clean result does not mean there are no silent failures."],
  ["What if a finding is wrong?", "Add a “# losterror: ignore[LE003]” comment on or above that line, or turn the rule off in your config file. Then open an issue so the rule can get better."],
  ["Do I need it if I already run a linter?", "Keep your linter. LostError looks for one thing: LLM failures that your user never sees."],
  ["Does it call an LLM?", "No. You need no API key. The scanner only parses your code and makes no network calls."],
] as const;

export function Faq() {
  const list = useRef<HTMLDivElement>(null);

  // Each question tips up into place as it arrives.
  useMotion((gsap) => {
    list.current?.querySelectorAll(".q").forEach((q) => {
      gsap.from(q, {
        rotationX: -70,
        opacity: 0.2,
        transformPerspective: 1100,
        ease: "none",
        scrollTrigger: { trigger: q, start: "top 100%", end: "top 75%", scrub: true },
      });
    });
  });

  return (
    <section id="faq" className="pad plus" aria-labelledby="faq-title">
      <div className="wrap grid gap-8 md:grid-cols-[1fr_1.8fr] md:gap-12">
        <h2 id="faq-title" className="md:sticky md:top-28 md:self-start">Questions</h2>
        <Accordion.Root ref={list} type="single" collapsible defaultValue="0">
          {QUESTIONS.map(([question, answer], i) => (
            <Accordion.Item key={question} value={String(i)} className="q">
              <Accordion.Header asChild>
                <h3>
                  <Accordion.Trigger>
                    <span>{question}</span>
                    <CodeEye color="currentColor" width={9} />
                  </Accordion.Trigger>
                </h3>
              </Accordion.Header>
              <Accordion.Content className="ans">
                <p className="px-[18px] pb-7 text-[18px] md:pr-20">
                  {answer.split(" ").map((word, n) => (
                    <i key={n} style={{ "--n": n } as React.CSSProperties}>{word} </i>
                  ))}
                </p>
              </Accordion.Content>
            </Accordion.Item>
          ))}
        </Accordion.Root>
      </div>
    </section>
  );
}
