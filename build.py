#!/usr/bin/env python3
"""Build the Mandy's House Ideas microsite.

Pure standard-library Python. Edit data/categories.json and data/media.json,
drop new files in src/media/, then run:

    python3 build.py

Output goes to _site/ and is deployed to GitHub Pages by Actions.
"""
from __future__ import annotations

import html
import json
import re
import shutil
from pathlib import Path

BASE = Path(__file__).resolve().parent
SITE = BASE / "_site"
DATA = BASE / "data"
SRC = BASE / "src"

site_cfg = json.loads((DATA / "categories.json").read_text(encoding="utf-8"))
MEDIA = json.loads((DATA / "media.json").read_text(encoding="utf-8"))
MEDIA.sort(key=lambda m: (m.get("date", ""), m.get("title", "")), reverse=True)

# ── Category tree ──────────────────────────────────────────────────────────
def make_node(raw, parent=None, nodes=None):
    path = f"{parent['path']}/{raw['slug']}" if parent else raw["slug"]
    node = {
        "slug": raw["slug"],
        "name": raw["name"],
        "description": raw.get("description", ""),
        "path": path,
        "parent": parent["path"] if parent else None,
        "ancestors": (parent["ancestors"] + [parent]) if parent else [],
        "children": [],
    }
    if nodes is not None:
        nodes.append(node)
    node["children"] = [make_node(ch, node, nodes) for ch in raw.get("children", [])]
    return node

ROOTS = []
NODES = []
for raw in site_cfg["tree"]:
    ROOTS.append(make_node(raw, None, NODES))
NODE_BY_PATH = {n["path"]: n for n in NODES}


def descendants(node):
    out = [node["path"]]
    for ch in node["children"]:
        out.extend(descendants(ch))
    return out


def node_media(node):
    paths = set(descendants(node))
    return [m for m in MEDIA if m.get("category") in paths]


def cat_url(node):
    return f"categories/{node['path']}/"


def item_url(m):
    return f"item/{m['slug']}/"


def root_for(depth):
    return "../" * depth


def esc(value):
    return html.escape(str(value), quote=True)


def label_for_media(m):
    node = NODE_BY_PATH.get(m.get("category", ""))
    return node["name"] if node else "Library"


def plural(n):
    return f"{n} item" if n == 1 else f"{n} items"


# ── Shared fragments ───────────────────────────────────────────────────────
def age_gate(root):
    return f"""  <div class="age-gate" id="age-gate" role="dialog" aria-modal="true" aria-labelledby="age-gate-title" aria-describedby="age-gate-desc">
    <div class="age-gate__panel">
      <p class="eyebrow">18+ only · Adult material</p>
      <h2 id="age-gate-title">Before you come in.</h2>
      <p id="age-gate-desc">This is an adult media library. It contains photos and videos of adults, including nudity and sexual themes. You must be 18 or older — or the age of majority where you live — to enter.</p>
      <ul class="age-gate__list">
        <li>I am 18 or older.</li>
        <li>Viewing adult material is legal where I am.</li>
        <li>I am choosing to see this material and I can leave at any time.</li>
      </ul>
      <div class="age-gate__actions">
        <button class="btn btn--lime" type="button" data-age-approve>I&rsquo;m 18 or older — enter</button>
        <a class="btn btn--ghost" href="{root}declined/">Take me out</a>
      </div>
      <p class="small">Read the <a href="{root}disclaimer/">full disclaimer</a>. No ads, no cookies, no tracking. We only remember your choice in this browser using local storage.</p>
      <noscript><p class="age-gate__noscript">This 18+ warning needs JavaScript to unlock the library. You can still read the <a href="{root}disclaimer/">disclaimer</a>.</p></noscript>
    </div>
  </div>
"""


