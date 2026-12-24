#!/usr/bin/env python3
"""Static blog + RSS generator for The Agent Brief. Stdlib only.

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
    "claude-code-agents": ("🤖", "Agents, Models & Harnesses", "#a62b1a", "#ff8f73"),
    "skills-plugins-mcp": ("🧩", "Extensions: Skills, Plugins & MCP", "#8a3b12", "#eda06a"),
    "design-ui-agents": ("🎨", "Design, UI & Product Craft", "#9e1b30", "#fb8a94"),
    "workflow-optimization": ("⚡", "Workflow, Cost & Evidence", "#7a4a0e", "#e8bd7d"),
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
--bg:light-dark(#f7f2e7,#0c0e11);--surface:light-dark(#fffdf6,#14171c);
--surface2:light-dark(#efe7d6,#1d2129);--seal:light-dark(#b3352b,#e0655a);--ice:light-dark(#2563eb,#7dd3fc);--gold:light-dark(#92600a,#e7c46a);
--text:light-dark(#211d16,#f4f6f8);--muted:light-dark(#57503f,#a7b0ba);
--border:light-dark(#ddd2ba,#262c35);--border-strong:light-dark(#a89a7c,#46505e);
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
body{margin:0;overflow-x:clip;background-color:var(--bg);color:var(--text);
background-image:radial-gradient(light-dark(rgba(90,75,45,.055),rgba(220,200,160,.04)) 1px,transparent 1.4px);
background-size:22px 22px;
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
.mark{display:inline-grid;place-items:center;width:30px;height:30px;flex:none;
background:var(--seal);color:#fff8ec;border-radius:4px;
box-shadow:inset 0 0 0 2px light-dark(rgba(255,248,236,.55),rgba(22,19,15,.35));
font:700 1.05rem var(--serif);transform:rotate(-2deg)}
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
main>h1{font-family:var(--serif);font-size:clamp(2rem,4.5vw,3rem);line-height:1.1;font-weight:700;
letter-spacing:-.03em;margin:.2rem 0 .6rem;text-wrap:balance}
.page-dek{color:var(--muted);font-size:1.125rem;line-height:1.55;
max-width:44rem;margin:0 0 2rem;text-wrap:pretty}

/* Index hero: today first */
.hero{padding-bottom:1.25rem;
margin-bottom:1.75rem}
.hero .kicker{font:600 .875rem var(--sans);color:var(--accent);
margin:0 0 .5rem;font-variant-numeric:tabular-nums}
.hero h1{font-family:var(--serif);font-size:clamp(2.4rem,6vw,4.25rem);line-height:1.05;font-weight:700;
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
article.prose h1{font-family:var(--serif);letter-spacing:-.01em;font-size:clamp(2rem,5vw,3.1rem);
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

/* IA second pass: primary nav + lane strip, browse/filter/search */
.masthead{row-gap:0}
nav.primary{display:flex;align-items:center;gap:0 .25rem;margin-left:auto;
font:600 .9375rem/1.3 var(--sans)}
nav.primary a{color:var(--muted);text-decoration:none;display:inline-flex;
align-items:center;min-height:52px;padding:.35rem .6rem;border-radius:8px;
transition:color 150ms ease,background-color 150ms ease}
nav.primary a[aria-current]{color:var(--text);font-weight:750;
box-shadow:inset 0 -2px 0 var(--accent);border-radius:8px 8px 0 0}
.lane-strip{border-top:1px solid var(--border);background:var(--surface)}
.lane-strip .inner{max-width:88rem;margin:0 auto;
padding:.3rem clamp(1rem,4vw,2.5rem);display:flex;gap:0 .25rem;overflow-x:auto;
scrollbar-width:none;-webkit-overflow-scrolling:touch}
.lane-strip .inner::-webkit-scrollbar{display:none}
.lane-strip a{color:var(--muted);text-decoration:none;white-space:nowrap;
display:inline-flex;align-items:center;gap:.45rem;min-height:44px;
padding:.3rem .6rem;font:600 .875rem var(--sans);border-radius:8px}
.lane-strip a::before{content:"";width:8px;height:8px;border-radius:2px;
background:var(--lane-dot,var(--border-strong));flex:none}
.lane-strip a[aria-current]{color:var(--text);font-weight:750}
@media(hover:hover) and (pointer:fine){
nav.primary a:hover,.lane-strip a:hover{color:var(--text);
background:var(--surface2)}}
.browse{display:flex;flex-wrap:wrap;gap:.6rem;margin:1.75rem 0 0}
.browse a{display:inline-flex;align-items:center;min-height:44px;
padding:.45rem .95rem;border:1px solid var(--border-strong);
border-radius:999px;color:var(--text);text-decoration:none;
font:650 .9375rem var(--sans);background:var(--surface);
transition:border-color 150ms ease,transform 120ms var(--ease-out)}
.browse a strong{color:var(--try);font-variant-numeric:tabular-nums;
margin-right:.4rem}
@media(hover:hover) and (pointer:fine){
.browse a:hover{border-color:var(--text)}}
.browse a:active{transform:scale(.97)}
.filter-bar{display:flex;flex-wrap:wrap;gap:.6rem 1rem;align-items:end;
padding:1rem 0;border-top:1px solid var(--border);
border-bottom:1px solid var(--border);margin-bottom:.5rem}
.filter-bar label{display:grid;gap:.3rem;font:650 .8125rem var(--sans);
color:var(--muted)}
.filter-bar select,.search-box input{min-height:44px;border:1px solid var(--border-strong);
border-radius:10px;background:var(--surface);color:var(--text);
font:550 .9375rem var(--sans);padding:.45rem .7rem}
.filter-count{font:600 .875rem var(--sans);color:var(--muted);
font-variant-numeric:tabular-nums;margin-left:auto;padding-bottom:.7rem}
[hidden]{display:none!important}
.cadence{font-weight:700;color:var(--text)}
.card .tagrow{display:flex;flex-wrap:wrap;gap:.35rem .8rem;
font:600 .8125rem var(--sans)}
.card .tagrow span{color:var(--muted)}
.tag-list{display:flex;flex-wrap:wrap;gap:.6rem;list-style:none;
margin:0;padding:0}
.tag-list a{display:inline-flex;align-items:center;gap:.5rem;min-height:44px;
padding:.45rem .95rem;border:1px solid var(--border);border-radius:999px;
background:var(--surface);color:var(--text);text-decoration:none;
font:650 .9375rem var(--sans)}
.tag-list .n{color:var(--muted);font-variant-numeric:tabular-nums;
font-weight:600}
@media(hover:hover) and (pointer:fine){
.tag-list a:hover{border-color:var(--border-strong)}}
.search-box{display:flex;gap:.6rem;flex-wrap:wrap;margin-bottom:1.5rem}
.search-box input{flex:1 1 16rem;font-size:1rem;padding:.6rem .9rem}
.search-box button{min-height:44px;padding:.55rem 1.2rem;border-radius:10px;
border:1px solid var(--text);background:var(--text);
color:var(--bg);font:700 .9375rem var(--sans);cursor:pointer}
.search-box button:active{transform:scale(.97)}
.crumbs{font:600 .875rem var(--sans);color:var(--muted);
display:flex;flex-wrap:wrap;gap:.45rem;margin-bottom:1rem}
.crumbs a{color:var(--accent);text-underline-offset:3px;
display:inline-block;padding:.3rem 0}
.tags a{color:var(--accent);text-underline-offset:3px;
display:inline-block;padding:.3rem 0}
.stat-row{display:flex;flex-wrap:wrap;gap:1rem 2.5rem;margin:0 0 2rem;
padding:1rem 0;border-top:1px solid var(--border);
border-bottom:1px solid var(--border)}
.stat-row div{display:grid;gap:.1rem}
.stat-row b{font-size:1.5rem;font-variant-numeric:tabular-nums;
letter-spacing:-.02em}
.stat-row span{font:600 .8125rem var(--sans);color:var(--muted)}
.empty{color:var(--muted);font-size:1.0625rem;padding:2rem 0}
@media(max-width:719px){
nav.primary{order:3;width:100%;margin-left:0;overflow-x:auto;
scrollbar-width:none}
nav.primary::-webkit-scrollbar{display:none}
nav.primary a{min-height:46px;flex:none;white-space:nowrap}
.filter-count{margin-left:0;width:100%;padding-bottom:0}}

.try-list{list-style:none;margin:0;padding:0;display:grid;gap:1rem}
.try-row{background:var(--surface);border:1px solid var(--border);
border-radius:14px;padding:1.1rem 1.25rem;display:grid;gap:.35rem}
.try-row h3{margin:0;font-size:1.1875rem;line-height:1.3;letter-spacing:-.01em}
.try-row h3 a{color:var(--text);text-decoration:none}
.try-row h3 a:hover{text-decoration:underline;text-underline-offset:3px}
.try-row .from{font:600 .875rem var(--sans);color:var(--muted)}
.try-row .from a{color:var(--accent);text-underline-offset:3px}

/* Murim ink-wash art direction (2026-12-24): rice-paper ground,
   ink text, one cinnabar seal accent, brush-stroke dividers,
   dramatic negative space. Readability/performance first. */
.hero::after,.day>h2::after{content:"";display:block;height:10px;
margin-top:1.1rem;background-repeat:no-repeat;background-size:100% 100%;
background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 600 12' preserveAspectRatio='none'%3E%3Cpath d='M2 8 C120 3 260 10 380 6 C470 3 550 7 598 5 L598 7 C480 10 340 12 200 10 C110 9 40 10 2 10 Z' fill='%23211d16' fill-opacity='.82'/%3E%3C/svg%3E")}
:root[data-theme=dark] .hero::after,:root[data-theme=dark] .day>h2::after{
background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 600 12' preserveAspectRatio='none'%3E%3Cpath d='M2 8 C120 3 260 10 380 6 C470 3 550 7 598 5 L598 7 C480 10 340 12 200 10 C110 9 40 10 2 10 Z' fill='%23f0e9da' fill-opacity='.75'/%3E%3C/svg%3E")}
@media(prefers-color-scheme:dark){
:root:not([data-theme=light]) .hero::after,
:root:not([data-theme=light]) .day>h2::after{
background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 600 12' preserveAspectRatio='none'%3E%3Cpath d='M2 8 C120 3 260 10 380 6 C470 3 550 7 598 5 L598 7 C480 10 340 12 200 10 C110 9 40 10 2 10 Z' fill='%23f0e9da' fill-opacity='.75'/%3E%3C/svg%3E")}}
.day>h2{border-bottom:0;flex-wrap:wrap}
.day>h2::after{flex-basis:100%;margin-top:.55rem}
.hero .kicker{color:var(--seal)}
nav.primary a[aria-current]{box-shadow:inset 0 -3px 0 var(--seal)}
.card{border-radius:6px}
.try-row{border-radius:6px}
article.prose h2{font-family:var(--serif);font-weight:700}
blockquote{border-left:3px solid var(--seal)}

/* Reference translation: near-black ink atmosphere, blurred wash
   backdrop, one accent per lane (ice/gold/cinnabar/teal), chapter-row
   rhythm, rounded outline controls. CSS-generated, no artwork. */
.hero{position:relative;isolation:isolate}
.hero::before{content:"";position:absolute;inset:-3rem 0 auto;height:22rem;
z-index:-1;filter:blur(38px);opacity:.30;pointer-events:none;
background:
 radial-gradient(38rem 16rem at 18% 0%,light-dark(rgba(125,211,252,.34),rgba(56,150,220,.30)),transparent 70%),
 radial-gradient(30rem 14rem at 85% 10%,light-dark(rgba(231,196,106,.30),rgba(190,145,55,.24)),transparent 70%),
 radial-gradient(22rem 12rem at 60% 0%,light-dark(rgba(224,101,90,.18),rgba(179,53,43,.20)),transparent 70%)}
.lane-panels{display:grid;gap:1rem;grid-template-columns:1fr;margin-top:2.5rem}
@media(min-width:720px){.lane-panels{grid-template-columns:repeat(2,1fr)}}
@media(min-width:1240px){.lane-panels{grid-template-columns:repeat(4,1fr)}}
.lane-panel{position:relative;overflow:hidden;background:var(--surface);
border:1px solid var(--border);border-radius:14px;padding:1.4rem 1.25rem;
min-height:11rem;display:flex;flex-direction:column;gap:.4rem;
text-decoration:none;color:var(--text)}
.lane-panel::before{content:"";position:absolute;inset:auto -20% -55% auto;
width:11rem;height:11rem;border-radius:50%;filter:blur(30px);opacity:.45;
background:var(--accent)}
.lane-panel .glyph{font:700 2.6rem/1 var(--serif);color:var(--accent)}
.lane-panel h2{margin:0;font-size:1.25rem;letter-spacing:-.01em}
.lane-panel p{margin:0;color:var(--muted);font-size:.9375rem;line-height:1.5}
.lane-panel .n{margin-top:auto;font:650 .875rem var(--sans);
color:var(--muted);font-variant-numeric:tabular-nums}
@media(hover:hover) and (pointer:fine){
.lane-panel:hover{border-color:var(--border-strong)}}

.card .cover{display:block;width:calc(100% + 2.5rem);margin:-1.25rem -1.25rem .4rem;
aspect-ratio:16/9;object-fit:cover;border-radius:6px 6px 0 0}
.card.lead .cover{width:calc(100% + 3rem);margin:-1.5rem -1.5rem .4rem}
.article-cover{display:block;width:100%;aspect-ratio:21/9;object-fit:cover;
border:1px solid var(--border);border-radius:8px;margin:0 0 1.5rem}

/* Iteration: Hallmark anti-slop (faint single wash, no aurora),
   Emil micro-motion, scroll-fade nav, stat grid */
nav.primary,nav.lanes{mask-image:linear-gradient(90deg,#000 92%,transparent)}
@media(min-width:900px){nav.primary,nav.lanes{mask-image:none}}
.stat-row{display:grid;grid-template-columns:repeat(3,1fr);gap:1rem}
@media(hover:hover) and (pointer:fine){
.card,.lane-panel{transition:transform .16s ease-out,border-color .16s ease-out}
.card:hover,.lane-panel:hover{transform:translateY(-2px)}}
@media(prefers-reduced-motion:reduce){.card,.lane-panel{transition:none}
.card:hover,.lane-panel:hover{transform:none}}
footer a{color:var(--muted)}

/* ===== Pass 3: whole-site murim ink (2026-12-24) =====
   Ink-black masthead/hero/footer in both modes, parchment ground in
   light, deep ink + aura in dark, panel framing with offset ink
   shadows, brush dividers, seal stamps, vertical marginalia. */
:root{--bg:light-dark(#f1e7d0,#07090d);--surface:light-dark(#fbf4e2,#10141b);
--surface2:light-dark(#e9dcbc,#1a2029);--border:light-dark(#cdbb92,#2a3240);
--border-strong:light-dark(#8f7c52,#546276);--text:light-dark(#221a10,#f2ecdc);
--muted:light-dark(#5c4f36,#b3ab97);--ink:#0a0c10;--cream:#f6ecd4;--gold2:#e7c46a}
body{background-image:
 radial-gradient(60rem 26rem at 12% -6rem,light-dark(rgba(125,211,252,.28),rgba(56,150,220,.20)),transparent 65%),
 radial-gradient(48rem 22rem at 92% -4rem,light-dark(rgba(231,196,106,.34),rgba(190,145,55,.18)),transparent 65%),
 radial-gradient(light-dark(rgba(90,70,38,.16),rgba(230,215,180,.10)) 1px,transparent 1.5px);
background-size:auto,auto,26px 26px}
/* vertical calligraphy-style marginalia: abstract brush strokes */
@media(min-width:1100px){body::before,body::after{content:"";position:fixed;
top:9rem;bottom:4rem;width:14px;z-index:0;pointer-events:none;opacity:.5;
background:var(--border-strong);
clip-path:polygon(30% 0,75% 4%,55% 30%,85% 55%,45% 78%,70% 100%,25% 96%,40% 60%,15% 35%)}
body::before{left:.9rem}body::after{right:.9rem;transform:scaleX(-1)}}
main{position:relative;z-index:1;padding-top:1.4rem;max-width:92rem}
/* Ink masthead */
header.site{background:linear-gradient(180deg,#12151d,#07090d);
border-bottom:3px solid var(--seal);color:var(--cream)}
.masthead{max-width:92rem}
.site-title a,header.site h1 a{color:var(--cream);font-family:var(--serif);
font-size:1.3rem;letter-spacing:.01em}
.mark{width:40px;height:40px;background:none;box-shadow:none;transform:rotate(-3deg);
border-radius:8px;overflow:hidden}
.mark svg{width:100%;height:100%;display:block}
nav.primary a{color:#cfc7ae}
nav.primary a[aria-current]{color:#fff;box-shadow:inset 0 -3px 0 var(--gold2)}
.theme-toggle{color:var(--cream);border:1px solid #4a4436;border-radius:999px;
padding:.3rem .85rem;min-height:40px;margin-left:.4rem}
@media(hover:hover) and (pointer:fine){
nav.primary a:hover,.theme-toggle:hover{color:#fff;background:#1d222d}}
.lane-strip{background:light-dark(#e7d9b8,#0d1016);
border-top:1px solid light-dark(#c9b586,#232a36)}
.lane-strip .inner{max-width:92rem;gap:.4rem;padding:.45rem clamp(1rem,4vw,2.5rem)}
.lane-strip a{border:1.5px solid var(--border-strong);border-radius:999px;
min-height:40px;padding:.3rem .85rem;color:var(--text);
background:light-dark(rgba(251,244,226,.75),rgba(20,25,34,.8))}
.lane-strip a[aria-current]{background:var(--ink);color:var(--cream);
border-color:var(--ink)}
@media(hover:hover) and (pointer:fine){
.lane-strip a:hover{border-color:var(--text);background:var(--surface2)}
.lane-strip a[aria-current]:hover{background:var(--ink);color:var(--cream)}}
/* Hero: ink panel, aura, seal, tries rail */
.hero{display:grid;gap:1.5rem;position:relative;overflow:hidden;
background:radial-gradient(34rem 18rem at 8% 0%,rgba(56,150,220,.34),transparent 65%),
radial-gradient(28rem 16rem at 96% 12%,rgba(231,196,106,.30),transparent 65%),
radial-gradient(20rem 14rem at 62% 110%,rgba(179,53,43,.30),transparent 65%),
linear-gradient(135deg,#141926,#07090d 62%);
color:var(--cream);border:2px solid #000;border-radius:10px;
box-shadow:8px 8px 0 light-dark(rgba(34,26,16,.85),rgba(231,196,106,.35));
padding:clamp(1.4rem,4vw,2.6rem);margin-bottom:2rem}
.hero::before{display:none}
.hero::after{content:"";position:absolute;right:1.2rem;top:1.2rem;width:54px;
height:54px;margin:0;background:var(--seal);border-radius:7px;transform:rotate(-4deg);
box-shadow:inset 0 0 0 3px rgba(255,243,218,.5);opacity:.95}
.hero .kicker{color:var(--gold2);letter-spacing:.14em;text-transform:uppercase;
font-size:.8rem}
.hero h1{color:#fff}
.hero .tagline{color:#d9d0b8}
@media(min-width:980px){.hero{grid-template-columns:minmax(0,1.55fr) minmax(17rem,1fr)}}
.hero-tries{background:rgba(246,236,212,.07);border:1px solid rgba(231,196,106,.45);
border-radius:8px;padding:1rem 1.1rem;align-self:start}
.hero-tries h2{margin:0 0 .6rem;font:700 .85rem var(--sans);letter-spacing:.14em;
text-transform:uppercase;color:var(--gold2)}
.hero-tries ul{list-style:none;margin:0;padding:0;display:grid;gap:.45rem}
.hero-tries a{display:flex;justify-content:space-between;gap:1rem;align-items:baseline;
color:var(--cream);text-decoration:none;font-weight:650;line-height:1.35;
padding:.5rem .65rem;border-radius:6px;background:rgba(0,0,0,.28);
border:1px solid rgba(246,236,212,.16)}
.hero-tries small{color:var(--gold2);font-weight:700;flex:none}
@media(hover:hover) and (pointer:fine){
.hero-tries a:hover{border-color:var(--gold2);background:rgba(0,0,0,.45)}}
.browse a{background:transparent;color:inherit;border:1.5px solid currentColor;
border-radius:999px}
.hero .browse a{color:var(--cream);border-color:rgba(246,236,212,.6)}
.hero .browse a strong{color:var(--gold2)}
@media(hover:hover) and (pointer:fine){
.browse a:hover{border-color:var(--seal);color:var(--seal)}
.hero .browse a:hover{border-color:var(--gold2);color:#fff}}
/* Page titles + lane hero */
main>h1,.lane-hero h1{position:relative;padding-bottom:.7rem}
main>h1::after,.lane-hero h1::after{content:"";display:block;height:9px;
margin-top:.55rem;max-width:26rem;
background:linear-gradient(90deg,var(--seal),var(--gold2) 55%,transparent);
clip-path:polygon(0 35%,96% 0,100% 55%,4% 100%,0 70%)}
.lane-hero{position:relative;overflow:hidden;border:2px solid #000;
border-radius:10px;color:var(--cream);padding:clamp(1.3rem,3.5vw,2.2rem);
margin-bottom:1.4rem;
background:radial-gradient(30rem 16rem at 92% 0%,color-mix(in srgb,var(--accent) 55%,transparent),transparent 65%),
linear-gradient(135deg,#151a26,#07090d 65%);
box-shadow:8px 8px 0 light-dark(rgba(34,26,16,.85),rgba(231,196,106,.30))}
.lane-hero .kicker{color:var(--gold2);font:700 .8rem var(--sans);
letter-spacing:.16em;text-transform:uppercase;margin:0 0 .4rem}
.lane-hero h1{font-family:var(--serif);font-size:clamp(2rem,4.5vw,3.1rem);
line-height:1.08;margin:0;color:#fff}
.lane-hero .page-dek{color:#d9d0b8;margin:.6rem 0 1rem}
.lane-hero .browse a{color:var(--cream);border-color:rgba(246,236,212,.6)}
.lane-hero .browse a:hover{color:#fff;border-color:var(--gold2)}
.lane-hero .tags{margin-top:1rem}
.lane-hero .pill{color:var(--cream);border-color:rgba(246,236,212,.45);
background:rgba(0,0,0,.3)}
.lane-hero .tags-label{color:var(--gold2)}
.stat-row{display:flex;gap:.7rem;flex-wrap:wrap;margin:0 0 1.1rem;padding:0;border:0}
.stat-row div{display:flex;align-items:baseline;gap:.5rem;
border:1.5px solid var(--border-strong);border-radius:999px;
padding:.35rem .95rem;background:var(--surface)}
.lane-hero .stat-row div,.hero .stat-row div{background:rgba(0,0,0,.35);
border-color:rgba(231,196,106,.5);color:var(--cream)}
.stat-row b{font-size:1.25rem}
.stat-row span{color:inherit;opacity:.85}
/* Pills everywhere links were soup */
.pill,.tags a{display:inline-flex;align-items:center;min-height:38px;
padding:.32rem .85rem;border:1.5px solid var(--border-strong);
border-radius:999px;background:var(--surface);color:var(--text);
text-decoration:none;font:650 .875rem var(--sans);
transition:border-color 150ms ease,transform 120ms var(--ease-out),background-color 150ms ease}
@media(hover:hover) and (pointer:fine){
.pill:hover,.tags a:hover{border-color:var(--seal);color:var(--seal);
transform:translateY(-1px)}}
.tags{display:flex;flex-wrap:wrap;gap:.5rem;align-items:center}
.tags-label{font:700 .8rem var(--sans);letter-spacing:.12em;
text-transform:uppercase;color:var(--seal);margin-right:.2rem}
.crumbs{gap:.5rem;align-items:center}
.crumbs a{border:1.5px solid var(--border-strong);border-radius:999px;
padding:.3rem .85rem;min-height:38px;display:inline-flex;align-items:center;
background:var(--surface);color:var(--text);text-decoration:none;font-weight:700}
.crumbs a:hover{border-color:var(--seal);color:var(--seal)}
.page-dek a{display:inline-flex;align-items:center;min-height:38px;
padding:.3rem .9rem;border:1.5px solid var(--border-strong);border-radius:999px;
background:var(--surface);color:var(--text);text-decoration:none;font-weight:700;
font-size:.95rem;vertical-align:middle}
.page-dek a:hover{border-color:var(--seal);color:var(--seal)}
footer{background:linear-gradient(180deg,#10131a,#07090d);color:#cfc7ae;
border-top:3px solid var(--seal)}
.foot{max-width:92rem;align-items:center}
footer a{border:1.5px solid #4a4436;border-radius:999px;padding:.35rem .9rem;
color:var(--cream);text-decoration:none;display:inline-flex;min-height:40px;
align-items:center;margin:.15rem .1rem}
footer a:hover{border-color:var(--gold2);color:#fff}
/* Day headings: seal + brush */
.day{margin-top:2.2rem}
.day>h2{font-family:var(--serif);font-size:1.6rem;align-items:center}
.day>h2::before{content:"";width:16px;height:16px;flex:none;background:var(--seal);
border-radius:3px;transform:rotate(-4deg);
box-shadow:inset 0 0 0 2px rgba(255,243,218,.55)}
.day>h2 .count{margin-left:auto}
/* Cards: manhwa panel framing, denser */
.grid{gap:1.15rem}
@media(min-width:1240px){.grid{grid-template-columns:repeat(4,1fr)}
.grid.today{grid-template-columns:repeat(4,1fr)}}
@media(min-width:720px) and (max-width:1239px){.grid{grid-template-columns:repeat(3,1fr)}}
@media(min-width:720px) and (max-width:980px){.grid{grid-template-columns:repeat(2,1fr)}}
.card{border:2px solid light-dark(#2a2114,#39424f);border-radius:8px;
padding:1rem 1rem .95rem;gap:.5rem;
box-shadow:5px 5px 0 light-dark(rgba(42,33,20,.28),rgba(0,0,0,.55))}
.card.lead{padding:1rem 1rem .95rem}
.card .cover,.card.lead .cover{width:calc(100% + 2rem);margin:-1rem -1rem .3rem;
aspect-ratio:16/10;border-radius:5px 5px 0 0;border-bottom:2px solid light-dark(#2a2114,#39424f)}
.card h2,.card h3,.card.lead h2,.card.lead h3{font-family:var(--serif);
font-size:1.22rem;line-height:1.25}
.card p{-webkit-line-clamp:2;font-size:.92rem}
.card .tagrow{gap:.35rem}
.card .tagrow span{border:1px solid var(--border);border-radius:999px;
padding:.12rem .6rem;background:var(--surface2);font-size:.75rem}
.chips{gap:.45rem}
.chip{border:1.5px solid currentColor;border-radius:999px;padding:.18rem .7rem;
background:light-dark(rgba(255,255,255,.55),rgba(0,0,0,.3))}
@media(hover:hover) and (pointer:fine){
.card:hover{transform:translate(-2px,-2px);
box-shadow:8px 8px 0 light-dark(rgba(169,44,34,.45),rgba(231,196,106,.35));
border-color:light-dark(#2a2114,#546276)}}
/* Lane panels with cover art */
.lane-panels{margin-top:1.6rem}
.lane-panel{border:2px solid light-dark(#2a2114,#39424f);border-radius:8px;
min-height:13.5rem;color:var(--cream);justify-content:flex-end;
box-shadow:5px 5px 0 light-dark(rgba(42,33,20,.28),rgba(0,0,0,.55))}
.lane-panel .panel-art{position:absolute;inset:0;width:100%;height:100%;
object-fit:cover}
.lane-panel::before{display:none}
.lane-panel::after{content:"";position:absolute;inset:0;
background:linear-gradient(180deg,transparent 30%,rgba(4,6,10,.88))}
.lane-panel>*{position:relative;z-index:1}
.lane-panel .glyph{color:var(--gold2);font-size:2rem;
text-shadow:0 2px 10px rgba(0,0,0,.7)}
.lane-panel h2{color:#fff;font-family:var(--serif)}
.lane-panel p{color:#e2d9c2}
.lane-panel .n{color:var(--gold2);font-weight:750}
@media(hover:hover) and (pointer:fine){
.lane-panel:hover{transform:translate(-2px,-2px);
box-shadow:8px 8px 0 light-dark(rgba(169,44,34,.45),rgba(231,196,106,.35))}}
/* Filters compact panel */
.filter-bar{background:var(--surface);border:1.5px solid var(--border-strong);
border-radius:8px;padding:.7rem .9rem;margin-bottom:1.2rem;align-items:center}
.filter-bar label{display:flex;align-items:center;gap:.5rem}
.filter-bar select{min-height:42px;border-radius:999px;font-weight:650}
.filter-count{padding-bottom:0}
/* Tries: chapter rows with thumbs, two-up desktop */
.try-list{gap:.9rem}
@media(min-width:980px){.try-list{grid-template-columns:1fr 1fr}}
.try-row{display:flex;gap:1rem;align-items:stretch;border:2px solid light-dark(#2a2114,#39424f);
border-radius:8px;padding:.8rem;box-shadow:4px 4px 0 light-dark(rgba(42,33,20,.25),rgba(0,0,0,.5))}
.try-thumb{width:9.5rem;flex:none;object-fit:cover;border-radius:5px;
border:1.5px solid light-dark(#2a2114,#39424f)}
.try-main{display:grid;gap:.3rem;align-content:start;min-width:0}
.try-row .from a{color:var(--accent);font-weight:700}
@media(max-width:560px){.try-thumb{width:6.2rem}}
/* Article: framed parchment panel */
.article-layout{max-width:78rem;gap:2rem}
article.prose{background:var(--surface);border:2px solid light-dark(#2a2114,#39424f);
border-radius:10px;padding:clamp(1.2rem,3.5vw,2.4rem);
box-shadow:7px 7px 0 light-dark(rgba(42,33,20,.30),rgba(0,0,0,.55))}
.article-cover{aspect-ratio:16/8;border:2px solid light-dark(#2a2114,#39424f);
border-radius:7px;margin-bottom:1.1rem}
.verdicts{border:0;padding:.2rem 0 .6rem;gap:.5rem}
article.prose a{color:var(--accent);font-weight:600;
text-decoration:underline;text-decoration-thickness:2px;
text-decoration-color:color-mix(in srgb,var(--accent) 45%,transparent);
text-underline-offset:3px;border-radius:3px}
article.prose a:hover{text-decoration-color:var(--seal);color:var(--seal);
background:light-dark(rgba(231,196,106,.30),rgba(231,196,106,.16))}
article.prose h2{position:relative;padding-bottom:.45rem}
article.prose h2::after{content:"";display:block;height:7px;margin-top:.4rem;
max-width:15rem;background:linear-gradient(90deg,var(--seal),var(--gold2) 60%,transparent);
clip-path:polygon(0 35%,96% 0,100% 55%,4% 100%,0 70%)}
.toc{background:var(--surface);border:1.5px solid var(--border-strong);
border-radius:8px;padding:.9rem 1rem}
.pager a{border:2px solid light-dark(#2a2114,#39424f);border-radius:8px;
box-shadow:4px 4px 0 light-dark(rgba(42,33,20,.25),rgba(0,0,0,.5))}
.tag-list a{border-width:1.5px;border-color:var(--border-strong);
box-shadow:3px 3px 0 light-dark(rgba(42,33,20,.22),rgba(0,0,0,.45))}
.tag-list a:hover{border-color:var(--seal);color:var(--seal)}
.search-box input{border:2px solid var(--border-strong);border-radius:999px;
background:var(--surface)}
.search-box button{border-radius:999px;background:var(--seal);border-color:var(--seal);
color:#fff3da}
@media(max-width:719px){
.hero{padding:1.25rem 1.1rem;box-shadow:5px 5px 0 light-dark(rgba(34,26,16,.85),rgba(231,196,106,.35))}
.hero::after{width:38px;height:38px;right:.9rem;top:.9rem}
article.prose{padding:1.1rem 1rem;box-shadow:4px 4px 0 light-dark(rgba(42,33,20,.30),rgba(0,0,0,.55))}
main{padding-top:1rem}}

/* Pass 3 iteration 2 */
.hero::after{display:none}
.hero-main{min-width:0}
.lane-hero{display:grid;gap:1.4rem}
@media(min-width:980px){.lane-hero{grid-template-columns:minmax(0,1.5fr) minmax(18rem,.9fr)}
.lane-hero-art{align-self:center;order:2}}
.lane-hero-art{width:100%;aspect-ratio:16/10;object-fit:cover;border-radius:7px;
border:2px solid rgba(246,236,212,.5);box-shadow:6px 6px 0 rgba(0,0,0,.5)}
.grid.flat{margin-top:.4rem}
.day-head{grid-column:1/-1;font-family:var(--serif);font-size:1.45rem;
margin:1.6rem 0 .2rem;display:flex;align-items:center;gap:.7rem;flex-wrap:wrap}
.day-head:first-child{margin-top:.4rem}
.day-head::before{content:"";width:15px;height:15px;background:var(--seal);
border-radius:3px;transform:rotate(-4deg);flex:none;
box-shadow:inset 0 0 0 2px rgba(255,243,218,.55)}
.day-head .count{font:550 .8125rem var(--sans);color:var(--muted);margin-left:auto}
.day-head::after{content:"";flex-basis:100%;height:8px;
background:linear-gradient(90deg,var(--seal),var(--gold2) 45%,transparent 80%);
clip-path:polygon(0 35%,98% 0,100% 55%,2% 100%,0 70%)}
.lane-panel .glyph{display:none}
.lane-panel{min-height:15rem}
.lane-panel::after{background:linear-gradient(180deg,transparent 22%,rgba(4,6,10,.92) 78%)}


/* Pass 3 iteration 3: art crops show motif, not cover lettering */
.try-thumb{object-position:84% 50%}
.lane-panel .panel-art{object-position:82% 50%;transform:scale(1.55);
transform-origin:82% 50%}
.lane-panel h2{font-size:1.45rem}


/* Pass 3 iteration 4: detector clean (no eyebrow caps, no repeating stripes) */
.hero .kicker,.lane-hero .kicker{text-transform:none;letter-spacing:.02em;
font-size:.95rem;font-weight:700}
body{background-image:
 radial-gradient(60rem 26rem at 12% -6rem,light-dark(rgba(125,211,252,.28),rgba(56,150,220,.20)),transparent 65%),
 radial-gradient(48rem 22rem at 92% -4rem,light-dark(rgba(231,196,106,.34),rgba(190,145,55,.18)),transparent 65%),
 radial-gradient(light-dark(rgba(90,70,38,.16),rgba(230,215,180,.10)) 1px,transparent 1.5px);
background-size:auto,auto,26px 26px}
@media(min-width:1100px){body::before,body::after{
background:
 linear-gradient(var(--border-strong),var(--border-strong)) 50% 0/100% 9% no-repeat,
 linear-gradient(var(--seal),var(--seal)) 50% 14%/100% 2.5% no-repeat,
 linear-gradient(var(--border-strong),var(--border-strong)) 50% 30%/100% 13% no-repeat,
 linear-gradient(var(--gold2),var(--gold2)) 50% 52%/100% 2.5% no-repeat,
 linear-gradient(var(--border-strong),var(--border-strong)) 50% 68%/100% 10% no-repeat,
 linear-gradient(var(--seal),var(--seal)) 50% 88%/100% 2.5% no-repeat,
 linear-gradient(var(--border-strong),var(--border-strong)) 50% 100%/100% 7% no-repeat}}
.hero-tries h2,.tags-label{text-transform:none;letter-spacing:.02em}


/* ===== Pass 4: black / dark rust / ink red + frosted glass =====
   Samsung One UI glass: translucent warm layers, blur+saturate on
   chrome/hero only (bounded), soft rim highlight, large radii.
   Every component audited by swarm (pass4-audits/01-10). Alignment:
   one shell, one gutter, covers fill frames exactly, no stranded
   grid rows, no offset shadows. */
:root{--bg:light-dark(#f2e8d5,#060504);--bg-2:light-dark(#e9dbc0,#0d0906);
--ink:#120d0a;--cream:#f7efe3;--gold2:#eec08a;--ice:light-dark(#8a3b12,#eda06a);
--surface:light-dark(#fbf3e2,#17110d);--surface2:light-dark(#e9dbc0,#241a13);
--glass-chrome:light-dark(rgba(255,250,240,.62),rgba(28,19,14,.62));
--glass-card:light-dark(rgba(255,248,235,.72),rgba(255,238,220,.075));
--glass-raised:light-dark(rgba(255,250,240,.85),rgba(255,238,220,.12));
--glass-prose:light-dark(rgba(255,250,241,.90),rgba(22,15,11,.86));
--glass-scrim:light-dark(rgba(255,250,241,.90),rgba(18,13,10,.74));
--chip-bg:light-dark(rgba(255,248,235,.60),rgba(18,13,10,.55));
--glass-edge:light-dark(rgba(255,255,255,.80),rgba(255,240,222,.18));
--glass-edge-soft:light-dark(rgba(122,84,48,.22),rgba(255,238,220,.10));
--border:light-dark(rgba(122,84,48,.30),rgba(255,238,220,.13));
--border-strong:light-dark(#8a6f52,#8a6a52);
--text:light-dark(#241610,#f7efe3);--muted:light-dark(#5d4632,#d9c8ae);
--seal:light-dark(#9c2618,#a52a1e);--seal-text:light-dark(#9c2618,#ff8a70);
--rust:light-dark(#8a3b12,#eda06a);--ember:light-dark(#7c4413,#eec08a);
--accent:light-dark(#9c2a1a,#ff9d7a);
--try:light-dark(#3d5c2e,#a8c69a);--watch:light-dark(#8a430e,#f0a35e);
--skip:light-dark(#5f5245,#c4b8a4);
--shell:92rem;--gutter:clamp(1rem,3.5vw,2.5rem);
--radius-panel:24px;--radius-card:20px;
--glass-shadow:0 18px 44px light-dark(rgba(20,16,14,.16),rgba(0,0,0,.55)),inset 0 1px 0 var(--glass-edge);
--glass-shadow-sm:0 8px 24px light-dark(rgba(20,16,14,.13),rgba(0,0,0,.45)),inset 0 1px 0 var(--glass-edge)}
body{background-color:var(--bg);background-image:
 radial-gradient(58rem 26rem at 8% -8rem,light-dark(rgba(179,85,46,.22),rgba(154,52,28,.36)),transparent 65%),
 radial-gradient(50rem 24rem at 96% -6rem,light-dark(rgba(255,255,255,.40),rgba(165,42,30,.30)),transparent 65%),
 radial-gradient(44rem 30rem at 50% 115%,light-dark(rgba(156,38,24,.10),rgba(138,59,18,.20)),transparent 65%);
background-attachment:fixed;background-size:auto}
::selection{background:var(--seal);color:#fff6ea}
:focus-visible{outline-color:var(--seal-text)}
@media(min-width:1100px){body::before,body::after{opacity:.32}}
main{max-width:var(--shell);padding:1.6rem var(--gutter) 4rem}
.masthead,.lane-strip .inner,.foot{max-width:var(--shell);
padding-left:var(--gutter);padding-right:var(--gutter)}

/* Masthead + lane strip: frosted glass chrome (blur bounded to chrome) */
header.site{background:var(--glass-chrome);
-webkit-backdrop-filter:blur(18px) saturate(1.25);
backdrop-filter:blur(18px) saturate(1.25);
border-bottom:1px solid var(--glass-edge-soft);
box-shadow:inset 0 1px 0 var(--glass-edge),0 10px 30px light-dark(rgba(20,16,14,.10),rgba(0,0,0,.45));
color:var(--text)}
.site-title a,header.site h1 a{color:var(--text)}
nav.primary a{color:var(--muted);border-radius:999px;min-height:44px}
nav.primary a[aria-current]{color:var(--text);background:var(--glass-raised);
box-shadow:inset 0 1px 0 var(--glass-edge),0 4px 14px light-dark(rgba(20,16,14,.12),rgba(0,0,0,.4))}
.theme-toggle{color:var(--text);border:1px solid var(--glass-edge-soft);
background:var(--glass-card);min-height:40px}
@media(hover:hover) and (pointer:fine){
nav.primary a:hover,.theme-toggle:hover{color:var(--text);background:var(--glass-raised)}}
.lane-strip{background:transparent;border-top:1px solid var(--glass-edge-soft)}
.lane-strip .inner{gap:.45rem;padding-top:.5rem;padding-bottom:.55rem}
.lane-strip a{border:1px solid var(--glass-edge-soft);background:var(--glass-card);
color:var(--text);min-height:40px}
.lane-strip a[aria-current]{background:var(--seal);color:#fff6ea;border-color:var(--seal)}
@media(hover:hover) and (pointer:fine){
.lane-strip a:hover{background:var(--glass-raised);border-color:var(--border-strong)}
.lane-strip a[aria-current]:hover{background:var(--seal);color:#fff6ea}}

/* Hero + lane hero: ink core, glass rail, rust aura */
.hero,.lane-hero{border:1px solid var(--glass-edge-soft);border-radius:var(--radius-panel);
box-shadow:var(--glass-shadow);
background:radial-gradient(34rem 18rem at 6% 0%,rgba(154,52,28,.50),transparent 65%),
radial-gradient(28rem 16rem at 97% 8%,rgba(165,42,30,.42),transparent 65%),
radial-gradient(22rem 14rem at 60% 115%,rgba(138,59,18,.40),transparent 65%),
linear-gradient(135deg,#1a110b,#060504 64%)}
.hero .kicker,.lane-hero .kicker{color:var(--gold2)}
.hero-tries{background:rgba(255,238,220,.08);border:1px solid rgba(255,240,222,.20);
border-radius:18px;-webkit-backdrop-filter:blur(14px) saturate(1.2);
backdrop-filter:blur(14px) saturate(1.2);align-self:stretch;
display:flex;flex-direction:column}
.hero-tries ul{flex:1;align-content:space-between}
.hero-tries a{background:rgba(6,5,4,.42);border:1px solid rgba(255,240,222,.14);
border-radius:12px;min-height:44px;align-items:center}
.hero-tries small{color:var(--gold2)}
@media(hover:hover) and (pointer:fine){
.hero-tries a:hover{border-color:rgba(238,192,138,.65);background:rgba(6,5,4,.62)}}
.browse a{border:1px solid var(--glass-edge-soft);background:var(--glass-card);
min-height:44px}
.hero .browse a,.lane-hero .browse a{background:rgba(255,238,220,.08);
border-color:rgba(255,240,222,.30);color:var(--cream)}
.hero .browse a strong{color:var(--gold2)}
@media(hover:hover) and (pointer:fine){
.browse a:hover{border-color:var(--seal-text);color:var(--seal-text)}
.hero .browse a:hover,.lane-hero .browse a:hover{color:#fff;border-color:var(--gold2)}}
main>h1::after,.lane-hero h1::after,.day>h2::after,.day-head::after,
article.prose h2::after{background:linear-gradient(90deg,var(--seal),var(--rust) 55%,transparent)}
.lane-hero-art{aspect-ratio:16/9;object-fit:cover;border:1px solid rgba(255,240,222,.28);
border-radius:18px;box-shadow:0 16px 38px rgba(0,0,0,.5);width:100%;max-width:none}
.lane-hero .pill{background:rgba(6,5,4,.42);border-color:rgba(255,240,222,.28);color:var(--cream)}
.lane-hero .tags-label{color:var(--gold2)}
.stat-row div{background:var(--glass-card);border:1px solid var(--glass-edge-soft);
box-shadow:inset 0 1px 0 var(--glass-edge)}
.lane-hero .stat-row div,.hero .stat-row div{background:rgba(6,5,4,.42);
border-color:rgba(238,192,138,.45)}

/* Grids: fill every row, one gutter rhythm */
.grid{gap:1.1rem;grid-template-columns:1fr}
@media(min-width:640px){.grid{grid-template-columns:repeat(2,1fr)}}
@media(min-width:1024px){.grid{grid-template-columns:repeat(3,1fr)}}
@media(min-width:1400px){.grid,.grid.today{grid-template-columns:repeat(4,1fr)}}
.day{margin-top:2.4rem}
.day>h2{margin-bottom:1.1rem}
.more{margin-top:2.6rem}

/* Cards: glass, cover edge-to-edge by construction (padding 0) */
.card{padding:0;overflow:hidden;border:1px solid var(--glass-edge-soft);
border-radius:var(--radius-card);background:var(--glass-card);
box-shadow:var(--glass-shadow-sm);gap:.5rem}
.card.lead{padding:0}
.card .cover,.card.lead .cover{width:100%;max-width:none;margin:0;
aspect-ratio:16/9;object-fit:cover;display:block;border-radius:0;
border-bottom:1px solid var(--glass-edge-soft)}
.card>*:not(.cover){margin-left:1.05rem;margin-right:1.05rem}
.card .meta{margin-top:.95rem}
.card h2,.card h3{margin-top:0}
.card p{margin-top:0}
.card .chips{margin-top:auto;margin-bottom:1rem;padding-top:.55rem}
.card-link::after{border-radius:var(--radius-card)}
.card .tagrow span{background:var(--chip-bg);border:1px solid var(--glass-edge-soft)}
.chip{background:var(--chip-bg);border:1px solid currentColor;min-height:28px;
align-items:center}
@media(hover:hover) and (pointer:fine){
.card{transition:transform .16s var(--ease-out),box-shadow .16s ease,border-color .16s ease}
.card:hover{transform:translateY(-3px);border-color:var(--border-strong);
box-shadow:0 16px 36px light-dark(rgba(20,16,14,.18),rgba(0,0,0,.6)),inset 0 1px 0 var(--glass-edge)}}
.card:active{transform:scale(.995)}

/* Lane panels: full cover art, glass caption, no lettering overlap */
.lane-panels{gap:1.1rem;margin-top:1.8rem}
.lane-panel{border:1px solid var(--glass-edge-soft);border-radius:var(--radius-card);
box-shadow:var(--glass-shadow-sm);min-height:16rem;padding:1.1rem;
justify-content:flex-end}
.lane-panel .panel-art{object-fit:cover;object-position:center;transform:none;
width:100%;height:100%;max-width:none}
.lane-panel::after{background:linear-gradient(180deg,transparent 26%,rgba(6,5,4,.90) 82%)}
.lane-panel h2{font-size:1.5rem}
.lane-panel .n{color:var(--gold2)}
@media(hover:hover) and (pointer:fine){
.lane-panel:hover{transform:translateY(-3px);
box-shadow:0 16px 36px light-dark(rgba(20,16,14,.18),rgba(0,0,0,.6))}}

/* Filters / stats / pills / tags: glass controls */
.filter-bar{background:var(--glass-card);border:1px solid var(--glass-edge-soft);
border-radius:18px;box-shadow:inset 0 1px 0 var(--glass-edge);
padding:.8rem 1rem}
.filter-bar select,.search-box input{background:var(--glass-raised);
border:1px solid var(--glass-edge-soft);border-radius:999px;color:var(--text)}
.pill,.tags a,.crumbs a,.page-dek a{background:var(--glass-card);
border:1px solid var(--glass-edge-soft);box-shadow:inset 0 1px 0 var(--glass-edge)}
@media(hover:hover) and (pointer:fine){
.pill:hover,.tags a:hover,.crumbs a:hover,.page-dek a:hover{
border-color:var(--seal-text);color:var(--seal-text);background:var(--glass-raised)}}
.tags-label{color:var(--seal-text)}
.tag-list a{background:var(--glass-card);border:1px solid var(--glass-edge-soft);
box-shadow:var(--glass-shadow-sm)}
@media(hover:hover) and (pointer:fine){
.tag-list a:hover{border-color:var(--seal-text);color:var(--seal-text)}}
.search-box input{border-radius:999px}
.search-box button{background:var(--seal);border:1px solid var(--seal);
color:#fff6ea;border-radius:999px;min-height:48px;padding:.55rem 1.4rem}

/* Tries: glass chapter rows, full-cover thumbs (16/9, never cropped text) */
.try-list{gap:1rem}
@media(min-width:1100px){.try-list{grid-template-columns:1fr 1fr}}
.try-row{background:var(--glass-card);border:1px solid var(--glass-edge-soft);
border-radius:18px;box-shadow:var(--glass-shadow-sm);padding:.85rem;
align-items:center}
.try-thumb{width:11rem;aspect-ratio:16/9;height:auto;object-fit:cover;
object-position:center;border:1px solid var(--glass-edge-soft);
border-radius:12px;max-width:none;flex:none}
.try-row .from a{color:var(--accent)}
@media(max-width:560px){.try-thumb{width:7rem}}

/* Article: panel fills shell, measure centred inside, glass */
.article-layout{max-width:none;gap:1.6rem}
@media(min-width:1100px){
.article-layout{grid-template-columns:15rem minmax(0,1fr);gap:1.6rem;
justify-content:stretch}}
article.prose{background:var(--glass-prose);border:1px solid var(--glass-edge-soft);
border-radius:var(--radius-panel);box-shadow:var(--glass-shadow);
padding:clamp(1.3rem,3.5vw,2.6rem)}
article.prose>*{max-width:74ch;margin-left:auto;margin-right:auto}
article.prose>.article-cover{max-width:none}
.article-cover{width:100%;max-width:none;aspect-ratio:16/9;object-fit:cover;
border:1px solid var(--glass-edge-soft);border-radius:18px}
.toc{background:var(--glass-card);border:1px solid var(--glass-edge-soft);
border-radius:18px;box-shadow:inset 0 1px 0 var(--glass-edge)}
@media(min-width:1100px){.toc{top:8.5rem}}
.toc a{border-radius:10px}
@media(hover:hover) and (pointer:fine){
.toc a:hover{background:var(--glass-raised);color:var(--text)}}
article.prose a{color:var(--accent);
text-decoration-color:color-mix(in srgb,var(--accent) 50%,transparent)}
article.prose a:hover{color:var(--seal-text);text-decoration-color:var(--seal-text);
background:light-dark(rgba(238,192,138,.35),rgba(238,192,138,.16))}
blockquote{border-left:3px solid var(--seal)}
.pager a{background:var(--glass-card);border:1px solid var(--glass-edge-soft);
border-radius:18px;box-shadow:var(--glass-shadow-sm)}
@media(hover:hover) and (pointer:fine){
.pager a:hover{transform:translateY(-2px);border-color:var(--border-strong)}}
.verdicts{gap:.5rem}

/* Footer: black glass band */
footer{background:light-dark(rgba(24,15,11,.94),rgba(13,9,6,.92));color:#e6d9c2;
border-top:1px solid rgba(238,192,138,.35)}
footer a{border:1px solid rgba(255,240,222,.28);background:rgba(255,238,220,.07);
color:var(--cream)}
footer a:hover{border-color:var(--gold2);color:#fff}

@media(max-width:719px){
main{padding-top:1.1rem}
.hero,.lane-hero{border-radius:20px;padding:1.3rem 1.1rem}
article.prose{padding:1.2rem 1.05rem;border-radius:20px}
.card>*:not(.cover){margin-left:.95rem;margin-right:.95rem}
nav.primary a{min-height:44px}
.lane-panel{min-height:13.5rem}}
@media(prefers-reduced-transparency:reduce){
header.site,.hero-tries{-webkit-backdrop-filter:none;backdrop-filter:none;
background:var(--surface)}
.card,.try-row,.filter-bar,.toc,.pager a,.tag-list a{background:var(--surface)}
article.prose{background:var(--surface)}}
@media(forced-colors:active){
.card,.try-row,article.prose,.toc,.filter-bar{border:1px solid CanvasText;
box-shadow:none;background:Canvas}
header.site{background:Canvas;-webkit-backdrop-filter:none;backdrop-filter:none}}



/* Pass 4.1 swarm-audit leftovers */
html{scroll-padding-top:9.5rem}
article.prose h2,article.prose h3{scroll-margin-top:9.5rem}
@media(min-width:1100px){.toc{top:9.5rem}}
.pill,.tags a,.crumbs a,.page-dek a{min-height:44px}
.lane-strip a,.theme-toggle,footer a{min-height:44px}
.toc a{min-height:44px;display:flex;align-items:center}
.day>h2{justify-content:flex-start}
.day>h2 .count{margin-left:auto}
.article-layout:not(:has(>.toc)){grid-template-columns:1fr}
@media(min-width:1100px){.try-row:last-child:nth-child(odd){grid-column:1/-1}}
@media(min-width:1760px){:root{--shell:112rem}}
@media(prefers-reduced-motion:reduce){
.card:hover,.lane-panel:hover,.pager a:hover,.pill:hover{transform:none}
@view-transition{navigation:none}}


/* Loop 1 fixes */
:root{--muted:light-dark(#54402c,#e2d2b8);
--glass-edge-soft:light-dark(rgba(122,84,48,.30),rgba(255,238,220,.20));
--border:light-dark(rgba(122,84,48,.36),rgba(255,238,220,.18))}
body::before,body::after{display:none}
@media(min-width:1760px){body::before,body::after{display:block;
left:calc((100vw - var(--shell))/2 - 3.2rem)}
body::after{left:auto;right:calc((100vw - var(--shell))/2 - 3.2rem)}}
.theme-toggle{margin-left:auto}
@media(min-width:900px){.theme-toggle{margin-left:.4rem}}
nav.primary a[aria-current]{border-radius:999px}
.lane-strip a[aria-current]::before{background:#fff6ea}
@media(min-width:900px){.lane-strip .inner{justify-content:space-between}
.lane-strip a{flex:1;justify-content:center}}
@media(max-width:899px){
nav.primary,.lane-strip .inner{-webkit-mask-image:linear-gradient(90deg,#000 calc(100% - 44px),transparent);
mask-image:linear-gradient(90deg,#000 calc(100% - 44px),transparent);
padding-right:2.5rem}}
.hero-main{display:flex;flex-direction:column}
.hero .browse{margin-top:auto;padding-top:1.2rem}
@media(max-width:1099px){.hero .browse{display:grid;grid-template-columns:1fr 1fr}
.hero .browse a{justify-content:center;text-align:center}}
.hero-tries ul{grid-auto-rows:1fr}
.hero-tries a{height:100%}
@media(min-width:980px){.hero{grid-template-columns:minmax(0,1fr) minmax(20rem,26rem)}
.lane-hero{align-items:stretch}
.lane-hero-art{height:100%;min-height:16rem}}
.lane-panel{justify-content:flex-end}
.lane-panel .n{margin-top:.45rem}
.lane-panel h2,.lane-panel p,.lane-panel .n{text-shadow:0 2px 14px rgba(0,0,0,.85)}
.lane-panel::after{background:linear-gradient(180deg,rgba(6,5,4,.18),transparent 34%,rgba(6,5,4,.93) 80%)}
.filter-bar label{flex:1 1 12rem;max-width:20rem}
.filter-bar select{flex:1;width:100%}
@media(max-width:719px){.filter-bar label{flex:1 1 100%;max-width:none}}
.grid{gap:1.1rem}
@media(min-width:1100px){.grid,.grid.today{grid-template-columns:repeat(4,1fr)}}
@media(min-width:640px) and (max-width:1099px){
.grid.flat .card:last-child:nth-child(odd){grid-column:span 2}}
@media(min-width:1100px){
.grid.flat .card:last-child:nth-child(4n+1){grid-column:span 2}
.grid.flat .card:last-child:nth-child(4n+2){grid-column:span 2}}
.card p{min-height:2.85em}
.card .tagrow{min-height:1.7rem;align-content:flex-start}
.tag-list{display:grid;grid-template-columns:repeat(auto-fill,minmax(11rem,1fr));gap:.6rem}
.tag-list a{justify-content:space-between;width:100%;min-height:48px}
main{min-height:calc(100vh - 12rem)}
.search-box{max-width:52rem}
.search-box input::placeholder{color:var(--muted);opacity:1}
.page-dek a{display:inline;padding:.1rem .2rem;border:0;background:none;
color:var(--accent);text-decoration:underline;text-underline-offset:3px;
box-shadow:none;min-height:0}
.meta{flex-wrap:wrap;row-gap:.2rem}
.cadence{white-space:nowrap}
.toc summary{min-height:44px}
@media(max-width:1099px){.toc{padding:.4rem 1rem}}
.foot{justify-content:space-between}


/* Loop 2 fixes */
body::before,body::after{display:none!important}
.lane-hero-art{height:auto;aspect-ratio:16/9;align-self:center}
.lane-strip .inner{display:grid;grid-template-columns:repeat(4,minmax(0,1fr))}
.lane-strip a{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
@media(max-width:899px){.lane-strip .inner{display:flex;overflow-x:auto}
.lane-strip a{flex:none}}
.filter-bar label{max-width:none}
@media(min-width:640px) and (max-width:1099px){.grid{grid-template-columns:repeat(2,1fr)}}
.tag-list{display:flex;flex-wrap:wrap}
.tag-list a{flex:1 1 12rem;max-width:24rem}
@media(max-width:719px){.stat-row{display:grid;grid-template-columns:repeat(3,1fr)}
.stat-row div{justify-content:center;text-align:center;flex-wrap:wrap}}
@media(min-width:1100px){.hero{grid-template-columns:minmax(0,1.35fr) minmax(22rem,30rem)}
.hero .tagline{max-width:42rem;font-size:1.25rem}}
article.prose>.meta,article.prose>h1,article.prose>.dek{max-width:74ch;
margin-left:auto;margin-right:auto;text-align:left}
.toc ol{gap:.35rem}
@media(min-width:720px) and (max-width:1099px){
.toc ol{grid-template-columns:repeat(3,1fr);display:grid}}


/* Loop 3 fixes */
@media(min-width:900px) and (max-width:1240px){
.lane-strip a{font-size:.8rem;padding:.3rem .45rem;gap:.35rem}}
.lane-hero-art{object-fit:contain;background:#0a0605}
.toc{align-self:start}
.toc summary::after{content:"\25BE";margin-left:auto;color:var(--seal-text)}
article.prose h2,article.prose h3{scroll-margin-top:0}
.filter-bar select{min-height:44px}
.try-row h3 a{display:inline-block;padding:.55rem 0}
.permalink{display:inline-flex;min-width:44px;min-height:44px;align-items:center;justify-content:center}
@media(min-width:1760px){
.hero h1{font-size:5rem}.hero .tagline{font-size:1.4rem;max-width:48rem}
.hero .browse a{min-height:52px;padding:.6rem 1.3rem;font-size:1.05rem}
.hero-tries a{padding:.8rem .9rem;font-size:1.05rem}}


@media(min-width:1760px){.hero::before{display:block;inset:auto;left:56%;top:50%;
width:19rem;height:19rem;transform:translate(-50%,-50%);filter:none;opacity:.16;
border:2.2rem solid var(--rust);border-radius:50%;
border-top-color:transparent;background:none;z-index:0}
.hero>*{position:relative;z-index:1}}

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
               (f"{BASE}/tries", lastmod(articles)),
               (f"{BASE}/topics", lastmod(articles)),
               (f"{BASE}/digests", lastmod(articles)),
               (f"{BASE}/archive", lastmod(articles)),
               (f"{BASE}/search", lastmod(articles))]
    tag_set = sorted({tag_slug(t) for a in articles for t in _tags(a)})
    entries += [(f"{BASE}/topics/{t}",
                 lastmod([a for a in articles
                          if t in [tag_slug(x) for x in _tags(a)]]))
                for t in tag_set]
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
    cream, ink, cobalt, white = (242, 232, 213), (18, 13, 10), \
        (156, 38, 24), (247, 239, 227)
    lane_rgb = [(166, 43, 26), (138, 59, 18), (158, 27, 48),
                (122, 74, 14)]  # LANES light accents, in order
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
FAVICON = ('<link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg%20xmlns%3D%27http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%27%20viewBox%3D%270%200%2064%2064%27%3E%3Crect%20width%3D%2764%27%20height%3D%2764%27%20rx%3D%279%27%20fill%3D%27%23a92c22%27%2F%3E%3Cpath%20d%3D%27M50%2020%20A20%2020%200%201%200%2054%2038%27%20fill%3D%27none%27%20stroke%3D%27%23fff3da%27%20stroke-width%3D%275.5%27%20stroke-linecap%3D%27round%27%2F%3E%3Cpath%20d%3D%27M21%2046%20L32%2019%20L43%2046%27%20fill%3D%27none%27%20stroke%3D%27%23fff3da%27%20stroke-width%3D%275%27%20stroke-linecap%3D%27round%27%20stroke-linejoin%3D%27round%27%2F%3E%3Cpath%20d%3D%27M13%2039%20C26%2034%2040%2041%2053%2034%27%20fill%3D%27none%27%20stroke%3D%27%23e7c46a%27%20stroke-width%3D%274%27%20stroke-linecap%3D%27round%27%2F%3E%3C%2Fsvg%3E">')

def logo_svg(cls="mark"):
    """Enso ring broken by a sword-slash crossbar over a brush A.
    Reads at 16px (ring + A) and at masthead size (slash + seal)."""
    return (f'<span class="{cls}" aria-hidden="true"><svg viewBox="0 0 64 64" '
            'focusable="false"><rect width="64" height="64" rx="9" '
            'fill="#9c2618"/><rect x="4" y="4" width="56" height="56" rx="6" '
            'fill="none" stroke="#fff3da" stroke-opacity=".45" '
            'stroke-width="2"/>'
            '<path d="M50 20 A20 20 0 1 0 54 38" fill="none" '
            'stroke="#fff3da" stroke-width="5.5" stroke-linecap="round"/>'
            '<path d="M21 46 L32 19 L43 46" fill="none" stroke="#fff3da" '
            'stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>'
            '<path d="M13 39 C26 34 40 41 53 34" fill="none" '
            'stroke="#eec08a" stroke-width="4" stroke-linecap="round"/>'
            '</svg></span>')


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


APP_JS = r"""(function(){
"use strict";
if(window.matchMedia("(min-width:900px)").matches){document.querySelectorAll(".toc details").forEach(function(d){d.open=true})}
function applyFilters(root){
  var selects=root.querySelectorAll("[data-filter]");
  var cards=root.querySelectorAll("[data-card]");
  var count=root.querySelector("[data-filter-count]");
  var empty=root.querySelector("[data-filter-empty]");
  function run(){
    var want={};
    selects.forEach(function(sel){want[sel.dataset.filter]=sel.value});
    var shown=0;
    cards.forEach(function(card){
      var ok=true;
      for(var k in want){
        if(!want[k])continue;
        var have=(card.dataset[k]||"").split(" ");
        if(have.indexOf(want[k])<0){ok=false;break}
      }
      card.hidden=!ok; if(ok)shown++;
    });
    root.querySelectorAll("section.day").forEach(function(sec){
      var any=false;
      sec.querySelectorAll("[data-card]").forEach(function(c){
        if(!c.hidden)any=true});
      sec.hidden=!any;
    });
    if(count)count.textContent=shown+" of "+cards.length+" "+(count.dataset.unit||"briefs");
    if(empty)empty.hidden=shown>0;
  }
  selects.forEach(function(sel){sel.addEventListener("change",run)});
  var params=new URLSearchParams(location.search);
  selects.forEach(function(sel){
    var v=params.get(sel.dataset.filter);
    if(v)sel.value=v;
  });
  run();
}
document.querySelectorAll("[data-filter-root]").forEach(applyFilters);

var form=document.querySelector("[data-search-form]");
if(form){
  var input=form.querySelector("input[type=search]");
  var results=document.querySelector("[data-search-results]");
  var status=document.querySelector("[data-search-status]");
  var index=null;
  function esc(s){return s.replace(/[&<>"']/g,function(c){
    return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]})}
  function render(q){
    if(!index)return;
    q=q.trim().toLowerCase();
    if(!q){results.innerHTML="";status.textContent=
      index.length+" briefs indexed. Type to search titles, topics and picks.";
      return}
    var terms=q.split(/\s+/);
    var hits=index.filter(function(a){
      var hay=(a.title+" "+a.dek+" "+a.lane+" "+a.tags.join(" ")+" "+
        a.headings.join(" ")).toLowerCase();
      return terms.every(function(t){return hay.indexOf(t)>-1});
    });
    status.textContent=hits.length+" result"+(hits.length===1?"":"s")+
      " for \u201c"+q+"\u201d";
    results.innerHTML=hits.map(function(a){
      return '<article class="card lane-'+a.laneKey+'">'+
      (a.cover?'<img class="cover" src="'+a.cover+'" alt="" loading="lazy" width="800" height="450">':"")+
      '<div class="meta">'+
      '<span class="lane-name">'+esc(a.lane)+'</span><time datetime="'+
      a.date+'">'+esc(a.dateLabel)+'</time>'+
      (a.cadence!=="Daily"?'<span class="cadence">'+esc(a.cadence)+
      '</span>':"")+'</div><h3><a class="card-link" href="'+a.url+'">'+
      esc(a.title)+'</a></h3><p>'+esc(a.dek)+'</p>'+
      '<div class="chips">'+
      (a.try?'<span class="chip try">try '+a.try+'</span>':"")+
      (a.watch?'<span class="chip watch">watch '+a.watch+'</span>':"")+
      '<span class="chip skip">skip '+a.skip+'</span></div></article>';
    }).join("");
  }
  fetch(form.dataset.index).then(function(r){return r.json()})
    .then(function(data){index=data;
      var q=new URLSearchParams(location.search).get("q")||"";
      input.value=q;render(q);})
    .catch(function(){status.textContent=
      "Search index failed to load. The archive lists every brief."});
  input.addEventListener("input",function(){render(input.value)});
  form.addEventListener("submit",function(e){e.preventDefault();
    render(input.value)});
}
})();"""


def app_js_href():
    digest = hashlib.sha256(APP_JS.encode()).hexdigest()[:10]
    root = "" if urlparse(BASE).path in ("", "/") else BASE
    return f"{root}/assets/app-{digest}.js", digest


def cadence(a):
    scale = _scalar(a.get("scale") or "")
    return {"weekly": "Weekly digest",
            "monthly": "Monthly digest"}.get(scale, "Daily")


def tag_slug(tag):
    return re.sub(r"[^a-z0-9]+", "-", str(tag).lower()).strip("-")


def verdict_count(a, key):
    try:
        return int(_scalar(a.get(key, 0)) or 0)
    except ValueError:
        return 0


def page(title, body, accent="#a62b1a", feed="rss.xml", canonical=None,
         description="", og_type="website", author="", published="",
         site_h1=False, extra_meta="", accent_dark="#ff8f73", current="",
         current_exact=True, modified="", section="", tags=(), app_js=False):
    def cur(key, exact=True):
        if current != key:
            return ""
        return ' aria-current="page"' if exact else ' aria-current="true"'
    nav = (f'<a href="{BASE}/"{cur("latest")}>Latest</a>'
           f'<a href="{BASE}/tries"{cur("tries")}>Tries</a>'
           f'<a href="{BASE}/topics"{cur("topics")}>Topics</a>'
           f'<a href="{BASE}/digests"{cur("digests")}>Digests</a>'
           f'<a href="{BASE}/archive"{cur("archive")}>Archive</a>'
           f'<a href="{BASE}/search"{cur("search")}>Search</a>'
           f'<a href="{BASE}/{feed}">RSS</a>')
    lane_strip = "".join(
        f'<a class="lane-{k}" style="--lane-dot:light-dark({c},{d})" '
        f'href="{BASE}/lanes/{k}"{cur(k, current_exact)}>{name}</a>'
        for k, (_, name, c, d) in LANES.items())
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
    # No author byline/meta anywhere on the site (2026-12-24).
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
<{site_tag}{site_cls}><a href="{BASE}/">{logo_svg()}{SITE}</a></{site_tag}>
<nav class="primary" aria-label="Site">{nav}</nav>{theme_btn}</div>
<div class="lane-strip"><div class="inner">
<nav aria-label="Lanes" style="display:contents">{lane_strip}</nav>
</div></div></header>
<main id="main" tabindex="-1">{body}</main>
<footer><div class="foot"><span>{SITE} — {TAGLINE}</span>
<span><a href="{BASE}/tries">Tries</a> · <a href="{BASE}/topics">Topics</a> · <a href="{BASE}/archive">Archive</a> · <a href="{BASE}/search">Search</a> · <a href="{BASE}/rss.xml">RSS</a></span></div></footer>
{_THEME_BODY}
{('<script src="' + app_js_href()[0] + '" defer></script>') if app_js else ''}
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
    data["author"] = {"@type": "Organization", "name": SITE}
    if tags:
        data["keywords"] = ", ".join(tags)
    payload = (json.dumps(data, ensure_ascii=False, sort_keys=True)
               .replace("<", "\\u003c").replace(">", "\\u003e")
               .replace("&", "\\u0026"))
    return f'<script type="application/ld+json">{payload}</script>'


_COVER_PAL = {
    # lane -> variants (bg1, bg2, accent, accent2, title ink, paper?)
    # Pass 4: black, dark rust, ink red only. Lanes differ by hue step
    # inside the family + composition, never rainbow.
    "claude-code-agents": [
        ("#0a0505", "#1c0a08", "#ff8f73", "#e0654a", "#f7efe3", False),
        ("#120806", "#2a0f0a", "#e0654a", "#eec08a", "#f7efe3", False),
        ("#060504", "#180d0a", "#ff9d7a", "#a52a1e", "#f7efe3", False),
        ("#f2e4cf", "#e4cba6", "#a62b1a", "#8a3b12", "#2a1208", True),
    ],
    "skills-plugins-mcp": [
        ("#0d0704", "#241106", "#eda06a", "#c96a2e", "#f7efe3", False),
        ("#120806", "#2e1608", "#eec08a", "#eda06a", "#f7efe3", False),
        ("#080505", "#1e0f08", "#e08a4e", "#a52a1e", "#f7efe3", False),
        ("#efe0c6", "#dec39c", "#8a3b12", "#9c2618", "#2a1608", True),
    ],
    "design-ui-agents": [
        ("#0d0407", "#260812", "#fb8a94", "#e0654a", "#f7efe3", False),
        ("#12050a", "#2c0a14", "#f2707e", "#eec08a", "#f7efe3", False),
        ("#070405", "#1c0810", "#ff8a70", "#9e1b30", "#f7efe3", False),
        ("#f2e2d2", "#e3c2ac", "#9e1b30", "#8a3b12", "#2a0d12", True),
    ],
    "workflow-optimization": [
        ("#0c0803", "#241806", "#e8bd7d", "#eda06a", "#f7efe3", False),
        ("#100a05", "#2a1c08", "#eec08a", "#c96a2e", "#f7efe3", False),
        ("#070504", "#1c1206", "#dfae6e", "#a52a1e", "#f7efe3", False),
        ("#efe3c8", "#dfc79e", "#7a4a0e", "#9c2618", "#2a1a05", True),
    ],
}


def _cover_art(rng, tpl, acc, acc2, paper):
    """Murim motifs, original geometry only. 800x450 canvas."""
    ink = "#241d12" if paper else "#05070a"
    glow = f'filter="url(#b)"'
    o = []
    if tpl == 0:  # moon over layered mountains
        mx, my = rng.randint(520, 680), rng.randint(80, 150)
        o.append(f'<circle cx="{mx}" cy="{my}" r="86" fill="{acc}" opacity=".9"/>'
                 f'<circle cx="{mx}" cy="{my}" r="130" fill="{acc}" opacity=".28" {glow}/>')
        for i, (base, op) in enumerate(((300, .45), (345, .65), (392, .9))):
            pts = " ".join(f"{x},{base - rng.randint(0, 90)}"
                           for x in range(-40, 881, 115))
            o.append(f'<polygon points="{pts} 840,450 -40,450" fill="{ink}" opacity="{op}"/>')
        o.append(f'<path d="M{mx-150} {my+120} q60 -26 120 0 q60 26 130 2" stroke="{acc2}" stroke-width="5" fill="none" stroke-linecap="round" opacity=".8"/>')
    elif tpl == 1:  # great wave arcs
        for i in range(7):
            r = 90 + i * 62
            o.append(f'<path d="M{-80+i*26} 470 A{r} {r} 0 0 1 {r-40} {450-r}" fill="none" stroke="{acc if i % 2 else acc2}" stroke-width="{13-i}" opacity="{.85-i*.09:.2f}" stroke-linecap="round"/>')
        o.append(f'<circle cx="{rng.randint(600,700)}" cy="105" r="52" fill="{acc2}" opacity=".9"/>')
        for _ in range(26):
            o.append(f'<circle cx="{rng.randint(30,770)}" cy="{rng.randint(30,300)}" r="{rng.randint(2,6)}" fill="{acc}" opacity=".65"/>')
    elif tpl == 2:  # sword slash diagonal + speed lines
        o.append(f'<polygon points="0,450 800,60 800,450" fill="{ink}" opacity=".55"/>')
        o.append(f'<path d="M-20 430 L820 40" stroke="{acc}" stroke-width="16" stroke-linecap="round"/>'
                 f'<path d="M-20 448 L820 58" stroke="{acc2}" stroke-width="5" stroke-linecap="round" opacity=".85"/>')
        for i in range(9):
            y = 60 + i * 42 + rng.randint(-8, 8)
            x = rng.randint(380, 620)
            o.append(f'<path d="M{x} {y} L{x+rng.randint(90,200)} {y-rng.randint(18,44)}" stroke="{acc}" stroke-width="4" stroke-linecap="round" opacity=".55"/>')
        o.append(f'<circle cx="640" cy="330" r="120" fill="{acc}" opacity=".30" {glow}/>')
    elif tpl == 3:  # enso ring + aura
        cx, cy = rng.randint(560, 660), rng.randint(150, 220)
        o.append(f'<circle cx="{cx}" cy="{cy}" r="165" fill="{acc}" opacity=".30" {glow}/>')
        o.append(f'<path d="M{cx+118} {cy-88} A148 148 0 1 0 {cx+140} {cy+52}" fill="none" stroke="{acc}" stroke-width="30" stroke-linecap="round" opacity=".92"/>')
        o.append(f'<path d="M{cx-90} {cy+40} C{cx-20} {cy+8} {cx+60} {cy+58} {cx+128} {cy+18}" stroke="{acc2}" stroke-width="9" fill="none" stroke-linecap="round"/>')
        for _ in range(18):
            o.append(f'<circle cx="{rng.randint(20,780)}" cy="{rng.randint(20,430)}" r="{rng.randint(2,5)}" fill="{acc2}" opacity=".6"/>')
    elif tpl == 4:  # manhwa panel split
        split = rng.randint(430, 540)
        o.append(f'<polygon points="{split},0 800,0 800,450 {split-130},450" fill="{ink}" opacity=".62"/>')
        o.append(f'<path d="M{split} 0 L{split-130} 450" stroke="{acc}" stroke-width="7"/>')
        o.append(f'<circle cx="{split+150}" cy="140" r="74" fill="{acc2}" opacity=".9"/>')
        for i in range(5):
            y = 280 + i * 34
            o.append(f'<path d="M{split-40+i*18} {y} L800 {y-46}" stroke="{acc}" stroke-width="5" opacity=".5" stroke-linecap="round"/>')
        o.append(f'<rect x="0" y="398" width="800" height="52" fill="{ink}" opacity=".7"/>')
    elif tpl == 5:  # gate pillars + hanging moon
        for x in (560, 680):
            o.append(f'<rect x="{x}" y="90" width="34" height="360" fill="{ink}" opacity=".88"/>')
        o.append(f'<path d="M520 96 C620 66 720 66 790 92 L790 122 C700 98 610 98 520 124 Z" fill="{ink}" opacity=".92"/>')
        o.append(f'<circle cx="622" cy="215" r="58" fill="{acc}" opacity=".95"/>'
                 f'<circle cx="622" cy="215" r="105" fill="{acc}" opacity=".28" {glow}/>')
        o.append(f'<path d="M0 420 C200 398 420 430 800 404 L800 450 L0 450 Z" fill="{ink}" opacity=".8"/>')
        for _ in range(14):
            o.append(f'<circle cx="{rng.randint(20,500)}" cy="{rng.randint(24,240)}" r="{rng.randint(2,4)}" fill="{acc2}" opacity=".7"/>')
    elif tpl == 6:  # rain / aura vertical strokes
        for i in range(34):
            x = rng.randint(0, 800); y = rng.randint(-40, 320)
            ln = rng.randint(50, 150)
            o.append(f'<path d="M{x} {y} L{x-14} {y+ln}" stroke="{acc if i % 3 else acc2}" stroke-width="{rng.randint(3,7)}" stroke-linecap="round" opacity="{rng.uniform(.25,.8):.2f}"/>')
        o.append(f'<ellipse cx="620" cy="400" rx="300" ry="90" fill="{acc}" opacity=".32" {glow}/>')
        o.append(f'<path d="M0 416 C220 394 480 428 800 400 L800 450 L0 450 Z" fill="{ink}" opacity=".82"/>')
    else:  # big brush glyph stroke + rays
        cx, cy = 615, 205
        for i in range(12):
            import math
            ang = i * math.pi / 6 + rng.uniform(-.06, .06)
            x2 = cx + 340 * math.cos(ang); y2 = cy + 340 * math.sin(ang)
            o.append(f'<path d="M{cx} {cy} L{x2:.0f} {y2:.0f}" stroke="{acc}" stroke-width="10" opacity=".20" stroke-linecap="round"/>')
        o.append(f'<path d="M{cx-95} {cy+130} C{cx-40} {cy-40} {cx+30} {cy-120} {cx+95} {cy-150}" stroke="{acc}" stroke-width="34" fill="none" stroke-linecap="round" opacity=".92"/>')
        o.append(f'<path d="M{cx-120} {cy+30} C{cx-30} {cy-6} {cx+70} {cy+44} {cx+135} {cy-6}" stroke="{acc2}" stroke-width="13" fill="none" stroke-linecap="round"/>')
        o.append(f'<circle cx="{cx}" cy="{cy}" r="150" fill="{acc2}" opacity=".22" {glow}/>')
    # ink splatter, every template
    for _ in range(16):
        o.append(f'<circle cx="{rng.randint(0,800)}" cy="{rng.randint(0,450)}" r="{rng.randint(1,5)}" fill="{acc}" opacity="{rng.uniform(.25,.75):.2f}"/>')
    return "".join(o)


def cover_svg(a, art_only=False):
    """Deterministic murim cover: 8 compositions x 4 lane palettes,
    seeded by slug+lane+verdicts. Adjacent articles differ in template,
    palette and geometry. SVG only, few KB, cached; og:image stays PNG."""
    import random
    title = str(a["title"]).strip()
    seed_src = f"{a['slug']}|{a['lane']}|{a.get('try')}|{a.get('watch')}"
    seed = int(hashlib.sha256(seed_src.encode()).hexdigest()[:12], 16)
    rng = random.Random(seed)
    pals = _COVER_PAL[a["lane"]]
    bg1, bg2, acc, acc2, ink_text, paper = pals[3 if seed % 8 == 7 else (seed >> 5) % 3]
    tpl = seed % 8
    words, lines, cur = title.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > 23 and cur:
            lines.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur:
        lines.append(cur)
    lines = lines[:3]
    size = 47 if max(len(x) for x in lines) <= 20 else 41
    tspans = "".join(
        f'<tspan x="54" dy="{0 if i == 0 else size + 9}">'
        f'{html.escape(ln)}</tspan>' for i, ln in enumerate(lines))
    cad = cadence(a)
    meta = f"{LANE_SHORT[a['lane']]} · {_fmt_date(a['date'])}"
    if cad != "Daily":
        meta += f" · {cad.split()[0]}"
    tries = verdict_count(a, "try")
    pips = "".join(
        f'<circle cx="{58 + i * 26}" cy="402" r="8" fill="{acc}"/>'
        for i in range(min(tries, 6)))
    scrim = "#f6ecd4" if paper else "#04060a"
    if art_only:
        return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 450" aria-hidden="true">
<defs><filter id="b" x="-40%" y="-40%" width="180%" height="180%">
<feGaussianBlur stdDeviation="42"/></filter>
<linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="{bg2}"/><stop offset="1" stop-color="{bg1}"/>
</linearGradient></defs>
<rect width="800" height="450" fill="url(#g)"/>
{_cover_art(rng, tpl, acc, acc2, paper)}
<rect x="14" y="14" width="772" height="422" fill="none" stroke="{acc}" stroke-opacity=".4" stroke-width="3"/>
</svg>"""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 450" role="img" aria-label="{html.escape(title, quote=True)}">
<defs><filter id="b" x="-40%" y="-40%" width="180%" height="180%">
<feGaussianBlur stdDeviation="42"/></filter>
<linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="{bg2}"/><stop offset="1" stop-color="{bg1}"/>
</linearGradient>
<linearGradient id="s" x1="0" y1="0" x2="1" y2="0">
<stop offset="0" stop-color="{scrim}" stop-opacity=".88"/>
<stop offset=".62" stop-color="{scrim}" stop-opacity=".45"/>
<stop offset="1" stop-color="{scrim}" stop-opacity="0"/>
</linearGradient></defs>
<rect width="800" height="450" fill="url(#g)"/>
{_cover_art(rng, tpl, acc, acc2, paper)}
<rect width="800" height="450" fill="url(#s)"/>
<rect x="14" y="14" width="772" height="422" fill="none" stroke="{acc}" stroke-opacity=".55" stroke-width="3"/>
<text x="54" y="72" font-family="Georgia,serif" font-size="24" font-weight="700" fill="{acc}" letter-spacing="3">{html.escape(meta.upper())}</text>
<path d="M54 92 C150 84 260 98 360 88" stroke="{acc2}" stroke-width="6" fill="none" stroke-linecap="round"/>
<text x="54" y="168" style="paint-order:stroke" stroke="{scrim}" stroke-width="6" font-family="Georgia,serif" font-size="{size}" font-weight="800" fill="{ink_text}">{tspans}</text>
{pips}
<g transform="translate(692 356) rotate(-4)"><rect width="64" height="64" rx="8" fill="#9c2618"/>
<path d="M50 16 A16 16 0 1 0 54 32" fill="none" stroke="#fff3da" stroke-width="4.5" stroke-linecap="round"/>
<path d="M20 46 L32 18 L44 46" fill="none" stroke="#fff3da" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M11 39 C24 34 40 41 54 33" fill="none" stroke="#eec08a" stroke-width="3.5" stroke-linecap="round"/></g>
</svg>"""

def cover_url(a, art=False):
    root = "" if urlparse(BASE).path in ("", "/") else BASE
    return f"{root}/covers/{a['slug']}{'-art' if art else ''}.svg"


def card(a, heading=3, lead=False):
    emoji, name, color, _dark = LANES[a["lane"]]
    dek = _scalar(a.get("dek") or "")
    dek_html = f"<p>{html.escape(dek)}</p>" if dek else ""
    cls = "card lead" if lead else "card"
    cad = cadence(a)
    cad_html = (f'<span class="cadence">{cad}</span>'
                if cad != "Daily" else "")
    tags = _tags(a)
    tag_html = ("".join(f"<span>{html.escape(t)}</span>" for t in tags[:3]))
    tag_row = f'<div class="tagrow">{tag_html}</div>' if tag_html else ""
    data = (f'data-card data-lane="{a["lane"]}" '
            f'data-cadence="{cad.split()[0].lower()}" '
            f'data-verdict="{"try" if verdict_count(a, "try") else "watch"}" '
            f'data-tags="{" ".join(tag_slug(t) for t in tags)}"')
    return f"""<article class="{cls} lane-{a['lane']}" {data}>
