# productifyapp.org

Jekyll site deployed to GitHub Pages by `.github/workflows/jekyll.yml` on every
push to `main`.

## Editing content

Two ways, both of which commit to `main` and trigger a deploy:

1. **Pages CMS**: sign in at [app.pagescms.org](https://app.pagescms.org) with
   GitHub and open this repo. The panel is defined by `.pages.yml`: blog posts,
   feature/comparison/solution pages, the homepage, plus the navigation menu and
   footer. No server or OAuth app to run.
2. **Directly in the repo**: edit the files under `_guides/`, `_blog/`, `_features/`,
   `_compare/`, `_solutions/`.

## Layout

| Path | What it holds |
| --- | --- |
| `_guides/`, `_blog/`, `_features/`, `_compare/`, `_solutions/` | page content + front matter |
| `_layouts/` | `post` (articles), `page` (marketing pages), `legal`, `default` |
| `_includes/` | head/SEO, JSON-LD, navbar, mobile drawer, footer, FAQ, breadcrumb, CTA |
| `_data/nav.yml`, `_data/footer.yml` | navigation and footer, shared by every page |
| `_plugins/toc.rb` | builds the "In this guide" contents from the article's headings |
| `sitemap.xml` | generated from the collections |

URLs come from the collection permalinks in `_config.yml`: `/features/<slug>/`,
`/solutions/<slug>/`, `/compare/<slug>/`, `/guides/<slug>/`, and `/blog/<slug>/`.
Guides contains task-based tutorials, goal planning, and the printable tracker.
Blog contains habit ideas, research, accountability topics, and app comparisons.
Each item belongs to exactly one collection. Both sections use the same listing
layout and a sidebar generated from their own collection. The accountability
research article belongs in Blog; the practical Habit Duo setup guide belongs
in Guides. They link to each other and have distinct content and canonical URLs.
Edit sidebar labels and
order on the article itself; there is no separate "Show in Guides" checkbox.

The retired flat URLs, legacy habit-streaks aliases, and former blog URLs of moved
guides redirect to their current pages. `_data/redirects.json` maps old paths to
new paths. Each file in `redirects/` declares an old URL as its `permalink` and
uses `_layouts/redirect.html`, which looks up the destination in that map.
These ordinary Jekyll pages work in both the branch-based GitHub Pages build
(safe mode, without custom plugins) and the custom Actions build. GitHub Pages
serves static HTML, so these use an immediate meta refresh and a canonical link,
with JavaScript preserving query strings and fragments. They are excluded from
the sitemap and resource navigation. When adding a mapping, add its matching
page in `redirects/` with `layout: redirect` and `sitemap: false`.
`_scripts/check_urls.rb` checks that current paths, legacy paths, and redirect
destinations exist. Always build into a clean destination after changing URLs.

`_scripts/check_seo.py` also gates deployment: it checks canonical URLs,
unique titles/descriptions, H1s, image alt attributes, internal links and
anchors, JSON-LD URLs, social sharing URLs, consistent Productify ratings,
indexable sitemap entries, and valid legacy redirects without chains. Run both checks against a fresh build:

```sh
bundle exec jekyll build
ruby _scripts/check_urls.rb
python3 _scripts/check_seo.py
```

Also verify redirects without custom plugins before changing their implementation:

```sh
bundle exec jekyll build --safe --destination /tmp/productify-safe-build
ruby _scripts/check_urls.rb /tmp/productify-safe-build
python3 _scripts/check_seo.py /tmp/productify-safe-build
```

The homepage is `index.html`. The `index.md` companion is excluded from
publishing by `_config.yml`; keep its product details synchronized before
ever enabling it. Feature, solution and comparison HTML is generated only
from its collection; do not add physical `index.html` files at those output
paths, since they would collide with the generated pages.

## Things worth knowing

- **New illustrations use WebP.** This is the site owner's format preference.
  Use WebP for article covers, responsive variants, and their social previews;
  do not add JPEG or PNG versions unless explicitly requested.
- **FAQs live in front matter**, not in the body. One list drives both the
  visible accordion and the `FAQPage` structured data. Google requires the two
  to match, and they had drifted apart on several posts before the migration.
- **The table of contents is generated** from `<h2 id="...">` headings. Three
  posts set an explicit `toc_items` list because some of their entries point at
  section wrappers rather than headings.
- **`heading`** overrides the visible `<h1>` where it deliberately differs from
  the `title` used for `og:title` and search results.
- **`sitemap: false`** keeps a page out of `sitemap.xml`. Canonical collection
  URLs are included automatically when their permalinks change.

## Local development

```sh
bundle install
bundle exec jekyll serve
```

Requires Ruby 3.x (CI pins 3.3).

## Download CTA checks

Primary download controls use `data-cta` to identify their placement. iOS users
go directly to the App Store; other devices go to `/download/`, which offers a
static QR code. The QR codes in `assets/qr/` are tagged per placement
(`ct=web-qr-<name>`) so desktop scans show in App Store Connect > Campaigns;
regenerate them with `python3 _scripts/build_qr.py`. The QR has no external service dependency.

The iPhone download popup (`_includes/download-popup.html`) opens after 30 s of
reading and a third of the page, at most once a week. A page can change that in
front matter, as `_blog/areas-of-life.html` does:

```yaml
download_popup:
  style: featured     # the same popup with a week of check-ins
  scroll_percent: 18  # opens once the reader has scrolled 18% of the page
  repeat_days: 7      # at most once every 7 days, the default
  campaign: areas_of_life_large_v2   # GA campaign for this page's popup events
```

The printable pages (EN, JA, DE and the German tools hub) use the featured popup
with `scroll_percent` set just past the last PDF button, so it never covers the
downloads; it also waits while a `.printable-next` app offer is on screen. German
and Japanese text is in `_data/i18n/<lang>.yml` (`popup:`).

Add `?preview-popup` to any URL to open the popup immediately.

Safari on iPhone and iPad also shows Apple's Smart App Banner (`apple-itunes-app`
meta in `_includes/head.html`, from `appstore_id` in `_config.yml`) on every page
except the download pages. Taps on it appear in App Store Connect as web referrals,
not as GA events.

