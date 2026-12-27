import { expect, test, type Page } from "@playwright/test";
import { REPO } from "../lib/site";

const PROFILE = "https://github.com/ASHUTOSH-KUMAR-RAO";

/** Every page but the home page, as the sitemap lists them. */
async function paths(page: Page) {
  const xml = await (await page.request.get("/sitemap.xml")).text();
  return [...xml.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => new URL(m[1]!).pathname).filter((p) => p !== "/");
}

test("every link leads somewhere, and leaves the site only where allowed", async ({ page }) => {
  test.setTimeout(90_000);
  const all = ["/", ...(await paths(page))];
  expect(all.length).toBe(21);
  const ids = new Map<string, Set<string>>();
  const links: [string, string][] = [];
  for (const path of all) {
    const response = await page.goto(path);
    expect(response?.status(), path).toBe(200);
    ids.set(path, new Set(await page.locator("[id]").evaluateAll((e) => e.map((x) => x.id))));
    for (const href of await page.locator("a[href]").evaluateAll((e) => e.map((x) => x.getAttribute("href")!))) links.push([path, href]);
  }
  for (const [from, href] of links) {
    const url = new URL(href, `http://site${from}`);
    if (url.host !== "site") {
      const allowed = [`${REPO}/`, "https://docs.astral.sh/uv/", "https://pipx.pypa.io/"];
      expect(url.href === PROFILE || url.href === REPO || allowed.some((a) => url.href.startsWith(a)), `${from} → ${href}`).toBe(true);
    } else if (url.pathname !== "/404") {
      expect(all, `${from} → ${href}`).toContain(url.pathname);
      if (url.hash) expect([...ids.get(url.pathname)!], `${from} → ${href}`).toContain(url.hash.slice(1));
    }
  }
});

test("each page has its own title and description, one heading and no errors", async ({ page }) => {
  test.setTimeout(90_000);
  const seen: string[] = [];
  page.on("pageerror", (e) => seen.push(e.message));
  page.on("console", (m) => m.type() === "error" && seen.push(`${page.url()} ${m.text()}`));
  const titles = new Set<string>();
  const descriptions = new Set<string>();
  for (const path of await paths(page)) {
    await page.goto(path);
    await expect(page.locator("h1")).toHaveCount(1);
    titles.add(await page.title());
    descriptions.add((await page.locator('meta[name="description"]').getAttribute("content"))!);
    expect(await page.locator('link[rel="canonical"]').getAttribute("href")).toContain(path);
    await expect(page.locator('meta[property="og:image"]')).toHaveCount(1);
    if (path.startsWith("/docs")) await expect(page.locator(".docnav a[aria-current=page]")).toHaveCount(1);
  }
  expect([titles.size, descriptions.size]).toEqual([20, 20]);
  expect(seen).toEqual([]);
});

for (const width of [320, 360, 768, 1000, 1920]) {
  test(`no reading page is wider than the screen at ${width}px`, async ({ page }) => {
    test.setTimeout(90_000);
    await page.setViewportSize({ width, height: 800 });
    for (const path of await paths(page)) {
      await page.goto(path);
      await page.evaluate(() => document.fonts.ready);
      // The body clips sideways, so look at what sticks out as well.
      const out = await page.evaluate(() =>
        [...document.querySelectorAll("main h1, main h2, main h3, main p, main li, main .code, main .scroll, main .card, header a, header button, .docnav, .toc, footer a, #word span")]
          .filter((e) => !e.closest(".sim, .sr, .links"))
          .filter((e) => {
            const r = e.getBoundingClientRect();
            return r.width > 1 && (r.left < -1 || r.right > innerWidth + 1);
          })
          .map((e) => `${e.tagName} ${e.textContent?.slice(0, 40)}`),
      );
      expect(out, path).toEqual([]);
      if (width <= 600) {
        const sideways = await page.locator(".md .scroll").evaluateAll((all) => all.filter((e) => e.scrollWidth > e.clientWidth + 1).length);
        expect(sideways, path).toBe(0);
      }
    }
  });
}

test("reading pages load none of the home page's animation code", async ({ page }) => {
  const scripts: Promise<string>[] = [];
  page.on("response", (r) => {
    if (r.url().endsWith(".js")) scripts.push(r.text());
  });
  await page.goto("/docs/install", { waitUntil: "networkidle" });
  const code = (await Promise.all(scripts)).join("\n");
  expect(code.length).toBeGreaterThan(1000);
  expect(code).not.toMatch(/ScrollTrigger|lenisVersion|gsapVersions/);
  await expect(page.locator("canvas")).toHaveCount(0);
});

