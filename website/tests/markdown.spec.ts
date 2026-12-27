import { expect, test } from "@playwright/test";
import { toHtml } from "../lib/docs";

test("raw HTML in Markdown never becomes markup", () => {
  const attack = "<img src=x onerror=alert(1)";
  for (const source of [
    "<script>alert(1)</script>",
    `a ${attack}> b`,
    // An opening tag of these switches marked's own escaping off.
    `a <pre> ${attack} //`,
    `a <a href=u> ${attack} //`,
    `a <style> ${attack} //`,
    `# <code> ${attack} //`,
    `| <pre> ${attack} // |\n|---|\n| a |`,
    `![${attack}>](a.png)`,
    "![a](javascript:alert(1))",
    "![a](https://example.com/t.png)",
    "[a](javascript:alert(1))",
  ]) {
    const html = toHtml(source, "docs/README.md").html;
    expect(html, source).not.toMatch(/<(img|script|style)|<a href=u|href="javascript:/i);
  }
});

test("ordinary text is not escaped twice", () => {
  expect(toHtml("a &amp; b < c", "docs/README.md").html).toBe("<p>a &amp; b &lt; c</p>\n");
});
