"use client";

import { useState } from "react";
import type { searchIndex } from "@/lib/docs";

type Entry = ReturnType<typeof searchIndex>[number];

function matches(index: Entry[], query: string) {
  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  if (!words.length) return [];
  const has = (text: string) => words.every((w) => text.toLowerCase().includes(w));
  // A heading that matches says more than a passing mention.
  const rank = (e: Entry) => (has(`${e.title} ${e.heading}`) ? 0 : 1);
  return index
    .filter((e) => has(`${e.title} ${e.heading} ${e.text}`))
    .sort((a, b) => rank(a) - rank(b))
    .slice(0, 8);
}

export function Search() {
  const [query, setQuery] = useState("");
  const [index, setIndex] = useState<Entry[]>();
  const [failed, setFailed] = useState(false);
  // Fetched on first use, so reading a page costs nothing extra.
  const load = () => {
    if (index) return;
    setFailed(false);
    fetch("/search.json")
      .then((r) => (r.ok ? (r.json() as Promise<Entry[]>) : Promise.reject(new Error(r.statusText))))
      .then(setIndex)
      .catch(() => setFailed(true));
  };
  const found = index ? matches(index, query) : [];
  return (
    <form
      role="search"
      className="search"
      onSubmit={(e) => {
        e.preventDefault();
        if (found[0]) location.assign(found[0].href);
      }}
      onKeyDown={(e) => e.key === "Escape" && setQuery("")}
    >
      <input
        type="search"
        aria-label="Search the documentation"
        placeholder="Search"
        value={query}
        onFocus={load}
        onChange={(e) => {
          load();
          setQuery(e.target.value);
        }}
      />
      <p className="sr" aria-live="polite">
        {query && index ? `${found.length} results` : ""}
      </p>
      {query && failed && <p className="none">Search could not load. Try again.</p>}
      {query && index && (
        <div className="results">
          {found.map((e) => (
            <a key={e.href} href={e.href} onClick={() => setQuery("")}>
              <b>{e.heading || e.title}</b>
              {e.heading && <span>{e.title}</span>}
            </a>
          ))}
          {!found.length && <p className="none">Nothing found.</p>}
        </div>
      )}
    </form>
  );
}
