"""Check the iOS Discover feed and that Discover leaves SEO untouched.

Usage (after `jekyll build`):
  python3 _scripts/check_discover.py [_site] [--compare _site_without_discover]

1. The built /api/v1/discover.json is valid (contract: DISCOVER.md): schema
   version, revision and timestamp, unique ids, every reference resolves, every
   article page and image exists in the build.
2. No content source file carries Discover settings (they would move its git
   date, and with it "Updated", dateModified and the sitemap <lastmod>).
3. The feed is not in the sitemap.
4. With --compare: a build made with DISCOVER_DISABLED=1 has identical HTML
   pages, SEO metadata, dates and sitemap, so Discover changes nothing a
   search engine sees; and its feed (the plain Liquid version that GitHub
   Pages' branch build publishes) matches the plugin's, apart from revision
   and updatedAt.
The feed's own config rules are enforced earlier, by _plugins/discover_feed.rb.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from seo_snapshot import compare, snapshot  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ORIGIN = 'https://productifyapp.org/'
args = [a for a in sys.argv[1:] if not a.startswith('--')]
SITE = Path(args[0] if args else '_site')
errors = []


def err(message):
    errors.append(message)


def built(url):
    path = SITE / url[len(ORIGIN):]
    return (path / 'index.html').is_file() if url.endswith('/') else path.is_file()


feed_file = SITE / 'api/v1/discover.json'
if not feed_file.is_file():
    err('api/v1/discover.json was not built (is _data/discover/ or api/v1/discover.json missing?)')
    feed = {}
else:
    feed = json.loads(feed_file.read_text(encoding='utf-8'))

if feed:
    if feed.get('schemaVersion') != 1:
        err('schemaVersion must stay 1 (add fields, never rename or remove)')
    if not re.fullmatch(r'[0-9a-f]{12}', str(feed.get('revision'))):
        err('revision must be a 12-character content hash')
    if not re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ', str(feed.get('updatedAt'))):
        err('updatedAt must be an ISO 8601 UTC time')
    if feed.get('language') not in feed.get('availableLanguages', []):
        err('language must be one of availableLanguages')

    articles = {a.get('id'): a for a in feed.get('articles', [])}
    if len(articles) != len(feed.get('articles', [])):
        err('article ids are not unique')
    if not articles:
        err('the feed has no articles')
    categories = {c['id'] for c in feed.get('categories', [])}
    goals = {g['id'] for g in feed.get('goals', [])}
    for aid, a in articles.items():
        for key in ('url', 'imageUrl', 'thumbnailUrl'):
            value = str(a.get(key, ''))
            if not value.startswith(ORIGIN):
                err(f'{aid}: {key} must start with {ORIGIN}')
            elif not built(value):
                err(f'{aid}: {value} is not in the build')
        if a.get('category') not in categories:
            err(f'{aid}: category {a.get("category")!r} is not in the feed')
        for g in a.get('goalIds', []):
            if g not in goals:
                err(f'{aid}: goal {g!r} is not in the feed')
        for r in a.get('relatedArticleIds', []):
            if r not in articles:
                err(f'{aid}: related article {r!r} is not in the feed')
        if not a.get('actionPlan', {}).get('habits'):
            err(f'{aid}: action plan has no habits')
    for g in feed.get('goals', []):
        if not g.get('articleIds'):
            err(f'goal {g["id"]}: published without articles')
        for r in g.get('articleIds', []):
            if r not in articles:
                err(f'goal {g["id"]}: article {r!r} is not in the feed')
    featured = feed.get('featured', {})
    for s in featured.get('scheduled', []):
        if s.get('articleId') not in articles:
            err(f'featured: scheduled article {s.get("articleId")!r} is not in the feed')
        if s.get('startDate', '') > s.get('endDate', ''):
            err(f'featured: {s.get("articleId")} starts after it ends')
    if not featured.get('fallbackArticleIds'):
        err('featured: the weekly rotation is empty')
    for r in featured.get('fallbackArticleIds', []):
        if r not in articles:
            err(f'featured: rotation article {r!r} is not in the feed')
    rec_ids = [r.get('id') for r in feed.get('recommendations', [])]
    if len(set(rec_ids)) != len(rec_ids):
        err('recommendation ids are not unique')
    for r in feed.get('recommendations', []):
        if r.get('relatedArticleId') and r['relatedArticleId'] not in articles:
            err(f'recommendation {r["id"]}: article {r["relatedArticleId"]!r} is not in the feed')

# Discover settings must never live in a content file.
for folder in ('_guides', '_blog', '_solutions', '_features', '_compare'):
    for path in sorted((ROOT / folder).glob('*.html')):
        front = path.read_text(encoding='utf-8').split('\n---', 1)[0]
        if re.search(r'^(app|discover):', front, re.M):
            err(f'{path.relative_to(ROOT)}: move its Discover settings to _data/discover/articles.yml')

sitemap = SITE / 'sitemap.xml'
if sitemap.is_file() and '/api/' in sitemap.read_text(encoding='utf-8'):
    err('sitemap.xml lists an /api/ URL')

if '--compare' in sys.argv:
    other = Path(sys.argv[sys.argv.index('--compare') + 1])
    diff = compare(snapshot(other), snapshot(SITE))
    errors += [f'Discover changed SEO output: {line}' for line in diff]
    liquid = other / 'api/v1/discover.json'
    if not liquid.is_file():
        err(f'{liquid} was not built')
    elif feed:
        plain = json.loads(liquid.read_text(encoding='utf-8'))
        for key in ('revision', 'updatedAt'):
            plain.pop(key, None)
        if plain != {k: v for k, v in feed.items() if k not in ('revision', 'updatedAt')}:
            err('the Liquid feed (api/v1/discover.json) differs from the plugin feed: keep them in step')

if errors:
    print('Discover check failed:\n  ' + '\n  '.join(errors))
    sys.exit(1)
extra = ' SEO output identical with and without Discover.' if '--compare' in sys.argv else ''
print(f'discover.json OK: {len(feed["articles"])} articles, {len(feed["goals"])} goals, '
      f'{len(feed["recommendations"])} daily picks, revision {feed["revision"]}.{extra}')