<img class="cover" src="{cover_url(a)}" alt="" loading="lazy" width="800" height="450">
<div class="meta">
<span class="lane-name">{LANE_SHORT[a['lane']]}</span>{cad_html}
<time datetime="{a['date']}">{_fmt_date(a['date'])}</time></div>
<h{heading}><a class="card-link" href="{article_url(a)}">{html.escape(str(a['title']))}</a></h{heading}>
{dek_html}{tag_row}<div class="chips">{chips(a)}</div></article>"""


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
        creator = f"<dc:creator>{_x(SITE)}</dc:creator>"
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
    return ('<nav class="toc" aria-label="Contents"><details>'
            "<summary>Contents</summary><ol>" + "".join(items)
            + "</ol></details></nav>")


def _day_groups(arts, heading=2, lead_first=False, flat=False):
    if flat:
        # No day-head rows: a 1-brief day stranded its card in a 4-col
        # row (pass-3 defect). Date prints on each card; rows fill.
        return ('<div class="grid flat">'
                + "".join(card(a, heading) for a in arts)
                + "</div>") if arts else ""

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
/search-index.json
  Cache-Control: public, max-age=300, stale-while-revalidate=3600
/covers/*
  Cache-Control: public, max-age=86400, stale-while-revalidate=604800
/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
"""


