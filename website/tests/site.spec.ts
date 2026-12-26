import { expect, test, type Page } from "@playwright/test";
import { readFileSync } from "node:fs";

function errors(page: Page) {
  const seen: string[] = [];
  page.on("pageerror", (e) => seen.push(e.message));
  page.on("console", (m) => m.type() === "error" && seen.push(m.text()));
  return seen;
}

// Elements that stick out of the window. Body clips sideways overflow, so the
// scroll width alone would miss them.
const clipped = () =>
  [...document.querySelectorAll("main h1, main h2, main h3, main p, main pre, main .btn, main button, footer a")]
    .filter((e) => {
      const r = e.getBoundingClientRect();
      return r.width > 1 && (r.left < -1 || r.right > innerWidth + 1 || e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).overflowX !== "visible");
    })
    .map((e) => `${e.tagName} ${e.textContent?.slice(0, 40)}`);

for (const width of [360, 768, 1920]) {
  test(`nothing is clipped at ${width}px`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.setViewportSize({ width, height: 800 });
    await page.goto("/");
    await page.evaluate(() => document.fonts.ready);
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    expect(await page.evaluate(clipped)).toEqual([]);
  });
}

test("the page loads, scrolls through without errors and sends security headers", async ({ page }) => {
  const seen = errors(page);
  const response = await page.goto("/");
  expect(response?.headers()["content-security-policy"]).toContain("frame-ancestors 'none'");
  expect(response?.headers()["x-content-type-options"]).toBe("nosniff");
  await expect(page.getByRole("heading", { level: 1 })).toContainText("never see.");
  for (const id of ["story", "fix", "rules", "privacy", "action", "faq"]) {
    await page.locator(`#${id}`).scrollIntoViewIfNeeded();
    await page.waitForTimeout(150);
  }
  expect(await page.context().cookies()).toEqual([]);
  expect(seen).toEqual([]);
});

test("reduced motion shows the finished state", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await expect(page.locator("#story")).toContainText("Two added lines, and the user is told");
  await expect(page.locator("#privacy")).toContainText("warning LE003 app.py:19");
  await expect(page.locator("#action")).toContainText("Merging is blocked");
});

test("the slider and the questions work from the keyboard", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  const slider = page.getByRole("slider", { name: "Compare before and after" });
  await slider.press("End");
  await expect(slider).toHaveAttribute("aria-valuenow", "100");
  const question = page.getByRole("button", { name: "Does it call an LLM?" });
  await question.press("Enter");
  await expect(question).toHaveAttribute("aria-expanded", "true");
});

test("the menu opens and closes on a phone", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "Menu" }).click();
  await expect(page.getByRole("dialog").getByRole("link", { name: "Rules" })).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).toBeHidden();
});

test("a missing page is a 404 with a way home", async ({ page }) => {
  const response = await page.goto("/no-such-page");
  expect(response?.status()).toBe(404);
  await page.getByRole("link", { name: "Take me home" }).click();
  await expect(page).toHaveURL("/");
});

test("the pull request card quotes the real comment", async ({ page }) => {
  // Markdown marks and link targets out, so it reads as GitHub shows it.
  const real = readFileSync("samples/output/comment.md", "utf8").replace(/\]\([^)]*\)|[*`[#]/g, "");
  await page.goto("/");
  const shown = await page.locator("[data-comment] p").allTextContents();
  // The first line is GitHub's own "commented" header.
  for (const line of shown.slice(1)) expect(real).toContain(line);
});

// The story is pinned on these, so anything taller than the screen is cut off.
for (const [width, height] of [[360, 760], [390, 844], [861, 620], [1366, 700]] as const) {
  test(`the pinned story fits ${width}x${height}`, async ({ page }) => {
    await page.setViewportSize({ width, height });
    await page.goto("/");
    await page.evaluate(() => document.fonts.ready);
    const stage = page.locator("#story > .sticky-in");
    await expect(stage).toHaveCSS("position", "sticky");
    await page.locator("#story").evaluate((e) => scrollTo(0, scrollY + e.getBoundingClientRect().bottom - innerHeight));
    await expect(page.locator("#story")).toContainText("Two added lines");
    await expect.poll(() => stage.evaluate((e) => e.scrollHeight - e.clientHeight)).toBeLessThanOrEqual(0);
  });
}
