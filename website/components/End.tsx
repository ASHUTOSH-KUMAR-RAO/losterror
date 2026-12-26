import { REPO } from "@/lib/site";
import { CopyButton } from "./CopyButton";

export function End() {
  return (
    <section className="end" id="end" aria-labelledby="end-title">
      <div className="wrap">
        <h2 id="end-title">
          See what your app
          <br />
          <span className="hand" id="hand">isn’t saying.</span>
        </h2>
        <div className="acts">
          <CopyButton />
          <a className="btn" href={REPO}>View on GitHub</a>
        </div>
        <p className="install">Or: pipx install losterror, or pip install losterror. It needs Python 3.11 or newer.</p>
      </div>
    </section>
  );
}
