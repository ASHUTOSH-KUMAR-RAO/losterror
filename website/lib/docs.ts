// Read at build time only. Every reading page is one of the repository's
// Markdown files, rendered; the site holds no copy of the text.
import { Marked, type Tokens } from "marked";
import { readFileSync } from "node:fs";
import { join, posix } from "node:path";
import { codeLines, marker } from "./code";
import { REPO } from "./site";

/** Address, file and name in the sidebar, in reading order. */
export const PAGES = [
  ["Docs", "docs", "docs/README.md", "Overview"],
  ["Docs", "docs/install", "docs/install.md", "Install"],
  ["Docs", "docs/quick-start", "docs/quick-start.md", "Quick start"],
  ["Docs", "docs/configuration", "docs/configuration.md", "Configuration"],
  ["Docs", "docs/ignoring", "docs/ignoring.md", "Ignoring a finding"],
  ["Docs", "docs/output-formats", "docs/output-formats.md", "Output formats"],
  ["Docs", "docs/json-output", "docs/json-output.md", "JSON output"],
  ["Docs", "docs/github-action", "docs/github-action.md", "GitHub Action"],
  ["Docs", "docs/limits", "docs/limits.md", "Limits"],
  ["Rules", "rules", "docs/rules/README.md", "All rules"],
  ["Rules", "rules/LE001", "docs/rules/LE001.md", "LE001"],
  ["Rules", "rules/LE003", "docs/rules/LE003.md", "LE003"],
  ["Project", "changelog", "CHANGELOG.md", "Changelog"],
] as const;

export type Path = (typeof PAGES)[number][1];

// The website builds inside the repository, one folder down.
const read = (file: string) => readFileSync(join(process.cwd(), "..", file), "utf8").replace(/\r\n/g, "\n");

