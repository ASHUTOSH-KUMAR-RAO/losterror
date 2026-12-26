// Read at build time only. These files hold what losterror 0.1.0 really reads
// and prints; CI runs the scanner again and compares.
import { readFileSync } from "node:fs";
import { join } from "node:path";

const read = (path: string) => readFileSync(join(process.cwd(), "samples", path), "utf8").trimEnd();

/** The streaming loop and its handler, as in the sample file. */
function loop(source: string): string[] {
  const lines = source.split("\n");
  const from = lines.findIndex((line) => line.includes("async for chunk"));
  const to = lines.findIndex((line) => line.startsWith("@app.post"));
  const body = lines.slice(from, to).join("\n").trimEnd().split("\n");
  return body.map((line) => line.slice(4));
}

export function samples() {
  const broken = loop(read("broken/app.py"));
  const fixed = loop(read("fixed/app.py"));
  const report = read("output/project.txt").split("\n");
  const findings = report.flatMap((line, i) =>
    /^(warning|error) LE\d/.test(line) ? [{ head: line, message: report[i + 1] ?? "" }] : [],
  );
  const summary = report.slice(report.findIndex((line) => line.startsWith("✗"))).join(" ").replace(/\s+/g, " ");
  return { broken, fixed, findings, summary, workflow: read("output/workflow.yml") };
}

export type Samples = ReturnType<typeof samples>;
