// The full-width pages: the rules, one rule, and the changelog.
import type { ReactNode } from "react";
import type { Doc } from "@/lib/docs";
import { Contents, Md, PageEnd, Pocket } from "./Parts";
import { Search } from "./Search";
import { SIMS } from "./Sims";

/** The big title, with search beside it on a wide screen. */
function Head({ page, children }: { page: Doc; children?: ReactNode }) {
  return (
    <header className="pagehead">
      <div className="headrow">
        <Md html={page.hero} />
        <Search />
      </div>
      <Pocket page={page} />
      {children}
    </header>
  );
}

const Full = ({ kind, children }: { kind: string; children: ReactNode }) => (
  <div className={`wrap full ${kind}`}>
    <main id="main">{children}</main>
  </div>
);

/** The longer guidance below a page, one band for each section. */
const Bands = ({ page }: { page: Doc }) => (
  <div className="bands">
    {page.extra.map((section) => (
      <Md key={section.id} className={`band ${section.id}`} html={section.html} />
    ))}
  </div>
);

export function RulesPage({ page }: { page: Doc }) {
  // Rose, dark and cream, as on the home page.
  const tones = ["c2", "c1", "c3"];
  return (
    <Full kind="rulespage">
      <article>
        <Head page={page}>
          <Md className="lead" html={page.intro} />
        </Head>
        <div className="cards">
          {page.sections.map((section, i) => {
            const id = /^le\d{3}/.exec(section.id)?.[0].toUpperCase() as keyof typeof SIMS | undefined;
            return (
              <div key={section.id} className={`card ${tones[i % 3]}`}>
                <Md className="t" html={section.html} />
                {id && SIMS[id] && <div className="sim" aria-hidden="true">{SIMS[id]}</div>}
              </div>
            );
          })}
        </div>
        <Bands page={page} />
      </article>
    </Full>
  );
}

export function RulePage({ page }: { page: Doc }) {
  // The first two sections are the before and the after, side by side.
  const [before, after, ...rest] = page.sections;
  return (
    <Full kind={`rulepage ${page.path.slice("rules/".length)}`}>
      <article>
        <Head page={page}>
          <Md className="lead" html={page.intro} />
          <nav className="chips" aria-label="On this page" data-spy>
            <Contents page={page} />
          </nav>
        </Head>
        <div className="compare">
          <Md className="before" html={before!.html} />
          <Md className="after" html={after!.html} />
        </div>
        <Md className="text" html={rest.map((s) => s.html).join("")} />
      </article>
      <PageEnd page={page} />
    </Full>
  );
}

export function ChangelogPage({ page }: { page: Doc }) {
  return (
    <Full kind="changelogpage">
      <article>
        <Head page={page}>
          <Md className="lead" html={page.intro} />
        </Head>
        <ol className="timeline">
          {page.sections.map((section) => (
            <li key={section.id} className={section.id === "planned" || section.id === "unreleased" ? `${section.id}-entry` : "release"}>
              {/* "0.1.0 - 2026-12-26": the date goes on its own line. */}
              <Md html={section.html.replace(/ - (\d{4}-\d\d-\d\d)<\/h2>/, ' <time datetime="$1">$1</time></h2>')} />
            </li>
          ))}
        </ol>
        <Bands page={page} />
      </article>
    </Full>
  );
}
