#!/usr/bin/env python3
"""Static blog + RSS generator for Nasif's AI coding briefs. Stdlib only.

Usage: python3 build.py   (env: BLOG_BASE_URL, default placeholder
https://alden-ai-briefs.pages.dev -- provisional Cloudflare Pages URL;
update BLOG_BASE_URL when the real project/custom domain is confirmed,
before sharing feed URLs widely: GUIDs are article URLs.)

Reads content/*.md via the shared parser ../tools/frontmatter.py
(title, date, lane, dek, description, author, slug, tags, try/watch/skip,
plus scale/window/skill_version passthrough; matched quotes stripped).
Slug from frontmatter wins over filename stem and is the article URL.

Writes dist/ ATOMICALLY: validate -> build into a sibling tmp dir ->
verify (counts, XML parse, GUID host/prefix = BASE, no orphan HTML,
no raw |---| tables, no "Reply like:" chat footer, one <h1>/article)
-> swap into place. A failed verify leaves the previous dist/ untouched.
Duplicate bodies, duplicate/invalid slugs and future dates are rejected
(excluded, named in the report, exit 1; the valid remainder still builds).

Feed caps: main rss.xml 100 items, per-lane feeds 50 (BLOG_FEED_CAP /
BLOG_LANE_FEED_CAP override, mainly for tests). Order and timestamps are
deterministic: pages date desc / lane order / slug, feed items strictly
pubDate desc (cap keeps the newest); pubDate = article date
08:31 Asia/Dubai + lane minutes + stable slug-hash seconds, so same-day
lanes do not share identical timestamps and rebuilds are byte-identical.
Feed content links are absolute: in-article anchors/footnotes point at
the article URL, never bare #fragments a reader cannot resolve.
Also generated (round28): sitemap.xml + robots.txt (BASE-relative;
404/feeds excluded from the sitemap), a deterministic 1200x630
og.png (stdlib PNG, no external asset) referenced as og:image, and
h2/h3 permalink anchors (web: #fragment; feed: article URL + fragment;
h3 added round36, h4+ keep ids but no anchor -- tab-stop budget;
round39: :target tint + scroll-margin so a cited section is
identifiable on landing, footnote targets included). Article pages
also carry schema.org Article JSON-LD (round42) mirroring the
canonical/og/article:* fields, verify-guarded. Every page also
carries og:locale + twitter:title/description (round43), mirroring
og:title/og:description, verify-guarded. Tables may carry an
author-written caption (round46): a lone "Table: ..." paragraph
immediately before the header row renders as <caption>, first child
of <table>, web + feed, verify-guarded; a caption is never
synthesized from the heading/prose, so uncaptioned tables (all of
today's) ship exactly as before.

Lint gate (../tools/article_lint.py): unchanged contract -- an article
with lint ERRORS dated on/after BLOG_LINT_CUTOVER (default 2026-12-18)
is EXCLUDED, named, exit 1 after writing the rest; pre-cutover articles
are grandfathered. BLOG_LINT=warn|off downgrades.

Build manifest: dist/.build-manifest.json records sha256 of every
content source (filename and slug maps) plus build.py/frontmatter.py
at build time, deterministically (sorted keys, no timestamps).
tools/dist_smoke.py compares it against current sources -- that, not
mtime, is the freshness gate: dist mtimes are pinned to the newest
pubDate below, so an mtime comparison passes same-day edits made
before that pinned time even when dist holds older bytes (cron6).
"""
import binascii
import datetime
import hashlib
import html
import html.entities
import importlib.util
import json
import os
import pathlib
import re
import shutil
import struct
import sys
import tempfile
import zlib
import xml.etree.ElementTree as ET
from email.utils import format_datetime, parsedate_to_datetime
from urllib.parse import urljoin, urlparse
from xml.sax.saxutils import escape as xesc

ROOT = pathlib.Path(__file__).parent
CONTENT, DIST = ROOT / "content", ROOT / "dist"
def _validated_base():
    base = os.environ.get("BLOG_BASE_URL",
                          "https://alden-ai-briefs.pages.dev").strip().rstrip("/")
    parsed = urlparse(base)
    if (parsed.scheme not in ("http", "https") or not parsed.netloc
            or parsed.query or parsed.fragment
            or any(c.isspace() or ord(c) < 0x20 for c in base)):
        raise SystemExit(
            f"BLOG_BASE_URL must be an absolute http(s) URL with no "
            f"query/fragment/whitespace, got {base!r} (relative bases "
            f"produce relative RSS GUIDs, which validators reject)")
    return base


BASE = _validated_base()
SITE = "The Agent Brief"
# og:locale (round43): the OG spec's own default, made explicit.
# html lang, RSS <language> and JSON-LD inLanguage all say plain
# "en" with no territory, so en_US asserts nothing new; a
# territory locale (en_AE etc.) would be an editorial claim.
OG_LOCALE = "en_US"
TAGLINE = ("Daily curated briefs on Claude Code, skills & MCP, design for "
           "agents, and workflow optimization.")
def _validated_cap(name, default):
    raw = os.environ.get(name, default)
    try:
        cap = int(raw)
    except ValueError:
        raise SystemExit(f"{name} must be a positive integer, got {raw!r}")
    if cap < 1:  # articles[:-1] would silently drop the newest items
        raise SystemExit(f"{name} must be >= 1, got {cap}")
    return cap


MAIN_FEED_CAP = _validated_cap("BLOG_FEED_CAP", "100")
LANE_FEED_CAP = _validated_cap("BLOG_LANE_FEED_CAP", "50")
DUBAI = datetime.timezone(datetime.timedelta(hours=4))
PASSTHROUGH = ("scale", "window", "skill_version")

# (emoji, name, accent on light bg, accent on dark bg); both pass 4.5:1
# as text on their scheme's background (detector-verified 2026-12-17).
LANES = {
    "claude-code-agents": ("🤖", "Agents, Models & Harnesses", "#7c3aed", "#a78bfa"),
    "skills-plugins-mcp": ("🧩", "Extensions: Skills, Plugins & MCP", "#0f766e", "#2dd4bf"),
    "design-ui-agents": ("🎨", "Design, UI & Product Craft", "#be123c", "#fb7185"),
    "workflow-optimization": ("⚡", "Workflow, Cost & Evidence", "#b45309", "#f59e0b"),
}
LANE_ORDER = {lane: i for i, lane in enumerate(LANES)}
LANE_SHORT = {"claude-code-agents": "Agents", "skills-plugins-mcp": "Extensions",
              "design-ui-agents": "Design", "workflow-optimization": "Workflow"}


def _load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


# Shared frontmatter parser (also importable by the lints; do not fork it).
frontmatter = _load_module("frontmatter", ROOT.parent / "tools" / "frontmatter.py")

