#!/usr/bin/env python3
"""Tiny static blog builder: markdown -> fast, SEO-ready HTML in ./public"""
import json, re, shutil, html, datetime, pathlib
from urllib.parse import urlparse
from email.utils import format_datetime
import markdown

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / "public"
cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
BASE = cfg["site_url"].rstrip("/")
BP = urlparse(BASE).path.rstrip("/")  # sub-path if site lives in a folder
TODAY = datetime.date.today()
esc = html.escape


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def parse(path):
    raw = path.read_text(encoding="utf-8")
    meta, body = {}, raw
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", raw, re.S)
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip().lower()] = v.strip().strip('"').strip("'")
        body = m.group(2)
    return meta, body


def render_md(text):
    text = (text.replace("{{site_name}}", cfg["site_name"])
                .replace("{{email}}", cfg["email"])
                .replace("{{author}}", cfg["author"])
                .replace("{{url}}", BASE))
    return markdown.markdown(text, extensions=["extra", "sane_lists", "toc"])


def plain(text):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text)).strip()


# ---------- load content ----------
posts = []
for f in sorted((ROOT / "content/posts").glob("*.md")):
    meta, body = parse(f)
    if meta.get("draft", "false").lower() == "true":
        continue
    try:
        date = datetime.date.fromisoformat(meta.get("date", str(TODAY)))
    except ValueError:
        continue
    if date > TODAY:  # scheduled for the future
        continue
    slug = meta.get("slug") or slugify(f.stem)
    content = render_md(body)
    words = len(plain(content).split())
    posts.append(dict(
        title=meta.get("title", slug), date=date, slug=slug,
        desc=meta.get("description", plain(content)[:155]),
        cat=meta.get("category", "General"), html=content,
        mins=max(1, round(words / 200)), url=f"{BP}/{slug}/",
        abs=f"{BASE}/{slug}/"))
posts.sort(key=lambda p: p["date"], reverse=True)

pages = []
for f in sorted((ROOT / "content/pages").glob("*.md")):
    meta, body = parse(f)
    slug = f.stem
    pages.append(dict(title=meta.get("title", slug.title()), slug=slug,
                      desc=meta.get("description", ""), html=render_md(body)))

# ---------- layout ----------
NAV = [("Home", f"{BP}/"), ("Archive", f"{BP}/archive/"),
       ("About", f"{BP}/about/"), ("Contact", f"{BP}/contact/")]


def ads_head():
    if cfg.get("adsense_client"):
        return ('<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client='
                f'{esc(cfg["adsense_client"])}" crossorigin="anonymous"></script>')
    return ""


def newsletter_box():
    act = cfg.get("newsletter_action")
    if act:
        form = (f'<form action="{esc(act)}" method="post" target="_blank" class="nl">'
                '<input type="email" name="email" placeholder="you@example.com" required aria-label="Email address">'
                '<button type="submit">Subscribe</button></form>')
    else:
        form = (f'<p><a class="btn" href="mailto:{esc(cfg.get("newsletter_email") or cfg["email"])}?subject=Subscribe">'
                'Email me to subscribe</a></p>')
    return ('<section class="newsletter" id="newsletter"><h2>Get new guides in your inbox</h2>'
            '<p>One useful email when I publish something new. No spam, unsubscribe anytime.</p>'
            f'{form}</section>')


def layout(title, desc, body, path, og="website", ld="", noindex=False, full_title=False):
    t = title if full_title else f"{title} | {cfg['site_name']}"
    canon = f"{BASE}{path[len(BP):] if BP and path.startswith(BP) else path}"
    nav = "".join(f'<a href="{u}">{n}</a>' for n, u in NAV)
    robots = '<meta name="robots" content="noindex">' if noindex else ""
    tw = f'<meta name="twitter:site" content="@{esc(cfg["twitter"])}">' if cfg.get("twitter") else ""
    return f"""<!doctype html>
<html lang="{esc(cfg['language'])}"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(t)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(canon)}">{robots}
<meta property="og:type" content="{og}"><meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{esc(canon)}">
<meta property="og:site_name" content="{esc(cfg['site_name'])}"><meta name="twitter:card" content="summary">{tw}
<meta name="theme-color" content="#0f766e">
<link rel="alternate" type="application/rss+xml" title="{esc(cfg['site_name'])}" href="{BP}/rss.xml">
<link rel="stylesheet" href="{BP}/style.css">
{ld}
{ads_head()}
</head><body>
<header class="top"><div class="wrap bar">
<a class="logo" href="{BP}/">{esc(cfg['site_name'])}</a><nav>{nav}</nav></div></header>
<main class="wrap">{body}</main>
<footer><div class="wrap">
{newsletter_box()}
<p class="links"><a href="{BP}/privacy-policy/">Privacy Policy</a> · <a href="{BP}/terms/">Terms</a> ·
<a href="{BP}/disclaimer/">Disclaimer</a> · <a href="{BP}/rss.xml">RSS</a></p>
<p>&copy; {TODAY.year} {esc(cfg['site_name'])}. All rights reserved.</p></div></footer>
</body></html>"""


def write(rel, content):
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")


def card(p):
    return (f'<article class="card"><div class="meta"><a href="{BP}/category/{slugify(p["cat"])}/">{esc(p["cat"])}</a> · '
            f'{p["date"].strftime("%d %b %Y")} · {p["mins"]} min read</div>'
            f'<h2><a href="{p["url"]}">{esc(p["title"])}</a></h2><p>{esc(p["desc"])}</p></article>')


