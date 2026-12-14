# Discover: API contract between productifyapp.org and the iOS app

The app's **Discover** tab is built from one public, read-only JSON feed that the
website generates on every deploy. The website owns the content (which articles,
in-app titles, goals, featured schedule, habit suggestions); the app owns the
native UI, habit creation, catalog validation, entitlements and analytics.

This file is kept identical in both repositories:
`surengab/productifyapp.github.io` (website) and the Productify iOS repo.
Editor how-to: `_data/discover/README.md` in the website repo.

| Piece | Where (website repo) |
|---|---|
| Discover configuration | `_data/discover/*.yml` (Pages CMS: "App Discover: …") |
| Feed builder | `api/v1/discover.json` (plain Liquid; what GitHub Pages' branch build publishes) |
| Feed builder with validation | `_plugins/discover_feed.rb` (runs in the GitHub Actions build and replaces the Liquid version with the same feed) |
| Unit tests | `_scripts/test_discover_feed.rb` |
| Feed and SEO checks (CI) | `_scripts/check_discover.py`, `_scripts/seo_snapshot.py`, `.github/workflows/jekyll.yml` |
| In-app reading mode | `IN-APP READER` block at the end of `shared.css` |

## Endpoint

`GET https://productifyapp.org/api/v1/discover.json`

- Static file on GitHub Pages: HTTPS, `Content-Type: application/json`,
  `Cache-Control: max-age=600`, `ETag` and `Last-Modified` (the app revalidates
  with `If-None-Match` / `If-Modified-Since`). Custom headers are not possible
  on GitHub Pages.
- No keys, no personal data, nothing user-specific. Not in the sitemap.
- Content only changes on deploy. Featured rotation and Daily Pick are
  computed on the device from the feed, so no daily rebuild is needed.

## Top level

```json
{
  "schemaVersion": 1,
  "revision": "9850462a73da",
  "updatedAt": "2026-12-14T17:53:48Z",
  "language": "en",
  "availableLanguages": [
    "en"
  ],
  "featured": {
    "rotation": {
      "mode": "weekly",
      "timezone": "UTC",
      "anchorDate": "2026-12-14"
    },
    "scheduled": [
      {
        "articleId": "bad-habits-list",
        "startDate": "2026-12-28",
        "endDate": "2027-01-10",
        "priority": 100
      }
    ],
    "fallbackArticleIds": [
      "how-to-build-habits-that-stick",
      "how-to-start-a-daily-habit",
      "morning-routine",
      "what-habits-to-track",
      "evening-routine",
      "productivity-at-work"
    ]
  },
  "categories": [
    {
      "id": "habits",
      "title": "Habits",
      "priority": 100
    }
  ],
  "goals": [
    {
      "id": "build-consistency",
      "title": "Build consistency",
      "description": "Small daily actions that keep going on busy days.",
      "icon": "repeat",
      "priority": 100,
      "articleIds": [
        "how-to-build-habits-that-stick",
        "how-to-start-a-daily-habit",
        "morning-routine",
        "what-habits-to-track",
        "how-long-to-build-a-habit",
        "how-to-use-a-habit-tracker"
      ],
      "habitIds": [
        "walk",
        "drink_some_water",
        "read",
        "stretch",
        "meditate",
        "plan_the_day",
        "plan_the_week"
      ],
      "templateIds": [
        "minimalist-morning"
      ]
    }
  ],
  "articles": [
    {
      "id": "how-to-start-a-daily-habit",
      "url": "https://productifyapp.org/guides/how-to-start-a-daily-habit/",
      "title": "Start Small",
      "description": "One small action, one reliable cue and a simple first-week plan.",
      "articleTitle": "How to Start a Daily Habit: A Practical First-Week Plan",
      "category": "habits",
      "goalIds": [
        "build-consistency",
        "morning-routine"
      ],
      "priority": 95,
      "difficulty": "beginner",
      "dailyCommitmentMinutes": 10,
      "readingTimeMinutes": 6,
      "imageUrl": "https://productifyapp.org/assets/blog/first-habit.jpg",
      "thumbnailUrl": "https://productifyapp.org/assets/blog/first-habit-720.jpg",
      "language": "en",
      "relatedArticleIds": [
        "how-to-build-habits-that-stick",
        "morning-routine"
      ],
      "actionPlan": {
        "id": "how-to-start-a-daily-habit",
        "title": "Put it into practice",
        "description": "Choose the one habit you want to start this week.",
        "habits": [
          {
            "habitId": "read",
            "suggestedTarget": 10,
            "unit": "pages",
            "frequency": "daily"
          },
          {
            "habitId": "stretch",
            "suggestedTarget": 5,
            "unit": "minutes",
            "frequency": "daily"
          },
          {
            "habitId": "meditate",
            "suggestedTarget": 5,
            "unit": "minutes",
            "frequency": "daily"
          }
        ],
        "templateId": "minimalist-morning"
      }
    }
  ],
  "recommendations": [
    {
      "id": "daily-reading",
      "title": "Read 10 Pages",
      "description": "A few pages a day adds up to several books a year.",
      "goalIds": [
        "grow-personally",
        "build-consistency"
      ],
      "difficulty": "beginner",
      "relatedArticleId": "how-to-start-a-daily-habit",
      "priority": 100,
      "habitId": "read",
      "suggestedTarget": 10,
      "unit": "pages",
      "frequency": "daily"
    }
  ]
}```
(Abbreviated to one item per list.)

| Field | Type | Meaning |
|---|---|---|
| `schemaVersion` | int | `1`. Bumped only for a breaking change. An app that doesn't know the version keeps its cached feed. |
| `revision` | string | 12 characters. Plugin build: hash of the content, changes exactly when something the app shows changes. Liquid build: the build time (`YYYYMMDDhhmm`), so it changes on every deploy. |
| `updatedAt` | ISO 8601 UTC | Plugin build: last commit to `_data/discover/`, independent of article dates. Liquid build: the build time. |
| `language` | string | Language of this feed. |
| `availableLanguages` | [string] | Languages with a feed. Only `en` today. |
| `featured` | object | Featured schedule (below). |
| `categories` | [Category] | Only categories with articles, highest `priority` first. |
| `goals` | [Goal] | Only goals with articles, highest `priority` first. |
| `articles` | [Article] | Enabled articles, highest `priority` first (ties: config order). |
| `recommendations` | [Recommendation] | Daily Pick pool, highest `priority` first (ties: config order). |

Optional fields are left out when empty; decode them as optional.

### Article

| Field | Type | Meaning |
|---|---|---|
| `id` | string | Stable id (`[a-z0-9-]`). Used in analytics, `featured`, `goals`, `relatedArticleIds`. |
| `url` | https URL | Existing public article: `/guides/…`, `/blog/…` or `/solutions/…` on productifyapp.org. |
| `title`, `description` | string | In-app title (≤ 40) and text (≤ 140). Show these, not the web title. |
| `articleTitle` | string | The article's public title, for reference. |
| `category` | string | Category id. |
| `goalIds` | [string] | Goal ids. |
| `priority` | int | Higher first. |
| `difficulty` | string | `beginner`, `intermediate` or `advanced`. |
| `dailyCommitmentMinutes` | int | Time the action plan takes per day. |
| `readingTimeMinutes` | int | Reading time. |
| `imageUrl` | https URL | Cover. |
| `thumbnailUrl` | https URL | Smaller cover for lists (same as `imageUrl` when the site has no small version). |
| `language` | string | Content language. |
| `minAppVersion` | string, optional | Hide the article in older app versions (compare as dotted numbers). |
| `relatedArticleIds` | [string] | Other articles in this feed. |
| `actionPlan` | ActionPlan | What to show under the article. |

**ActionPlan**: `id` (= article id), `title`, `description`, `habits` [HabitSuggestion], `templateId` (optional).

**HabitSuggestion**: `habitId`, `suggestedTarget` (optional number), `unit` (present with a target; always the habit's own unit in the app), `frequency` (`daily`, `weekly` or `monthly`).

### Category

`id`, `title` (English fallback; the app may show its own translation for known ids), `priority`.

### Goal

`id`, `title`, `description`, `icon` (SF Symbols name), `priority`, `articleIds`,
`habitIds` (from its articles' action plans and its Daily Picks), `templateIds`.

### Recommendation (Daily Pick)

`id`, `habitId`, `suggestedTarget` (optional), `unit` (with a target),
`frequency`, `title`, `description`, `goalIds`, `difficulty`,
`relatedArticleId` (optional), `priority`, `availableFrom` / `availableUntil`
(optional `YYYY-MM-DD`, inclusive).

### Featured

```json
"featured": {
  "rotation": { "mode": "weekly", "timezone": "UTC", "anchorDate": "2026-12-14" },
  "scheduled": [ { "articleId": "bad-habits-list", "startDate": "2026-12-28", "endDate": "2027-01-10", "priority": 100 } ],
  "fallbackArticleIds": [ "how-to-build-habits-that-stick", "how-to-start-a-daily-habit" ]
}
```

## Selection algorithms (run in the app)

Use today's date in UTC. Ignore ids the app can't show (unknown, or
`minAppVersion` too new), and move on to the next candidate.

**Featured article**
1. Candidates: `scheduled` entries with `startDate ≤ today ≤ endDate`.
   Pick the highest `priority`; ties: earliest `startDate`, then list order.
2. If none: `week = floor((today − anchorDate) / 7 days)` (negative before the
   anchor) and pick `fallbackArticleIds[week mod count]` (mod is always ≥ 0).
3. If the list is empty: show no featured card.

**Daily Pick**
1. Pool: `recommendations` available today (`availableFrom ≤ today ≤ availableUntil`, missing bounds = open), in feed order.
2. `day = days since 1970-01-01`; pick `pool[day mod count]`.
3. The app may skip a habit the user already tracks and take the next one.

Reference implementations with tests: `Discover.featured_article` and
`Discover.daily_pick` in `_plugins/discover_feed.rb`.

## Habit and template ids

- **Habit id**: the built-in habit's localization key without `_text`
  (`read` ↔ `read_text` in `StaticHabitsSet.swift`). The full list with units is
  in `_data/discover/catalog.yml`, mirrored from app commit b1350274.
- **Template id**: the template's name in `HabitTemplates.json`, lowercased,
  apostrophes removed, other characters turned into `-`
  (`Seneca's Evening Review` → `senecas-evening-review`). All templates are
  premium today; the app shows its paywall to free users.
- The website rejects ids missing from `catalog.yml`; the app still validates
  every id against its own catalog and hides ones it doesn't know.
- Renaming a habit key or a template in the app changes its id: update
  `catalog.yml` and the Discover config in the same release cycle.

## Compatibility rules

- Add fields freely; never rename, remove or change the type of a field without
  bumping `schemaVersion`.
- The app ignores unknown fields, drops one malformed entry rather than the
  whole feed, opens only https productifyapp.org article URLs in the app, and
  never runs anything from the feed: it only holds content and ids.

## In-app reading mode

The app loads the article's normal URL in a `WKWebView` and, with a
`WKUserScript` at document start (main frame only), runs:

```js
document.documentElement.classList.add('app', 'dark', 'app-title'); // or 'light', from the app theme
window['ga-disable-G-M3DE9J4KYW'] = true;                   // the site's GA4; Discover is tracked in Firebase
```

`app-title` is added only for articles in the feed: the app then draws
"CATEGORY · N MIN READ", the in-app `title` and a key takeaway (the article's
`description`) natively above the page, and `shared.css` hides the page's own
h1, category tag, Published/Updated line, intro (`.lead`) and Quick answer
(`.article-summary`); on solution pages the hero eyebrow, date line, h1 and intro.
The cover is shown at 2:1. A page reached through a link
inside an article gets no `app-title` and keeps its own title. CSS only: the
HTML, dates and structured data don't change.

`shared.css` then hides the header, navigation, footer, breadcrumb, sidebar,
sticky/inline/banner CTAs, the download popup, QR codes, App Store and
`/download/` links and the "Free to download" note under hero badges; makes the
background transparent; uses the system font at the Dynamic Type size
(`-apple-system-body`); and remaps the colour variables in dark mode. There is
no `?embed=ios` URL, so no second indexable copy exists and canonical URLs,
structured data and the sitemap are unchanged. The site has no cookie banner
or consent-gated script, so nothing legally required is hidden.

Links: other productifyapp.org guides, blog posts and solution pages open in
the app; any other https link in an in-app Safari view; other schemes are
ignored. New article components should use the `--ink*`, `--bg*`, `--surface`,
`--border` and `--blue*` variables so they work in dark mode.

## Localization

English only: guides and solution pages exist only in English, and the few
translated blog posts are not reviewed in-app content. Every app language uses
`discover.json` (`language: "en"`). When reviewed translations exist, add
`/api/v1/discover/<lang>.json` with the same ids and localized titles, list the
language in `availableLanguages`, and let the app fall back to `discover.json`.
Never list a language without a feed.

## SEO guarantees (checked before every deploy)

- Discover settings live only in `_data/discover/`; content files with `app:` or
  `discover:` keys fail the build.
- A second build with `DISCOVER_DISABLED=1` must produce identical HTML,
  canonical URLs, titles, descriptions, robots tags, published/modified dates,
  hreflang and sitemap `<lastmod>` values.
- The feed is excluded from the sitemap.

## Analytics (Firebase, in the app)

`discover_opened`, `discover_category_selected`, `discover_goal_selected`,
`discover_featured_article_opened`, `discover_article_opened`,
`discover_article_completed` (90% scrolled, once per article per session),
`discover_action_plan_opened` (the article's action plan sheet), `discover_habit_recommended`, `discover_habit_add_tapped`,
`discover_habit_created` (only when the habit is saved),
`discover_template_opened`. Parameters: `article_id`, `category_id`, `goal_id`,
`habit_id`, `template_id`, `source` (`article`, `daily_pick`, `goal`, `featured`,
`list`, `category`, `link`), `reading_time`, `content_language`; never user-entered
text or health data. The primary success metric is `discover_habit_created`.
