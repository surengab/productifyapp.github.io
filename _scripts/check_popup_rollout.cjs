// Run after a Jekyll build: node _scripts/check_popup_rollout.cjs <build-directory>
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { join } = require('node:path');

const root = process.argv[2] || '_site';
const hasPopup = page => readFileSync(join(root, page), 'utf8').includes('id="downloadPopup"');
const homepage = readFileSync(join(root, 'index.html'), 'utf8');

assert.match(homepage, /sitewide_mobile_download_v1/);
assert.match(homepage, /if \(!popupMobile\.matches/);
assert.doesNotMatch(homepage, /downloadPopup\.showModal\(/);
assert.doesNotMatch(homepage, /download-popup--featured/);

// areas-of-life opts into the featured sheet, at 18% of the page, every 7 days at most.
const areas = readFileSync(join(root, 'blog/areas-of-life/index.html'), 'utf8');
assert.match(areas, /class="download-popup download-popup--featured"/);
assert.match(areas, /data-scroll="18" data-repeat-days="7"/);
assert.equal((areas.match(/id="downloadPopup"/g) || []).length, 1);

// Printable pages: featured sheet, opening only after the last PDF button (per-page scroll depth).
for (const [page, at] of [
    ['guides/habit-tracker-printable/index.html', 42], ['ja/tools/habit-tracker-printable/index.html', 60],
    ['de/tools/habit-tracker-printable/index.html', 57], ['de/tools/index.html', 31]
]) assert.match(readFileSync(join(root, page), 'utf8'), new RegExp(`download-popup--featured" id="downloadPopup"[^>]*data-scroll="${at}" data-repeat-days="7"`), page);

for (const page of [
    'index.html', 'pricing/index.html', 'features/habit-duo/index.html',
    'compare/productify-vs-loop/index.html', 'solutions/morning-routine/index.html',
    'guides/habit-duo/index.html', 'guides/index.html'
]) assert.equal(hasPopup(page), true, `${page} should include the mobile offer`);

for (const page of ['download/index.html', '404.html', 'editorial/index.html', 'privacy.html', 'blog/habit-duo/index.html']) {
    assert.equal(hasPopup(page), false, `${page} should not show the offer`);
}

console.log('Popup rollout targets verified');