def tree_nav(root, active=""):
    def items(nodes):
        out = ['<ul class="tree-list">']
        for n in nodes:
            current = ' aria-current="page"' if n["path"] == active else ""
            out.append(
                f'<li><a href="{root}{cat_url(n)}"{current}>'
                f'<span>{esc(n["name"])}</span>'
                f'<span class="tree-count">{len(node_media(n))}</span></a>'
            )
            if n["children"]:
                out.append(items(n["children"]))
            out.append("</li>")
        out.append("</ul>")
        return "".join(out)

    return f"""    <nav class="tree" aria-label="Category tree">
      <p class="tree__head">Categories</p>
      {items(ROOTS)}
      <p class="tree__note"><a href="{root}categories/">Open the full tree</a></p>
    </nav>
"""


def media_card(m, root):
    thumb = root + (m.get("poster") or m["src"])
    kind = "Video" if m["type"] == "video" else "Photo"
    extra = f" · {esc(m['duration'])}" if m.get("duration") else ""
    tags = "".join(f'<span class="tag">{esc(t)}</span>' for t in m.get("tags", [])[:3])
    return f"""<article class="card">
  <a class="card__media" href="{root}{item_url(m)}" aria-label="Open {esc(m['title'])}">
    <img src="{thumb}" width="{m['width']}" height="{m['height']}" loading="lazy" alt="{esc(m['alt'])}">
    <span class="badge">{kind}{extra}</span>
  </a>
  <div class="card__body">
    <p class="eyebrow">{kind} · {esc(label_for_media(m))}</p>
    <h3 class="card__title"><a href="{root}{item_url(m)}">{esc(m['title'])}</a></h3>
    <p class="card__caption">{esc(m.get('caption', ''))}</p>
    <p class="card__tags">{tags}</p>
  </div>
</article>"""


def media_grid(items, root, class_name="media-grid"):
    if not items:
        return ""
    return f'<div class="{class_name}">' + "\n".join(media_card(m, root) for m in items) + "</div>"


def crumbs(trail, root):
    parts = []
    for i, (label, href) in enumerate(trail):
        if href is None:
            parts.append(f'<li aria-current="page">{esc(label)}</li>')
        else:
            parts.append(f'<li><a href="{root}{href}">{esc(label)}</a></li>')
    return '<nav class="crumbs" aria-label="Breadcrumb"><ol>' + "".join(parts) + "</ol></nav>"


def header(root, active=""):
    def link(key, href, label):
        cur = ' aria-current="page"' if key == active else ""
        return f'<li><a href="{root}{href}"{cur}>{label}</a></li>'

    return f"""  <header class="site-header">
    <div class="header__inner">
      <a class="brand" href="{root}" aria-label="Mandy&rsquo;s House Ideas home">MANDY&rsquo;S HOUSE <span>/</span> IDEAS</a>
      <nav class="site-nav" aria-label="Primary">
        <ul>
          {link('home', '', 'Home')}
          {link('categories', 'categories/', 'Categories')}
          {link('random', 'random/', 'Random')}
          {link('search', 'search/', 'Search')}
          {link('about', 'about/', 'About')}
          {link('news', 'news/', 'News')}
          {link('contact', 'contact/', 'Contact')}
        </ul>
      </nav>
    </div>
  </header>
"""


def footer(root):
    return f"""  <footer class="site-footer">
    <div class="footer__inner">
      <p class="footer__brand">MANDY&rsquo;S HOUSE <span>/</span> IDEAS</p>
      <p class="footer__meta"><span class="pill">18+</span> No ads · no cookies · no tracking</p>
      <p class="footer__links">Companion to <a href="https://mandys.house/">Mandy&rsquo;s House</a> · <a href="{root}disclaimer/">Disclaimer</a> · <a href="{root}about/">About</a> · <a href="https://mandys.house/contact/">Contact</a></p>
    </div>
  </footer>
"""


