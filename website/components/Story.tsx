import { STORY } from "@/lib/engine/story";

export function Story() {
  return (
    <section className="story ov" id="story" aria-labelledby="story-title">
      <p className="sr">{STORY}</p>
      <div className="stage">
        <div className="wrap">
          <h2 className="kick" id="story-title">The life of half an answer</h2>
          <p className="cap" id="cap" aria-hidden="true" />
          <svg id="scene" aria-hidden="true" style={{ fontFamily: "var(--sans)" }} />
          <div className="bar" aria-hidden="true">
            <i id="bar" />
          </div>
        </div>
      </div>
    </section>
  );
}
