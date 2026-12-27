// The small animated picture of each failure, on the home page and the rules page.
import type { ReactNode } from "react";

const answer = "To cancel your plan, open Settings, choose Billing, and then".split(" ");

export const SIMS: Record<"LE001" | "LE002" | "LE003", ReactNode> = {
  LE001: (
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
    </>
  ),
  LE002: (
    <div className="evs">
      <span className="ev">token</span>
      <span className="ev">done</span>
      <span className="ev bad">error</span>
      <div className="ears">
        <span>on token</span>
        <span>on done</span>
        <span>no handler</span>
      </div>
    </div>
  ),
  LE003: (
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
    </>
  ),
};
