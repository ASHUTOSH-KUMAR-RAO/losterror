import { expect, test, type Page } from "@playwright/test";
import { PAGES, toHtml } from "../lib/docs";

const pages = PAGES.map((p) => `/${p[1]}`);

/** The font of each piece of text in each code block. */
const fonts = (page: Page) =>
  page.locator(".md pre").evaluateAll((all) =>
    all.flatMap((pre) =>
      [pre, ...pre.querySelectorAll("code, span")].map((e) => {
        const style = getComputedStyle(e);
        return `${style.fontFamily.split(",")[0]!.replace(/["']/g, "")} ${style.fontSize}`;
      }),
    ),
  );

for (const [width, size] of [[1440, "14px"], [390, "13px"]] as const) {
  test(`every code block is set in Martian Mono at ${size}`, async ({ page }) => {
    test.setTimeout(90_000);
    await page.setViewportSize({ width, height: 900 });
    let blocks = 0;
    for (const path of pages) {
      await page.goto(path);
      const found = await fonts(page);
      blocks += found.length;
      // next/font may name the family itself or a hashed form of it.
      for (const font of found) expect(font, path).toMatch(new RegExp(`^_*Martian[ _]Mono(_\\w+)? ${size}$`));
    }
    expect(blocks).toBeGreaterThan(50);
    expect(await page.evaluate(() => [...document.fonts].some((f) => /Martian/.test(f.family) && f.status === "loaded"))).toBe(true);
  });
}

test("the reported line and the fix are marked in words as well as colour", async ({ page }) => {
  const marked = (kind: string) => page.locator(`.md .line.${kind}`).allTextContents().then((t) => t.map((l) => l.trim()));
  await page.goto("/rules/LE001");
  expect(await marked("bad")).toEqual(["except Exception as e:  # LE001"]);
  expect(await marked("fix")).toEqual([`yield 'event: error\\ndata: {"message": "the answer was interrupted"}\\n\\n'`]);
  await page.goto("/rules/LE003");
  expect((await marked("bad")).length).toBe(2);
  expect((await marked("fix")).length).toBe(4);
  await page.goto("/docs/quick-start");
  expect(await marked("bad")).toEqual(["for chunk in stream:", "> 12 │ for chunk in stream:"]);
  expect((await marked("fix")).length).toBe(2);
  for (const [kind, label] of [["bad", "Reported"], ["fix", "Fix"]]) {
    const shown = await page.locator(`.md .line.${kind}[data-label]`).first().evaluate((e) => getComputedStyle(e, "::before").content);
    expect(shown).toBe(`"${label}"`);
  }
});

test("syntax colours leave orange and teal for errors and fixes", async ({ page }) => {
  for (const path of pages) {
    await page.goto(path);
    const colours = await page.locator(".md pre span[style]").evaluateAll((all) => [...new Set(all.map((e) => getComputedStyle(e).color))]);
    expect(colours, path).not.toContain("rgb(255, 106, 61)");
    expect(colours, path).not.toContain("rgb(124, 199, 201)");
  }
  await page.goto("/rules/LE001");
  expect(await page.locator(".md pre span[style]").count()).toBeGreaterThan(50);
});

test("the overview starts at the quick start, and each rule card has its severity", async ({ page }) => {
  await page.goto("/docs");
  await expect(page.locator(".cards li")).toHaveCount(8);
  await expect(page.locator(".cards li a").first()).toHaveText("Quick start");
  // The whole card is the link.
  await page.locator(".cards li p").first().click({ force: true });
  await expect(page).toHaveURL("/docs/quick-start");
  await page.goto("/rules");
  await expect(page.locator(".badge")).toHaveText(["Severity: error", "Severity: warning"]);
});

test("the installers' own docs are the only new way out", () => {
  const out = (href: string) => toHtml(`[a](${href})`, "docs/install.md").html.includes("<a ");
  for (const href of ["https://docs.astral.sh/uv/", "https://docs.astral.sh/uv/guides/tools/", "https://pipx.pypa.io/stable/"]) {
    expect(out(href), href).toBe(true);
  }
  for (const href of [
    "http://docs.astral.sh/uv/",
    "https://docs.astral.sh/ruff/",
    "https://docs.astral.sh/uv/../ruff/",
    "https://docs.astral.sh.example.com/uv/",
    "https://pipx.pypa.io.example.com/",
    "https://user@pipx.pypa.io/",
    "https://example.com/",
  ]) {
    expect(out(href), href).toBe(false);
  }
});

test("a fenced block cannot break out of its markup", () => {
  for (const lang of ["python", "sh", "", `"><img src=x>`]) {
    const html = toHtml("```" + lang + "\n</span></code></pre><img src=x onerror=alert(1)>\n```", "docs/rules/LE001.md").html;
    expect(html, lang).not.toContain("<img");
  }
});