CSS = """
/* The Agent Brief — design system (2026-12-24 redesign).
   Impeccable Read mode: identity in the frame, calm column.
   Taste type/spacing discipline; Emil micro-motion only.
   One elevation: border. No gradients, no side-tabs, no emoji icons. */
:root{color-scheme:light dark;
--bg:light-dark(#faf9f6,#141210);--surface:light-dark(#ffffff,#1d1a16);
--surface2:light-dark(#f2efe8,#26221c);
--text:light-dark(#1a1712,#f2ede3);--muted:light-dark(#524d43,#b8b0a0);
--border:light-dark(#ddd6c8,#38322a);--border-strong:light-dark(#b9b09c,#554c3e);
--accent:light-dark(#1e40d8,#8aa6ff);
--try:light-dark(#147a3d,#4ade80);--watch:light-dark(#9a4a08,#fbbf24);
--skip:light-dark(#5f6773,#a8b0bc);
--ease-out:cubic-bezier(.23,1,.32,1);
--sans:system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;
--serif:Charter,"Iowan Old Style",Palatino,Georgia,"Noto Serif",serif;
--mono:ui-monospace,"SF Mono",Menlo,Consolas,monospace}
:root[data-theme=light]{color-scheme:light}
:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%;scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--text);
font:400 1.0625rem/1.6 var(--sans);font-synthesis:none}
::selection{background:var(--accent);color:light-dark(#fff,#0a1030)}
.skip-link{position:absolute;left:-9999px;top:0;background:var(--bg);
color:var(--accent);padding:.6rem 1rem;z-index:30;font:600 .875rem var(--sans)}
.skip-link:focus{left:0}
.sr-only{position:absolute;width:1px;height:1px;margin:-1px;padding:0;border:0;
overflow:hidden;clip-path:inset(50%);white-space:nowrap}
h1,h2,h3,p,li{overflow-wrap:break-word}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px;border-radius:3px}
main:focus{outline:none}
@view-transition{navigation:auto}

/* Masthead: slim, sticky, one row (wraps to two on phones) */
header.site{position:sticky;top:0;z-index:20;background:var(--bg);
border-bottom:1px solid var(--border-strong)}
.masthead{max-width:88rem;margin:0 auto;padding:0 clamp(1rem,4vw,2.5rem);
display:flex;align-items:center;gap:.5rem 2rem;flex-wrap:wrap}
.site-title,header.site h1{margin:0;font-size:1.125rem;font-weight:750;
letter-spacing:-.02em;line-height:1.2}
.site-title a,header.site h1 a{color:var(--text);text-decoration:none;
display:inline-flex;align-items:center;gap:.55rem;min-height:52px}
.mark{display:inline-grid;place-items:center;width:28px;height:28px;flex:none;
background:var(--accent);color:light-dark(#fff,#0a1030);border-radius:7px;
font:700 1rem var(--serif)}
nav.lanes{position:relative;display:flex;align-items:center;gap:0 .25rem;
margin-left:auto;font:550 .875rem/1.3 var(--sans)}
nav.lanes a,.theme-toggle{color:var(--muted);text-decoration:none;
display:inline-flex;align-items:center;min-height:52px;padding:.35rem .55rem;
border-radius:8px;transition:color 150ms ease,background-color 150ms ease}
.theme-toggle{background:none;border:0;cursor:pointer;position:relative;
font:550 .875rem var(--sans);color:var(--text)}
nav.lanes a[aria-current]{color:var(--text);font-weight:700;
box-shadow:inset 0 -2px 0 var(--accent);border-radius:8px 8px 0 0}
.theme-toggle .to-light{display:none}
:root[data-theme=dark] .theme-toggle .to-light{display:inline}
:root[data-theme=dark] .theme-toggle .to-dark{display:none}
@media(prefers-color-scheme:dark){
:root:not([data-theme=light]) .theme-toggle .to-light{display:inline}
:root:not([data-theme=light]) .theme-toggle .to-dark{display:none}}
@media(hover:hover) and (pointer:fine){
nav.lanes a:hover,.theme-toggle:hover{color:var(--text);
background:var(--surface2)}}
.theme-toggle:active{transform:scale(.97);transition-duration:100ms}

main{max-width:88rem;margin:0 auto;
padding:clamp(1.5rem,4vw,3rem) clamp(1rem,4vw,2.5rem) 4.5rem}
main>h1{font-size:clamp(2rem,4.5vw,3rem);line-height:1.08;font-weight:750;
letter-spacing:-.03em;margin:.2rem 0 .6rem;text-wrap:balance}
.page-dek{color:var(--muted);font-size:1.125rem;line-height:1.55;
max-width:44rem;margin:0 0 2rem;text-wrap:pretty}

/* Index hero: today first */
.hero{border-bottom:2px solid var(--text);padding-bottom:1.25rem;
margin-bottom:1.75rem}
.hero .kicker{font:600 .875rem var(--sans);color:var(--accent);
margin:0 0 .5rem;font-variant-numeric:tabular-nums}
.hero h1{font-size:clamp(2.4rem,6vw,4.25rem);line-height:1.02;font-weight:800;
letter-spacing:-.035em;margin:0;text-wrap:balance}
.hero .tagline{color:var(--muted);font-size:clamp(1rem,2vw,1.1875rem);
line-height:1.55;max-width:46rem;margin:.85rem 0 0;text-wrap:pretty}
.grid{display:grid;gap:1rem;grid-template-columns:1fr}
@media(min-width:720px){.grid{grid-template-columns:repeat(2,1fr)}}
@media(min-width:1240px){.grid.today{grid-template-columns:repeat(4,1fr)}
.grid{grid-template-columns:repeat(3,1fr)}}
.day{margin-top:3rem}
.day>h2{font-size:1.375rem;font-weight:750;letter-spacing:-.02em;
margin:0 0 1rem;padding-bottom:.5rem;border-bottom:1px solid var(--border-strong);
display:flex;justify-content:space-between;align-items:baseline;gap:1rem}
.day>h2 .count{font:550 .8125rem var(--sans);color:var(--muted);
font-variant-numeric:tabular-nums}
section.lane>h2{font-size:1.375rem;font-weight:750;letter-spacing:-.02em;
margin:2.75rem 0 1rem}
section.lane>h2 a{color:var(--text);text-decoration:none}

/* Cards: ruled surface, whole-card target, lane colour as label */
.card{position:relative;background:var(--surface);
border:1px solid var(--border);border-radius:14px;
padding:1.25rem 1.25rem 1.1rem;display:flex;flex-direction:column;gap:.45rem;
transition:border-color 160ms ease,transform 160ms var(--ease-out)}
.card.lead{padding:1.5rem}
.meta{font:600 .8125rem/1.45 var(--sans);color:var(--muted);
font-variant-numeric:tabular-nums;display:flex;gap:.6rem;flex-wrap:wrap;
align-items:baseline}
.lane-name{color:var(--accent);font-weight:700}
.card h2,.card h3{margin:0;font-size:1.3125rem;line-height:1.28;
font-weight:700;letter-spacing:-.015em;text-wrap:balance}
.card.lead h2,.card.lead h3{font-size:1.5rem}
.card h2 a,.card h3 a{color:var(--text);text-decoration:none}
.card-link::after{content:"";position:absolute;inset:0;border-radius:14px}
.card p{margin:0;color:var(--muted);font-size:.9375rem;line-height:1.55;
text-wrap:pretty;display:-webkit-box;-webkit-line-clamp:3;
-webkit-box-orient:vertical;overflow:hidden}
.chips{margin-top:auto;padding-top:.35rem;display:flex;gap:1rem;flex-wrap:wrap}
.chip{display:inline-flex;align-items:center;gap:.4rem;
font:700 .8125rem/1.4 var(--sans);font-variant-numeric:tabular-nums}
.chip::before{content:"";width:8px;height:8px;flex:none;border-radius:2px}
.try{color:var(--try)}.try::before{background:currentColor}
.watch{color:var(--watch)}
.watch::before{border:2px solid currentColor;width:5px;height:5px;background:none}
.skip{color:var(--skip)}.skip::before{background:currentColor;height:3px}
@media(hover:hover) and (pointer:fine){
.card:hover{border-color:var(--border-strong);transform:translateY(-2px)}}
.card:active{transform:scale(.995);transition-duration:100ms}
.card:focus-within{outline:2px solid var(--accent);outline-offset:2px}

/* Article */
.article-layout{display:grid;gap:2.5rem;grid-template-columns:1fr;
max-width:72rem;margin:0 auto}
@media(min-width:1100px){
.article-layout{grid-template-columns:13.5rem minmax(0,44rem);
justify-content:center;gap:3.5rem}}
.toc{font:550 .875rem/1.5 var(--sans)}
.toc summary{cursor:pointer;font-weight:700;min-height:44px;
display:flex;align-items:center}
.toc ol{list-style:none;margin:.5rem 0 0;padding:0;display:grid;gap:.15rem}
.toc a{color:var(--muted);text-decoration:none;display:block;
padding:.4rem .6rem;border-radius:8px;min-height:36px}
@media(hover:hover) and (pointer:fine){
.toc a:hover{color:var(--text);background:var(--surface2)}}
@media(min-width:1100px){
.toc{position:sticky;top:5.5rem;align-self:start;max-height:calc(100vh - 7rem);
overflow:auto}
.toc summary{pointer-events:none}}
article.prose{font-family:var(--serif);font-size:1.125rem;line-height:1.68;
min-width:0}
article.prose h1{font-family:var(--sans);font-size:clamp(2rem,5vw,3.1rem);
line-height:1.08;font-weight:800;letter-spacing:-.03em;
margin:.6rem 0 .8rem;text-wrap:balance}
.dek{font-family:var(--sans);font-size:1.25rem;color:var(--muted);
line-height:1.5;margin:0 0 1.1rem;text-wrap:pretty}
.verdicts{display:flex;gap:1.25rem;flex-wrap:wrap;padding:1rem 0;
border-top:1px solid var(--border);border-bottom:1px solid var(--border);
margin-bottom:.5rem}
article.prose p,article.prose li{text-wrap:pretty}
article.prose h2{font-family:var(--sans);font-size:1.75rem;line-height:1.25;
font-weight:750;letter-spacing:-.02em;margin:2.4rem 0 .6rem;text-wrap:balance}
article.prose h3{font-family:var(--sans);font-size:1.25rem;line-height:1.3;
font-weight:700;margin:1.8rem 0 .5rem}
.permalink{color:var(--muted);text-decoration:none;margin-left:.35em;
font-size:.8em;font-weight:400;padding:.4rem .2rem}
@media(hover:hover) and (pointer:fine){
.permalink:hover{color:var(--accent);text-decoration:underline}}
article.prose h2,article.prose h3,.footnotes li{scroll-margin-top:5.5rem}
article.prose h2:target,article.prose h3:target,.footnotes li:target{
background:light-dark(#e8ecfd,#232a4a);
box-shadow:0 0 0 .35rem light-dark(#e8ecfd,#232a4a)}
article.prose a{color:var(--accent);text-underline-offset:3px;
text-decoration-thickness:1px;overflow-wrap:anywhere}
article.prose li{margin:.35rem 0}
article.prose hr{border:0;border-top:1px solid var(--border);
margin:2.4rem auto;max-width:8rem}
code{background:var(--surface2);border:1px solid var(--border);
border-radius:5px;padding:.05rem .3rem;font-size:.86em;font-family:var(--mono);
overflow-wrap:anywhere}
pre{background:var(--surface);border:1px solid var(--border);
border-radius:10px;padding:1rem;overflow-x:auto;line-height:1.55;
font-size:.9375rem}
pre code{border:0;padding:0;background:none;overflow-wrap:normal}
.table-wrap{overflow-x:auto;margin:1.2rem 0;overscroll-behavior-x:contain;
-webkit-overflow-scrolling:touch}
table{border-collapse:collapse;width:100%;
font:.9375rem/1.45 var(--sans);
border-top:2px solid var(--text);border-bottom:2px solid var(--text);
font-variant-numeric:tabular-nums}
caption{text-align:left;font-weight:600;padding:0 0 .5rem}
table:has(>thead>tr>:nth-child(4)){min-width:34rem}
th,td{border-bottom:1px solid var(--border);padding:.55rem .6rem;
text-align:left;vertical-align:top;overflow-wrap:anywhere}
tbody th{font-weight:600}
thead th,thead td{border-bottom:1px solid var(--text);font-weight:700}
blockquote{border-left:2px solid var(--text);margin:1.2rem 0;
padding:.15rem 0 .15rem 1.1rem;color:var(--muted)}
img{max-width:100%;height:auto}
.footnotes{font-size:.9375rem;color:var(--muted);
border-top:1px solid var(--border)}
.tags{font:.875rem/1.6 var(--sans);color:var(--muted);margin-top:2.5rem}
.pager{display:grid;gap:1rem;margin-top:3rem}
@media(min-width:720px){.pager{grid-template-columns:1fr 1fr}}
.pager a{display:block;background:var(--surface);border:1px solid var(--border);
border-radius:14px;padding:1.1rem 1.25rem;color:var(--text);
text-decoration:none;min-height:44px;
transition:border-color 160ms ease,transform 160ms var(--ease-out)}
.pager .dir{font:600 .8125rem var(--sans);color:var(--muted);display:block;
margin-bottom:.35rem}
.pager .t{font-weight:700;line-height:1.35;letter-spacing:-.01em}
@media(hover:hover) and (pointer:fine){
.pager a:hover{border-color:var(--border-strong);transform:translateY(-2px)}}
.pager a:active{transform:scale(.99);transition-duration:100ms}
.more{margin-top:3.5rem}
.more>h2{font-size:1.375rem;font-weight:750;letter-spacing:-.02em;
margin:0 0 1rem}

footer{border-top:1px solid var(--border-strong);color:var(--muted);
font:.875rem/1.6 var(--sans)}
.foot{max-width:88rem;margin:0 auto;
padding:1.75rem clamp(1rem,4vw,2.5rem) 2.25rem;display:flex;gap:1rem 2rem;
flex-wrap:wrap;justify-content:space-between}
footer a{color:var(--accent);text-underline-offset:3px;
display:inline-block;padding:.35rem 0}

@media(max-width:719px){
body{font-size:1rem}
.masthead{gap:0 .5rem;padding-top:.25rem}
.theme-toggle{margin-left:auto;min-height:48px}
nav.lanes{order:3;width:100%;margin-left:0;overflow-x:auto;
scrollbar-width:none;-webkit-overflow-scrolling:touch}
nav.lanes::-webkit-scrollbar{display:none}
nav.lanes a,.theme-toggle{min-height:46px;flex:none;white-space:nowrap;
padding:.35rem .5rem}
.site-title a,header.site h1 a{min-height:48px}
article.prose{font-size:1.0625rem;line-height:1.66}
article.prose h1{font-size:2rem}.dek{font-size:1.125rem}
.card.lead h2,.card.lead h3{font-size:1.375rem}
pre{padding:.8rem}table{font-size:.875rem}th,td{padding:.45rem .5rem}
table:has(>thead>tr>:nth-child(4)){min-width:30rem}}
@media(prefers-reduced-motion:reduce){
html{scroll-behavior:auto}
*,*::before,*::after{animation:none!important;
transition-duration:.01ms!important}
.card:hover,.pager a:hover{transform:none}}
@media(forced-colors:active){
.chip::before{forced-color-adjust:none;background:CanvasText}
.watch::before{background:none;border-color:CanvasText}
header.site,.day>h2,table{border-color:CanvasText}
article.prose h2:target,article.prose h3:target,.footnotes li:target{
outline:2px solid Highlight;box-shadow:none}}
@media print{
:root,:root[data-theme=light],:root[data-theme=dark]{color-scheme:light;
--bg:#fff;--surface:#fff;--surface2:#fff;--text:#000;--muted:#44403a;
--border:#c9c2b2;--border-strong:#8a8272;--try:#147a3d;--watch:#9a4a08;
--skip:#5f6773}
body{--accent:#000}
@page{margin:18mm}
header.site,footer,.permalink,.toc,.pager,.more{display:none}
article.prose h2:target,article.prose h3:target,.footnotes li:target{
background:none;box-shadow:none}
body{background:#fff;color:#000;font-size:11pt}
main{padding:1rem 0 2rem;max-width:none}
a{color:#000}.card{break-inside:avoid}
pre,.table-wrap{overflow:visible}
thead{display:table-header-group}tr{break-inside:avoid}
pre{white-space:pre-wrap;overflow-wrap:anywhere}
h1,h2,h3{break-after:avoid}blockquote,figure{break-inside:avoid}
main article.prose a[href^="http"]:not(.autolink)::after{
content:" (" attr(href) ")";font-size:.85em;overflow-wrap:anywhere}
table:has(>thead>tr>:nth-child(4)){min-width:0}}
"""

# ---------------------------------------------------------------- URLs

_XML_INVALID_RE = re.compile(
    "[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")


def xml_clean(text):
    """Strip XML-1.0-invalid chars so one bad byte cannot kill a feed."""
    return _XML_INVALID_RE.sub("", str(text))


def _x(text):
    return xesc(xml_clean(text))


def _encode_url(url):
    # Percent-encode everything that is not a valid URI character
    # (round24): non-ASCII and {}|^\ shipped raw in href/src, which
    # browsers repair on navigation but RSS readers/validators may
    # reject in content:encoded. Existing %XX escapes pass through
    # (% itself is left alone); [ ] stay for IPv6 hosts / array
    # query params. Non-ASCII encodes as its UTF-8 bytes.
    out = []
    for c in url:
        if c in ' <>"`\\{}|^' or ord(c) < 0x20 or ord(c) > 0x7E:
            out += [f"%{byte:02X}" for byte in c.encode("utf-8")]
        else:
            out.append(c)
    return "".join(out)


def absolutize(url, allow_data_image=False):
    """Absolutize a relative link/image URL against BASE (not site root).

    Dangerous schemes are neutralized for links AND images (the old
    code checked links only, so ![x](javascript:...) shipped as-is);
    data: is allowed only as a raster/svg image when asked.
    """
    url = re.sub(r"[\t\r\n]", "", str(url)).strip()
    if not url:
        return url
    scheme = re.match(r"([a-zA-Z][a-zA-Z0-9+.-]*):", url)
    if scheme:
        kind = scheme.group(1).lower()
        if kind in ("javascript", "vbscript", "file"):
            return "#"
        if kind == "data":
            if allow_data_image and re.match(
                    r"(?i)data:image/(?:png|gif|jpe?g|webp|svg\+xml)[;,]",
                    url):
                return url
            return "#"
        return _encode_url(url)  # already absolute (https:, mailto:, ...)
    if url.startswith("#"):
        return _encode_url(url)
    if url.startswith("//"):
        return _encode_url("https:" + url)
    if url.startswith("/"):  # root-relative means relative to the blog base
        return _encode_url(BASE + url)
    return _encode_url(urljoin(BASE + "/", url))


def article_url(a):
    return f"{BASE}/articles/{a['slug']}"


# ------------------------------------------------- sitemap/robots/og
# Round28: all BASE-relative, so a base change (Nasif's pending GUID
# decision) moves them with the GUIDs; nothing here pins the
# provisional host. No external asset/fetch for og:image.

def sitemap_xml(articles):
    """Home, archive, lane pages, articles. 404 (noindex) and the
    feeds are excluded; lastmod is the newest article date in scope
    (article: `updated` when valid, else `date`), omitted when a
    scope has no articles. Order is deterministic."""
    def lastmod(scope):
        dates = [str(a.get("updated") or a["date"])
                 if updated_datetime(a) else str(a["date"])
                 for a in scope]
        return max(dates) if dates else ""

    entries = [(f"{BASE}/", lastmod(articles)),
               (f"{BASE}/archive", lastmod(articles))]
    entries += [(f"{BASE}/lanes/{lane}",
                 lastmod([a for a in articles if a["lane"] == lane]))
                for lane in LANES]
    entries += [(article_url(a), lastmod([a])) for a in articles]
    urls = "".join(
        f"<url><loc>{_x(loc)}</loc>"
        + (f"<lastmod>{_x(mod)}</lastmod>" if mod else "")
        + "</url>"
        for loc, mod in entries)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            f"{urls}</urlset>\n")


def robots_txt():
    # Allow-all: the only noindex page (404) carries its meta tag.
    # NOTE: crawlers read /robots.txt at the DOMAIN root; if BASE
    # ever gains a path component this file must be served at the
    # root (or the Sitemap line copied there) to be seen.
    return f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n"


OG_WIDTH, OG_HEIGHT = 1200, 630


def og_png():
    """Deterministic 1200x630 og:image, stdlib PNG encoder.

    Cream ground, ink top rule (masthead), cobalt square with a
    white pixel 'A' (the favicon mark, scaled), four lane-accent
    stripes. No text beyond the mark: no font dependency, and a
    raster (not SVG) because major social scrapers ignore SVG
    og:images. Same bytes every build.
    """
    cream, ink, cobalt, white = (249, 248, 244), (23, 21, 16), \
        (30, 64, 216), (255, 255, 255)
    lane_rgb = [(124, 58, 237), (15, 118, 110), (190, 18, 60),
                (180, 83, 9)]  # LANES light accents, in order
    px = bytearray(bytes(cream) * OG_WIDTH * OG_HEIGHT)

    def rect(x0, y0, x1, y1, rgb):
        row = bytes(rgb) * (x1 - x0)
        for y in range(y0, y1):
            start = (y * OG_WIDTH + x0) * 3
            px[start:start + len(row)] = row

    rect(0, 0, OG_WIDTH, 18, ink)
    rect(120, 135, 480, 495, cobalt)
    glyph = (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#")
    cell = 40  # glyph 200x280, centred in the 360px square
    for gy, row in enumerate(glyph):
        for gx, ch in enumerate(row):
            if ch == "#":
                rect(200 + gx * cell, 175 + gy * cell,
                     200 + (gx + 1) * cell, 175 + (gy + 1) * cell, white)
    for i, rgb in enumerate(lane_rgb):  # stripes right of the mark
        rect(560, 165 + i * 84, 1080, 165 + i * 84 + 36, rgb)
    raw = b"".join(b"\x00" + bytes(px[y * OG_WIDTH * 3:(y + 1) * OG_WIDTH * 3])
                   for y in range(OG_HEIGHT))

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", binascii.crc32(kind + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", OG_WIDTH, OG_HEIGHT, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))