def page(title, description, body, *, depth=0, active="", page_id="", show_gate=True, show_tree=True, root_override=None):
    root = root_override if root_override is not None else root_for(depth)
    gate = age_gate(root) if show_gate else ""
    tree = tree_nav(root, active) if show_tree else ""
    shell_class = "shell" if show_tree else "shell shell--single"
    locked = " age-locked" if show_gate else ""
    return f"""<!doctype html>
<html lang="en-GB">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="robots" content="noindex, nofollow, noarchive">
  <meta name="referrer" content="no-referrer">
  <meta http-equiv="Content-Security-Policy" content="default-src 'self'; img-src 'self'; media-src 'self'; style-src 'self'; script-src 'self'; font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'">
  <title>{esc(title)} · Mandy&rsquo;s House Ideas</title>
  <meta name="description" content="{esc(description)}">
  <link rel="stylesheet" href="{root}assets/css/style.css">
  <script src="{root}assets/data.js" defer></script>
  <script src="{root}assets/js/app.js" defer></script>
</head>
<body class="page{locked}" data-root="{root}" data-page="{esc(page_id)}">
  <a class="skip-link" href="#content">Skip to content</a>
{gate}{header(root, active)}
  <div class="{shell_class}" id="content">
{tree}    <main class="main">
{body}
    </main>
  </div>
{footer(root)}
</body>
</html>
"""


# ── Page bodies ────────────────────────────────────────────────────────────
def build_home():
    root = ""
    total = len(MEDIA)
    photos = sum(1 for m in MEDIA if m["type"] == "photo")
    videos = sum(1 for m in MEDIA if m["type"] == "video")
    body = f"""      <section class="hero">
        <div class="hero__copy">
          <p class="eyebrow">Adult media library · 18+</p>
          <h1>Ideas for the room behind the camera.</h1>
          <p class="hero__lede">{esc(site_cfg['site']['tagline'])} A working reference shelf for stream sets, outfits, moods and motion — maintained by Mandy&rsquo;s House.</p>
          <div class="actions">
            <a class="btn btn--lime" href="{root}categories/">Browse the tree</a>
            <a class="btn btn--ghost" href="{root}random/">Surprise me</a>
            <a class="btn btn--ghost" href="{root}search/">Search the library</a>
          </div>
          <p class="hero__note"><span class="pill">18+</span> No ads. No cookies. No tracking. No third-party scripts.</p>
        </div>
        <aside class="hero__panel" aria-label="Library at a glance">
          <p class="eyebrow">In the library</p>
          <dl class="stats">
            <div><dt>Total items</dt><dd>{total}</dd></div>
            <div><dt>Photos</dt><dd>{photos}</dd></div>
            <div><dt>Videos</dt><dd>{videos}</dd></div>
            <div><dt>Branches</dt><dd>{len(NODES)}</dd></div>
          </dl>
          <p class="small">More sets land as they are finished and approved. The <strong>Non-nude</strong> branch is open first; look out for Yoga and Erotic.</p>
        </aside>
      </section>

      <section class="section" aria-labelledby="latest-title">
        <div class="section__head">
          <div>
            <p class="eyebrow">Latest drops</p>
            <h2 id="latest-title">Start with the shelf.</h2>
          </div>
          <a class="text-link" href="{root}categories/">Browse by category &rarr;</a>
        </div>
        {media_grid(MEDIA, root)}
      </section>

      <section class="section" aria-labelledby="tree-title">
        <div class="section__head">
          <div>
            <p class="eyebrow">Tree navigation</p>
            <h2 id="tree-title">Pick a branch.</h2>
          </div>
          <a class="text-link" href="{root}categories/">Full tree &rarr;</a>
        </div>
        <div class="cat-grid">
          {"".join(f'<a class="cat-card" href="{root}{cat_url(n)}"><p class="eyebrow">{plural(len(node_media(n)))}</p><h3>{esc(n["name"])}</h3><p>{esc(n["description"])}</p></a>' for n in NODES)}
        </div>
      </section>
"""
    return page(
        "Photos, motion and set ideas",
        site_cfg["site"]["description"],
        body,
        depth=0,
        active="home",
        page_id="home",
    )


