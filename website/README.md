# LostError website

The home page, the documentation, the rules, the changelog and the 404 page.
Next.js, statically rendered: no backend, no tracking, no cookies. It needs Node
24, the version CI and Vercel use.

```sh
cd website
npm ci
npm run dev        # http://localhost:3000
```

## Checks

CI runs these when something here changes.

```sh
npm run lint
npm run typecheck
npm run build
npx playwright install chromium   # once
npm test                          # tests the last build
```

## Reading pages

The documentation, rule and changelog pages are the repository's own Markdown,
rendered at build time by `lib/docs.ts`; `lib/pages.ts` lists them. Raw HTML in a
file is shown as text, and only `http`, `https` and in-page links survive. Code is
highlighted at build time by `lib/code.ts`, which also marks the reported and
fix lines on the rule pages, the fix guides, the overview and the quick start.

Each kind of page has its own layout: the documentation has a sidebar
(`components/Reading.tsx`); the rule list, a rule and the changelog are full
width (`components/Wide.tsx`). The layouts rely on the Markdown keeping a shape:

- A rule page's first two `##` sections are the before and the after.
- A file in `PARTS` (`lib/pages.ts`) has no page of its own: each of its `##`
  sections is a band below the rules or the changelog.
- `docs/README.md` has an introduction, then one `##` list for each path.
- `> [!NOTE]` and `> [!WARNING]` are callouts, as on GitHub. Any other quote is
  drawn as the screen your user sees.

## What the pages show

Code, terminal output and the pull request comment come from real runs of
losterror 0.1.1 on the apps and the small project in `samples/`. The pages read
`samples/output/` at build time, and CI scans the apps again and compares.
After a release, scan again with the new version and update the version in the
pages and in CI:

```sh
cd samples/broken && COLUMNS=100 uvx losterror@0.1.1 scan . > ../output/broken.txt
cd ../fixed && COLUMNS=100 uvx losterror@0.1.1 scan . > ../output/fixed.txt
cd ../project && COLUMNS=100 uvx losterror@0.1.1 scan . > ../output/project.txt
```

LE002 and React support are planned. Keep them marked so.

## Motion

The layout, motion and timing follow the design reference. `lib/engine/` drives
every scroll scene from one loop. Under reduced motion nothing is pinned and each
scene rests in its finished state.

Set `SITE_URL` to the public address when building, so that the social share
image has an absolute URL.
