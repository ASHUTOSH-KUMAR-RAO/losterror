import type { MetadataRoute } from "next";
import { PAGES } from "@/lib/docs";
import { SITE } from "@/lib/site";

export default function sitemap(): MetadataRoute.Sitemap {
  return ["", ...PAGES.map((page) => page[1])].map((path) => ({ url: new URL(path, SITE).href }));
}
