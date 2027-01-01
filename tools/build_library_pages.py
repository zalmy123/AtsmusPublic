#!/usr/bin/env python3
"""Build the Technology Library pages (/technology/ and its articles).

Content lives in tools/library_pages.json. The header, footer, fonts, styles and
analytics come from index.html, so every page keeps the site's exact look.
After editing index.html or the JSON, run from the repo root:

    python3 tools/build_section_pages.py && python3 tools/build_library_pages.py
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import build_section_pages as sec  # noqa: E402

SITE = sec.SITE
UPDATED = "2026-12-18"
UPDATED_TEXT = "December 18, 2026"
# Pages changed after launch: page id -> (ISO date, text shown)
REVISED = {p: ("2027-01-01", "January 1, 2027") for p in (
    "technology",
    "gps-denied-navigation",
    "how-it-works",
    "flight-test-results",
    "drone-delivery-navigation",
    "gps-spoofing-detection",
    "passive-drone-detection-radar",
    "fiber-optic-drone-detection",
    "glossary",
    "non-cooperative-networks",
    "contested-pnt-comparison",
    "part-108-sora-requirements",
    "c2-modem-vs-cellular-receiver",
    "hub-coverage-study",
    "how-passive-radar-works",
    "airport-drone-detection",
    "airt-ray-tracing",
    "imsi-catcher-detection")}
FIRST = {"imsi-catcher-detection": "2026-12-30"}  # launch date, if later than UPDATED
AUTHOR = "Dr. Moshe Levin"
AUTHOR_ROLE = "CTO"

PAGES = json.loads((ROOT / "tools" / "library_pages.json").read_text(encoding="utf-8"))
BY_ID = {p["id"]: p for p in PAGES}
HUB_IDS = ["gps-denied-navigation", "drone-delivery-navigation", "passive-drone-detection-radar"]
EYEBROW = {
    "technology": "Technology library",
    "gps-denied-navigation": "ATSMUS AIR · GPS-denied navigation",
    "drone-delivery-navigation": "ATSMUS AIR · Drone delivery",
    "passive-drone-detection-radar": "PDDR · Drone detection",
}
# Pages referenced in the copy that are not published as library pages.
EXTERNAL = {}
DROP = {"news"}

esc = lambda s: html.escape(str(s or ""), quote=True)


def hub_of(p):
    if p["id"] in HUB_IDS or p["parent"] in (None, "technology"):
        return p["id"] if p["id"] in HUB_IDS else "technology"
    return p["parent"]


def fix_links(h: str) -> str:
    # Links to unpublished pages are removed together with their separator.
    for pid in DROP:
        h = re.sub(r'\s*·\s*<a href="#%s"[^>]*>.*?</a>' % pid, "", h)
        h = re.sub(r'<a href="#%s"[^>]*>(.*?)</a>' % pid, r"\1", h)

    def sub(m):
        pid = m.group(1)
        url = BY_ID[pid]["url"] if pid in BY_ID else EXTERNAL.get(pid)
        assert url, pid
        return f'<a href="{url}" class="lib-link"'
    return re.sub(r'<a href="#([a-z0-9-]+)" data-pl', sub, h)


def block_html(b):
    t = b["t"]
    if t == "lead":
        return f'<p class="lib-lead">{fix_links(b["h"])}</p>'
    if t == "p":
        return f"<p>{fix_links(b['h'])}</p>"
    if t == "fig":  # inline drawing, no extra download
        return b["h"]
    if t == "h3":
        return f"<h2>{fix_links(b['h'])}</h2>"
    if t in ("ul", "ol"):
        items = []
        for it in b["items"]:
            sub = "".join(f"<li>{fix_links(s)}</li>" for s in it["sub"])
            items.append(f"<li>{fix_links(it['h'])}" + (f"<ul>{sub}</ul>" if sub else "") + "</li>")
        return f"<{t}>" + "".join(items) + f"</{t}>"
    if t == "table":
        rows = b["rows"]
        spec = len(rows[0]) == 2 and not rows[0][1]
        head = "".join(f"<th scope=\"col\">{fix_links(c)}</th>" for c in rows[0])
        body = "".join(
            "<tr>" + "".join(
                (f"<th scope=\"row\">{fix_links(c)}</th>" if x == 0 else f"<td>{fix_links(c)}</td>")
                for x, c in enumerate(r)
            ) + "</tr>"
            for r in rows[1:]
        )
        return f'<div class="lib-table{" lib-spec" if spec else ""}"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'
    raise ValueError(t)


def link_list(txt):
    out = []
    for s in [x.strip() for x in (txt or "").split(",") if x.strip()]:
        base = re.sub(r"\s*\(.*\)$", "", s).lower()
        hit = next((p for p in PAGES if p["short"].lower() == base), None) or next(
            (p for p in PAGES if base.startswith(p["short"].lower())), None)
        if hit:
            out.append(f'<a href="{hit["url"]}">{esc(s)}</a>')
    return "".join(out)


def crumbs(p):
    items = [("ATSMUS", SITE + "/")]
    if p["id"] != "technology":
        items.append(("Technology", SITE + "/technology/"))
    h = hub_of(p)
    if h != "technology" and h != p["id"]:
        items.append((BY_ID[h]["short"], SITE + BY_ID[h]["url"]))
    items.append((p["short"], SITE + p["url"]))
    return items


def page_ld(p):
    url = SITE + p["url"]
    graph = [
        {
            "@type": "CollectionPage" if p["id"] == "technology" else "TechArticle",
            "@id": url,
            "url": url,
            ("name" if p["id"] == "technology" else "headline"): p["h1"],
            "description": p["meta"],
            "inLanguage": "en",
            "isPartOf": {"@id": f"{SITE}/#website"},
            "about": {"@id": f"{SITE}/#organization"},
            "publisher": {"@id": f"{SITE}/#organization"},
            "breadcrumb": {"@id": url + "#breadcrumb"},
            "datePublished": FIRST.get(p["id"], UPDATED),
            "dateModified": REVISED.get(p["id"], (UPDATED,))[0],
        },
        {
            "@type": "BreadcrumbList",
            "@id": url + "#breadcrumb",
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": n, "item": u}
                for i, (n, u) in enumerate(crumbs(p))
            ],
        },
    ]
    if p.get("byline") is False:  # no named author: the company is the author
        graph[0]["author"] = {"@id": f"{SITE}/#organization"}
    elif p["id"] != "technology":
        graph[0]["author"] = {"@type": "Person", "name": AUTHOR, "jobTitle": AUTHOR_ROLE,
                              "worksFor": {"@id": f"{SITE}/#organization"}}
    if p["id"] == "glossary":
        terms = []
        for b in p["blocks"]:
            if b["t"] == "table":
                for r in b["rows"][1:]:
                    name = re.sub(r"<[^>]+>", "", r[0]).strip()
                    term = {"@type": "DefinedTerm", "name": name,
                            "description": re.sub(r"<[^>]+>", "", r[1]).strip()}
                    if name.lower() == "gnss-denied":
                        term["alternateName"] = "GPS-denied"
                    terms.append(term)
        graph.append({"@type": "DefinedTermSet", "@id": url + "#terms", "name": p["h1"], "hasDefinedTerm": terms})
    return {"@context": "https://schema.org", "@graph": graph}


STYLE = """
  <style>
    .lib-hero{background:radial-gradient(900px 380px at 15% -10%,rgba(0,229,255,.14),transparent 70%),radial-gradient(700px 300px at 95% 0,rgba(255,85,17,.07),transparent 70%),#080C14;border-bottom:1px solid rgba(255,255,255,.08)}
    .lib-wrap{max-width:80rem;margin:0 auto;padding-left:1.5rem;padding-right:1.5rem}
    @media(min-width:640px){.lib-wrap{padding-left:2.5rem;padding-right:2.5rem}}
    .lib-crumb{font-family:"JetBrains Mono",monospace;font-size:12px;color:#8593A8;display:flex;flex-wrap:wrap;gap:6px;margin-bottom:22px}
    .lib-crumb a{color:#8593A8}.lib-crumb a:hover{color:#00E5FF}
    .lib-eb{font-family:"JetBrains Mono",monospace;font-size:11px;font-weight:600;color:#00E5FF;text-transform:uppercase;letter-spacing:.22em;margin-bottom:14px}
    .lib-hero h1{font-family:"Space Grotesk",sans-serif;font-size:clamp(30px,5vw,52px);line-height:1.08;font-weight:600;letter-spacing:-.02em;color:#fff;max-width:56rem;margin-bottom:18px}
    .lib-by{font-size:14px;color:#94A3B8}.lib-by b{color:#E2E8F0;font-weight:600}
    .lib-body{display:grid;grid-template-columns:minmax(0,1fr) 300px;gap:48px;padding-top:48px;padding-bottom:64px}
    @media(max-width:980px){.lib-body{grid-template-columns:minmax(0,1fr);gap:28px}}
    .lib-article{max-width:48rem;font-size:17px;line-height:1.7;color:#D7DEE8}
    .lib-article .lib-lead{font-size:20px;line-height:1.55;color:#fff;margin-bottom:30px}
    .lib-article h2{font-family:"Space Grotesk",sans-serif;font-size:clamp(22px,3vw,28px);line-height:1.2;color:#fff;margin:44px 0 14px;font-weight:600}
    .lib-article p{margin:0 0 18px}
    .lib-article strong{color:#fff;font-weight:600}
    .lib-article ul,.lib-article ol{margin:0 0 22px;padding-left:22px}
    .lib-article ul{list-style:disc}.lib-article ol{list-style:decimal}
    .lib-article li{margin:0 0 10px;padding-left:4px}
    .lib-article li::marker{color:#00E5FF}
    .lib-article li ul{margin:10px 0 0}
    .lib-link{color:#00E5FF;border-bottom:1px solid rgba(0,229,255,.35)}
    .lib-link:hover{color:#fff}
    .lib-table{margin:8px 0 26px;border:1px solid rgba(255,255,255,.09);border-radius:14px;background:linear-gradient(180deg,rgba(16,24,42,.72),rgba(8,12,22,.92));overflow-x:auto}
    .lib-table table{width:100%;border-collapse:collapse;font-size:15px;line-height:1.5}
    .lib-table th,.lib-table td{text-align:left;vertical-align:top;padding:12px 14px;border-bottom:1px solid rgba(255,255,255,.09)}
    .lib-table tbody tr:last-child th,.lib-table tbody tr:last-child td{border-bottom:0}
    .lib-table thead th{font-family:"JetBrains Mono",monospace;font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:.12em;color:#00E5FF;background:rgba(0,229,255,.05)}
    .lib-table tbody th{color:#fff;font-weight:500}
    .lib-spec tbody th{color:#94A3B8;width:38%;font-weight:400}
    .lib-fig{margin:8px 0 26px;padding:18px;border:1px solid rgba(255,255,255,.09);border-radius:14px;background:rgba(8,12,22,.9)}
    .lib-fig svg{display:block;width:100%;max-width:560px;height:auto;margin:0 auto}.lib-fig figcaption{margin-top:10px;font-size:14px;color:#94A3B8}
    .lib-side{display:flex;flex-direction:column;gap:18px}
    .lib-box{border:1px solid rgba(255,255,255,.09);border-radius:14px;padding:18px;background:linear-gradient(180deg,rgba(16,24,42,.6),rgba(8,12,22,.9))}
    .lib-box h2{margin:0 0 10px;font-family:"JetBrains Mono",monospace;font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:.16em;color:#94A3B8}
    .lib-box a{display:block;color:#E2E8F0;padding:7px 0;border-top:1px solid rgba(255,255,255,.09);font-size:15px}
    .lib-box a:first-of-type{border-top:0}.lib-box a:hover{color:#00E5FF}
    .lib-cta{border-top:1px solid rgba(255,255,255,.08);background:radial-gradient(600px 240px at 80% 0,rgba(0,229,255,.1),transparent 70%),#080C14;padding:44px 0}
    .lib-cta .lib-wrap{display:flex;flex-wrap:wrap;gap:18px;align-items:center;justify-content:space-between}
    .lib-cta h2{font-family:"Space Grotesk",sans-serif;font-size:clamp(22px,3vw,32px);line-height:1.15;font-weight:600;color:#fff;max-width:44rem}
    .lib-pill{display:inline-flex;align-items:center;gap:8px;background:#fff;color:#000;border-radius:9999px;padding:12px 22px;font-family:"JetBrains Mono",monospace;font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:.06em}
    .lib-pill:hover{background:#00E5FF}
  </style>
"""


def main():
    src = (ROOT / "index.html").read_text(encoding="utf-8")
    head_end = src.index("</head>")
    head, body = src[:head_end], src[head_end:]
    header = re.search(r"\n  <!-- =+\s*1\. NAVIGATION.*?</header>\n", body, re.S).group(0)
    body_open = body[: body.index(header)]
    footer = re.search(r"\n  <!-- =+\s*10\. STREAMLINED MINIMALIST FOOTER.*?</footer>\n", body, re.S).group(0)
    m = re.search(r"(\n  <!-- =+\s*JAVASCRIPT:.*?=+ -->\n  <script>)(.*?)(\n  </script>)", body, re.S)
    trailing = body[m.end():]

    chrome = header + footer
    chrome = chrome.replace('<a href="#" class=', '<a href="/" class=')
    chrome = re.sub(r'href="#([A-Za-z][\w-]*)"', r'href="/#\1"', chrome)
    chrome = re.sub(r'\b(src|poster)="(?![a-z]+:|/|#)([^"]+)"', r'\1="/\2"', chrome)
    header_out, footer_out = chrome[: len(chrome) - len(footer)], chrome[len(chrome) - len(footer):]
    ids = set(re.findall(r'\sid="([^"]+)"', chrome))

    chunks = []
    for label, code in sec.split_script(m.group(2)):
        need = next((el for key, el in sec.SCRIPT_NEEDS.items() if key in label), None)
        if need and need not in ids:
            continue
        chunks.append(code.strip("\n"))
    scripts = "\n  <script>\n" + "\n\n".join(chunks) + "\n  </script>"

    for p in PAGES:
        url = SITE + p["url"]
        ph = sec.build_head(head, p["url"].strip("/"), p["short"], p["title"], p["meta"])
        ld = json.dumps(page_ld(p), indent=2, ensure_ascii=False).replace("\n", "\n  ")
        ph = re.sub(r'  <script type="application/ld\+json">.*?</script>',
                    lambda _: '  <script type="application/ld+json">\n  ' + ld + "\n  </script>", ph, count=1, flags=re.S)
        assert f'<link rel="canonical" href="{url}" />' in ph, url
        ph = re.sub(r'\n  <!-- Three\.js[^\n]*-->\n  <script src="[^"]*three[^"]*"></script>\n', "\n", ph)
        ph += STYLE

        crumb_html = '<span aria-hidden="true">›</span>'.join(
            (f'<a href="{u}">{esc(n)}</a>' if i < len(crumbs(p)) - 1 else f'<span aria-current="page">{esc(n)}</span>')
            for i, (n, u) in enumerate(crumbs(p)))
        upd, upd_text = REVISED.get(p["id"], (UPDATED, UPDATED_TEXT))
        byline = (f'Updated <time datetime="{upd}">{upd_text}</time>' if p["id"] == "technology"
                  else f'Updated <time datetime="{upd}">{upd_text}</time>' if p.get("byline") is False
                  else f'By <b>{AUTHOR}, {AUTHOR_ROLE}</b> · Updated <time datetime="{upd}">{upd_text}</time>')
        nxt, rel = link_list(p.get("next")), link_list(p.get("related"))
        side = ""
        if nxt:
            side += f'<nav class="lib-box" aria-label="Next"><h2>Next</h2>{nxt}</nav>'
        if rel:
            side += f'<nav class="lib-box" aria-label="Related"><h2>Related</h2>{rel}</nav>'
        side += f'<nav class="lib-box" aria-label="Technology library"><h2>Technology library</h2>' + "".join(
            f'<a href="{BY_ID[h]["url"]}">{esc(BY_ID[h]["short"])}</a>' for h in ["technology"] + HUB_IDS + ["glossary"]) + "</nav>"
        cta = ""
        if p.get("cta"):
            cta = (f'\n  <section class="lib-cta"><div class="lib-wrap"><h2>{esc(p["cta"])}</h2>'
                   f'<a class="lib-pill" href="/contact/">Request access →</a></div></section>')
        main_html = f"""
  <!-- Spacer under the fixed header -->
  <div class="h-16 sm:h-20" aria-hidden="true"></div>
  <main>
  <section class="lib-hero"><div class="lib-wrap py-10">
    <nav class="lib-crumb" aria-label="Breadcrumb">{crumb_html}</nav>
    <div class="lib-eb">{esc(EYEBROW.get(hub_of(p), 'Technology library'))}</div>
    <h1>{esc(p['h1'])}</h1>
    <p class="lib-by">{byline}</p>
  </div></section>
  <div class="lib-wrap lib-body">
    <article class="lib-article">
      {''.join(block_html(b) for b in p['blocks'])}
    </article>
    <aside class="lib-side">{side}</aside>
  </div>{cta}
  </main>
"""
        doctype, rest = ph.split("\n", 1)
        out = (doctype + "\n<!-- Generated by tools/build_library_pages.py from tools/library_pages.json: edit that file, then rerun. -->\n"
               + rest + body_open + header_out + main_html + footer_out + scripts + trailing)
        dest = ROOT / p["url"].strip("/") / "index.html"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(out, encoding="utf-8")
        print(f"built {p['url']}  ({len(out):,} bytes)")


if __name__ == "__main__":
    main()