# ------------------------------------------------------- body cleaning

_FOOTER_RE = re.compile(r"^\s*(?:>\s*)?(?:\*\*)?Reply like:.*$", re.I)
_KICKER_DATE = (r"(?:\d{1,2}\s+(?:January|February|March|April|May|June|"
                r"July|August|September|October|November|December)\s+\d{4}"
                r"|\d{4}-\d{2}-\d{2})")
# A kicker is a whole standalone line: a short label and a date joined
# by "·", in either order ("Lane · 17 December 2026"). The label is
# deliberately NOT matched against LANES display names or the lane
# slug: articles carry the lane name as written at authoring time, so
# a later lane rename (round 9) silently broke the old name check and
# leaked every kicker into pages + feeds. Position is likewise not
# assumed (before the H1, after it, or later): any such line outside a
# code fence is build-owned meta duplicated in the body. A prose
# sentence that merely contains "· <date>" mid-line is not a kicker
# (the date must end the line, label <= 10 words, no link markup).
_KICKER_LINE_RE = re.compile(
    r"^(?:[^·]{1,90}?\s·\s*" + _KICKER_DATE
    + r"|" + _KICKER_DATE + r"\s·\s*[^·]{1,90}?)\.?$")


def _is_kicker_line(ln):
    s = re.sub(r"^>\s*", "", ln.strip()).strip("*_ ").strip()
    if not s or len(s) >= 120 or "](" in s:
        return False
    if re.match(r"(?:[-+]|\d+[.)])\s", s):  # list item = content
        return False
    if not _KICKER_LINE_RE.match(s):
        return False
    label = s.split("·", 1)[0] if not s[0].isdigit() \
        else s.split("·", 1)[1]
    return len(label.split()) <= 10


def _norm(s):
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def clean_body(body, title="", lane=""):
    """Strip chat feedback footer + kicker/duplicate H1 from the body.

    Build owns the meta (title/lane/date are rendered semantically), so
    the in-body copies must not ship in HTML or RSS.
    """
    lines, fence = [], None
    for ln in body.splitlines():
        fm = re.match(r"^\s*(`{3,}|~{3,})", ln)
        if fm and fence is None:
            fence = fm.group(1)
        elif fm and fence and fm.group(1)[0] == fence[0] \
                and len(fm.group(1)) >= len(fence):
            fence = None
        # A "Reply like:"/kicker line inside a code block is quoted
        # content, not footer/meta (dist_smoke excludes code too).
        # Kicker stripped wherever it sits -- before/after the H1 or
        # later -- not only as the first line (round 10).
        if fence is None and (_FOOTER_RE.match(ln) or _is_kicker_line(ln)):
            continue
        lines.append(ln)
    # Duplicate H1: an H1 repeating the frontmatter title among the
    # first few non-empty lines (a dek/kicker variant may precede it;
    # link markup in the heading is unwrapped before comparing).
    # Only the head of the body is scanned, so a later section that
    # happens to repeat the title is content, not a duplicate.
    seen = 0
    for idx, ln in enumerate(lines):
        if not ln.strip():
            continue
        seen += 1
        if seen > 3:
            break
        m = re.match(r"#\s+(.*\S)\s*$", ln.strip())
        if m and title:
            text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", m.group(1))
            if _norm(text) == _norm(title):
                del lines[idx]
                break
    return "\n".join(lines).strip()

# ------------------------------------------------------------ markdown

def _parse_dest(s, i):
    """Parse '(url "title")' at s[i]=='('; balanced parens in the URL.

    Returns (url, title, end_index_after_close) or None. This is the
    paren-URL fix: the old [^)]+ regex truncated URLs like
    https://en.wikipedia.org/wiki/Foo_(bar) at the first ')'. Titles may
    be "double", 'single' or (paren) quoted; \\( \\) \\\\ in the URL
    are unescaped.
    """
    depth, j, buf = 0, i, []
    while j < len(s):
        ch = s[j]
        if ch == "\\" and j + 1 < len(s):
            buf.append(s[j:j + 2]); j += 2; continue
        if ch == "(":
            depth += 1
            if depth > 1:
                buf.append(ch)
        elif ch == ")":
            depth -= 1
            if depth == 0:
                inner = "".join(buf).strip()
                title_pat = r'''(?:\s+(?:"([^"]*)"|'([^']*)'|\(([^)]*)\)))?'''
                m = re.match(r"<([^>]*)>" + title_pat + r"$", inner)
                if not m:
                    m = re.match(r"(\S+)" + title_pat + r"$", inner)
                if m:
                    title = next((g for g in m.groups()[1:] if g), "")
                    url = re.sub(r"\\([()\\])", r"\1", m.group(1))
                    return url, title, j + 1
                return inner, "", j + 1
            buf.append(ch)
        else:
            buf.append(ch)
        j += 1
    return None


def _parse_bracket(s, i):
    """Parse '[text]' at s[i]=='[' with balanced nested brackets.

    Returns (text, end_index_after_close) or None, so
    [a [b] c](url) is a link (the old [^\\]]+ regex missed it).
    """
    depth, j = 0, i
    while j < len(s):
        ch = s[j]
        if ch == "\\":
            j += 2; continue
        if ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
            if depth == 0:
                return s[i + 1:j], j + 1
        j += 1
    return None


def _ref_label(label):
    return re.sub(r"\s+", " ", label.strip().lower())


class _Footnotes:
    def __init__(self, defs, frag_base="", id_prefix=""):
        self.defs, self.order = defs, []
        self.frag_base, self.id_prefix = frag_base, id_prefix
        self.ref_counts = {}
        # Safe id token per footnote label (round24): [^my note]
        # shipped id="fn-my note" / href="#fn-my note" -- whitespace
        # is invalid in an id and unencoded in a fragment, so the
        # link could not resolve. Plain [A-Za-z0-9_-] labels keep
        # their token unchanged (existing anchors stable); any other
        # character encodes as -u<hex>-, and a token that would
        # collide with another label's gets a numeric suffix.
        # Pre-registered for every def so heading ids can reserve
        # the fn-/fnref- forms before any reference renders.
        self._tokens, used = {}, set()
        for fid in defs:
            token = "".join(
                c if re.match(r"[A-Za-z0-9_-]", c) else f"-u{ord(c):x}-"
                for c in fid) or "note"
            base, n = token, 2
            while token in used:
                token = f"{base}-{n}"; n += 1
            used.add(token)
            self._tokens[fid] = token

    def token(self, fid):
        return self._tokens.get(fid, fid)

    def ref(self, fid):
        if fid not in self.defs:
            return None
        if fid not in self.order:
            self.order.append(fid)
        n = self.order.index(fid) + 1
        # Repeated references to one note must not repeat the id
        # (invalid HTML, ambiguous backlink target): first ref keeps
        # the plain id the backlink points at, later refs get -2, -3.
        self.ref_counts[fid] = self.ref_counts.get(fid, 0) + 1
        suffix = ("" if self.ref_counts[fid] == 1
                  else f"-{self.ref_counts[fid]}")
        # Href points at the article page anchor (works from a feed
        # reader); the id is prefixed in feeds so items cannot collide.
        token = html.escape(self.token(fid), quote=True)
        return (f'<sup><a href="{self.frag_base}#fn-{token}" '
                f'id="fnref-{self.id_prefix}{token}{suffix}" '
                f'aria-label="Footnote {n}">{n}</a></sup>')


def _href(url, frag_base="", allow_data_image=False):
    url = str(url).strip()
    if url.startswith("#") and frag_base:
        return frag_base + _encode_url(url)
    return absolutize(url, allow_data_image=allow_data_image)


def _dest_ok(url, is_image=False):
    """False for empty/dangerous link or image destinations.

    Such destinations render as plain text/alt, never as href="#"
    or href="": a neutralized "#" in feed content:encoded failed
    verify()'s absolute-URL check, so one javascript:/empty link
    used to kill the whole build instead of degrading one link.
    Entity-encoded schemes (&#106;avascript:) are decoded first.
    """
    probe = re.sub(r"[\t\r\n]", "", html.unescape(str(url))).strip()
    if not probe:
        return False
    scheme = re.match(r"([a-zA-Z][a-zA-Z0-9+.-]*):", probe)
    if not scheme:
        return True
    kind = scheme.group(1).lower()
    if kind in ("javascript", "vbscript", "file"):
        return False
    if kind == "data":
        return bool(is_image and re.match(
            r"(?i)data:image/(?:png|gif|jpe?g|webp|svg\+xml)[;,]", probe))
    return True


def _entity(text):
    """Return text if it is a valid HTML entity, else None.

    Valid entities (&copy;, &#169;) pass through; a bare & or an
    unknown &foo; is escaped by the caller instead of double-escaping
    the valid ones to &amp;copy;.
    """
    m = re.fullmatch(r"&(#\d+|#[xX][0-9a-fA-F]+|[A-Za-z][A-Za-z0-9]+);", text)
    if not m:
        return None
    body = m.group(1)
    if body.startswith("#"):
        try:
            code = int(body[2:], 16) if body[1] in "xX" else int(body[1:])
        except ValueError:
            return None
        if (code < 0x20 or 0xD800 <= code <= 0xDFFF or code > 0x10FFFF
                or code in (0xFFFE, 0xFFFF)):  # XML-1.0-invalid, like xml_clean
            return None
        return text
    return text if (body + ";") in html.entities.html5 else None


def _plain_alt(text):
    """Markdown formatting in image alt is read aloud literally
    (round20: alt="**bold** `code`"). Strip paired emphasis/code/
    link markup, keep the words (and snake_case underscores)."""
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"(\*\*|__)(.+?)\1", r"\2", text)
    text = re.sub(r"~~(.+?)~~", r"\1", text)
    text = re.sub(r"`+([^`]*)`+", r"\1", text)
    text = re.sub(r"\*([^*]+)\*", r"\1", text)
    return text.strip()


def inline(s, footnotes=None, refs=None, frag_base="", _in_link=False):
    """Inline Markdown -> HTML. Code spans are protected from formatting.

    refs: {normalized label: (url, title)} for reference links.
    frag_base: article URL prepended to #fragment hrefs (RSS content,
    where a bare fragment has no document to resolve against).
    """
    refs = refs or {}
    out, i, n = [], 0, len(s)
    while i < n:
        rest = s[i:]
        if rest.startswith("  \n") or rest.startswith("\\\n"):
            out.append("<br>"); i += 3 if rest[0] == " " else 2; continue
        if s[i] == "\n":
            out.append(" "); i += 1; continue
        if s[i] == "\\" and i + 1 < n and s[i + 1] in r"!\"#$%&'()*+,-./:;<=>?@[\]^_`{|}~":
            out.append(html.escape(s[i + 1])); i += 2; continue
        m = re.match(r"(`+)(.+?)\1", rest, re.S)
        if m and rest.startswith("`"):
            code = m.group(2).replace("\n", " ")
            if len(code) > 2 and code[0] == code[-1] == " " and code.strip():
                code = code[1:-1]
            out.append(f"<code>{html.escape(code)}</code>")
            i += m.end(); continue
        # Image / link: inline dest, full/collapsed reference, shortcut.
        is_image = rest.startswith("![")
        if is_image or rest.startswith("["):
            bracket = _parse_bracket(s, i + (1 if is_image else 0))
            if bracket:
                text, end = bracket
                dest, consumed = None, None
                if end < n and s[end] == "(":
                    parsed = _parse_dest(s, end)
                    if parsed:
                        dest, consumed = (parsed[0], parsed[1]), parsed[2]
                elif end < n and s[end] == "[":
                    ref_bracket = _parse_bracket(s, end)
                    if ref_bracket:
                        label = ref_bracket[0] or text
                        if _ref_label(label) in refs:
                            dest = refs[_ref_label(label)]
                            consumed = ref_bracket[1]
                elif not text.startswith("^") and _ref_label(text) in refs:
                    dest, consumed = refs[_ref_label(text)], end
                if dest is not None and not _dest_ok(dest[0], is_image):
                    # Empty/dangerous destination: keep the words,
                    # drop the link/image (see _dest_ok).
                    out.append(inline(text, footnotes, refs, frag_base,
                                      True) if not is_image
                               else html.escape(text))
                    i = consumed; continue
                if dest is not None:
                    url, title = dest
                    t = (f' title="{html.escape(title, quote=True)}"'
                         if title else "")
                    if is_image:
                        out.append(
                            f'<img src="{html.escape(_href(url, frag_base, True), quote=True)}" '
                            f'alt="{html.escape(_plain_alt(text), quote=True)}"{t} '
                            f'loading="lazy" decoding="async">')
                    else:
                        inner = inline(text, footnotes, refs, frag_base, True)
                        # [](url) or [![](img)](url) is a focusable link
                        # with no accessible name (round 8): label it
                        # with its destination, like a bare autolink.
                        # A title attribute alone is NOT a name
                        # (round24: [](url "Title") stayed nameless --
                        # title is hover-only, absent for keyboard/
                        # touch/screen-reader name computation), so
                        # promote it to the aria-label when present.
                        named = (re.sub(r"<[^>]+>", "", inner).strip()
                                 or re.search(r'alt="[^"]+"', inner))
                        label = ("" if named else
                                 f' aria-label="'
                                 f'{html.escape(title or url, quote=True)}"')
                        out.append(
                            f'<a href="{html.escape(_href(url, frag_base), quote=True)}"'
                            f"{t}{label}>{inner}</a>")
                    i = consumed; continue
        m = re.match(r"\[\^([^\]]+)\]", rest)
        if m and footnotes is not None:
            ref = footnotes.ref(m.group(1))
            if ref:
                out.append(ref); i += m.end(); continue
        m = re.match(r"<((?:https?://|mailto:)[^>\s]+)>", rest)
        if m and not _in_link:
            url = html.escape(_href(m.group(1), frag_base), quote=True)
            label = re.sub(r"^mailto:", "", m.group(1))
            out.append(f'<a class="autolink" href="{url}">{html.escape(label)}</a>')
            i += m.end(); continue
        m = re.match(r"<([\w.+-]+@[\w-]+(?:\.[\w-]+)+)>", rest)
        if m and not _in_link:
            out.append(f'<a class="autolink" href="mailto:{html.escape(m.group(1), quote=True)}">'
                       f"{html.escape(m.group(1))}</a>")
            i += m.end(); continue
        m = re.match(r"https?://[^\s<]+", rest)
        if m and not _in_link:  # bare URL autolink; trim trailing punctuation/parens
            url = m.group(0)
            # Trailing prose delimiters are not part of the URL
            # (round24): [see https://e/x], {https://e/z} and
            # 'https://e/w' shipped the closer/quote inside the
            # href (…/x%5D-style wrong destinations). Bracket
            # closers trim only when unmatched, like ) already did,
            # so a balanced (…) / […] in the path survives; quote
            # entities (&quot; etc.) trim as the quote they render.
            while url:
                ent = re.search(r"&(?:quot|apos|gt|#39|#x27);$", url, re.I)
                if ent:
                    url = url[:ent.start()]; continue
                if url[-1] in ".,;:!?*_~\"'":
                    url = url[:-1]; continue
                if url[-1] in ")]}" and \
                        url.count({")": "(", "]": "[", "}": "{"}[url[-1]]) \
                        < url.count(url[-1]):
                    url = url[:-1]; continue
                break
            if url:
                # &amp; in the source is the entity for & (round24):
                # left raw it double-escaped to &amp;amp; in the
                # href, corrupting the query (?a=1&amp;b=2). The
                # consumed length stays the source length.
                display = url.replace("&amp;", "&")
                out.append(f'<a class="autolink" href="{html.escape(_href(display, frag_base), quote=True)}">'
                           f"{html.escape(display)}</a>")
                i += len(url); continue
        m = re.match(r"&[#\w]+;", rest)
        if m and _entity(m.group(0)):
            out.append(m.group(0)); i += m.end(); continue
        for pat, tags in ((r"\*\*\*(.+?)\*\*\*", ("strong", "em")),
                          (r"___(.+?)___", ("strong", "em")),
                          (r"\*\*(.+?)\*\*", ("strong",)),
                          (r"__(.+?)__", ("strong",)),
                          (r"~~(.+?)~~", ("del",)),
                          # Flanking: "* 3 *" in "2 * 3 * 4" is math,
                          # not emphasis; ** pairs may nest inside *…*.
                          (r"\*(?=\S)((?:[^*]|\*\*(?:[^*]|\*(?!\*))+?\*\*)+?)"
                           r"(?<=\S)\*", ("em",)),
                          (r"(?<![\w])_([^_]+)_(?![\w])", ("em",))):
            m = re.match(pat, rest, re.S)
            if m:
                inner = inline(m.group(1), footnotes, refs, frag_base, _in_link)
                for tag in reversed(tags):
                    inner = f"<{tag}>{inner}</{tag}>"
                out.append(inner)
                i += m.end(); break
        else:
            out.append(html.escape(s[i])); i += 1
    return "".join(out)


