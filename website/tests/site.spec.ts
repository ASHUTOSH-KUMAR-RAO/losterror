import { expect, test, type Page } from "@playwright/test";
import { readFileSync } from "node:fs";

function errors(page: Page) {
  const seen: string[] = [];
  page.on("pageerror", (e) => seen.push(e.message));
  page.on("console", (m) => m.type() === "error" && seen.push(m.text()));
  return seen;
}
const still = (page: Page) => page.emulateMedia({ reducedMotion: "reduce" });
/** Scroll to a share of a section's pinned travel. */
const scrollIn = (page: Page, selector: string, share: number) =>
  page.locator(selector).evaluate((e, share) => {
    const r = e.getBoundingClientRect();
    scrollTo(0, scrollY + r.top - 69 + share * Math.max(0, r.height - innerHeight + 69));
  }, share);

// Elements that stick out of the window. The page clips sideways overflow, so
// the scroll width alone would miss them.
const clipped = () =>
  [...document.querySelectorAll("main h1, main h2, main h3, main p, main pre, main .btn, main button, footer a, #word span")]
    .filter((e) => !e.closest(".lap, .run, .flood, .sim, .sr"))
    .filter((e) => {
      const r = e.getBoundingClientRect();
      return r.width > 1 && (r.left < -1 || r.right > innerWidth + 1);
    })
    .map((e) => `${e.tagName} ${e.textContent?.slice(0, 40)}`);

for (const width of [360, 768, 1920]) {
  test(`nothing sticks out at ${width}px`, async ({ page }) => {
    await still(page);
    await page.setViewportSize({ width, height: 800 });
    await page.goto("/");
    await page.evaluate(() => document.fonts.ready);
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    expect(await page.evaluate(clipped)).toEqual([]);
  });
}

for (const [width, height] of [[1440, 900], [390, 844]] as const) {
  test(`never wider than the screen while animating at ${width}px`, async ({ page }) => {
    test.setTimeout(90_000);
    const seen = errors(page);
    await page.setViewportSize({ width, height });
    await page.goto("/");
    await expect(page.locator("#scene rect").first()).toBeAttached();
    let widest = 0;
    for (let y = 0; y < (await page.evaluate(() => document.documentElement.scrollHeight)); y += 300) {
      await page.evaluate((y) => scrollTo(0, y), y);
      await page.waitForTimeout(40);
      widest = Math.max(widest, await page.evaluate(() => Math.max(document.documentElement.scrollWidth, scrollX + innerWidth)));
    }
    expect(widest).toBeLessThanOrEqual(width);
    expect(seen).toEqual([]);
  });

  test(`all the code fits its box at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height });
    await page.goto("/");
    await page.evaluate(() => document.fonts.ready);
    // Before / after: neither side is cut off at the bottom.
    const cut = await page.locator("#ba").evaluate((box) =>
      [...box.querySelectorAll("pre > span, .app > span")].filter((e) => e.getBoundingClientRect().bottom > box.getBoundingClientRect().bottom + 1).length,
    );
    expect(cut).toBe(0);
    // The diagram: every code line ends inside the server panel.
    await scrollIn(page, "#story", 0.95);
    await expect(page.locator("#scene [data-line]").first()).toBeAttached();
    await expect
      .poll(() =>
        page.locator("#scene").evaluate((svg) => {
          const panel = svg.querySelector("#sv > rect")!.getBoundingClientRect();
          return Math.max(...[...svg.querySelectorAll("[data-line] text")].map((t) => t.getBoundingClientRect().right - panel.right));
        }),
      )
      .toBeLessThanOrEqual(0);
  });
}

test("the hero block grows into the question, and the footer word lands", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("#scene rect").first()).toBeAttached();
  await expect(page.locator("#flood")).toBeHidden();
  await scrollIn(page, "#hero", 0.65);
  await expect(page.locator("#flood")).toBeVisible();
  await expect(page.locator("#flood")).toContainText("So where");
  await page.evaluate(() => scrollTo(0, document.documentElement.scrollHeight));
  await expect.poll(() => page.locator("#word span").last().evaluate((e) => Number(e.style.getPropertyValue("--k")))).toBe(1);
  // The word spans the screen.
  const [left, right, width] = await page.locator("#word").evaluate((w) => [w.firstElementChild!.getBoundingClientRect().left, w.lastElementChild!.getBoundingClientRect().right, innerWidth]);
  expect(left).toBeLessThan(width! * 0.04);
  expect(right).toBeGreaterThan(width! * 0.96);
});

for (const [width, height] of [[360, 640], [390, 844]] as const) {
  test(`the diagram's code is readable at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height });
    await page.goto("/");
    await scrollIn(page, "#story", 0.95);
    await expect
      .poll(() => page.locator("#scene [data-line] text").first().evaluate((t: SVGTextElement) => Number(t.getAttribute("font-size")) * t.getScreenCTM()!.a))
      .toBeGreaterThanOrEqual(10);
  });
}

