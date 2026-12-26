import { BeforeAfter } from "@/components/BeforeAfter";
import { End } from "@/components/End";
import { Faq } from "@/components/Faq";
import { Footer } from "@/components/Footer";
import { Hero } from "@/components/Hero";
import { Privacy } from "@/components/Privacy";
import { PullRequest } from "@/components/PullRequest";
import { Rules } from "@/components/Rules";
import { SmoothScroll } from "@/components/SmoothScroll";
import { Story } from "@/components/Story";
import { samples } from "@/lib/samples";

export default function Home() {
  const { broken, fixed, findings, summary, workflow } = samples();
  return (
    <>
      <SmoothScroll />
      <main id="main">
        <Hero />
        <Story broken={broken} fixed={fixed} finding={findings[0]!} />
        <BeforeAfter broken={broken} fixed={fixed} />
        <Rules findings={findings} />
        <Privacy findings={findings} summary={summary} />
        <PullRequest workflow={workflow} />
        <Faq />
        <End />
      </main>
      <Footer />
    </>
  );
}
