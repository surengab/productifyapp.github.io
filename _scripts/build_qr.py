"""Tagged App Store QR codes for the desktop handoff (assets/qr/<name>.svg).

Each placement gets its own App Store Connect campaign (ct=web-qr-<name>), so
installs from a desktop scan show up in App Store Connect > Campaigns, which a
plain QR cannot do. No storefront in the URL: the App Store opens the
scanner's own country. Run after changing a name:  python3 _scripts/build_qr.py
"""
from pathlib import Path
from reportlab.graphics.barcode.qrencoder import QRCode, QRErrorCorrectLevel

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'assets' / 'qr'
PT = '119082781'
LANGS = ['de', 'fr', 'ja', 'ko']
NAMES = ['download', 'inline', 'banner', 'printable', 'areas-tool', 'alongside'] + \
        [f'{kind}-{lang}' for kind in ('download', 'landing', 'printable', 'alongside') for lang in LANGS]


def svg(url, border=4):
    qr = QRCode(None, QRErrorCorrectLevel.M)
    qr.addData(url)
    qr.make()
    n = qr.getModuleCount()
    size = n + 2 * border
    runs = []
    for r in range(n):
        c = 0
        while c < n:
            if qr.isDark(r, c):
                start = c
                while c < n and qr.isDark(r, c):
                    c += 1
                runs.append(f'M{start + border},{r + border}h{c - start}v1h-{c - start}z')
            else:
                c += 1
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" width="220" height="220" '
            f'shape-rendering="crispEdges"><title>Open Productify in the App Store</title><desc>{url.replace("&", "&amp;")}</desc>'
            f'<rect width="{size}" height="{size}" fill="white"/><path d="{"".join(runs)}" fill="black"/></svg>\n')


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    for name in NAMES:
        ct = f'web-qr-{name}'
        assert len(ct) <= 40
        (OUT / f'{name}.svg').write_text(svg(f'https://apps.apple.com/app/id1389900237?pt={PT}&ct={ct}&mt=8'))
    print(f'Wrote {len(NAMES)} QR codes to {OUT.relative_to(ROOT)}/')
