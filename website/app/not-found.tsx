import type { Metadata } from "next";
import Link from "next/link";
import { LostPieces } from "@/components/LostPieces";

export const metadata: Metadata = { title: "404: this page got lost" };

export default function NotFound() {
  return (
    <LostPieces>
      <h1>
        This page got <span className="hand">lost.</span>
      </h1>
      <p className="lead">Pick up the pieces and throw them around, or head back.</p>
      <Link className="btn" href="/">Take me home</Link>
    </LostPieces>
  );
}