def favicon_ico():
    """64x64 ICO wrapping a PNG (cobalt square, white A) so clients
    that request /favicon.ico get 200, not a 14 KB 404 page."""
    size, cobalt, white = 64, (169, 44, 34), (255, 243, 218)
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


def filter_bar(articles, lane=True, cadence_f=True, verdict=True, unit="briefs", total=None):
    opts = []
    if lane:
        o = "".join(f'<option value="{k}">{LANE_SHORT[k]}</option>'
                    for k in LANES)
        opts.append(f'<label>Lane<select data-filter="lane">'
                    f'<option value="">All lanes</option>{o}</select></label>')
    if cadence_f:
        opts.append('<label>Cadence<select data-filter="cadence">'
                    '<option value="">Daily + digests</option>'
                    '<option value="daily">Daily only</option>'
                    '<option value="weekly">Weekly digests</option>'
                    '<option value="monthly">Monthly digests</option>'
                    '</select></label>')
    if verdict:
        opts.append('<label>Verdict<select data-filter="verdict">'
                    '<option value="">Any verdict</option>'
                    '<option value="try">Has a try</option>'
                    '<option value="watch">Watch-only</option>'
                    '</select></label>')
    return ('<div class="filter-bar">' + "".join(opts)
            + f'<span class="filter-count" data-filter-count '
              f'data-unit="{unit}">'
              f'{total if total is not None else len(articles)} of '
              f'{total if total is not None else len(articles)} {unit}</span></div>'
            '<p class="empty" data-filter-empty hidden>'
            'No briefs match those filters.</p>')


