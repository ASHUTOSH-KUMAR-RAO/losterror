"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Collapsible } from "radix-ui";
import { useEffect, useState } from "react";
import { REPO } from "@/lib/site";

const LINKS = [
  ["Docs", "/docs"],
  ["Rules", "/rules"],
  ["Changelog", "/changelog"],
] as const;

export function Nav() {
  const [open, setOpen] = useState(false);
  const path = usePathname();
  const current = (href: string) => (path === href ? "page" : path.startsWith(`${href}/`) ? "true" : undefined);
  useEffect(() => {
    const close = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    addEventListener("keydown", close);
    return () => removeEventListener("keydown", close);
  }, []);
  return (
    <header className="nav">
      <Collapsible.Root open={open} onOpenChange={setOpen} className="wrap">
        <Link className="logo" href="/" prefetch={false} aria-label="LostError home">
          <svg viewBox="0 0 96 64" aria-hidden="true">
            <g className="lid">
              <path d="M40 7L11 32L40 57M56 7L85 32L56 57" fill="none" stroke="#FFA8C5" strokeWidth="10" />
              <rect x="37" y="21" width="22" height="22" fill="#FF6A3D" />
            </g>
          </svg>
          <span>
            <span className="lost">Lost</span>Error
          </span>
        </Link>
        <Collapsible.Trigger className="menu">
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d={open ? "M6 6l12 12M18 6L6 18" : "M4 7h16M4 12h16M4 17h16"} />
          </svg>
          <span className="sr">{open ? "Close" : "Menu"}</span>
        </Collapsible.Trigger>
        <Collapsible.Content forceMount asChild>
          <nav className={`links ${open ? "on" : ""}`} aria-label="Main">
            {LINKS.map(([label, href]) => (
              <a key={label} href={href} aria-current={current(href)} onClick={() => setOpen(false)}>
                {label}
              </a>
            ))}
          </nav>
        </Collapsible.Content>
        <div className="actions">
          <a className="star" href={REPO} target="_blank" rel="noopener noreferrer">
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M12 2.5l2.9 6 6.6.9-4.8 4.6 1.2 6.5L12 17.4l-5.9 3.1 1.2-6.5-4.8-4.6 6.6-.9z" />
            </svg>
            Star<span className="sr"> LostError on GitHub, in a new tab</span>
          </a>
          <a className="ghi" href={REPO} aria-label="GitHub">
            <svg viewBox="0 0 16 16" aria-hidden="true">
              <path d="M8 0a8 8 0 0 0-2.53 15.59c.4.07.55-.17.55-.38v-1.33c-2.23.48-2.7-1.07-2.7-1.07-.36-.93-.89-1.18-.89-1.18-.73-.5.05-.49.05-.49.81.06 1.23.83 1.23.83.72 1.23 1.88.87 2.34.67.07-.52.28-.87.51-1.07-1.78-.2-3.65-.89-3.65-3.95 0-.87.31-1.59.83-2.15-.09-.2-.36-1.02.07-2.12 0 0 .67-.22 2.2.82a7.6 7.6 0 0 1 4 0c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.66 3.95.29.25.54.73.54 1.48v2.2c0 .21.15.46.55.38A8 8 0 0 0 8 0z" />
            </svg>
          </a>
        </div>
      </Collapsible.Root>
    </header>
  );
}
