import { REPO } from "@/lib/site";
import { CopyButton } from "./CopyButton";
import { Eyes } from "./Eyes";

export function Hero() {
  return (
    <section className="hero" aria-labelledby="hero-title">
      <Eyes />
      <div className="wrap pointer-events-none relative grid items-center gap-5 py-10 md:grid-cols-[1.3fr_1fr] md:gap-12">
        <div className="[&_a]:pointer-events-auto [&_button]:pointer-events-auto">
          <h1 data-quiet id="hero-title" className="text-[clamp(40px,5.05vw,76px)] leading-[0.99] font-extrabold tracking-[-0.047em]">
            Find the LLM errors your users <span className="hand">never see.</span>
          </h1>
          <p data-quiet className="lead mt-6 mb-7">
            LostError scans Python code that uses the OpenAI or Anthropic SDK. It finds cut-off answers and swallowed
            errors before they reach your users.
          </p>
          <div data-quiet className="acts flex flex-wrap gap-3">
            <CopyButton />
            <a className="btn" href={REPO}>View on GitHub</a>
          </div>
          <p data-quiet className="mt-5 text-[15px] text-muted">
            Early release, Python only. Move around: there are errors hiding here.
          </p>
        </div>
        <div data-quiet className="order-first w-[min(230px,58%)] md:order-none md:w-full">
          <svg className="codeeye" viewBox="4 0 88 64" aria-hidden="true">
            <g className="open">
              <path d="M40 7L11 32L40 57M56 7L85 32L56 57" fill="none" stroke="#FFA8C5" strokeWidth="9" />
              <rect x="36" y="20" width="24" height="24" fill="#FF6A3D" />
              <text x="48" y="34" textAnchor="middle" fontSize="5.200" fontWeight="600" fill="#1A1718" className="font-mono">
                length
              </text>
            </g>
          </svg>
        </div>
      </div>
    </section>
  );
}