def _split_row(line):
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|") and not line.endswith("\\|"):
        line = line[:-1]
    cells, cur, code_run = [], [], 0
    i = 0
    while i < len(line):
        ch = line[i]
        if ch == "\\" and i + 1 < len(line) and line[i + 1] == "|" \
                and not code_run:
            cur.append("|"); i += 2; continue
        if ch == "`":
            # Track the opening run length: a pipe inside a
            # double-backtick span (``x|y``) is code, not a cell
            # split (toggling per backtick split it and the row
            # truncation then silently dropped the last cell).
            run = len(line[i:]) - len(line[i:].lstrip("`"))
            if code_run == 0:
                code_run = run
            elif run == code_run:
                code_run = 0
            cur.append("`" * run); i += run; continue
        if ch == "|" and not code_run:
            cells.append("".join(cur).strip()); cur = []
        else:
            cur.append(ch)
        i += 1
    cells.append("".join(cur).strip())
    return cells


def _is_table_sep(line):
    cells = _split_row(line)
    return bool(cells) and all(re.fullmatch(r":?-+:?", c) for c in cells)


def _align(cell):
    if cell.startswith(":") and cell.endswith(":"):
        return ' style="text-align:center"'
    if cell.endswith(":"):
        return ' style="text-align:right"'
    return ""


def _render_list(items, footnotes, refs=None, frag_base=""):
    """items: [(indent, ordered, start, text)] -> nested <ul>/<ol> HTML.

    A type change at one indent starts a sibling list (the old code
    merged - and 1. into one <ul>); a dedent to an unseen indent
    nests under the previous item instead of dropping items.
    """
    def render(pos, level):
        parts = []
        while pos < len(items) and items[pos][0] == level:
            ordered, start = items[pos][1], items[pos][2]
            tag = "ol" if ordered else "ul"
            start_attr = f' start="{start}"' if ordered and start != 1 else ""
            parts.append(f"<{tag}{start_attr}>")
            while (pos < len(items) and items[pos][0] == level
                   and items[pos][1] == ordered):
                text = items[pos][3]
                pos += 1
                task = re.match(r"\[([ xX])\]\s+(.*)$", text, re.S)
                prefix = ""
                if task:  # glyph, not <input>: feed readers strip inputs
                    done = task.group(1).lower() == "x"
                    # Glyph is decoration; the state word is the text
                    # (round14: glyph-only announced as ballot box).
                    prefix = ('<span aria-hidden="true">'
                              + ("☑" if done else "☐") + '</span> '
                              '<span class="sr-only">'
                              + ("Done:" if done else "Not done:")
                              + "</span> ")
                    text = task.group(2)
                nested = ""
                while pos < len(items) and items[pos][0] > level:
                    chunk, pos = render(pos, items[pos][0])
                    nested += chunk
                parts.append(
                    f"<li>{prefix}{inline(text, footnotes, refs, frag_base)}"
                    f"{nested}</li>")
            parts.append(f"</{tag}>")
        return "".join(parts), pos
    return render(0, items[0][0])[0]


_LIST_RE = re.compile(r"^(\s*)(?:([-*+])|(\d{1,9})[.)])\s+(.*\S)\s*$")


def _heading_plain(text):
    """Heading Markdown -> plain words for the permalink aria-label."""
    text = re.sub(r"<[^>]+>", "", text)
    return html.unescape(_plain_alt(text)).strip() or "section"


def md_to_html(md, frag_base="", id_prefix="", _state=None):
    """Markdown -> HTML. frag_base/id_prefix are for RSS content:
    anchors resolve to the article page, ids cannot collide across
    feed items. _state shares footnotes/refs/heading ids into
    blockquote recursion (refs there used to render literally).
    """
    own_state = _state is None
    if own_state:
        # Extract footnote + link-reference definitions first, but
        # never from inside a fenced code block.
        defs, refs, kept_lines = {}, {}, []
        lines = md.splitlines()
        i, fence = 0, None
        while i < len(lines):
            fm = re.match(r"^\s*(`{3,}|~{3,})", lines[i])
            if fm and fence is None:
                fence = fm.group(1)
            elif fm and fence and fm.group(1)[0] == fence[0] \
                    and len(fm.group(1)) >= len(fence):
                fence = None
            if fence is not None or fm:
                kept_lines.append(lines[i]); i += 1; continue
            m = re.match(r"\[\^([^\]]+)\]:\s*(.*)$", lines[i])
            if m:
                text = [m.group(2)]
                i += 1
                while i < len(lines) and re.match(r"^(?: {4}|\t)\S", lines[i]):
                    text.append(lines[i].strip()); i += 1
                defs.setdefault(m.group(1), " ".join(text).strip())
                continue
            m = re.match(r" {0,3}\[([^\]^][^\]]*)\]:\s*(\S.*)$", lines[i])
            if m:
                parsed = _parse_dest("(" + m.group(2).strip() + ")", 0)
                if parsed and re.match(
                        r"(?:[a-zA-Z][a-zA-Z0-9+.-]*:|/|#|\.)", parsed[0]):
                    refs.setdefault(_ref_label(m.group(1)),
                                    (parsed[0], parsed[1]))
                    i += 1; continue
            kept_lines.append(lines[i]); i += 1
        footnotes_obj = _Footnotes(defs, frag_base, id_prefix)
        # Reserve ids the page/footnotes already own (round24): a
        # "## Main" heading emitted id="main", duplicating
        # <main id="main"> and hijacking the skip link; "## fn-x"
        # duplicated the footnote <li>. Reserved unprefixed, which
        # also covers feeds (heading and footnote ids share the
        # same id_prefix there). heading_level tracks the outline
        # for the no-skip clamp below; the page H1 is level 1.
        reserved = {"main": True}
        for fid in defs:
            reserved[f"fn-{footnotes_obj.token(fid)}"] = True
            reserved[f"fnref-{footnotes_obj.token(fid)}"] = True
        _state = {"footnotes": footnotes_obj,
                  "defs": defs, "refs": refs, "heading_ids": reserved,
                  "regions": {}, "heading_level": 1,
                  "frag_base": frag_base, "id_prefix": id_prefix}
        lines = kept_lines
    else:
        lines = md.splitlines()
    footnotes, refs = _state["footnotes"], _state["refs"]
    heading_ids = _state["heading_ids"]
    out, para = [], []

    def inl(text):
        return inline(text, footnotes, refs, frag_base)

    def flush():
        if para:
            out.append("<p>" + inl("\n".join(para)) + "</p>")
            para.clear()

    def unique_hid(text):
        # Track USED ids, not per-slug counts (round20): headings
        # Foo / Foo 2 / Foo counted foo=2 on the third and emitted
        # id="foo-2" twice -- invalid HTML, ambiguous anchors.
        base = _norm(re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text))
        base = base.replace(" ", "-") or "section"
        # Repeated footnote refs get fnref-<token>-2, -3, ... ids
        # that cannot all be pre-reserved; keep headings out of
        # that namespace too.
        ref_suffix = re.compile(
            r"fnref-(?:"
            + "|".join(re.escape(footnotes.token(f))
                       for f in _state["defs"])
            + r")-\d+$") if _state["defs"] else None
        hid, n = base, 2
        while hid in heading_ids or (ref_suffix and ref_suffix.match(hid)):
            hid = f"{base}-{n}"; n += 1
        heading_ids[hid] = True
        return hid

    def permalink(text, hid):
        # h2/h3 (round28/36). Web: bare fragment. Feed: the
        # article URL + the UNPREFIXED fragment (the page anchor),
        # same rule as footnote hrefs; the feed copy's own id is
        # prefixed and is not the link target.
        href = f"{frag_base}#{hid}" if frag_base else f"#{hid}"
        label = html.escape(
            f"Permalink to section: {_heading_plain(text)}", quote=True)
        return (f' <a class="permalink" href="{html.escape(href, quote=True)}"'
                f' aria-label="{label}"><span aria-hidden="true">#</span></a>')

    def heading(text):
        _state["heading_level"] = 2
        hid = unique_hid(text)
        out.append(f'<h2 id="{id_prefix}{hid}">'
                   f'{inl(text)}{permalink(text, hid)}</h2>')

    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        stripped = line.strip()
        if not stripped:
            flush(); i += 1; continue
        m = re.match(r"^(`{3,}|~{3,})\s*(\S.*?)?\s*$", stripped)
        if m and not (m.group(1).startswith("`") and "`" in (m.group(2) or "")):
            flush()
            fence, info, code = m.group(1), m.group(2) or "", []
            lang = re.sub(r"[^\w+-]", "", info.split()[0]) if info.split() else ""
            i += 1
            while i < len(lines):
                cm = re.match(r"^\s*(`{3,}|~{3,})\s*$", lines[i])
                if cm and cm.group(1)[0] == fence[0] \
                        and len(cm.group(1)) >= len(fence):
                    break
                code.append(lines[i]); i += 1
            i += 1  # closing fence (or EOF)
            cls = f' class="language-{html.escape(lang, quote=True)}"' if lang else ""
            # pre scrolls horizontally; keyboard users need a tab stop
            # to scroll it (web only, same rule as .table-wrap below).
            # Numbered label (round14): repeated identical region
            # labels are indistinguishable in landmark navigation.
            regions = _state.setdefault("regions", {})
            regions["code"] = regions.get("code", 0) + 1
            pre_attrs = ("" if frag_base else
                         ' tabindex="0" role="region"'
                         f' aria-label="Code block {regions["code"]},'
                         ' scrollable horizontally"')
            out.append(f"<pre{pre_attrs}><code{cls}>"
                       f"{html.escape(chr(10).join(code))}</code></pre>")
            continue
        if ("|" in line and i + 1 < len(lines)
                and _is_table_sep(lines[i + 1])):
            # Caption groundwork (round46): a lone "Table: ..."
            # paragraph immediately before the header row (Pandoc
            # convention) is the author-written caption, rendered
            # as <caption> -- HTML requires it as <table>'s first
            # child. Never synthesized from the heading/prose:
            # that would invent editorial text, or duplicate a
            # heading that covers more than this table. A "Table:"
            # line inside a longer paragraph, or with no text after
            # the colon, stays prose -- visible, not silently eaten.
            caption = ""
            if len(para) == 1:
                cm = re.fullmatch(r"Table:\s+(.+)", para[0].strip())
                if cm:
                    caption = ("<caption>"
                               + inl(cm.group(1).strip())
                               + "</caption>")
                    para.clear()
            flush()
            header, seps = _split_row(line), _split_row(lines[i + 1])
            i += 2
            rows = []
            while i < len(lines) and "|" in lines[i] and lines[i].strip():
                rows.append(_split_row(lines[i])); i += 1
            width = len(header)
            # Empty header cell = plain <td> (round24, same rule as
            # round20's empty row header): <th scope="col"></th>
            # announces a blank column header for every cell below.
            th = "".join(
                f'<th scope="col"{_align(seps[k] if k < len(seps) else "")}>'
                f"{inl(c)}</th>" if c.strip() else
                f'<td{_align(seps[k] if k < len(seps) else "")}></td>'
                for k, c in enumerate(header))
            trs = []
            for row in rows:
                row = (row + [""] * width)[:width]
                cells = []
                for k, c in enumerate(row):
                    align = _align(seps[k] if k < len(seps) else "")
                    # First column is the row header for screen
                    # readers -- unless it is empty (round20: an
                    # empty <th scope="row"> announces a blank header
                    # for the whole row; a plain cell is honest).
                    is_row_head = k == 0 and bool(c.strip())
                    tag = 'th scope="row"' if is_row_head else "td"
                    close = "th" if is_row_head else "td"
                    cells.append(f"<{tag}{align}>{inl(c)}</{close}>")
                trs.append("<tr>" + "".join(cells) + "</tr>")
            # Scrollable region must be keyboard-focusable (web only;
            # feed readers strip tabindex/role anyway). Only >=4-col
            # tables get the min-width that can overflow (CSS :has
            # rule); narrower ones wrap, so no tab stop/landmark.
            if frag_base or width < 4:
                wrap = '<div class="table-wrap">'
            else:
                regions = _state.setdefault("regions", {})
                regions["table"] = regions.get("table", 0) + 1
                wrap = ('<div class="table-wrap" tabindex="0" '
                        'role="region" '
                        f'aria-label="Table {regions["table"]}, '
                        'scrollable horizontally">')
            out.append(wrap + "<table>" + caption + "<thead><tr>" + th +
                       "</tr></thead><tbody>" + "".join(trs) +
                       "</tbody></table></div>")
            continue
        m = re.match(r"(#{1,6})\s+(.*?)\s*$", stripped)
        if m:
            flush()
            # Body H1 demoted (page owns the H1) and the outline
            # never skips a level (round24): a first heading of
            # #### shipped as <h4> directly under the article <h1>,
            # and ## -> #### skipped h3 -- heading navigation
            # announced phantom nesting. Clamp to one deeper than
            # the previous heading; shallower jumps stay as written.
            # Shared _state, so blockquote headings count in
            # document order like any other.
            lvl = min(max(2, len(m.group(1))),
                      _state.get("heading_level", 1) + 1)
            _state["heading_level"] = lvl
            text = re.sub(r"\s+#+\s*$", "", m.group(2))  # closing hashes
            hid = unique_hid(text)
            # h3 subsections get the same discoverable permalink
            # as h2 (round36; ids were already emitted, so existing
            # #fragment links keep working). lvl is the CLAMPED
            # level, so a #### clamped to h3 is anchored too.
            # h4+ stay anchorless: deeper nesting is rare and each
            # anchor is a keyboard tab stop. Same .permalink class
            # as h2 -- inline, .8em, print-hidden, no layout shift
            # beyond the # itself.
            anchor = permalink(text, hid) if lvl in (2, 3) else ""
            out.append(f'<h{lvl} id="{id_prefix}{hid}">'
                       f'{inl(text)}{anchor}</h{lvl}>')
            i += 1; continue
        if para and re.fullmatch(r"=+", stripped):
            heading(" ".join(para)); para.clear(); i += 1; continue
        if para and re.fullmatch(r"-+", stripped):
            heading(" ".join(para)); para.clear(); i += 1; continue
        if re.fullmatch(r"(-{3,}|\*{3,}|_{3,})", stripped):
            flush(); out.append("<hr>"); i += 1; continue
        if stripped.startswith(">"):
            flush(); quote = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                quote.append(re.sub(r"^\s*>\s?", "", lines[i])); i += 1
            out.append("<blockquote>" + md_to_html(
                chr(10).join(quote), frag_base, id_prefix, _state)
                + "</blockquote>")
            continue
        if _LIST_RE.match(line):
            flush(); items = []
            while i < len(lines):
                lm = _LIST_RE.match(lines[i])
                if lm:
                    items.append((len(lm.group(1).expandtabs(2)),
                                  bool(lm.group(3)),
                                  int(lm.group(3) or 1), lm.group(4)))
                    i += 1
                elif items and re.match(r"^\s{2,}\S", lines[i]) and lines[i].strip():
                    ind, ordered, start, text = items[-1]
                    items[-1] = (ind, ordered, start, text + " " + lines[i].strip())
                    i += 1
                elif items and not lines[i].strip():
                    # Loose list: blank line(s) then another item.
                    j = i
                    while j < len(lines) and not lines[j].strip():
                        j += 1
                    if j < len(lines) and _LIST_RE.match(lines[j]):
                        i = j
                    else:
                        break
                else:
                    break
            out.append(_render_list(items, footnotes, refs, frag_base))
            continue
        hard = "  " if re.search(r" {2,}$", lines[i]) else ""
        para.append(stripped + hard); i += 1
    flush()
    if own_state:
        section = _footnote_section(_state)
        if section:
            out.append(section)
    return "\n".join(out)


