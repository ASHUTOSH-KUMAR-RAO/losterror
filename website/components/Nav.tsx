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
        <Collapsible.Trigger className="menu">{open ? "Close" : "Menu"}</Collapsible.Trigger>
        <Collapsible.Content forceMount asChild>
          <nav className={`links ${open ? "on" : ""}`} aria-label="Main">
            {LINKS.map(([label, href]) => (
              <a key={label} href={href} aria-current={current(href)} onClick={() => setOpen(false)}>
                {label}
              </a>
            ))}
            <a className="gh" href={REPO}>GitHub</a>
          </nav>
        </Collapsible.Content>
      </Collapsible.Root>
    </header>
  );
}