def build_categories_index():
    root = root_for(1)

    def rows(nodes):
        out = ['<ul class="cat-tree">']
        for n in nodes:
            out.append(
                f'<li><a href="{root}{cat_url(n)}"><span class="cat-tree__name">{esc(n["name"])}</span>'
                f'<span class="cat-tree__count">{plural(len(node_media(n)))}</span></a>'
                f'<p>{esc(n["description"])}</p>'
            )
            if n["children"]:
                out.append(rows(n["children"]))
            out.append("</li>")
        out.append("</ul>")
        return "".join(out)

    body = f"""      <header class="page-head">
        {crumbs([("Home", ""), ("Categories", None)], root)}
        <p class="eyebrow">Tree navigation</p>
        <h1>Categories</h1>
        <p class="lede">Start broad, then follow the branch until you find the shelf you need. Counts include everything underneath a branch.</p>
      </header>
      {rows(ROOTS)}
"""
    return page("Categories", "Browse the full Mandy's House Ideas category tree.", body, depth=1, active="categories", page_id="categories")


def build_category(node):
    depth = len(node["path"].split("/")) + 1  # /categories/<path>/
    root = root_for(depth)
    items = node_media(node)
    trail = [("Home", ""), ("Categories", "categories/")]
    acc = "categories/"
    for anc in node["ancestors"]:
        acc += anc["slug"] + "/"
        trail.append((anc["name"], acc))
    trail.append((node["name"], None))

    children_html = ""
    if node["children"]:
        cards = "".join(
            f'<a class="cat-card" href="{root}{cat_url(ch)}"><p class="eyebrow">{plural(len(node_media(ch)))}</p>'
            f'<h2>{esc(ch["name"])}</h2><p>{esc(ch["description"])}</p></a>'
            for ch in node["children"]
        )
        children_html = f'<section class="subcats" aria-label="Child categories"><div class="cat-grid">{cards}</div></section>'

    if items:
        grid = media_grid(items, root)
    else:
        grid = '<div class="empty-state"><p class="eyebrow">Nothing here yet</p><h2>This shelf is being prepared.</h2><p>New sets are added as they are finished and approved. Try a sibling branch, the full tree, or search everything that is live.</p><div class="actions"><a class="btn btn--lime" href="' + root + 'categories/">Open the full tree</a><a class="btn btn--ghost" href="' + root + 'search/">Search the library</a></div></div>'

    body = f"""      <header class="page-head">
        {crumbs(trail, root)}
        <p class="eyebrow">Category · {plural(len(items))}</p>
        <h1>{esc(node['name'])}</h1>
        <p class="lede">{esc(node['description'])}</p>
      </header>
      {children_html}
      {grid}
"""
    return page(node["name"], node["description"] or f"Photos and videos in {node['name']}.", body, depth=depth, active=node["path"], page_id="category")


def build_item(m):
    root = root_for(2)
    node = NODE_BY_PATH.get(m["category"])
    trail = [("Home", ""), ("Categories", "categories/")]
    acc = "categories/"
    if node:
        for anc in node["ancestors"]:
            acc += anc["slug"] + "/"
            trail.append((anc["name"], acc))
        acc += node["slug"] + "/"
        trail.append((node["name"], acc))
    trail.append((m["title"], None))

    kind = "Video" if m["type"] == "video" else "Photo"
    if m["type"] == "video":
        poster = f' poster="{root}{m["poster"]}"' if m.get("poster") else ""
        media_html = f'<video controls preload="metadata" playsinline width="{m["width"]}" height="{m["height"]}"{poster} src="{root}{m["src"]}"></video>'
    else:
        media_html = f'<img src="{root}{m["src"]}" width="{m["width"]}" height="{m["height"]}" alt="{esc(m["alt"])}">'

    sibling = node_media(node) if node else MEDIA
    related = [x for x in sibling if x["slug"] != m["slug"]][:3]
    if len(related) < 3:
        related = [x for x in MEDIA if x["slug"] != m["slug"]][:3]
    tags = "".join(f'<li><span class="tag">{esc(t)}</span></li>' for t in m.get("tags", []))
    cat_link = f'<a href="{root}{cat_url(node)}">{esc(node["name"])}</a>' if node else "Library"

    body = f"""      <header class="page-head">
        {crumbs(trail, root)}
        <p class="eyebrow">{kind}{" · " + esc(m["duration"]) if m.get("duration") else ""} · {m.get("date", "")}</p>
        <h1>{esc(m['title'])}</h1>
        <p class="lede">{esc(m.get('caption', ''))}</p>
      </header>
      <figure class="item-media">
        {media_html}
        <figcaption>{esc(m['alt'])}</figcaption>
      </figure>
      <dl class="meta-grid">
        <div><dt>Type</dt><dd>{kind}</dd></div>
        <div><dt>Branch</dt><dd>{cat_link}</dd></div>
        <div><dt>Added</dt><dd><time datetime="{m.get('date', '')}">{m.get('date', '')}</time></dd></div>
        <div><dt>Dimensions</dt><dd>{m['width']} &times; {m['height']}</dd></div>
      </dl>
      <ul class="tag-list" aria-label="Tags">{tags}</ul>
      <p class="item-actions"><a class="btn btn--lime" href="{root}{cat_url(node)}">Back to {esc(node['name'])}</a> <a class="btn btn--ghost" href="{root}random/">Another random set</a></p>
      <section class="section" aria-labelledby="related-title">
        <div class="section__head"><div><p class="eyebrow">More from the shelf</p><h2 id="related-title">Keep looking.</h2></div></div>
        {media_grid(related, root)}
      </section>
"""
    return page(m["title"], m.get("caption", "") or m.get("alt", ""), body, depth=2, page_id="item")


