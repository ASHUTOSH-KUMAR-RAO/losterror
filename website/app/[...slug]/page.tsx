import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { Footer } from "@/components/Footer";
import { Reading } from "@/components/Reading";
import { PAGES, render } from "@/lib/docs";
import "./reading.css";

type Props = { params: Promise<{ slug: string[] }> };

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
  return (
    <>
      <div className="plusbg" aria-hidden="true" />
      <Reading page={page} />
      <Footer />
    </>
  );
}