const ESCAPES: Record<string, string> = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" };
const escape = (text: string) => text.replace(/[&<>"]/g, (c) => ESCAPES[c]!);

/** Markdown marks off, for titles, descriptions and search. */
const plain = (markdown: string) =>
  markdown
    .replace(/^```.*$/gm, " ")
    .replace(/!?\[([^\]]*)\](\([^)]*\)|\[[^\]]*\])?/g, "$1")
    .replace(/^\s*\|?[-| :]+\|\s*$/gm, " ")
    .replace(/[`*|]|^#+ |^- /gm, "")
    .replace(/\s+/g, " ")
    .trim();

/** The anchor GitHub gives a heading. */
const slug = (text: string) =>
  text
    .toLowerCase()
    .replace(/[^\p{L}\p{N} _-]/gu, "")
    .replace(/ /g, "-");

/**
 * Where a link in `file` leads on the site. A file with a page goes there, any
 * other file of the repository to GitHub, and an address outside both nowhere,
 * apart from the two installers' own documentation.
 */
/** The official uv and pipx docs: the only places but GitHub a page may lead. */
function installer(href: string) {
  const url = URL.parse(href);
  if (url?.protocol !== "https:" || url.username || url.password || url.port) return false;
  return (url.host === "docs.astral.sh" && url.pathname.startsWith("/uv/")) || url.host === "pipx.pypa.io";
}

function target(href: string, file: string): string | null {
  if (href.startsWith("#")) return href;
  const inRepo = href.startsWith(`${REPO}/blob/main/`) ? href.slice(`${REPO}/blob/main/`.length) : null;
  if (installer(href)) return new URL(href).href;
  if (/^[a-z]+:/i.test(href) && inRepo === null) return href === REPO || href.startsWith(`${REPO}/`) ? href : null;
  const [path = "", anchor] = (inRepo ?? posix.join(posix.dirname(file), href)).split("#");
  const page = PAGES.find((p) => p[2] === path);
  const hash = anchor ? `#${anchor}` : "";
  return page ? `/${page[1]}${hash}` : `${REPO}/blob/main/${path}${hash}`;
}

/** The overview's list as cards, the quick start first. */
function cards(html: string) {
  return html.replace(/<ul>\n([\s\S]*?)<\/ul>/, (_, list: string) => {
    const items = [...list.matchAll(/<li>(<a [^>]*>[^<]*<\/a>): ([\s\S]*?)<\/li>/g)].map(
      ([, link, text]) => `<li>${link}<p>${text![0]!.toUpperCase()}${text!.slice(1)}</p></li>`,
    );
    const start = items.findIndex((item) => item.includes('href="/docs/quick-start"'));
    items.unshift(...items.splice(start, 1));
    return `<ul class="cards">${items.join("")}</ul>`;
  });
}

export type Heading = { depth: number; id: string; text: string };

/** `source`, the text of `file`, as safe HTML. */
export function toHtml(source: string, file: string) {
  const headings: Heading[] = [];
  const used = new Map<string, number>();
  const marks = marker(source, file);
  let section = "";

  const marked = new Marked({
    // After a literal <pre>, <a> or <style>, marked emits the text that follows
    // as it is. Text is always escaped here.
    walkTokens: (token) => {
      if (token.type === "text") token.escaped = false;
    },
    renderer: {
      heading({ tokens, depth, text }: Tokens.Heading) {
        const name = plain(text);
        const base = slug(name);
        const seen = used.get(base) ?? 0;
        used.set(base, seen + 1);
        const id = seen ? `${base}-${seen}` : base;
        if (depth === 2) section = name;
        if (depth === 2 || depth === 3) headings.push({ depth, id, text: name });
        return `<h${depth} id="${id}">${this.parser.parseInline(tokens)}</h${depth}>\n`;
      },
      link({ href, tokens }: Tokens.Link) {
        const to = target(href, file);
        const inner = this.parser.parseInline(tokens);
        return to ? `<a href="${escape(to)}">${inner}</a>` : inner;
      },
      code({ text, lang = "" }: Tokens.Code) {
        const button = '<button type="button" data-copy>Copy</button>';
        const name = lang ? ` class="language-${escape(lang)}"` : "";
        const pre = `<pre tabindex="0"><code${name}>${codeLines(text, lang, marks(text, lang, section), escape)}</code></pre>`;
        // One line has its button beside it; a block has it above.
        return text.includes("\n") ? `<div class="code">${button}${pre}</div>\n` : `<div class="code one">${pre}${button}</div>\n`;
      },
      // Each cell knows its column, so that a phone can stack a row.
      table({ header, rows }: Tokens.Table) {
        const inner = (cell: Tokens.TableCell) => this.parser.parseInline(cell.tokens);
        const head = header.map((c) => `<th role="columnheader">${inner(c)}</th>`).join("");
        const body = rows
          .map((row) => `<tr role="row">${row.map((c, i) => `<td role="cell" data-label="${escape(plain(header[i]!.text))}">${inner(c)}</td>`).join("")}</tr>`)
          .join("");
        return `<div class="scroll" tabindex="0"><table role="table"><thead role="rowgroup"><tr role="row">${head}</tr></thead><tbody role="rowgroup">${body}</tbody></table></div>\n`;
      },
      html: ({ text }: Tokens.HTML | Tokens.Tag) => escape(text),
      // No page has a picture, and one could load from anywhere: the words only.
      image: ({ text }: Tokens.Image) => escape(text),
    },
  });

  let html = marked.parse(source, { async: false });
  // Both work on the finished HTML, where every word is already escaped.
  if (file === "docs/README.md") html = cards(html);
  if (file === "docs/rules/README.md") html = html.replace(/<p>Severity: (error|warning)\.<\/p>/g, '<p><span class="badge $1">Severity: $1</span></p>');
  return { html, headings };
}

export function render(path: string) {
  const page = PAGES.find((p) => p[1] === path);
  if (!page) return null;
  const file = page[2];
  const source = read(file);
  const { html, headings } = toHtml(source, file);
  const title = plain(/^# (.+)$/m.exec(source)![1]!);
  // The first paragraph that says something about the page.
  const lead = plain(
    source
      .split(/\n{2,}/)
      .find((block) => !/^(#|```|\||Severity:)/.test(block)) ?? title,
  );
  const description = lead.length > 160 ? `${lead.slice(0, 157).replace(/\s+\S*$/, "")}...` : lead;
  return { path: page[1], group: page[0], file, title, description, html, headings, source };
}

/** One entry for each section of each page. */
export function searchIndex() {
  return PAGES.flatMap(([, path]) => {
    const { title, source } = render(path)!;
    const used = new Map<string, number>();
    let fence = false;
    const sections = [{ heading: "", id: "", text: [] as string[] }];
    for (const line of source.split("\n")) {
      if (line.startsWith("```")) fence = !fence;
      const found = !fence && /^(#{1,3}) (.+)$/.exec(line);
      if (!found) {
        sections.at(-1)!.text.push(line);
        continue;
      }
      const name = plain(found[2]!);
      const base = slug(name);
      const seen = used.get(base) ?? 0;
      used.set(base, seen + 1);
      if (found[1] !== "#") sections.push({ heading: name, id: seen ? `${base}-${seen}` : base, text: [] });
    }
    return sections.map((s) => ({ title, heading: s.heading, href: `/${path}${s.id && `#${s.id}`}`, text: plain(s.text.join("\n")) }));
  });
}
