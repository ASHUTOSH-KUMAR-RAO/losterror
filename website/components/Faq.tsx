"use client";

import { Accordion } from "radix-ui";

const QUESTIONS = [
  ["What does it check today?", "Python code that uses the OpenAI or Anthropic SDK, with two rules: LE003 for cut-off answers and LE001 for errors swallowed in FastAPI streams. JavaScript, TypeScript and React are planned, not available yet."],
  ["Does a clean result mean my app is safe?", "No. Each file is judged on its own and only streaming code is checked, so a clean result does not mean there are no silent failures."],
  ["What if a finding is wrong?", "Add a “# losterror: ignore[LE003]” comment on or above that line, or turn the rule off in your config file. Then open an issue so the rule can get better."],
  ["Do I need it if I already run a linter?", "Keep your linter. LostError looks for one thing: LLM failures that your user never sees."],
  ["Does it call an LLM?", "No. You need no API key. The scanner only parses your code and makes no network calls."],
] as const;

export function Faq() {
  return (
    <section className="pad" style={{ paddingTop: 0 }} aria-labelledby="faq-title">
      <div className="wrap">
        <div className="faq">
          <h2 id="faq-title">Questions</h2>
          <Accordion.Root id="faq" type="single" collapsible defaultValue="0">
            {QUESTIONS.map(([question, answer], i) => (
              <Accordion.Item key={question} value={String(i)} className="q">
                <Accordion.Header asChild>
                  <h3>
                    <Accordion.Trigger>
                      <span>{question}</span>
                      <svg viewBox="0 0 96 64" aria-hidden="true">
                        <path className="e" d="M40 7L11 32L40 57M56 7L85 32L56 57" fill="none" stroke="currentColor" strokeWidth="9" />
                        <rect x="38" y="22" width="20" height="20" fill="#FF6A3D" />
                      </svg>
                    </Accordion.Trigger>
                  </h3>
                </Accordion.Header>
                <Accordion.Content className="a">
                  <p>
                    {answer.split(" ").map((word, n) => (
                      <i key={n} style={{ "--n": n } as React.CSSProperties}>{word} </i>
                    ))}
                  </p>
                </Accordion.Content>
              </Accordion.Item>
            ))}
          </Accordion.Root>
        </div>
      </div>
    </section>
  );
}