_VERDICT_RE = re.compile(
    r"^\*\*Verdict: (try(?: first| second| third)?|watch),?\s*"
    r"(?:\d+\.\s*)?(.+?)\*\*\s*·\s*Effort:\s*(.+?)\s*·\s*"
    r"Evidence:\s*(.+)$", re.M)


def verdict_items(a, kind="try"):
    body = clean_body(a["body"], str(a["title"]), a["lane"])
    out = []
    for verdict, name, effort, evidence in _VERDICT_RE.findall(body):
        if verdict.startswith(kind):
            clean = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", name)
            clean = re.sub(r"[*_`]", "", clean).strip()
            out.append((clean, effort.strip(), evidence.strip()))
    return out


def build_into(out, articles, source_hashes=None):
    (out / "articles").mkdir(parents=True)
    (out / "lanes").mkdir()
    (out / "feeds").mkdir()
    (out / "assets").mkdir()
    (out / "topics").mkdir()
    (out / "covers").mkdir()
    href, digest = css_href()
    css_text = re.sub(r"/\*.*?\*/", "", CSS, flags=re.S) + lane_css()
    (out / "assets" / f"site-{digest}.css").write_text(
        css_text, encoding="utf-8")
    (out / "assets" / f"app-{app_js_href()[1]}.js").write_text(
        APP_JS, encoding="utf-8")
    (out / "_headers").write_text(_headers(), encoding="utf-8")
    (out / "favicon.ico").write_bytes(favicon_ico())
    for a in articles:
        (out / "covers" / f"{a['slug']}.svg").write_text(
            cover_svg(a), encoding="utf-8")
        (out / "covers" / f"{a['slug']}-art.svg").write_text(
            cover_svg(a, art_only=True), encoding="utf-8")
    for idx, a in enumerate(articles):
        emoji, name, color, dark = LANES[a["lane"]]
        author = ""
        tags = _tags(a)
        tags_html = ('<p class="tags"><span class="tags-label">Topics</span>'
                     + "".join(
            f'<a class="pill" href="{BASE}/topics/{tag_slug(t)}">'
            f'{html.escape(t)}</a>'
            for t in tags) + "</p>" if tags else "")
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
        tagset = {tag_slug(t) for t in tags}
        related = [x for x in articles if x is not a and
                   tagset & {tag_slug(t) for t in _tags(x)}]
        related.sort(key=lambda x: (
            -len(tagset & {tag_slug(t) for t in _tags(x)}),
            ))
        more_arts = (related + [x for x in articles
                                if x["lane"] == a["lane"]
                                and x is not a and x not in related])[:4]
        more = ""
        if more_arts:
            more = (f'<section class="more"><h2>Related briefs</h2>'
                    f'<div class="grid">'
                    + "".join(card(x, 3) for x in more_arts)
                    + "</div></section>")
        cad = cadence(a)
        cad_html = (f'<span class="cadence">{cad}</span>'
                    if cad != "Daily" else "")
        body = f"""<nav class="crumbs" aria-label="Breadcrumb">
<a href="{BASE}/">Latest</a><span aria-hidden="true">/</span>
<a href="{BASE}/lanes/{a['lane']}">{LANE_SHORT[a['lane']]}</a>
<span aria-hidden="true">/</span><span>{_fmt_date(a['date'])}</span></nav>
<div class="article-layout">{_toc(body_html)}
<article class="prose lane-{a['lane']}"><div class="meta">
<span class="lane-name">{name}</span>{cad_html}
<time datetime="{a['date']}">{_fmt_date(a['date'])}</time>
<span>{read_min} min read</span>{updated_html}{author}</div>
<h1>{html.escape(str(a['title']))}</h1>
{dek_html}<img class="article-cover" src="{cover_url(a)}" alt="" width="800" height="450"><div class="verdicts">{chips(a)}</div>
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
            current=a["lane"], current_exact=False, app_js=True),
            encoding="utf-8")
    for lane, (emoji, name, color, dark) in LANES.items():
        lane_arts = [a for a in articles if a["lane"] == lane]
        lane_tries = sum(verdict_count(a, "try") for a in lane_arts)
        lane_tags = sorted({t for a in lane_arts for t in _tags(a)})
        tag_links = " · ".join(
            f'<a href="{BASE}/topics/{tag_slug(t)}">{html.escape(t)}</a>'
            for t in lane_tags)
        tag_chips = "".join(
            f'<a class="pill" href="{BASE}/topics/{tag_slug(t)}">'
            f'{html.escape(t)}</a>' for t in lane_tags)
        lane_body = (
            f'<section class="lane-hero lane-{lane}">'
            + (f'<img class="lane-hero-art" src="{cover_url(lane_arts[0])}" alt="" width="800" height="450">' if lane_arts else "")
            + f'<div class="lane-hero-main"><p class="kicker">'
            f'Lane</p><h1>{name}</h1>'
            f'<p class="page-dek">{len(lane_arts)} briefs, newest first.</p>'
            f'<div class="stat-row"><div><b>{len(lane_arts)}</b>'
            f'<span>briefs</span></div><div><b>{lane_tries}</b>'
            f'<span>tries</span></div><div><b>'
            f'{sum(cadence(a) != "Daily" for a in lane_arts)}</b>'
            f'<span>digest{'s' if sum(cadence(a) != 'Daily' for a in lane_arts) != 1 else ''}</span></div></div>'
            f'<nav class="browse" aria-label="Lane actions">'
            f'<a href="{BASE}/tries?lane={lane}">Tries in this lane</a>'
            f'<a href="{BASE}/feeds/{lane}.xml">RSS for this lane</a>'
            f'<a href="{BASE}/topics">All topics</a></nav>'
            + (f'<p class="tags"><span class="tags-label">Topics</span>'
               f'{tag_chips}</p>' if tag_chips else "")
            + '</div></section>'
            + '<div data-filter-root>'
            + filter_bar(lane_arts, lane=False)
            + (_day_groups(lane_arts, heading=2, flat=True)
               or "<p>No articles yet.</p>") + "</div>")
        (out / "lanes" / f"{lane}.html").write_text(page(
            name, lane_body, color, f"feeds/{lane}.xml",
            canonical=f"{BASE}/lanes/{lane}",
            accent_dark=dark, current=lane, app_js=True,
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
        today_try_rows = "".join(
            f'<li><a href="{article_url(a)}"><span>{html.escape(n)}</span>'
            f'<small>{LANE_SHORT[a["lane"]]}</small></a></li>'
            for a in today_arts for n, _e, _v in verdict_items(a, "try"))
        hero = f"""<section class="hero"><div class="hero-main">