def _footnote_section(state):
    footnotes, defs = state["footnotes"], state["defs"]
    if not footnotes.order:
        return ""
    lis = "".join(
        f'<li id="fn-{state["id_prefix"]}'
        f'{html.escape(footnotes.token(fid), quote=True)}">'
        f"{inline(defs[fid], footnotes, state['refs'], state['frag_base'])} "
        f'<a href="{state["frag_base"]}#fnref-'
        f'{html.escape(footnotes.token(fid), quote=True)}" '
        f'aria-label="Back to footnote {i} reference">'
        f'<span aria-hidden="true">↩</span></a></li>'
        for i, fid in enumerate(footnotes.order, 1))
    # sr-only heading (round20): the section had no heading at all,
    # so heading navigation jumped from the last H2 straight past
    # the notes. In feeds .sr-only has no stylesheet and the word
    # shows as a heading there -- also fine.
    return (f'<section class="footnotes"><hr>'
            f'<h2 class="sr-only">Footnotes</h2><ol>{lis}</ol></section>')


# --------------------------------------------------------------- pages

def _feed_links(feed="rss.xml"):
    """Autodiscovery links, the page's own feed FIRST (round14).

    Browsers/readers offer the first alternate feed, so a lane or
    article page listing rss.xml first subscribed readers to the
    main feed even though its nav RSS link points at the lane feed.
    """
    entries = [(f"{BASE}/rss.xml", SITE, "rss.xml")]
    entries += [(f"{BASE}/feeds/{lane}.xml", f"{SITE} — {name}",
                 f"feeds/{lane}.xml")
                for lane, (_, name, _, _) in LANES.items()]
    entries.sort(key=lambda e: e[2] != feed)  # stable: own feed first
    return "\n".join(
        f'<link rel="alternate" type="application/rss+xml" '
        f'title="{html.escape(title, quote=True)}" href="{href}">'
        for href, title, _ in entries)


# Inline SVG favicon (round14: no icon at all meant every browser
# 404'd /favicon.ico). Data URI keeps dist self-contained; cobalt
# matches the link accent. Spaces are %20 -- a raw space in a data
# URI href is not a valid URL character.
FAVICON = (
    '<link rel="icon" type="image/svg+xml" href="data:image/svg+xml,'
    "%3Csvg%20xmlns='http://www.w3.org/2000/svg'%20viewBox='0%200%2064%2064'%3E"
    "%3Crect%20width='64'%20height='64'%20fill='%231e40d8'/%3E"
    "%3Ctext%20x='32'%20y='45'%20font-family='Georgia,serif'%20"
    "font-size='40'%20fill='white'%20text-anchor='middle'%3EA%3C/text%3E"
    '%3C/svg%3E">')


def lane_css():
    return "".join(f".lane-{k}{{--accent:light-dark({c},{d})}}"
                   for k, (_, _, c, d) in LANES.items())


def css_href():
    digest = hashlib.sha256((CSS + lane_css()).encode()).hexdigest()[:10]
    root = "" if urlparse(BASE).path in ("", "/") else BASE
    return f"{root}/assets/site-{digest}.css", digest


# No-flash theme restore (head, before CSS paints) + toggle wiring.
# Stored choice wins; absent = OS preference via color-scheme.
_THEME_HEAD = ("<script>try{var t=localStorage.getItem('agent-brief-theme');"
               "if(t==='light'||t==='dark')"
               "document.documentElement.dataset.theme=t}catch(e){}</script>")
_THEME_BODY = """<script>(function(){var b=document.querySelector('.theme-toggle');
if(!b)return;var root=document.documentElement;
function dark(){return root.dataset.theme?root.dataset.theme==='dark':
matchMedia('(prefers-color-scheme:dark)').matches}
function sync(){/* theme-color metas key off the OS scheme only
(round20): after a manual toggle the browser chrome kept the OS
colour against the opposite page. Pin both metas to the page. */
document.querySelectorAll('meta[name="theme-color"]')
.forEach(function(m){m.setAttribute('content',
root.dataset.theme?(dark()?'#141210':'#faf9f6'):
(m.media.indexOf('dark')>-1?'#141210':'#faf9f6'))})}
b.addEventListener('click',function(){var t=dark()?'light':'dark';
root.dataset.theme=t;try{localStorage.setItem('agent-brief-theme',t)}catch(e){}
sync()});sync()})()</script>"""


def page(title, body, accent="#7c3aed", feed="rss.xml", canonical=None,
         description="", og_type="website", author="", published="",
         site_h1=False, extra_meta="", accent_dark="#a78bfa", current="",
         current_exact=True, modified="", section="", tags=()):
    def cur(key, exact=True):
        if current != key:
            return ""
        return ' aria-current="page"' if exact else ' aria-current="true"'
    nav = "".join(f'<a href="{BASE}/lanes/{k}"{cur(k, current_exact)}>'
                  f'{LANE_SHORT[k]}</a>' for k in LANES)
    nav += (f'<a href="{BASE}/archive"{cur("archive")}>Archive</a>'
            f'<a href="{BASE}/{feed}">RSS</a>')
    theme_btn = (
            # Label-in-name (round20): aria-label="Toggle dark
            # mode" did not contain the visible "Light", and
            # aria-pressed + a changing action label double-encoded
            # state. The accessible name is now the visible action
            # with an sr-only prefix ("Theme: switch to Dark");
            # the display:none span is excluded from the name.
            '<button type="button" class="theme-toggle">'
            '<span class="sr-only">Theme: switch to </span>'
            '<span class="to-dark">Dark</span>'
            '<span class="to-light">Light</span></button>')
    # canonical="" omits canonical + og:url (round20: the 404 page
    # declared itself canonical while also noindex -- contradictory
    # signals, and every missing URL would canonicalize to /404.html).
    if canonical is None:
        canonical = f"{BASE}/"
    desc = description or TAGLINE
    site_tag = "h1" if site_h1 else "p"
    site_cls = "" if site_h1 else ' class="site-title"'
    meta = [
        f'<meta name="description" content="{html.escape(desc, quote=True)}">',
    ]
    if canonical:
        meta.append(f'<link rel="canonical" '
                    f'href="{html.escape(canonical, quote=True)}">')
    meta += [
        f'<meta property="og:title" content="{html.escape(title, quote=True)}">',
        f'<meta property="og:description" content="{html.escape(desc, quote=True)}">',
        f'<meta property="og:type" content="{og_type}">',
        f'<meta property="og:locale" content="{OG_LOCALE}">',
    ]
    if canonical:
        meta.append(f'<meta property="og:url" '
                    f'content="{html.escape(canonical, quote=True)}">')
        # og:image (round28): generated og.png, BASE-relative like
        # every other absolute URL here. Canonical pages only --
        # the noindex 404 (canonical="") gets none, as with og:url.
        meta += [
            f'<meta property="og:image" content="{BASE}/og.png">',
            f'<meta property="og:image:width" content="{OG_WIDTH}">',
            f'<meta property="og:image:height" content="{OG_HEIGHT}">',
            '<meta property="og:image:type" content="image/png">',
            f'<meta property="og:image:alt" content="{SITE}">',
            # twitter:image (round33): summary_large_image below
            # otherwise relies on X falling back to og:image;
            # name the same BASE-relative image explicitly.
            f'<meta name="twitter:image" content="{BASE}/og.png">',
            f'<meta name="twitter:image:alt" content="{SITE}">',
        ]
    meta += [
        f'<meta property="og:site_name" content="{SITE}">',
        # Large card only where an image actually ships (above).
        '<meta name="twitter:card" content="'
        + ("summary_large_image" if canonical else "summary") + '">',
        # twitter:title/description (round43): the card otherwise
        # relies on X falling back to og:title/og:description
        # (same gap twitter:image closed in round33); mirror og
        # exactly. No twitter:site/creator -- no handle is known,
        # and inventing one would misattribute the card.
        f'<meta name="twitter:title" '
        f'content="{html.escape(title, quote=True)}">',
        f'<meta name="twitter:description" '
        f'content="{html.escape(desc, quote=True)}">',
    ]
    if author:
        meta.append(f'<meta name="author" content="{html.escape(author, quote=True)}">')
    if published:
        meta.append(f'<meta property="article:published_time" content="{published}">')
    if modified:
        meta.append(f'<meta property="article:modified_time" content="{modified}">')
    if section:
        meta.append('<meta property="article:section" '
                    f'content="{html.escape(section, quote=True)}">')
    for tag in tags:
        meta.append('<meta property="article:tag" '
                    f'content="{html.escape(str(tag), quote=True)}">')
    if extra_meta:
        meta.append(extra_meta)
    # Print: suppress the round14 URL expansion for internal links
    # (round20) -- a cross-link to another brief printed the full
    # provisional-base URL after its title. Same specificity as the
    # CSS rule, later in the sheet, so it wins. BASE is validated
    # whitespace/query-free; escape it for a CSS string regardless.
    base_css = BASE.replace("\\", "\\\\").replace('"', '\\"')
    print_internal = (f'@media print{{main article.prose '
                      f'a[href^="{base_css}/"]::after{{content:none}}}}')
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" media="(prefers-color-scheme:light)" content="#faf9f6">
<meta name="theme-color" media="(prefers-color-scheme:dark)" content="#141210">
{_THEME_HEAD}<noscript><style>.theme-toggle{{display:none}}</style></noscript>
<title>{html.escape(title)} · {SITE}</title>
{chr(10).join(meta)}
{FAVICON}
{_feed_links(feed)}
<link rel="stylesheet" href="{css_href()[0]}">
<style>:root{{--accent:light-dark({accent},{accent_dark})}}{print_internal}</style>
<script type="speculationrules">{{"prerender":[{{"where":{{"href_matches":"/articles/*"}},"eagerness":"moderate"}}]}}</script>
</head><body>
<a class="skip-link" href="#main">Skip to content</a>
<header class="site"><div class="masthead">
<{site_tag}{site_cls}><a href="{BASE}/"><span class="mark" aria-hidden="true">A</span>{SITE}</a></{site_tag}>
<nav class="lanes" aria-label="Site">{nav}</nav>{theme_btn}</div></header>
<main id="main" tabindex="-1">{body}</main>
<footer><div class="foot"><span>{SITE} — {TAGLINE}</span>
<span><a href="{BASE}/archive">Archive</a> · <a href="{BASE}/rss.xml">RSS</a></span></div></footer>
{_THEME_BODY}
</body></html>"""


def chips(a):
    out = []
    for k in ("try", "watch", "skip"):
        n = _scalar(a.get(k, 0))
        if k != "skip" and n in ("0", ""):
            continue
        out.append(f'<span class="chip {k}">{k} {html.escape(n)}</span>')
    return "".join(out)


def _fmt_date(iso):
    d = datetime.date.fromisoformat(str(iso))
    return d.strftime("%a %-d %b %Y")


def _rel_date(iso):
    d = datetime.date.fromisoformat(str(iso))
    today = datetime.datetime.now(DUBAI).date()
    if d == today:
        return "Today"
    if d == today - datetime.timedelta(days=1):
        return "Yesterday"
    return d.strftime("%A %-d %B")


def _tags(a):
    tags = a.get("tags") or []
    return [str(t) for t in tags] if isinstance(tags, list) else [str(tags)]


def _passthrough_meta(a):
    return "\n".join(
        f'<meta name="brief:{k}" content="{html.escape(_scalar(a[k]), quote=True)}">'
        for k in PASSTHROUGH if _scalar(a.get(k) or ""))


def _article_json_ld(a, section, tags, upd):
    """schema.org Article JSON-LD for an article page (round42).

    og/twitter/article:* metas shipped, but no structured data, so
    search/aggregator parsers had to scrape the visible page and
    could pick the site title or a card heading over the article.
    Every field mirrors an existing canonical/og/article:* value
    (url = canonical = RSS GUID, datePublished = pubDate slot,
    image = og:image); nothing new is asserted. <>& are unicode-
    escaped so a title/description containing </script> cannot
    break out of the script element; verify() json.loads it back.
    """
    url = article_url(a)
    data = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": str(a["title"]).strip(),
        "description": item_description(a),
        "url": url,
        "mainEntityOfPage": {"@type": "WebPage", "@id": url},
        "image": f"{BASE}/og.png",
        "datePublished": pub_datetime(a).isoformat(),
        "inLanguage": "en",
        "articleSection": section,
        "isPartOf": {"@type": "WebSite", "name": SITE,
                     "url": f"{BASE}/"},
    }
    if upd:
        data["dateModified"] = upd.isoformat()
    author = _scalar(a.get("author") or "")
    if author:
        data["author"] = {"@type": "Person", "name": author}
    if tags:
        data["keywords"] = ", ".join(tags)
    payload = (json.dumps(data, ensure_ascii=False, sort_keys=True)
               .replace("<", "\\u003c").replace(">", "\\u003e")
               .replace("&", "\\u0026"))
    return f'<script type="application/ld+json">{payload}</script>'


def card(a, heading=3, lead=False):
    emoji, name, color, _dark = LANES[a["lane"]]
    dek = _scalar(a.get("dek") or "")
    dek_html = f"<p>{html.escape(dek)}</p>" if dek else ""
    cls = "card lead" if lead else "card"
    return f"""<article class="{cls} lane-{a['lane']}"><div class="meta">
