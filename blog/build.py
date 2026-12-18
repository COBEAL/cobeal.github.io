#!/usr/bin/env python3
"""Rebuild the Cobeal blog. Posts are Markdown files in blog/posts/.

Usage, from the repository root:  pip install markdown && python3 blog/build.py

Writes blog/<slug>.html for each post, blog/index.html, and the blog entries in
sitemap.xml and llms.txt. Styles, menu and footer are copied from
capabilities/circular-economy.html, so the blog always matches the site.
"""
import datetime, html, json, pathlib, re
import markdown

ROOT = pathlib.Path(__file__).resolve().parent.parent
BLOG = ROOT / "blog"
SITE = "https://cobeal.github.io"
tpl = (ROOT / "capabilities/circular-economy.html").read_text("utf-8")
STYLE = re.search(r"<style>(.*?)</style>", tpl, re.S).group(1)
HEADER = re.search(r"<header>.*?</header>", tpl, re.S).group(0)
FOOTER = re.search(r"<footer>.*?</footer>", tpl, re.S).group(0)
EXTRA = """
.post{max-width:760px;margin:0 auto;padding:32px 0}
.post h2{font-size:27px;margin:1.6em 0 .5em}
.post li{margin:.45em 0}
.post a{overflow-wrap:anywhere}
.post .lead{background:var(--panel);border-radius:14px;padding:18px 22px}
.post .lead p{margin:0}
.hero.blog .w{display:block}
.hero.blog h1{max-width:22ch;font-size:clamp(30px,4.6vw,46px)}
.hero.blog p.meta{font-size:15px;margin:0}
a.card{text-decoration:none;display:block}
.card time{font-size:14px;color:var(--soft)}
.card h2{font-size:21px;margin:.3em 0 .5em;line-height:1.2}
"""
e = lambda s: html.escape(s, quote=True)


def load(path):
    m = re.match(r"---\n(.*?)\n---\n(.*)", path.read_text("utf-8"), re.S)
    if not m:
        raise SystemExit(f"{path.name}: missing front matter")
    meta = {}
    for line in m.group(1).splitlines():
        k, _, v = line.partition(":")
        meta[k.strip()] = v.strip().strip('"')
    for k in ("title", "description", "date", "author", "tags"):
        if not meta.get(k):
            raise SystemExit(f"{path.name}: missing {k}")
    if len(meta["description"]) > 160:
        raise SystemExit(f"{path.name}: description is over 160 characters")
    meta["tags"] = [t.strip() for t in meta["tags"].strip("[]").split(",")]
    meta["day"] = datetime.date.fromisoformat(meta["date"])
    meta["slug"] = re.sub(r"^\d{4}-\d\d-\d\d-", "", path.stem)
    meta["url"] = f"{SITE}/blog/{meta['slug']}.html"
    meta["body"] = markdown.markdown(m.group(2), extensions=["extra"])
    return meta


def human(d):
    return f"{d:%B} {d.day}, {d.year}"


def page(title, desc, url, kind, ld, hero, main):
    ld = json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} | Cobeal</title>
<meta name="description" content="{e(desc)}"><link rel="canonical" href="{url}">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:type" content="{kind}"><meta property="og:url" content="{url}">
<script type="application/ld+json">{ld}</script>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wght@600;700&family=Inter:wght@400;600&display=swap">
<style>{STYLE}{EXTRA}</style></head><body>{HEADER}
<div class="hero blog"><div class="w">{hero}</div></div>
<main class="w">{main}</main>
{FOOTER}</body></html>
"""


ORG = {"@type": "Organization", "name": "Cobeal", "url": "https://cobeal.com",
       "logo": f"{SITE}/assets/cobeal-mark.png"}
posts = sorted((load(p) for p in (BLOG / "posts").glob("*.md")),
               key=lambda p: (p["day"], p["slug"]), reverse=True)

for p in posts:
    ld = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": p["title"],
          "description": p["description"], "datePublished": p["date"], "inLanguage": "en",
          "author": {"@type": "Person", "name": p["author"]}, "publisher": ORG,
          "keywords": p["tags"], "mainEntityOfPage": p["url"]}
    hero = (f'<div class="crumb"><a href="../index.html">Cobeal</a> · <a href="index.html">Blog</a></div>'
            f'<h1>{e(p["title"])}</h1><p class="meta">{e(p["author"])} · '
            f'<time datetime="{p["date"]}">{human(p["day"])}</time></p>')
    (BLOG / f'{p["slug"]}.html').write_text(page(
        p["title"], p["description"], p["url"], "article", ld, hero,
        f'<article class="post">{p["body"]}</article>'), "utf-8")

desc = "Articles from Cobeal on the circular economy in Mexico, tire retreading and tire recycling."
cards = "".join(
    f'<a class="card" href="{p["slug"]}.html"><time datetime="{p["date"]}">{human(p["day"])}</time>'
    f'<h2>{e(p["title"])}</h2><p>{e(p["description"])}</p></a>' for p in posts)
(BLOG / "index.html").write_text(page(
    "Blog", desc, f"{SITE}/blog/", "website",
    {"@context": "https://schema.org", "@type": "Blog", "name": "Cobeal Blog",
     "description": desc, "url": f"{SITE}/blog/", "publisher": ORG},
    f'<div class="crumb"><a href="../index.html">Cobeal</a></div><h1>Blog</h1><p>{desc}</p>',
    f'<div class="grid">{cards}</div>'), "utf-8")

sm = ROOT / "sitemap.xml"
x = re.sub(rf"<url><loc>{re.escape(SITE)}/blog/.*?</url>", "", sm.read_text("utf-8"))
new = f"<url><loc>{SITE}/blog/</loc></url>" + "".join(
    f'<url><loc>{p["url"]}</loc><lastmod>{p["date"]}</lastmod></url>' for p in posts)
sm.write_text(x.replace("</urlset>", new + "</urlset>"), "utf-8")

lt = ROOT / "llms.txt"
x = re.sub(r"## Blog\n.*?(?=## |\Z)", "", lt.read_text("utf-8"), flags=re.S)
block = f"## Blog\n\n- [All articles]({SITE}/blog/)\n" + "".join(
    f'- [{p["title"]}]({p["url"]}): {p["description"]}\n' for p in posts) + "\n"
lt.write_text(x.replace("## Company", block + "## Company"), "utf-8")
print(f"Built {len(posts)} post(s)")