<p class="kicker">{_fmt_date(latest)} · {len(today_arts)} briefs · {tries} to try</p>
<h1>{_rel_date(latest)}&rsquo;s briefs</h1>
<p class="tagline">{TAGLINE} Verdicts first, evidence attached,
nothing padded.</p>
<nav class="browse" aria-label="Browse">
<a href="{BASE}/tries"><strong>{tries}</strong> tries today</a>
<a href="{BASE}/topics">Browse topics</a>
<a href="{BASE}/digests">Weekly digests</a>
<a href="{BASE}/search">Search briefs</a></nav></div>
<aside class="hero-tries" aria-label="Tries in the latest briefs">
<h2>Worth trying</h2><ul>{today_try_rows or "<li>Quiet day.</li>"}</ul>
</aside></section>
<div class="grid today">{"".join(card(a, 2, lead=True) for a in today_arts)}</div>
<section class="lane-panels" aria-label="Lanes">{"".join(
    f'<a class="lane-panel lane-{k}" href="{BASE}/lanes/{k}">'
    + (f'<img class="panel-art" src="{cover_url(next(x for x in articles if x["lane"] == k), art=True)}" alt="" loading="lazy" width="800" height="450">'
       if any(x["lane"] == k for x in articles) else "")
    + f'<span class="glyph" aria-hidden="true">{LANE_SHORT[k][0]}</span>'
    f'<h2>{LANE_SHORT[k]}</h2><p>{name}</p>'
    f'<span class="n">{sum(x["lane"] == k for x in articles)} briefs · '
    f'{sum(verdict_count(x, "try") for x in articles if x["lane"] == k)} tries</span></a>'
    for k, (_, name, _c, _d) in LANES.items())}</section>
{_day_groups(earlier[:12], heading=2)}
<p class="page-dek"><a href="{BASE}/archive">All briefs in the archive</a></p>"""
    else:
        hero = "<h1>Latest</h1><p>No articles yet.</p>"
    (out / "index.html").write_text(page(
        "Latest", hero, canonical=f"{BASE}/", current="latest",
        site_h1=False),
        encoding="utf-8")
    (out / "archive.html").write_text(page(
        "Archive", "<h1>Archive</h1>"
        f'<p class="page-dek">Every brief, newest first. '
        f'{len(articles)} articles. Filter by lane, cadence or verdict, '
        f'or <a href="{BASE}/search">search by topic</a>.</p>'
        '<div data-filter-root>' + filter_bar(articles)
        + (_day_groups(articles, heading=2, flat=True) or "<p>No articles yet.</p>")
        + "</div>",
        canonical=f"{BASE}/archive", current="archive", app_js=True,
        description=f"Every brief from {SITE}, newest first."),
        encoding="utf-8")

    # ---- Tries: verdict-first, item level ----
    try_rows = []
    for a in articles:
        for name_, effort, evidence in verdict_items(a, "try"):
            try_rows.append((a, name_, effort, evidence))
    latest_date = str(articles[0]["date"]) if articles else ""
    week_ago = ""
    if latest_date:
        week_ago = (datetime.date.fromisoformat(latest_date)
                    - datetime.timedelta(days=6)).isoformat()
    today_tries = sum(1 for a, *_ in try_rows
                      if str(a["date"]) == latest_date)
    week_tries = sum(1 for a, *_ in try_rows
                     if str(a["date"]) >= week_ago)
    sections, seen_dates = [], []
    for a, name_, effort, evidence in try_rows:
        if str(a["date"]) not in seen_dates:
            seen_dates.append(str(a["date"]))
    for date in seen_dates:
        rows = []
        for a, name_, effort, evidence in try_rows:
            if str(a["date"]) != date:
                continue
            rows.append(
                f'<li class="try-row lane-{a["lane"]}" data-card '
                f'data-lane="{a["lane"]}" '
                f'data-cadence="{cadence(a).split()[0].lower()}" '
                f'data-verdict="try">'
                f'<img class="try-thumb" src="{cover_url(a, art=True)}" alt="" '
                f'loading="lazy" width="800" height="450">'
                f'<div class="try-main"><div class="meta">'
                f'<span class="lane-name">{LANE_SHORT[a["lane"]]}</span>'
                + (f'<span class="cadence">{cadence(a)}</span>'
                   if cadence(a) != "Daily" else "")
                + f'</div><h3><a href="{article_url(a)}">'
                  f'{html.escape(name_)}</a></h3>'
                  f'<p class="from">Effort: {html.escape(effort)} · '
                  f'Evidence: {html.escape(evidence)} · from '
                  f'<a href="{article_url(a)}">'
                  f'{html.escape(str(a["title"]))}</a></p></div></li>')
        sections.append(
            f'<section class="day"><h2>{_rel_date(date)}'
            f'<span class="count">{_fmt_date(date)} · {len(rows)} '
            f'{"try" if len(rows) == 1 else "tries"}</span></h2>'
            f'<ul class="try-list">{"".join(rows)}</ul></section>')
    tries_body = (
        "<h1>Tries</h1>"
        '<p class="page-dek">Every pick worth trying, across all four '
        'lanes, newest first. Each links to the brief with the evidence '
        'and the countercase.</p>'
        f'<div class="stat-row"><div><b>{today_tries}</b>'
        f'<span>tries in the latest briefs</span></div>'
        f'<div><b>{week_tries}</b><span>tries in the last 7 days</span>'
        f'</div><div><b>{len(try_rows)}</b><span>tries all time</span>'
        f'</div></div>'
        '<div data-filter-root>'
        + filter_bar(articles, verdict=False, unit='tries', total=len(try_rows))
        + ("".join(sections) or '<p class="empty">No tries yet.</p>')
        + "</div>")
    (out / "tries.html").write_text(page(
        "Tries", tries_body, canonical=f"{BASE}/tries",
        current="tries", app_js=True,
        description=f"Every try verdict from {SITE}, across all lanes."),
        encoding="utf-8")

    # ---- Topics index + per-tag pages ----
    from collections import Counter
    tag_counts = Counter()
    tag_names = {}
    for a in articles:
        for t in _tags(a):
            tag_counts[tag_slug(t)] += 1
            tag_names.setdefault(tag_slug(t), t)
    tag_items = "".join(
        f'<li><a href="{BASE}/topics/{slug}">{html.escape(tag_names[slug])}'
        f'<span class="n">{n}</span></a></li>'
        for slug, n in sorted(tag_counts.items(),
                              key=lambda kv: (-kv[1], kv[0])))
    (out / "topics.html").write_text(page(
        "Topics",
        "<h1>Topics</h1>"
        '<p class="page-dek">Briefs grouped by topic across lanes. '
        'Counts show how often a topic has come up.</p>'
        f'<ul class="tag-list">{tag_items}</ul>'
        '<section class="day"><h2>Latest briefs</h2>'
        '<div class="grid">' + "".join(card(a, 3) for a in articles[:4])
        + '</div></section>',
        canonical=f"{BASE}/topics", current="topics",
        description=f"Topics covered by {SITE}."),
        encoding="utf-8")
    for slug in sorted(tag_counts):
        tagged = [a for a in articles
                  if slug in [tag_slug(t) for t in _tags(a)]]
        body = (f'<nav class="crumbs" aria-label="Breadcrumb">'
                f'<a href="{BASE}/topics">Topics</a>'
                f'<span aria-hidden="true">/</span>'
                f'<span>{html.escape(tag_names[slug])}</span></nav>'
                f'<h1>{html.escape(tag_names[slug])}</h1>'
                f'<p class="page-dek">{len(tagged)} briefs tagged '
                f'{html.escape(tag_names[slug])}, newest first.</p>'
                '<div data-filter-root>'
                + filter_bar(tagged)
                + _day_groups(tagged, heading=2, flat=True) + "</div>")
        (out / "topics" / f"{slug}.html").write_text(page(
            tag_names[slug], body, canonical=f"{BASE}/topics/{slug}",
            current="topics", app_js=True,
            description=f"Briefs tagged {tag_names[slug]} from {SITE}."),
            encoding="utf-8")

    # ---- Digests ----
    digests = [a for a in articles if cadence(a) != "Daily"]
    (out / "digests.html").write_text(page(
        "Digests",
        "<h1>Digests</h1>"
        '<p class="page-dek">Weekly and monthly roundups: what survived '
        'the week, what aged badly, and what to check next. Daily '
        'briefs live in the <a href="' + BASE + '/archive">archive</a>.</p>'
        '<div data-filter-root>'
        + filter_bar(digests, cadence_f=False)
        + (_day_groups(digests, heading=2, flat=True)
           or '<p class="empty">No digests yet.</p>') + "</div>",
        canonical=f"{BASE}/digests", current="digests", app_js=True,
        description=f"Weekly and monthly digests from {SITE}."),
        encoding="utf-8")

    # ---- Search page + index ----
    search_body = (
        "<h1>Search</h1>"
        '<p class="page-dek">Search titles, topics and picks across '
        'every brief.</p>'
        f'<form class="search-box" data-search-form '
        f'data-index="/search-index.json" role="search">'
        '<label class="sr-only" for="q">Search briefs</label>'
        '<input id="q" name="q" type="search" autocomplete="off" '
        'placeholder="Try: mcp, checker, cache">'
        '<button type="submit">Search</button></form>'
        '<p class="filter-count" data-search-status role="status">'
        'Loading the index…</p>'
        '<nav class="browse" aria-label="Popular searches">'
        + "".join(f'<a href="{BASE}/search?q={q}">{q}</a>'
                  for q in ("mcp", "checker", "cache", "permissions",
                            "skills", "agents"))
        + '</nav>'
        '<div class="grid" data-search-results></div>'
        '<section class="day"><h2>Latest briefs</h2>'
        '<div class="grid">'
        + "".join(card(a, 3) for a in articles[:4])
        + '</div></section>'
        '<noscript><p class="empty">Search needs JavaScript. '
        f'The <a href="{BASE}/archive">archive</a> and '
        f'<a href="{BASE}/topics">topics</a> list every brief.</p>'
        '</noscript>')
    (out / "search.html").write_text(page(
        "Search", search_body, canonical=f"{BASE}/search",
        current="search", app_js=True,
        description=f"Search every brief from {SITE}."),
        encoding="utf-8")
    index = []
    for a in articles:
        heads = re.findall(r"(?m)^#{2,3}\s+(.+)$", a["body"])
        heads = [re.sub(r"[*_`]", "", h).strip() for h in heads]
        picks = [n for n, _, _ in verdict_items(a, "try")]
        picks += [n for n, _, _ in verdict_items(a, "watch")]
        index.append({
            "title": str(a["title"]), "dek": _scalar(a.get("dek") or ""),
            "lane": LANE_SHORT[a["lane"]], "laneKey": a["lane"],
            "date": str(a["date"]), "dateLabel": _fmt_date(a["date"]),
            "cadence": cadence(a), "tags": _tags(a),
            "try": verdict_count(a, "try"),
            "watch": verdict_count(a, "watch"),
            "skip": verdict_count(a, "skip"),
            "url": article_url(a), "cover": cover_url(a),
            "headings": heads + picks,
        })
    (out / "search-index.json").write_text(
        json.dumps(index, ensure_ascii=False, sort_keys=True) + "\n",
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
    for name in ("index.html", "archive.html", "tries.html",
                 "topics.html", "digests.html", "search.html",
                 "search-index.json", "404.html", ".nojekyll",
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
        want_locs = ([f"{BASE}/", f"{BASE}/tries", f"{BASE}/topics",
                      f"{BASE}/digests", f"{BASE}/archive",
                      f"{BASE}/search"]
                     + [f"{BASE}/topics/{t}" for t in sorted(
                         {tag_slug(x) for a in articles
                          for x in _tags(a)})]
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
    want_topics = {f"{tag_slug(t)}.html" for a in articles
                   for t in _tags(a)}
    got_topics = ({f.name for f in (out / "topics").glob("*.html")}
                  if (out / "topics").exists() else set())
    if got_topics != want_topics:
        problems.append(f"topic pages {sorted(got_topics)} != "
                        f"expected {sorted(want_topics)} (orphan/missing)")
    js_files = (list((out / "assets").glob("app-*.js"))
                if (out / "assets").exists() else [])
    if len(js_files) != 1:
        problems.append(f"assets: {len(js_files)} app js files, want 1")
    si_path = out / "search-index.json"
    if si_path.exists():
        try:
            si = json.loads(si_path.read_text(encoding="utf-8"))
            if len(si) != len(articles):
                problems.append("search-index.json: entry count != articles")
        except ValueError as e:
            problems.append(f"search-index.json: invalid JSON: {e}")
    want_covers = ({f"{a['slug']}.svg" for a in articles}
                   | {f"{a['slug']}-art.svg" for a in articles})
    got_covers = ({f.name for f in (out / "covers").glob("*.svg")}
                  if (out / "covers").exists() else set())
    if got_covers != want_covers:
        problems.append("covers do not match articles (orphan/missing)")
    parsed_tries = sum(len(verdict_items(a, "try")) for a in articles)
    fm_tries = sum(verdict_count(a, "try") for a in articles)
    if parsed_tries != fm_tries:
        problems.append(f"tries page: parsed {parsed_tries} verdict "
                        f"lines != frontmatter try total {fm_tries}")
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
              "(see README).")
    return 1 if excluded else 0


if __name__ == "__main__":
    sys.exit(main())
