// Read at build time only. Every reading page is one of the repository's
// Markdown files, rendered; the site holds no copy of the text.
import { Marked, type Tokens } from "marked";
import { readFileSync } from "node:fs";
import { join, posix } from "node:path";
import { codeLines, marker } from "./code";
import { PAGES, PARTS } from "./pages";
import { REPO } from "./site";

export { PAGES };
export type Path = (typeof PAGES)[number][1];

// The website builds inside the repository, one folder down.
const read = (file: string) => readFileSync(join(process.cwd(), "..", file), "utf8").replace(/\r\n/g, "\n");

const ESCAPES: Record<string, string> = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" };
const escape = (text: string) => text.replace(/[&<>"]/g, (c) => ESCAPES[c]!);

/** Markdown marks off, for titles, descriptions and search. */
const plain = (markdown: string) =>
  markdown
    .replace(/^```.*$/gm, " ")
    .replace(/^> ?(\[!(NOTE|WARNING)\])?/gm, "")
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
  const page = PARTS[path] ?? PAGES.find((p) => p[2] === path)?.[1];
  const hash = anchor ? `#${anchor}` : "";
  return page ? `/${page}${hash}` : `${REPO}/blob/main/${path}${hash}`;
}

/** The overview: its scan in a terminal, and each section's list as a path. */
function overview(html: string) {
  const [intro = "", ...paths] = html.split(/(?=<h2 )/);
  // Only the command is for copying: its output is not.
  const command = intro.replace(/(<div class="code">)<button [^>]*>Copy<\/button>/, "$1");
  const terminal = command.replace(/(<div class="code[\s\S]*)$/, '<div class="term">$1</div>');
  const items = paths.map((path) =>
    path.replace(
      /<li>(<a [^>]*>[^<]*<\/a>): ([\s\S]*?)<\/li>/g,
      (_, link: string, text: string) => `<li>${link}<span>${text[0]!.toUpperCase()}${text.slice(1)}</span></li>`,
    ),
  );
  if (!paths.length) return terminal;
  return `${terminal}<div class="paths">${items.map((path) => `<div>${path}</div>`).join("")}</div>`;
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
        // "cut-off" never breaks at its hyphen. Text in a tag is left alone.
        const inner = this.parser.parseInline(tokens).replace(/cut-off(?![^<>]*>)/gi, '<span class="whole">$&</span>');
        return `<h${depth} id="${id}">${inner}</h${depth}>\n`;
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
      // "> [!NOTE]" is a callout, as on GitHub. Any other quote is a screen.
      blockquote({ tokens }: Tokens.Blockquote) {
        const inner = this.parser.parse(tokens);
        const found = /^<p>\[!(NOTE|WARNING)\]\s*/.exec(inner);
        if (!found) return `<blockquote class="screen">${inner}</blockquote>\n`;
        const kind = found[1] === "NOTE" ? "Note" : "Warning";
        return `<aside class="callout ${kind.toLowerCase()}"><p class="kind">${kind}</p><p>${inner.slice(found[0].length)}</aside>\n`;
      },
      // No page has a picture, and one could load from anywhere: the words only.
      image: ({ text }: Tokens.Image) => escape(text),
    },
  });

  let html = marked.parse(source, { async: false });
  // Both work on the finished HTML, where every word is already escaped.
  if (file === "docs/README.md") html = overview(html);
  if (file.startsWith("docs/rules/")) html = html.replace(/<p>Severity: (error|warning)\.<\/p>/g, '<p><span class="badge $1">Severity: $1</span></p>');
  return { html, headings };
}

export type Section = { id: string; html: string };

export function render(path: string) {
  const at = PAGES.findIndex((p) => p[1] === path);
  const page = PAGES[at];
  if (!page) return null;
  const file = page[2];
  const source = read(file);
  const { html, headings } = toHtml(source, file);
  const title = plain(/^# (.+)$/m.exec(source)![1]!);
  // The first paragraph that says something about the page.
  const lead = plain(
    source
      .split(/\n{2,}/)
      .find((block) => !/^(#|```|\||>|Severity:)/.test(block)) ?? title,
  );
  const description = lead.length > 160 ? `${lead.slice(0, 157).replace(/\s+\S*$/, "")}...` : lead;
  const kind: "rules" | "rule" | "changelog" | "docs" = path === "rules" ? "rules" : path.startsWith("rules/") ? "rule" : path === "changelog" ? "changelog" : "docs";
  // The title, what comes before the first section, and the sections. Only the
  // renderer can write a tag, so these cuts fall where the headings are.
  const [first = "", ...rest] = kind === "docs" && path === "docs" ? [html] : html.split(/(?=<h2 )/);
  const end = first.indexOf("</h1>") + "</h1>".length;
  const sections: Section[] = rest.map((part) => ({ id: /^<h2 id="([^"]*)"/.exec(part)![1]!, html: part }));
  // Neighbours in reading order, among pages of the same sort.
  const near = (i: number) => {
    const other = PAGES[i];
    const same = other && other[1].split("/")[0] === path.split("/")[0];
    return same ? { href: `/${other[1]}`, label: other[3] } : null;
  };
  // What the files of PARTS add below the page. Output is not for copying.
  const parts = Object.keys(PARTS)
    .filter((part) => PARTS[part] === path)
    .map((part) => ({ source: read(part), ...toHtml(read(part), part) }));
  const extra: Section[] = parts.flatMap((part) =>
    part.html
      .replace(/<button type="button" data-copy>Copy<\/button>(?=<pre tabindex="0"><code>)/g, "")
      // The same for a single line, whose button follows it.
      .replace(/(<pre tabindex="0"><code>(?:(?!<\/pre>)[\s\S])*<\/pre>)<button type="button" data-copy>Copy<\/button>/g, "$1")
      .split(/(?=<h2 )/)
      .slice(1)
      .map((html) => ({ id: /^<h2 id="([^"]*)"/.exec(html)![1]!, html })),
  );
  return {
    path: page[1],
    kind,
    file,
    title,
    description,
    hero: first.slice(0, end),
    intro: first.slice(end),
    sections,
    extra,
    headings: [...headings, ...parts.flatMap((part) => part.headings)],
    source: [source, ...parts.map((part) => part.source)].join("\n"),
    previous: near(at - 1),
    next: near(at + 1),
  };
}

export type Doc = NonNullable<ReturnType<typeof render>>;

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
