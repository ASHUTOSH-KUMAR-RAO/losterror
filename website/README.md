# LostError website

The home page and the 404 page. Next.js, statically rendered: no backend, no
tracking, no cookies. It needs Node 22 or newer.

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

## What the pages show

Code, terminal output and the pull request comment come from real runs of
losterror 0.1.0 on the two apps in `samples/`. The pages read
`samples/output/` at build time, and CI scans the apps again and compares.
After a release, scan again with the new version and update the version in the
pages and in CI:

```sh
cd samples/broken && COLUMNS=100 uvx losterror@0.1.0 scan . > ../output/broken.txt
cd ../fixed && COLUMNS=100 uvx losterror@0.1.0 scan . > ../output/fixed.txt
```

LE002 and React support are planned. Keep them marked so.

Set `SITE_URL` to the public address when building, so that the social share
image has an absolute URL.
