#!/usr/bin/env python3
"""Tiny static blog builder: markdown -> fast, SEO-ready HTML in ./public"""
import json, re, shutil, html, datetime, pathlib
from urllib.parse import urlparse, quote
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
    slug = meta.get("slug") or re.sub(r"^\d{4}-\d{2}-\d{2}-", "", slugify(f.stem))  # drop date prefix from file name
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

cats = {}
for p in posts:
    cats.setdefault(p["cat"], []).append(p)

HAS_AVATAR = (ROOT / "static" / "author.jpg").exists()

# ---------- layout ----------
NAV = [("Home", f"{BP}/"), ("Archive", f"{BP}/archive/"),
       ("About", f"{BP}/about/"), ("Contact", f"{BP}/contact/")]

LOGO = ('<svg viewBox="0 0 28 28" aria-hidden="true"><rect x="2" y="3" width="18" height="6" rx="3" fill="#4338ca"/>'
        '<rect x="6" y="11" width="18" height="6" rx="3" fill="#f5a524"/>'
        '<rect x="10" y="19" width="16" height="6" rx="3" fill="#0d8a78"/></svg>')

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700;12..96,800'
         '&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,600;1,6..72,400&display=swap" rel="stylesheet">')


def analytics_head():
    gid = cfg.get("ga_measurement_id", "").strip()
    if not gid:
        return ""
    return (f'<script async src="https://www.googletagmanager.com/gtag/js?id={esc(gid)}"></script>'
            f'<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}'
            f'gtag("js",new Date());gtag("config","{esc(gid)}");</script>')


def ads_head():
    if cfg.get("adsense_client"):
        return ('<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client='
                f'{esc(cfg["adsense_client"])}" crossorigin="anonymous"></script>')
    return ""


def catclass(c):
    return f"cat-{slugify(c)}"


def avatar(big=False):
    cls = "avatar big" if big else "avatar"
    if HAS_AVATAR:
        return f'<img class="{cls}" src="{BP}/author.jpg" alt="{esc(cfg["author"])}" width="112" height="112">'
    return f'<span class="{cls}" aria-hidden="true">{esc(cfg["author"][:1].upper())}</span>'


def newsletter_box():
    act = cfg.get("newsletter_action")
    if act:
        form = (f'<form action="{esc(act)}" method="post" target="_blank" class="nl">'
                '<input type="email" name="email" placeholder="you@example.com" required aria-label="Email address">'
                '<button type="submit">Subscribe</button></form>')
    else:
        form = (f'<a class="btn" href="mailto:{esc(cfg.get("newsletter_email") or cfg["email"])}?subject=Subscribe">'
                'Subscribe by email</a>')
    return ('<section class="newsletter" id="newsletter"><h2>Get new guides by email</h2>'
            '<p>One useful email when a new guide goes live. No spam, and you can unsubscribe anytime.</p>'
            f'{form}</section>')


def layout(title, desc, body, path, og="website", ld="", noindex=False, full_title=False, narrow=False):
    t = title if (full_title or len(title) > 48) else f"{title} | {cfg['site_name']}"
    canon = f"{BASE}{path[len(BP):] if BP and path.startswith(BP) else path}"
    nav = "".join(f'<a href="{u}">{n}</a>' for n, u in NAV)
    robots = '<meta name="robots" content="noindex">' if noindex else '<meta name="robots" content="index,follow,max-image-preview:large,max-snippet:-1">'
    tw = f'<meta name="twitter:site" content="@{esc(cfg["twitter"])}">' if cfg.get("twitter") else ""
    wrap = "wrap narrow" if narrow else "wrap"
    return f"""<!doctype html>
<html lang="{esc(cfg['language'])}"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(t)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(canon)}">{robots}
<meta property="og:type" content="{og}"><meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{esc(canon)}">
<meta property="og:site_name" content="{esc(cfg['site_name'])}"><meta property="og:image" content="{BASE}/og.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{BASE}/og.png">{tw}
<meta name="theme-color" content="#4338ca">
<link rel="alternate" type="application/rss+xml" title="{esc(cfg['site_name'])}" href="{BP}/rss.xml">
{FONTS}
<link rel="stylesheet" href="{BP}/style.css">
{ld}
{analytics_head()}
{ads_head()}
</head><body>
<header class="top"><div class="wrap bar">
<a class="logo" href="{BP}/">{LOGO}{esc(cfg['site_name'])}</a><nav aria-label="Main">{nav}</nav></div></header>
<main class="{wrap}">{body}</main>
<footer><div class="wrap">
{newsletter_box()}
<p class="links"><a href="{BP}/about/">About</a><a href="{BP}/contact/">Contact</a><a href="{BP}/privacy-policy/">Privacy Policy</a>
<a href="{BP}/terms/">Terms</a><a href="{BP}/disclaimer/">Disclaimer</a><a href="{BP}/rss.xml">RSS</a></p>
<p>&copy; {TODAY.year} {esc(cfg['site_name'])}. All rights reserved.</p></div></footer>
</body></html>"""