test("the copy button is named by the text it shows", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("button", { name: "uvx losterror scan . Copy", exact: true }).first()).toBeVisible();
});

test("the page sends security headers and sets no cookies", async ({ page }) => {
  const response = await page.goto("/");
  expect(response?.headers()["content-security-policy"]).toContain("frame-ancestors 'none'");
  expect(response?.headers()["x-content-type-options"]).toBe("nosniff");
  await expect(page.getByRole("heading", { level: 1 })).toContainText("never see.");
  expect(await page.context().cookies()).toEqual([]);
});

test("reduced motion shows the finished state, with nothing pinned", async ({ page }) => {
  await still(page);
  await page.goto("/");
  await expect(page.locator("#cap")).toContainText("Three added lines");
  await expect(page.locator("#res")).toHaveClass(/on/);
  await expect(page.locator("#mrg")).toHaveText("Merging is blocked");
  await expect(page.locator(".stage")).toHaveCSS("position", "static");
});

test("the slider and the questions work from the keyboard", async ({ page }) => {
  await still(page);
  await page.goto("/");
  const slider = page.getByRole("slider", { name: "Compare before and after" });
  await slider.press("End");
  await expect(slider).toHaveAttribute("aria-valuenow", "96");
  const question = page.getByRole("button", { name: "Does it call an LLM?" });
  await question.press("Enter");
  await expect(question).toHaveAttribute("aria-expanded", "true");
});

test("the menu opens and closes on a phone", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  const link = page.getByRole("navigation", { name: "Main" }).getByRole("link", { name: "Rules" });
  await expect(link).toBeHidden();
  await page.getByRole("button", { name: "Menu" }).click();
  await expect(link).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(link).toBeHidden();
});

test("a missing page is a 404 with a way home", async ({ page }) => {
  const response = await page.goto("/no-such-page");
  expect(response?.status()).toBe(404);
  // The blocks lie on the floor of the scene, not stacked below it.
  await expect
    .poll(() =>
      page.evaluate(() => {
        const floor = document.querySelector("main")!.getBoundingClientRect().bottom;
        const blocks = [...document.querySelectorAll("main .body")];
        return blocks.length === 14 && blocks.every((e) => e.getBoundingClientRect().bottom <= floor + e.clientWidth / 2);
      }),
    )
    .toBe(true);
  await page.getByRole("link", { name: "Take me home" }).click();
  await expect(page).toHaveURL("/");
});

test("the pull request card quotes the real comment", async ({ page }) => {
  // Markdown marks and link targets out, so it reads as GitHub shows it.
  const real = readFileSync("samples/output/comment.md", "utf8").replace(/\[(LE\d+)\]\([^)]*\)/g, "$1").replace(/[*`#]|→ /g, "");
  await still(page);
  await page.goto("/");
  const quoted = await page.locator("[data-comment] .bh, [data-comment] .path span, [data-comment] .sug").allTextContents();
  expect(quoted.length).toBeGreaterThan(8);
  for (const text of quoted) expect(real).toContain(text);
});