def build_search():
    root = root_for(1)
    body = f"""      <header class="page-head">
        {crumbs([("Home", ""), ("Search", None)], root)}
        <p class="eyebrow">Search</p>
        <h1>Search the library</h1>
        <p class="lede">Search titles, captions, tags and branches. No tracking, no external search service — the whole library is searched in your browser.</p>
      </header>
      <form class="search-form" role="search" method="get" action="{root}search/" data-search-form>
        <label for="search-q">Search photos and videos</label>
        <div class="search-row">
          <input id="search-q" name="q" type="search" placeholder="yoga, sparkle, studio, video…" autocomplete="off">
          <button class="btn btn--lime" type="submit">Find it</button>
        </div>
      </form>
      <p class="result-count" data-search-count aria-live="polite">{len(MEDIA)} items</p>
      {media_grid(MEDIA, root, "media-grid")}
      <p class="empty-state" data-search-empty hidden><strong>No matches.</strong> Try a broader word like studio, portrait, colour or video.</p>
"""
    body = body.replace('<div class="media-grid">', '<div class="media-grid" data-search-results>', 1)
    return page("Search", "Search the Mandy's House Ideas photo and video library.", body, depth=1, active="search", page_id="search")


def build_random():
    root = root_for(1)
    body = f"""      <header class="page-head">
        {crumbs([("Home", ""), ("Random", None)], root)}
        <p class="eyebrow">Random</p>
        <h1>Pick a set for me.</h1>
        <p class="lede">One click, one random item from the library. You never know what the room is going to look like.</p>
      </header>
      <div class="random-panel">
        <p class="eyebrow" data-random-status>Choosing something at random…</p>
        <p>If nothing happens in a moment, the library selector will open instead.</p>
        <div class="actions"><a class="btn btn--lime" href="{root}categories/">Browse the tree</a><a class="btn btn--ghost" href="{root}search/">Search instead</a></div>
      </div>
"""
    return page("Random", "Open a random photo or video from the Mandy's House Ideas library.", body, depth=1, active="random", page_id="random")