def write(rel, content):
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")


def meta_line(p):
    return (f'<div class="meta"><a class="chip" href="{BP}/category/{slugify(p["cat"])}/">{esc(p["cat"])}</a>'
            f'<span>{p["date"].strftime("%d %b %Y")}</span><span>{p["mins"]} min read</span></div>')


def cover(p, big=False):
    return (f'<a class="cover {catclass(p["cat"])}" href="{p["url"]}" tabindex="-1" aria-hidden="true">'
            f'<i class="s1"></i><i class="s2"></i><i class="s3"></i><span>{esc(p["cat"])}</span></a>')


def featured(p):
    return (f'<article class="featured {catclass(p["cat"])}">{cover(p, True)}<div class="fbody">{meta_line(p)}'
            f'<h2><a href="{p["url"]}">{esc(p["title"])}</a></h2><p>{esc(p["desc"])}</p>'
            f'<a class="btn" href="{p["url"]}">Read the guide</a></div></article>')


def entry(p):
    return (f'<article class="card {catclass(p["cat"])}">{cover(p)}<div class="cbody">{meta_line(p)}'
            f'<h3><a href="{p["url"]}">{esc(p["title"])}</a></h3><p>{esc(p["desc"])}</p></div></article>')


def grid(ps):
    return '<div class="grid">' + "".join(entry(p) for p in ps) + '</div>'


def share_links(p):
    u, t = quote(p["abs"], safe=""), quote(p["title"], safe="")
    wa = quote(f'{p["title"]} {p["abs"]}', safe="")
    return ('<div class="share"><span>Share this guide</span>'
            f'<a href="https://wa.me/?text={wa}" target="_blank" rel="noopener">WhatsApp</a>'
            f'<a href="https://twitter.com/intent/tweet?text={t}&amp;url={u}" target="_blank" rel="noopener">X</a>'
            f'<a href="https://www.linkedin.com/sharing/share-offsite/?url={u}" target="_blank" rel="noopener">LinkedIn</a></div>')


def author_box():
    return (f'<aside class="authorbox">{avatar()}<div><b>{esc(cfg["author"])}</b>'
            f'<p>{esc(cfg["author_bio"])} <a href="{BP}/about/">More about me</a></p></div></aside>')


CONTACT_JS = """<script>
(function(){
  var f=document.getElementById('cf');
  if(!f||f.dataset.mode!=='mailto')return;
  f.addEventListener('submit',function(e){
    e.preventDefault();
    var n=f.elements.name.value.trim(),m=f.elements.email.value.trim(),b=f.elements.message.value.trim();
    var body=b+'\\n\\nFrom: '+n+' ('+m+')';
    location.href='mailto:'+f.dataset.to+'?subject='+encodeURIComponent('Message from '+n+' via '+f.dataset.site)+'&body='+encodeURIComponent(body);
  });
})();
</script>"""