<span class="lane-name">{LANE_SHORT[a['lane']]}</span>
<time datetime="{a['date']}">{_fmt_date(a['date'])}</time></div>
<h{heading}><a class="card-link" href="{article_url(a)}">{html.escape(str(a['title']))}</a></h{heading}>
{dek_html}<div class="chips">{chips(a)}</div></article>"""


# ----------------------------------------------------------------- RSS

def cdata(text):
    """CDATA-wrap, escaping any embedded ]]> terminator."""
    return ("<![CDATA[" + xml_clean(text).replace("]]>", "]]]]><![CDATA[>")
            + "]]>")


def _scalar(value):
    """Passthrough frontmatter as text: lists join, never "['daily']"."""
    if isinstance(value, (list, tuple)):
        return ", ".join(str(v).strip() for v in value if str(v).strip())
    return str(value).strip()


def item_description(a):
    """description, else dek, else an excerpt -- never an empty element."""
    for key in ("description", "dek"):
        text = _scalar(a.get(key) or "")
        if text:
            return text
    body = clean_body(a.get("body", ""), str(a.get("title", "")),
                      a.get("lane", ""))
    for line in body.splitlines():
        if line.strip().startswith("|"):
            continue  # table row/separator makes a pipe-soup excerpt
        line = line.strip().lstrip("#>-* ").strip()
        line = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", line)
        line = re.sub(r"[*_`]", "", line).strip()
        if len(line) >= 20:
            return line[:237].rstrip() + ("…" if len(line) > 240 else "")
    return TAGLINE


def pub_datetime(a):
    d = datetime.date.fromisoformat(str(a["date"]))
    secs = int(hashlib.sha256(str(a["slug"]).encode()).hexdigest()[:4], 16) % 60
    return datetime.datetime(d.year, d.month, d.day, 8,
                             31 + LANE_ORDER[a["lane"]], secs, tzinfo=DUBAI)


def updated_datetime(a):
    """Correction timestamp from frontmatter `updated:`, else None.

    The lint schema allows `updated` on correction but build.py
    ignored it entirely (round14): no article:modified_time, no
    atom:updated, nothing visible -- a corrected article was
    indistinguishable from the original in page and feed. Same
    deterministic 08:31-slot scheme as pub_datetime. An invalid or
    pre-publication value is ignored, never fatal.
    """
    raw = str(a.get("updated") or "").strip()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
        return None
    try:
        d = datetime.date.fromisoformat(raw)
    except ValueError:
        return None
    if raw <= str(a.get("date") or ""):
        return None
    return pub_datetime({**a, "date": d.isoformat()})


def rss(articles, title, channel_link, feed_url, desc, cap):
    """channel_link (human page) is split from feed_url (atom:self).

    Items are strictly pubDate-descending and the cap is applied after
    that sort, so a cap cutting mid-day keeps the newest lanes (page
    order is lane order, which made same-day feeds oldest-first).
    """
    selected = sorted(articles,
                      key=lambda a: (pub_datetime(a), str(a["slug"])),
                      reverse=True)[:cap]
    items = []
    for a in selected:
        url = article_url(a)
        cats = []
        for c in [LANES[a["lane"]][1]] + _tags(a):
            c = str(c).strip()
            if c and c not in cats:
                cats.append(c)
        cat_xml = "".join(f"<category>{_x(c)}</category>" for c in cats)
        # domain names the taxonomy; the profile expects a URI, not a
        # bare word like domain="scale".
        cat_xml += "".join(
            f'<category domain="{_x(BASE + "/taxonomy/" + k)}">'
            f"{_x(_scalar(a[k]))}</category>"
            for k in PASSTHROUGH if _scalar(a.get(k) or ""))
        creator = (f"<dc:creator>{_x(_scalar(a['author']))}</dc:creator>"
                   if _scalar(a.get("author") or "") else "")
        upd = updated_datetime(a)
        atom_updated = (f"<atom:updated>{upd.isoformat()}</atom:updated>"
                        if upd else "")
        body_html = md_to_html(
            clean_body(a["body"], str(a["title"]), a["lane"]),
            frag_base=url, id_prefix=f"{a['slug']}-")
        items.append(f"""<item><title>{_x(str(a['title']).strip())}</title><link>{_x(url)}</link>
<guid isPermaLink="true">{_x(url)}.html</guid><pubDate>{format_datetime(pub_datetime(a))}</pubDate>{atom_updated}
{creator}{cat_xml}
<description>{_x(item_description(a))}</description>
<content:encoded>{cdata(body_html)}</content:encoded></item>""")
    last_build = ""
    if selected:
        last_build = (f"<lastBuildDate>"
                      f"{format_datetime(pub_datetime(selected[0]))}"
                      f"</lastBuildDate>")
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/"
xmlns:dc="http://purl.org/dc/elements/1.1/"
xmlns:atom="http://www.w3.org/2005/Atom"><channel>
<title>{_x(title)}</title><link>{_x(channel_link)}</link><description>{_x(desc)}</description>
<language>en</language><generator>ai-briefs build.py</generator>
<atom:link href="{_x(feed_url)}" rel="self" type="application/rss+xml"/>
{last_build}{''.join(items)}</channel></rss>"""

# ------------------------------------------------------------ validation

def load_linter():
    p = ROOT.parent / "tools" / "article_lint.py"
    if not p.exists():
        print(f"lint gate: {p} not found, building without gate")
        return None
    return _load_module("article_lint", p)


def gated_articles():
    mode = os.environ.get("BLOG_LINT", "enforce").lower()
    cutover = os.environ.get("BLOG_LINT_CUTOVER", "2026-12-18")
    today = os.environ.get("BLOG_TODAY") or datetime.datetime.now(DUBAI).date().isoformat()
    linter = load_linter() if mode != "off" else None
    kept, excluded, flagged = [], [], []
    seen_slugs, seen_bodies = {}, {}
    source_hashes = {}  # filename -> sha256, every source incl. excluded
    for p in sorted(CONTENT.glob("*.md")):
        # Hash BEFORE parsing: if the file changes mid-build the
        # manifest holds the older hash, so dist_smoke flags stale
        # (fail-safe) instead of blessing bytes never rendered.
        source_hash = hashlib.sha256(p.read_bytes()).hexdigest()
        if p.name != "README.md":  # dist_smoke ground truth skips it
            source_hashes[p.name] = source_hash
        meta, body = frontmatter.parse_file(p)
        a = {k: (xml_clean(v) if isinstance(v, str) else v)
             for k, v in meta.items()}
        if isinstance(a.get("tags"), list):
            a["tags"] = [xml_clean(str(t)).strip() for t in a["tags"]
                         if str(t).strip()]
        a["title"] = _scalar(a.get("title") or "")
        a["body"] = xml_clean(body)
        a["source"] = p.name
        a["source_sha256"] = source_hash
        if not a.get("title") or not a.get("date") or a.get("lane") not in LANES:
            excluded.append((p.name, ["missing title/date or unknown lane "
                                      f"'{a.get('lane')}'"]))
            continue
        # Strict YYYY-MM-DD: fromisoformat alone accepts 20261217,
        # which would ship an invalid <time datetime="20261217">.
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(a["date"])):
            excluded.append((p.name, [f"invalid date '{a['date']}' "
                                      f"(want YYYY-MM-DD)"])); continue
        try:
            datetime.date.fromisoformat(str(a["date"]))
        except ValueError:
            excluded.append((p.name, [f"invalid date '{a['date']}'"])); continue
        if str(a["date"]) > today:
            excluded.append((p.name, [f"future date {a['date']} (today {today} Asia/Dubai)"]))
            continue
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", str(a["slug"])):
            excluded.append((p.name, [f"invalid slug '{a['slug']}'"])); continue
        if a["slug"] in seen_slugs:
            excluded.append((p.name, [f"duplicate slug '{a['slug']}' "
                                      f"(also {seen_slugs[a['slug']]})"])); continue
        body_hash = hashlib.sha256(
            re.sub(r"\s+", " ", clean_body(body, str(a["title"]), a["lane"])).strip()
            .encode()).hexdigest()
        if body_hash in seen_bodies:
            excluded.append((p.name, [f"duplicate body (also {seen_bodies[body_hash]})"]))
            continue
        seen_slugs[a["slug"]], seen_bodies[body_hash] = p.name, p.name
        if linter:
            issues = linter.lint_text(p.read_text(encoding="utf-8"), p.stem)
            errors = [m for lvl, m in issues if lvl == "error"]
            warns = sum(lvl == "warn" for lvl, _ in issues)
            if errors and mode == "enforce" and str(a["date"]) >= cutover:
                excluded.append((p.name, errors)); continue
            if errors or warns:
                flagged.append((p.name, errors, warns, str(a["date"]) < cutover))
        kept.append(a)
    for name, errors, warns, grandfathered in flagged:
        tag = "grandfathered pre-cutover, built" if grandfathered else "built"
        print(f"lint FLAG {name} ({tag}): {len(errors)} errors, {warns} warnings")
        for e in errors:
            print(f"  ERROR {e}")
    for name, errors in excluded:
        print(f"EXCLUDED {name}: not in dist/feeds")
        for e in errors:
            print(f"  ERROR {e}")
    kept.sort(key=lambda a: (LANE_ORDER[a["lane"]], str(a["slug"])))
    kept.sort(key=lambda a: str(a["date"]), reverse=True)  # stable: lane, slug
    return kept, excluded, source_hashes

# ---------------------------------------------------------------- build

MANIFEST_NAME = ".build-manifest.json"


