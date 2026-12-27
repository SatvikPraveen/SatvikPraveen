#!/usr/bin/env python3
"""Refresh the Google Scholar citation count shown by the README badge.

Usage:  python3 scripts/update_citations.py

Reads the total citation count from the public Scholar profile and writes
Assets/citations.svg, the badge image the README shows, plus
Assets/citations.json with the same count. The badge is a file in this
repository, so it does not depend on an outside badge service being up. If
Scholar blocks the request or the page layout changes, the script exits
non-zero and leaves both files untouched, so the badge keeps its last good
value.
"""
import json, os, re, sys, urllib.request

SCHOLAR_ID = "BMr6EWAAAAAJ"
URL = f"https://scholar.google.com/citations?user={SCHOLAR_ID}&hl=en"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, "Assets", "citations.json")
SVG = os.path.join(REPO, "Assets", "citations.svg")

LOGO = "data:image/svg+xml;base64,PHN2ZyBmaWxsPSJ3aGl0ZSIgcm9sZT0iaW1nIiB2aWV3Qm94PSIwIDAgMjQgMjQiIHhtbG5zPSJodHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyI+PHRpdGxlPkdvb2dsZSBTY2hvbGFyPC90aXRsZT48cGF0aCBkPSJNNS4yNDIgMTMuNzY5TDAgOS41IDEyIDBsMTIgOS41LTUuMjQyIDQuMjY5QzE3LjU0OCAxMS4yNDkgMTQuOTc4IDkuNSAxMiA5LjVjLTIuOTc3IDAtNS41NDggMS43NDgtNi43NTggNC4yNjl6TTEyIDEwYTcgNyAwIDEgMCAwIDE0IDcgNyAwIDAgMCAwLTE0eiIvPjwvc3ZnPg=="

def badge_svg(count):
    """Flat-square badge: grey "Citations" label with the Scholar logo, blue count."""
    value = str(count)
    tl = 70 * len(value) - 10          # text length in tenths of a pixel (Verdana 11px digits)
    vw = tl // 10 + 10                 # width of the blue box
    w = 76 + vw
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="20" role="img" '
        f'aria-label="Citations: {value}"><title>Citations: {value}</title>'
        f'<g shape-rendering="crispEdges"><rect width="76" height="20" fill="#555"/>'
        f'<rect x="76" width="{vw}" height="20" fill="#4285f4"/></g>'
        f'<g fill="#fff" text-anchor="middle" font-family="Verdana,Geneva,DejaVu Sans,sans-serif" '
        f'text-rendering="geometricPrecision" font-size="110">'
        f'<image x="5" y="3" width="14" height="14" href="{LOGO}"/>'
        f'<text x="475" y="140" textLength="490" transform="scale(.1)">Citations</text>'
        f'<text x="{750 + vw * 5}" y="140" textLength="{tl}" transform="scale(.1)">{value}</text>'
        f'</g></svg>\n')

def fetch():
    req = urllib.request.Request(URL, headers={"User-Agent": UA, "Accept-Language": "en"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")

def main():
    try:
        html = fetch()
    except Exception as e:
        sys.exit(f"fetch failed: {e}")
    # The stats table lists citations (all, since year), h-index, i10-index;
    # the first gsc_rsb_std cell is total citations.
    cells = re.findall(r'class="gsc_rsb_std">(\d+)<', html)
    if not cells:
        sys.exit("citation count not found (blocked or page layout changed)")
    count = int(cells[0])

    badge = {"schemaVersion": 1, "label": "Citations", "message": str(count),
             "color": "4285F4", "namedLogo": "googlescholar", "logoColor": "white",
             "style": "flat-square", "cacheSeconds": 3600}
    with open(OUT, "w") as f:
        json.dump(badge, f, indent=2)
        f.write("\n")
    with open(SVG, "w") as f:
        f.write(badge_svg(count))
    print(f"citations: {count}")

if __name__ == "__main__":
    main()
