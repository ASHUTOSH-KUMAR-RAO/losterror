/** A heading whose lines rise into place as it arrives. */
export function Lines({ lines, id }: { lines: string[]; id?: string }) {
  return (
    <h2 id={id} className="rv">
      {lines.map((line) => (
        <span key={line} className="up">
          <span>{line}</span>
        </span>
      ))}
    </h2>
  );
}
