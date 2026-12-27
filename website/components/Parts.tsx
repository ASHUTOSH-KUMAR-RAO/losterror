// What the three kinds of reading page share.
import { type Doc, PAGES } from "@/lib/docs";
import { REPO } from "@/lib/site";
import { Search } from "./Search";

/** Markdown from the repository, as HTML. Raw HTML in it is escaped by lib/docs. */
export function Md({ html, className = "" }: { html: string; className?: string }) {
  return <div className={`md ${className}`} dangerouslySetInnerHTML={{ __html: html }} />;
}

export function PageList({ current }: { current: string }) {
  return [...new Set(PAGES.map((p) => p[0]))].map((group) => (
    <div key={group}>
      <p>{group}</p>
      <ul>
        {PAGES.filter((p) => p[0] === group).map(([, path, , label]) => (
          <li key={path}>
            <a href={`/${path}`} aria-current={path === current ? "page" : undefined}>
              {label}
            </a>
          </li>
        ))}
      </ul>
    </div>
  ));
}

export function Contents({ page }: { page: Doc }) {
  return (
    <ul>
      {page.headings.map((h) => (
        <li key={h.id} className={h.depth === 3 ? "sub" : undefined}>
          <a href={`#${h.id}`}>{h.text}</a>
        </li>
      ))}
    </ul>
  );
}

/** A phone's one control: search, this page's sections and every page. */
export function Pocket({ page }: { page: Doc }) {
  return (
    <details className="narrow pocket">
      <summary>Search and contents</summary>
      <Search />
      {page.headings.length > 1 && (
        <nav aria-label="On this page" data-spy>
          <p>On this page</p>
          <Contents page={page} />
        </nav>
      )}
      <nav aria-label="Documentation">
        <PageList current={page.path} />
      </nav>
    </details>
  );
}

/** Where to go next, and where to change the text. */
export function PageEnd({ page }: { page: Doc }) {
  return (
    <div className="pageend">
      {(page.previous || page.next) && (
        <nav aria-label="Previous and next page">
          {page.previous && (
            <a className="prev" href={page.previous.href}>
              <small>Previous</small>
              {page.previous.label}
            </a>
          )}
          {page.next && (
            <a className="next" href={page.next.href}>
              <small>Next</small>
              {page.next.label}
            </a>
          )}
        </nav>
      )}
      <a className="edit" href={`${REPO}/edit/main/${page.file}`}>Edit on GitHub</a>
    </div>
  );
}