def build_about():
    root = root_for(1)
    body = f"""      <header class="page-head">
        {crumbs([("Home", ""), ("About", None)], root)}
        <p class="eyebrow">About</p>
        <h1>What this shelf is for.</h1>
        <p class="lede">A quiet, ad-free visual library for adults who want a better room, a clearer theme or a shot of inspiration before they go live.</p>
      </header>
      <div class="prose">
        <h2>What the site is for</h2>
        <p><strong>Mandy&rsquo;s House Ideas</strong> is the photo and video arm of <a href="{site_cfg['site']['main_site']}/">Mandy&rsquo;s House</a>. The guides there explain how to set up, price, stay safe and build sustainable work. This library handles the visual side: sets, outfits, moods, details and short motion studies you can use as prompts for your own stream.</p>
        <p>It is a reference shelf, not a catalogue of services and not a membership site. Take an idea, make it yours, and leave the bits that do not feel like you.</p>
        <h2>Who maintains it</h2>
        <p>It is built and maintained by <a href="{site_cfg['site']['main_site']}/about/stephen/">Stephen &ldquo;KINK&rdquo; Wilde</a> as part of Mandy&rsquo;s House. The main site is written with working Stripchat models and checked against official platform pages; the gallery follows the same approach: keep it simple, keep it honest, and keep it free.</p>
        <p>Every item is added by hand. Nothing here is scraped, sponsored or supplied by an outside network.</p>
        <h2>How media gets here</h2>
        <p>The library is a static site hosted on GitHub Pages, with the files stored alongside the page code. Keeping our own files means no external image CDN is needed today; if the library grows, media can move to a reviewed CDN later without changing the page structure.</p>
        <p>All media is of adults aged 18 or over and is only shown with consent. If something is wrong, mislabelled or belongs to you and is here without permission, tell us through the <a href="{site_cfg['site']['main_site']}/contact/">Mandy&rsquo;s House contact page</a> with the item URL and we will fix it or remove it.</p>
        <h2>What this is not</h2>
        <ul>
          <li><strong>No ads, no cookies, no tracking.</strong> No ad networks, no analytics scripts and no third-party embeds. Your age choice is kept in local storage on your own device.</li>
          <li><strong>Not a cam site.</strong> We do not host live streams, take payments or sell access. Links go back to Mandy&rsquo;s House for the guides.</li>
          <li><strong>Not legal advice.</strong> It is a visual reference for adults; rules differ by platform and country.</li>
        </ul>
        <div class="link-cards">
          <a class="link-card" href="{site_cfg['site']['main_site']}/guides/"><p class="eyebrow">Main site</p><h3>Read the guides</h3><p>Free, safety-first guides for new Stripchat models.</p></a>
          <a class="link-card" href="{site_cfg['site']['main_site']}/resources/content-ideas/"><p class="eyebrow">The old page</p><h3>Content ideas</h3><p>The main site points here now; this is the library behind that link.</p></a>
          <a class="link-card" href="{root}disclaimer/"><p class="eyebrow">Before you browse</p><h3>18+ disclaimer</h3><p>What you are agreeing to when you enter.</p></a>
        </div>
      </div>
"""
    return page("About", "What Mandy's House Ideas is for, who maintains it, and how media is handled.", body, depth=1, active="about", page_id="about")


def build_news():
    root = root_for(1)
    body = f"""      <header class="page-head">
        {crumbs([("Home", ""), ("News", None)], root)}
        <p class="eyebrow">News</p>
        <h1>News lives at Mandy&rsquo;s House.</h1>
        <p class="lede">The library gets new sets quietly; anything worth announcing — new guides, platform changes, roundups — is written up on the main site.</p>
      </header>
      <div class="link-cards">
        <a class="link-card" href="{site_cfg['site']['main_site']}/news/"><p class="eyebrow">Journal</p><h3>Latest articles &rarr;</h3><p>Straight-talking notes for new Stripchat models.</p></a>
        <a class="link-card" href="{site_cfg['site']['main_site']}/guides/"><p class="eyebrow">Guides</p><h3>The guidebook &rarr;</h3><p>Step-by-step guides from setup to staying safe.</p></a>
        <a class="link-card" href="{site_cfg['site']['main_site']}/roundups/"><p class="eyebrow">Roundups</p><h3>Monthly roundups &rarr;</h3><p>Everything published, collected by month.</p></a>
        <a class="link-card" href="{site_cfg['site']['main_site']}/feed.xml"><p class="eyebrow">Feed</p><h3>RSS &rarr;</h3><p>Follow the main site in your own reader.</p></a>
      </div>
      <p class="after-note">Library announcements and new guides are also posted on the <a href="https://t.me/mandyshousechannel">Mandy&rsquo;s House Telegram channel</a>.</p>
"""
    return page("News", "Links to the Mandy's House journal, guides, roundups and RSS feed.", body, depth=1, active="news", page_id="news")