test("the navbar marks the current page", async ({ page }) => {
  const main = page.getByRole("navigation", { name: "Main" });
  await page.goto("/changelog");
  await expect(main.getByRole("link", { name: "Changelog" })).toHaveAttribute("aria-current", "page");
  await page.goto("/rules/LE001");
  await expect(main.getByRole("link", { name: "Rules" })).toHaveAttribute("aria-current", "true");
  await expect(main.getByRole("link", { name: "Docs" })).not.toHaveAttribute("aria-current");
});

test("a copy button copies its own block", async ({ page, context }) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await page.goto("/docs/install");
  const button = page.locator(".md button[data-copy]").first();
  await button.press("Enter");
  await expect(button).toHaveText("Copied");
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe("uvx losterror scan .");
});

test("search works from the keyboard", async ({ page }) => {
  await page.goto("/docs");
  const search = page.getByRole("searchbox", { name: "Search the documentation" });
  await search.fill("permissions");
  await expect(page.locator(".results a").first()).toContainText("Permissions");
  await search.press("Enter");
  await expect(page).toHaveURL("/docs/github-action#permissions");
  await search.fill("zzzz");
  await expect(page.getByText("Nothing found.")).toBeVisible();
  await search.press("Escape");
  await expect(page.locator(".results")).toHaveCount(0);
});

test("on a phone the title comes first, then one control for everything", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 700 });
  await page.goto("/rules/LE003");
  await expect(page.locator("summary:visible")).toHaveCount(1);
  await expect(page.getByRole("searchbox")).toHaveCount(0);
  const title = (await page.locator("h1").boundingBox())!;
  const control = page.locator(".pocket summary");
  expect((await control.boundingBox())!.y).toBeGreaterThanOrEqual(title.y + title.height);
  await control.press("Enter");
  await expect(page.getByRole("searchbox")).toBeVisible();
  // The menu is not part of the article, and takes none of its styles.
  await expect(page.locator(".pocket ul").first()).toHaveCSS("list-style-type", "none");
  await page.getByRole("link", { name: "Ignore it" }).press("Enter");
  await expect(page).toHaveURL("/rules/LE003#ignore-it");
  await page.getByRole("link", { name: "Quick start", exact: true }).press("Enter");
  await expect(page).toHaveURL("/docs/quick-start");
});

test("reduced motion stops the entrance, and LE002 stays planned", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/rules");
  await expect(page.locator(".pagehead h1")).toHaveCSS("animation-name", "none");
  await expect(page.locator(".card .typed span").first()).toHaveCSS("animation-name", "none");
  await expect(page.locator(".md h2", { hasText: "LE002" }).locator("a")).toHaveCount(0);
  await expect(page.locator("article")).toContainText("Planned, not available yet.");
});

test("the home page points at the new pages", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("#rules").getByRole("link", { name: "LE003" })).toHaveAttribute("href", "/rules/LE003");
  await page.getByRole("navigation", { name: "Main" }).getByRole("link", { name: "Docs" }).click();
  await expect(page).toHaveURL("/docs");
});

test("releasing notes are not published", async ({ page }) => {
  expect((await page.goto("/docs/releasing"))?.status()).toBe(404);
});

test("the sidebar stacks under the search box on a wide screen", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/docs/install");
  const search = (await page.getByRole("searchbox").boundingBox())!;
  const nav = (await page.locator(".docnav nav").boundingBox())!;
  expect(nav.y).toBeGreaterThanOrEqual(search.y + search.height);
  expect(search.width).toBeGreaterThan(180);
});

test("an address with an anchor lands on its heading", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  for (const [path, id] of [["rules/LE003", "ignore-it"], ["rules/LE001", "not-found-yet"], ["docs/github-action", "permissions"]]) {
    await page.goto(`/${path}#${id}`);
    // Just under the navbar, unless the page ends first.
    await expect
      .poll(() =>
        page.locator(`#${id}`).evaluate((e) => {
          const top = e.getBoundingClientRect().top;
          const ended = scrollY + innerHeight >= document.documentElement.scrollHeight - 2;
          return top >= 68 && (top < 120 || (ended && top < innerHeight));
        }),
      )
      .toBe(true);
  }
});

test("the home page names its own address and keeps its share image", async ({ page }) => {
  await page.goto("/");
  const canonical = await page.locator('link[rel="canonical"]').getAttribute("href");
  expect(new URL(canonical!).pathname).toBe("/");
  await expect(page.locator('meta[property="og:url"]')).toHaveAttribute("content", canonical!);
  await expect(page.locator('meta[property="og:image"]')).toHaveAttribute("content", /\/opengraph-image\.png/);
  await expect(page.locator('meta[property="og:image:width"]')).toHaveAttribute("content", "1200");
  await expect(page.locator('meta[name="twitter:image"]')).toHaveAttribute("content", /\/opengraph-image\.png/);
});
