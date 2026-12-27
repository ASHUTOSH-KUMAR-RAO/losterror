import type { Metadata } from "next";
import { BeforeAfter } from "@/components/BeforeAfter";
import { End } from "@/components/End";
import { Faq } from "@/components/Faq";
import { Footer } from "@/components/Footer";
import { Hero } from "@/components/Hero";
import { Privacy } from "@/components/Privacy";
import { PullRequest } from "@/components/PullRequest";
import { Rules } from "@/components/Rules";
import { Running } from "@/components/Running";
import { Scenes } from "@/components/Scenes";
import { Story } from "@/components/Story";
import { samples } from "@/lib/samples";
import { DESCRIPTION, TITLE } from "@/lib/site";

export const metadata: Metadata = {
  alternates: { canonical: "/" },
  // Setting openGraph here replaces the layout's, so it is all named again.
  openGraph: { title: TITLE, description: DESCRIPTION, url: "/", siteName: "LostError", type: "website" },
};

export default function Home() {
  const { broken, fixed, findings, summary, workflow } = samples();
  return (
    <>
      <canvas id="plus" aria-hidden="true" />
      <main id="main">
        <Hero />
        <Story />
        <BeforeAfter broken={broken} fixed={fixed} />
        <Running />
        <Rules findings={findings} />
        <Privacy broken={broken} summary={summary} />
        <PullRequest workflow={workflow} />
        <Faq />
        <End />
      </main>
      <Footer />
      <Scenes broken={broken} fixed={fixed} />
    </>
  );
}