def build_contact():
    root = root_for(1)
    body = f"""      <header class="page-head">
        {crumbs([("Home", ""), ("Contact", None)], root)}
        <p class="eyebrow">Contact</p>
        <h1>Say hello, or flag something.</h1>
        <p class="lede">This microsite stays static and cookie-free, so messages go through the main Mandy&rsquo;s House contact page.</p>
      </header>
      <div class="prose">
        <h2>Messages and corrections</h2>
        <p>Use the <a href="{site_cfg['site']['main_site']}/contact/">Mandy&rsquo;s House contact page</a> for questions, corrections, permissions or anything about the library.</p>
        <h2>Media removal or a mistake</h2>
        <p>If an item is yours and you want it removed, or a caption, tag or category is wrong, send the <strong>item URL</strong> (the full address beginning <code>https://ideas.mandys.house/item/</code>) with a short note. We will take it down or correct it as quickly as we can.</p>
        <h2>Before you write</h2>
        <ul>
          <li>This is a reference library for adults aged 18 or over.</li>
          <li>There are no memberships, bookings or paid downloads here.</li>
          <li>For guide questions, the <a href="{site_cfg['site']['main_site']}/resources/faq/">FAQ on Mandy&rsquo;s House</a> probably answers it faster.</li>
        </ul>
        <div class="actions">
          <a class="btn btn--lime" href="{site_cfg['site']['main_site']}/contact/">Open the contact page</a>
          <a class="btn btn--ghost" href="{site_cfg['site']['main_site']}/">Back to Mandy&rsquo;s House</a>
        </div>
      </div>
"""
    return page("Contact", "Contact Mandy's House about the Ideas library, corrections or media removal.", body, depth=1, active="contact", page_id="contact")


def build_disclaimer():
    root = root_for(1)
    body = f"""      <div class="disclaimer-card">
        <p class="eyebrow">18+ warning · Please read before entering</p>
        <h1>This is an adult media library.</h1>
        <p class="lede">Mandy&rsquo;s House Ideas shows photographs and videos made for adults: clothed and teasing sets, non-nude studio references, and — as branches open — material with nudity and sexual themes.</p>
        <div class="disclaimer-cols">
          <div>
            <h2>By entering, you confirm that:</h2>
            <ul>
              <li>you are 18 years old or older, or the age of majority where you live;</li>
              <li>viewing adult material is legal in your country and is not prohibited by your employer or network;</li>
              <li>you are choosing to view this material freely and can leave the site at any time.</li>
            </ul>
          </div>
          <div>
            <h2>How this site behaves</h2>
            <ul>
              <li><strong>No ads.</strong> No advertising networks or sponsored placements.</li>
              <li><strong>No cookies.</strong> No analytics or tracking scripts. Your age confirmation is stored in your browser&rsquo;s local storage only.</li>
              <li><strong>Consent matters.</strong> All media is of adults aged 18+ and is published with consent. To report a problem, use the <a href="{site_cfg['site']['main_site']}/contact/">Mandy&rsquo;s House contact page</a>.</li>
            </ul>
          </div>
        </div>
        <div class="age-gate__actions">
          <button class="btn btn--lime" type="button" data-age-approve data-redirect="{root}">I&rsquo;m 18 or older — enter the library</button>
          <a class="btn btn--ghost" href="{root}declined/">Take me out</a>
        </div>
        <p class="small">Declining takes you to a short exit page with a link back to <a href="{site_cfg['site']['main_site']}/">Mandy&rsquo;s House</a>. You can change your mind later by returning to this page.</p>
      </div>
"""
    return page("18+ disclaimer", "18+ disclaimer for Mandy's House Ideas: adult material, consent, no ads, no cookies.", body, depth=1, show_gate=False, show_tree=False, page_id="disclaimer")


