"use client";

import { useInView } from "motion/react";
import { useAnimate } from "motion/react-mini";
import { useEffect } from "react";
import { REDUCED } from "@/lib/motion";
import { REPO } from "@/lib/site";
import { CopyButton } from "./CopyButton";

export function End() {
  const [word, animate] = useAnimate<HTMLSpanElement>();
  const seen = useInView(word, { once: true, amount: 0.9 });

  // The last words are written in from left to right.
  useEffect(() => {
    if (seen && word.current && !matchMedia(REDUCED).matches) {
      animate(word.current, { clipPath: ["inset(-20% 100% -20% -8%)", "inset(-20% -12% -20% -8%)"] }, { duration: 1.1, ease: "easeOut" });
    }
  }, [seen, animate, word]);

  return (
    <section className="pad plus" aria-labelledby="end-title">
      <div className="wrap grid items-center gap-10 md:grid-cols-[1.4fr_1fr] md:gap-12">
        <div>
          <h2 id="end-title" className="!text-[clamp(40px,6.4vw,94px)]">
            See what your app <span ref={word} className="hand inline-block px-1 py-2">isn’t saying.</span>
          </h2>
          <div className="acts mt-8 flex flex-wrap gap-3">
            <CopyButton />
            <a className="btn" href={REPO}>View on GitHub</a>
          </div>
        </div>
        <div className="term">
          <p>Or install it. It needs Python 3.11 or newer.</p>
          <pre>{"pipx install losterror\n# or: pip install losterror\nlosterror scan ."}</pre>
        </div>
      </div>
    </section>
  );
}
