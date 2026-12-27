import Link from "next/link";
import { REPO } from "@/lib/site";
import { CodeEye } from "./CodeEye";

const COLUMNS = [
  ["Product", [["How it works", "/#story"], ["Docs", "/docs"], ["Rules", "/rules"], ["GitHub Action", "/docs/github-action"], ["Questions", "/#faq"]]],
  ["Project", [["GitHub", REPO], ["Changelog", "/changelog"], ["Report an issue", `${REPO}/issues/new/choose`]]],
] as const;
/* The angle each letter falls in at. */
const TILT = [-24, 18, -14, 30, -20, 16, -28, 0, 22];

export function Footer() {
  return (
    <footer id="foot">
      <div className="wrap">
        <div className="fg">
          <p className="say">Every error deserves to be seen.</p>
          {COLUMNS.map(([title, links]) => (
            <nav key={title} aria-label={title}>
              <h2>{title}</h2>
              {links.map(([label, href]) => (
                <a key={label} href={href}>{label}</a>
              ))}
            </nav>
          ))}
          <Link className="lostpg" href="/404" prefetch={false}>
            <b>404</b>
            <span>Visit the page that got lost</span>
          </Link>
        </div>
      </div>
      <div className="word" id="word" aria-hidden="true">
        {[..."LostError"].map((letter, i) => (
          <span key={i} style={{ "--t": `${TILT[i]}deg` } as React.CSSProperties}>
            <em>{i === 7 ? <CodeEye view="9 0 78 64" width={13} /> : letter}</em>
          </span>
        ))}
      </div>
      <div className="wrap fb">
        <p>
          MIT license. Made by <a href="https://github.com/ASHUTOSH-KUMAR-RAO">Ashutosh Kumar Rao</a>
        </p>
        <a href="#main">Back to top</a>
      </div>
    </footer>
  );
}