# ---------- build ----------
if OUT.exists():
    shutil.rmtree(OUT)
OUT.mkdir()
if (ROOT / "static").exists():
    shutil.copytree(ROOT / "static", OUT, dirs_exist_ok=True)

# home
n = int(cfg.get("posts_on_home", 12))
home_ld = ('<script type="application/ld+json">' + json.dumps({
    "@context": "https://schema.org", "@type": "WebSite", "name": cfg["site_name"], "url": BASE + "/"}) + "</script>")
body = (f'<section class="hero"><h1>{esc(cfg["site_name"])}</h1><p>{esc(cfg["tagline"])}</p></section>'
        + "".join(card(p) for p in posts[:n])
        + (f'<p><a class="btn" href="{BP}/archive/">See all articles</a></p>' if len(posts) > n else ""))
write("index.html", layout(cfg["site_name"] + " - " + cfg["tagline"], cfg["tagline"], body, f"{BP}/",
                           ld=home_ld, full_title=True))

# archive
write("archive/index.html", layout("All articles", f"Every article on {cfg['site_name']}",
      "<h1>All articles</h1>" + "".join(f'<p class="row"><span>{p["date"].isoformat()}</span> '
      f'<a href="{p["url"]}">{esc(p["title"])}</a></p>' for p in posts), f"{BP}/archive/"))

# categories
cats = {}
for p in posts:
    cats.setdefault(p["cat"], []).append(p)
for c, ps in cats.items():
    write(f"category/{slugify(c)}/index.html", layout(f"{c} articles", f"Latest {c} guides from {cfg['site_name']}",
          f"<h1>{esc(c)}</h1>" + "".join(card(p) for p in ps), f"{BP}/category/{slugify(c)}/"))

# posts
for p in posts:
    related = [q for q in cats[p["cat"]] if q["slug"] != p["slug"]][:3]
    rel_html = ("<section class='related'><h2>Related articles</h2><ul>" + "".join(
        f'<li><a href="{q["url"]}">{esc(q["title"])}</a></li>' for q in related) + "</ul></section>") if related else ""
    ld = '<script type="application/ld+json">' + json.dumps([
        {"@context": "https://schema.org", "@type": "Article", "headline": p["title"],
         "description": p["desc"], "datePublished": p["date"].isoformat(),
         "dateModified": p["date"].isoformat(), "mainEntityOfPage": p["abs"],
         "author": {"@type": "Person", "name": cfg["author"]},
         "publisher": {"@type": "Organization", "name": cfg["site_name"]}},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
            {"@type": "ListItem", "position": 2, "name": p["cat"], "item": f"{BASE}/category/{slugify(p['cat'])}/"},
            {"@type": "ListItem", "position": 3, "name": p["title"], "item": p["abs"]}]}]) + "</script>"
    body = (f'<article class="post"><div class="meta"><a href="{BP}/category/{slugify(p["cat"])}/">{esc(p["cat"])}</a> · '
            f'{p["date"].strftime("%d %b %Y")} · {p["mins"]} min read · By {esc(cfg["author"])}</div>'
            f'<h1>{esc(p["title"])}</h1>{p["html"]}</article>{rel_html}')
    write(f"{p['slug']}/index.html", layout(p["title"], p["desc"], body, p["url"], og="article", ld=ld))

# pages
for pg in pages:
    write(f"{pg['slug']}/index.html", layout(pg["title"], pg["desc"] or pg["title"],
          f'<article class="post"><h1>{esc(pg["title"])}</h1>{pg["html"]}</article>', f"{BP}/{pg['slug']}/"))
# friendly alias
if any(pg["slug"] == "privacy-policy" for pg in pages):
    pass

# 404
write("404.html", layout("Page not found", "Page not found",
      f'<h1>Page not found</h1><p>Try the <a href="{BP}/">home page</a> or the <a href="{BP}/archive/">archive</a>.</p>',
      f"{BP}/404.html", noindex=True))

# sitemap, robots, rss, ads.txt
urls = [(f"{BASE}/", TODAY)] + [(f"{BASE}/archive/", TODAY)]
urls += [(p["abs"], p["date"]) for p in posts]
urls += [(f"{BASE}/{pg['slug']}/", TODAY) for pg in pages]
urls += [(f"{BASE}/category/{slugify(c)}/", TODAY) for c in cats]
write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
      + "".join(f"<url><loc>{esc(u)}</loc><lastmod>{d.isoformat()}</lastmod></url>" for u, d in urls) + "</urlset>")
write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n")
items = "".join(
    f"<item><title>{esc(p['title'])}</title><link>{esc(p['abs'])}</link><guid>{esc(p['abs'])}</guid>"
    f"<pubDate>{format_datetime(datetime.datetime.combine(p['date'], datetime.time(6, 0), datetime.timezone.utc))}</pubDate>"
    f"<description>{esc(p['desc'])}</description></item>" for p in posts[:30])
write("rss.xml", f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{esc(cfg["site_name"])}</title>'
      f"<link>{BASE}/</link><description>{esc(cfg['tagline'])}</description>{items}</channel></rss>")
pub = cfg.get("adsense_client", "").replace("ca-pub-", "pub-")
if pub:
    write("ads.txt", f"google.com, {pub}, DIRECT, f08c47fec0942fa0\n")
if cfg.get("custom_domain"):
    write("CNAME", cfg["custom_domain"] + "\n")
write(".nojekyll", "")
print(f"Built {len(posts)} posts, {len(pages)} pages -> {OUT}")