def contact_extra():
    act = cfg.get("contact_form_action")
    attrs = (f'action="{esc(act)}" method="post"' if act
             else f'data-mode="mailto" data-to="{esc(cfg["email"])}" data-site="{esc(cfg["site_name"])}"')
    note = ("" if act else '<p class="note">Pressing send opens your email app with this message ready to go.</p>')
    return (f'<div class="contact-grid"><div class="contact-card"><b>Email</b><p><a href="mailto:{esc(cfg["email"])}">'
            f'{esc(cfg["email"])}</a></p></div>'
            '<div class="contact-card"><b>Reply time</b><p>I read every message and usually reply within a few days.</p></div></div>'
            f'<form id="cf" class="cf" {attrs}>'
            '<label for="cf-name">Your name</label><input id="cf-name" name="name" required autocomplete="name">'
            '<label for="cf-email">Your email</label><input id="cf-email" name="email" type="email" required autocomplete="email">'
            '<label for="cf-msg">Message</label><textarea id="cf-msg" name="message" required></textarea>'
            f'<button type="submit">Send message</button>{note}</form>{CONTACT_JS}')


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
PATHS = [
    ("AI Tools", "Free AI tools that save you time, with honest limits.", "Start with AI tools"),
    ("Side Hustles", "Practical ways to earn on the side from India.", "Explore side hustles"),
    ("Productivity", "Simple systems for study and work.", "Get more done"),
]
def path_card(name, blurb, cta):
    n = len(cats.get(name, []))
    return (f'<a class="path {catclass(name)}" href="{BP}/category/{slugify(name)}/"><b>{esc(name)}</b>'
            f'<span>{esc(blurb)}</span><em>{n} {"guide" if n == 1 else "guides"}</em></a>')
paths = "".join(path_card(*x) for x in PATHS if x[0] in cats)
hero = ('<section class="hero"><span class="sticker">New guide<br>every day!</span><p class="hi">Hi, I am Pratul. Welcome!</p>'
        '<h1>Learn AI. Make money. Start today.</h1>'
        '<p class="lead">Easy, honest guides to AI tools and side hustles for students and freelancers in India. Pick a topic and go.</p>'
        f'<div class="cta"><a class="btn" href="#latest">Read the latest guide</a> '
        f'<a class="btn ghost" href="#newsletter">Get new guides by email</a></div></section>'
        f'<section class="paths" aria-label="Start here"><h2 class="section-title">Where would you like to start?</h2>'
        f'<div class="pathrow">{paths}</div></section>')
feed = ""
if posts:
    feed = ('<h2 class="section-title" id="latest">Fresh from the blog</h2>' + featured(posts[0])
            + grid(posts[1:n])
            + (f'<p class="more"><a class="btn ghost" href="{BP}/archive/">See all guides</a></p>' if len(posts) > n else ""))
write("index.html", layout(cfg["site_name"] + " - " + cfg["tagline"], cfg["tagline"], hero + feed, f"{BP}/",
                           ld=home_ld, full_title=True))

# archive
write("archive/index.html", layout("All guides", f"Every guide on {cfg['site_name']}",
      '<div class="prose"><h1>All guides</h1>' + "".join(f'<p class="row"><span>{p["date"].isoformat()}</span> '
      f'<a href="{p["url"]}">{esc(p["title"])}</a></p>' for p in posts) + "</div>", f"{BP}/archive/"))

# categories
for c, ps in cats.items():
    CAT_INTRO = {
    "AI Tools": "Free and low-cost AI tools for Indian students, freelancers and professionals. Each guide covers what the tool does, its limits and how to start.",
    "Side Hustles": "Practical, honest ways to earn on the side from India, from freelancing to tutoring, plus how to avoid online job scams.",
    "Productivity": "Simple routines, apps and AI tricks to plan your week, stop procrastinating and get more done.",
}
for c, ps in cats.items():
    intro = CAT_INTRO.get(c, f"Latest {c} guides from {cfg['site_name']}.")
    write(f"category/{slugify(c)}/index.html", layout(f"{c} Guides for India", intro,
          f'<h1 class="section-title" style="font-size:2.4rem;margin-top:44px">{esc(c)}</h1><p class="lead">{esc(intro)}</p>' + grid(ps),
          f"{BP}/category/{slugify(c)}/"))

