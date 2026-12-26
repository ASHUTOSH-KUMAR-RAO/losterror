import { Fragment } from "react";
import { CodeEye } from "./CodeEye";

/** The big words that run sideways as the page scrolls. */
export function Running() {
  return (
    <div className="run" id="run" aria-hidden="true">
      <div>
        {["caught", "dropped", "cut off"].map((word) => (
          <Fragment key={word}>
            {word}
            <CodeEye />
          </Fragment>
        ))}
        caught
      </div>
      <div>unseen unheard unhandled unseen</div>
    </div>
  );
}
