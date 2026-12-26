export const clamp = (v: number, a = 0, b = 1) => Math.max(a, Math.min(b, v));
/** Smoother step from 0 to 1 as p goes from a to b. */
export const E = (p: number, a: number, b: number) => {
  const t = clamp((p - a) / (b - a));
  return t * t * t * (t * (t * 6 - 15) + 10);
};
export const mix = (a: number, b: number, t: number) => a + (b - a) * t;
export const $ = <T extends Element = HTMLElement>(s: string, root: ParentNode = document) => root.querySelector<T>(s)!;
export const $$ = <T extends Element = HTMLElement>(s: string, root: ParentNode = document) => [...root.querySelectorAll<T>(s)];
export const at = (e: Element, attributes: Record<string, string | number>) => {
  for (const [name, value] of Object.entries(attributes)) e.setAttribute(name, String(value));
};
export const font = (name: "--f-mono" | "--f-sans") => getComputedStyle(document.body).getPropertyValue(name) || "monospace";
