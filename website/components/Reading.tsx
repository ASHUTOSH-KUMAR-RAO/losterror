import { PAGES, type render } from "@/lib/docs";
import { CopyCode } from "./CopyCode";
import { Search } from "./Search";

type Doc = NonNullable<ReturnType<typeof render>>;

/** A page for reading: the sidebar, the text and its table of contents. */
export function Reading({ page }: { page: Doc }) {
  const groups = [...new Set(PAGES.map((p) => p[0]))];
  const list = groups.map((group) => (
    <div key={group}>
      <p>{group}</p>
      <ul>
        {PAGES.filter((p) => p[0] === group).map(([, path, , label]) => (
          <li key={path}>
            <a href={`/${path}`} aria-current={path === page.path ? "page" : undefined}>
              {label}
            </a>
          </li>
        ))}
      </ul>
    </div>
  ));
  const contents = (
    <ul>
      {page.headings.map((h) => (
        <li key={h.id} className={h.depth === 3 ? "sub" : undefined}>
          <a href={`#${h.id}`}>{h.text}</a>
        </li>
      ))}
    </ul>
  );
  const toc = page.headings.length > 1;
  return (
    <div className="wrap reading">
      <div className="docnav">
        <Search />
        <nav className="wide" aria-label="Documentation">{list}</nav>
        <details className="narrow">
          <summary>All pages</summary>
          <nav aria-label="Documentation">{list}</nav>
        </details>
      </div>
      {toc && (
        <div className="toc">
          <nav className="wide" aria-label="On this page">
            <p>On this page</p>
            {contents}
          </nav>
          <details className="narrow">
            <summary>On this page</summary>
            <nav aria-label="On this page">{contents}</nav>
          </details>
        </div>
      )}
      <main id="main">
        {/* The Markdown is the repository's own, and raw HTML in it is escaped. */}
        <article className={`md ${page.path === "rules" ? "rulelist" : ""}`} dangerouslySetInnerHTML={{ __html: page.html }} />
      </main>
      <CopyCode />
    </div>
  );
}
