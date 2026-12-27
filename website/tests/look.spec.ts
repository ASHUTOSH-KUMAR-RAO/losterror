import { expect, test, type Page } from "@playwright/test";
import { readFileSync } from "node:fs";
import { PAGES, toHtml } from "../lib/docs";
import { REPO } from "../lib/site";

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

test("the overview shows a scan and three paths, the quick start first", async ({ page }) => {
  await page.goto("/docs");
  await expect(page.locator(".term")).toContainText("warning LE003 app.py:12");
  await expect(page.locator(".paths h2")).toHaveText(["Start", "Fix", "Automate"]);
  await expect(page.locator(".paths li a").first()).toHaveText("Quick start");
  // The whole row is the link.
  await page.locator(".paths li span").first().click({ force: true });
  await expect(page).toHaveURL("/docs/quick-start");
});

test("each kind of page has its own shape", async ({ page }) => {
  await page.goto("/rules");
  await expect(page.locator(".docnav")).toHaveCount(0);
  await expect(page.locator(".card")).toHaveCount(3);
  await expect(page.locator(".card .sim")).toHaveCount(3);
  await expect(page.locator(".card .badge")).toHaveText(["Severity: error", "Severity: warning"]);
  await page.goto("/rules/LE003");
  await expect(page.locator(".docnav")).toHaveCount(0);
  await expect(page.locator(".pagehead .badge")).toHaveText("Severity: warning");
  await expect(page.locator(".compare .screen")).toHaveCount(2);
  await page.goto("/changelog");
  await expect(page.locator(".docnav")).toHaveCount(0);
  await expect(page.locator(".timeline > li")).toHaveCount(3);
  await expect(page.locator(".timeline time").first()).toHaveAttribute("datetime", "2026-12-27");
  await expect(page.locator(".timeline")).toContainText("TypeScript");
  await expect(page.locator(".timeline .release pre").first()).toContainText("uvx losterror@0.1.1 scan .");
});

test("the section being read is marked in the contents", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/docs/fix-cut-off");
  await page.locator("#in-the-frontend").evaluate((e) => e.scrollIntoView());
  await expect(page.locator(".toc [aria-current=location]").first()).toHaveText("In the frontend");
});

test("a docs page leads on, and to its source", async ({ page }) => {
  await page.goto("/docs/quick-start");
  await expect(page.locator(".pageend .prev")).toHaveAttribute("href", "/docs");
  await expect(page.locator(".pageend .next")).toHaveAttribute("href", "/docs/install");
  await expect(page.getByRole("link", { name: "Edit on GitHub" })).toHaveAttribute("href", `${REPO}/edit/main/docs/quick-start.md`);
});

test("cut-off stays whole in headings, and only the command is copied", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 800 });
  for (const path of ["/rules/LE003", "/docs/fix-cut-off"]) {
    await page.goto(path);
    const word = page.locator("h1 .whole");
    await expect(word).toHaveText(/cut-off/);
    expect(await word.evaluate((e) => e.getClientRects().length)).toBe(1);
  }
  await page.goto("/docs");
  await expect(page.locator(".term [data-copy]")).toHaveCount(1);
  await expect(page.locator(".term .code.one [data-copy]")).toBeVisible();
});

for (const width of [1001, 1240, 1280, 1440, 1920]) {
  test(`LE003's fix needs no sideways scroll at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await page.goto("/rules/LE003");
    await page.evaluate(() => document.fonts.ready);
    const hidden = await page.locator(".compare .after pre").evaluateAll((all) => all.map((e) => e.scrollWidth - e.clientWidth));
    expect(hidden).toEqual([0, 0]);
  });
}

test("the rules and the changelog carry their guidance below", async ({ page }) => {
  await page.goto("/rules");
  await expect(page.locator(".bands h2")).toHaveText(["At a glance", "See it run", "Which failure is caught by what", "Error and warning", "How a rule decides", "When you disagree"]);
  await expect(page.locator(".see-it-run [data-copy]")).toHaveCount(2);
  await page.goto("/changelog");
  await expect(page.locator(".bands h2")).toHaveText(["How 0.1.0 was built", "Upgrade or pin a version", "Verify a release", "Follow new releases", "Version numbers before 1.0.0"]);
});

test("callouts are callouts, and a quote is the user's screen", () => {
  const html = toHtml("> [!WARNING]\n> <img src=x>\n\ntext\n\n> half an answer", "docs/why.md").html;
  expect(html).toContain('<aside class="callout warning">');
  expect(html).toContain('<blockquote class="screen">');
  expect(html).not.toContain("<img");
});

for (const width of [320, 390, 1440]) {
  test(`the navbar's Star and GitHub work at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 800 });
    for (const path of ["/", "/rules"]) {
      await page.goto(path);
      const star = page.getByRole("link", { name: /^Star/ });
      await expect(star).toHaveAttribute("href", REPO);
      await expect(star).toHaveAttribute("target", "_blank");
      await expect(star).toHaveAttribute("rel", "noopener noreferrer");
      const github = page.locator("header").getByRole("link", { name: "GitHub", exact: true });
      for (const link of [star, github]) {
        const box = (await link.boundingBox())!;
        expect(box.x + box.width).toBeLessThanOrEqual(width);
        expect(box.height).toBeGreaterThanOrEqual(44);
      }
      const right = await page.locator("header .wrap > *:visible").evaluateAll((all) => Math.max(...all.map((e) => e.getBoundingClientRect().right)));
      expect(right).toBeLessThanOrEqual(width);
    }
  });
}

test("the fix guides' JavaScript handles every ending", async () => {
  const md = readFileSync("../docs/fix-cut-off.md", "utf8").replace(/\r\n/g, "\n");
  const code = /```js\n([\s\S]*?)^```/m.exec(md)![1]!;
  type View = { text(t: string): void; cutOff(): void; done(): void; failed(m: string): void };
  const run = async (body: string) => {
    const said: string[] = [];
    const fetch = async () => new Response(body);
    const ask = new Function("fetch", `${code}\nreturn ask;`)(fetch) as (q: string, v: View) => Promise<void>;
    await ask("hi", { text: (t) => said.push(t), cutOff: () => said.push("cut off"), done: () => said.push("done"), failed: (m) => said.push(m) });
    return said;
  };
  const event = (name: string, data: object) => `event: ${name}\ndata: ${JSON.stringify(data)}\n\n`;
  const text = event("text", { text: "Hello" });
  expect(await run(text + event("done", {}))).toEqual(["Hello", "done"]);
  expect(await run(text + event("cut_off", {}) + event("done", {}))).toEqual(["Hello", "cut off", "done"]);
  expect(await run(text + event("error", { message: "Interrupted." }))).toEqual(["Hello", "Interrupted."]);
  expect(await run(text)).toEqual(["Hello", "The connection ended before the answer did."]);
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
