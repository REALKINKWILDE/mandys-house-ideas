# Mandy's House Ideas

Standalone 18+ photo and video microsite for **ideas.mandys.house**, maintained by
[Mandy's House](https://mandys.house).

A deliberately different theme from the main site: dark contact-sheet layout, acid-lime
accents, category tree, item pages, client-side search and random pick. It is a static
GitHub Pages site built with standard-library Python. No ads, no cookies, no tracking and
no third-party requests.

## Local build

```sh
python3 build.py
python3 -m http.server 8770 --directory _site
# open http://127.0.0.1:8770/
```

`python3 build.py` wipes and rewrites `_site/`. Edit files in `data/` and `src/`, not
`_site/`.

## Add a photo or video

1. Put the file in `src/media/`. Prefer compressed JPG/WebP photos and H.264 MP4 videos.
2. Add an entry to `data/media.json`:

```json
{
  "id": "m012",
  "slug": "studio-name",
  "type": "photo",
  "title": "Short title",
  "src": "assets/media/filename.jpg",
  "width": 1400,
  "height": 1200,
  "alt": "Describe the image for someone who cannot see it.",
  "caption": "One or two lines of context.",
  "category": "non-nude/studio/photos",
  "tags": ["studio", "portrait"],
  "date": "2026-12-16"
}
```

A video uses `"type": "video"`, a `"poster"` image path and an optional `"duration"`.
Use a `category` path that exists in `data/categories.json`.

## Category tree

`data/categories.json` defines the tree. Each node has a unique `slug` under its parent;
the full path becomes the URL under `/categories/`. The example tree is:

```
non-nude
├── studio
│   ├── photos
│   └── motion
├── yoga
└── erotic
    └── clothed-no-bra
```

Adding a child node automatically creates its category page, adds it to the tree
navigation and makes it searchable. Empty branches show an intentional empty state.

## Age gate and disclaimer

Every content page carries an 18+ age gate. Approving stores `yes` under
`mh-ideas-age-ok` in `localStorage` on that device and removes the overlay; declining goes
to `/declined/`. The gate is progressive: with JavaScript off, the overlay stays visible
and the disclaimer page is still readable.

`/disclaimer/` is the linkable disclaimer page with approve and decline buttons. There are
no cookies and no analytics; local storage only holds the age choice.

## Search and privacy

- Every page has `noindex, nofollow, noarchive`.
- `robots.txt` disallows all crawlers. There is deliberately no sitemap.
- Search is client-side over `assets/data.js`, generated from `data/media.json`.
- CSP allows only same-origin CSS, JS, images and media.
- `CNAME` is set to `ideas.mandys.house`.

## GitHub Pages + DNS

The site is deployed by `.github/workflows/pages.yml` to a dedicated repository (suggested
name: `mandys-house-ideas`) using GitHub Pages with Actions as the source.

DNS needs a `CNAME` record for the `ideas` subdomain:

```
ideas   CNAME   REALKINKWILDE.github.io
```

Once DNS resolves, set **Custom domain** to `ideas.mandys.house` in the repository's Pages
settings and enable **Enforce HTTPS**. The repository root contains `CNAME` so the
deployment advertises the intended domain.

## Moving media to a CDN later

Media is local under `src/media/`, which keeps the repo self-contained and avoids a
third-party dependency. If the library outgrows GitHub Pages, change the `src`/`poster`
paths in `data/media.json`, add the CDN origin to the CSP in `build.py`, and re-run
`build.py`. Nothing else in the page structure depends on where the files live.

## Relationship to the main site

- The main site's `/resources/content-ideas/` page is a noindex redirect to
  `https://ideas.mandys.house/`.
- The main site header and resources card link here directly.
- `/about/`, `/news/` and `/contact/` link back to Mandy's House and its guides, journal
  and contact page.
- All media is of adults 18+ and is published with consent. Report mistakes or removal
  requests through the main site contact page with the item URL.