Set `appstore_pt` in `_config.yml` to your App Store Connect provider token
(App Analytics > Campaigns) to tag every download link with campaign parameters:
`ct` is the button plus the page, e.g. `inline-b-stoic-habits` or
`hero-de-tools-30-day-habit-tracker` (40 characters max). App Store Connect then
reports installs per campaign. Left empty, links stay plain.

`download_page_click` measures visits to the handoff page; `download_click`
measures actual App Store CTA clicks. Review/source links are excluded. Neither
event measures installs, and scanning the static QR does not emit a web click.

With Playwright available in your Node environment and a local build served, run:

```sh
node _scripts/check_cta.cjs http://127.0.0.1:8768
```

Set `CHROME_PATH` to an installed Chrome executable if needed. The check blocks
external traffic and covers desktop, iPhone, Android, disabled JavaScript, and
blocked session storage. `CTA_SCREENSHOTS` optionally saves screenshots.

## Challenge invite links

The app's challenge invites are `https://productifyapp.org/c/<code>` (Universal
Links, see `apple-app-site-association`). With the app installed the link opens
the app. Without it, or when the iPhone opens the link in Safari, GitHub Pages
serves `404.html`, which shows a challenge invite for every `/c/` address and the
usual 404 text everywhere else. The page cannot read the challenge, so it only
says how to join: get the app, then tap the link again or enter the 6-character
code. GitHub Pages still answers these addresses with status 404.

The code is private. `404.html` and `_includes/scripts.html` report every invite
to Analytics as `/c/` (page title "Challenge invite") and tag its App Store
button `ct=invite-c`. Preview on a local build at `/c/test`.
