import type { ReactNode } from "react";
import type { Samples } from "@/lib/samples";
import { Lines } from "./Lines";
import { SIMS } from "./Sims";

export function Rules({ findings }: { findings: Samples["findings"] }) {
  const card = (i: number, id: string, title: string, text: string, sim: ReactNode) => {
    const found = findings.find((f) => f.head.includes(id));
    return (
      <article className={`card c${i + 1}`} style={{ "--i": i } as React.CSSProperties}>
        <div className="t">
          {found ? (
            <a className="mono" href={`/rules/${id}`}>{id}</a>
          ) : (
            <span className="mono">
              {id} <span className="planned">Planned</span>
            </span>
          )}
          <div>
            <h3>{title}</h3>
            <p>{text}</p>
            {found && <p className="found">{found.head}</p>}
          </div>
        </div>
        <div className="sim" aria-hidden="true">{sim}</div>
      </article>
    );
  };

  return (
    <section id="rules" aria-label="Rules">
      <div className="wrap">
        <Lines lines={["Two rules today.", "One more planned."]} />
        <div className="cards">
          {card(
            0,
            "LE003",
            "Cut off, but looks complete",
            "The stream stops at the token limit and nobody checks why. Half an answer passes as a whole one.",
            SIMS.LE003,
          )}
          {card(
            1,
            "LE001",
            "Caught, then kept quiet",
            "A FastAPI stream catches the OpenAI or Anthropic error and only logs it. The person using your app is never told.",
            SIMS.LE001,
          )}
          {card(
            2,
            "LE002",
            "Sent, but nobody listens",
            "The server sends an error event and the React client has no handler for it. LostError does not check this yet: it reads Python only.",
            SIMS.LE002,
          )}
        </div>
      </div>
    </section>
  );
}
