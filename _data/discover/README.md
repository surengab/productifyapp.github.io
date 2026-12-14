# Discover: editor guide

This folder controls the **Discover** tab of the Productify iOS app. The build
turns it into https://productifyapp.org/api/v1/discover.json, and the app picks
up changes the next time it refreshes, with no App Store release.

Edit these files in Pages CMS (**App Discover: …** in the sidebar) or directly
in git. The API contract for the app is in `/DISCOVER.md`.

| File | What it controls |
|---|---|
| `articles.yml` | Which articles appear, their in-app title and text, category, goals, action plan |
| `featured.yml` | The large card at the top: date-scheduled features and the weekly rotation |
| `recommendations.yml` | The Daily Pick pool: one habit suggestion per day |
| `goals.yml` | "Explore by goal" entries |
| `categories.yml` | Category chips |
| `catalog.yml` | The app's habit and template ids (developer-maintained; validation only) |

**Never put Discover settings in an article's own file.** The site dates every
page from the last git commit of its file: the "Updated" line, `dateModified`
and the sitemap `<lastmod>`. App-only edits there would tell Google the article
changed. Everything Discover needs lives here, so articles are never touched.

## Publish an article in Discover

The article must already be published on the website. Then add an entry to
`articles.yml`:

```yaml
  - id: how-to-start-a-daily-habit           # stable; used in analytics, featured and related
    path: /guides/how-to-start-a-daily-habit/ # the article's URL path
    enabled: true
    title: Start Small                        # in-app title, max 40 characters
    description: One small action, one reliable cue and a simple first-week plan.   # max 140
    category: habits                          # id from categories.yml
    goals: [build-consistency, morning-routine]   # ids from goals.yml
    priority: 95                              # higher shows first
    difficulty: beginner                      # beginner | intermediate | advanced
    daily_minutes: 10                         # time the habits take per day
    related: [how-to-build-habits-that-stick] # other article ids (optional)
    # image: /assets/blog/x.webp              # optional cover override (default: the article's image)
    # reading_minutes: 6                      # optional; default: the article's read_time
    # min_app_version: "5.36"                 # optional; older apps hide the article
    action_plan:
      title: Put it into practice
      description: Choose the one habit you want to start this week.
      habits:
        - { id: read, target: 10, unit: pages }        # target and unit optional
        - { id: meditate, target: 5, unit: minutes }
        - { id: plan_the_week, frequency: weekly }     # daily (default) | weekly | monthly
      template: minimalist-morning                     # optional
```

Habit ids, their units and template ids are listed in `catalog.yml`. A `unit`
must be the habit's own unit (the app sets the goal in that unit). The in-app
title and text don't change the article's public SEO title or description.

## Remove an article

Set `enabled: false` to hide it (it disappears from featured, goals, related
links and Daily Pick links automatically), or delete the entry. Its id must
not stay in `featured.yml` or `related` lists if you delete it.

## Feature an article

The app chooses the featured card itself each day (UTC), so rotation never
needs a rebuild:

1. If a `scheduled` entry covers today, the highest `priority` one wins
   (then the earliest start).
2. Otherwise the `fallback` list rotates: one article per week, starting at
   `anchor_date` (a Monday), cycling forever.

```yaml
scheduled:
  - { article: bad-habits-list, start: 2026-12-28, end: 2027-01-10, priority: 100 }
fallback:
  - how-to-build-habits-that-stick
  - how-to-start-a-daily-habit
```

## Daily Pick habits

Each entry in `recommendations.yml` is one habit suggestion; the app shows one
per day from the entries available that day.

```yaml
  - id: daily-reading            # stable
    habit: read                  # id from catalog.yml
    target: 10                   # optional
    unit: pages                  # optional; must be the habit's unit
    frequency: daily             # optional
    title: Read 10 Pages         # max 40
    description: A few pages a day adds up to several books a year.   # max 100
    goals: [grow-personally]
    difficulty: beginner
    article: how-to-start-a-daily-habit   # optional related article id
    priority: 100
    available_from: 2026-12-26   # optional, inclusive
    available_until: 2027-01-31  # optional, inclusive
```

## Add a goal or a category

Add it to `goals.yml` (id, title, description, an SF Symbols icon name,
priority) or `categories.yml` (id, title, priority), then list its id on at
least one article. Goals and categories without an enabled article are not
published, so the app never shows an empty one. A goal's articles, habits and
templates are collected from the articles automatically.

## Check your changes locally

```sh
bundle exec jekyll build                     # stops with a list of problems if the config is invalid
ruby _scripts/test_discover_feed.rb          # unit tests of the feed builder
python3 _scripts/check_discover.py           # checks the built feed
# prove Discover changes nothing search engines see:
DISCOVER_DISABLED=1 bundle exec jekyll build --destination _site_without_discover
python3 _scripts/check_discover.py _site --compare _site_without_discover
```

The same checks run in GitHub Actions before every deploy; a failure keeps the
current site and feed online.

While the site is published by GitHub Pages' branch build (Settings › Pages ›
Source: "Deploy from a branch"), custom plugins don't run: the feed comes from
the plain Liquid template `api/v1/discover.json` and nothing is validated on
deploy. A mistake doesn't break the site, but an entry whose page path is wrong
is silently left out, so run the build above before pushing.

## Preview an article as the app shows it

Open the article in Safari on a Mac, choose Develop › Show JavaScript Console
and run:

```js
document.documentElement.classList.add('app', 'dark')   // or 'light'
```

The page switches to the in-app reading mode: no header, footer, banners or
download links, system font, transparent background.

## Troubleshooting

| Build message | Fix |
|---|---|
| `habit "x" is not in catalog.yml` | Use an id from `catalog.yml` (e.g. `drink_some_water`, not `drink_water`). |
| `read is tracked in pages, not minutes` | Use the habit's unit from `catalog.yml`, or leave `unit` out. |
| `no published page at /path/` | Check the path (with both slashes) and that the article is published. |
| `the article has no read_time; set reading_minutes` | Add `reading_minutes` to the entry. |
| `cover image "…" not found` | Fix the `image` path; it must exist in the repo. |
| `… is not a date like 2027-01-31` | Use `YYYY-MM-DD`. |
| `fallback needs at least one enabled article` | Keep at least one enabled article in the rotation. |
| `move its Discover settings to _data/discover/articles.yml` | Remove `app:` / `discover:` keys from the article file. |
| `Discover changed SEO output: …` | Something now makes pages depend on Discover; undo it. |
