import type { Doc } from "@/lib/docs";
import { Contents, Md, PageEnd, PageList, Pocket } from "./Parts";
import { Search } from "./Search";

/** A documentation page: the sidebar, the text and its table of contents. */
export function Reading({ page }: { page: Doc }) {
  return (
    <div className={`wrap reading ${page.path === "docs" ? "overview" : ""}`}>
      <div className="docnav">
        <Search />
        <nav aria-label="Documentation">
          <PageList current={page.path} />
        </nav>
      </div>
      {page.headings.length > 1 && page.path !== "docs" && (
        <div className="toc">
          <nav className="wide" aria-label="On this page" data-spy>
            <p>On this page</p>
            <Contents page={page} />
          </nav>
          <details className="narrow">
            <summary>On this page</summary>
            <nav aria-label="On this page" data-spy>
              <Contents page={page} />
            </nav>
          </details>
        </div>
      )}
      <main id="main">
        <article>
          <Md html={page.hero} />
          <Pocket page={page} />
          <Md className="text" html={page.intro + page.sections.map((s) => s.html).join("")} />
        </article>
        <PageEnd page={page} />
      </main>
    </div>
  );
}
