import type { Metadata } from "next";
import Link from "next/link";
import { LostPieces } from "@/components/LostPieces";

export const metadata: Metadata = { title: "404: this page got lost" };

export default function NotFound() {
  return (
    <LostPieces>
      <h1 className="text-[clamp(42px,7vw,100px)] leading-none font-extrabold tracking-tighter">
        This page got <span className="hand">lost.</span>
      </h1>
      <p className="lead mt-4 mb-6">Pick up the pieces and throw them around, or head back.</p>
      <Link className="btn" href="/">Take me home</Link>
    </LostPieces>
  );
}
