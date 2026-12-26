import { CodeEye } from "./CodeEye";

/* The sample project that was scanned, and more names to fly in. */
const SCANNED = ["main.py", "api.py", "app.py", "stream.py", "chat.py", "agent.py", "summary.py"];
const FLYING = ["main.py", "app.py", "stream.py", "chat.py", "agent.py", "summary.py", "api.py", "client.py", "prompts.py", "tools.py"];
const POINTS = [
  ["No account, no telemetry.", "The losterror command makes no network calls."],
  ["Reads, never runs.", "Your files are parsed, not executed or imported."],
  ["No AI in the scanner.", "No API key. The same code gives the same result."],
] as const;
/* Keys in each row of the keyboard; 0 is the space-bar row. */
const KEYS = [14, 14, 13, 13, 12, 0];

export function Privacy({ broken, summary }: { broken: string[]; summary: string }) {
  return (
    <section className="priv" id="privacy" aria-labelledby="privacy-title">
      <div className="ps">
        <div className="wrap" id="stg">
          <h2 className="rv" id="privacy-title">
            <span className="up"><span>Your code </span></span>
            <span className="up"><span>never leaves </span></span>
            <span className="sr">your laptop</span>
          </h2>
          <div className="lap" id="lap" aria-hidden="true">
            <div className="rig">
              <div className="shade" />
              <div className="base">
                <div className="hinge" />
                <div className="keys">
                  {KEYS.map((n, row) => (
                    <div key={row}>
                      {n
                        ? Array.from({ length: n }, (_, i) => <i key={i} className={row > 1 && (i === 0 || i === n - 1) ? "w2" : ""} />)
                        : ["", "", "", "w2", "sp", "w2", "", "", ""].map((c, i) => <i key={i} className={c} />)}
                    </div>
                  ))}
                </div>
                <div className="pad3" />
              </div>
              <div className="lip" />
              <div className="edge" />
              <div className="edge e2" />
              <div className="edge e3" />
              <div className="lid3">
                <div className="back">
                  <CodeEye color="#1A1718" block="#1A1718" />
                </div>
                <div className="face">
                  <div className="scrn" id="scrn">
                    <div className="tbar"><i /><i /><i /><span>losterror scan .</span></div>
                    <div className="tb">
                      <div className="fl" id="fl">
                        {SCANNED.map((file) => (
                          <p key={file} className={file === "app.py" ? "er" : ""}>
                            <span>{file}</span>
                            <b>{file === "app.py" ? "2 found" : "ok"}</b>
                          </p>
                        ))}
                      </div>
                      <div className="cd" id="cd">
                        {broken.map((line, i) => (
                          <span key={line} className={line.includes("async for") ? "hot" : ""}>
                            {19 + i}  {line}
                          </span>
                        ))}
                      </div>
                    </div>
                    <i className="beam" id="beam" />
                    <div className="res" id="res">
                      <span>{summary.split(":")[0]!.replace("✗ ", "")}</span>
                      <span>0 files uploaded</span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
          <ul id="pl">
            {POINTS.map(([head, text]) => (
              <li key={head}>
                <b>{head}</b>
                <span>{text}</span>
              </li>
            ))}
          </ul>
        </div>
        <div id="chips" aria-hidden="true">
          <svg>
            {FLYING.map((f) => (
              <line key={f} stroke="#FFA8C5" strokeWidth="2" />
            ))}
          </svg>
          {FLYING.map((f) => (
            <i key={f} className={f === "app.py" ? "x" : ""}>{f}</i>
          ))}
        </div>
      </div>
    </section>
  );
}