def build_declined():
    root = root_for(1)
    body = f"""      <div class="disclaimer-card">
        <p class="eyebrow">18+ only · Declined</p>
        <h1>You&rsquo;re out.</h1>
        <p class="lede">No hard feelings. This library is for adults only, so we will leave you here with the door open.</p>
        <p>You can head back to the guides on <a href="{site_cfg['site']['main_site']}/">Mandy&rsquo;s House</a>, or come back to the library when you are 18 or older and want to look around.</p>
        <div class="actions">
          <a class="btn btn--lime" href="{site_cfg['site']['main_site']}/">Back to Mandy&rsquo;s House</a>
          <a class="btn btn--ghost" href="{root}disclaimer/">Read the disclaimer</a>
        </div>
      </div>
"""
    return page("Declined", "You chose not to enter the 18+ library.", body, depth=1, show_gate=False, show_tree=False, page_id="declined")


def build_404():
    root = root_for(1)
    body = f"""      <header class="page-head">
        <p class="eyebrow">404 · Wrong door</p>
        <h1>Nothing behind that door.</h1>
        <p class="lede">That link is broken, moved or never existed. The shelf is still full, though.</p>
      </header>
      <div class="actions">
        <a class="btn btn--lime" href="/">Back to the library</a>
        <a class="btn btn--ghost" href="/categories/">Browse categories</a>
        <a class="btn btn--ghost" href="https://mandys.house/">Mandy&rsquo;s House</a>
      </div>
"""
    return page("Page not found", "Page not found in the Mandy's House Ideas library.", body, depth=1, show_gate=False, page_id="404", root_override="/")


# ── Build ──────────────────────────────────────────────────────────────────
def write(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def build():
    if SITE.exists():
        shutil.rmtree(SITE)
    SITE.mkdir(parents=True)

    # Copy static CSS, JS and media
    shutil.copytree(SRC / "css", SITE / "assets" / "css")
    shutil.copytree(SRC / "js", SITE / "assets" / "js")
    shutil.copytree(SRC / "media", SITE / "assets" / "media")

    # Public JSON used by search and random
    public = {
        "site": site_cfg["site"],
        "categories": [
            {
                "name": n["name"],
                "path": n["path"],
                "url": cat_url(n),
                "description": n["description"],
                "count": len(node_media(n)),
            }
            for n in NODES
        ],
        "media": [
            {
                "id": m["id"],
                "slug": m["slug"],
                "type": m["type"],
                "title": m["title"],
                "src": m["src"],
                "poster": m.get("poster", ""),
                "width": m["width"],
                "height": m["height"],
                "duration": m.get("duration", ""),
                "alt": m["alt"],
                "caption": m.get("caption", ""),
                "category": m["category"],
                "categoryName": label_for_media(m),
                "tags": m.get("tags", []),
                "date": m.get("date", ""),
                "url": item_url(m),
                "search": " ".join(
                    [m["title"], m.get("caption", ""), m.get("alt", ""), label_for_media(m), m["type"]]
                    + m.get("tags", [])
                    + [m["category"]]
                ).lower(),
            }
            for m in MEDIA
        ],
    }
    write(SITE / "assets" / "data.js", "window.MH_IDEAS = " + json.dumps(public, ensure_ascii=False).replace("</", "<\\/") + ";\n")

    write(SITE / "index.html", build_home())
    write(SITE / "categories" / "index.html", build_categories_index())
    for node in NODES:
        write(SITE / "categories" / node["path"] / "index.html", build_category(node))
    for m in MEDIA:
        write(SITE / "item" / m["slug"] / "index.html", build_item(m))
    write(SITE / "search" / "index.html", build_search())
    write(SITE / "random" / "index.html", build_random())
    write(SITE / "about" / "index.html", build_about())
    write(SITE / "news" / "index.html", build_news())
    write(SITE / "contact" / "index.html", build_contact())
    write(SITE / "disclaimer" / "index.html", build_disclaimer())
    write(SITE / "declined" / "index.html", build_declined())
    write(SITE / "404.html", build_404())
    write(SITE / "robots.txt", "User-agent: *\nDisallow: /\n")
    write(SITE / "CNAME", "ideas.mandys.house\n")

    pages = list(SITE.rglob("*.html"))
    print(f"Built {len(pages)} pages, {len(MEDIA)} media items, {len(NODES)} category branches.")


if __name__ == "__main__":
    build()
