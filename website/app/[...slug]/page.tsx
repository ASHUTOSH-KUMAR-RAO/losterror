import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { Footer } from "@/components/Footer";
import { CopyCode } from "@/components/CopyCode";
import { Reading } from "@/components/Reading";
import { Spy } from "@/components/Spy";
import { ChangelogPage, RulePage, RulesPage } from "@/components/Wide";
import { PAGES, render } from "@/lib/docs";
import "./reading.css";

type Props = { params: Promise<{ slug: string[] }> };

const LAYOUTS = { docs: Reading, rules: RulesPage, rule: RulePage, changelog: ChangelogPage };

export const dynamicParams = false;

export function generateStaticParams() {
  return PAGES.map((page) => ({ slug: page[1].split("/") }));
}

async function find(params: Props["params"]) {
  return render((await params).slug.join("/")) ?? notFound();
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { title, description, path } = await find(params);
  const full = `${title} · LostError`;
  // Setting openGraph here drops the root image, so it is named again.
  const images = ["/opengraph-image.png"];
  return {
    title: full,
    description,
    alternates: { canonical: `/${path}` },
    openGraph: { title: full, description, url: `/${path}`, siteName: "LostError", type: "article", images },
    twitter: { card: "summary_large_image", title: full, description, images },
  };
}

export default async function Page({ params }: Props) {
  const page = await find(params);
  const Layout = LAYOUTS[page.kind];
  return (
    <>
      <div className="plusbg" aria-hidden="true" />
      <Layout page={page} />
      <CopyCode />
      {/* A new page has new headings to watch. */}
      <Spy key={page.path} />
      <Footer />
    </>
  );
}
