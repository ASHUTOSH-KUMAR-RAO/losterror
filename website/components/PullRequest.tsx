import { Lines } from "./Lines";

const FOUND = "LostError 0.1.0: 2 finding(s), 0 file(s) not checked.";

export function PullRequest({ workflow }: { workflow: string }) {
  return (
    <section id="action" aria-label="GitHub Action">
      <div className="wrap act">
        <div className="actl">
          <Lines lines={["Catch it in the", "pull request"]} />
          <p className="lead">
            Add the GitHub Action. It keeps one comment up to date on every push. An error fails the job, so a required
            check stops the merge.
          </p>
          <div className="yml">
            <div>.github/workflows/losterror.yml</div>
            <pre>{workflow}</pre>
          </div>
        </div>
        <div className="prw" id="prw">
          <div className="prs">
            <div className="pr s1 s2" id="pr">
              <h3 className="fal">Add streaming to the chat endpoint</h3>
              <div className="row fal">
                <span className="ic" aria-hidden="true" />
                <span id="chk" data-found={FOUND}>{FOUND}</span>
              </div>
              <div className="cmt" id="cmt">
                <div className="hd fal">
                  <b>github-actions</b> commented
                </div>
                <div className="bd" data-comment>
                  <p className="bh fal text-[19px] leading-tight font-bold">❌ LostError: 2 silent failures in this pull request</p>
                  <p className="path">
                    <span className="fal">token limit</span>
                    <span className="fal">app.py:19</span>
                    <span className="fal lh">reason dropped</span>
                    <span className="fal">user sees half an answer</span>
                  </p>
                  <p className="path">
                    <span className="fal">API error</span>
                    <span className="fal">app.py:21</span>
                    <span className="fal lh">swallowed</span>
                    <span className="fal">user sees half an answer or none</span>
                  </p>
                  <p className="sug fal">{'if chunk.choices[0].finish_reason == "length":\n    yield "\\n\\n[cut off at the token limit]"'}</p>
                </div>
              </div>
              <div className="mrg fal" id="mrg">Merging is blocked</div>
              <div className="clear" id="clr" aria-hidden="true">
                <b>
                  Fixed.
                  <br />0 findings.
                </b>
                <span>Merge pull request</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
