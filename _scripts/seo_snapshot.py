"""SEO snapshot of a built site, and a comparison of two snapshots.

  python3 _scripts/seo_snapshot.py _site [--source .] > before.json
  python3 _scripts/seo_snapshot.py --compare before.json after.json

Per HTML page: canonical, title, meta description, robots, Open Graph url/title/
description, hreflang alternates, JSON-LD and visible published/modified dates,
and a hash of the whole page. Plus every sitemap URL with its <lastmod>, and
(with --source) a hash of every content source file. Used by check_discover.py
to prove that Discover never changes what search engines see.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

FIELDS = {
    'canonical': r'<link rel="canonical" href="([^"]*)"',
    'title': r'<title>(.*?)</title>',
    'description': r'<meta name="description" content="([^"]*)"',
    'robots': r'<meta name="robots" content="([^"]*)"',
    'og_url': r'<meta property="og:url" content="([^"]*)"',
    'og_title': r'<meta property="og:title" content="([^"]*)"',
    'og_description': r'<meta property="og:description" content="([^"]*)"',
}
HREFLANG = re.compile(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)">')
JSONLD_DATES = re.compile(r'"(datePublished|dateModified)":\s*"([^"]+)"')
VISIBLE_DATES = re.compile(r'<time[^>]*datetime="([^"]+)"[^>]*itemprop="(datePublished|dateModified)"')
# Build-time noise that is not content: the stylesheet cache-buster, and the
# order of hreflang links (it follows file-system order, not the page).
CSS_VERSION = re.compile(r'(\.css)\?v=\d+')
SOURCE_DIRS = ('_guides', '_blog', '_solutions', '_features', '_compare')


def page_snapshot(html):
    page = {}
    for key, pattern in FIELDS.items():
        found = re.findall(pattern, html, re.S)
        page[key] = [v.strip() for v in found]
    page['hreflang'] = sorted(HREFLANG.findall(html))
    page['jsonld_dates'] = JSONLD_DATES.findall(html)
    page['visible_dates'] = VISIBLE_DATES.findall(html)
    normalized = CSS_VERSION.sub(r'\1', HREFLANG.sub('', html))
    page['hash'] = hashlib.sha256(normalized.encode()).hexdigest()[:16]
    return page


def snapshot(site, source=None):
    site = Path(site)
    pages = {str(p.relative_to(site)): page_snapshot(p.read_text(encoding='utf-8', errors='replace'))
             for p in sorted(site.rglob('*.html'))}
    sitemap = {}
    sitemap_file = site / 'sitemap.xml'
    if sitemap_file.exists():
        for block in re.findall(r'<url>(.*?)</url>', sitemap_file.read_text(encoding='utf-8'), re.S):
            loc = re.search(r'<loc>(.*?)</loc>', block)
            lastmod = re.search(r'<lastmod>(.*?)</lastmod>', block)
            if loc:
                sitemap[loc.group(1).strip()] = lastmod.group(1).strip() if lastmod else None
    result = {'pages': pages, 'sitemap': sitemap}
    if source:
        src = Path(source)
        result['sources'] = {str(p.relative_to(src)): hashlib.sha256(p.read_bytes()).hexdigest()[:16]
                             for d in SOURCE_DIRS for p in sorted((src / d).glob('*'))}
    return result


def compare(a, b):
    """Differences between two snapshots, as readable lines (empty = identical)."""
    out = []
    for section in ('pages', 'sitemap', 'sources'):
        left, right = a.get(section, {}), b.get(section, {})
        for key in sorted(set(left) | set(right)):
            if key not in right:
                out.append(f'{section}: {key} removed')
            elif key not in left:
                out.append(f'{section}: {key} added')
            elif left[key] != right[key]:
                if section == 'pages':
                    fields = [f for f in left[key] if left[key][f] != right[key].get(f)]
                    out.append(f'{section}: {key} changed ({", ".join(fields)})')
                else:
                    out.append(f'{section}: {key} changed ({left[key]} -> {right[key]})')
    return out


if __name__ == '__main__':
    if sys.argv[1:2] == ['--compare']:
        diff = compare(json.load(open(sys.argv[2])), json.load(open(sys.argv[3])))
        print('\n'.join(diff) if diff else 'identical')
        sys.exit(1 if diff else 0)
    source = sys.argv[sys.argv.index('--source') + 1] if '--source' in sys.argv else None
    json.dump(snapshot(sys.argv[1], source), sys.stdout, indent=1, sort_keys=True)
