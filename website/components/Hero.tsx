import { REPO } from "@/lib/site";
import { CopyButton } from "./CopyButton";

export function Hero() {
  return (
    <section className="hero" id="hero" aria-labelledby="hero-title">
      <div className="hs" id="hs">
        <canvas className="eyes" aria-hidden="true" />
        <div className="wrap">
          <div className="in">
            <h1 id="hero-title">
              <span className="up">
                <span>Find the LLM </span>
              </span>
              <span className="up">
                <span>errors your users </span>
              </span>
              <span className="up" style={{ padding: ".2em .1em .26em 0", margin: "-.14em 0 -.2em" }}>
                <span>
                  <span className="hand">never see.</span>
                </span>
              </span>
            </h1>
            <p className="lead">
              LostError scans Python code that uses the OpenAI or Anthropic SDK. It finds cut-off answers and swallowed
              errors before they reach your users.
            </p>
            <div className="acts">
              <CopyButton />
              <a className="btn" href={REPO}>View on GitHub</a>
            </div>
            <p className="hint">Early release, Python only. Move around: there are errors hiding here.</p>
          </div>
          <svg className="big" id="big" viewBox="4 0 88 64" aria-hidden="true">
            <g className="op">
              <path id="cl" d="M40 7L11 32L40 57" fill="none" stroke="#FFA8C5" strokeWidth="9" />
              <path id="cr" d="M56 7L85 32L56 57" fill="none" stroke="#FFA8C5" strokeWidth="9" />
              <g id="pup">
                <rect id="pr0" x="36" y="20" width="24" height="24" fill="#FF6A3D" />
                <text id="pt" x="48" y="34.8" textAnchor="middle" fontSize="5.2" fontWeight="600" fill="#1A1718" style={{ fontFamily: "var(--mono)" }}>
                  length
                </text>
              </g>
            </g>
          </svg>
        </div>
        <div className="flood" id="flood" aria-hidden="true">
          <p>
            <span>So where</span>
            <span>do they go?</span>
          </p>
        </div>
      </div>
    </section>
  );
}