# posts
for p in posts:
    related = [q for q in cats[p["cat"]] if q["slug"] != p["slug"]][:2] + [q for q in posts if q["cat"] != p["cat"]][:2]
    rel_html = ("<section class='related'><h2>Keep reading</h2>" + grid(related) + "</section>") if related else ""
    ld = '<script type="application/ld+json">' + json.dumps([
        {"@context": "https://schema.org", "@type": "Article", "headline": p["title"],
         "description": p["desc"], "datePublished": p["date"].isoformat(),
         "dateModified": p["date"].isoformat(), "mainEntityOfPage": p["abs"],
         "image": BASE + "/og.png", "wordCount": len(plain(p["html"]).split()), "inLanguage": "en-IN",
         "author": {"@type": "Person", "name": cfg["author"], "url": BASE + "/about/"},
         "publisher": {"@type": "Organization", "name": cfg["site_name"]}},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"},
            {"@type": "ListItem", "position": 2, "name": p["cat"], "item": f"{BASE}/category/{slugify(p['cat'])}/"},
            {"@type": "ListItem", "position": 3, "name": p["title"], "item": p["abs"]}]}]) + "</script>"
    faq = re.findall(r'<h3[^>]*>([^<]+\?)</h3>\s*<p>(.*?)</p>', p["html"], flags=re.S)
    if len(faq) >= 2:
        ld += ('<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@type": "FAQPage",
               "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": plain(a)}}
                              for q, a in faq]}) + "</script>")
    body = (f'<article class="prose {catclass(p["cat"])}">'
            f'<a class="chip" href="{BP}/category/{slugify(p["cat"])}/">{esc(p["cat"])}</a>'
            f'<h1>{esc(p["title"])}</h1>'
            f'<div class="byline">{avatar()}<div class="meta"><span>By {esc(cfg["author"])}</span>'
            f'<span>{p["date"].strftime("%d %b %Y")}</span><span>{p["mins"]} min read</span></div></div>'
            f'{p["html"]}{share_links(p)}</article>{author_box()}{rel_html}'
            '<div class="progress" id="pg"></div>'
            '<script>(function(){var b=document.getElementById("pg");function f(){var h=document.documentElement;'
            'var s=h.scrollTop/(h.scrollHeight-h.clientHeight||1);b.style.transform="scaleX("+Math.min(1,s)+")"}'
            'addEventListener("scroll",f,{passive:true});f()})();</script>')
    write(f"{p['slug']}/index.html", layout(p["title"], p["desc"], body, p["url"], og="article", ld=ld, narrow=True))

# pages
for pg in pages:
    if pg["slug"] == "about":
        head = (f'<div class="about-head">{avatar(True)}<div><h1>{esc(pg["title"])}</h1>'
                f'<p>{esc(cfg["author"])}, writer of {esc(cfg["site_name"])}</p></div></div>')
        inner = head + pg["html"]
    elif pg["slug"] == "contact":
        inner = f'<h1>{esc(pg["title"])}</h1>{pg["html"]}{contact_extra()}'
    else:
        inner = f'<h1>{esc(pg["title"])}</h1>{pg["html"]}'
    write(f"{pg['slug']}/index.html", layout(pg["title"], pg["desc"] or pg["title"],
          f'<article class="prose">{inner}</article>', f"{BP}/{pg['slug']}/", narrow=True))

# 404
write("404.html", layout("Page not found", "Page not found",
      f'<div class="prose"><h1>Page not found</h1><p>That page does not exist. Go to the <a href="{BP}/">home page</a> '
      f'or browse the <a href="{BP}/archive/">archive</a>.</p></div>', f"{BP}/404.html", noindex=True, narrow=True))

# sitemap, robots, rss, ads.txt
urls = [(f"{BASE}/", TODAY)] + [(f"{BASE}/archive/", TODAY)]
urls += [(p["abs"], p["date"]) for p in posts]
urls += [(f"{BASE}/{pg['slug']}/", TODAY) for pg in pages]
urls += [(f"{BASE}/category/{slugify(c)}/", TODAY) for c in cats]
_sm = ('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
       + "".join(f"<url><loc>{esc(u)}</loc><lastmod>{d.isoformat()}</lastmod></url>" for u, d in urls) + "</urlset>")
write("sitemap.xml", _sm)
write("sitemap-pages.xml", _sm)  # second name, for re-submitting in Search Console if the first is stuck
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
