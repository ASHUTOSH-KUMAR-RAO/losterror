"use client";

import Link from "next/link";
import { Dialog } from "radix-ui";
import { useState } from "react";
import { REPO } from "@/lib/site";
import { CodeEye } from "./CodeEye";

const LINKS = [
  ["Docs", `${REPO}#readme`],
  ["Rules", "/#rules"],
  ["Changelog", `${REPO}/blob/main/CHANGELOG.md`],
] as const;

export function Nav() {
  const [open, setOpen] = useState(false);
  return (
    <header className="sticky top-0 z-20 border-b border-line bg-bg">
      <div className="wrap flex min-h-[68px] items-center justify-between gap-5">
        <Link href="/" className="flex min-h-11 items-center gap-2.5 text-[25px] font-extrabold tracking-tight">
          <CodeEye className="h-[30px] w-[45px]" />
          LostError
        </Link>
        <nav aria-label="Main" className="hidden items-center gap-7 md:flex">
          {LINKS.map(([label, href]) => (
            <a key={label} href={href} className="flex min-h-11 items-center transition-colors hover:text-rose">
              {label}
            </a>
          ))}
          <a href={REPO} className="btn !min-h-11">GitHub</a>
        </nav>
        <Dialog.Root open={open} onOpenChange={setOpen}>
          <Dialog.Trigger className="min-h-11 cursor-pointer rounded-sm border border-line2 px-4 font-semibold md:hidden">
            Menu
          </Dialog.Trigger>
          <Dialog.Portal>
            <Dialog.Overlay className="fixed inset-0 z-30 bg-black/60" />
            <Dialog.Content
              aria-describedby={undefined}
              className="fixed inset-x-0 top-0 z-40 border-b border-line bg-bg pt-3 pb-6"
            >
              <div className="wrap flex flex-col">
                <div className="flex items-center justify-between">
                  <Dialog.Title className="text-sm text-muted">Menu</Dialog.Title>
                  <Dialog.Close className="min-h-11 cursor-pointer rounded-sm border border-line2 px-4 font-semibold">
                    Close
                  </Dialog.Close>
                </div>
                {[...LINKS, ["GitHub", REPO] as const].map(([label, href]) => (
                  <a key={label} href={href} onClick={() => setOpen(false)} className="flex min-h-13 items-center text-[19px]">
                    {label}
                  </a>
                ))}
              </div>
            </Dialog.Content>
          </Dialog.Portal>
        </Dialog.Root>
      </div>
    </header>
  );
}
