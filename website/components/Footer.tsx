import { REPO } from "@/lib/site";
import { CodeEye } from "./CodeEye";

const COLUMNS = [
  ["Product", [["How it works", "#story"], ["Rules", "#rules"], ["GitHub Action", "#action"], ["Questions", "#faq"]]],
  ["Project", [["GitHub", REPO], ["Changelog", `${REPO}/blob/main/CHANGELOG.md`], ["Report an issue", `${REPO}/issues/new/choose`]]],
] as const;

export function Footer() {
  return (
    <footer className="plus-move border-t border-line">
      <div className="wrap grid grid-cols-2 gap-x-5 gap-y-8 pt-[clamp(52px,7vw,90px)] md:grid-cols-[1.7fr_1fr_1fr_1.2fr] md:gap-10">
        <p className="col-span-2 max-w-[11em] text-[clamp(26px,2.7vw,38px)] leading-[1.08] font-extrabold tracking-tight md:col-span-1">
          Every error deserves to be seen.
        </p>
        {COLUMNS.map(([title, links]) => (
          <nav key={title} aria-label={title}>
            <h2 className="mb-2 !text-base !tracking-normal text-rose">{title}</h2>
            {links.map(([label, href]) => (
              <a key={label} href={href} className="flex min-h-11 w-fit items-center text-lg underline-offset-4 hover:underline">
                {label}
              </a>
            ))}
          </nav>
        ))}
        <a href="/404" className="col-span-2 grid content-start gap-2 self-start border-2 border-rose bg-bg p-5 transition-colors hover:bg-rose hover:text-ink md:col-span-1">
          <b className="text-[42px] leading-none font-extrabold tracking-tight">404</b>
          <span>Visit the page that got lost</span>
        </a>
      </div>
      <p className="wrap mt-12 flex items-center text-[18.5vw] leading-none font-extrabold tracking-[-0.055em] select-none min-[1300px]:text-[240px]" aria-hidden="true">
        LostErr
        <CodeEye className="mt-[0.1em] h-[0.55em] w-[0.7em]" width={13} />r
      </p>
      <div className="wrap flex flex-wrap justify-between gap-x-8 gap-y-1 py-5 text-base">
        <p className="flex min-h-11 flex-wrap items-center gap-x-1.5">
          MIT license. Made by
          <a href="https://github.com/ASHUTOSH-KUMAR-RAO" className="inline-flex min-h-11 items-center underline">Ashutosh Kumar Rao</a>
        </p>
        <a href="#main" className="inline-flex min-h-11 items-center underline">Back to top</a>
      </div>
    </footer>
  );
}
