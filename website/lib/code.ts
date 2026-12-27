// Code blocks: coloured and marked at build time, so the browser gets only spans.
import { createCssVariablesTheme, createHighlighterCoreSync } from "shiki/core";
import { createJavaScriptRegexEngine } from "shiki/engine/javascript";
import javascript from "shiki/langs/javascript.mjs";
import json from "shiki/langs/json.mjs";
import python from "shiki/langs/python.mjs";
import shell from "shiki/langs/shellscript.mjs";
import toml from "shiki/langs/toml.mjs";
import yaml from "shiki/langs/yaml.mjs";

// The colours are CSS variables, set in reading.css from the site's palette.
const theme = createCssVariablesTheme();
const highlighter = createHighlighterCoreSync({
  themes: [theme],
  langs: [javascript, json, python, shell, toml, yaml],
  engine: createJavaScriptRegexEngine(),
});

export type Mark = "bad" | "fix" | undefined;

const LABEL = { bad: "Reported", fix: "Fix" };

/**
 * The lines of a block as HTML. Each span keeps its own newline, so the text of
 * the block, and so what Copy copies, is exactly the source.
 */
export function codeLines(text: string, lang: string, marks: Mark[], escape: (s: string) => string): string {
  const name = lang === "js" ? "javascript" : lang;
  const known = highlighter.getLoadedLanguages().includes(name);
  const lines = known
    ? highlighter
        .codeToTokensBase(text, { lang: name, theme: "css-variables" })
        .map((tokens) => tokens.map((t) => `<span style="color:${escape(t.color ?? "inherit")}">${escape(t.content)}</span>`).join(""))
    : text.split("\n").map(escape);
  return lines
    .map((line, i) => {
      const mark = marks[i];
      const first = mark && marks[i - 1] !== mark;
      const attrs = mark ? ` ${mark}${first ? `" data-label="${LABEL[mark]}` : ""}` : "";
      return `<span class="line${attrs}">${line}${i < lines.length - 1 ? "\n" : ""}</span>`;
    })
    .join("");
}

/**
 * Which lines to mark. On a rule page: the line its comment names as reported,
 * and the lines each fix adds to it. In the quick start: the line the scan below
 * points at, its marker in that output, and the two lines of the fix.
 */
export function marker(source: string, file: string) {
  // Rule pages and fix guides show code before and after a fix.
  const rule = /(^|\/)(rules\/LE\d+|fix-[a-z-]+)\.md$/.test(file);
  const quickStart = file.endsWith("quick-start.md");
  const overview = file === "docs/README.md";
  const named = new Set([...source.matchAll(/app\.py:(\d+)/g)].map((m) => Number(m[1])));
  const bare = (line: string) => line.replace(/\s*# LE\d{3}$/, "").trimEnd();
  const reported: Set<string>[] = [];
  let fixes = 0;
  let python = 0;
  return (text: string, lang: string, section: string): Mark[] => {
    const lines = text.split("\n");
    if (rule && lang === "python" && (section === "Reported" || section.endsWith(": before"))) {
      reported.push(new Set(lines.map(bare)));
      return lines.map((line) => (/# LE\d{3}$/.test(line) ? "bad" : undefined));
    }
    if (rule && lang === "python" && (section === "Fix" || section.endsWith(": after"))) {
      const before = reported[fixes++] ?? reported.at(-1);
      return lines.map((line) => (line.trim() && !before?.has(bare(line)) ? "fix" : undefined));
    }
    if (quickStart && lang === "python") {
      const first = python++ === 0;
      return lines.map((_, i) => (!first ? "fix" : named.has(i + 1) ? "bad" : undefined));
    }
    if ((quickStart || overview) && !lang) return lines.map((line) => (line.startsWith("> ") ? "bad" : undefined));
    return [];
  };
}
