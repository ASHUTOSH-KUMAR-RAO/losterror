import type { ReactNode } from "react";
import type { Samples } from "@/lib/samples";
import { REPO } from "@/lib/site";
import { Lines } from "./Lines";

const answer = "To cancel your plan, open Settings, choose Billing, and then".split(" ");

export function Rules({ findings }: { findings: Samples["findings"] }) {
  const card = (i: number, id: string, title: string, text: string, sim: ReactNode) => {
    const found = findings.find((f) => f.head.includes(id));
    return (
      <article className={`card c${i + 1}`} style={{ "--i": i } as React.CSSProperties}>
        <div className="t">
          {found ? (
            <a className="mono" href={`${REPO}/blob/main/docs/rules/${id}.md`}>{id}</a>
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
            <>
              <div className="pane scr">
                <small>The answer</small>
                <div className="typed">
                  {answer.map((w, n) => (
                    <span key={n} style={{ "--n": n } as React.CSSProperties}>{w} </span>
                  ))}
                </div>
              </div>
              <div className="fin">
                <span className="bg-[#7cc7c9] text-[#1a1718]">Shown as: done</span>
                <span className="bg-[#ff6a3d] text-[#1a1718]">Really: length</span>
              </div>
            </>,
          )}
          {card(
            1,
            "LE001",
            "Caught, then kept quiet",
            "A FastAPI stream catches the OpenAI or Anthropic error and only logs it. The person using your app is never told.",
            <>
              <div className="pane mono log">
                <small>Your server log</small>
                <div>ERROR 429 rate limit</div>
                <div>ERROR 429 rate limit</div>
                <div>ERROR 429 rate limit</div>
              </div>
              <div className="pane scr">
                <small>Their screen</small>
                <span className="dots"><i /><i /><i /></span>
              </div>
            </>,
          )}
          {card(
            2,
            "LE002",
            "Sent, but nobody listens",
            "The server sends an error event and the React client has no handler for it. LostError does not check this yet: it reads Python only.",
            <div className="evs">
              <span className="ev">token</span>
              <span className="ev">done</span>
              <span className="ev bad">error</span>
              <div className="ears">
                <span>on token</span>
                <span>on done</span>
                <span>no handler</span>
              </div>
            </div>,
          )}
        </div>
      </div>
    </section>
  );
}