def _sha256_file(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def build_manifest(articles, source_hashes=None):
    """Deterministic freshness manifest for dist/ (see module docstring).

    `sources` covers every content file (excluded ones too: fixing an
    excluded article must flag the dist stale), `articles` is the
    slug -> source-hash map for what actually shipped. No timestamps:
    same inputs, byte-identical manifest, like the rest of dist.
    """
    if source_hashes is None:
        source_hashes = {a["source"]: a["source_sha256"] for a in articles
                         if a.get("source") and a.get("source_sha256")}
    manifest = {
        "version": 1,
        "build_py_sha256": _sha256_file(pathlib.Path(__file__)),
        "sources": dict(sorted(source_hashes.items())),
        "articles": {str(a["slug"]): a["source_sha256"] for a in articles
                     if a.get("source_sha256")},
    }
    fm = ROOT.parent / "tools" / "frontmatter.py"
    if fm.is_file():  # parser changes re-render every article too
        manifest["frontmatter_py_sha256"] = _sha256_file(fm)
    return manifest


def _toc(body_html):
    heads = re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', body_html, re.S)
    items = []
    for hid, inner in heads:
        text = re.sub(r'<a class="permalink".*?</a>', "", inner)
        text = html.unescape(re.sub(r"<[^>]+>", "", text)).strip()
        if text:
            items.append(f'<li><a href="#{hid}">{html.escape(text)}</a></li>')
    if len(items) < 2:
        return ""
    return ('<nav class="toc" aria-label="Contents"><details open>'
            "<summary>Contents</summary><ol>" + "".join(items)
            + "</ol></details></nav>")


def _day_groups(arts, heading=2, lead_first=False):
    """Cards grouped by date, newest first (articles pre-sorted)."""
    out, i = [], 0
    while i < len(arts):
        date = str(arts[i]["date"])
        group = [a for a in arts if str(a["date"]) == date]
        i += len(group)
        cards = "".join(card(a, heading + 1, lead=lead_first and not out)
                        for a in group)
        out.append(
            f'<section class="day"><h{heading}>{_rel_date(date)}'
            f'<span class="count">{_fmt_date(date)} · {len(group)} brief'
            f'{"s" if len(group) != 1 else ""}</span></h{heading}>'
            f'<div class="grid{" today" if lead_first and len(out) == 0 else ""}">'
            f"{cards}</div></section>")
    return "".join(out)


def _headers():
    return """\
/assets/*
  Cache-Control: public, max-age=31536000, immutable
/og.png
  Cache-Control: public, max-age=86400
/favicon.ico
  Cache-Control: public, max-age=86400
/rss.xml
  Cache-Control: public, max-age=300, stale-while-revalidate=3600
/feeds/*
  Cache-Control: public, max-age=300, stale-while-revalidate=3600
/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
"""


def favicon_ico():
    """64x64 ICO wrapping a PNG (cobalt square, white A) so clients
    that request /favicon.ico get 200, not a 14 KB 404 page."""
    size, cobalt, white = 64, (30, 64, 216), (255, 255, 255)
    px = bytearray(bytes(cobalt) * size * size)
    glyph = (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#")
    cell = 7
    for gy, row in enumerate(glyph):
        for gx, ch in enumerate(row):
            if ch == "#":
                for y in range(8 + gy * cell, 8 + (gy + 1) * cell):
                    start = (y * size + 15 + gx * cell) * 3
                    px[start:start + cell * 3] = bytes(white) * cell
    raw = b"".join(b"\x00" + bytes(px[y * size * 3:(y + 1) * size * 3])
                   for y in range(size))

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", binascii.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    return (struct.pack("<HHH", 0, 1, 1)
            + struct.pack("<BBBBHHII", size, size, 0, 0, 1, 32,
                          len(png), 6 + 16) + png)


def build_into(out, articles, source_hashes=None):
    (out / "articles").mkdir(parents=True)
    (out / "lanes").mkdir()
    (out / "feeds").mkdir()
    (out / "assets").mkdir()
    href, digest = css_href()
    css_text = re.sub(r"/\*.*?\*/", "", CSS, flags=re.S) + lane_css()
    (out / "assets" / f"site-{digest}.css").write_text(
        css_text, encoding="utf-8")
    (out / "_headers").write_text(_headers(), encoding="utf-8")
    (out / "favicon.ico").write_bytes(favicon_ico())
    for idx, a in enumerate(articles):
        emoji, name, color, dark = LANES[a["lane"]]
        author = (f' · by {html.escape(_scalar(a["author"]))}'
                  if _scalar(a.get("author") or "") else "")
        tags = _tags(a)
        tags_html = (f'<p class="tags">Tagged: {html.escape(", ".join(tags))}</p>'
                     if tags else "")
        upd = updated_datetime(a)
        updated_html = (f' · updated <time datetime="{upd.date().isoformat()}">'
                        f"{_fmt_date(upd.date().isoformat())}</time>"
                        if upd else "")
        dek = _scalar(a.get("dek") or "")
        dek_html = f'<p class="dek">{html.escape(dek)}</p>' if dek else ""
        words = len(re.findall(r"\S+", a["body"]))
        read_min = max(1, round(words / 220))
        body_html = md_to_html(clean_body(a["body"], str(a["title"]),
                                          a["lane"]))
        # Prev = newer, next = older (articles sorted newest first).
        pager = ""
        links = []
        if idx > 0:
            n = articles[idx - 1]
            links.append(f'<a href="{article_url(n)}"><span class="dir">'
                         f'Newer brief</span><span class="t">'
                         f'{html.escape(str(n["title"]))}</span></a>')
        if idx + 1 < len(articles):
            n = articles[idx + 1]
            links.append(f'<a href="{article_url(n)}"><span class="dir">'
                         f'Older brief</span><span class="t">'
                         f'{html.escape(str(n["title"]))}</span></a>')
        if links:
            pager = f'<nav class="pager" aria-label="More briefs">{"".join(links)}</nav>'
        more_arts = [x for x in articles
                     if x["lane"] == a["lane"] and x is not a][:3]
        more = ""
        if more_arts:
            more = (f'<section class="more"><h2>More in '
                    f'{LANE_SHORT[a["lane"]]}</h2><div class="grid">'
                    + "".join(card(x, 3) for x in more_arts)
                    + "</div></section>")
        body = f"""<div class="article-layout">{_toc(body_html)}
<article class="prose lane-{a['lane']}"><div class="meta">
<span class="lane-name">{name}</span>
<time datetime="{a['date']}">{_fmt_date(a['date'])}</time>
<span>{read_min} min read</span>{updated_html}{author}</div>
<h1>{html.escape(str(a['title']))}</h1>
{dek_html}<div class="verdicts">{chips(a)}</div>
{body_html}
{tags_html}{pager}</article></div>{more}"""
        (out / "articles" / f"{a['slug']}.html").write_text(page(
            str(a["title"]), body, color, f"feeds/{a['lane']}.xml",
            canonical=article_url(a), accent_dark=dark,
            description=item_description(a),
            og_type="article", author=_scalar(a.get("author") or ""),
            published=pub_datetime(a).isoformat(),
            modified=upd.isoformat() if upd else "",
            section=name, tags=tags,
            extra_meta="\n".join(x for x in (
                _passthrough_meta(a),
                _article_json_ld(a, name, tags, upd)) if x),
            current=a["lane"], current_exact=False),
            encoding="utf-8")
    for lane, (emoji, name, color, dark) in LANES.items():
        lane_arts = [a for a in articles if a["lane"] == lane]
        lane_body = (f'<h1>{name}</h1><p class="page-dek">'
                     f'{len(lane_arts)} briefs, newest first. '
                     f'<a href="{BASE}/feeds/{lane}.xml">RSS for this lane</a></p>'
                     + (_day_groups(lane_arts, heading=2)
                        or "<p>No articles yet.</p>"))
        (out / "lanes" / f"{lane}.html").write_text(page(
            name, lane_body, color, f"feeds/{lane}.xml",
            canonical=f"{BASE}/lanes/{lane}",
            accent_dark=dark, current=lane,
            description=f"{name} briefs from {SITE}."), encoding="utf-8")
        (out / "feeds" / f"{lane}.xml").write_text(rss(
            lane_arts, f"{SITE} — {name}", f"{BASE}/lanes/{lane}",
            f"{BASE}/feeds/{lane}.xml", f"{name} briefs from {SITE}.",
            LANE_FEED_CAP), encoding="utf-8")
    if articles:
        latest = str(articles[0]["date"])
        today_arts = [a for a in articles if str(a["date"]) == latest]
        earlier = [a for a in articles if str(a["date"]) != latest]
        tries = sum(int(_scalar(a.get("try", 0)) or 0) for a in today_arts)
        hero = f"""<section class="hero"><p class="kicker">
{_fmt_date(latest)} · {len(today_arts)} briefs · {tries} to try</p>
<h1>{_rel_date(latest)}&rsquo;s briefs</h1>
<p class="tagline">{TAGLINE} Verdicts first, evidence attached,
nothing padded.</p></section>
<div class="grid today">{"".join(card(a, 2, lead=True) for a in today_arts)}</div>
{_day_groups(earlier[:12], heading=2)}
<p class="page-dek"><a href="{BASE}/archive">All briefs in the archive</a></p>"""
    else:
        hero = "<h1>Latest</h1><p>No articles yet.</p>"
    (out / "index.html").write_text(page(
        "Latest", hero, canonical=f"{BASE}/"),
        encoding="utf-8")
    (out / "archive.html").write_text(page(
        "Archive", "<h1>Archive</h1>"
        f'<p class="page-dek">Every brief, newest first. '
        f'{len(articles)} articles.</p>'
        + (_day_groups(articles, heading=2) or "<p>No articles yet.</p>"),
        canonical=f"{BASE}/archive", current="archive",
        description=f"Every brief from {SITE}, newest first."),
        encoding="utf-8")
    (out / "404.html").write_text(page(
        "Not found",
        "<h1>Not found</h1><p>That page is not in the brief. "
        f'<a href="{BASE}/">Back to the latest briefs</a>.</p>',
        canonical="",
        extra_meta='<meta name="robots" content="noindex">'), encoding="utf-8")
    (out / ".nojekyll").write_text("", encoding="utf-8")
    (out / "sitemap.xml").write_text(sitemap_xml(articles),
                                     encoding="utf-8")
    (out / "robots.txt").write_text(robots_txt(), encoding="utf-8")
    (out / "og.png").write_bytes(og_png())
    (out / "rss.xml").write_text(rss(
        articles, SITE, f"{BASE}/", f"{BASE}/rss.xml", TAGLINE,
        MAIN_FEED_CAP), encoding="utf-8")
    (out / MANIFEST_NAME).write_text(
        json.dumps(build_manifest(articles, source_hashes),
                   indent=2, sort_keys=True) + "\n", encoding="utf-8")
    stamp = max((pub_datetime(a).timestamp() for a in articles), default=0)
    for f in out.rglob("*"):
        if f.is_file():
            os.utime(f, (stamp, stamp))



def verify(out, articles):
    """Raise ValueError listing every problem; empty list means ship it."""
    problems = []
    expected_articles = {f"{a['slug']}.html" for a in articles}
    got_articles = {f.name for f in (out / "articles").glob("*.html")}
    if got_articles != expected_articles:
        problems.append(f"article files {sorted(got_articles)} != "
                        f"expected {sorted(expected_articles)} (orphan/missing)")
    for name in ("index.html", "archive.html", "404.html", ".nojekyll",
                 "rss.xml", "sitemap.xml", "robots.txt", "og.png",
                 MANIFEST_NAME):
        if not (out / name).exists():
            problems.append(f"missing {name}")
    # Sitemap/robots/og (round28): parse + exact URL set, so a
    # dropped article or a stale BASE cannot ship silently.
    sitemap_path = out / "sitemap.xml"
    if sitemap_path.exists():
        try:
            ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
            locs = [e.text or "" for e in
                    ET.parse(sitemap_path).getroot().findall(f"./{ns}url/{ns}loc")]
        except ET.ParseError as e:
            problems.append(f"sitemap.xml: XML parse failed: {e}")
            locs = []
        want_locs = ([f"{BASE}/", f"{BASE}/archive"]
                     + [f"{BASE}/lanes/{lane}" for lane in LANES]
                     + [article_url(a) for a in articles])
        if locs != want_locs:
            problems.append(f"sitemap.xml: locs {locs} != expected "
                            f"{want_locs}")
    robots_path = out / "robots.txt"
    if robots_path.exists() and \
            f"Sitemap: {BASE}/sitemap.xml" not in \
            robots_path.read_text(encoding="utf-8"):
        problems.append("robots.txt: missing BASE sitemap line")
    og_path = out / "og.png"
    if og_path.exists():
        head = og_path.read_bytes()[:24]
        if head[:8] != b"\x89PNG\r\n\x1a\n" or len(head) < 24 or \
                struct.unpack(">II", head[16:24]) != (OG_WIDTH, OG_HEIGHT):
            problems.append("og.png: not a "
                            f"{OG_WIDTH}x{OG_HEIGHT} PNG")
    # Manifest must describe THIS build, or dist_smoke freshness is
    # meaningless: valid JSON, current build.py hash, and every shipped
    # article's slug/source hash as gated.
    manifest_path = out / MANIFEST_NAME
    if manifest_path.exists():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except ValueError as e:
            problems.append(f"{MANIFEST_NAME}: invalid JSON: {e}")
            manifest = None
        if isinstance(manifest, dict):
            if manifest.get("version") != 1:
                problems.append(f"{MANIFEST_NAME}: version "
                                f"{manifest.get('version')!r}, want 1")
            if manifest.get("build_py_sha256") != _sha256_file(
                    pathlib.Path(__file__)):
                problems.append(f"{MANIFEST_NAME}: build_py_sha256 != "
                                f"current build.py")
            for a in articles:
                if not a.get("source_sha256"):
                    continue
                if manifest.get("articles", {}).get(str(a["slug"])) \
                        != a["source_sha256"] \
                        or manifest.get("sources", {}).get(a.get("source")) \
                        != a["source_sha256"]:
                    problems.append(
                        f"{MANIFEST_NAME}: hash mismatch for {a['slug']} "
                        f"({a.get('source')})")
        elif manifest is not None:
            problems.append(f"{MANIFEST_NAME}: not a JSON object")
    if {f.name for f in (out / "lanes").glob("*.html")} != {f"{l}.html" for l in LANES}:
        problems.append("lane pages do not match LANES (orphan/missing)")
    if {f.name for f in (out / "feeds").glob("*.xml")} != {f"{l}.xml" for l in LANES}:
        problems.append("lane feeds do not match LANES (orphan/missing)")
    base_host = urlparse(BASE).netloc
    feed_expect = [(out / "rss.xml", min(MAIN_FEED_CAP, len(articles)),
                    f"{BASE}/rss.xml")]
    feed_expect += [(out / "feeds" / f"{lane}.xml",
                     min(LANE_FEED_CAP, sum(a["lane"] == lane for a in articles)),
                     f"{BASE}/feeds/{lane}.xml")
                    for lane in LANES]
    for feed_path, want_items, want_self in feed_expect:
        if not feed_path.exists():
            continue
        try:
            root = ET.parse(feed_path).getroot()
        except ET.ParseError as e:
            problems.append(f"{feed_path.name}: XML parse failed: {e}")
            continue
        items = root.findall("./channel/item")
        if len(items) != want_items:
            problems.append(f"{feed_path.name}: {len(items)} items, want {want_items}")
        channel_link = root.findtext("./channel/link", "")
        if channel_link.endswith(".xml"):
            problems.append(f"{feed_path.name}: channel link is the feed URL")
        for field in ("title", "link", "description"):
            if not (root.findtext(f"./channel/{field}") or "").strip():
                problems.append(f"{feed_path.name}: empty channel {field}")
        atom = "{http://www.w3.org/2005/Atom}link"
        self_link = root.find(f"./channel/{atom}")
        if self_link is None or self_link.get("href") != want_self \
                or self_link.get("rel") != "self":
            problems.append(f"{feed_path.name}: atom:link rel=self != "
                            f"{want_self}")
        guids = [g.text or "" for g in root.findall("./channel/item/guid")]
        if len(guids) != len(set(guids)):
            problems.append(f"{feed_path.name}: duplicate GUIDs {guids}")
        for guid in guids:
            if urlparse(guid).netloc != base_host or \
                    not guid.startswith(BASE + "/articles/"):
                problems.append(f"{feed_path.name}: GUID not under BASE: {guid}")
        pub_dates = []
        for item in items:
            for field in ("title", "link", "description", "pubDate"):
                if not (item.findtext(field) or "").strip():
                    problems.append(f"{feed_path.name}: item with empty "
                                    f"{field}: {item.findtext('title')!r}")
            try:
                pub_dates.append(
                    parsedate_to_datetime(item.findtext("pubDate") or ""))
            except (TypeError, ValueError):
                problems.append(f"{feed_path.name}: unparseable pubDate "
                                f"{item.findtext('pubDate')!r}")
            content = item.findtext(
                "{http://purl.org/rss/1.0/modules/content/}encoded") or ""
            for attr_url in re.findall(r'(?:href|src)="([^"]*)"', content):
                # Any absolute scheme is resolvable by a reader
                # (ftp:// etc. used to fail the whole build); only
                # relative/fragment/empty and dangerous schemes fail.
                # NOTE: tools/dist_smoke.py still allows only
                # https?/mailto/tel/data:image -- keep the two in sync.
                if not re.match(r"(?:https?://|mailto:|tel:|data:image/"
                                r"|[a-zA-Z][a-zA-Z0-9+.-]*://)", attr_url) \
                        or re.match(r"(?i)(?:javascript|vbscript|file):",
                                    attr_url):
                    problems.append(
                        f"{feed_path.name}: relative/unsafe URL in "
                        f"content:encoded: {attr_url!r}")
            cats = [(c.get("domain"), c.text)
                    for c in item.findall("category")]
            if len(cats) != len(set(cats)):
                problems.append(f"{feed_path.name}: duplicate categories "
                                f"{cats}")
            # Duplicate ids inside one item's content (round24):
            # heading/footnote id collisions shipped silently --
            # verify never looked, dist_smoke only scans pages.
            # Table captions (round46): every <caption> in the feed
            # copy must be <table>'s first child, before <thead>,
            # and non-empty -- a renderer change dropping or
            # misplacing one fails here, not in a reader.
            caps = re.findall(r"<caption>(.*?)</caption>", content,
                              re.S)
            if caps and (content.count("<table><caption>") != len(caps)
                         or content.count("</caption><thead>")
                         != len(caps)
                         or any(not re.sub(r"<[^>]+>", "", c).strip()
                                for c in caps)):
                problems.append(
                    f"{feed_path.name}: malformed table caption(s) "
                    f"in content:encoded: {caps!r}")
            content_ids = re.findall(r'\bid="([^"]+)"', content)
            if len(content_ids) != len(set(content_ids)):
                problems.append(f"{feed_path.name}: duplicate ids in "
                                f"content:encoded: {content_ids}")
            # h2/h3 permalinks (round28/36) must survive into the
            # feed as article-URL + UNPREFIXED fragment (the feed
            # copy's id carries the slug prefix and is not the
            # target). A renderer change dropping h3 anchors --
            # or pointing them at the prefixed id, which no page
            # owns -- fails the build instead of shipping.
            link = (item.findtext("link") or "").strip()
            slug = link.rsplit("/", 1)[-1].removesuffix(".html")
            # Caption count must agree page vs feed copy (round46):
            # the two renders share md_to_html, so a divergence
            # means one path dropped the caption.
            page_path = out / "articles" / f"{slug}.html"
            if page_path.exists() and page_path.read_text(
                    encoding="utf-8").count("<caption>") != len(caps):
                problems.append(
                    f"{feed_path.name}: caption count for {slug} "
                    f"differs page vs feed")
            for lvl, hid, inner in re.findall(
                    r'<h([23]) id="([^"]+)">(.*?)</h\1>',
                    content, re.S):
                frag = hid[len(slug) + 1:] \
                    if hid.startswith(slug + "-") else hid
                if f'class="permalink" href="{link}#{frag}"' not in inner:
                    problems.append(
                        f"{feed_path.name}: h{lvl} #{hid} lacks "
                        f"permalink to {link}#{frag}")
        if pub_dates != sorted(pub_dates, reverse=True):
            problems.append(f"{feed_path.name}: items not pubDate-descending")
        last_build = root.findtext("./channel/lastBuildDate")
        if pub_dates and last_build:
            try:
                if parsedate_to_datetime(last_build) != max(pub_dates):
                    problems.append(f"{feed_path.name}: lastBuildDate != "
                                    f"max pubDate")
            except (TypeError, ValueError):
                problems.append(f"{feed_path.name}: unparseable "
                                f"lastBuildDate {last_build!r}")
    for f in sorted(out.rglob("*")):
        if not f.is_file() or f.name == ".nojekyll" or f.suffix == ".png":
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        if "|---|" in text:
            problems.append(f"{f.relative_to(out)}: raw table separator |---|")
        if "Reply like:" in text:
            problems.append(f"{f.relative_to(out)}: chat footer 'Reply like:'")
        if f.suffix == ".html":
            # Duplicate ids / skipped heading levels (round24):
            # invalid HTML and a broken outline must fail the
            # build, not ship. Code samples are escaped, so the
            # regexes only see real markup.
            ids = re.findall(r'\bid="([^"]+)"', text)
            if len(ids) != len(set(ids)):
                problems.append(f"{f.relative_to(out)}: duplicate ids "
                                f"{sorted({i for i in ids if ids.count(i) > 1})}")
            # Table captions (round46), same structural rule as the
            # feed copy above: first child of <table>, before
            # <thead>, non-empty. Code samples are escaped, so the
            # regexes only see real markup.
            caps = re.findall(r"<caption>(.*?)</caption>", text, re.S)
            if caps and (text.count("<table><caption>") != len(caps)
                         or text.count("</caption><thead>")
                         != len(caps)
                         or any(not re.sub(r"<[^>]+>", "", c).strip()
                                for c in caps)):
                problems.append(
                    f"{f.relative_to(out)}: malformed table "
                    f"caption(s): {caps!r}")
            # twitter:image (round33) must track og:image exactly:
            # present once on canonical pages, absent on the 404.
            if text.count('name="twitter:image"') != \
                    text.count('property="og:image"'):
                problems.append(
                    f"{f.relative_to(out)}: twitter:image count != "
                    f"og:image count")
            elif 'property="og:image"' in text and \
                    f'name="twitter:image" content="{BASE}/og.png"' \
                    not in text:
                problems.append(
                    f"{f.relative_to(out)}: twitter:image != "
                    f"{BASE}/og.png")
            # og:locale + twitter:title/description (round43):
            # exactly one each per page (404 included, like
            # og:title/twitter:card), locale pinned, twitter
            # fields byte-equal to their og mirrors -- a renderer
            # change dropping or desyncing them fails the build.
            def _meta(attr, key):
                return re.findall(
                    rf'<meta {attr}="{re.escape(key)}" '
                    rf'content="([^"]*)"', text)
            if _meta("property", "og:locale") != [OG_LOCALE]:
                problems.append(
                    f"{f.relative_to(out)}: og:locale != "
                    f"[{OG_LOCALE!r}] exactly once")
            for tw, og in (("twitter:title", "og:title"),
                           ("twitter:description", "og:description")):
                if _meta("name", tw) != _meta("property", og) or \
                        len(_meta("name", tw)) != 1:
                    problems.append(
                        f"{f.relative_to(out)}: {tw} != {og} "
                        f"exactly once")
            prev = 0
            for lvl in (int(n) for n in re.findall(r"<h([1-6])[\s>]", text)):
                if prev and lvl > prev + 1:
                    problems.append(
                        f"{f.relative_to(out)}: heading level skips "
                        f"h{prev} -> h{lvl}")
                    break
                prev = lvl
    # Permalink landing (round39): the :target tint/scroll-margin
    # must ship in the shared CSS, or shared #section links land
    # unmarked again. One page stands for all (same stylesheet).
    index_path = out / "index.html"
    if index_path.exists():
        index_text = index_path.read_text(encoding="utf-8")
        css_files = list((out / "assets").glob("site-*.css")) \
            if (out / "assets").exists() else []
        if len(css_files) != 1:
            problems.append(f"assets: {len(css_files)} site css files, want 1")
        else:
            index_text += css_files[0].read_text(encoding="utf-8")
        for needle in ("article.prose h2:target,article.prose h3:target",
                       ".footnotes li:target", "scroll-margin-top:5.5rem",
                       "caption{text-align:left"):
            if needle not in index_text:
                problems.append(f"index.html: missing permalink-landing "
                                f"CSS {needle!r}")
    for a in articles:
        text = (out / "articles" / f"{a['slug']}.html").read_text(encoding="utf-8")
        if text.count("<h1") != 1:
            problems.append(f"{a['slug']}: {text.count('<h1')} <h1> elements, want 1")
        if f'<time datetime="{a["date"]}"' not in text:
            problems.append(f"{a['slug']}: missing semantic <time datetime>")
        # Article JSON-LD (round42): exactly one block, parseable,
        # and agreeing with canonical/GUID/pubDate/og:image -- a
        # renderer change dropping or desyncing it fails the build
        # instead of shipping structured data parsers misread.
        blocks = re.findall(
            r'<script type="application/ld\+json">(.*?)</script>',
            text, re.S)
        if len(blocks) != 1:
            problems.append(f"{a['slug']}: {len(blocks)} JSON-LD "
                            f"blocks, want 1")
        else:
            try:
                ld = json.loads(blocks[0])
            except ValueError as e:
                problems.append(f"{a['slug']}: JSON-LD parse failed: {e}")
                ld = {}
            want_ld = {
                "@type": "Article",
                "headline": str(a["title"]).strip(),
                "url": article_url(a),
                "image": f"{BASE}/og.png",
                "datePublished": pub_datetime(a).isoformat(),
            }
            for key, want in want_ld.items():
                if ld.get(key) != want:
                    problems.append(f"{a['slug']}: JSON-LD {key} "
                                    f"{ld.get(key)!r} != {want!r}")
        if re.search(r"(?m)^\|[\s:|-]+\|\s*$", a["body"]):
            if "<table>" not in text:
                problems.append(f"{a['slug']}: source table did not render <table>")
        # Every id'd h2/h3 on the article page carries its own
        # permalink (round28/36). The sr-only Footnotes h2 has no
        # id and is exempt; card headings live on other pages.
        for lvl, hid, inner in re.findall(
                r'<h([23]) id="([^"]+)">(.*?)</h\1>', text, re.S):
            if f'class="permalink" href="#{hid}"' not in inner:
                problems.append(
                    f"{a['slug']}: h{lvl} #{hid} lacks permalink "
                    f"to #{hid}")
    if problems:
        raise ValueError("\n".join(problems))


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv in (["-h"], ["--help"]):
        print(__doc__.strip())
        return 0
    if argv:
        print(f"build.py: unknown argument(s) {argv!r}; usage: "
              "python3 build.py  (env: BLOG_BASE_URL)", file=sys.stderr)
        return 2
    articles, excluded, source_hashes = gated_articles()
    tmp = pathlib.Path(tempfile.mkdtemp(prefix=".dist-tmp-", dir=ROOT))
    try:
        build_into(tmp, articles, source_hashes)
        verify(tmp, articles)
    except Exception as e:
        shutil.rmtree(tmp, ignore_errors=True)
        print(f"BUILD FAILED, previous dist/ untouched:\n{e}", file=sys.stderr)
        return 2
    backup = ROOT / f".dist-old-{os.getpid()}"
    try:
        if DIST.exists():
            DIST.rename(backup)
        tmp.rename(DIST)
    except Exception as e:
        if backup.exists() and not DIST.exists():
            backup.rename(DIST)
        shutil.rmtree(tmp, ignore_errors=True)
        print(f"SWAP FAILED, previous dist/ restored: {e}", file=sys.stderr)
        return 2
    shutil.rmtree(backup, ignore_errors=True)
    print(f"Built {len(articles)} articles -> {DIST} (base {BASE}, "
          f"feeds capped {MAIN_FEED_CAP}/{LANE_FEED_CAP})"
          + (f"; EXCLUDED {len(excluded)}" if excluded else ""))
    future = [a["slug"] for a in articles
              if pub_datetime(a) > datetime.datetime.now(DUBAI)]
    if future:
        # Deterministic 08:31+ pubDates are intentional, but a build
        # before that time ships future-dated items some readers hold.
        print(f"WARNING: {len(future)} article(s) have a future RSS "
              f"pubDate (built before their 08:31 Asia/Dubai slot): "
              f"{', '.join(future)}")
    if "example.com" in BASE:
        print("WARNING: BLOG_BASE_URL is the example.com placeholder; "
              "GUIDs are not permanent. Do not publish/share these URLs "
              "(base-URL/GUID decision is Nasif's, see README).")
    return 1 if excluded else 0


if __name__ == "__main__":
    sys.exit(main())
