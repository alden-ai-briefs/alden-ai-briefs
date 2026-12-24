#!/usr/bin/env python3
"""Static blog + RSS generator for Alden AI Briefs. Stdlib only.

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
import base64
import binascii
import datetime
import functools
import hashlib
import html
import html.entities
import importlib.util
import json
import os
import random
import pathlib
import re
import shutil
import struct
import sys
import tempfile
import textwrap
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
SITE = "Alden AI Briefs"
# og:locale (round43): the OG spec's own default, made explicit.
# html lang, RSS <language> and JSON-LD inLanguage all say plain
# "en" with no territory, so en_US asserts nothing new; a
# territory locale (en_AE etc.) would be an editorial claim.
OG_LOCALE = "en_US"
TAGLINE = ("Daily briefs on agents and harnesses, skills, plugins and "
           "MCP, design and UI craft, and workflow cost — try, watch, "
           "or skip, with evidence attached.")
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
# Dark-only (pass 5): accent = A1 lane bright, used on dark ground.
# Pass 8: all lanes in black/dark-rust/ink-red family, told apart by
# shade (Agents ink-red, Extensions oxblood-rust, Design burnt rust,
# Workflow tan-rust) + seal letter + cover motif, never slate/gold hues.
LANES = {
    "claude-code-agents": ("🤖", "Agents, Models & Harnesses", "#D45F4B", "#D45F4B"),
    "skills-plugins-mcp": ("🧩", "Extensions: Skills, Plugins & MCP", "#C97A5E", "#C97A5E"),
    "design-ui-agents": ("🎨", "Design, UI & Product Craft", "#C96A3E", "#C96A3E"),
    "workflow-optimization": ("⚡", "Workflow, Cost & Evidence", "#CE8A4E", "#CE8A4E"),
}
DISPLAY_ORDER = ["design-ui-agents", "skills-plugins-mcp",
                 "workflow-optimization", "claude-code-agents"]
LANE_LETTER = {"claude-code-agents": "A", "skills-plugins-mcp": "E",
               "design-ui-agents": "D", "workflow-optimization": "W"}
LANE_DESC = {
    "claude-code-agents": "Harnesses, models and permission defaults — what an agent may do unsupervised.",
    "skills-plugins-mcp": "Skills, plugins and MCP servers, vetted before they run with agent permissions.",
    "design-ui-agents": "UI craft for agents: checkers, taste rules and evidence-graded design skills.",
    "workflow-optimization": "Tokens, cache reads and effort dials — where the bill actually comes from.",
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
@font-face{font-family:Oswald;font-style:normal;font-weight:500 700;font-display:swap;src:url(__OSWALD__) format('woff2')}
@font-face{font-family:'Cormorant Garamond';font-style:italic;font-weight:500 600;font-display:swap;src:url(__CORMORANT__) format('woff2')}
:root{color-scheme:dark;--void:#0A0908;--ink:#14110E;--panel:#1B1712;--bone:#EDE6DA;--ash:#D6CBB8;--dim:#BCAE99;--rust:#B23E1E;--rust-tx:#DE9168;--red:#9E2A1B;--frost:#D8C3B2;--cream:#F3E7CE;--glass:rgba(24,20,16,.58);--glass-brd:rgba(237,230,218,.18);--line:rgba(237,230,218,.14);--ease:cubic-bezier(.22,1,.36,1);--disp:Oswald,'Arial Narrow',sans-serif;--serif:'Cormorant Garamond',Georgia,serif;--ui:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;--prose:Charter,Georgia,'Times New Roman',serif;--mono:ui-monospace,Menlo,Consolas,monospace}
*{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:smooth}
body{background:var(--void);color:var(--bone);font:400 16px/1.6 var(--ui);overflow-x:clip;-webkit-font-smoothing:antialiased;font-synthesis:none}
::selection{background:var(--red);color:var(--bone)}
:focus-visible{outline:2px solid var(--rust-tx);outline-offset:3px;border-radius:4px}
a{color:inherit;text-decoration:none}
img,svg{display:block;max-width:100%}
[hidden]{display:none!important}
.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.skip-link{position:fixed;top:-80px;left:16px;z-index:100;background:var(--red);color:var(--cream);padding:12px 20px;border-radius:999px;font-weight:600;transition:top .25s}
.skip-link:focus{top:14px}
h1,h2,h3{font-family:var(--disp);text-transform:uppercase;letter-spacing:.01em}
.wrap{max-width:1440px;margin:0 auto;padding:0 clamp(16px,4vw,56px)}
section.blk{padding:clamp(44px,6vw,84px) 0 0}
.js .rv{opacity:0;transform:translateY(26px);transition:opacity .7s var(--ease),transform .7s var(--ease)}
.js .rv.in{opacity:1;transform:none}
/* glass (nav + A2 merged surfaces only) */
.glass{background:linear-gradient(148deg,rgba(237,230,218,.08),var(--glass) 46%);border:1px solid var(--glass-brd);border-radius:20px;backdrop-filter:blur(22px) saturate(1.65);-webkit-backdrop-filter:blur(22px) saturate(1.65);box-shadow:0 24px 60px rgba(0,0,0,.5),inset 0 1px 0 rgba(243,231,206,.22),inset 0 -1px 0 rgba(0,0,0,.12)}
@supports not ((backdrop-filter:blur(1px)) or (-webkit-backdrop-filter:blur(1px))){.glass,.nav,.chip,.fbar{background:var(--panel)}}
@media (prefers-reduced-transparency:reduce){.glass,.nav,.chip{backdrop-filter:none;-webkit-backdrop-filter:none;background:rgba(24,19,14,.96)}}
/* nav */
.nav{position:fixed;inset:14px clamp(12px,3vw,40px) auto;z-index:60;display:flex;align-items:center;gap:20px;padding:10px 12px 10px 16px;border-radius:999px;background:linear-gradient(180deg,rgba(237,230,218,.10),rgba(237,230,218,.03) 45%,rgba(16,12,9,.42)),var(--glass);border:1px solid rgba(237,230,218,.22);backdrop-filter:blur(24px) saturate(1.6);-webkit-backdrop-filter:blur(24px) saturate(1.6);box-shadow:0 18px 50px rgba(0,0,0,.55),inset 0 1px 0 rgba(243,231,206,.22),inset 0 -1px 0 rgba(0,0,0,.35)}
.brand{display:flex;align-items:center;gap:12px;flex:none;min-height:44px}
.brand .emblem{flex:none}
.brand b{font-family:var(--disp);font-size:21px;letter-spacing:.14em;font-weight:700;line-height:1;display:block}
.brand small{font-size:11px;font-weight:600;letter-spacing:.32em;color:var(--ash);display:block;margin-top:3px}
.nav nav{display:flex;gap:4px;margin-left:auto}
.nav nav a{padding:11px 15px;border-radius:999px;font-size:14.5px;font-weight:500;color:var(--ash);transition:color .25s,background .25s;min-height:44px;display:inline-flex;align-items:center}
.nav nav a:hover,.nav nav a[aria-current]{color:var(--bone);background:rgba(237,230,218,.13);box-shadow:inset 0 1px 0 rgba(243,231,206,.18)}
.search-btn{display:flex;align-items:center;gap:9px;border:1px solid var(--glass-brd);background:rgba(237,230,218,.07);color:var(--ash);border-radius:999px;padding:10px 18px;font:500 14.5px var(--ui);cursor:pointer;min-height:44px;transition:background .25s,color .25s}
.search-btn:hover{background:rgba(237,230,218,.14);color:var(--bone)}
.search-btn kbd{font:600 11px var(--ui);border:1px solid var(--glass-brd);border-radius:5px;padding:1px 6px;color:var(--dim)}
/* hero poster */
.hero{position:relative;min-height:100svh;display:flex;align-items:flex-end;overflow:hidden}
.hero .cover-art{position:absolute;inset:0;width:100%;height:100%}
.hero .cover-art .moon-drift{animation:drift 26s var(--ease) infinite alternate}
@keyframes drift{from{transform:translate(0,0)}to{transform:translate(14px,-10px)}}
.hero::after{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(10,9,8,.55),transparent 62%),linear-gradient(180deg,rgba(10,9,8,.42),transparent 34%,transparent 46%,rgba(10,9,8,.88) 82%,var(--void))}
.hero-in{position:relative;z-index:2;width:100%;padding-top:150px;padding-bottom:56px}
.kick{font:600 13px var(--ui);letter-spacing:.3em;text-transform:uppercase;color:var(--frost)}
.hero h1{font-size:clamp(64px,10.5vw,152px);line-height:.92;font-weight:700;margin:18px 0 8px;text-wrap:balance}
.hero h1 .w-try{color:var(--bone)}
.hero h1 .w-watch{color:transparent;-webkit-text-stroke:2.5px var(--bone)}
.hero h1 .w-skip{color:#C24A24}
.hero .sub{font-family:var(--serif);font-style:italic;font-size:clamp(22px,2.6vw,31px);line-height:1.35;color:var(--bone);max-width:42ch;margin-top:16px}
.hero-stats{display:flex;flex-wrap:wrap;gap:10px;margin-top:30px}
.ghost-no{position:absolute;z-index:1;right:clamp(8px,4vw,56px);top:104px;font-family:var(--disp);font-weight:700;font-size:clamp(120px,17vw,248px);line-height:1;color:transparent;-webkit-text-stroke:2px rgba(237,230,218,.24);pointer-events:none}
.scroll-cue{position:absolute;z-index:2;right:clamp(16px,4vw,56px);bottom:56px;font:600 11px var(--ui);letter-spacing:.3em;text-transform:uppercase;color:var(--ash);writing-mode:vertical-rl}
.chip{display:inline-flex;align-items:center;gap:8px;padding:9px 16px;border-radius:999px;font-size:14px;font-weight:500;color:var(--bone);background:var(--glass);border:1px solid var(--glass-brd);backdrop-filter:blur(16px);-webkit-backdrop-filter:blur(16px);min-height:40px}
.chip b{font-family:var(--disp);color:var(--rust-tx);letter-spacing:.06em}
a.chip:hover{border-color:rgba(206,122,82,.6)}
/* section heads + brush */
.sec-head{display:flex;align-items:flex-end;gap:20px;flex-wrap:wrap;margin-bottom:26px}
.sec-head h2{font-size:clamp(34px,4.6vw,58px);line-height:1;font-weight:600;white-space:nowrap}
.sec-head .seal{width:38px;height:38px;border-radius:8px;background:var(--red);color:var(--cream);font-family:var(--disp);font-weight:700;font-size:19px;transform:rotate(5deg);display:grid;place-items:center;align-self:center;flex:none}
.sec-head .brush{flex:1;height:10px;color:var(--bone);opacity:.65;margin-bottom:12px;min-width:40px}
.sec-head p{color:var(--ash);font-size:15.5px;max-width:52ch;padding-bottom:4px}
/* cards */
.today-grid,.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:18px}
.card{position:relative;display:flex;flex-direction:column;border-radius:14px;overflow:hidden;background:var(--ink);border:1px solid var(--line);transition:transform .45s var(--ease),border-color .45s}
.card:hover{transform:translateY(-6px);border-color:rgba(206,122,82,.55)}
.card .artbox{aspect-ratio:3/4;overflow:hidden;flex:none}
.card .cover-art,.tile .cover-art{width:100%;height:100%;transition:transform .8s var(--ease)}
.card:hover .cover-art,.tile:hover .cover-art{transform:scale(1.045)}
.card h3{font-size:19px;line-height:1.15;font-weight:600;padding:16px 18px 0}
.card h3 a::after{content:"";position:absolute;inset:0}
.card .dek{padding:16px 18px 14px;flex:1;color:var(--ash);font-size:15px;line-height:1.55}
.card .foot-chips{display:flex;gap:7px;flex-wrap:wrap;padding:0 18px 18px}
.card .card-cad{display:flex;gap:10px;align-items:center;padding:14px 18px 0;color:var(--dim);font-size:13px}
.card .card-meta{display:flex;gap:10px;align-items:center;padding:14px 18px 0;color:var(--dim);font-size:13px}
.lane-name{font:600 11.5px var(--ui);letter-spacing:.16em;text-transform:uppercase;color:var(--accent,var(--rust-tx))}
.cadence{font:600 11px var(--ui);letter-spacing:.14em;text-transform:uppercase;color:var(--frost);border:1px solid var(--line);border-radius:999px;padding:2px 9px}
.vpill{display:inline-flex;align-items:center;gap:6px;padding:4px 11px;border-radius:999px;font-size:12.5px;font-weight:600;background:rgba(237,230,218,.08);border:1px solid var(--glass-brd);color:var(--ash)}
.vpill i{width:7px;height:7px;border-radius:50%;background:currentColor;flex:none}
.vpill.try{color:var(--rust-tx)}.vpill.watch{color:var(--frost)}.vpill.skip{color:var(--dim)}
a.vpill{min-height:32px}
a.vpill:hover{border-color:rgba(206,122,82,.6);color:var(--bone)}
/* try-first rail: chapter rows + on watch */
.rail{padding:22px clamp(18px,2.6vw,30px)}
.rail-head{display:flex;align-items:center;gap:14px;flex-wrap:wrap;margin-bottom:8px}
.rail-head h2{font-size:clamp(24px,3vw,34px);font-weight:600;line-height:1}
.rail-head p{color:var(--ash);font-size:14.5px}
.rail-head .seal{width:38px;height:38px;border-radius:8px;background:var(--red);color:var(--cream);font-family:var(--disp);font-weight:700;font-size:19px;transform:rotate(5deg);display:grid;place-items:center;flex:none}
.tries-grid{display:grid;grid-template-columns:1.15fr .85fr;gap:18px;align-items:start;margin-top:10px}
.chapter{display:flex;gap:16px;align-items:baseline;padding:13px 2px;border-bottom:1px solid var(--line)}
.chapter:last-child{border-bottom:0}
.chapter .no{font-family:var(--disp);font-weight:700;color:var(--rust-tx);font-size:17px;min-width:34px}
.chapter h3{font-family:var(--disp);font-size:20px;line-height:1.2;font-weight:600;text-transform:none}
.chapter h3 a:hover{color:var(--rust-tx)}
.chapter p{color:var(--dim);font-size:13.5px;margin-top:2px}
.chapter .stamp{margin-left:auto;flex:none;background:var(--red);color:var(--cream);font-size:11px;font-weight:800;letter-spacing:.14em;text-transform:uppercase;border-radius:4px;padding:4px 10px;transform:rotate(-2deg)}
.watch-panel{border:1px solid var(--line);border-radius:16px;padding:20px 22px;background:rgba(10,9,8,.35)}
.watch-panel h3{font-size:22px;font-weight:600}
.watch-panel .sub{color:var(--dim);font-size:14px;margin:6px 0 4px}
/* wall */
.wall{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}
.tile{position:relative;border-radius:14px;overflow:hidden;border:1px solid var(--line);display:block;background:var(--ink)}
.tile:hover{border-color:rgba(206,122,82,.55)}
.tile .cover-art{position:absolute;inset:0}
.tile .ovl{position:absolute;inset:auto 0 0;padding:44px 22px 18px;background:linear-gradient(180deg,transparent,rgba(6,5,4,.92) 55%)}
.tile .ovl .meta{font:600 12px var(--ui);letter-spacing:.22em;text-transform:uppercase;color:var(--rust-tx)}
.tile .ovl h3{font-size:clamp(24px,2.6vw,38px);line-height:1.05;font-weight:600;margin:7px 0 6px}
.tile .ovl p{color:var(--ash);font-size:15px;max-width:52ch}
.s6{grid-column:span 2}.s3{aspect-ratio:3/4}
/* filter bar (A2) + select filter bar (archive etc.) */
.fbar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:12px 14px;border-radius:999px;margin-bottom:18px}
.fbar button{border:1px solid var(--glass-brd);background:rgba(237,230,218,.08);color:var(--ash);border-radius:999px;padding:10px 16px;font:600 13.5px var(--ui);cursor:pointer;min-height:44px;box-shadow:inset 0 1px 0 rgba(243,231,206,.18)}
.fbar button:hover{color:var(--bone)}
.fbar button[aria-pressed=true]{background:#8F3418;color:#FFF6EC;border-color:transparent}
.fbar input[type=search]{margin-left:0;border:1px solid var(--glass-brd);background:rgba(237,230,218,.08);color:var(--bone);border-radius:999px;padding:10px 16px;font:500 13.5px var(--ui);min-width:170px;min-height:44px}
.fbar input::placeholder{color:var(--dim)}
.fbar label{display:inline-flex;align-items:center;gap:8px;color:var(--ash);font-size:13.5px;font-weight:600}
.fbar select{border:1px solid var(--glass-brd);background:var(--panel);color:var(--bone);border-radius:999px;padding:10px 14px;font:500 13.5px var(--ui);min-height:44px}
.filter-count{color:var(--dim);font-size:13.5px;margin-left:auto}
.empty{color:var(--ash);border:1px dashed var(--line);border-radius:14px;padding:22px;text-align:center;margin:8px 0 18px}
.empty a{color:var(--rust-tx);text-decoration:underline;text-underline-offset:3px}
/* lane banners */
.lanes{display:grid;grid-template-columns:1fr 1fr;gap:18px}
.lane-banner{position:relative;border-radius:16px;overflow:hidden;border:1px solid var(--line);min-height:250px;display:flex;align-items:flex-end;background:var(--ink)}
.lane-banner .cover-art{position:absolute;inset:0;width:100%;height:100%}
.lane-banner::after{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(6,5,4,.9),rgba(6,5,4,.3) 72%)}
.lane-banner .in{position:relative;z-index:2;padding:28px 30px}
.lane-banner h3{font-size:clamp(38px,4vw,56px);font-weight:700;line-height:.95}
.lane-banner p{color:var(--ash);margin-top:8px;font-size:15px;max-width:44ch}
.lane-banner .counts{margin-top:14px;display:flex;gap:8px;flex-wrap:wrap}
/* ledger (A2 pills) */
.ledger{padding:8px clamp(14px,2.4vw,28px)}
.ledger a{display:grid;grid-template-columns:92px 118px 1fr auto;gap:16px;align-items:center;padding:14px 6px;border-bottom:1px solid var(--line);min-height:44px}
.ledger a:last-child{border-bottom:0}
.ledger a:hover .lt{color:var(--rust-tx)}
.ledger .ld{color:var(--dim);font-size:13.5px;font-variant-numeric:tabular-nums}
.ledger .ll{font:600 11.5px var(--ui);letter-spacing:.16em;text-transform:uppercase;color:var(--rust-tx)}
.ledger .lt{font-weight:600;font-size:15.5px;transition:color .25s}
.ledger .lc{display:flex;gap:6px}
/* generic page head */
.page-head{padding:150px 0 8px}
.page-head h1{font-size:clamp(52px,8vw,110px);line-height:.95;font-weight:700}
.page-dek{font-family:var(--serif);font-style:italic;font-size:clamp(21px,2.6vw,29px);line-height:1.4;color:var(--ash);max-width:44ch;margin-top:14px}
.page-dek a{color:var(--rust-tx);text-decoration:underline;text-underline-offset:3px}
.crumbs{display:flex;gap:10px;flex-wrap:wrap;font:600 13px var(--ui);letter-spacing:.24em;text-transform:uppercase;color:var(--frost)}
.crumbs a:hover{color:var(--rust-tx)}
.browse{display:flex;gap:10px;flex-wrap:wrap;margin-top:22px}
.browse a{border:1px solid var(--glass-brd);background:rgba(237,230,218,.07);border-radius:999px;padding:10px 18px;font-size:14.5px;font-weight:500;color:var(--ash);min-height:44px;display:inline-flex;align-items:center}
.browse a:hover{color:var(--bone);border-color:rgba(206,122,82,.6)}
.stat-row{display:flex;gap:12px;flex-wrap:wrap;margin:26px 0 6px}
.stat-row div{border:1px solid var(--line);border-radius:16px;padding:14px 20px;background:var(--ink);min-width:150px}
.stat-row b{font-family:var(--disp);font-size:34px;line-height:1;display:block;color:var(--rust-tx)}
.stat-row span{color:var(--dim);font-size:13px}
.tag-list{list-style:none;display:flex;flex-wrap:wrap;gap:10px;margin:8px 0 10px}
.tag-list a{display:inline-flex;gap:10px;align-items:center;border:1px solid var(--line);background:var(--ink);border-radius:999px;padding:11px 18px;font-weight:600;min-height:44px}
.tag-list a:hover{border-color:rgba(206,122,82,.6);color:var(--rust-tx)}
.tag-list .n{font-family:var(--disp);color:var(--rust-tx)}
.pill{display:inline-flex;align-items:center;border:1px solid var(--line);border-radius:999px;padding:8px 15px;font-size:13.5px;font-weight:600;color:var(--ash);min-height:40px}
.pill:hover{color:var(--bone);border-color:rgba(206,122,82,.6)}
.tags{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-top:26px}
.tags-label{font:600 11.5px var(--ui);letter-spacing:.18em;text-transform:uppercase;color:var(--dim)}
.day-head{display:flex;align-items:baseline;gap:16px;margin:38px 0 18px}
.day-head h2{font-size:clamp(26px,3.4vw,40px);font-weight:600}
.day-head .count{color:var(--dim);font-size:14px}
/* article */
.art-hero{position:relative;min-height:88svh;display:flex;align-items:flex-end;overflow:hidden}
.art-hero .cover-art{position:absolute;inset:0;width:100%;height:100%}
.art-hero::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(10,9,8,.5),transparent 36%,rgba(10,9,8,.78) 74%,var(--void))}
.art-hero .in{position:relative;z-index:2;width:100%;padding-top:160px;padding-bottom:44px}
.art-hero h1{font-size:clamp(46px,6.8vw,96px);line-height:.98;font-weight:700;max-width:15ch;text-wrap:balance;margin-top:16px}
.art-hero .dek{font-family:var(--serif);font-style:italic;font-size:clamp(23px,3vw,33px);line-height:1.35;color:var(--bone);max-width:36ch;margin-top:16px}
.meta-bar{display:flex;flex-wrap:wrap;gap:10px;margin-top:30px;align-items:center}
.art-layout{display:grid;grid-template-columns:minmax(0,760px) 360px;gap:44px;justify-content:center;align-items:start;padding-top:clamp(30px,4vw,48px)}
.side{position:sticky;top:102px;display:grid;gap:16px}
.side .panel{padding:20px 22px}
.side h2{font-size:14.5px;letter-spacing:.18em;font-weight:600;margin-bottom:13px}
.dash .nums{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
.dash .num{background:rgba(237,230,218,.08);border:1px solid var(--glass-brd);border-radius:14px;padding:10px 14px;box-shadow:inset 0 1px 0 rgba(243,231,206,.18)}
.dash .num b{font-family:var(--disp);font-size:30px;line-height:1;display:block}
.dash .num span{font:600 11px var(--ui);letter-spacing:.16em;text-transform:uppercase;color:var(--ash)}
.dash .num.try b{color:var(--rust-tx)}.dash .num.watch b{color:var(--frost)}
.vbar{display:flex;height:9px;border-radius:99px;overflow:hidden;border:1px solid var(--glass-brd);margin-top:12px}
.vbar i{display:block;height:100%}
.vbar .t{background:var(--rust)}.vbar .w{background:var(--frost)}.vbar .s{background:rgba(150,135,115,.55)}
.pick-row{display:grid;grid-template-columns:22px 1fr auto;gap:10px;align-items:center;padding:10px 0;border-top:1px solid var(--line);font-size:14.5px}
.pick-row:first-of-type{border-top:0;padding-top:2px}
.pick-row .n{font-family:var(--disp);color:var(--rust-tx);font-weight:700}
.pick-row small{display:block;color:var(--ash);font-size:12.5px;line-height:1.4}
.mini{display:grid;grid-template-columns:54px 1fr;gap:13px;align-items:center;padding:9px 0;border-top:1px solid var(--line)}
.mini:first-of-type{border-top:0;padding-top:2px}
.mini .artbox{aspect-ratio:3/4;border-radius:10px;overflow:hidden}
.mini .artbox .cover-art{width:100%;height:100%}
.mini b{font-size:14px;line-height:1.35;display:block}
.mini span{color:var(--ash);font-size:12.5px}
.mini:hover b{color:var(--rust-tx)}
.toc details summary{cursor:pointer;font:600 14.5px var(--disp);letter-spacing:.18em;text-transform:uppercase;min-height:44px;display:flex;align-items:center}
.toc ol{list-style:none;display:grid;gap:4px}
.toc a{color:var(--ash);font-size:14px;display:block;padding:6px 0}
.toc a:hover{color:var(--rust-tx)}
/* prose */
article.prose{font-family:var(--prose);font-size:19.5px;line-height:1.72;color:#E4DCCB;max-width:760px;min-width:0}
article.prose p{margin-bottom:1.25em;text-wrap:pretty}
article.prose h2{font-size:clamp(30px,4vw,44px);line-height:1.05;font-weight:600;color:var(--bone);margin:1.5em 0 .55em;scroll-margin-top:5.5rem}
article.prose h3{font-size:clamp(23px,3vw,30px);line-height:1.15;font-weight:600;color:var(--bone);margin:1.4em 0 .5em;scroll-margin-top:5.5rem}
article.prose h4{font-family:var(--ui);font-size:17px;font-weight:700;color:var(--bone);margin:1.3em 0 .4em}
article.prose h2:target,article.prose h3:target{background:rgba(178,62,30,.22);border-radius:6px}
article.prose .brush{display:block;width:100%;height:9px;color:var(--bone);opacity:.45;margin:-2px 0 14px}
article.prose a{color:var(--rust-tx);text-decoration:underline;text-underline-offset:3px}
article.prose a.permalink{color:var(--dim);text-decoration:none;font-size:.62em;margin-left:.35em;opacity:0}
article.prose h2:hover a.permalink,article.prose h3:hover a.permalink,article.prose a.permalink:focus{opacity:1}
article.prose code{font-family:var(--mono);font-size:.86em;background:var(--panel);color:var(--frost);border:1px solid var(--line);border-radius:6px;padding:1px 6px;overflow-wrap:anywhere;box-decoration-break:clone;-webkit-box-decoration-break:clone}
article.prose pre{background:var(--ink);border:1px solid var(--line);border-radius:14px;padding:18px 20px;overflow-x:auto;margin:0 0 1.4em}
article.prose pre code{background:none;border:0;padding:0;color:#E4DCCB}
article.prose blockquote{font-family:var(--serif);font-style:italic;font-size:clamp(26px,3.6vw,38px);line-height:1.25;color:var(--bone);padding-left:26px;border-left:4px solid var(--rust);margin:1.3em 0}
article.prose blockquote p{margin-bottom:.6em}
article.prose ul,article.prose ol{margin:0 0 1.25em 1.3em}
article.prose li{margin-bottom:.45em}
article.prose hr{border:0;border-top:1px solid var(--line);margin:2em 0}
article.prose img{border-radius:14px;border:1px solid var(--line)}
article.prose .table-wrap{overflow-x:auto;margin:0 0 1.4em;border:1px solid var(--line);border-radius:14px;padding:6px 10px;background:var(--ink)}
article.prose table{border-collapse:collapse;width:100%;font-family:var(--ui);font-size:15px;line-height:1.5}
article.prose caption{text-align:left;font-weight:600;color:var(--bone);padding:14px 18px 4px}
article.prose th{font:600 12.5px var(--ui);letter-spacing:.14em;text-transform:uppercase;color:var(--dim);text-align:left;padding:14px 18px;border-bottom:1px solid var(--line)}
article.prose td{padding:14px 18px;color:var(--ash);border-bottom:1px solid var(--line);vertical-align:top}
article.prose tr:last-child td,article.prose tr:last-child th{border-bottom:0}
article.prose strong{color:var(--bone)}
.footnotes{font-size:15px;color:var(--ash);border-top:1px solid var(--line);margin-top:2.4em;padding-top:1.2em}
.footnotes li:target{background:rgba(178,62,30,.22);border-radius:6px}
.pager{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:44px}
.pager a{border:1px solid var(--line);border-radius:16px;padding:20px 22px;background:var(--ink);min-height:44px}
.pager a:hover{border-color:rgba(206,122,82,.6)}
.pager .dir{display:block;font:600 11.5px var(--ui);letter-spacing:.18em;text-transform:uppercase;color:var(--rust-tx);margin-bottom:6px}
.pager .t{font-family:var(--disp);font-size:20px;font-weight:600;text-transform:uppercase;line-height:1.15}
/* lane */
.lane-hero{position:relative;overflow:hidden;padding-top:170px;padding-bottom:54px}
.lane-hero .cover-art{position:absolute;inset:0;width:100%;height:100%}
.lane-hero::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(10,9,8,.55),rgba(10,9,8,.35) 45%,var(--void))}
.lane-hero .in{position:relative;z-index:2}
.lane-hero h1{font-size:clamp(72px,13vw,190px);line-height:.9;font-weight:700;margin-top:14px}
.lane-hero .dek{font-family:var(--serif);font-style:italic;font-size:clamp(23px,3vw,32px);line-height:1.35;max-width:38ch;margin-top:14px;color:var(--bone)}
/* tries page */
.try-list{list-style:none;display:grid;gap:0;border-top:1px solid var(--line)}
.try-row{display:grid;grid-template-columns:72px 1fr;gap:18px;align-items:center;padding:16px 6px;border-bottom:1px solid var(--line)}
.try-row .artbox{aspect-ratio:3/4;border-radius:10px;overflow:hidden}
.try-row .artbox .cover-art{width:100%;height:100%}
.try-row h3{font-size:22px;font-weight:600;text-transform:none;line-height:1.15}
.try-row h3 a:hover{color:var(--rust-tx)}
.try-row .from{color:var(--dim);font-size:14px;margin-top:3px}
.try-row .from a{color:var(--ash);text-decoration:underline;text-underline-offset:3px}
.try-row .meta{display:flex;gap:10px;align-items:center;margin-bottom:4px}
/* search */
.search-box{display:flex;gap:10px;flex-wrap:wrap;margin-top:26px}
.search-box input{flex:1;min-width:min(420px,100%);background:rgba(237,230,218,.07);border:1px solid var(--glass-brd);border-radius:999px;color:var(--bone);font:500 18px var(--ui);padding:14px 22px;min-height:54px}
.search-box input::placeholder{color:var(--dim)}
.search-box button{background:#8F3418;color:#FFF6EC;border:1px solid transparent;border-radius:999px;padding:14px 28px;font:600 15px var(--ui);cursor:pointer;min-height:54px}
.search-status{color:var(--dim);font-size:14px;margin:16px 0}
.overlay{position:fixed;inset:0;z-index:80;background:rgba(6,5,4,.72);backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);display:none;align-items:flex-start;justify-content:center;padding:110px 16px 30px}
.overlay.open{display:flex}
.sheet{width:min(680px,100%);background:rgba(27,23,18,.94);border:1px solid var(--glass-brd);border-radius:20px;padding:22px;box-shadow:0 40px 100px rgba(0,0,0,.7),inset 0 1px 0 rgba(243,231,206,.16)}
.sheet label{font:600 11.5px var(--ui);letter-spacing:.2em;text-transform:uppercase;color:var(--dim);display:block;margin-bottom:10px}
.sheet input{width:100%;background:rgba(237,230,218,.07);border:1px solid var(--glass-brd);border-radius:12px;color:var(--bone);font:500 19px var(--ui);padding:15px 18px;min-height:54px}
.sheet ul{list-style:none;padding:10px 0 0;max-height:46vh;overflow:auto}
.sheet li a{display:flex;justify-content:space-between;gap:16px;padding:13px 10px;border-radius:10px;color:var(--ash);min-height:44px}
.sheet li a:hover{background:rgba(237,230,218,.08);color:var(--bone)}
.sheet li span{flex:none;color:var(--dim);font-size:13.5px}
.sheet .hint{color:var(--dim);font-size:13.5px;padding-top:12px}
/* footer */
footer{margin-top:clamp(60px,8vw,110px);border-top:1px solid var(--line);padding:56px 0 44px;background:linear-gradient(180deg,transparent,#120D0A)}
.foot{display:flex;flex-wrap:wrap;gap:34px;justify-content:space-between}
.foot .big{font-family:var(--disp);font-size:clamp(40px,6vw,76px);font-weight:700;line-height:.95;text-transform:uppercase;margin-top:18px}
.foot .big span{color:var(--rust-tx)}
.foot .blurb{color:var(--ash);font-size:15px;max-width:42ch;margin-top:14px}
.foot nav{display:flex;flex-direction:column;gap:4px}
.foot nav a{color:var(--ash);font-size:15px;padding:8px 0;min-height:40px;display:inline-flex;align-items:center}
.foot nav a:hover{color:var(--bone)}
.foot-base{display:flex;justify-content:space-between;flex-wrap:wrap;gap:12px;margin-top:44px;padding-top:20px;border-top:1px solid var(--line);font-size:13.5px;color:var(--dim)}
/* breakpoints */
@media(max-width:1020px){
.today-grid,.grid{grid-template-columns:repeat(2,1fr)}
.lanes{grid-template-columns:1fr}
.wall{grid-template-columns:repeat(2,1fr)}
.s6{grid-column:span 2;aspect-ratio:16/10}
.tries-grid{grid-template-columns:1fr}
.art-layout{grid-template-columns:1fr}
.side{position:static}
}
@media(max-width:900px){
.nav nav a{padding:11px 10px;font-size:14px}
}
@media(max-width:640px){
.nav{flex-wrap:wrap;border-radius:26px;gap:8px;padding:10px 12px}
.nav nav{order:3;width:100%;overflow-x:auto;margin-left:0;scrollbar-width:none}
.nav nav::-webkit-scrollbar{display:none}
.nav nav a{padding:10px 12px;font-size:14px;white-space:nowrap}
.search-btn{margin-left:auto;padding:10px 14px}
.search-btn kbd{display:none}
.brand small{display:none}
.hero-in{padding-top:190px}
.ghost-no{top:150px}
.scroll-cue{display:none}
.today-grid,.grid{gap:12px}
.card .dek{padding:8px 14px 12px;font-size:14px}
.card h3{padding:13px 14px 0;font-size:17px}
.card .foot-chips{padding:0 14px 14px}
.wall{gap:10px}
.tile .ovl{padding:34px 16px 14px}
.tile .ovl p{display:none}
.sec-head{margin-bottom:18px;gap:12px}
.sec-head p{display:none}
.ledger a{grid-template-columns:1fr auto;gap:4px 12px}
.ledger .ld{display:none}
.ledger .ll{grid-column:1}.ledger .lt{grid-column:1}
.ledger .lc{grid-row:1/3;grid-column:2;flex-direction:column;align-items:flex-end}
.vpill{font-size:11.5px;padding:3px 9px}
.fbar{border-radius:24px}
.fbar input[type=search]{margin-left:0;width:100%}
.filter-count{margin-left:0}
.pager{grid-template-columns:1fr}
article.prose{font-size:18px}
.page-head{padding-top:170px}
.chapter{gap:12px}
.chapter .no{min-width:28px}
.try-row{grid-template-columns:54px 1fr;gap:14px}
.rail{padding:22px 18px}
}

/* ===== loop 4 (pass5 critics) ===== */
html{overflow-x:clip}
.chip{min-height:44px}
a.vpill{min-height:44px;padding:8px 14px}
.pill{min-height:44px}
.crumbs{align-items:center}
.crumbs a{display:inline-flex;align-items:center;min-height:44px;padding:6px 2px}
.sec-head{align-items:center}
.sec-head .brush{margin-bottom:0}
.sec-head p{margin-left:auto;text-align:right;padding-bottom:0}
.card .card-cad+.dek{padding-top:8px}
.today-grid,.grid{gap:20px}
.wall{gap:16px}
.card .foot-chips{margin-top:auto}
/* hero poster composition: headline left, standfirst right column */
.hero-in{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(300px,.75fr);gap:clamp(24px,4vw,72px);align-items:end;padding-bottom:64px}
.hero-side{padding-right:40px;padding-bottom:6px}
.hero .sub{max-width:34ch}
.hero-stats{margin-top:24px}
.hero .cover-art.hero-m{display:none}
.ghost-no{top:116px;right:clamp(20px,4vw,56px);font-size:clamp(104px,12vw,176px);-webkit-text-stroke:2px rgba(237,230,218,.20)}
.scroll-cue{bottom:64px;right:22px;color:var(--bone);text-shadow:0 1px 12px rgba(0,0,0,.8)}
.scroll-cue::after{content:"";display:block;width:1px;height:44px;background:linear-gradient(180deg,var(--rust-tx),transparent);margin:10px auto 0}
/* article hero: scrim behind title, seal chrome in art */
.art-hero::after{background:linear-gradient(90deg,rgba(10,9,8,.78),rgba(10,9,8,.42) 54%,rgba(10,9,8,.05) 80%),linear-gradient(180deg,rgba(10,9,8,.5),transparent 36%,rgba(10,9,8,.82) 76%,var(--void))}
.art-hero h1,.art-hero .dek,.art-hero .crumbs{text-shadow:0 2px 26px rgba(0,0,0,.65)}
.art-hero .cover-art.hero-m{display:none}
.side{position:static;max-height:none;overflow:visible}
.toc a{min-height:44px;display:flex;align-items:center;padding:8px 0}
.mini{min-height:44px}
.chapter{display:grid;grid-template-columns:40px minmax(0,1fr) auto;align-items:center}
.chapter h3 a{display:inline-flex;align-items:center;min-height:44px}
.chapter .stamp{margin-left:0;min-width:64px;text-align:center}
.tries-grid{grid-template-columns:1.02fr .98fr;align-items:stretch}
.watch-panel{display:flex;flex-direction:column}
.watch-list{display:flex;flex-direction:column;flex:1;justify-content:space-evenly;margin-top:8px}
.watch-item{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:14px;align-items:center;min-height:44px;padding:7px 0;border-top:1px solid var(--line)}
.watch-item:first-child{border-top:0}
.watch-item b{font-size:15px;line-height:1.3;display:block}
.watch-item small{color:var(--dim);font-size:12.5px;letter-spacing:.12em;text-transform:uppercase;font-weight:600}
.watch-item:hover b{color:var(--rust-tx)}
.watch-item .stamp{background:transparent;border:1px solid var(--frost);color:var(--frost);font-size:11px;font-weight:800;letter-spacing:.14em;text-transform:uppercase;border-radius:4px;padding:4px 0;min-width:64px;text-align:center;transform:rotate(-2deg)}
.watch-more{display:inline-flex;align-items:center;min-height:44px;color:var(--rust-tx);text-decoration:underline;text-underline-offset:3px;font-weight:600}
/* ledger meta wrapper */
.ledger .lmeta{display:contents}
.ledger .lc{flex-wrap:nowrap}
/* filter bars: equal grid, count chip same row */
.fbar{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));border-radius:24px;align-items:stretch}
.fbar button{width:100%;padding:10px 12px}
.fbar label{display:grid;grid-template-columns:auto 1fr;align-items:center;width:100%}
.fbar select{width:100%}
.fbar input[type=search]{width:100%;min-width:0}
.filter-count{margin-left:0;display:flex;align-items:center;justify-content:center;min-height:44px;border:1px solid var(--line);border-radius:999px;padding:8px 14px;color:var(--ash);font-variant-numeric:tabular-nums;white-space:nowrap}
.wall.is-filtered .tile{grid-column:span 1!important;aspect-ratio:16/11}
.wall.is-filtered .tile .ovl p{display:none}
.wall.is-filtered .tile .ovl h3{font-size:clamp(20px,2vw,28px)}
.shelf-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:20px}
/* wide cover chrome */
.tile .chrome-seal,.lane-banner .chrome-seal{position:absolute;z-index:3;top:16px;right:16px;width:46px;height:46px;border-radius:7px;background:var(--red);color:var(--cream);font-family:var(--disp);font-weight:700;font-size:24px;display:grid;place-items:center;transform:rotate(5deg);box-shadow:0 8px 24px rgba(0,0,0,.45)}
.tile .chrome-vert,.lane-banner .chrome-vert{position:absolute;z-index:3;right:14px;top:50%;transform:translateY(-50%) rotate(90deg);transform-origin:center;font:600 11px var(--ui);letter-spacing:.34em;text-transform:uppercase;color:rgba(237,230,218,.85);text-shadow:0 1px 10px rgba(0,0,0,.8);white-space:nowrap}
.lane-banner::after{background:linear-gradient(90deg,rgba(6,5,4,.94),rgba(6,5,4,.55) 58%,rgba(6,5,4,.18)),linear-gradient(0deg,rgba(6,5,4,.82),transparent 55%)}
.lane-banner .in{text-shadow:0 2px 20px rgba(0,0,0,.7)}
.lane-hero .meta-bar .vpill,.lane-hero .meta-bar .chip{min-height:44px;padding-top:8px;padding-bottom:8px}
.lane-hero .meta-bar{flex-wrap:nowrap}
.lane-hero::after{background:linear-gradient(90deg,rgba(10,9,8,.72),rgba(10,9,8,.28) 66%),linear-gradient(180deg,rgba(10,9,8,.55),rgba(10,9,8,.3) 45%,var(--void))}
/* utility heroes */
.util-hero{position:relative;overflow:hidden;border:1px solid var(--line);border-radius:24px;margin-top:clamp(104px,11vw,130px);min-height:348px;display:flex;align-items:flex-end;background:var(--ink)}
.util-hero .cover-art{position:absolute;inset:0;width:100%;height:100%}
.util-hero::after{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(8,7,6,.92),rgba(8,7,6,.62) 56%,rgba(8,7,6,.16)),linear-gradient(0deg,rgba(8,7,6,.86),transparent 58%)}
.util-in{position:relative;z-index:2;width:100%;display:grid;grid-template-columns:minmax(0,1fr) auto;gap:28px;align-items:end;padding:clamp(26px,4vw,48px)}
.util-hero h1{font-size:clamp(52px,8vw,104px);line-height:.95;font-weight:700;text-shadow:0 2px 26px rgba(0,0,0,.65)}
.util-hero .page-dek{color:var(--bone);text-shadow:0 1px 16px rgba(0,0,0,.7)}
.util-seal{display:inline-grid;place-items:center;width:38px;height:38px;border-radius:8px;background:var(--red);color:var(--cream);font-family:var(--disp);font-weight:700;font-size:19px;transform:rotate(5deg);vertical-align:super;margin-right:14px}
.stat-rail{display:grid;gap:10px;min-width:190px}
.stat-rail div{border:1px solid var(--glass-brd);background:var(--glass);backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);border-radius:14px;padding:10px 16px;display:flex;align-items:baseline;gap:12px}
.stat-rail b{font-family:var(--disp);font-size:28px;line-height:1;color:var(--rust-tx);font-variant-numeric:tabular-nums}
.stat-rail span{color:var(--ash);font-size:13px}
/* tries page */
.stat-row{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
.stat-row div{min-width:0}
.try-list{display:grid;grid-template-columns:1fr;column-gap:40px}
.try-row{grid-template-columns:96px minmax(0,1fr) auto;gap:20px}
.try-row .artbox{aspect-ratio:3/4}
.try-row .artbox img{width:100%;height:100%;object-fit:cover}
.try-row .crop-0 img{object-position:50% 18%}
.try-row .crop-1 img{object-position:22% 42%}
.try-row .crop-2 img{object-position:78% 30%}
.try-row .crop-3 img{object-position:50% 68%}
.try-row h3 a{display:inline-flex;align-items:center;min-height:44px}
.try-stamp{background:var(--red);color:var(--cream);font-size:11px;font-weight:800;letter-spacing:.14em;text-transform:uppercase;border-radius:4px;padding:4px 0;min-width:64px;text-align:center;transform:rotate(-2deg)}
@media(min-width:1100px){
.try-list{grid-template-columns:1fr 1fr}
.try-list .try-row:last-child:nth-child(odd){width:calc(50% - 20px)}
}
/* topics chip grid */
.tag-list{display:grid;grid-template-columns:repeat(auto-fill,minmax(215px,1fr));gap:12px}
.tag-list a{justify-content:space-between;width:100%}
.tag-list .n{font-variant-numeric:tabular-nums;min-width:2ch;text-align:right}
/* search */
.search-box{flex-wrap:nowrap}
.search-box input{min-width:0}
.search-box button{flex:none}
/* tables: fixed layout, wrap, verdict uppercase */
article.prose .table-wrap{padding:4px 6px;overflow-x:hidden}
article.prose table{table-layout:fixed}
article.prose th,article.prose td{padding:12px 14px;overflow-wrap:anywhere;hyphens:auto}
article.prose th{color:var(--ash)}
article.prose .vcell{font:700 12.5px var(--ui);letter-spacing:.14em;text-transform:uppercase;white-space:nowrap}
article.prose .vcell.try{color:var(--rust-tx)}
article.prose .vcell.watch{color:var(--frost)}
article.prose .vcell.skip{color:var(--dim)}
/* pager fill */
.pager{align-items:stretch}.pager:has(>a:only-child){grid-template-columns:minmax(0,560px)}
.pager a{display:grid;grid-template-columns:72px minmax(0,1fr);gap:16px;align-items:center}
.pager .artbox{aspect-ratio:3/4;border-radius:10px;overflow:hidden}
.pager .artbox .cover-art{width:100%;height:100%}
.pager .dek{color:var(--ash);font-size:14.5px;line-height:1.5;margin:6px 0 10px;display:block}
.pager .meta{display:block;color:var(--dim);font-size:12.5px;margin-bottom:8px}
.pager .foot-chips{display:flex;gap:6px;flex-wrap:wrap}
/* footer 3-col */
.foot{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(150px,.6fr) minmax(150px,.6fr);gap:clamp(28px,5vw,72px)}
.foot-h{font:600 12px var(--ui);letter-spacing:.24em;text-transform:uppercase;color:var(--dim);margin-bottom:12px}
.foot nav a{min-height:44px;padding:8px 0}
.empty a{display:inline-flex;align-items:center;min-height:44px;padding:4px 2px}
.day-head{align-items:center}
.day-head .count{margin-left:auto;text-align:right;font-variant-numeric:tabular-nums}
/* 1024: 2-3 col, not crushed 4 */
@media(max-width:1180px){
.grid{grid-template-columns:repeat(3,1fr)}
.today-grid{grid-template-columns:repeat(2,1fr)}
.wall{grid-template-columns:repeat(3,1fr)}
.shelf-grid{grid-template-columns:repeat(2,1fr)}
.art-layout{grid-template-columns:minmax(0,1fr) 320px;gap:32px}
.hero-in{grid-template-columns:minmax(0,1.15fr) minmax(260px,.85fr)}
}
@media(max-width:1020px){
.art-layout{grid-template-columns:1fr}
.side{max-height:none;overflow:visible}
.tries-grid{grid-template-columns:1fr}
.lanes{grid-template-columns:1fr}
}
/* mobile article: dashboard under hero, then prose, then rest */
@media(max-width:1020px){
.art-layout{display:flex;flex-direction:column}
.art-layout>article{order:2;width:100%}
.art-layout>.side{display:contents}
.art-layout .dash{order:1;width:100%}
.art-layout .side .panel:not(.dash){order:4;width:100%}.art-layout .side .toc-panel{order:2}.art-layout>article{order:3}
}
@media(max-width:760px){
.grid,.today-grid{grid-template-columns:repeat(2,1fr)}
.wall{grid-template-columns:repeat(2,1fr)}
.s6{grid-column:span 2;aspect-ratio:16/10}
.util-in{grid-template-columns:1fr}
.stat-rail{grid-template-columns:repeat(3,1fr);min-width:0}
.stat-rail div{flex-direction:column;gap:2px;padding:10px 12px}
.lane-hero .meta-bar{flex-wrap:wrap}
}
@media(max-width:640px){
.hero-in{display:block;padding-top:176px;padding-bottom:52px;padding-right:38px}
.hero-side{padding-right:0}
.hero .sub{font-size:22px}
.hero-stats{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.hero-stats .chip{justify-content:center;text-align:center}
.hero .cover-art.hero-d,.art-hero .cover-art.hero-d{display:none}
.hero .cover-art.hero-m,.art-hero .cover-art.hero-m{display:block}
.ghost-no{top:142px;right:16px;font-size:104px}
.scroll-cue{display:block;bottom:52px;right:12px;font-size:10px}
.sec-head p{display:block;margin-left:0;text-align:left;flex-basis:100%}
.ledger a{grid-template-columns:1fr;gap:5px;padding:14px 4px}
.ledger .lmeta{display:flex;gap:12px;align-items:baseline}
.ledger .ld{display:inline}
.ledger .ll{grid-column:auto}
.ledger .lt{grid-column:auto;font-size:16px}
.ledger .lc{grid-row:auto;grid-column:auto;flex-direction:row;align-items:center;justify-content:flex-start}
.fbar{grid-template-columns:repeat(2,1fr)}
.fbar input[type=search]{grid-column:span 2;width:100%}
.filter-count{grid-column:span 2}
.shelf-grid{grid-template-columns:repeat(2,1fr);gap:12px}
.today-grid,.grid{gap:14px}
.util-hero{margin-top:148px;min-height:300px}
.stat-row{grid-template-columns:repeat(3,1fr);gap:8px}
.stat-row div{padding:12px}
.stat-row b{font-size:26px}
.try-row{grid-template-columns:72px minmax(0,1fr);gap:14px}.try-row .artbox{grid-row:span 2}.try-stamp{display:inline-flex;grid-column:2;justify-self:start;min-width:52px;padding:4px 10px;font-size:10px}
.search-box{flex-direction:column;flex-wrap:wrap}
.search-box button{width:100%}
.tag-list{grid-template-columns:1fr 1fr;gap:10px}
.tag-list a{padding:11px 14px}
.foot{grid-template-columns:1fr 1fr}
.foot>div{grid-column:span 2}
article.prose th,article.prose td{padding:10px 8px;font-size:14px}
article.prose table{font-size:14px}
.pager a{grid-template-columns:60px minmax(0,1fr)}
.chapter{grid-template-columns:32px minmax(0,1fr) auto;gap:10px}
.tile .chrome-vert{display:none}
}


/* loop4 round2 */
article.prose tbody th{font:600 15px var(--ui);letter-spacing:0;text-transform:none;color:var(--bone)}
article.prose table.verdict-table th:nth-child(1),article.prose table.verdict-table td:nth-child(1){width:34%}
article.prose table.verdict-table th:nth-child(2),article.prose table.verdict-table td:nth-child(2){width:21%}
.sec-head p{max-width:44ch;text-wrap:balance}
.chapter-foot{margin-top:18px;border:1px solid var(--line);border-radius:16px;padding:18px 20px;background:rgba(10,9,8,.35)}
.chapter-foot .nums{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-bottom:12px}
.chapter-foot .nums div{text-align:left}
.chapter-foot b{font-family:var(--disp);font-size:30px;line-height:1;display:block;color:var(--rust-tx)}
.chapter-foot span{color:var(--dim);font-size:12.5px;letter-spacing:.1em;text-transform:uppercase;font-weight:600}
@media(min-width:761px){
.util-hero .cover-art{left:auto;right:0;width:min(52%,680px);-webkit-mask-image:linear-gradient(90deg,transparent,#000 24%);mask-image:linear-gradient(90deg,transparent,#000 24%)}
.util-hero::after{background:linear-gradient(90deg,rgba(8,7,6,.94),rgba(8,7,6,.66) 52%,rgba(8,7,6,.08)),linear-gradient(0deg,rgba(8,7,6,.82),transparent 58%)}
}
@media(max-width:640px){
.hero-stats .chip{font-size:13px;padding:8px 10px;white-space:nowrap}
.card .foot-chips{flex-wrap:nowrap;gap:5px}
.card .vpill{padding:3px 8px;font-size:11px;white-space:nowrap}
.fbar-select label{grid-template-columns:1fr;grid-template-rows:auto auto;gap:5px}
.fbar-select select{width:100%}
}
/* ===== loop 6 (pass5 critics) ===== */
/* pager + topic tags sit inside article.prose: kill the prose
   orange-underline link leak on those cards/pills */
article.prose .pager a{color:inherit;text-decoration:none}
article.prose .pager .t{color:var(--bone)}
article.prose .pager a:hover .t{color:var(--rust-tx)}
article.prose .tags a.pill{color:var(--ash);text-decoration:none}
article.prose .tags a.pill:hover{color:var(--bone)}
/* table headers never break/hyphenate mid-word (VERDICT) */
article.prose th{hyphens:none;overflow-wrap:normal}
article.prose table.verdict-table th:nth-child(2){white-space:nowrap}
/* topic pills stay one line, one height (design-systems) */
.pill{white-space:nowrap}
.tag-list a{white-space:nowrap}
@media(max-width:1020px){
/* keep-reading rail panel is desktop fill; More section covers mobile */
.side .panel.keep{display:none}
}
@media(max-width:640px){
/* two-column cards: pill row wraps inside the card, never clips
   the third (skip) pill at the card edge */
.card .foot-chips{flex-wrap:wrap;gap:5px;padding:0 12px 12px}
.card .vpill{padding:3px 7px;font-size:10.5px;gap:4px;white-space:nowrap}
.card .vpill i{width:6px;height:6px}
.card h3,.card .dek,.card .card-cad,.card .card-meta{padding-left:12px;padding-right:12px}
.ledger .lc{flex-wrap:wrap}
/* Four lanes: vertical ALDEN AI BRIEFS motif off the copy/pills */
.lane-banner .chrome-vert{display:none}
.lane-banner .in{padding:24px 22px}
.lane-banner p{max-width:34ch}
/* topics: single-height pills at 412 */
.tag-list a{font-size:13px;padding:11px 12px;gap:6px}
.tag-list .n{min-width:1.6ch}
/* verdict table header fits its column at 412 */
article.prose th{font-size:11.5px;letter-spacing:.08em;padding:10px 6px}
article.prose td{padding:10px 6px}
article.prose table.verdict-table th:nth-child(1),article.prose table.verdict-table td:nth-child(1){width:32%}
article.prose table.verdict-table th:nth-child(2),article.prose table.verdict-table td:nth-child(2){width:23%}
}
@media(prefers-reduced-motion:reduce){
html{scroll-behavior:auto}
*,*::before,*::after{transition:none!important;animation:none!important}
.js .rv{opacity:1;transform:none}
.card:hover,.tile:hover .cover-art,.card:hover .cover-art{transform:none}
}
@media(forced-colors:active){
.card,.tile,.ledger,.rail,.nav,.chip,.vpill{border:1px solid CanvasText}
.hero h1 .w-watch{color:CanvasText;-webkit-text-stroke:0}
.ghost-no{display:none}
}
/* ===== consistency pass (RSS + every-page audit) ===== */
/* selects: dark glass + custom chevron, no native light chrome */
.fbar select{appearance:none;-webkit-appearance:none;padding-right:38px;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='8'%3E%3Cpath d='M1 1l5 5 5-5' fill='none' stroke='%23DE9168' stroke-width='2' stroke-linecap='round'/%3E%3C/svg%3E");background-repeat:no-repeat;background-position:right 15px center;color-scheme:dark}
.fbar select option{background:#1B1712;color:#EDE6DA}
/* cadence chip in rust family, not frost */
.cadence{color:var(--rust-tx);border-color:rgba(206,122,82,.45)}
/* card deks clamp so foot chips align across a row */
.card .dek{display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden;flex:none;padding-bottom:0;margin-bottom:14px}
.lane-banner h3{color:var(--bone)}
/* article measure widened, sidebar void reduced */
.art-layout{grid-template-columns:minmax(0,820px) 340px}
article.prose{max-width:820px}
@media(max-width:1180px){.art-layout{grid-template-columns:minmax(0,1fr) 320px}}
@media(max-width:1020px){.art-layout{grid-template-columns:1fr}}
/* hero title legibility over bright art */
.art-hero h1,.lane-hero h1,.util-hero h1{text-shadow:0 2px 30px rgba(0,0,0,.75),0 1px 6px rgba(0,0,0,.6)}
/* footer headline matches hero treatment */
.foot .big span{color:#C24A24}
.foot .big .w-watch{color:transparent;-webkit-text-stroke:1.8px var(--bone)}
/* nav scroll affordance on small screens */
@media(max-width:640px){
.nav nav{-webkit-mask-image:linear-gradient(90deg,#000 88%,transparent);mask-image:linear-gradient(90deg,#000 88%,transparent)}
.util-hero::after{background:linear-gradient(90deg,rgba(8,7,6,.94),rgba(8,7,6,.78) 62%,rgba(8,7,6,.45)),linear-gradient(0deg,rgba(8,7,6,.9),transparent 62%)}
}
/* orphan last card spans instead of stranding (no-JS fallback;
   fitGrid refines when JS runs) */
@media(min-width:1021px){.grid>.card:last-child:nth-child(4n+1){grid-column:span 2}}
@media(min-width:761px) and (max-width:1020px){.grid>.card:last-child:nth-child(odd){grid-column:span 2}}
/* ===== Nasif photo fixes: covers, stats, dropdown ===== */
/* covers never crop lettering: portrait tiles stay portrait even
   when the wall is filtered; art fills its exact-ratio frame */
.wall.is-filtered .tile.s3{grid-column:span 1!important;aspect-ratio:3/4}
.wall.is-filtered .tile.s6{grid-column:span 2!important;aspect-ratio:16/10;min-height:300px}
.card .artbox .cover-art,.tile.s3 .cover-art{width:100%;height:100%}
.tile .ovl{padding-bottom:22px}
@media(max-width:640px){.wall.is-filtered .tile.s6{grid-column:span 2!important;min-height:240px}}
/* stats: fixed number column, tabular, labels never shift */
.stat-rail div{display:grid;grid-template-columns:58px 1fr;align-items:baseline;column-gap:12px}
.stat-rail b{text-align:right;font-variant-numeric:tabular-nums}
.stat-rail span{white-space:nowrap}
.stat-row div{display:grid;grid-template-columns:64px 1fr;align-items:baseline;column-gap:12px}
.stat-row b{text-align:right;font-variant-numeric:tabular-nums}
.stat-row span{white-space:normal}
.hero-stats .chip b,.dash .num b,.tag-list .n,.filter-count{font-variant-numeric:tabular-nums}
@media(max-width:760px){
.stat-rail div{grid-template-columns:1fr;justify-items:start}
.stat-rail b{text-align:left}
.stat-row div{grid-template-columns:1fr}
.stat-row b{text-align:left}
}
/* custom dropdown (replaces native select UI) */
.dd{position:relative;display:grid;grid-template-columns:auto 1fr;align-items:center;gap:10px;width:100%}
.dd-label{color:var(--ash);font-size:13.5px;font-weight:600}
.dd-native{position:absolute;opacity:0;pointer-events:none;width:1px;height:1px}
.dd-btn{display:flex;align-items:center;justify-content:space-between;gap:12px;width:100%;min-height:44px;padding:10px 16px;border-radius:999px;border:1px solid var(--glass-brd);background:rgba(237,230,218,.08);color:var(--bone);font:500 13.5px var(--ui);cursor:pointer;box-shadow:inset 0 1px 0 rgba(243,231,206,.18);text-align:left}
.dd-btn:hover{border-color:rgba(206,122,82,.6)}
.dd-btn:focus-visible{outline:2px solid var(--rust-tx);outline-offset:2px}
.dd-chev{flex:none;color:var(--rust-tx);transition:transform .25s var(--ease)}
.dd.open .dd-chev{transform:rotate(180deg)}
.dd-menu{position:absolute;z-index:70;top:calc(100% + 8px);left:0;right:0;list-style:none;padding:6px;border-radius:16px;background:rgba(27,23,18,.97);border:1px solid var(--glass-brd);box-shadow:0 30px 70px rgba(0,0,0,.65),inset 0 1px 0 rgba(243,231,206,.16);backdrop-filter:blur(20px);-webkit-backdrop-filter:blur(20px)}
.dd-menu li{display:flex;align-items:center;min-height:44px;padding:10px 14px;border-radius:10px;color:var(--ash);font-size:14.5px;font-weight:500;cursor:pointer}
.dd-menu li:hover,.dd-menu li.active{background:rgba(237,230,218,.09);color:var(--bone)}
.dd-menu li[aria-selected=true]{color:var(--rust-tx);font-weight:700}
.dd-menu li[aria-selected=true]::after{content:"";margin-left:auto;width:7px;height:7px;border-radius:50%;background:var(--rust-tx)}
.fbar{overflow:visible}
@media print{
:root{color-scheme:light}
body{background:#fff;color:#111}
.nav,.overlay,.search-btn,.side,.foot nav,.scroll-cue{display:none!important}
.hero,.art-hero,.lane-hero{min-height:0}
.hero .cover-art,.art-hero .cover-art,.lane-hero .cover-art,.ghost-no{display:none}
.hero h1 .w-try,.hero h1 .w-watch,.hero .sub,.art-hero .dek,.lane-hero .dek{color:#111;-webkit-text-stroke:0}
article.prose{color:#111;max-width:none}
article.prose h2,article.prose h3,article.prose strong{color:#111}
main article.prose a{color:#111}
}
@media(max-width:560px){.grid,.shelf-grid{grid-template-columns:1fr}.sec-head .brush{display:none}}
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

    Dark void ground, rust moon disc, C seal square (cream enso arc +
    mountain peak + ground slash, rasterised), four lane-bright
    stripes. Same mark as masthead/favicon/covers. Same bytes every
    build; no font dependency.
    """
    void, red, cream, rust = (10, 9, 8), (158, 42, 27), (243, 231, 206), \
        (143, 52, 24)
    lane_rgb = [(212, 95, 75), (201, 122, 94), (201, 106, 62),
                (206, 138, 78)]  # A1 lane brights, LANES order
    px = bytearray(bytes(void) * OG_WIDTH * OG_HEIGHT)

    def rect(x0, y0, x1, y1, rgb):
        x0, x1 = max(0, x0), min(OG_WIDTH, x1)
        row = bytes(rgb) * (x1 - x0)
        for y in range(max(0, y0), min(OG_HEIGHT, y1)):
            start = (y * OG_WIDTH + x0) * 3
            px[start:start + len(row)] = row

    def disc(cx, cy, r, rgb):
        for y in range(cy - r, cy + r):
            if 0 <= y < OG_HEIGHT:
                dx = int((r * r - (y - cy) ** 2) ** 0.5)
                rect(cx - dx, y, cx + dx, y + 1, rgb)

    disc(1030, 120, 210, rust)          # rust moon, top right
    rect(110, 125, 490, 505, red)       # seal square
    rect(132, 147, 468, 155, cream)     # inner hairline frame
    rect(132, 475, 468, 483, cream)
    rect(132, 147, 140, 483, cream)
    rect(460, 147, 468, 483, cream)
    # enso arc: ring with a gap at upper right
    for y in range(185, 445):
        for x in range(170, 430):
            d2 = (x - 300) ** 2 + (y - 315) ** 2
            if 105 ** 2 < d2 < 128 ** 2 and not (x > 370 and y < 245):
                start = (y * OG_WIDTH + x) * 3
                px[start:start + 3] = bytes(cream)
    # mountain peak (filled triangle) + ground slash
    for y in range(240, 420):
        half = int((y - 240) * 0.62)
        rect(300 - half, y, 300 + half, y + 1, cream)
    rect(205, 440, 395, 452, cream)
    # wordmark + verdict line in a 5x7 block face (no font dep)
    glyphs = {
        "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
        "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
        "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
        "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
        "N": ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
        "I": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
        "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
        "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
        "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
        "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
        "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
        "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
        "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", ".#.#."),
        "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
        "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
        "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
        "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
        ".": (".....", ".....", ".....", ".....", ".....", ".....", ".##.."),
        " ": (".....",) * 7,
    }

    def text(x, y, word, scale, rgb):
        for ch in word:
            for gy, row in enumerate(glyphs[ch]):
                for gx, cell in enumerate(row):
                    if cell == "#":
                        rect(x + gx * scale, y + gy * scale,
                             x + (gx + 1) * scale, y + (gy + 1) * scale, rgb)
            x += 6 * scale

    bone = (237, 230, 218)
    text(580, 150, "ALDEN", 11, bone)
    text(580, 252, "AI BRIEFS", 11, bone)
    for i, rgb in enumerate(lane_rgb):  # four lane stripes, rust family
        rect(580 + i * 128, 386, 580 + (i + 1) * 128 - 6, 392, rgb)
    text(580, 424, "TRY. WATCH.", 8, bone)
    text(580, 496, "SKIP.", 8, (194, 74, 36))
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


@functools.lru_cache(maxsize=512)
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


# Inline patterns, precompiled once. inline() dispatches on the first
# character and matches with pattern.match(s, i): the old loop copied
# s[i:] and tried ~13 re.match calls for every character, which was
# ~84% of build time. Dispatch is exact because every pattern below
# can only match when its first character is the dispatch character
# (re.match anchors at i), so a character that starts no pattern is
# plain text and a whole run of them escapes in one go.
_INLINE_CODE_RE = re.compile(r"(`+)(.+?)\1", re.S)
_INLINE_FOOTNOTE_RE = re.compile(r"\[\^([^\]]+)\]")
_INLINE_AUTOLINK_RE = re.compile(r"<((?:https?://|mailto:)[^>\s]+)>")
_INLINE_EMAIL_RE = re.compile(r"<([\w.+-]+@[\w-]+(?:\.[\w-]+)+)>")
_INLINE_BARE_URL_RE = re.compile(r"https?://[^\s<]+")
_INLINE_ENTITY_RE = re.compile(r"&[#\w]+;")
_INLINE_URL_TAIL_ENTITY_RE = re.compile(
    r"&(?:quot|apos|gt|#39|#x27);$", re.I)
_INLINE_TAG_RE = re.compile(r"<[^>]+>")
_INLINE_ALT_RE = re.compile(r'alt="[^"]+"')
# Emphasis, in the original precedence order within each first char.
# The single-underscore pattern drops its (?<![\w]) lookbehind: the
# old code matched against s[i:], where that lookbehind is always
# vacuous, while match(s, i) would make it see the real preceding
# character and change output (a_b_ c emphasised before, and still
# does). The trailing (?![\w]) is unchanged.
_INLINE_EMPHASIS = {
    "*": ((re.compile(r"\*\*\*(.+?)\*\*\*", re.S), ("strong", "em")),
          (re.compile(r"\*\*(.+?)\*\*", re.S), ("strong",)),
          # Flanking: "* 3 *" in "2 * 3 * 4" is math, not emphasis;
          # ** pairs may nest inside *…*.
          (re.compile(r"\*(?=\S)((?:[^*]|\*\*(?:[^*]|\*(?!\*))+?\*\*)+?)"
                      r"(?<=\S)\*", re.S), ("em",))),
    "_": ((re.compile(r"___(.+?)___", re.S), ("strong", "em")),
          (re.compile(r"__(.+?)__", re.S), ("strong",)),
          (re.compile(r"_([^_]+)_(?![\w])", re.S), ("em",))),
    "~": ((re.compile(r"~~(.+?)~~", re.S), ("del",)),),
}
# Characters that can start an inline construct (or a hard break).
# "h" is here because a bare URL can start mid-word ("xhttps://…"
# autolinked before); " " because of the two-space hard break.
_INLINE_SPECIAL = frozenset(" `!\\[<h&*_~\n")
_INLINE_SPECIAL_RE = re.compile(r"[ `!\\[<h&*_~\n]")
_INLINE_ESCAPABLE = frozenset(r"!\"#$%&'()*+,-./:;<=>?@[\]^_`{|}~")


def inline(s, footnotes=None, refs=None, frag_base="", _in_link=False):
    """Inline Markdown -> HTML. Code spans are protected from formatting.

    refs: {normalized label: (url, title)} for reference links.
    frag_base: article URL prepended to #fragment hrefs (RSS content,
    where a bare fragment has no document to resolve against).
    """
    refs = refs or {}
    out, i, n = [], 0, len(s)
    while i < n:
        c = s[i]
        if c not in _INLINE_SPECIAL:
            # Plain run up to the next possible construct start.
            m = _INLINE_SPECIAL_RE.search(s, i)
            j = m.start() if m else n
            out.append(html.escape(s[i:j])); i = j; continue
        if c == " ":
            if s.startswith("  \n", i):
                out.append("<br>"); i += 3
            else:
                out.append(" "); i += 1
            continue
        if c == "\n":
            out.append(" "); i += 1; continue
        if c == "\\":
            if s.startswith("\\\n", i):
                out.append("<br>"); i += 2
            elif i + 1 < n and s[i + 1] in _INLINE_ESCAPABLE:
                out.append(html.escape(s[i + 1])); i += 2
            else:
                out.append("\\"); i += 1
            continue
        if c == "`":
            m = _INLINE_CODE_RE.match(s, i)
            if not m:
                out.append("`"); i += 1; continue
            code = m.group(2).replace("\n", " ")
            if len(code) > 2 and code[0] == code[-1] == " " and code.strip():
                code = code[1:-1]
            out.append(f"<code>{html.escape(code)}</code>")
            i = m.end(); continue
        if c == "!" or c == "[":
            # Image / link: inline dest, full/collapsed reference,
            # shortcut. A failed image is a plain "!" and the "["
            # is retried as a link/footnote on the next pass.
            is_image = c == "!"
            if is_image and not s.startswith("![", i):
                out.append("!"); i += 1; continue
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
                        named = (_INLINE_TAG_RE.sub("", inner).strip()
                                 or _INLINE_ALT_RE.search(inner))
                        label = ("" if named else
                                 f' aria-label="'
                                 f'{html.escape(title or url, quote=True)}"')
                        out.append(
                            f'<a href="{html.escape(_href(url, frag_base), quote=True)}"'
                            f"{t}{label}>{inner}</a>")
                    i = consumed; continue
            if c == "[" and footnotes is not None:
                m = _INLINE_FOOTNOTE_RE.match(s, i)
                if m:
                    ref = footnotes.ref(m.group(1))
                    if ref:
                        out.append(ref); i = m.end(); continue
            out.append(html.escape(c)); i += 1; continue
        if c == "<":
            if not _in_link:
                m = _INLINE_AUTOLINK_RE.match(s, i)
                if m:
                    url = html.escape(_href(m.group(1), frag_base),
                                      quote=True)
                    label = re.sub(r"^mailto:", "", m.group(1))
                    out.append(f'<a class="autolink" href="{url}">'
                               f"{html.escape(label)}</a>")
                    i = m.end(); continue
                m = _INLINE_EMAIL_RE.match(s, i)
                if m:
                    out.append(
                        f'<a class="autolink" href="mailto:'
                        f'{html.escape(m.group(1), quote=True)}">'
                        f"{html.escape(m.group(1))}</a>")
                    i = m.end(); continue
            out.append("&lt;"); i += 1; continue
        if c == "h":
            # Bare URL autolink; trim trailing punctuation/parens.
            m = (_INLINE_BARE_URL_RE.match(s, i)
                 if not _in_link and s.startswith("http", i) else None)
            if m:
                url = m.group(0)
                # Trailing prose delimiters are not part of the URL
                # (round24): [see https://e/x], {https://e/z} and
                # 'https://e/w' shipped the closer/quote inside the
                # href (…/x%5D-style wrong destinations). Bracket
                # closers trim only when unmatched, like ) already did,
                # so a balanced (…) / […] in the path survives; quote
                # entities (&quot; etc.) trim as the quote they render.
                while url:
                    ent = _INLINE_URL_TAIL_ENTITY_RE.search(url)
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
            out.append("h"); i += 1; continue
        if c == "&":
            m = _INLINE_ENTITY_RE.match(s, i)
            if m and _entity(m.group(0)):
                out.append(m.group(0)); i = m.end()
            else:
                out.append("&amp;"); i += 1
            continue
        # "*", "_" or "~": emphasis only.
        for pat, tags in _INLINE_EMPHASIS[c]:
            m = pat.match(s, i)
            if m:
                inner = inline(m.group(1), footnotes, refs, frag_base,
                               _in_link)
                for tag in reversed(tags):
                    inner = f"<{tag}>{inner}</{tag}>"
                out.append(inner)
                i = m.end(); break
        else:
            out.append(html.escape(c)); i += 1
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
            # Loop4: a leading "#" index column is dropped (fixed
            # layout + wrap instead of a clipped verdict table at
            # 412px); pick numbering lives in the sidebar.
            if header and header[0].strip() == "#":
                header, seps = header[1:], seps[1:]
                rows = [r[1:] if r else r for r in rows]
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
                    cell = inl(c)
                    vm = re.fullmatch(
                        r"(try(?: first| second| third)?|watch|skip)",
                        c.strip(), re.I)
                    if vm and not frag_base:
                        kind = vm.group(1).split()[0].lower()
                        cell = (f'<span class="vcell {kind}">'
                                f'{cell}</span>')
                    cells.append(f"<{tag}{align}>{cell}</{close}>")
                trs.append("<tr>" + "".join(cells) + "</tr>")
            # Fixed layout wraps at every width (loop4), so the
            # wrapper needs no scrollable-region tab stop/landmark.
            wrap = '<div class="table-wrap">'
            tcls = (' class="verdict-table"' if any(
                c.strip().lower() == "verdict" for c in header)
                and not frag_base else "")
            out.append(wrap + f"<table{tcls}>" + caption
                       + "<thead><tr>" + th +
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


# Self-hosted fonts (pass 5): Oswald + Cormorant Garamond italic,
# variable latin subsets extracted from the A1 prototype. The woff2
# payloads ride inside build.py as base64 and are written to
# dist/assets/ under content-hashed names at build time, so the
# publish set (build.py + content + frontmatter.py) is unchanged and
# no external request is ever made. @font-face lives in CSS with
# __OSWALD__/__CORMORANT__ tokens swapped for the hashed hrefs.
_FONT_B64 = {
    "oswald": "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"
        "/z9OCQ==",
    "cormorant": "d09GMgABAAAAAFr4ABMAAAAA7LwAAFqKAAQAQgAAAAAAAAAAAAAAAAAAAAAAAAAAGnkbrUAcMD9I"
        "VkFSghwGYD9TVEFUfCciAINkL1YRCAqB7zSBtlkwgZt6ATYCJAOGHAuDEAAEIAWJPAcgG4nNVSNi"
        "twPiLfk/9pGBPA6oDkZHRUnl2pH9/zGBjrGDtSNaVo6dFJ4dLDCVYCELy3PtvQLqR+Xdeuv0uebh"
        "FpUzSw0iQiydcliTTpzv+BIYtBhpzYyRuske+cQXLWeQ/sEJwDUra5Eurj9EU7JZ8QxsG/mTnLzD"
        "83Pr/dhY/MX/y4aRKyoWzYCNERFSZYOF0YhVZ55nX3teG3lep3pV2Ec2jarqguYhsYEOiOJPs23J"
        "Xh8AhA/RBelD+jHyEhkkzQwR/djr3r0g67gow8LFEqmWXaay7EQlChPnqvv/V5fSdlA+B24sIcmW"
        "D0L89gLJ69cqW0qkRH4B5tJU9x3xuD07gA/8kKy2ZEo6U3KzBKutWoKbwXWrb3Cu7+vuYFNK0gA2"
        "KdDQA14a+w9J2BOW3397xEqeE2xJfaT2ouJb4EO3x6cmW/tNhml2H7eqPSPg4Y7IRbFnhzb9b6QF"
        "20ne52MomvJ2neR9pKa5rkEO2bEXJJ7RjCxcCzu7m+Tov8wObWtEpa6QdZ7YlhXjPYfGtFMAFp8v"
        "XhqVSi+l0lNlR5csR0/935yZfdVvb7KlVJqR31OB4ES0u7Kdifatl/CMp16bK1CBBgCcDIOdDG2a"
        "rf23S1aZGl9d5YgFewNoIHkK+xkrY3GZ+8bfm5q2/y0gaaG4UFxnUBY8C0XQsb2QS8fQq3NafACH"
        "/bukCCxICVgGkesEXDDTBRyowAjweMIRBnlKIe4CpAWApxkQSqROo+HxnEOdQipDKnVFqa50fS5d"
        "hbI5dypVuilduqhc2mXr/5taUo19xZuO8oLyAi8sAJYOUUZ/pJ3RjG3J8havtK24bC+WZWlcrrVC"
        "faUDEkYDaCDaBAUm8P//943v2ivvgDWA9MCaFKbhNmgvsNdAH6RZKNNZo0A5M9/Vl5YshwZ6hwNo"
        "O3lIX1dnujLPkFa4kvQVIcRCFrHQiGtcab/UQ7b0JUxoO9VnHzvEIuQiaHeMLY13kSzzE85TUVER"
        "b4B+7OIABEFw+gEwKsgwyFwLQxZYeDdPmDBvt8O82x7zM06YTzttPuvZR0IAwMr4HWIVFbCAq5G+"
        "+GoKPiBdhDHu4fCRII2xyI7unwJFQHzxvn8WEN+8aO4U9vFssNsHxQFg3pTx4dLfDSgAgEF3ZvLW"
        "KzMFAjPLFhA9+7hY/P1dgioIFBwfCZmYhJSMnIKSmsYyk1baloVHAQBrWG+uTCXxAVsIxgkQQs0Q"
        "DcwOMs1XWy4AqE8AU+C1O++Gxdfw96kpOFEHW82pw+hIo+BS6fwdU0UO9cPQKZ/kl7xZccung5io"
        "oWUy2u/k3BCRkaF/aUSW0rlT0H+HFHVOL+nW29b5SUFaTJcQhR9QExoF/4FgiVu+EXHpm8vZU9TL"
        "r8aIV3KK1h4f+BLznibl/yfJs8/eEyadSOohZIi7D+kIcbMscIrLtfPXUsH3bzfmIpDXaNdncpPs"
        "/CUDW3n1lE9e1KaTPCm6TIA2FfWiWvP6wSff/oIgdE0TMa2YX623nq1dqZf9k7QLLX4QBEt5bIDZ"
        "neStVT5CgiXvWARPlm8NAn1yRbxWIPevu02W4U+m2xftplrGylqOJKQnnin+mOoJrzBDlycQDoZ7"
        "z7Mc2nI/mTrY5Bx8OURbj6mHsFqkhFJgFjnIoJZITR7SuHSSbZku34v7hDWJSw51HcwfSz1OJ8Rk"
        "w6Pcb+Odjs3/leD1g+A55S9v5K9DHjwRvJqb5OeVn0rXWXMgm+m77mbI00ldupbPClL8XTCIGf7D"
        "u9MUkwbXFSKbKVsk1Fq+1fOHxJrIVcD4SMjGmP0C4+JDiGmQ6TiwueQxCGVKFf4+TYkm6Vp18enR"
        "J2jCYuE9I7HESqjMmrDcOhtUmFK16Xc1ttim1l6HNTiaqcP5TSdYmgYgU7QgAZ5Y+CGHmBJE5ZL9"
        "MBGiwzumSDGoYsVhi89CkQQGNMZQzCQFSaoIaUJYhbEJZRfGITpXHuZuT+ThH+dCUgHx5TkZAHKL"
        "GJfJuFxCVIVqsBqhakNYnXqoBik1iqtJQq0hYpYuqJ6sTK8+ODwo8OCZKq3HsAFOQQjFGGkrhm1I"
        "PHs9taQDDm4OOYwCFYYxYg5IQhIECsZwGGSEaSCY1gmCBQIOf4oh7MLLkqXLEUGQoUPLQpycyBYI"
        "GhBMKNARJbEixZNNiVIoTmhA0Axq5WN53sqhQwaFC7pk637ro0USOfoh1KiExiQzW0JzXQg+R90t"
        "t4IA/x5BbYZXTYWak7YoyhNn3BEBAgoEgAQdMkyDE4wC8h9hJzkBcLskIKEwNxjy1LbwNZdJC3f3"
        "auumw9yn7T2I2FwTFlm859TXAG351ZRphG1f2Guf/Z2Tzknbb86DnZJeF6cEl1q4zA6YowoAuKQ6"
        "wIMNAAZOvREsggAUQxGAIggKEIA3MdDbd12Og48DMfWTvdaLtjzpCAk7msB239KdneXGuu4tlANx"
        "xJV3OVd1lxPKhLZFVTdtdzh/Fgi8ecmeL/VAUfPghbqjR3mXVG5Px2idSPYeK46x8tsu0z1f0IUE"
        "6h4c5Yr2qLDKVRqqjMYp1qBxLElzjaMjU92m5D2Fuqp9CES8NmRolSxmWQD7zdV6u1JhwgrztOpm"
        "8yWc2+R8MpvMOBFOKAJQvFEfDcT0APDHWhYv9+GSZaeG2T4stHAqBP8HlFsE45S73WzH/xsA6EmR"
        "IB0eQB9qHwCUENBshdGPRAaAFvz22jYI0QH4YiwRijbHCOkl1uWBVGYJinPmssBhQOsOgn/KHrwC"
        "/fOy2ypcVr4WB2iXASB8FyD/9QYgIxv2fCR9Nkq4rnUtAHAOwlUJOjWjeeeNzceGIDNIM99ZT5TE"
        "S2995bvpDICSUbo9ntvNvfAm5HdxDV/fvlZ+Svu6CkD4ADB7ybdopCVWOWSjs1531OGDO5k2eN6k"
        "actMzTTk3I7JftkaR5jAECQRMAxMLFw8fAJCYioaqbR0IpcuDp8rgdFum+zxmm3ezEa2sXNyyxWQ"
        "J194qYBPMper06BRkxatLZ73G7pHv51O2uW8pVY77VlnPOeUY97wjAEHvGqz4952wisN6M/jW562"
        "zgUTBh200ALj1kpiZpEiUTIIio6CioaDDUcgE5GTkFKSeYFCjCh60QzUmmVJlyFHpmxWDn4eXj6F"
        "CgSFuJSpVqFSrSovqtGpTbsOver1gQDABoNwkdAmPBSHh3hicR7jY+zbFkIAgL6bpyAS/GNmoAgT"
        "fFozB1H5SDa0cJyfRM2JiwLGV6/8mB11BRhfMB9IuTQAZMIScP0E3BHokwmFPAYilEHTtNnIy9Tj"
        "JkS6pLcLNgqVUCDgDJWwhWtNmzczZehEwybEFegTUVS6H0WiEAJUwCspSFflWG9mEwaBYIRqoUry"
        "na6CMipIqjIrkCNz0sCa/oRnqdrAdL/3NQQXyxk9oylKvABYU3igz4f5wLWlQzJE4QDdSOjuGXUB"
        "jaEJqaHEC4AB5CWkj6PPzxpPX7m5SW+SmyjMIvZ7zXrGKBzGTS8O88M8RYk/Cp+8aaQN+lk2qAAU"
        "JX4ArDeNtBCNYbfre49SXSTrcQRjUggAWc6zHUxj4l3kgEucECJXFVEitBfSCSc0pABylBAgMlh3"
        "s2jhlR8yoU+/WGS+8AqgKCFAI8DNdz0hFa4IkALBXQ8yCBKYlVe3xTiWT/cl2Gb05sKm3F5EMnKQ"
        "IIHNsUUQ0F4J2W61lpAg0ORzmVrsNnPNP5ejszRLJ8H1bi4Zs3T97BZQvl7PWZo/ij4vL231apWA"
        "JE7it3T8936QR7uUvbBA/jnAQZXNfeSKMPeM4wADjgjraIWc72PPcSJPFAeDDIkroQtpEbSAjvfu"
        "1EjcYnWj9E20X2OGSNuCkSu3rmqjttCaIUzFBQ6xoJS9ROgjRcnByuUvoKD0uSNRoV+OhxNuzZg6"
        "aRaHdCOcWG2VivYveZTFjk8jEbiTVqW16neylA5/jGoNtuDcz33qgd3G0aGO+hSS2tr8+pHFz3Cv"
        "szp4OKmC74DTJDNagB1zIUZMNidNUTRSAQOBRJEXnHkAj9P8m5+EkHEMFBazQH/J5LhnsvNQaBet"
        "xpiK7zG31tMqN7BYBVQ8KpqJwb0DXn9cjjWgPEQpzCCbsxdQdjkeqCCrgGwpibXsHvJdxoJvBAAk"
        "NbMZ8rt+gzvNWRxEcH8KMFcs0wW2RW5Ow08nAhoYJPR9YwBt2nlYvezhVi5h9ZyvuQBwRjsZoQ2X"
        "SYa+yh/eYM2s8MnUEia3+jgotTmCAMMGu0Ih6rTfO0rNYk1dNRhRhdQa2wA/2KbsXel4NA+D7d8E"
        "LNWBxoQmQHUinHwvCFWNG0JCEav1x7g+uGKIzAmf5+QDui3TFWpzhnov3p+b6xg4bV03/7PwVkH+"
        "uWJJf1TqaP9k6c1SMKqZW51klG3l8VqG7OKmsIVecRRvnpZInGiQvwkJQ4pbSdB6fiNTMduPG1io"
        "vqsfHPFvrW9chRj4nuk8ham2pOZHcuLwfr2cIcKjTtVY1PZB3D+IVc30bYM6R+W4TjTkDni3hPGF"
        "wErNLmju52qCCpQyNeUStif8A4dZXNveMgezPoRbEpAh29G1PWy5EGu/bOObAb8Ot/kf6hRtSEcf"
        "Er4cnaBa50Gjtb7It/6CYrn3fIDtrACvcafWXn3fpYYubK57yMQvFUPtwu6Zxzmh+ebx3suAaHvx"
        "11kfct8QkU3HqiA49VGVbxybOcdcoQ42Zzft9I/T+fSp3H7mwEQMoDeik3XfI3jKmrCUz2E2d2m/"
        "f2vTxSEYNGi2f4+IILqQwVPC38qSQLVZSu7FVfiOIUVOxy/u/dZj99kMe3ieH4pbQoAFfkPiSMPQ"
        "jajH7K1uLZMpvUVMxY+5UdcD7b2Ritnz49rAQzpeUnYevc7xynayZVSsN3vCTySah+6c77vMEGdw"
        "DHVbBSm4L/sXA/d1mpCiN7G/IZO0nqydPsfgx8hDdyVbZkxQZgTsUVO0RhL3sMu8QjBxGjhKLpyx"
        "LmoUEIdMgkAVoK90LcvAqji3IwHALOEn90OrqNEGdCdO3iyMGpPH7eGuxd/mSsfDCeYSNZQgSk07"
        "5NxXr0MGqNYGHXoDlIWVTurkqUH6x2x6/myBOtzN7XKCIv8xUm/JDAUgTjzrlIRPymotG/X4frS2"
        "Lv+nlsAUXJjJNkfdsG5PXMtHjENs+4fU+MTLmj/VWVPieMBMI71GZIUuLo53Z0KpnEdo9V4JrzWN"
        "uWf/YRJgWkpPZLyt94ufl9KV34flKc1ZI4swpreUYSpSoMrUmKKnq4cN4puKNR1st4WxFO/w8VLR"
        "G1MxmazImxJbjOsdPluVpv6Jl0zvXLiIEhledTj9aXWGha6rrZ6lTrwQXgv6atrgQE20tcHFTE1K"
        "ZoYIThH3r6QjYdAEXdC3jwbaJ9ALRQwwPbu4BMNr+5iy1u1C68uCC4+azJ1zAsUpUx55uNX6aaZK"
        "XeDF83y2k2I6qeAapne02CtJ/VZhxC7mHSXkqMFiO1S7h1JRywgJtiqwhZBK8dP+kDipvs9JQkh4"
        "NBadUd1HIgN3FsuQr0nJMhuBDui3Z9sBXQ+83giKp7ejHuqPM78J+ADT4nGsfTdFxTwGVyGT1dWJ"
        "HiabE7HVXiyCFX1WN1W3KAWXmtDKEdMoMHOAPvtZPou6uRyb8Y2+xT8HCxm7k94FZDodpmTOxt3F"
        "bYV2CoMcmyukeriHXWpwNN5auuI3hlM8Hw3C5FFf+blXaUHelvJrgZtQSkFbPZSqG8zfBBRS8b9s"
        "n2FL2cheMjptNbkHsTkQSF8ReNl1URUSF+xTQ73ZHxSxsPbypteu/DX88e+rLfXWsdlrEfpfbfHh"
        "mv+VtjszRA5P2agK04Ygl3H/zxeYZUz4Vq2iFnXqQ4o37nk0JgCT9yHQW18bD8ZOTSZvMURqRl9m"
        "y8qNYYzk/HO6vDIrcXC5TMJIKrjyYHit397fvPcpikQV40WS+Jcjv1mk4ouW1fr49P3XiLO1qSUV"
        "W9zUEP6VVi6Sc12nuLgeEnPFZt/QKWzOck4RM/DvTHXWJGLirF6mtDnig5nm9L4rCD44FiMuYSql"
        "FSujqRdUKj1MN4jIEU5OHlARh2H3ff9k2ZGKDM71vqGKEK9m85mZfh4zYx2VmI7MSDGri9mBgXth"
        "WZ0TMvQSF7vChd5bhrXuiHMNcxT8/8/N2m1RHeCLDnjLEo7sLXwsnRdF0n4ezmGApvhgyhTXqwyi"
        "KEo+pIiYKU2XIlz1jQXIqYOfZciB8SSAEKCWn+EIhcAu0G1iJ22FQS4MU8efa+XiNqvD9kLT8YqO"
        "POa2K+s8iLE5m6RNBBkdpONQRkR/ByEEGeudYIcdbJBdHTZaLWFrJoYNZrNT6+S+aEp1tsfmwc/0"
        "P/sG7otagQbUyGMoZ9s06mLS5fqjpEsQd53W25IOugYJLiQ14natraHGQ8oUOrtZYhbhC/qNJ0Ew"
        "vs/arM2iS/iDOu3QBLtEvakuKsOixRYcsf13q+/PqJPXDoOtIRRa7NmykziWx6wuAynnhbqX6QLn"
        "DdN1dSAUCS+30uO5QSaTg9FSA2FomH0UermGa6cfuCJU8ScuzZ04PnOBI2eU8ctK7crUNiNNfZYH"
        "6GIOBWPP1hwjsf31OaZToMTZe7DsV47T51xk29GT39JitGUcjaYhl4CdPJPYQQPSNv4tI3Xh974p"
        "cVLv2VTR6OLh9MrbdJd9pg5Xsqkw7T5VC2hyPU8LEN1p9gYIKun7xBxX9mi+r9aeyQCEXr2hePda"
        "XNgahFLUinRxzFO2cRONZ4YLkBpWOFS373wb0S+2eBs4iAidK7FlTyN2Dhgtvkk2sAAO/9nnfiro"
        "A2NuyWQxsaqVUfmGEkvRG6qvaBqnnTy0CfBNCj37UWN69ZLrMWjyyp90PiuoaAHPmmacnNmw5ftV"
        "Gj7lkrO4iE8anJbNUipDtrcHhVfaby2Pg0FceICiNTntw0j8G6NHKMigSd5sDAIS7m4auEbHcCaE"
        "1U4ObNpqoSeuV5SuiXqJTGoFTLs7WUawZu8mPQS7OahvpRuNk/2dNULq9uGij4rOjrmi93c1SVup"
        "z0Xn+uEfcaw53Mdd7phvZbJYN+g8sRG4DFwXaOU8909Ti+lma05IcwKJuBpJvInI8Rq4O4pMHZwn"
        "fOZsg4CSNqlRomqyPusKY9z58H8usDEWg2XUQ+qmemRJ8czZpgP9SopFO2HUs71gD7uzjGYuyWg1"
        "Mi0PW6artmW8pkN/Wc4ZmBJFTw7aix52PMI+ZsYlSHmJdrzOBr0MUaoVEDp/qzSWcSNfnmZ+9nCz"
        "9cm1W/zAZwTzSvydMpOz2ClG/24xN48OxPNehCX7oAuCv5NQqF7HAVihm+xCr6cu2zrjcm1PiTxe"
        "XeW1iJM0s2/qak/8IfLdT5MCWndHjk/jS2v2OP0Rn9q9t5Zy08zB6o3e5GN9WdLRcuHTh3CYVLa6"
        "E+mN2TlyQCH+iJ+aS06UrBOnlWBePIMLzTpQGnAYg5tKhBb+zZ3SJrhT6rx7AzlcTy6ylnqOh0nF"
        "L6C9caz4YwAuvbDUBlD4iM2A/73obziu+th8zCBQOXhB+AYoDPGFFirzDkbCiFJazB+Cpw3yDA10"
        "Y9mfyKPNXF0ESuXWooxndmirP18cu9FxyJ6muc9I066+7405Ace8nu4omMdlQzqm9q10zdieYwCb"
        "zr8UCM6EHQTflgODNBYNwr5Lr7/lOXj8pUruE3q44Zy47Z/cnu2llgUsjPZxV5RNKpuVgUe/eB7r"
        "3o9iIVl/1eAW+UZfyXRRge5xOmvL3bvqlGbHOR6zwY5l6b6DP7T5B7fW6EW45dU8TJ5hg6xlu5bV"
        "/kHKfqPrjK4HGMfB+SbxXsIzhlyR6F58oy52fBybo+PtKJheAXDv8ogPFMAzscupSS6fcY6pTy/T"
        "cS8L6ssIV1+hy+wJwryjlSJNzEx92Yw/soxZwm9z08wNKDvUD8Jp0n4d9T86ZOi5cKPvfVP4Ht87"
        "fte8e+Qefl/wBiXD2qxtWN0iO10aJ45gofRpWsThoY5+tUhU2b3jyso70CAjfpyc7cOdGSRgoq5H"
        "jCFuHnA3IhAiU+Nepi2mWNsHgbvsh0vLJCF636CPKhZzRY4akO73PsuDd5Nh00rh6uAdnc9PJyt5"
        "OBDSB8NT+IV+HWeX6UVvdwrCrP6wt4nRdbndYuY6XrOBD5Qj2C33sI3unbFZ/ENc0b0ibLauZ5os"
        "qcj+PldMs8pcCdc4Yqs0q8XC7JmeFrnMVLe8ATCLj40nP96viHnrUqGVlMtC2ZAVm9S7OIjwh83W"
        "I4s8l3q5pUwwJbsUWAvbirVTN7u8Rt7lKn271Yl2GyYVKXUkkgMR3hyeCEDQObdldOT2dedUsNKV"
        "IAtNhXLcCeyWaU7vNLNgQdXamn18+z//V2yWe+QLKhkFcvcmdoOMbh3RVdBdmcFNwYxwZuJEobzh"
        "z2lbJt1Z4Z+uzSzOKpiqTXNlglQUQ0VvOgryX3zD8F4kiqEDVKGqqzIe3gMP1Bpi4z6RZqZejg18"
        "oirS5ngo8CminfDmJzCGUAy1+PxOzopZXx7mZZHoKPENJFA06jKIF9VvBKH18Ny9cQvUi6JtTehp"
        "OHMBnlQB9KUvpPriFIHx8eyiClOS3ENSyOq5CIZo/PLc0I2OUQuKoXy7VPgDJ/2frKGLxb6UR/wL"
        "rLDq9c2vW+FgYWhr8CIxVpFXVEK10nNdFXlg3Z+LVsRBzV+ADKyoIz25nj64FXO7B5rDw/GZ0QVE"
        "fZOAFtGG0FA0WJXjdXTb/aOMIOZhz7PUFCYlp3f5onKJjYSsPdMz8VsFJmESa0m8H5IFl2n0c33H"
        "qPJJNkl3c+TAZ/RDDTte/SfVxZ7cAX5ChE6STA61mlVGPwr8EfzsdiOMwVyzTPI9v3JOQeJyZjHm"
        "d47WFfXFWzHPmL14gl1NtzF6DcUFhpTEmTX5r89+HiTGI0IhQkYoFKTQBEZY8VUqEe9CBEPmUbRg"
        "dMgpeBErslEh+iUQvNxeZlikyvTMuK3H2A/QMO4gJ5G5A9EH1Eci5cXISTRjPp7kh3kAZuE+k9/I"
        "DxqWqNwdl6x2VqsO+P7NnrWgGW+rTKRrPZV4C16YRfSJq/pIwsHhWIjIc1ENRWw00ovB9h1f8X+F"
        "cYm+hMP+8LjbWAEY6i8lYgSCN8YqTEvPp+jxrk7ZVUdJ/aWq4HJe91XL/NVInFC0BG/+QupvuIoi"
        "9BSS0aNKqgA+euOCIuM6Vjnm8Y52liwyeKNdRGEJJSKiDaGjsCfk9RaM2QvGWCG8KX5Lb1Eotv7v"
        "/rVx1QkkFmopBn8Zg2StuTVlNTAFJEfo5RoWoBtmGJbK7JzX7VbG/loVutbhMyEYwjXJpPhEhnk+"
        "sSmjj9Tgtdm5t+s5aqkk1aGtFTEPA6EbHcPWkqOSSm2AI9cgEscKFnIJqVJ93lrySG43VXVm4Qqp"
        "ii7lkoMmFyvOVM0bdSpW+eK1NzkOQmdQmRwZRWIlmpJzUCM0idfY5fjPlh5mqOz/g5NKUEMi5CHJ"
        "FRX+lJEXWXdOOWqAsVxVQMbrIp7GlVcZH+0cvLqr9Wyk0xww/iQpWqXP1MmfDKXG04Qn1Eo7Lm1k"
        "Qclh6QxIWZeSUYxT25nR5KzdkdfhMdwH3otGqlyZuQ82u6s5e5BeXu3OjxlZcYxbNAwi0c/0dPw1"
        "bUy8zSaFaPzXLWrJ6Nvlzncqyk2iQSbD33d6Wu+Gij//LPu9X6/N9dm4gBsCP9Ok0d5VvGHBTIiB"
        "2Uh09zX4ASkXXvglE8ZgbVt/aXK46PeJVK362Cq0/oh2vuTvibQrUsuFOM19o71fypsz5SS7GZ99"
        "9G+c6Dwn4lrH8GZiHw8XrNwu5iqBlB7qKNVvZJbR3TlDFSXdCZnFHWX6DawSzGMdrpIfCKnl43OF"
        "oyw/Y0FybXliZs38xbxehpsx31JfliKYsnCL/scRKpV5yYSIYz7Qj6+71jjKS/n1lmnzj+d/2we9"
        "eFMXPtCiGh1SwmBlR41DwqYsxnvT7HJ8fp0K/tWZC7T6wLnxRK8nPo+nxlQblJnKvm8i9EFVtnPT"
        "EVnwfpSSz2gMXutgP02TXKICCUZ9K3zVx1+S1cYpga4xu/6jMtE3Oonq7TG6aT07zvguy1Cn9DkP"
        "fBFZEow3x96OrLzkJusy63XGQsy2PsMTji/jgcI3tIUJ+RVy26I4s//5V6RUc50yGm961vvcYH6w"
        "nKUrzhNmYQR1nEQnCQR5b1jk02/OXSu1rv3n++ob8zdmOsOqWKH/3AUqvR3FUNmjKwnR4R8CY1c6"
        "v0d3ya0L5qUGquPBJqf0TmxLiZXE+DK/h09DGa+8tcdA7IHlH9CtDZAhMwSrpbd7iHVI1snn1kjg"
        "Pcii2ZfiJTFHW4PXAtV3VL7lXwNYqPOvRqEYyt0g4m9goxiqO77GJGPke7raU232knRlB+ZNyZ49"
        "aUYwhG+XKu0cFEPVuayAWcQdDY4WhgcG2U0AgRsvG6M2D/jBhCWq4o4XrHZ2qw4y5atHLDj+eetj"
        "PxBhggjn0vIpLURyI5A7CbRzSe06K9t2qcOlai2M5xvTAAL6pC03xTAG44W4/F2BdMqZxs7ff2Nj"
        "UJzBe4TNMuG7/Lmc+P3PfxHKNWxwG/RLh3dLl4vCCwneXxgJI0kGRjt+x7hidaWxeQfapfRtrv0i"
        "lnPYPyAl4LzjOSd2yLP7oE3DftW1u/NdYo5CmzEaOIJv+Um4LB8IIUo4HKp+5e6PtXcWsP5iaTeA"
        "RmlsS16589FxXQkL1gtUtm6d1rXqf3z64617b6SdsUkOmfl9Kt64JWNy64VZFzV/3LUGNXcfQcJI"
        "cqshGogYy078+6AqEsEQQb+St69BLRT2+Ad5tLrpRTMyo76nRP/a4TMhHReSyfFhZj/zX2Md7ocw"
        "YZbqNB+RoGrVkvYnIKlxu4+5l9JFyAamwJQDFXLe9Tthct0Y5KENjfyO7ONkTUOnCeuMOnnHMCla"
        "fd2bCJOCY5ExS4KXkNOEahRxAzWKoWJrjNaqgDnfwoXa9JufK1AMFfwtle4XIhhimlfu/QHMPHgr"
        "rJCjGIkTFsscN+TffIgLpVyx1NLiBJNqzqB1xSkfqO2kRcVJVsrUZVYUpzc/AKkm1FaFeNxKyHeq"
        "hf02r8Ki4fAlBt7lOXAt159iNxGzjwRIw8tsC76Pb1hFmKqjLo8PhG4Equ5qev9vAM8uE/zLLbC7"
        "MPtGZ7jBmEJdXye49Wfi8aQznVd5zqpI/kFGOHQtkHVPjWIIX6WQ9r3BTs3LXRfXMD9tNLzGnRmJ"
        "YqjOCAowJat1OHGWv7woKYqQzhOU7X2oJvZCaZk7xFh6sXpEjXrFgqPTgpV/yH3BoRL7S7Jf0n2x"
        "5Sv7v6kzBnLSO6iObhxgs+DiS/B+vP53glzE4oA9AEB5njED74HFB4oPwRuh5hkuG3JA9RuJW/zf"
        "bha8e077AGFqP0T+gMev/wS49ay6QCHeYCXka1TCfluq3Kzh8iVG3qU50IMte9NoXU//NahhlqM8"
        "N0krXMPZVDYs8jmH/PYKYabRpymf0zD+xx/2HHMHxZGd4UKjs+JHuC2aanlxgj56VKt7sU4fFtBF"
        "Acm0L8Zn4cZYK6lerF7bEC9ea8ZHCNlWsA4z5re1RdV+86MpwziWYRqB+mYVMeNVdmNiFd02lP+B"
        "IjbPlj7EzHdMxrfY8gJxUYbYQoYVs6Y3BGwFKrAdi2k5geQOfOUoKY2PEc4vV9BeZ9KZeTFbJVq9"
        "3DYyjdUHjLrskGpEPRWgTaxsM+1t1IoJV8T1b7bU+3OLY+Ikv1miiuV+72DQfl9tTUoMaYprRiVG"
        "O2hrZTfQ7Crbx5HCo9PNoo4yszNU/3F+cKDmGQY9vVizzMJNBVsx0wVuxWLM664ui9ep934lWsjw"
        "YVuNKwNdDPNPReacYJd5BWsL5sdyHc3lZpsht4poZ4YjqzwJ4WJGwWZ2rQjcVS404uOmhTawlZ74"
        "HFG+sUife8Ovi9FIve4rbnWJ8AdpHq3DuGmOhactV7raD7PLHLGivAlVq7raJeJIiv1+0see++v4"
        "2m8ZM8hJRHSg+DC0AW6a4eIyBlr6y5SO/dvk5B9tOJueUG2R09gs5o3wLgyTHTfRWLm5LtV9UIZK"
        "EN13qcwK1XCc81qsOoETT6czTm/5i63PmOQss11l1Kh78n9pv4UW8ni8Rd+SSRokogy0C5Nd6o+6"
        "ny63rm1dk+DKLUBdclPq5zjtJ3nno40pLtKSQ89lyLU3aZ2sy3H4zspI2uxICtu+bMxoc+qion5i"
        "2ZatMtsc2vUKx+oQ1ZeoUpbObqD7Q70/kG85eFIS01al6rAi4CdGP4IcT2vV93zzoynXONuy3kPH"
        "L8i+B8Kj09JdR0VKlTds3cPt28MdcJ8sbzDF7qC7lafyVzOw9GLLiAX1gi4K/6cj+pvnZFhpiWbS"
        "zGsWCV86GHWzZieDXlpiGTWTmrUMjoOD9/ea4lG0SfRvtKSn55SBL7G/pxwDqe9sX/X0bTL/u/Fm"
        "+ISiKJmMRt/t2k1jt3JL6K6sth0SyQ2xT2ZIJDg6nVbIqlA1C2iNws533d/vP1UPtZdlnwA+VpzW"
        "fMa3qUTiHHNeYDF0JZZRtT339muYg1WoPFfvpuBJJaV4buFcp6tQHytqrozOc6X3G0E5RfjSdJOo"
        "9hQYxgvonj9CiooiUKXtNqpM6Qlna6zjDLhOljYY9asyUGyJDXkHMBoQZEdS9Pc7JC9l0pJ2qBZ1"
        "/NuFh9iXpHhm9h2JQsYWezJEHmO4E1AZKKCYzG6CwRzHKqnA1ucYZTtdmAOVfNAHKfRfVnFfMKsB"
        "Bmu8469+zrmFkXCBX33kSGZVSbLJ8jGn+uArtupS85Y4n4dua0DzhM6fNfH+3BuDpDyxg0qblHtd"
        "e2PJl3LBVXyLJfdABz9Atli+TS65qeGbq9fVn1vGV+P3LP+t7a/Bqj8cqfePZMIoMTZ2ns9vTkde"
        "/vOjBGQv0jvWNnbAFGtVzOh5766Pg7QGqymqtMXekxpjqEp5RzmqfGpebmaKwUN1NMRVWt2BKIBA"
        "5fmace+4SXesNM4COTq/6oqPhdemaBIaHWrNORGwJRpDT59LrnFne5XgqGOUjZ2307mkX+h01+aZ"
        "dDq9o6DD2OEpLE6Ii69oM/y2bfM0zTugyrB+JIgJZKa1Ht/6g/mP1kFGlzj1Sh5oI62bLWuNaokr"
        "/o7PWP1TfNxdOuu1hTSWQZenqhJX/mlpH2Ty46uzvqayIq7iw8SrShEeJT8a+5cMNNC0DamSB1T6"
        "/ksbRTKrMX/HmalVNcEVTRLVZ2opjYL99l0NlwNH5m0/cHBtQV7jLpBEqCaZoQkxNgWM8oLfmGXZ"
        "c8qsifrQanNh+bcmf0EKwou2Z0jaIzV/ENjvDMbJpX8QQpLFnEL8yQ81EvP5rcm8ZUpLeBVnrv9d"
        "Zo2mJwGM0AnmX3mxvzbvkaMSRHmnFsHhrLKxEoXyFxs+gl+wK3sbkEGnkCd4z0xGLYggGSzGYq8z"
        "XZpTThWl3eyIhVQqElx5TrHramqoMXAq1yCWLAptfLtdPicubwQAK9V5mviDpY77yn7jDzkg6c6k"
        "jv/blYoD2jv7eUy9jWmzzYuvj6muoCeKp38c5ezn3i19ICujalKGY8eCbfka+QtG361bbWkOi5KJ"
        "r6IJ1MBrXRlXlWn9U/RJJjQKIWoSlHaN2PZQU9TgfJnNhvV15GKRdb9U2B6fOzG/Rb68ZBUVjiI2"
        "ZHRVsnW9UHpE6CaVzO0UeH5mCZj22ViuqTvba1MDKQX/4IDzj5feomNJ3RhCxyVoLzn/fGo3zXP+"
        "ewZeEsT5FBddptEOHabS570eHBv1j8avqVj3VnvB3ITVFUzOXRX1Eyrt8CEqbddJQAjZNqJYxju4"
        "4H5NmjenJq0puryrgr15bgT2JCWf83Xy5uRh10h+d7DYbz5xjPRZ9p8ZjFcPcPYhuiUSbbJTPcLY"
        "gZbJSCIDs9wY5A1YT9GgTR+ZXQrSWiqu+3i8lRlsXHgEOcu96xqzqir59ew5X6tK8dSWyutenshK"
        "u0rgvK3QXuST5DbuSTvdgb3DngOq2/j5TofaSxsQE39TeuvhOGg9rHunFafYbuLTeFk0zu5sZFW+"
        "ZE0KbA94YSkd/haRSJEdTezVvfe7XKZ1goxId0X2XjDdotj0BM29c06sWvrQ3nz9zGI3IpXAXzC+"
        "tRvKZOyJ1s/NEsWXvVu1IfAsluhLklfveDqnosqSlORJlFc9vT2nqjJxjv6VqMLFdDe3IlebEWpl"
        "5G/Fq1xgZXa0Y/EB1cvtxtK3TOnG1S5VGE9OCnSVR2V/dxT0KRV7QfUXlYEcW3pmi1Gru7YdOYOk"
        "biDGkYJ2MhNWxF1c432jrdj9hUmNeMLwL7MmOfsQaQPsQq1r7agPSDjGWHaJqK3YUtuWN+mMojW+"
        "ocxS5nE8/u1rr8bpZ0RW4ik4Yz0xxemZJDN5Cs3C92vC0Q6raVJi8BLWpnne5gVl4OrLU7Ty+5mE"
        "zk11d0K1sBHhFiF/NcMLQCkaZSkbIU6h9TpxA+ATRp+pLKa9yFLUwQiVVDXSMjJO8c29+dRSbPJz"
        "H7GRuF51ln4UodcYN3pKGw2a8PQWV9X8EnAeKw7389rpTsdk69jS2nypMUZVH7t+ZdleRuAap/Fn"
        "S3THom2qkFn0/32iBc52huJuf1XYkewKRQOEYLvwiuoSSl0X0jXnIHIGSVoKn4GCl+TMVLdHStJz"
        "DMGFP4LXsLRAvMLXPj+7IJwxyzvtK948R5T3hzHBZ9+xVmzL/6DkVrgVsYnk0dqi0i6HW5Tka8yv"
        "gufLlT86C79p/TFfap03npNfFgf4hDHD6FMO1hX3p4xeusBpyrQm6tbsH2G7riiFWyZVi4lTDrUm"
        "IUi4a0dSrEFdQqovRdJAt9Gd9pYJIPYPnFE6Kjt0vYY7NN91doPRZ5qVbEqG9L/WyEYkCB1h2/j8"
        "vY5kaP8mKNSOn54mNjZHeKbuWGzR9pq0AFdQeAQ6hXzxuNW+lO/dVkE6C8Oxt/wXN3H3oawwgmhK"
        "pd9barQVxVBVuiXqLmPeKQtZ8+eGdbA0HjaHYDvEZZ/6Gg8hRr55pZyEkbA+nGMC2z+JsNvNgaSX"
        "XpbrrmQgJxHR8gGeKFTcaRHCGMz9RJOQZOXzbAeRKej6z1rV3QLLhC/y69LWtHBDe05EkLuhl47k"
        "Z1La0BZYaYSTwB3EnOnbIeK0ud1kiLI7U0cHDgITC1ez8Qae+JP2ngymIwMSCiSZdpCOwqt+88c3"
        "FfSeR/ciFBt3irURsqGtDGYpwrPpppRTZjpDScc+dA9q3sia2q6U+fSqTSbaD/fk+Up3YngOd91o"
        "9RWyWDk/GDV+lc44LVHljyvSvjpUr5xg9pELYzE2SpO8LbL96V2mvJfoBbWlP6Mx90nw6n6lbYNh"
        "EaOfHJqbtC65fs8vGru2izYvF4smt4iuv/ImReLly8DRiaT1L1BVG0rwITz1iO4ANAw5u5I2Cz53"
        "Xhw2NJTJzeqFvWz9h7wjTFjPnievN5L7LumpCyhVL5g49u0wDWSHkG/ehl6Mg999G/58JUwQcCoC"
        "E8jcXbdo41uAI2jUIOIADH8ECZFhzl8fa8BL+9BFw+g/bPT8aUFQABSHEA6JfS9eiaLK63CqowiB"
        "w68hOIEQwwOa7C8h4ByEmMhXBxMz5mFPsarY1e79bfP/VpWqwp6W6/ylgqXS62kevAXMe9+SMZ+x"
        "n10dvibvUy3zrRplqZL8UkGl4Nhg1I1oJHB8glzHtSEIA0mMt4nrxo8L8iKYOgRDdP9NsAoELa9c"
        "tH5zuxZrpudPXNAgGJj3Po/Jij6Hlji75HWjHSRx+FROEllNUro4KIZq58gCw/tnb08mYSSuB9x7"
        "TiIEb3ZSuLjbJGSYUQz1Xx018Be0uVJHBs/ngnTf85ri4wl+WmYbbq6uL92vbLCgErBQ8HsnPoKv"
        "21axlRgmJqYSsSLvZtWIaoQqYSnS1oPntUr1rtu6zsDDsMnC6IN9+aRBscmQEBE4bELavfDCVdAv"
        "rwGyb/9VBLTWFCzMyR0t9lgGysN9cdmB7qyMluxUQ31+hkHdU4xXft6SVWozyYXvecv0wXT7/3Ju"
        "suiNPqcMB5D+q0CLQtqiy02yWtu6st2hbm/qbH+Ba2iuLWTwEHfwUrxjlqD7BP/r55T2Ol/Ta6Le"
        "2OACx35gomdUGbIK+a0Hn3OGKwxxoleRuywtTwJHL3pF0padVxxjsDXmZM5Hav+NaPevHHFSb05m"
        "lTrKPX5fvFfDmfp8O53xG8Y9q4oxFxeG6wvqPH+QaZ/j4p/FEvHwPDefeTeCtmY3jf4inXaFEK7c"
        "LhaNnBgRsR5SaHV11Ig1gPSa/FKCPJ/GfMZ+Hedt5wYwL3fQHGupE/syFU0MP3903+iw4ocosZlP"
        "wkhR0S2Fn/MXFg+DoZdFvo/MKSRKFUGDwfvHwwLR3tHCnml0dUFXaYw13fvjc3lz8lb9M13f0EWz"
        "igsueD+4kDdLch8MFa6mWiVKcdollYdErYa3lrx1IiwU2tQe+GdnQXdxoKfJ0KQu9SR15TotveXB"
        "vtjsvC5FrO/snPZZ2c6cvASNR5dsyc2L1AtWnmXQfqfT2e6dA0JTlCc9WuyyxaQmFGoS87Md6v7b"
        "bbDHnTrk9Sd1FjlrldGRH3xXyHbhK3qFYMfyxFZtkc8yy2u1dJbn98dml87Ldczx2419RUXdhqrc"
        "vqzs/oJ83/z5vmCwx5naZ/eYOwo99ZqlXZAE0uYHIj/yAy0kgVh1BAGzY+eHQrf8QrOl3SlY2/au"
        "Qjy3UPt+gKmGJTBLKcAX/kGLLBf55gWkfkgCC2CpDjw/aKzGbV1dG21KvSGXbe05Hbb+rPLF+jGn"
        "1GE2b59syEwEyq0o+3uEur+fC/4xMLuJBP6xnH4UoCj1zSEE+p6U04cCBAWvNw1uJuMRg9NkfEmu"
        "ys/qGuBGUJpIdJInkGMzlaZmNxyfQynVeOyxppRKu9jL3Yco2iOcgzsDdJmrKCEmQC1tpTsLO2dn"
        "g/rqtu+XSk42P5cy9/XhF9JjP2h+r3Hlt/oZtrVwjtcukSZl5B1tz7DLn6i546FzKQrlH+P5EVYx"
        "mNM0uJkPCQamyTj9p/zKPT1rzow3F37qVhskv9vtQjKphrSOFHnsLwVnHSVU371hwYIzwaLm9+5V"
        "+Fj1gJNMLkbGSdxn6wie9msAo3SrsDUxvUlYx6kdz/fKdMSy6AsYvRFhoNGHo1SaL9f5m0kOkrNt"
        "7Tvr05dHHtt4itjLDT/wk4sotz9Do6PRy5/WAXz+9nDfvks1YhRD+WY5p5+NYqjiyf0w67na0cxc"
        "mt2AOQNVh6IIXVEurWcsJnPJf119tzOU/AO9NfTImYLIvJf/Zckibon5BsavZzMQDJElLvKfCSxU"
        "bnj9ekSlbL8lKhUCajLwu+fZd+7gn10nEAh/5mf8zm38xmc4q3LgWU6YNXGIpCh/yOXD1B/Uet/a"
        "lXdHm4XAEeA1KbUm7VxIOw8jqM15G+0yG+irt6s09hsPtWlVtmZshM2Gc6tjIr7bDQMVrVSONXkr"
        "aIaOsQ4JBVBIqpx5BW/Bo4+KZSqVQj4FVN+nI8ImUrfl1cjz7wqgdli1GNo5w8VR1wy8CA6dAWfB"
        "xiHomAKfGsZXyA3G3E2F5Q0KQ0JgapPb16G50f1MgVKttM3fyHY/pTcY/NNrqE8/PnfTlMdXrr4x"
        "/xmulZFG2Y8TYF9bmclPf+plSB7+2Lb92Gr4ComLQ/5ApVIUcCbTus8qoH9yL3/q37Wlg5d/KYbA"
        "NLiyjCIunrKgvFV5tbW+1ngt3Ja3t9pnHaB7vaDP6Rv7zf739PGtdju+fTDI5IwxMk6Mb6Z2ls9N"
        "852FUbJX7zq+ft0t+8C+ef+SfpqclkebpJ2mfUyn0bPog/TD9G8xDdaE7cK+YWgZA4znmCizgnmQ"
        "eYv5kOVgzWUdZH3AxtgO9lL2KziK1+HT+AX8T0JKFBMLibPEPY6A08HZz5nhyrh+7gj3FPdLHp0X"
        "4C3mvca7xzfz2/gv8X8T6AWdguOCR0KrcI7wI5FSVCHaIborFovLxePiA+I3xQ8laZIyyZjkoOQN"
        "yQNprHSe9IIsRuaVjcpO32yKXpd9I5uRq+VWeZl8QH5cfld+TxGhSFLUKroV8xRrFLsVhxQnFC8q"
        "biq+V9KURqVLWaGcUt5Q/q5iqtSqZFW+qkZ1Xh2jdqv3qX/TlGuGNeOadZqrmidan3a99jPtbR2q"
        "U+hidck6l65EN6pbplunu6z7UvezbiaSGhlj/UfIA9xCga2wJXj5Ye/1v5uCMfoimuDJWMT87lF9"
        "+oZUUgq0/suXvmFDAD/M4yOb4q3F1cnJIS9MPACHBS+C8/4e/8EWvswVCs1VDAHQcilURITXltk7"
        "iw1Le0z4Ul1KMXn6LvTfXqaWd3ZdzEpELbP4kII18Cju0cF4Qce6Kc6fPrnby3QCcerVOg3h+N0+"
        "b2ywPjd5sjCHF89fbG3Zjdtt23Zt5lMd62DJxkVYnzb1uNna4NMFFgOzYOb3GMYY+k70jvg2Z2MF"
        "uO9UAt33uqvbnKLVcKsooFY+8HdRKRODkosLAgjhn1T94bg9jDbhfdh6LTjllLwAUhwQx4JgtD4T"
        "58F5qpRslz2JBtR5b0ygiSsNQsDmWXcMuO2TsDEr/jo1UM9nKS9UCCRptXbGGoVS0aTY4DqBEeF6"
        "zX8tA64pV8QrbBBa4XKSwzSKgbkP3pT0REqo6tSJsmvbSlOaDNbMU+upbYd+qIOT8htWBghLDOQQ"
        "/D25vMgOaDbX0FL5ogkFlMeBf9gnAicCPLspqheoVT5hljHHGAK2IgzrzSqWriv858efum6j15m/"
        "/m2dUkJyHBBtaAdcg9b1aZV2dVGWztlgVn6UFRw5X8qwQR6iUJnW9OB6OkeZjQMuJvRyYb9vQWGk"
        "JBe7xcs7Pl0t8/hgOqSqjzkqPpTTbN9uJOEohDgXvseXCbLUTf+cvKWwBVL2iQRn+xGj9goAthO2"
        "odOR3VQT1cN0Tv+DoZkSzTiawu8vLrSzfa+Rf67itaZk89Hu9u7cMlrp01+s9UXWEqA+pWAnccgo"
        "qQE7Q2T65H3z3BJxXTshky/14bOHn7hmGIdh2ynsqXJp4KbUp/Q9/bHu6IeP5PMOo8CUbwKuUQU/"
        "mC4wH0dJiinasgQLjZP106+lFGL061noo1TE+0x44rD/ZrfZNzgclsemynaRdhOFRfqGCSE5b50Q"
        "aA5IKaIuejbrufiUuj6vPoCjXHLC1VZ/DwOz+jzqGzVWLc9SS9f1w9C3rzoCp1HIkHlChudMTosw"
        "iw6RYDcZQ65uIbZOTL5dtFMi5ZvAj4Dvk7lzvfk/BkDE0UHNDNGgGrrfekYUMc0Styn19YEt7G63"
        "teF7/rgk0s1TraoYWUperfLauvmLuh0vF7j+Y4s2FhSdUh9woRB/OFY0B+dDB+/DjPrS0/oPofnh"
        "EwOgmJTmkBNtjETJEzV0qIV3SU1yQspubxn930Qrhd+TnEuACoLBnRKvwcNU+gZfd3Qrb8Fq2Ja+"
        "3up3AU1x5tuVxKjpcHtze2YowcF7yp8aNYYor9/CTIR6snPOp4Zw68m228O+bRlCQvkt8HrZxHrU"
        "AR+Hu6713OV6v4hsaPD+qyeurMvnZ3y0fQ9M/+YnWn1fO558vad95iqILH8RhG2q73+EUCwPzTte"
        "/GZ+cPZ1FVvEIjAUFDbFTgYNfh4fLx7Trfe6WijXDUOZ/vFvwpsU4zR+1ymX5yXn+B5MqnjMZlM/"
        "KyXwqghiIewJ0dZa+vn57e3d3Xb+32WvE41MrTdZbJN5pR513vhgYyW32ZLxNpNQTA9DuYbVF3hp"
        "/gfcze/xAPsdFFWr7o7QhxajJJxplk2S8n7WmqxiSQrx0GYQicI/V4L4+ke1alqe3H0TBQCLAvID"
        "usxmvMZpKjhU3yK7eNd8iKOXTX9vgshJh3MmsXmS1W3SUMPrU5CogWkHnHh0hDVXTW5TJFptSobC"
        "qRouZOBS630OX9+mWTS5FKNiz8/vXjx5WY7t4eH0Yu8AkEoRVmCtoyjDQ5KRG7ifaGQAKqR+UJZg"
        "yeljcKPjP1++buduw7Mz4w51CZ5yD9/FmBri3umIkgBD1wf00RIk0J3gDQiSUKwSWtIfn9hAELor"
        "zLjquqf1tIEe5+6zdvQ2Z4e7Vds5QKacGl3nXYwrhoqP9f1YKaU6Nqpq8LFiNpkH9mpGKTsXf5ib"
        "4AuuuW5TipmUJRJk3/D6jd3YstGhZM141u163k5tLuZIzDQQA11NTTKJl3XX9x1Jn9P9oN278MaZ"
        "tKkPmmFE+k5prQTOogJoSEHb7xAF+LIOocoIjzv+Oh8/VpuuQeRc8Aj6fqR5qHSEzLOonzk/z+FS"
        "r5oO0MRm90pVI29wc2u0dsNpUJc/Cz3tCXQYwSYsOi5xmHStiUDUx9zBrDzXZ2SN/Y+LsvZCkHDN"
        "hS1RrS4R5vRmZs0IUY7XvKeKhe7IZ1FuZlJ0RbLprHVphj/PQpBdJ64nGiCEltAcZh1avTwu3cTY"
        "wiohlLVGoCCUh9OezH25+KFIem9NSAQK0PX0GyIs9S4lmMyllgyvDeGV0srsn+lMlqbrOFfnagnu"
        "iYpwWT4/rFzaEuEzp3O16gFJDR0N4P+7r79ZxcysTzkioDBRPq1qXI49HuYM5iT6hH/odldimuD0"
        "vJ9pzDnmSpVUyOD9MgWXWxKSkBsmOZeu7fu6VSjqM0jBn/bD9Ltb8amONU3dRfq+ryL/p2vWvkgr"
        "DPr74xiTS9r3Tyyjq9REPROHraXdUg79NQSLqSOpeDmsFislU7FTzLuyg/pr0XXgSnq171In45UE"
        "e6YNy26kYIrjJkQT+ArttO58C6ffRnB8FuQqu+nw5Ony0zpOGcEUCdv6Q4gLOUYqQGjIGc8BX57t"
        "uixraNzUt03Tdm3ffPpo/tvSRh22sSV3DEfw39YhUMpP6OJ7f+5+43LeUkBY0kzqjaMGt15S7pgU"
        "Qjbd0C2e6FDLN6htbr5pzeF8+0pWgbzgUE45zHtU1eV00awdHtG3SJnuN181JQgiBCGaRQQMdJf5"
        "3+X1nyZC/5M4hMEI2w7/hr+ZctpKdNzw/wEhZZxjT8F7F2VohhRjOtWKCxzTxnM5/w5pcNm9yjsT"
        "F4wJ78S2frx4t7gjCx/8le/T62a3AMolYA38EOoA8n3tTx/dXdL4DnM7tPR9zM/QUNzieEwf3Z3p"
        "lExXI0ZEt4bfvEpali+9c4W1hUx0tCeYaAnpmZV+KvpfRC/lNJRac/8hbs7/C3R7mPp9FmcxW6P5"
        "3f9XG3GOTVcwndEf8C912SXjcmKZbn9wVLNtRuyU7SnOvXc+4s3f/uKP/6jm3PAfWo1UvmuTOxYp"
        "k0P9I5oXXHB+4DjMS+z95vSALg8FHsUeVeeIfHsBrUsLvbv5ci2fGsREyyVth1P9gm/tytZ9ix6+"
        "eHHva30ZIz7UhJzEbvn7i5fV0Azd4NqpzlpN1fypLjx4H5See0o54RnVdKWbUI7cvMeeUY1RPvIw"
        "p/dRITT3eoz0AHtfTg7GH73D7DYF/43nl0tN6QXdivrAbIfTu+K86+A9VmRFsUZikh+q+TSfAfBg"
        "c7g/tOlYh4TSLrUMcg6ye985w0zOUz+a2XTPPiyHv9w8ne8TUe3pGFWiY0tGM2nv4+UsGqPOcjlr"
        "jQtF9QJZmoBrr+ZehGETM0mdOF00zqFfKMao0fli74mj28oRR2MiUhruxxhils5sc1N0d3V9vRHZ"
        "1FZdwSBwDKSJc82GmWqTVREU2//rY5uqLxza0k4i7OJZclguEZYfTSOKhbklY7GJdonNZcBDfkfG"
        "OUmWvp1/6CzilnBXiBufqrm1q9yZsMRymljB55M8mGUNrOn9JQ5enZXJajlu+n2QSmHAQ+TRVEoD"
        "cNAqYMRu6zXYul0jHDnh4ev/SU1GH+9tkWNqbjzg8Jwr88v53LrHJ6LFly6nkxgvAYGwop34LHjf"
        "vdvE+roKHsq+v6Zi3HNH9qkVIl4+fkOWtK16kpLpvK9rmy/e8rlxv6Dja86trDmR76l3L7uOZteG"
        "wOr2jhx9tjO0YT1cMWNtXN0+RU1/F5zAk4JXAEikM7v28RscplclaLPyYtNEb5gsGmvVm4JsOh/t"
        "dkcjQUKtmXBH+4KlEyGMiktMNkUqZEJWrEYi4HH4BEesNxnjzYnxSplCrorLcOYHAv7M7F0qSq1Q"
        "yOXaGIvV7gjmU90Om91uyzSCTH6tUjjAvUgjNV1Km/pkrcCr/9MZkM92ha3vQa+8R9yvBxAWh7pk"
        "ZRnalsliKpdWCIEV935I+aQDgv6eKdD7fI63s5JqVG5aeKUkI5TZhWQoAl4pLqR/7CUZstdZiGMQ"
        "7p3bo4nxE47KwDhZORkhK2FX1zXePbUdd3hxUFZ17UwchVkCA2zFazJD5nEmQzhzZUPARFehY1e5"
        "/FYMi2fFMeB3BygD6tW/tvIgk1IXDap2Zn3kbWE1FnlErkcTJUig3e4pmx6J6jjHztu+Ih2Q5dYs"
        "y/+7/U+a1q764I7SJdLfVi2cL6TMXNH3PAWIKJemSl0Dr/NBDacJlSZTW6LvXQDZimxN+e23wCC3"
        "uJ9qDtb5LPv3v16n8upCwsdA0Zum6Aj+/d9MGp7Es7r3mUEDpKVw87upV4LHTHsBsI6iqXw0+6jo"
        "TR1sFB4QFoaQOmkKnYeqo1vPCTVl32/6yiuWY5znayBKESWACdcR8Ch566AXII4ZCOSYMhSqIisW"
        "NK2eS844utK8WmDHmYOQrgyKB+ipA8GNOHPq3IhiJqIZo9c18OCnCObNmhfePJLd5E7Ss7dyadS2"
        "mwKncdEN12DMpdv05SKve79mbMKV1oaAWpxPt3ccrClQqWAwETcg5uzMuF3W2hbGILB32Eo6MkqR"
        "eFqqUNXFuqMmejwJXCmpbZUlQ4HhEK2VgjS9Rs46VnRHhkIWqeutDxmpFBpBXLuGqk+pE6Nhxp4S"
        "95oP265v2No83fYmEorMujZVyFNKGZeC4sQyw6OCWLSEusU4dbI/wQf/6ee+8XVX06UYk31UoJfC"
        "OUXLgEblmNpwrTNA8BiDWWwBcKyrBuHMwgyOBARoM3GMRYBxw9FiL/bLoQ1t8UIXs7dn5ZtJQfWq"
        "j2uoPIJ2SHq/wRDSYrY1E63Zsc5LTXKEz6KO2nAWq6i6PhMXVVXRrkFjD34NofjFQT8EW1W9rKEM"
        "+gJK0o379SQEKpqKmVRB40SXN0A4H9QCwO3ConIt96FAV9ycTtSyqPWyXgEn7WAMGYLf9KRch9o1"
        "Ppc/5CVS8L6WG/kO08WSn0yd3M24nenoCUcR1Cjw/qyZwHc8PVQP2hI5vwi8m7myFEnRtWHqqe4U"
        "89TnfYD7qCN9g0BCbR6ugNsw7JbipGMLhJoJOpi3/yrK3nBLgPR2dutis0KDJK5VxloSWviPLIRq"
        "gWtNaN623IJhiVoG1QZvXSCoOa4ZDqsVFvbFVRRRQVi+2JlyIJpOnCuMxK3Fcf2yM1s7CaLDm+I+"
        "mnP1jAuhWLCtsVkHEnjUX4aYvNepnpADLqsFRcaui+IZfMtLiYHHyaEA88UZ3jpzEE3Fa/SxNlZt"
        "FF31mBIk0k4NkeXeLOscuJsYxzmlmRhdJfjKgSGtEE0Byl4SAy8wKtjaqBj3xruOYLI0lCBMiClc"
        "0TnMb3Z0aOZITr6uSixJoSKRCeq6Lhr2IHfJfjo21EZDrZdEQrpt++XPM8AgJZVDEHc5dJZC/uwP"
        "Ujp6uw7AcwYmxdrNXGCwd3Ycc36ImIkbx5OFJQktb2yJB5KwhcdI4CQxsNLBNqZS9omQpLGpwQhG"
        "lu/+mbISxmZ6Isq2hCK1WQkQWrMQ3KeHRYGW3aIGZhzmF0IJbbmQhFfIje8WbcOvg7aCUEIHrhFq"
        "t9vvUOj0hBxodY0HGc4YOmbqyovnyqaOF/T6nlUuT7u3ccOqO9ONsZJRs3e+mbftpp6E7o7LGULw"
        "hpqNtdBwrsw9/ICZh5jBI5ZrBfhyEnp27vRhtZbYxLmOROyjTFK0zjnVTjNgOEsQ7DtoITJBdONc"
        "PG3G7YxxNlYU+hCAtT4SG4fnIs+2m6wsmrpp+xmcZ14rBh4PGwNj1hmkTBNgp6y66QZvyCGER34J"
        "cmfWyr4LBT0G3XySomqkE/pN0tll/XJsa/Ott+Chid5zb9OERIAAgkdjrizhHtbCQydwd/Fr7kyq"
        "rZ7CGpG4W/154crsJVIpVXO9dG5dTW1Bo3kjtMXq9UTm6cIHx01TFIErDwBX9D6ijDwDivzBRhh5"
        "Wx0pyMcPIJOX/053cbUpHsDG1B2ZQiFgQ55b61hayQ6lq2b607joRK0r+cjSOlOihJZI41qjg2kR"
        "rw2Fq3VVcgj3pOuyFdeTLo0mVi5MPqq8YZbJrGUkO352CY1FnXm4l7GNU9dUjkzCGK15GDH3U2M0"
        "BENmNdQGAamFM/mAOjQNaWrJyDzTNO9CiAmLjeP05j1VYNBlTmpVrZZHWcK29X7sli+NJWhSsI4N"
        "js4YNUfFycnZ6WG73Z2cX15enO0aL+KUZsW48IY47I3WSrIcwyRqNvB/6uyZ6/pKBBelNE0rBtdj"
        "DBG+Lc1YTycrm6eC2crrHC6GsQm+LZQREGSVV8/C5iHXrl5JG9/y7PUeeEM3ohT+t2Fd5vEoGaYE"
        "ozDrypJmLcIIxg2mFCHD4gE+HSKwpbwf6SDYkfqIqkFp9g1jWUSuX30fqRQ6v0WETt27LXlrVhOi"
        "spJH2dWHxnqDEryxK7Toe29syBqOCiq0hElOOXpglgJauBrapZdQBj8slAy349OaRt7iaIrw6AbQ"
        "To7G47WXLS5wJMiV943R09lFKdpjucYXQYvFOG7GdOeoM1kWgl97LNp+2xR7a6S9r6c6OdSLG0lI"
        "QSxSstVxN3qleFfSx9nXBnZeVIBCCDpSb+iazFScubWTdb4UkJGHD7BWrRpDjA0XzPiCp7JFCYtr"
        "eJQbSTMqFIuBW0q3PEK9ZqygklXSVm0Zb9rucOh3RbgNqTx59Zo1Qg2jHDl1lYgUVDoO+DiMA9TF"
        "xSm/sWNOcLNMiQZZySNgaUoTeBBCcstQbB2YmpQanPE2OBczEWunIdQz6ra+xm4dYPVflmGizh3k"
        "jC380PwrfAHnw3Z4dUUmz1evVzuOkX8OX+VioeGrvDM+LZFKw/Liw91qloMgLcb9VzR2igtXGFcy"
        "LSA6kpw+BOU7Zb1KvQsDT3+0rOC8FDyhnZ2lqwT04qtsPPwz0S6+vCjQ1q0SjpLwYC8nvKELoeLY"
        "0Zem5TbOT7AFXXQHa7/XL4UB3h4VXeZdFBk+SCaJUwM2gJvooyw64UdAUyqVWeV7RhKU1cAoZRIW"
        "J2Top7pgeLA8mmO2wzBO4tnFIkD4rC23nqclRrIwEXDTnDMrPt2OiMYeuPdLetrnRvhZ8dUuiWVM"
        "kVCLbrZqKGl6jxHHKnOUzAV9iikhycvOK/wbWpY8JE5UoGO+U9BJqX4yonRtTd8jen67Kwz1jZqZ"
        "vFIz/g7w3hoGA1Qrco7H4sKuaojWqmUiwkncY5iVisj1W9VuAvpZSB3S5YFi6qGQjxY3XRWFozDY"
        "4kn9omntdej0PkEi3reF6HWU6nbesWpxu2oIMmjg3gAZ7onrkBKYikHEbyXdHwANwnCgVLzRqzSZ"
        "RqcE97BuDkzTwTN4rDywsz5VyB6TV+ozorQ2NDmGsQvw52Nb9YuetU6qhv4FAG+nYuBJhcZ5gRmf"
        "9OwayN7Z1D7/Dtg9EZbYK/lUPmDMOs4No5SiJ3iY9tfRXj5KpelyEv3Q9x2x35F7Kop8VvJltqCO"
        "Gkcnc9FtylXazufTsrCLrcopxtDzKB7odDApc4lJtmEBVRPmjA9/H73v9M7xm02rbYZqneRCfMY3"
        "APWQ+mjBOErG9cDbrsw7VGZSVLWcu1YHIuSCCYmV+twglHq9Uamq6mSABZ0lwSvuW7OHPVEpGRtz"
        "tzCoIsAuX1U74A9VEVAzEJZGQJH6lagJzDbMPrL3dGSaN9bjndKVWE9FH2ql45LeXxmbXJqLOXnn"
        "pvAhNfODzB/KsjC3VtUyZhM3lh1E5HqoQJtLqgLpI1ufl2XXC7HCNAMEx7mRoWQslVRVqqOmHep8"
        "eXcALqNajaLyZWprQV4P5FKYQKkPAaVauL6HHCWqXwjBX+XqXXErEZK+DLcBRj7iknd2SmTa14hK"
        "KT0j9ioLu+VGXuOq+L7i1Z9qjgPnQmQ4GI5dKUP4964sSi6t5+RElNaHlLl04xG5mNu80oVVFEbB"
        "8eUl8DZaMcgK8pTxYd6V1Vg1X1yJ/gS1qHHAVK61g3jwqYxpZydoCh6bfFI2niT4vK6rChemFFko"
        "aZFQV3X2DBHlcqbK8KTkzFJBbLDbnZSU8QbptRwEMPUybk9DmIJ3zjzgVubyN1lJ5uIEYYyyoNS/"
        "yF6O+XzO9yk1Mnq7piymp8UIonGxB4yYveZ8Z5rx9VnFmPwIk/LN8O+JBh98Q8rf9ZmrMYZG5qHW"
        "9wz5x5To5WppRrVuC1o1r6l1g3cilbJB4qtzOT6yE0507jxvOOwahLCSzafvlr6MMyoE31H+dJoB"
        "hvQtcRueNTdjnEGuhODU4A/QUOf9YveeVJM1oLebFmnxbl3e6tOslEVJqbRNqewOkVYaTjklAWYV"
        "Sl4Ola6P+PUnyftp2ZIjvsU4N8NgX+oqzZmUIlchsFSEo3mgIoxEZn2aU8o5Qo+dah4tyZO+CSFL"
        "AVxBVaIYShYkSMCSWCXVFOALqOKHSjkpuzfGcL2flXA2pZxyxgIueOesMjOQ6jbMW4Mo3R9iUeKu"
        "GDpW85l8T7wCoagM7DYKiNmwFMR9azEiuxdTGwul93ezOSglGCjPW08DGFCqqo2HVMCnheEkA6zE"
        "oYO2eFHDjtd+vytH1EqYTzgiYWUUODvvpbB5F4QhuAS5EsidsTqQZUfS7eLRx4PIKaZNGkoz26HG"
        "0hm4VQ0Aa8+9VIftcUxRt8854itZhYvzV4TO9TKUlP83XpxY8fgo+Ve8rCQ2HAwZcjKJBHGahSzq"
        "5IvwCGqG7m59Or0rxf1tewQL40fpEl/9M02zPGfbypfLhbYFDbfGBRLWKeUGxjqCkFoqAnmZYq4A"
        "4H+XLAzFHEaYwPF66QBmA08U63snE9Qz0cF1ODicnOx3u8PZKDP4d5lU1I3iFCZVgCdCpWqKwQn7"
        "oW/ALoc47Z4cl6XjGngCXXIWA0i1GGEND2jkBKXw0JJxu57dc709HbU47lVtqghh6oKRw2Hk9Zud"
        "mP/ftYMPZQThReB9nYk74Lc8h0Q4/QGbjPB/dVivGa8WRwM9eZ6aPciGP9V9rNc16/cMWY/w4lVu"
        "FRq8ojMndVaEf53wQ2rkEwvFpSxSUmnMu9uhSLSIFZ7ULm0J30A4cHg1Wky6CJYeChjDw6imkx1W"
        "4IXXo2THENZLm4MmNNLVHOCKoV+8rbAIPNivGc5NAURhrBgDNdyxVLvxeSH+uVr2cxF6nR8jSsHU"
        "fURkeU6VsMyGEhi0FDWgCQ29VA7BDJ+cHM7q59CAlTXwbXLAnP58OVAqP9Vh5EcXL4sK/MayHX59"
        "QN/ax0AJxjM4Qjvdm5lKsBPZCAiOzwYblYpmfWQLQ2Nd1I07fjPoUgSQcmUOoQ/3Bv/NvgJcAd8F"
        "ueajDNtu0BpAjN11mLSGsTyhgaPyTx0HmuRcFm3H6VRHMGU+0zWG368REYwEpdc8AgJeg7ZLKNUw"
        "wbkg8cXpa/Dl97BU8FAblGiNP0usm6QSzesr5c2AI+jwVc9llDFHG2dELhZIcX0udkUNVziO1KSh"
        "0lIV3XKcOnNrIlY4XD4ltCeTCJA7Vuz/V8X69IGdLn7bawPnu/igjLKyrnb9fn+6tVy7dnv99Pri"
        "gFhopC65hjFJloC6auoaZ3hwIuQV7N+9e/pu865M16yNWZ2+V09i9a07glSfGuVrVx8cO7iPsVy2"
        "sTP79WRdBl+WiCHpu+HDPPpIsYo4ejf7yE01SaNCRFkKd85AIWrnou8TMem33ncVe3QUsZ/+ZDAp"
        "v1sGt2Px3+4xXSePKP5r5F0JVAVpGYgcGx3vatdN8FLHb3yUt4fjYAwN5gUWNzQHfwfjRg78TzUK"
        "L/TxtcIiBAArMA+eCx1piEa5ofSx02VBMuzDHPzOc495tdanwrQTbieUElpiOIqDxakPvoXV1Vry"
        "a16XFxlvnTVyEWZl6dKs8Y2FjwXUhiQ2jtmQbht1se/yLLxJ8oC3WVzoEVC/6Ig0Euotln2T/C9a"
        "z9ZZStLxeNlip24qQYYdy4uNvPV195oHs4t23A2OZEpMqPD+RM6DbgLu1NBsqV9QLQ3/yEhoTT9f"
        "pqrBCEEMOhI2daxQ6QpHUkMQNHhugR2lGNheOZcexcLhQUMrWvK0fEMNmBMtEbTeGWyrQ+SAqbM+"
        "8CNULjSZkOxiTiE1WKh5GvZTvKKtMFP/tsbMqDJgyMse5a9fv1nlHKGDavUyzrLTB/0jGPclWT0V"
        "ZBCgs8Hjr4EeucIOuQmdd26KMVGKQhgPhEDUAst3ce732RB6FNfUVSlzvMT1+yggTJyXdBw5U5Hn"
        "JE9TQ5ncNxhHURsUzEtZ5Y3gbkdSPvwFg7NJtiRR8KK4Lm69GZmSOXkeY0QSZcRV00TWqwq/Q48A"
        "kIvIzDomCw+oycHHDmvVY9qdD/JoGqGvJ9pxd4NXhNnZho4zhhajEFfY9l5y+rYUqx0HvM8dmcDF"
        "PewNHUys844ZkNIkqgb31bCqmkE0ffuIaA4V2U6baNlEz0a1vJW0ZeRi2mTXVkVtP+fERF3DO4kL"
        "hrYmoIBZDvedvL3jiBC9bJQhZhu95QzAuamho6/J3Abn+ij882lJp/PSxRiCDIIXFNhPmvY7Ih6k"
        "juGQvB6Kiul9UWbNxgBh+UZhbXYbu7FDaAqe+4a6qo4siAPOVo9aj8ppPo4ra/rwsrxAsy9uSYNR"
        "vSeY/2kZNysIIDePebpql9d907Xs4QpwnRvnFf5Lvg5UvTPAUENm3G1kITjZfO8HRFdChyAE/c05"
        "3pWOZUfdNw9AUa+WUm43uu4C+BRdiire7Zu53j9/9vx6I2H4tmXVFPJUpuRZ1gD0YqkN4iC1nJJ2"
        "zFQKzSM3F6mkXjJu1sq63z2jl7GdobbhEAJsybCLMY2SqsdDX5xeuyAx56Per8vipctLKWkM9FJH"
        "6nWLPQM7lEY1A4NfYN0VwR4rVQ08LA5GqjhnsEIUW29oWmNoWTVtP+4PLLb3Hn5QsXy4DT50lAmB"
        "I+9UlYURNptO9E8vqU30dqykcMH7Sj4L2ERRX7UIJsExrg8mglL2QChdy1DhvjRjb+FjVhnrTR0z"
        "Lsusy6IfpJwrSFqqsA6xEFOO3OADdzEUUsWUmsTclbZaOeeruq4opjqJP2MnAY6Zscpd2jiH3m1K"
        "AmKapE3qca/MZiJMPXaJvFqEk5TaDwPrlirWqVrngeDPPjAK8HRjoVY0ew/niEVi0whnJVWFdfPa"
        "LyTY+p/2fVtqriAwsQYj5lyIhbDc7ZR8P/2q5e/JWavygg6i6jwa78Wwa4NJoRh1/yGyXlsY87g/"
        "Sv2W/0uRvNYvuDd+OBookTI/wDSrhkQj9z6R/FCFDB4Adp41lKAZUGLsS2FF5u5wPqJ+PaBMnAjj"
        "g0F4xA1rTDRf4ki2MM0obE1J5nTtJcpuJT35eG3CBGTb2myL38m3xbvXvSgY2lxJ6nZK8Aiw0F+K"
        "dYHnuA2xvGMDY9JfTTJGy/2Gl2EX5lQCz0dkXs48LXWF210VKxelBwP1lmm6MCJuayuJpfNwT92d"
        "QzD7g/1dAi8mAHSquCnGFOmGdmZla4fnYSIkUe17k2TfnDx5CQS/gbSjfQeueZprq/NHDBlHiXgb"
        "RAYzOTOjnAN5rtfAooLq3bqfet+tjJdLeS5Cf1Cq+PyjykQ84qG/ms6NFAJJ48Zd0+g9tZ7wvAx4"
        "gFlRhMbLbQ3tx6c9BP8iyRnuXUshdl3wU9nercOEGrA9Owl2PFAEhLlDJSTdMhTc+02GQAGe7tyi"
        "NDVY8c0wI4fncerHnA8ARy770/W14FpIwZLNV0OhLQZvKwBQ9g68cS0r8+dykdsAAF+dh9cAAHz3"
        "zKLTH/9/4ifdB0YGAwAACPgVsj7STgBlOHagk+3dyBfLG6ABnryVJ7Q+6ec71qA88zzG+HR/h9Zh"
        "yd2FknjsXpj15NPcZctvqP30FV2BQdNLBRU3NX+gluN8+XBfY260QDuU0UgFCkeSUB0J3Qm8vf1P"
        "hdvSbPevOrScxKKLP0aOi0s56Qv3Mm7WEyTcHH3yyFhehM89xv+EFP41J7Nv+dA/S+4+eG7SE19F"
        "UL0l+SG8OfeyBV/uO3ETxE4MSl7M1URKyg3MnuUYbtueIPvDvJDHE1GWOfvowwBxOUsUDSxt4ITD"
        "ciC/MpwinYOfiRRdkuzP+xplVY1MIha/KPAdV2+nu8CybxL7Mo+sqbyQz0T6PI9zmDsx6VyQkWXh"
        "yGvqcoowpqxh0k9JOEWAbGTbpTMhBgcnZVAQx3ny9T+5zYRxKCkJeV5JSSgHWILiZAwnY4GcXhfo"
        "z1wt5MwEdd+X30dGE8tqy4Q06vxEmSHS9FBlcUoGxGUNWRa0Z6GS92HeTC4pQiUvM2Tl66deUUkg"
        "OhwhBy31vs7kqfZWroEAcNFdrBmpCxcSxQxZNE1R4SnXixVi9JQVhnnfigj62orKjtFKIk63lSw9"
        "k3swJeeNfUAAYJmxQkBYtBfMlSEkj5usKDBWaiUBcQNWMshsizUCyLvPSgHWvmalAv4AVhpIHfze"
        "9PxWDNBGvpUBmKMMMQ8Y0lYWYI/+8bNRxgSHHr3G9GvXqs0gJTMjk6SGFE2gGTOq+3XdVdfrJhJU"
        "3pOOkNRIQZuhp9QWJwOyUK9V+2l4SIOEhOgeXQwc6k+3UU/ar4pbj5yjWZUhy6qjMxOP4I7UlUaa"
        "JhUB9UGfQSGzhq0bJUpgLCWcIV/BlbiaLkynUjMQH1sdKytPa0s0F4xZvZTK4qUGdzMN6jUgnYGh"
        "lqQ5uawFqJuBPTJwlxLEA61KxSPUHaU91tORG87TrAlkKBRbkQ6JHU9IeAm6iF3IrGBsRTtN7nAS"
        "J8EuhdpD5BZq1moIp3Qoq1MlnocwAjz573paO5g5AAA=",
}


@functools.lru_cache(maxsize=None)
def _font_files():
    """((filename, bytes), ...) for the two embedded woff2 fonts.

    Cached: css_text()/css_href() run per page, and decoding the
    base64 fonts (plus hashing them) each time was pure repeat work.
    """
    out = []
    for name, b64 in _FONT_B64.items():
        raw = base64.b64decode(b64)
        digest = hashlib.sha256(raw).hexdigest()[:10]
        out.append((f"font-{name}-{digest}.woff2", raw))
    return tuple(out)


@functools.lru_cache(maxsize=None)
def _asset_root():
    return "" if urlparse(BASE).path in ("", "/") else BASE


@functools.lru_cache(maxsize=None)
def css_text():
    text = re.sub(r"/\*.*?\*/", "", CSS, flags=re.S)
    for filename, _raw in _font_files():
        token = "__OSWALD__" if "oswald" in filename else "__CORMORANT__"
        text = text.replace(token, f"{_asset_root()}/assets/{filename}")
    return text + lane_css()


@functools.lru_cache(maxsize=None)
def lane_css():
    return "".join(f".lane-{k}{{--accent:{d}}}"
                   for k, (_, _, _c, d) in LANES.items())


@functools.lru_cache(maxsize=None)
def css_href():
    digest = hashlib.sha256(css_text().encode()).hexdigest()[:10]
    return f"{_asset_root()}/assets/site-{digest}.css", digest


# C seal logo (pass 5): ink-red rounded square, cream inner hairline,
# enso arc, mountain-peak stroke, ground slash, dot. One mark used in
# the masthead, footer, favicon, og.png, favicon.ico and (as the lane
# letter seal) on covers -- keep the geometry in sync across those.
_SEAL_PATHS = (
    '<rect x="2" y="2" width="60" height="60" rx="9" fill="#9E2A1B"/>'
    '<rect x="6.5" y="6.5" width="51" height="51" rx="6" fill="none" '
    'stroke="#F3E7CE" stroke-opacity=".45" stroke-width="1.4"/>'
    '<path d="M46 14.5 A18.5 18.5 0 1 0 50.5 40 L46.4 38.2 '
    'A14.6 14.6 0 1 1 43 18.8 Z" fill="#F3E7CE"/>'
    '<path d="M18 45 C24 36 28.5 28.5 32.5 21.5 C33.4 20 34.8 20 '
    '35.6 21.6 C39 28.6 43 36.4 47.5 43.6 C48.4 45.2 46.8 46.4 '
    '45.2 45.2 C41.4 42.2 37.6 37.4 34.2 31.4 C31 37.6 26.8 42.6 '
    '21.4 46.4 C19.6 47.6 17.2 46.6 18 45 Z" fill="#F3E7CE"/>'
    '<path d="M19 50.6 C28 48.9 38 48.7 46.5 49.8 C47.2 51.8 46 '
    '52.9 43.6 53 C34.5 53.2 26.5 53.1 20.4 53.4 C18.9 52.7 18.7 '
    '51.4 19 50.6 Z" fill="#F3E7CE"/>'
    '<circle cx="51" cy="13.5" r="2.1" fill="#F3E7CE" opacity=".85"/>')


def logo_svg(size=44):
    return (f'<svg class="emblem" width="{size}" height="{size}" '
            f'viewBox="0 0 64 64" aria-hidden="true" focusable="false">'
            f'{_SEAL_PATHS}</svg>')


FAVICON = ('<link rel="icon" type="image/svg+xml" href="data:image/svg+xml,'
           + html.escape(
               '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
               + _SEAL_PATHS + '</svg>', quote=True)
           .replace(" ", "%20").replace("#", "%23") + '">')


def brush():
    """A3 sparing brush rule: one per section head / article h2."""
    return ('<svg class="brush" viewBox="0 0 600 12" '
            'preserveAspectRatio="none" aria-hidden="true" focusable="false">'
            '<path d="M2 7 C150 2 420 2 598 6 C420 10 150 11 2 7Z" '
            'fill="currentColor"/>'
            '<path d="M60 10 C220 7 400 7 540 10 C400 11.5 220 11.5 '
            '60 10Z" fill="#9E2A1B" opacity=".8"/></svg>')


def sec_head(title, meta="", seal=""):
    seal_html = (f'<span class="seal" aria-hidden="true">{seal}</span>'
                 if seal else "")
    meta_html = f"<p>{meta}</p>" if meta else ""
    return (f'<div class="sec-head">{seal_html}<h2>{title}</h2>'
            f'{brush()}{meta_html}</div>')


APP_JS = r"""(function(){
"use strict";
/* reveal (gated by .js on <html>; no-JS keeps everything visible) */
var rvs=document.querySelectorAll(".rv");
if("IntersectionObserver" in window){
  var io=new IntersectionObserver(function(es){
    es.forEach(function(e){if(e.isIntersecting){e.target.classList.add("in");io.unobserve(e.target)}});
  },{threshold:0,rootMargin:"0px 0px -6% 0px"});
  rvs.forEach(function(el){io.observe(el)});
}else{rvs.forEach(function(el){el.classList.add("in")})}
setTimeout(function(){rvs.forEach(function(el){el.classList.add("in")})},3000);
document.querySelectorAll(".toc details").forEach(function(d){d.open=true});
/* loop4: fit filtered grids so the last row is not stranded */
function fitGrid(box,shown,total){
  if(!box||!shown)return;
  var w=window.innerWidth,base;
  if(box.classList.contains("shelf-grid"))base=w>1180?3:2;
  else if(box.classList.contains("wall"))base=w>1180?4:(w>760?3:2);
  else base=w>1180?4:(w>760?3:2);
  if(box.classList.contains("wall")&&shown===total){
    box.classList.remove("is-filtered");box.style.gridTemplateColumns="";return}
  if(box.classList.contains("wall"))box.classList.add("is-filtered");
  var cols=Math.min(base,shown);
  box.style.gridTemplateColumns=shown<base?
    "repeat("+cols+",minmax(0,340px))":"repeat("+base+",1fr)";
  box.style.justifyContent=shown<base?"start":"";
}
var refitters=[];
/* A2 filter/search bars (button variant: wall + lane shelf) */
document.querySelectorAll("[data-filterbar]").forEach(function(bar){
  var items=[].slice.call(document.querySelectorAll(bar.dataset.filterbar));
  var empty=bar.parentElement.querySelector("[data-fbar-empty]");
  var count=bar.querySelector("[data-fbar-count]");
  var cur="all",query="";
  function apply(){
    var shown=0;
    items.forEach(function(it){
      var ok=(cur==="all"||it.dataset.lane===cur||
        (it.dataset.v||"").split(" ").indexOf(cur)>-1)&&
        (!query||(it.dataset.t||"").toLowerCase().indexOf(query)>-1);
      it.hidden=!ok; if(ok){shown++;it.classList.add("in")}
    });
    if(empty)empty.hidden=shown>0;
    if(count)count.textContent=shown+" of "+items.length+" "+(count.dataset.fbarUnit||"briefs");
    if(items.length)fitGrid(items[0].parentElement,shown,items.length);
  }
  refitters.push(apply);
  bar.querySelectorAll("button[data-f]").forEach(function(btn){
    btn.addEventListener("click",function(){
      bar.querySelectorAll("button[data-f]").forEach(function(x){
        x.setAttribute("aria-pressed","false")});
      btn.setAttribute("aria-pressed","true");cur=btn.dataset.f;apply();
    });
  });
  var inp=bar.querySelector("input[data-q]");
  if(inp){
    inp.addEventListener("input",function(){
      query=inp.value.trim().toLowerCase();apply()});
    inp.addEventListener("keydown",function(e){
      if(e.key==="Escape"){inp.value="";query="";apply()}});
  }
  apply();
});
/* select filter bars (archive / topics / digests / tries) */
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
      card.hidden=!ok; if(ok){shown++;card.classList.add("in")}
    });
    root.querySelectorAll("section.day").forEach(function(sec){
      var any=false;
      sec.querySelectorAll("[data-card]").forEach(function(c){
        if(!c.hidden)any=true});
      sec.hidden=!any;
    });
    if(count)count.textContent=shown+" of "+cards.length+" "+
      (count.dataset.unit||"briefs");
    if(empty)empty.hidden=shown>0;
    var box=root.querySelector(".grid.flat,.shelf-grid");
    if(box)fitGrid(box,shown,cards.length);
  }
  refitters.push(run);
  selects.forEach(function(sel){sel.addEventListener("change",run)});
  var params=new URLSearchParams(location.search);
  selects.forEach(function(sel){
    var v=params.get(sel.dataset.filter);
    if(v)sel.value=v;
  });
  run();
}
document.querySelectorAll("[data-filter-root]").forEach(applyFilters);
/* custom dropdowns: button+listbox driving the hidden native
   select (filter state + change events unchanged) */
document.querySelectorAll("[data-dd]").forEach(function(dd){
  var btn=dd.querySelector(".dd-btn"),menu=dd.querySelector(".dd-menu"),
      sel=dd.querySelector("select"),val=dd.querySelector(".dd-value"),
      items=Array.prototype.slice.call(menu.querySelectorAll("li"));
  function sync(){
    items.forEach(function(li){
      var on=li.dataset.value===sel.value;
      li.setAttribute("aria-selected",on?"true":"false");
      if(on)val.textContent=li.textContent;
    });
  }
  function close(){dd.classList.remove("open");menu.hidden=true;
    btn.setAttribute("aria-expanded","false");}
  function open(){
    document.querySelectorAll("[data-dd].open").forEach(function(o){
      if(o!==dd){o.classList.remove("open");
        o.querySelector(".dd-menu").hidden=true;
        o.querySelector(".dd-btn").setAttribute("aria-expanded","false");}});
    dd.classList.add("open");menu.hidden=false;
    btn.setAttribute("aria-expanded","true");
    var cur=items.filter(function(li){
      return li.dataset.value===sel.value})[0]||items[0];
    setActive(cur);
  }
  function setActive(li){
    items.forEach(function(x){x.classList.toggle("active",x===li)});
    menu.setAttribute("aria-activedescendant",li.id);
  }
  function choose(li){
    sel.value=li.dataset.value;sync();close();btn.focus();
    sel.dispatchEvent(new Event("change",{bubbles:true}));
  }
  btn.addEventListener("click",function(){
    dd.classList.contains("open")?close():open();});
  items.forEach(function(li){
    li.addEventListener("click",function(){choose(li)});
    li.addEventListener("mousemove",function(){setActive(li)});
  });
  btn.addEventListener("keydown",function(e){
    var idx=items.findIndex(function(li){
      return li.classList.contains("active")});
    if(e.key==="ArrowDown"||e.key==="ArrowUp"){
      e.preventDefault();
      if(!dd.classList.contains("open")){open();return}
      var n=e.key==="ArrowDown"?Math.min(items.length-1,idx+1)
                               :Math.max(0,idx-1);
      setActive(items[n]);
    }else if(e.key==="Home"&&dd.classList.contains("open")){
      e.preventDefault();setActive(items[0]);
    }else if(e.key==="End"&&dd.classList.contains("open")){
      e.preventDefault();setActive(items[items.length-1]);
    }else if((e.key==="Enter"||e.key===" ")&&
             dd.classList.contains("open")){
      e.preventDefault();if(items[idx])choose(items[idx]);
    }else if(e.key==="Escape"&&dd.classList.contains("open")){
      e.preventDefault();close();
    }else if(e.key==="Tab"){close();}
  });
  document.addEventListener("click",function(e){
    if(!dd.contains(e.target))close();});
  sel.addEventListener("change",sync);
  sync();
});
document.querySelectorAll(".tag-list").forEach(function(box){
  function fitTags(){
    var n=box.children.length,w=box.clientWidth;
    var base=Math.max(2,Math.floor((w+12)/182));
    if(window.innerWidth<=640)base=2;
    var cols=Math.min(base,n),best=1e9;
    for(var c=base;c>=2;c--){
      if(n<=c)continue;
      var rem=n%c,score=(rem===0?0:c-rem)+(base-c)*0.5;
      if(score<best){best=score;cols=c}
    }
    box.style.gridTemplateColumns="repeat("+Math.max(2,cols)+",1fr)";
  }
  fitTags();refitters.push(fitTags);
});
var rzT;window.addEventListener("resize",function(){
  clearTimeout(rzT);rzT=setTimeout(function(){
    refitters.forEach(function(f){f()})},150)});
/* search: page form + Ctrl-K overlay share the index */
function esc(s){return String(s).replace(/[&<>\"']/g,function(c){
  return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]})}
function loadIndex(url){
  return fetch(url).then(function(r){return r.json()});
}
function hitsFor(index,q){
  var terms=q.trim().toLowerCase().split(/\s+/).filter(Boolean);
  if(!terms.length)return [];
  return index.filter(function(a){
    var hay=(a.title+" "+a.dek+" "+a.lane+" "+a.tags.join(" ")+" "+
      a.headings.join(" ")).toLowerCase();
    return terms.every(function(t){return hay.indexOf(t)>-1});
  });
}
var form=document.querySelector("[data-search-form]");
if(form){
  var input=form.querySelector("input[type=search]");
  var results=document.querySelector("[data-search-results]");
  var status=document.querySelector("[data-search-status]");
  var index=null;
  function pill(k,n){return '<span class="vpill '+k+'"><i></i>'+n+" "+k+"</span>"}
  function render(q){
    if(!index)return;
    q=q.trim();
    if(!q){results.innerHTML="";status.textContent=
      index.length+" briefs indexed. Type to search titles, topics and picks.";
      return}
    var hits=hitsFor(index,q);
    status.textContent=hits.length+" result"+(hits.length===1?"":"s")+
      " for \u201c"+q+"\u201d";
    if(!hits.length){results.innerHTML='<p class="empty">'
      +'No briefs match \u201c'+esc(q)+'\u201d. '
      +'<a href="search">Clear the search</a> or try a lane, '
      +'a tool name, or \u201ccache\u201d.</p>';return}
    results.innerHTML=hits.map(function(a){
      var art=a.cover||"";
      return '<article class="card lane-'+a.laneKey+'">'+
      (art?'<a class="artbox" href="'+a.url+'" aria-label="'+esc(a.title)+
        '"><img class="cover-art" src="'+art+
        '" alt="" loading="lazy" width="600" height="800"></a>':"")+
      '<div class="card-meta"><span class="lane-name">'+esc(a.lane)+
      '</span><time datetime="'+a.date+'">'+esc(a.dateLabel)+"</time>"+
      (a.cadence!=="Daily"?'<span class="cadence">'+esc(a.cadence)+
        "</span>":"")+"</div>"+
      '<h3 class="sr-only"><a href="'+a.url+'">'+esc(a.title)+"</a></h3>"+
      '<p class="dek">'+esc(a.dek)+"</p>"+
      '<div class="foot-chips">'+pill("try",a.try)+pill("watch",a.watch)+
      pill("skip",a.skip)+"</div></article>";
    }).join("");
  }
  loadIndex(form.dataset.index).then(function(data){index=data;
      var q=new URLSearchParams(location.search).get("q")||"";
      input.value=q;render(q);})
    .catch(function(){status.textContent=
      "Search index failed to load. The archive lists every brief."});
  input.addEventListener("input",function(){render(input.value)});
  form.addEventListener("submit",function(e){e.preventDefault();
    render(input.value)});
}
document.querySelectorAll(".search-btn kbd").forEach(function(k){
  if(/Mac|iPhone|iPad/.test(navigator.platform||""))k.textContent="\u2318 K";});
var overlay=document.querySelector("[data-search-overlay]");
if(overlay){
  var oInput=overlay.querySelector("input[type=search]");
  var oList=overlay.querySelector("[data-overlay-results]");
  var oHint=overlay.querySelector("[data-overlay-hint]");
  var oIndex=null,lastFocus=null;
  function oRender(q){
    if(!oIndex)return;
    var hits=hitsFor(oIndex,q).slice(0,12);
    if(!q.trim()){oHint.textContent=
      oIndex.length+" briefs. Latest volumes:";
      oList.innerHTML=oIndex.slice(0,5).map(function(a){
        return '<li><a href="'+a.url+'">'+esc(a.title)+
          "<span>"+esc(a.lane)+" · "+esc(a.dateLabel)+"</span></a></li>";
      }).join("");return}
    oHint.textContent=hits.length?hits.length+" match"+
      (hits.length===1?"":"es"):
      "No briefs match. Try a lane, a tool name, or \u201ccache\u201d.";
    oList.innerHTML=hits.map(function(a){
      return '<li><a href="'+a.url+'">'+esc(a.title)+
        "<span>"+esc(a.lane)+" · "+esc(a.dateLabel)+"</span></a></li>";
    }).join("");
  }
  function openOverlay(){
    lastFocus=document.activeElement;
    overlay.classList.add("open");
    overlay.setAttribute("aria-hidden","false");
    document.querySelectorAll("[data-search-open]").forEach(function(b){
      b.setAttribute("aria-expanded","true")});
    oInput.focus();
    if(!oIndex)loadIndex(overlay.dataset.index).then(function(d){
      oIndex=d;oRender(oInput.value)}).catch(function(){
      oHint.textContent="Search index failed to load."});
  }
  function closeOverlay(){
    overlay.classList.remove("open");
    overlay.setAttribute("aria-hidden","true");
    document.querySelectorAll("[data-search-open]").forEach(function(b){
      b.setAttribute("aria-expanded","false")});
    if(lastFocus)lastFocus.focus();
  }
  document.querySelectorAll("[data-search-open]").forEach(function(b){
    b.addEventListener("click",openOverlay)});
  overlay.addEventListener("click",function(e){
    if(e.target===overlay)closeOverlay()});
  oInput.addEventListener("input",function(){oRender(oInput.value)});
  document.addEventListener("keydown",function(e){
    if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==="k"){
      e.preventDefault();
      overlay.classList.contains("open")?closeOverlay():openOverlay();
    }else if(e.key==="Escape"&&overlay.classList.contains("open")){
      closeOverlay();
    }
  });
}
})();"""


@functools.lru_cache(maxsize=None)
def app_js_href():
    digest = hashlib.sha256(APP_JS.encode()).hexdigest()[:10]
    return f"{_asset_root()}/assets/app-{digest}.js", digest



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


_SITE_STATS = {"briefs": 0, "latest": ""}


def page(title, body, accent="#CE7A52", feed="rss.xml", canonical=None,
         description="", og_type="website", author="", published="",
         site_h1=False, extra_meta="", accent_dark="#CE7A52", current="",
         current_exact=True, modified="", section="", tags=(), app_js=True):
    def cur(key, exact=True):
        if current != key:
            return ""
        return ' aria-current="page"' if exact else ' aria-current="true"'
    nav = (f'<a href="{BASE}/"{cur("latest")}>Latest</a>'
           f'<a href="{BASE}/tries"{cur("tries")}>Tries</a>'
           f'<a href="{BASE}/topics"{cur("topics")}>Topics</a>'
           f'<a href="{BASE}/digests"{cur("digests")}>Digests</a>'
           f'<a href="{BASE}/archive"{cur("archive")}>Archive</a>'
           f'<a href="{BASE}/{feed}">RSS</a>')
    if canonical is None:
        canonical = f"{BASE}/"
    desc = description or TAGLINE
    meta = [
        f'<meta name="description" content="{html.escape(desc, quote=True)}">',
    ]
    if canonical:
        meta.append(f'<link rel="canonical" '
                    f'href="{html.escape(canonical, quote=True)}">')
    meta += [
        f'<meta property="og:title" content="{html.escape(title + " · " + SITE, quote=True)}">',
        f'<meta property="og:description" content="{html.escape(desc, quote=True)}">',
        f'<meta property="og:type" content="{og_type}">',
        f'<meta property="og:locale" content="{OG_LOCALE}">',
    ]
    if canonical:
        meta.append(f'<meta property="og:url" '
                    f'content="{html.escape(canonical, quote=True)}">')
        meta += [
            f'<meta property="og:image" content="{BASE}/og.png">',
            f'<meta property="og:image:width" content="{OG_WIDTH}">',
            f'<meta property="og:image:height" content="{OG_HEIGHT}">',
            '<meta property="og:image:type" content="image/png">',
            f'<meta property="og:image:alt" content="{SITE}">',
            f'<meta name="twitter:image" content="{BASE}/og.png">',
            f'<meta name="twitter:image:alt" content="{SITE}">',
        ]
    meta += [
        f'<meta property="og:site_name" content="{SITE}">',
        '<meta name="twitter:card" content="'
        + ("summary_large_image" if canonical else "summary") + '">',
        f'<meta name="twitter:title" '
        f'content="{html.escape(title + " · " + SITE, quote=True)}">',
        f'<meta name="twitter:description" '
        f'content="{html.escape(desc, quote=True)}">',
    ]
    # No author byline/meta anywhere on the site (2026-12-24); the
    # visible byline chip reads "Alden AI" (the briefs' byline).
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
    base_css = BASE.replace("\\", "\\\\").replace('"', '\\"')
    print_internal = (f'@media print{{main article.prose '
                      f'a[href^="{base_css}/"]::after{{content:none}}}}')
    lane_links = "".join(
        f'<a href="{BASE}/lanes/{k}">{LANE_SHORT[k]}</a>' for k in LANES)
    foot_right = ""
    if _SITE_STATS["briefs"]:
        foot_right = (f'{_SITE_STATS["briefs"]} briefs · updated '
                      f'{_SITE_STATS["latest"]} · Dark by design')
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#0A0908">
<script>document.documentElement.classList.add('js')</script>
<title>{html.escape(title)} · {SITE}</title>
{chr(10).join(meta)}
{FAVICON}
<link rel="apple-touch-icon" href="{BASE}/apple-touch-icon.png">
<link rel="manifest" href="{BASE}/manifest.webmanifest">
{_feed_links(feed)}
<link rel="stylesheet" href="{css_href()[0]}">
<style>:root{{--accent:{accent_dark}}}{print_internal}</style>
<script type="speculationrules">{{"prerender":[{{"where":{{"href_matches":"/articles/*"}},"eagerness":"moderate"}}]}}</script>
</head><body>
<a class="skip-link" href="#main">Skip to content</a>
<header class="nav">
<a class="brand" href="{BASE}/" aria-label="Alden AI Briefs — home">{logo_svg(44)}<span><b>ALDEN</b><small>AI BRIEFS</small></span></a>
<nav aria-label="Site">{nav}</nav>
<button type="button" class="search-btn" data-search-open aria-expanded="false" aria-haspopup="dialog">Search <kbd>Ctrl K</kbd></button>
</header>
<main id="main" tabindex="-1">{body}</main>
<footer><div class="wrap"><div class="foot">
<div>{logo_svg(58)}<p class="big">Try. <span class="w-watch">Watch.</span><br><span>Skip.</span></p>
<p class="blurb">Four briefs a day on coding agents — tested in a sandbox, watched with a recheck date, or passed on in the open. Never on a README alone.</p></div>
<nav aria-label="Lanes"><h2 class="foot-h">Lanes</h2>{lane_links}</nav>
<nav aria-label="Site"><h2 class="foot-h">Site</h2>
<a href="{BASE}/tries">Tries</a><a href="{BASE}/topics">Topics</a>
<a href="{BASE}/digests">Digests</a><a href="{BASE}/archive">Archive</a>
<a href="{BASE}/search">Search</a><a href="{BASE}/rss.xml">RSS</a></nav>
</div><div class="foot-base"><span>Alden AI Briefs</span>
<span>{foot_right}</span></div></div></footer>
<div class="overlay" data-search-overlay data-index="{_asset_root()}/search-index.json" role="dialog" aria-modal="true" aria-label="Search briefs" aria-hidden="true">
<div class="sheet"><label for="overlay-q">Search briefs</label>
<input id="overlay-q" type="search" autocomplete="off" placeholder="Search titles, topics and picks">
<p class="hint" data-overlay-hint>Type to search titles, topics and picks.</p>
<ul data-overlay-results></ul></div></div>
{('<script src="' + app_js_href()[0] + '" defer></script>') if app_js else ''}
</body></html>"""


def vpills(a):
    """One verdict statement per surface (A2 pill, A1 colours)."""
    return "".join(
        f'<span class="vpill {k}"><i></i>{verdict_count(a, k)} {k}</span>'
        for k in ("try", "watch", "skip"))


def chips(a):
    return vpills(a)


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


_TAG_WORDS = {"mcp": "MCP", "ui": "UI", "ai": "AI", "api": "API",
              "llm": "LLM", "css": "CSS", "rss": "RSS",
              "shadcn": "shadcn", "codex": "Codex", "evals": "Evals"}


def tag_label(tag):
    """Display casing for a topic slug (agent-skills -> Agent Skills,
    mcp-tools -> MCP Tools, ui-craft -> UI Craft). URLs keep slugs."""
    return " ".join(_TAG_WORDS.get(w, w.capitalize())
                    for w in tag_slug(tag).split("-") if w)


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


# ---- Cover wall (pass 5): seeded 600x800 volume covers, A1 engine ----
# Lane palettes: sky-top, sky-bottom, accent, bright, silhouette.
_COVER_PAL = {
    "claude-code-agents": ("#160B0C", "#2E0E0D", "#8E1B22", "#D45F4B", "#0A0606"),
    "skills-plugins-mcp": ("#120808", "#26100E", "#7E3524", "#C97A5E", "#0A0505"),
    "design-ui-agents": ("#150E09", "#2E1A0D", "#8F3418", "#C96A3E", "#0B0705"),
    "workflow-optimization": ("#120C08", "#2B1A0E", "#9C5A28", "#CE8A4E", "#0A0805"),
}
_BONE, _ASH = "#EDE6DA", "#C9BFAE"
COMPS = ["moon", "wave", "slash", "enso", "gate", "rain", "cliff", "stairs"]
# Editorial motif pins (A3, mapped onto A1 compositions: torii->gate).
# Pins accumulate; never delete one or an archive cover changes motif.
PINNED_MOTIFS = {
    "checker-caught-gradient-missed-text": "enso",
    "discount-dies-on-lost-cache-reads": "wave",
    "quiet-day-two-harnesses-to-watch": "gate",
}
_VOL = {}           # slug -> volume number, set by build_into
_MOTIFS = {}        # slug -> composition, adjacency-coloured (loop4)
_UID = [0]          # per-instance SVG id counter (no duplicate ids)


def _seed(slug):
    return int(hashlib.md5(slug.encode()).hexdigest()[:8], 16)


def _comp_for(a, comp=None):
    return (comp or _MOTIFS.get(a["slug"])
            or PINNED_MOTIFS.get(a["slug"])
            or COMPS[_seed(a["slug"]) % len(COMPS)])


def assign_motifs(articles, today_display):
    """Loop4: no same motif within +-4 in any static grid.

    Graph-colour the 8 compositions over every rendered sequence
    (archive order, today row, lane shelves, topic pages, digests,
    wall, ledger, related/same-day rails): an edge joins articles
    within 4 places in any sequence. DSATUR backtracking with
    seeded preference order and editorial pins pre-coloured; a
    visit budget falls back to greedy min-conflict so a future
    denser corpus can never hang or fail the build. Tries-page
    thumbs re-pick per row with the same +-4 rule (see
    _try_row_comps); only those cover variants are emitted."""
    seqs = [articles, today_display,
            [a for a in articles if cadence(a) != "Daily"],
            [a for a in articles if cadence(a) == "Daily"][:12]]
    for lane in LANES:
        seqs.append([a for a in articles if a["lane"] == lane])
    tags = {}
    for a in articles:
        for t in _tags(a):
            tags.setdefault(tag_slug(t), []).append(a)
    seqs += list(tags.values())
    for a in articles:  # related rail + same-day minis sequences
        tagset = {tag_slug(t) for t in _tags(a)}
        related = [x for x in articles if x is not a and
                   tagset & {tag_slug(t) for t in _tags(x)}]
        related.sort(key=lambda x: -len(
            tagset & {tag_slug(t) for t in _tags(x)}))
        seqs.append((related + [x for x in articles
                                if x["lane"] == a["lane"] and x is not a
                                and x not in related])[:4])
        seqs.append([x for x in articles
                     if str(x["date"]) == str(a["date"])
                     and x is not a][:3])
    adj = {a["slug"]: set() for a in articles}
    for seq in seqs:
        for i, a in enumerate(seq):
            for j in range(max(0, i - 4), min(len(seq), i + 5)):
                if i != j:
                    adj[a["slug"]].add(seq[j]["slug"])
    pref = {}
    for a in articles:
        start = _seed(a["slug"]) % len(COMPS)
        pref[a["slug"]] = [COMPS[(start + k) % len(COMPS)]
                           for k in range(len(COMPS))]
    color = {k: v for k, v in PINNED_MOTIFS.items() if k in adj}
    budget = [30000]
    slugs = [a["slug"] for a in articles]

    def solve():
        if len(color) == len(slugs):
            return True
        if budget[0] <= 0:
            return False
        budget[0] -= 1
        cand = max((n for n in slugs if n not in color),
                   key=lambda n: (len({color[m] for m in adj[n]
                                       if m in color}), len(adj[n])))
        used = {color[m] for m in adj[cand] if m in color}
        for c in pref[cand]:
            if c in used:
                continue
            color[cand] = c
            if solve():
                return True
            del color[cand]
        return False

    if not solve():  # greedy min-conflict fallback, never fail
        color = {k: v for k, v in PINNED_MOTIFS.items() if k in adj}
        for n in slugs:
            if n in color:
                continue
            color[n] = min(pref[n], key=lambda c: sum(
                1 for m in adj[n] if color.get(m) == c))
    return color


def _ridge(rng, y, amp, w=600, h=800):
    pts, x = [], -20
    while x < w + 20:
        pts.append(f"{x},{y + rng.uniform(-amp, amp):.0f}")
        x += rng.uniform(45, 110)
    return f"M-20,{h} L" + " L".join(pts) + f" L{w+20},{h} Z"


def _pine(x, y, s, fill):
    return (f'<g fill="{fill}"><rect x="{x-3*s}" y="{y-46*s}" width="{6*s}" height="{52*s}"/>'
            f'<path d="M{x-44*s},{y-38*s} Q{x},{y-58*s} {x+44*s},{y-38*s} Q{x+18*s},{y-30*s} {x},{y-36*s} Q{x-18*s},{y-30*s} {x-44*s},{y-38*s}Z"/>'
            f'<path d="M{x-34*s},{y-62*s} Q{x},{y-84*s} {x+34*s},{y-62*s} Q{x+14*s},{y-54*s} {x},{y-60*s} Q{x-14*s},{y-54*s} {x-34*s},{y-62*s}Z"/>'
            f'<path d="M{x-22*s},{y-86*s} Q{x},{y-106*s} {x+22*s},{y-86*s} Q{x},{y-78*s} {x-22*s},{y-86*s}Z"/></g>')


# Bird safe zones (A1 defect fix): lane seal + vertical masthead.
_BIRD_EXCLUDE = ((480, 42, 564, 126), (548, 170, 586, 430))


def _birds(rng, fill, hero=False, zone=None):
    out = []
    if hero:
        # Inside/near the motif, clear of ghost numeral, nav and
        # seal; thinner stroke so slice-scaling stays fine.
        spots = zone or ((300, 205, 6), (338, 238, 5), (272, 248, 4))
        for x, y, s in spots:
            x += rng.uniform(-8, 8)
            y += rng.uniform(-6, 6)
            out.append(f'<path d="M{x-s},{y} Q{x-s/2},{y-s*.7} {x},{y} '
                       f'Q{x+s/2},{y-s*.7} {x+s},{y}" fill="none" '
                       f'stroke="{fill}" stroke-width="1.3" '
                       f'stroke-linecap="round"/>')
        return "".join(out)
    for _ in range(rng.choice([3, 4, 4, 5])):
        for _try in range(8):
            x, y, s = (rng.uniform(60, 520), rng.uniform(90, 300),
                       rng.uniform(5, 10))
            if not any(x - s < x1 and x + s > x0 and y - s < y1 and y + s > y0
                       for x0, y0, x1, y1 in _BIRD_EXCLUDE):
                break
        else:
            continue  # no safe spot in 8 draws: drop the bird
        out.append(f'<path d="M{x-s},{y} Q{x-s/2},{y-s*.7} {x},{y} '
                   f'Q{x+s/2},{y-s*.7} {x+s},{y}" fill="none" '
                   f'stroke="{fill}" stroke-width="2.2" '
                   f'stroke-linecap="round"/>')
    return "".join(out)


def _cover_art(a, comp, uid, hero=False):
    seed = _seed(a["slug"]) ^ _seed(comp)
    rng = random.Random(seed)
    top, bot, acc, bri, sil = _COVER_PAL[a["lane"]]
    g = f"g{uid}"
    s = [f'<defs><linearGradient id="{g}" x1="0" y1="0" x2="0" y2="1">'
         f'<stop offset="0" stop-color="{top}"/><stop offset="1" stop-color="{bot}"/></linearGradient>'
         f'<radialGradient id="{g}v" cx=".5" cy=".42" r=".85">'
         f'<stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".55"/></radialGradient>'
         f'<filter id="{g}n"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" stitchTiles="stitch"/>'
         f'<feColorMatrix type="saturate" values="0"/></filter></defs>'
         f'<rect width="600" height="800" fill="url(#{g})"/>']
    if comp == "moon":
        if hero:
            # Poster: sun right-of-centre over the standfirst
            # column, headline lower-left; ring + raised ridges
            # fill the void (100svh kept). No hero birds: they
            # collided with the ghost numeral/nav.
            mx, my, mr = 392, 302, 146
            s.append('<g class="moon-drift">'
                     f'<circle cx="{mx}" cy="{my}" r="{mr+52}" fill="none" stroke="{bri}" stroke-width="2" opacity=".4"/>'
                     f'<circle cx="{mx}" cy="{my}" r="{mr+34}" fill="{acc}" opacity=".24"/>'
                     f'<circle cx="{mx}" cy="{my}" r="{mr}" fill="{acc}"/>'
                     f'<circle cx="{mx-mr*.22}" cy="{my-mr*.28}" r="{mr*.82}" fill="{bri}" opacity=".9"/>'
                     f'<circle cx="{mx-mr*.35}" cy="{my-mr*.2}" r="{mr*.13}" fill="{acc}" opacity=".3"/>'
                     f'<circle cx="{mx+mr*.3}" cy="{my+mr*.35}" r="{mr*.08}" fill="{acc}" opacity=".26"/></g>')
        else:
            mx, my, mr = rng.choice([(300, 270, 185), (410, 220, 140),
                                     (190, 240, 150), (350, 300, 160),
                                     (240, 210, 128)])
            mx += rng.uniform(-18, 18); my += rng.uniform(-16, 16)
            mr += rng.uniform(-14, 14)
            s.append(f'<circle cx="{mx}" cy="{my}" r="{mr+34}" fill="{acc}" opacity=".22"/>'
                     f'<circle cx="{mx}" cy="{my}" r="{mr}" fill="{acc}"/>'
                     f'<circle cx="{mx-mr*.22}" cy="{my-mr*.28}" r="{mr*.82}" fill="{bri}" opacity=".88"/>'
                     f'<circle cx="{mx-mr*.35}" cy="{my-mr*.2}" r="{mr*.13}" fill="{acc}" opacity=".28"/>'
                     f'<circle cx="{mx+mr*.3}" cy="{my+mr*.35}" r="{mr*.08}" fill="{acc}" opacity=".24"/>')
        if not hero:
            s.append(_birds(rng, sil))
        s.append("".join(f'<circle cx="{rng.uniform(10,590):.0f}" cy="{rng.uniform(30,430):.0f}" r="{rng.uniform(.8,1.7):.1f}" fill="{_BONE}" opacity="{rng.uniform(.2,.5):.2f}"/>' for _ in range(34 if hero else 26)))
        ridges = ([(438, 46, acc, .52), (502, 54, sil, .86),
                   (566, 58, sil, 1)] if hero else
                  [(470, 55, acc, .38), (560, 65, sil, .72),
                   (660, 70, sil, 1)])
        for y, amp, fill, op in ridges:
            s.append(f'<path d="{_ridge(rng, y, amp)}" fill="{fill}" opacity="{op}"/>')
        py = 574 if hero else 668
        s.append(_pine(rng.uniform(90, 160), py, 1.15, sil)
                 + _pine(rng.uniform(440, 520), py + 26, .85, sil))
    elif comp == "wave":
        wx, wy, wr = (rng.uniform(400, 485), rng.uniform(140, 205),
                      rng.uniform(70, 98))
        s.append(f'<circle cx="{wx:.0f}" cy="{wy:.0f}" r="{wr+26:.0f}" fill="{acc}" opacity=".25"/><circle cx="{wx:.0f}" cy="{wy:.0f}" r="{wr:.0f}" fill="{bri}"/>')
        s.append(_birds(rng, _BONE, hero=hero))
        y0 = rng.uniform(352, 402)
        for i in range(7):
            y = y0 + i * 62
            r = 120 - i * 8
            s.append("".join(
                f'<path d="M{x},{y} a{r},{r} 0 0 1 {2*r},0" fill="none" '
                f'stroke="{bri if i % 2 else acc}" stroke-width="{13-i}" '
                f'opacity="{.95-i*.1}"/>'
                for x in range(-140, 640, 2 * r - 18)))
        s.append("".join(f'<circle cx="{rng.uniform(20,580):.0f}" cy="{rng.uniform(330,760):.0f}" r="{rng.uniform(2,5):.0f}" fill="{_BONE}" opacity=".35"/>' for _ in range(26)))
        s.append(f'<path d="{_ridge(rng, 742, 26)}" fill="{sil}"/>')
    elif comp == "slash":
        sx, sy, sr, srot = (rng.uniform(262, 338), rng.uniform(292, 362),
                            rng.uniform(178, 228), rng.uniform(-58, -18))
        s.append(f'<circle cx="{sx:.0f}" cy="{sy:.0f}" r="{sr:.0f}" fill="none" stroke="{acc}" stroke-width="26" stroke-dasharray="1180 180" stroke-linecap="round" opacity=".8" transform="rotate({srot:.0f} {sx:.0f} {sy:.0f})"/>')
        s.append(f'<path d="M-40,620 L640,120 L640,205 L-40,730 Z" fill="{_BONE}"/>'
                 f'<path d="M-40,730 L640,205 L640,238 L-40,772 Z" fill="{acc}"/>')
        for _ in range(14):
            x, y = rng.uniform(40, 560), rng.uniform(120, 680)
            ln = rng.uniform(24, 90)
            s.append(f'<path d="M{x:.0f},{y:.0f} l{ln:.0f},{-ln*.62:.0f} l{-ln*.25:.0f},{ln*.18:.0f} Z" fill="{bri}" opacity="{rng.uniform(.4,.95):.2f}"/>')
        s.append(f'<path d="{_ridge(rng, 716, 34)}" fill="{sil}"/>')
    elif comp == "enso":
        if hero:  # shrunk, right-of-title; seal sits inside (cover_svg)
            ex, ey, er, erot, esw = 376, 268, 106, 118, 22
        else:
            ex, ey = rng.uniform(268, 332), rng.uniform(292, 344)
            er, erot, esw = rng.uniform(178, 222), rng.uniform(86, 150), 34
        dash = er * 6.283
        s.append(f'<circle cx="{ex:.0f}" cy="{ey:.0f}" r="{er:.0f}" fill="none" stroke="{bri}" stroke-width="{esw}" stroke-dasharray="{dash*.82:.0f} {dash*.18:.0f}" stroke-linecap="round" transform="rotate({erot:.0f} {ex:.0f} {ey:.0f})"/>'
                 f'<circle cx="{ex:.0f}" cy="{ey:.0f}" r="{er:.0f}" fill="none" stroke="{acc}" stroke-width="{esw}" stroke-dasharray="{dash*.22:.0f} {dash*.78:.0f}" stroke-linecap="round" transform="rotate({erot:.0f} {ex:.0f} {ey:.0f})" opacity=".85"/>')
        mx0 = ex - er * .86
        s.append(f'<path d="M{mx0:.0f},{ey+er*1.16:.0f} L{ex-er*.18:.0f},{ey+er*.36:.0f} L{ex+er*.18:.0f},{ey+er*.76:.0f} L{ex+er*.52:.0f},{ey+er*.4:.0f} L{ex+er*.9:.0f},{ey+er*1.16:.0f} Z" fill="{sil}"/>'
                 f'<path d="M{ex-er*.18:.0f},{ey+er*.36:.0f} L{ex:.0f},{ey+er*.58:.0f} L{ex+er*.18:.0f},{ey+er*.76:.0f} L{ex+er*.03:.0f},{ey+er*.64:.0f} L{ex-er*.09:.0f},{ey+er*.72:.0f} Z" fill="{_BONE}" opacity=".9"/>')
        zone = ((ex - 52, ey - 88, 6), (ex - 14, ey - 62, 5),
                (ex - 78, ey - 48, 4)) if hero else None
        s.append(_birds(rng, _BONE, hero=hero, zone=zone))
        s.append(f'<path d="{_ridge(rng, 640, 40)}" fill="{sil}"/>')
    elif comp == "gate":
        gx, gy, gr = (rng.uniform(262, 338), rng.uniform(298, 356),
                      rng.uniform(128, 164))
        s.append(f'<circle cx="{gx:.0f}" cy="{gy:.0f}" r="{gr+32:.0f}" fill="{acc}" opacity=".25"/><circle cx="{gx:.0f}" cy="{gy:.0f}" r="{gr:.0f}" fill="{bri}"/>')
        s.append(f'<g fill="{sil}"><rect x="92" y="196" width="416" height="34" rx="6"/><rect x="128" y="268" width="344" height="24"/>'
                 f'<rect x="158" y="196" width="40" height="430"/><rect x="402" y="196" width="40" height="430"/>'
                 f'<rect x="282" y="230" width="36" height="62"/></g>')
        for i in range(4):
            w = 300 + i * 74
            s.append(f'<rect x="{300-w/2}" y="{626+i*38}" width="{w}" height="26" fill="{sil}" opacity="{1-i*.14}"/>')
        s.append(_pine(84, 660, 1.0, sil) + _pine(522, 680, .8, sil))
    elif comp == "rain":
        rx, ry, rr = (rng.uniform(420, 500), rng.uniform(138, 208),
                      rng.uniform(46, 68))
        s.append(f'<circle cx="{rx:.0f}" cy="{ry:.0f}" r="{rr+38:.0f}" fill="{acc}" opacity=".3"/><circle cx="{rx:.0f}" cy="{ry:.0f}" r="{rr:.0f}" fill="{bri}"/>')
        for _ in range(60):
            x, y, ln = rng.uniform(-40, 620), rng.uniform(0, 700), rng.uniform(34, 86)
            s.append(f'<line x1="{x:.0f}" y1="{y:.0f}" x2="{x-ln*.28:.0f}" y2="{y+ln:.0f}" stroke="{bri}" stroke-width="2.4" opacity="{rng.uniform(.25,.7):.2f}"/>')
        s.append(f'<path d="M40,560 L300,448 L560,560 L516,560 L300,478 L84,560 Z" fill="{sil}"/>'
                 f'<rect x="150" y="560" width="300" height="240" fill="{sil}"/>'
                 f'<rect x="262" y="612" width="76" height="104" fill="{bri}"/>'
                 f'<path d="M262,612 h76 M300,612 v104 M262,664 h76" stroke="{sil}" stroke-width="6"/>')
        s.append("".join(f'<ellipse cx="{rng.uniform(30,570):.0f}" cy="{rng.uniform(742,788):.0f}" rx="{rng.uniform(16,44):.0f}" ry="5" fill="none" stroke="{bri}" stroke-width="2" opacity=".55"/>' for _ in range(9)))
    elif comp == "cliff":
        for i in range(6):
            x = 60 + i * 46
            s.append(f'<path d="M{x},800 L{x+120},800 L{x+70},{150+i*46} L{x-30},{230+i*40} Z" fill="{sil}" opacity="{.45+i*.11}"/>')
        cx2, cy2, cr = (rng.uniform(408, 492), rng.uniform(162, 232),
                        rng.uniform(84, 118))
        s.append(f'<circle cx="{cx2:.0f}" cy="{cy2:.0f}" r="{cr:.0f}" fill="{bri}"/>')
        for i, y in enumerate([330, 440, 552]):
            s.append(f'<rect x="-20" y="{y}" width="640" height="{34+i*10}" fill="{_BONE}" opacity="{.13-i*.03}"/>')
        s.append(_pine(rng.uniform(352, 432), rng.uniform(398, 448),
                       rng.uniform(1.05, 1.45), sil))
        s.append(_birds(rng, sil, hero=hero))
    else:  # stairs / eclipse
        tx, ty, tr = (rng.uniform(264, 336), rng.uniform(222, 286),
                      rng.uniform(132, 172))
        s.append(f'<circle cx="{tx:.0f}" cy="{ty:.0f}" r="{tr:.0f}" fill="none" stroke="{bri}" stroke-width="30"/>'
                 f'<circle cx="{tx:.0f}" cy="{ty:.0f}" r="{tr-30:.0f}" fill="{sil}"/>'
                 f'<circle cx="{tx:.0f}" cy="{ty:.0f}" r="{tr+38:.0f}" fill="none" stroke="{acc}" stroke-width="3" stroke-dasharray="4 14"/>')
        for i in range(8):
            s.append(f'<rect x="{86+i*54}" y="{700-i*52}" width="{514-i*54}" height="52" fill="{sil}" opacity="{.55+i*.06}"/>')
        s.append(f'<circle cx="472" cy="322" r="11" fill="{_BONE}"/><path d="M472,334 L446,428 L498,428 Z" fill="{_BONE}" opacity=".92"/><path d="M472,334 L446,428 L472,428 Z" fill="{acc}" opacity=".8"/><path d="M446,428 L420,398" stroke="{_BONE}" stroke-width="5" stroke-linecap="round"/>')
    s.append(f'<rect width="600" height="800" fill="url(#{g}v)"/>'
             f'<rect width="600" height="800" filter="url(#{g}n)" '
             f'opacity="{".13" if hero else ".08"}"/>')
    return "".join(s)


# Cover geometry is seeded floats; repr() shipped ~14 decimal places
# per coordinate (900 of them on the index alone). Round attribute
# numbers to 2dp at generation -- sub-pixel at any render size, and
# the single biggest page-weight cut available without externalising
# the inline covers. Tag-scoped so cover lettering (title text nodes)
# is never rewritten; trailing zeros trim (300.00 -> 300).
_SVG_TAG_RE = re.compile(r"<[^>]+>")
_SVG_NUM_RE = re.compile(r"-?(?:\d+\.\d{3,}|\.\d{3,})")


def _round_cover_numbers(svg):
    def num(m):
        v = f"{float(m.group(0)):.2f}"
        return v.rstrip("0").rstrip(".")
    return _SVG_TAG_RE.sub(
        lambda m: _SVG_NUM_RE.sub(num, m.group(0)), svg)


def cover_svg(a, art_only=False, comp=None, vb="0 0 600 800",
              cls="cover-art", hero=False, standalone=False,
              seal_units=34):
    """Inline volume cover. Lettering carries lane/date/title/volume;
    verdict counts live once, as pills beside the cover (A1 defect
    fix: no triple statement). Decorative inside links: aria-hidden."""
    _UID[0] += 1
    comp = _comp_for(a, comp)
    inner = _cover_art(a, comp, _UID[0], hero=hero)
    extra = ""
    if not art_only:
        bri = _COVER_PAL[a["lane"]][3]
        title = str(a["title"]).strip().strip('"').upper()
        lines = textwrap.wrap(title, width=17) or [title]
        if len(lines) > 3:
            lines = textwrap.wrap(title, width=21)
            fs = 40
        else:
            fs = 54 if max(len(x) for x in lines) <= 15 else 46
        while len(lines) > 4 and fs > 30:  # shrink, never truncate
            fs -= 4
            lines = textwrap.wrap(title, width=max(17, int(900 / fs)))
        while fs > 30 and max(len(x) for x in lines) * 0.42 * fs > 500:
            fs -= 2
        ty = 800 - 118 - (len(lines) - 1) * (fs + 6)
        tspans = "".join(
            f'<tspan x="44" dy="{0 if i == 0 else fs + 6}">'
            f'{html.escape(x)}</tspan>' for i, x in enumerate(lines))
        d = datetime.date.fromisoformat(str(a["date"]))
        lane_date = (f'{LANE_SHORT[a["lane"]].upper()} — '
                     f'{d.day} {d.strftime("%b %Y").upper()}')
        vol = _VOL.get(a["slug"], 1)
        extra = (
            f'<rect x="0" y="{ty-64}" width="600" height="{800-ty+64}" fill="#060504" opacity=".72"/>'
            f'<rect x="44" y="{ty-64}" width="64" height="7" fill="{bri}"/>'
            f'<text x="44" y="{ty-26}" font-family="Oswald,\'Arial Narrow\',sans-serif" font-size="21" letter-spacing="4" fill="{bri}">{html.escape(lane_date)}</text>'
            f'<text x="44" y="{ty+fs-8}" font-family="Oswald,\'Arial Narrow\',sans-serif" font-weight="600" font-size="{fs}" letter-spacing=".5" fill="{_BONE}">{tspans}</text>'
            f'<rect x="44" y="736" width="512" height="1.5" fill="{_ASH}" opacity=".4"/>'
            f'<text x="44" y="766" font-family="Oswald,\'Arial Narrow\',sans-serif" font-size="19" letter-spacing="3" fill="{_ASH}">ALDEN AI BRIEFS</text>'
            f'<text x="556" y="766" text-anchor="end" font-family="Oswald,\'Arial Narrow\',sans-serif" font-size="20" letter-spacing="2" fill="{_ASH}">№ {vol:02d}</text>'
            f'<g transform="rotate(6 522 84)"><rect x="492" y="54" width="60" height="60" rx="7" fill="#9E2A1B"/>'
            f'<rect x="497" y="59" width="50" height="50" rx="5" fill="none" stroke="#F3E7CE" stroke-opacity=".45" stroke-width="1.4"/>'
            f'<text x="522" y="98" text-anchor="middle" font-family="Oswald,\'Arial Narrow\',sans-serif" font-weight="700" font-size="34" fill="{_BONE}">{LANE_LETTER[a["lane"]]}</text></g>'
            f'<text transform="rotate(90 566 300)" x="566" y="300" text-anchor="middle" font-family="Oswald,\'Arial Narrow\',sans-serif" font-size="17" letter-spacing="7" fill="{_BONE}" opacity=".75">ALDEN AI BRIEFS</text>')
    if hero and comp != "moon":
        vol = _VOL.get(a["slug"], 1)
        if comp == "enso":
            hx, hy = 376, 268
        else:
            hx, hy = 486, 196
        u = seal_units
        extra += (
            f'<g transform="rotate(6 {hx} {hy-u//2})">'
            f'<rect x="{hx-u/2:.0f}" y="{hy-u:.0f}" width="{u}" height="{u}" rx="5" fill="#9E2A1B"/>'
            f'<rect x="{hx-u/2+3:.0f}" y="{hy-u+3:.0f}" width="{u-6}" height="{u-6}" rx="4" fill="none" stroke="#F3E7CE" stroke-opacity=".45" stroke-width="1.2"/>'
            f'<text x="{hx}" y="{hy-u/2+u*.22:.0f}" text-anchor="middle" '
            f'font-family="Oswald,\'Arial Narrow\',sans-serif" '
            f'font-weight="700" font-size="{u*.56:.0f}" fill="{_BONE}">'
            f'{LANE_LETTER[a["lane"]]}</text></g>'
            f'<text x="{hx}" y="{hy+u*.62:.0f}" text-anchor="middle" '
            f'font-family="Oswald,\'Arial Narrow\',sans-serif" '
            f'font-size="{max(12, u*.42):.0f}" letter-spacing="2" '
            f'fill="{_ASH}">№ {vol:02d}</text>')
    xmlns = ' xmlns="http://www.w3.org/2000/svg"' if standalone else ""
    return _round_cover_numbers(
        f'<svg class="{cls}"{xmlns} viewBox="{vb}" '
        f'preserveAspectRatio="xMidYMid slice" aria-hidden="true" '
        f'focusable="false">{inner}{extra}</svg>')


def cover_url(a, art=False, comp=None):
    if comp:
        return f"{_asset_root()}/covers/{a['slug']}-{comp}-art.svg"
    return (f"{_asset_root()}/covers/{a['slug']}"
            f"{'-art' if art else ''}.svg")


def _data_attrs(a):
    cad = cadence(a)
    verdicts = " ".join(k for k in ("try", "watch")
                        if verdict_count(a, k)) or "skip"
    return (f'data-card data-lane="{a["lane"]}" '
            f'data-cadence="{cad.split()[0].lower()}" '
            f'data-verdict="{"try" if verdict_count(a, "try") else "watch"}" '
            f'data-v="{verdicts}" '
            f'data-tags="{" ".join(tag_slug(t) for t in _tags(a))}" '
            f'data-t="{html.escape(str(a["title"]) + " " + LANE_SHORT[a["lane"]], quote=True)}"')


def card(a, heading=3, lead=False):
    dek = _scalar(a.get("dek") or "")
    dek_html = f'<p class="dek">{html.escape(dek)}</p>' if dek else ""
    cad = cadence(a)
    cad_note = (f'<p class="card-cad"><span class="cadence">{cad}</span>'
                f'<time datetime="{a["date"]}">{_fmt_date(a["date"])}</time></p>'
                if cad != "Daily" else
                f'<time class="sr-only" datetime="{a["date"]}">'
                f'{_fmt_date(a["date"])}</time>')
    return f"""<article class="card rv lane-{a['lane']}" {_data_attrs(a)}>
<div class="artbox">{cover_svg(a)}</div>
<h{heading} class="sr-only"><a href="{article_url(a)}">{html.escape(str(a['title']))}</a></h{heading}>
{cad_note}{dek_html}<div class="foot-chips">{vpills(a)}</div></article>"""


def tile(a, span):
    """Wall tile: s6 feature (art + overlay) or s3 portrait volume."""
    if span == "s6":
        dek = _scalar(a.get("dek") or "")
        d = datetime.date.fromisoformat(str(a["date"]))
        meta = (f'{LANE_SHORT[a["lane"]]} · {d.day} {d.strftime("%b %Y")} '
                f'· № {_VOL.get(a["slug"], 1):02d}')
        return (f'<a class="tile s6 rv" href="{article_url(a)}" '
                f'{_data_attrs(a)}>{cover_svg(a, art_only=True, vb="0 150 600 420")}'
                f'<span class="chrome-seal" aria-hidden="true">'
                f'{LANE_LETTER[a["lane"]]}</span>'
                f'<span class="chrome-vert" aria-hidden="true">'
                f'Alden AI Briefs</span>'
                f'<span class="ovl"><span class="meta">{meta}</span>'
                f'<h3>{html.escape(str(a["title"]))}</h3>'
                + (f'<p>{html.escape(dek)}</p>' if dek else "")
                + '</span></a>')
    return (f'<a class="tile s3 rv" href="{article_url(a)}" '
            f'aria-label="{html.escape(str(a["title"]), quote=True)}" '
            f'{_data_attrs(a)}>{cover_svg(a)}</a>')


def ledger(arts, lane_label=True):
    rows = []
    for a in arts:
        d = datetime.date.fromisoformat(str(a["date"]))
        label = LANE_SHORT[a["lane"]]
        if cadence(a) != "Daily":
            label += " " + cadence(a).split()[0].lower()
        rows.append(
            f'<a href="{article_url(a)}">'
            f'<span class="lmeta"><span class="ld">{d.day} '
            f'{d.strftime("%b")}</span>'
            f'<span class="ll">{label if lane_label else ""}</span></span>'
            f'<span class="lt">{html.escape(str(a["title"]))}</span>'
            f'<span class="lc">{vpills(a)}</span></a>')
    return f'<div class="ledger glass rv">{"".join(rows)}</div>'


def fbar(target, buttons, search=True, count_total=None,
         count_unit="briefs"):
    """A2 filter/search bar. buttons: [(value, label)]."""
    btns = "".join(
        f'<button type="button" data-f="{v}" '
        f'aria-pressed="{"true" if i == 0 else "false"}">{label}</button>'
        for i, (v, label) in enumerate(buttons))
    search_html = ('<input type="search" data-q placeholder="Search titles" '
                   'aria-label="Search titles">' if search else "")
    count_html = (f'<span class="filter-count" data-fbar-count '
                  f'data-fbar-unit="{count_unit}">'
                  f'{count_total} of {count_total} {count_unit}</span>'
                  if count_total is not None else "")
    return (f'<div class="fbar glass" data-filterbar="{target}" '
            f'role="group" aria-label="Filter briefs">{btns}'
            f'{search_html}{count_html}</div>'
            '<p class="empty" data-fbar-empty hidden>'
            'No briefs match. Clear the search or pick another filter.</p>')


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


def logo_png(size=144):
    """Square seal logo PNG for the RSS channel <image> (spec max
    144x400; og.png is 1200x630, too wide for strict readers).
    Same C-seal mark as masthead/favicon/og, rasterised."""
    red, cream = (158, 42, 27), (243, 231, 206)
    px = bytearray(bytes(red) * size * size)

    def rect(x0, y0, x1, y1, rgb):
        x0, x1 = max(0, x0), min(size, x1)
        row = bytes(rgb) * (x1 - x0)
        for y in range(max(0, y0), min(size, y1)):
            start = (y * size + x0) * 3
            px[start:start + len(row)] = row

    m = size // 12
    rect(m, m, size - m, m + 3, cream)
    rect(m, size - m - 3, size - m, size - m, cream)
    rect(m, m, m + 3, size - m, cream)
    rect(size - m - 3, m, size - m, size - m, cream)
    c, r_out, r_in = size // 2, size * 34 // 100, size * 27 // 100
    for y in range(size):
        for x in range(size):
            d2 = (x - c) ** 2 + (y - c) ** 2
            if r_in ** 2 < d2 < r_out ** 2 and not (x > c + r_in // 2
                                                    and y < c - r_in // 2):
                start = (y * size + x) * 3
                px[start:start + 3] = bytes(cream)
    top, base = size * 30 // 100, size * 68 // 100
    for y in range(top, base):
        half = int((y - top) * 0.62)
        rect(c - half, y, c + half, y + 1, cream)
    rect(size * 28 // 100, size * 74 // 100, size * 72 // 100,
         size * 74 // 100 + 4, cream)
    raw = b"".join(b"\x00" + bytes(px[y * size * 3:(y + 1) * size * 3])
                   for y in range(size))

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", binascii.crc32(kind + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def rss_xsl():
    """XSLT 1.0 stylesheet so /rss.xml + lane feeds render in a
    browser as a designed A1 page (black/rust/ink-red, seal, TRY/
    WATCH/SKIP masthead, cover chapter rows). Feed readers ignore
    the xml-stylesheet PI; GUIDs/content are untouched. Same-origin
    fonts only, no external requests, no JS."""
    fonts = {name: f"{_asset_root()}/assets/{fn}"
             for name, fn in
             ((n, f) for (f, _r), n in zip(_font_files(),
                                           _FONT_B64))}
    xsl = """<?xml version="1.0" encoding="UTF-8"?>
<xsl:stylesheet version="1.0"
  xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
  xmlns:atom="http://www.w3.org/2005/Atom"
  xmlns:media="http://search.yahoo.com/mrss/"
  exclude-result-prefixes="atom media">
<xsl:output method="html" encoding="UTF-8" indent="yes"/>
<xsl:template match="/rss/channel">
<xsl:text disable-output-escaping="yes">&lt;!DOCTYPE html&gt;&#10;</xsl:text>
<html lang="en"><head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<meta name="color-scheme" content="dark"/>
<title><xsl:value-of select="title"/> — RSS</title>
<link rel="icon" href="__BASE__/favicon.ico"/>
<style>
@font-face{font-family:Oswald;font-style:normal;font-weight:500 700;font-display:swap;src:url(__OSWALD__) format('woff2')}
@font-face{font-family:'Cormorant Garamond';font-style:italic;font-weight:500 600;font-display:swap;src:url(__CORMORANT__) format('woff2')}
:root{color-scheme:dark;--void:#0A0908;--ink:#14110E;--panel:#1B1712;--bone:#EDE6DA;--ash:#D6CBB8;--dim:#BCAE99;--rust:#B23E1E;--rust-tx:#DE9168;--red:#9E2A1B;--cream:#F3E7CE;--frost:#D8C3B2;--line:rgba(237,230,218,.14);--glass:rgba(24,20,16,.58);--glass-brd:rgba(237,230,218,.18);--disp:Oswald,'Arial Narrow',sans-serif;--serif:'Cormorant Garamond',Georgia,serif;--ui:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;--mono:ui-monospace,Menlo,Consolas,monospace}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--void);color:var(--bone);font:400 16px/1.6 var(--ui);overflow-x:clip;-webkit-font-smoothing:antialiased}
::selection{background:var(--red);color:var(--bone)}
a{color:inherit;text-decoration:none}
:focus-visible{outline:2px solid var(--rust-tx);outline-offset:3px;border-radius:4px}
.wrap{max-width:1100px;margin:0 auto;padding:0 clamp(16px,4vw,48px)}
.nav{position:sticky;top:14px;z-index:10;display:flex;align-items:center;gap:18px;margin:14px clamp(12px,3vw,40px) 0;padding:10px 12px 10px 16px;border-radius:999px;background:linear-gradient(180deg,rgba(237,230,218,.10),rgba(237,230,218,.03) 45%,rgba(16,12,9,.42)),var(--glass);border:1px solid rgba(237,230,218,.22);backdrop-filter:blur(24px) saturate(1.6);-webkit-backdrop-filter:blur(24px) saturate(1.6);box-shadow:0 18px 50px rgba(0,0,0,.55),inset 0 1px 0 rgba(243,231,206,.22)}
.brand{display:flex;align-items:center;gap:12px;flex:none;min-height:44px}
.brand b{font-family:var(--disp);font-size:21px;letter-spacing:.14em;font-weight:700;line-height:1;display:block}
.brand small{font-size:11px;font-weight:600;letter-spacing:.32em;color:var(--ash);display:block;margin-top:3px}
.nav nav{display:flex;gap:4px;margin-left:auto;overflow-x:auto;scrollbar-width:none}
.nav nav::-webkit-scrollbar{display:none}
.nav nav a{padding:11px 15px;border-radius:999px;font-size:14.5px;font-weight:500;color:var(--ash);min-height:44px;display:inline-flex;align-items:center;white-space:nowrap}
.nav nav a:hover,.nav nav a[aria-current]{color:var(--bone);background:rgba(237,230,218,.13)}
.hero{position:relative;overflow:hidden;padding:clamp(56px,9vw,110px) 0 clamp(40px,6vw,72px);background:radial-gradient(560px 560px at 88% -12%,rgba(178,62,30,.5),rgba(178,62,30,0) 62%),radial-gradient(900px 500px at 8% 115%,rgba(158,42,27,.28),rgba(158,42,27,0) 60%),linear-gradient(180deg,#100D0A,var(--void))}
.ghost{position:absolute;right:clamp(0px,3vw,40px);top:18px;font-family:var(--disp);font-weight:700;font-size:clamp(110px,17vw,230px);line-height:1;color:transparent;-webkit-text-stroke:2px rgba(237,230,218,.16);pointer-events:none}
.kick{font:600 13px var(--ui);letter-spacing:.3em;text-transform:uppercase;color:var(--frost)}
h1{font-family:var(--disp);text-transform:uppercase;font-size:clamp(58px,10vw,138px);line-height:.92;font-weight:700;margin:16px 0 6px}
h1 .w-watch{color:transparent;-webkit-text-stroke:2.5px var(--bone)}
h1 .w-skip{color:#C24A24}
.sub{font-family:var(--serif);font-style:italic;font-size:clamp(21px,2.6vw,30px);line-height:1.35;max-width:44ch;margin-top:14px}
.subscribe{margin-top:30px;display:flex;flex-wrap:wrap;gap:10px;align-items:center}
.chip{display:inline-flex;align-items:center;gap:8px;padding:10px 17px;border-radius:999px;font-size:14px;font-weight:500;background:var(--glass);border:1px solid var(--glass-brd);backdrop-filter:blur(16px);-webkit-backdrop-filter:blur(16px);min-height:44px}
.chip b{font-family:var(--disp);color:var(--rust-tx);letter-spacing:.06em}
.feed-url{font:500 13.5px var(--mono);color:var(--ash);word-break:break-all}
.sec-head{display:flex;align-items:flex-end;gap:20px;flex-wrap:wrap;margin:8px 0 24px}
.sec-head .seal{width:38px;height:38px;border-radius:8px;background:var(--red);color:var(--cream);font-family:var(--disp);font-weight:700;font-size:19px;transform:rotate(5deg);display:grid;place-items:center;flex:none}
.sec-head h2{font-family:var(--disp);text-transform:uppercase;font-size:clamp(32px,4.6vw,54px);line-height:1;font-weight:600}
.sec-head .brush{flex:1;height:10px;min-width:40px;margin-bottom:12px;color:var(--bone);opacity:.65}
.rows{display:grid;gap:14px;padding-bottom:clamp(48px,7vw,84px)}
.row{display:grid;grid-template-columns:118px 1fr;gap:20px;padding:16px;border-radius:16px;background:var(--ink);border:1px solid var(--line);transition:border-color .3s,transform .3s}
.row:hover{border-color:rgba(206,122,82,.55);transform:translateY(-3px)}
.row .thumb{border-radius:10px;overflow:hidden;aspect-ratio:3/4;background:var(--panel)}
.row .thumb img{width:100%;height:100%;object-fit:cover;display:block}
.row .meta{font:600 12px var(--ui);letter-spacing:.18em;text-transform:uppercase;color:var(--rust-tx)}
.row .meta time{color:var(--dim);letter-spacing:.08em}
.row h3{font-family:var(--disp);text-transform:uppercase;font-size:clamp(20px,2.6vw,27px);line-height:1.12;font-weight:600;margin:7px 0 8px}
.row h3 a:hover{color:var(--rust-tx)}
.row p{color:var(--ash);font-size:15px;line-height:1.55;max-width:72ch}
.row .foot{display:flex;flex-wrap:wrap;gap:7px;align-items:center;margin-top:13px}
.tag{padding:5px 12px;border-radius:999px;border:1px solid var(--line);color:var(--ash);font-size:12.5px;font-weight:500}
.read{margin-left:auto;font:600 13px var(--ui);letter-spacing:.14em;text-transform:uppercase;color:var(--rust-tx);padding:10px 4px;min-height:44px;display:inline-flex;align-items:center}
footer{border-top:1px solid var(--line);padding:44px 0 54px;background:#080706}
footer .big{font-family:var(--disp);text-transform:uppercase;font-size:clamp(30px,4vw,46px);font-weight:700;line-height:1.05;margin:16px 0 10px}
footer .big span{color:#C24A24}
footer p{color:var(--ash);max-width:56ch}
footer nav{display:flex;flex-wrap:wrap;gap:8px;margin-top:22px}
footer nav a{padding:10px 16px;border-radius:999px;border:1px solid var(--line);color:var(--ash);font-size:14px;font-weight:500;min-height:44px;display:inline-flex;align-items:center}
footer nav a:hover{color:var(--bone);border-color:rgba(206,122,82,.6)}
@media (max-width:640px){.row{grid-template-columns:82px 1fr;gap:14px;padding:12px}.brand small{display:none}.ghost{top:44px}.read{margin-left:0}}
@media (prefers-reduced-motion:reduce){.row{transition:none}.row:hover{transform:none}}
</style></head><body>
<header class="nav">
<a class="brand" href="__BASE__/" aria-label="Alden AI Briefs — home">__SEAL__<span><b>ALDEN</b><small>AI BRIEFS</small></span></a>
<nav aria-label="Site">
<a href="__BASE__/">Latest</a><a href="__BASE__/tries">Tries</a><a href="__BASE__/topics">Topics</a><a href="__BASE__/digests">Digests</a><a href="__BASE__/archive">Archive</a><a href="__BASE__/search">Search</a><a href="__BASE__/rss.xml" aria-current="page">RSS</a>
</nav></header>
<section class="hero"><div class="wrap">
<div class="ghost" aria-hidden="true">RSS</div>
<p class="kick">RSS feed · <xsl:value-of select="title"/></p>
<h1><span>Try.</span> <span class="w-watch">Watch.</span><br/><span class="w-skip">Skip.</span></h1>
<p class="sub"><xsl:value-of select="description"/></p>
<div class="subscribe">
<span class="chip"><b>SUBSCRIBE</b> Paste this feed URL into any RSS reader</span>
<span class="feed-url"><xsl:value-of select="atom:link[@rel='self']/@href"/></span>
</div>
</div></section>
<main class="wrap">
<div class="sec-head"><span class="seal" aria-hidden="true">章</span><h2>Latest volumes</h2>__BRUSH__</div>
<div class="rows">
<xsl:for-each select="item">
<article class="row">
<a class="thumb" href="{link}" aria-hidden="true" tabindex="-1"><img src="{media:thumbnail/@url}" alt="" loading="lazy"/></a>
<div>
<p class="meta"><xsl:value-of select="category[not(@domain)][1]"/> · <time><xsl:value-of select="substring(pubDate,1,16)"/></time></p>
<h3><a href="{link}"><xsl:value-of select="title"/></a></h3>
<p><xsl:value-of select="description"/></p>
<div class="foot">
<xsl:for-each select="category[not(@domain)][position() &gt; 1 and position() &lt;= 5]"><span class="tag"><xsl:value-of select="."/></span></xsl:for-each>
<a class="read" href="{link}">Read brief →</a>
</div></div></article>
</xsl:for-each>
</div></main>
<footer><div class="wrap">
__SEAL58__
<p class="big">Try. Watch.<br/><span>Skip.</span></p>
<p>Daily curated briefs on Claude Code, skills and MCP, design for agents, and workflow optimization. Verdicts first, evidence attached, nothing padded.</p>
<nav aria-label="Footer">
<a href="__BASE__/">Latest</a><a href="__BASE__/tries">Tries</a><a href="__BASE__/topics">Topics</a><a href="__BASE__/digests">Digests</a><a href="__BASE__/archive">Archive</a><a href="__BASE__/search">Search</a><a href="__BASE__/rss.xml">RSS</a>
</nav></div></footer>
</body></html>
</xsl:template>
</xsl:stylesheet>
"""
    return (xsl.replace("__BASE__", BASE)
            .replace("__OSWALD__", fonts.get("oswald", ""))
            .replace("__CORMORANT__", fonts.get("cormorant", ""))
            .replace("__SEAL58__", logo_svg(58))
            .replace("__SEAL__", logo_svg(44))
            .replace("__BRUSH__", brush()))


def rss_css():
    """CSS stylesheet for the feed XML itself: Chrome dropped XSLT,
    so rss.xsl alone renders as a raw XML tree there. With both PIs
    (xsl first, css second) Firefox applies the XSLT page and Chrome
    falls back to this designed XML rendering. Readers ignore both.
    No cover thumbs here (CSS cannot read media:thumbnail/@url);
    the XSLT view carries those."""
    fonts = {name: f"{_asset_root()}/assets/{fn}"
             for (fn, _r), name in zip(_font_files(), _FONT_B64)}
    css = """@namespace media url(http://search.yahoo.com/mrss/);
@namespace dc url(http://purl.org/dc/elements/1.1/);
@namespace content url(http://purl.org/rss/1.0/modules/content/);
@namespace atom url(http://www.w3.org/2005/Atom);
@font-face{font-family:Oswald;font-style:normal;font-weight:500 700;font-display:swap;src:url(__OSWALD__) format('woff2')}
@font-face{font-family:'Cormorant Garamond';font-style:italic;font-weight:500 600;font-display:swap;src:url(__CORMORANT__) format('woff2')}
rss{display:block;min-height:100vh;background:radial-gradient(560px 560px at 88% -6%,rgba(178,62,30,.45),rgba(178,62,30,0) 62%),radial-gradient(900px 520px at 4% 30%,rgba(158,42,27,.22),rgba(158,42,27,0) 60%),#0A0908;color:#EDE6DA;font:400 16px/1.6 system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;padding:clamp(28px,5vw,64px) clamp(16px,4vw,48px) 72px}
channel{display:block;max-width:1100px;margin:0 auto}
channel::before{content:"ALDEN · AI BRIEFS — RSS";display:flex;align-items:center;min-height:44px;padding-left:58px;background:url(/logo.png) left center/44px 44px no-repeat;font:600 13px system-ui,sans-serif;letter-spacing:.3em;color:#D8C3B2;margin-bottom:26px}
channel>title{display:block;font-family:Oswald,'Arial Narrow',sans-serif;text-transform:uppercase;font-weight:700;font-size:clamp(46px,8.5vw,104px);line-height:.95}
channel>title::after{content:"TRY. WATCH. SKIP.";display:block;color:#C24A24;font-size:.62em;margin-top:10px}
channel>description{display:block;font-family:'Cormorant Garamond',Georgia,serif;font-style:italic;font-size:clamp(21px,2.6vw,30px);line-height:1.35;max-width:44ch;margin-top:18px}
channel>description::after{content:"Subscribe: paste this feed URL into any RSS reader.";display:block;font:600 13px system-ui,sans-serif;font-style:normal;letter-spacing:.14em;text-transform:uppercase;color:#DE9168;margin-top:26px}
channel>link,channel>language,channel>generator,channel>image,channel>lastBuildDate,atom|link,atom|icon{display:none}
item{display:flex;flex-wrap:wrap;background:#14110E;border:1px solid rgba(237,230,218,.14);border-radius:16px;padding:20px 22px;margin-top:14px}
media|thumbnail{order:-2;flex-basis:100%;display:block;height:4px;border-radius:2px;background:linear-gradient(90deg,#9E2A1B,#B23E1E 55%,rgba(178,62,30,0));margin-bottom:16px}
item>pubDate{order:-1;flex-basis:100%;display:block;font:600 12px system-ui,sans-serif;letter-spacing:.18em;text-transform:uppercase;color:#DE9168}
item>title{flex-basis:100%;display:block;font-family:Oswald,'Arial Narrow',sans-serif;text-transform:uppercase;font-weight:600;font-size:clamp(21px,2.8vw,29px);line-height:1.12;margin:8px 0}
item>description{flex-basis:100%;display:block;order:3;margin-top:12px;color:#D6CBB8;font-size:15.5px;line-height:1.55;max-width:74ch}
item>category{display:inline-flex;order:2;margin-right:7px;padding:5px 12px;border:1px solid rgba(237,230,218,.18);border-radius:999px;color:#D6CBB8;font-size:12.5px;font-weight:500;margin-top:8px}
item>category[domain]{display:none}
item>link{flex-basis:100%;display:block;font:500 13.5px ui-monospace,Menlo,Consolas,monospace;color:#DE9168;word-break:break-all;margin-top:14px}
item>guid,dc|creator,content|encoded,atom|updated{display:none}
channel::after{content:"Try. Watch. Skip. — verdicts first, evidence attached, nothing padded.";display:block;font-family:Oswald,'Arial Narrow',sans-serif;text-transform:uppercase;font-weight:600;font-size:clamp(20px,3vw,30px);color:#BCAE99;margin-top:52px;padding-top:30px;border-top:1px solid rgba(237,230,218,.14)}
"""
    return (css.replace("__BASE__", BASE)
            .replace("__OSWALD__", fonts.get("oswald", ""))
            .replace("__CORMORANT__", fonts.get("cormorant", "")))


# (slug, title, lane, body) -> rendered feed body HTML. Main and lane feeds carry the
# identical item body, so without this every article rendered twice.
# The key also carries title/lane/body: a slug reused with different
# content in one process (tests build fixture articles back to back)
# must never serve the previous article's body.
_RSS_BODY_CACHE = {}


def _rss_body_html(a, url):
    key = (str(a["slug"]), str(a["title"]), a["lane"], a["body"])
    body_html = _RSS_BODY_CACHE.get(key)
    if body_html is None:
        body_html = md_to_html(
            clean_body(a["body"], str(a["title"]), a["lane"]),
            frag_base=url, id_prefix=f"{a['slug']}-")
        _RSS_BODY_CACHE[key] = body_html
    return body_html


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
        for c in [LANES[a["lane"]][1]] + [tag_label(t)
                                          for t in _tags(a)]:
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
        body_html = _rss_body_html(a, url)
        items.append(f"""<item><title>{_x(str(a['title']).strip())}</title><link>{_x(url)}</link>
<guid isPermaLink="true">{_x(url)}.html</guid><pubDate>{format_datetime(pub_datetime(a))}</pubDate>{atom_updated}
{creator}{cat_xml}
<media:thumbnail url="{_x(BASE + '/covers/' + str(a['slug']) + '.svg')}"/>
<description>{_x(item_description(a))}</description>
<content:encoded>{cdata(body_html)}</content:encoded></item>""")
    last_build = ""
    if selected:
        last_build = (f"<lastBuildDate>"
                      f"{format_datetime(pub_datetime(selected[0]))}"
                      f"</lastBuildDate>")
    # xml-stylesheet PI: browsers render rss.xsl (A1 design); feed
    # readers ignore it. Channel image is the square seal logo.png
    # (RSS spec size), not the 1200x630 og.png.
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<?xml-stylesheet type="text/xsl" href="/rss.xsl"?>
<?xml-stylesheet type="text/css" href="/rss.css"?>
<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/"
xmlns:dc="http://purl.org/dc/elements/1.1/"
xmlns:media="http://search.yahoo.com/mrss/"
xmlns:atom="http://www.w3.org/2005/Atom"><channel>
<title>{_x(title)}</title><link>{_x(channel_link)}</link><description>{_x(desc)}</description>
<language>en</language><generator>Alden AI Briefs</generator>
<image><url>{_x(BASE + '/logo.png')}</url><title>{_x(title)}</title><link>{_x(channel_link)}</link><width>144</width><height>144</height></image>
<atom:icon>{_x(BASE + '/logo.png')}</atom:icon>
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


def _day_groups(arts, heading=2):
    """Flat card grid (archive/topics/digests); "" when empty."""
    if not arts:
        return ""
    return ('<div class="grid flat">'
            + "".join(card(a, heading) for a in arts)
            + "</div>")


def _headers():
    return """\
/assets/*
  Cache-Control: public, max-age=31536000, immutable
/og.png
  Cache-Control: public, max-age=86400
/logo.png
  Cache-Control: public, max-age=86400
/apple-touch-icon.png
  Cache-Control: public, max-age=86400
/icon-512.png
  Cache-Control: public, max-age=86400
/manifest.webmanifest
  Cache-Control: public, max-age=86400
/rss.xsl
  Cache-Control: public, max-age=300, stale-while-revalidate=3600
/rss.css
  Cache-Control: public, max-age=300, stale-while-revalidate=3600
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
    """64x64 ICO wrapping the seal logo PNG, so clients that
    request /favicon.ico get the current mark, not a 404 page."""
    size, png = 64, logo_png(64)
    return (struct.pack("<HHH", 0, 1, 1)
            + struct.pack("<BBBBHHII", size, size, 0, 0, 1, 32,
                          len(png), 6 + 16) + png)

def filter_bar(articles, lane=True, cadence_f=True, verdict=True,
               unit="briefs", total=None):
    """Select-variant glass filter bar (archive/topics/digests/tries);
    query-param state (?lane=&cadence=&verdict=) is unchanged."""
    def dropdown(key, label, options):
        items = "".join(
            f'<li role="option" id="dd-{key}-{v or "all"}" '
            f'data-value="{v}" aria-selected="{"true" if not v else "false"}">'
            f'{html.escape(text)}</li>' for v, text in options)
        opts_html = "".join(
            f'<option value="{v}">{html.escape(text)}</option>'
            for v, text in options)
        return (f'<div class="dd" data-dd>'
                f'<span class="dd-label" id="dd-{key}-label">{label}</span>'
                f'<button type="button" class="dd-btn" '
                f'aria-haspopup="listbox" aria-expanded="false" '
                f'aria-labelledby="dd-{key}-label dd-{key}-value">'
                f'<span class="dd-value" id="dd-{key}-value">'
                f'{html.escape(options[0][1])}</span>'
                f'<svg class="dd-chev" width="12" height="8" '
                f'viewBox="0 0 12 8" aria-hidden="true"><path '
                f'd="M1 1l5 5 5-5" fill="none" stroke="currentColor" '
                f'stroke-width="2" stroke-linecap="round"/></svg></button>'
                f'<ul class="dd-menu" role="listbox" hidden '
                f'aria-labelledby="dd-{key}-label">{items}</ul>'
                f'<select data-filter="{key}" class="dd-native" '
                f'aria-hidden="true" tabindex="-1">{opts_html}</select>'
                f'</div>')
    opts = []
    if lane:
        opts.append(dropdown("lane", "Lane",
                             [("", "All lanes")] +
                             [(k, LANE_SHORT[k]) for k in LANES]))
    if cadence_f:
        opts.append(dropdown("cadence", "Cadence", [
            ("", "Daily + digests"), ("daily", "Daily only"),
            ("weekly", "Weekly digests"),
            ("monthly", "Monthly digests")]))
    if verdict:
        opts.append(dropdown("verdict", "Verdict", [
            ("", "Any verdict"), ("try", "Has a try"),
            ("watch", "Watch-only")]))
    n = total if total is not None else len(articles)
    return ('<div class="fbar fbar-select glass">' + "".join(opts)
            + f'<span class="filter-count" data-filter-count '
              f'data-unit="{unit}">{n} of {n} {unit}</span></div>'
            '<p class="empty" data-filter-empty hidden>'
            'No briefs match those filters.</p>')

_VERDICT_RE = re.compile(
    r"^\*\*Verdict: (try(?: first| second| third)?|watch),?\s*"
    r"(?:\d+\.\s*)?(.+?)\*\*\s*·\s*Effort:\s*(.+?)\s*·\s*"
    r"Evidence:\s*(.+)$", re.M)


# (cleaned body, kind) -> tuple of verdict items. verdict_items runs
# per article from the index, tries, search index and verify; the
# cleaned body is already memoized, so its (cached) hash is the key.
_VERDICT_CACHE = {}


def verdict_items(a, kind="try"):
    body = clean_body(a["body"], str(a["title"]), a["lane"])
    key = (body, kind)
    out = _VERDICT_CACHE.get(key)
    if out is None:
        items = []
        for verdict, name, effort, evidence in _VERDICT_RE.findall(body):
            if verdict.startswith(kind):
                clean = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", name)
                clean = re.sub(r"[*_`]", "", clean).strip()
                items.append((clean, effort.strip(), evidence.strip()))
        out = _VERDICT_CACHE[key] = tuple(items)
    return list(out)


def _try_rows(articles):
    """[(article, name, effort, evidence)] for every try verdict,
    in article order -- the tries page's rows."""
    return [(a, name, effort, evidence)
            for a in articles
            for name, effort, evidence in verdict_items(a, "try")]


def _try_row_comps(try_rows):
    """Cover composition per tries row: the article's motif, moved
    to the first composition not used by the previous 4 rows when it
    would repeat within +-4 (the assign_motifs rule, per row)."""
    comps, prev = [], []
    for a, *_ in try_rows:
        comp = _comp_for(a)
        if comp in prev[-4:]:
            comp = next(c for c in COMPS if c not in prev[-4:])
        comps.append(comp); prev.append(comp)
    return comps


def picks_all(a):
    """Ordered (kind, name, effort, evidence) try+watch picks parsed
    from verdict lines -- the article sidebar's data. Label-only
    where the body carries no outcome/trigger (never fabricated)."""
    body = clean_body(a["body"], str(a["title"]), a["lane"])
    out = []
    for verdict, name, effort, evidence in _VERDICT_RE.findall(body):
        clean = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", name)
        clean = re.sub(r"[*_`]", "", clean).strip()
        out.append(("try" if verdict.startswith("try") else "watch",
                    clean, effort.strip(), evidence.strip()))
    return out


def build_into(out, articles, source_hashes=None):
    (out / "articles").mkdir(parents=True)
    (out / "lanes").mkdir()
    (out / "feeds").mkdir()
    (out / "assets").mkdir()
    (out / "topics").mkdir()
    (out / "covers").mkdir()
    # Volume numbers: newest highest, oldest № 01 (prototype rule).
    _VOL.clear()
    _VOL.update({a["slug"]: len(articles) - i
                 for i, a in enumerate(articles)})
    latest = str(articles[0]["date"]) if articles else ""
    today_arts = [a for a in articles if str(a["date"]) == latest]
    today_display = sorted(today_arts,
                           key=lambda a: DISPLAY_ORDER.index(a["lane"]))
    _MOTIFS.clear()
    _MOTIFS.update(assign_motifs(articles, today_display))
    # Tries rows/comps are needed early: they decide which standalone
    # cover variants are referenced (and therefore emitted) below.
    try_rows = _try_rows(articles)
    row_comps = _try_row_comps(try_rows)
    _SITE_STATS.update(
        briefs=len(articles),
        latest=_fmt_date(latest) if latest else "")
    href, digest = css_href()
    (out / "assets" / f"site-{digest}.css").write_text(
        css_text(), encoding="utf-8")
    (out / "assets" / f"app-{app_js_href()[1]}.js").write_text(
        APP_JS, encoding="utf-8")
    for filename, raw in _font_files():
        (out / "assets" / filename).write_bytes(raw)
    (out / "_headers").write_text(_headers(), encoding="utf-8")
    (out / "favicon.ico").write_bytes(favicon_ico())
    # Standalone covers: only the referenced ones. The full cover is
    # the RSS thumbnail + search-index cover; art variants are the
    # tries-page thumbs (one per distinct row composition). Emitting
    # every composition for every article shipped hundreds of
    # unreferenced files that nothing linked to. Skipped slots still
    # advance _UID so inline cover ids (url(#gN)) stay stable and
    # rebuild diffs show only intended changes.
    cover_variants = {(a["slug"], comp)
                      for (a, *_), comp in zip(try_rows, row_comps)}
    for a in articles:
        (out / "covers" / f"{a['slug']}.svg").write_text(
            cover_svg(a, standalone=True), encoding="utf-8")
        _UID[0] += 1  # the unreferenced {slug}-art.svg slot
        for comp in COMPS:
            if (a["slug"], comp) in cover_variants:
                (out / "covers" / f"{a['slug']}-{comp}-art.svg").write_text(
                    cover_svg(a, art_only=True, comp=comp,
                              standalone=True),
                    encoding="utf-8")
            else:
                _UID[0] += 1

    # ---- Article pages: 88svh poster hero + prose/picks sidebar ----
    for idx, a in enumerate(articles):
        emoji, name, color, dark = LANES[a["lane"]]
        tags = _tags(a)
        tags_html = ('<p class="tags"><span class="tags-label">Topics</span>'
                     + "".join(
            f'<a class="pill" href="{BASE}/topics/{tag_slug(t)}">'
            f'{html.escape(tag_label(t))}</a>'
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
        # Sparing brush: one under each prose h2 (A3).
        body_html = re.sub(r'(<h2 id="[^"]+">.*?</h2>)',
                           lambda m: m.group(1) + brush(),
                           body_html, flags=re.S)
        links = []
        for n, label in ((articles[idx - 1], "Newer brief")
                         if idx > 0 else (None, ""),
                         (articles[idx + 1], "Older brief")
                         if idx + 1 < len(articles) else (None, "")):
            if n is None:
                continue
            ndek = _scalar(n.get("dek") or "")
            links.append(
                f'<a href="{article_url(n)}">'
                f'<span class="artbox">{cover_svg(n, art_only=True)}</span>'
                f'<span><span class="dir">{label}</span>'
                f'<span class="t">{html.escape(str(n["title"]))}</span>'
                + (f'<span class="dek">{html.escape(ndek)}</span>'
                   if ndek else "")
                + f'<span class="meta">{LANE_SHORT[n["lane"]]} · '
                  f'{_fmt_date(n["date"])}</span>'
                  f'<span class="foot-chips">{vpills(n)}</span>'
                  f'</span></a>')
        pager = (f'<nav class="pager" aria-label="More briefs">'
                 f'{"".join(links)}</nav>' if links else "")
        tagset = {tag_slug(t) for t in tags}
        related = [x for x in articles if x is not a and
                   tagset & {tag_slug(t) for t in _tags(x)}]
        related.sort(key=lambda x: (
            -len(tagset & {tag_slug(t) for t in _tags(x)}),))
        more_arts = (related + [x for x in articles
                                if x["lane"] == a["lane"]
                                and x is not a and x not in related])[:4]
        more = ""
        if more_arts:
            more = (f'<section class="blk">'
                    + sec_head(f"More {LANE_SHORT[a['lane']]}",
                               "Related volumes, newest first.", "壁")
                    + '<div class="grid">'
                    + "".join(card(x, 3) for x in more_arts)
                    + "</div></section>")
        # Sidebar: verdict dashboard (the one aggregate statement),
        # the picks, same-day minis, contents.
        counts = {k: verdict_count(a, k) for k in ("try", "watch", "skip")}
        total = max(1, sum(counts.values()))
        dash = (
            '<div class="panel glass dash"><h2>Verdict dashboard</h2>'
            '<div class="nums">'
            + "".join(f'<div class="num {k}"><b>{counts[k]}</b>'
                      f'<span>{k}</span></div>'
                      for k in ("try", "watch", "skip"))
            + '</div><div class="vbar" aria-hidden="true">'
            + "".join(f'<i class="{k[0]}" '
                      f'style="width:{counts[k] * 100 / total:.1f}%"></i>'
                      for k in ("try", "watch", "skip"))
            + "</div></div>")
        picks = picks_all(a)
        picks_html = ""
        if picks:
            rows = "".join(
                f'<div class="pick-row"><span class="n">{i}</span>'
                f'<span><b>{html.escape(pname)}</b>'
                f'<small>Effort: {html.escape(effort)} · '
                f'Evidence: {html.escape(evidence)}</small></span>'
                f'<span class="vpill {kind}"><i></i>{kind}</span></div>'
                for i, (kind, pname, effort, evidence)
                in enumerate(picks, 1))
            picks_html = (f'<div class="panel glass"><h2>The picks</h2>'
                          f'{rows}</div>')
        same_day = [x for x in articles
                    if str(x["date"]) == str(a["date"]) and x is not a]
        same_html = ""
        if same_day:
            minis = "".join(
                f'<a class="mini" href="{article_url(x)}">'
                f'<span class="artbox">{cover_svg(x, art_only=True)}</span>'
                f'<span><b>{html.escape(str(x["title"]))}</b>'
                f'<span>{LANE_SHORT[x["lane"]]} · '
                f'{verdict_count(x, "try")} try · '
                f'{verdict_count(x, "watch")} watch</span></span></a>'
                for x in same_day[:3])
            same_html = (f'<div class="panel glass">'
                         f'<h2>Same day, other lanes</h2>{minis}</div>')
        toc = _toc(body_html)
        toc_html = (f'<div class="panel glass toc-panel">{toc}</div>' if toc else "")
        keep_html = ""
        if more_arts:
            kminis = "".join(
                f'<a class="mini" href="{article_url(x)}">'
                f'<span class="artbox">{cover_svg(x, art_only=True)}</span>'
                f'<span><b>{html.escape(str(x["title"]))}</b>'
                f'<span>{LANE_SHORT[x["lane"]]} · '
                f'{verdict_count(x, "try")} try · '
                f'{verdict_count(x, "watch")} watch · '
                f'{verdict_count(x, "skip")} skip</span></span></a>'
                for x in more_arts[:3])
            keep_html = (f'<div class="panel glass keep">'
                         f'<h2>Keep reading</h2>{kminis}</div>')
        tag_chips = "".join(
            f'<a class="chip" href="{BASE}/topics/{tag_slug(t)}">'
            f'{html.escape(t)}</a>' for t in tags[:3])
        body = f"""<div class="art-hero">{cover_svg(a, art_only=True, vb="0 40 600 520", hero=True, cls="cover-art hero-d")}{cover_svg(a, art_only=True, vb="85 40 380 520", hero=True, cls="cover-art hero-m", seal_units=26)}
<div class="wrap in">
<nav class="crumbs" aria-label="Breadcrumb"><a href="{BASE}/">Latest</a><span aria-hidden="true">·</span><a href="{BASE}/lanes/{a['lane']}">{LANE_SHORT[a['lane']]}</a><span aria-hidden="true">·</span><span>№ {_VOL.get(a['slug'], 1):02d}</span></nav>
<h1>{html.escape(str(a['title']))}</h1>
{dek_html}
<div class="meta-bar"><span class="chip"><time datetime="{a['date']}">{_fmt_date(a['date'])}</time></span><span class="chip">By <b>Alden AI</b></span><span class="chip">{read_min} min read{updated_html}</span>{tag_chips}</div>
</div></div>
<div class="wrap"><div class="art-layout">
<article class="prose lane-{a['lane']}">{body_html}{tags_html}{pager}</article>
<aside class="side">{dash}{toc_html}{picks_html}{same_html}{keep_html}</aside>
</div>{more}</div>"""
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

    # ---- Lane pages ----
    lane_comp = {"claude-code-agents": "gate",
                 "skills-plugins-mcp": "enso",
                 "design-ui-agents": "wave",
                 "workflow-optimization": "rain"}
    for lane, (emoji, name, color, dark) in LANES.items():
        lane_arts = [a for a in articles if a["lane"] == lane]
        lane_tries = sum(verdict_count(a, "try") for a in lane_arts)
        lane_watches = sum(verdict_count(a, "watch") for a in lane_arts)
        lane_tags = sorted({t for a in lane_arts for t in _tags(a)})
        tag_chips = "".join(
            f'<a class="pill" href="{BASE}/topics/{tag_slug(t)}">'
            f'{html.escape(tag_label(t))}</a>' for t in lane_tags)
        hero_art = (cover_svg(lane_arts[0], art_only=True,
                              comp=lane_comp[lane], vb="0 150 600 420")
                    if lane_arts else "")
        latest_chip = (f'<span class="chip">Updated '
                       f'<b>{_fmt_date(lane_arts[0]["date"])}</b></span>'
                       if lane_arts else "")
        hero = (
            f'<div class="lane-hero lane-{lane}">{hero_art}'
            f'<div class="wrap in">'
            f'<nav class="crumbs" aria-label="Breadcrumb">'
            f'<a href="{BASE}/">Latest</a><span aria-hidden="true">·</span>'
            f'<span>Lane</span></nav>'
            f'<h1>{LANE_SHORT[lane]}</h1>'
            f'<p class="dek">{LANE_DESC[lane]}</p>'
            f'<div class="meta-bar">'
            f'<span class="chip"><b>{len(lane_arts)}</b> briefs</span>'
            f'<span class="vpill try"><i></i>{lane_tries} tries</span>'
            f'<span class="vpill watch"><i></i>{lane_watches} watches</span>'
            f'{latest_chip}</div>'
            f'<nav class="browse" aria-label="Lane actions">'
            f'<a href="{BASE}/tries?lane={lane}">Tries in this lane</a>'
            f'<a href="{BASE}/feeds/{lane}.xml">RSS for this lane</a>'
            f'<a href="{BASE}/topics">All topics</a></nav>'
            f'</div></div>')
        sections = []
        if lane_arts:
            row = lane_arts[:3]
            tiles = tile(row[0], "s6") + "".join(
                tile(x, "s3") for x in row[1:])
            sections.append(
                '<section class="blk" style="padding-top:10px">'
                + sec_head("Latest volume",
                           f'{_fmt_date(row[0]["date"])} · '
                           f'{html.escape(str(row[0]["title"]))}', "今")
                + f'<div class="wall">{tiles}</div></section>')
            shelf = lane_arts[3:11]
            if shelf:
                sections.append(
                    '<section class="blk">'
                    + sec_head("The shelf",
                               f"{LANE_SHORT[lane]} briefs, newest first.",
                               "壁")
                    + fbar(".shelf-card",
                           [("all", "All briefs"), ("try", "With a try"),
                            ("watch", "With a watch")],
                           count_total=len(shelf),
                           count_unit="on shelf")
                    + '<div class="shelf-grid">'
                    + "".join(card(x, 3).replace(
                        'class="card rv', 'class="card shelf-card rv', 1)
                        for x in shelf)
                    + "</div></section>")
            sections.append(
                '<section class="blk">'
                + sec_head("Every verdict",
                           "The full lane ledger, weekly digest included.",
                           "録")
                + ledger(lane_arts) + "</section>")
            if tag_chips:
                sections.append(
                    '<section class="blk">'
                    + sec_head("Topics", "", "道")
                    + f'<p class="tags">{tag_chips}</p></section>')
        else:
            sections.append('<section class="blk">'
                            '<p class="empty">No articles yet.</p></section>')
        lane_body = hero + '<div class="wrap">' + "".join(sections) + "</div>"
        (out / "lanes" / f"{lane}.html").write_text(page(
            name, lane_body, color, f"feeds/{lane}.xml",
            canonical=f"{BASE}/lanes/{lane}",
            accent_dark=dark, current=lane, app_js=True,
            description=f"{name} briefs from {SITE}."), encoding="utf-8")
        (out / "feeds" / f"{lane}.xml").write_text(rss(
            lane_arts, f"{SITE} — {name}", f"{BASE}/lanes/{lane}",
            f"{BASE}/feeds/{lane}.xml", LANE_DESC[lane],
            LANE_FEED_CAP), encoding="utf-8")

    # ---- Index: full poster hero, today, try-first, wall, lanes,
    #      ledger ----
    if articles:
        earlier = [a for a in articles if str(a["date"]) != latest]
        tries_today = sum(verdict_count(a, "try") for a in today_arts)
        hero_src = next((a for a in today_display
                         if a["lane"] == "design-ui-agents"),
                        today_display[0])
        day_no = datetime.date.fromisoformat(latest).day
        hero = f"""<div class="hero">{cover_svg(hero_src, art_only=True, comp="moon", vb="0 130 600 500", hero=True, cls="cover-art hero-d")}{cover_svg(hero_src, art_only=True, comp="moon", vb="150 110 380 540", hero=True, cls="cover-art hero-m")}
<div class="ghost-no" aria-hidden="true">{day_no}</div>
<div class="wrap hero-in">
<div class="hero-copy"><p class="kick">Daily briefs · Agents — Extensions — Design — Workflow</p>
<h1><span class="w-try">Try.</span> <span class="w-watch">Watch.</span><br><span class="w-skip">Skip.</span></h1></div>
<div class="hero-side"><p class="sub">Four briefs a day on coding agents — tested in a sandbox, watched with a recheck date, or passed on in the open. Never on a README alone.</p>
<div class="hero-stats"><span class="chip"><b>{len(articles)}</b> briefs</span><span class="chip"><b>4</b> lanes</span><span class="chip">Updated <b>{_fmt_date(latest)}</b></span><span class="chip"><b>{tries_today}</b> {"try" if tries_today == 1 else "tries"} today</span></div></div>
</div><span class="scroll-cue" aria-hidden="true">Scroll</span></div>"""
        d_latest = datetime.date.fromisoformat(latest)
        today_sec = (
            '<section class="blk" id="today">'
            + sec_head("Today",
                       f'{d_latest.strftime("%A %-d %B %Y")} · four lanes, '
                       f'four verdicts', str(day_no))
            + '<div class="today-grid">'
            + "".join(card(a, 3) for a in today_display)
            + "</div></section>")
        # Try First strip (A2) merged with chapter rows + On Watch
        # (A3): parsed verdict lines only, never fabricated outcomes
        # or triggers; watch chips are label-only links.
        try_items = [(a, n, e, v) for a in today_display
                     for n, e, v in verdict_items(a, "try")]
        watch_items = [(a, n) for a in today_display
                       for n, _e, _v in verdict_items(a, "watch")]
        watch_total = sum(verdict_count(a, "watch") for a in today_arts)
        rail = ""
        if try_items or watch_items:
            chapters = "".join(
                f'<div class="chapter"><span class="no">{i:02d}</span>'
                f'<div><h3><a href="{article_url(a)}">'
                f'{html.escape(n)}</a></h3>'
                f'<p>{LANE_SHORT[a["lane"]]} · {html.escape(e)} · '
                f'Evidence: {html.escape(v)}</p></div>'
                f'<span class="stamp">Try</span></div>'
                for i, (a, n, e, v) in enumerate(try_items[:6], 1))
            more_tries = (f'<p class="sub" style="margin-top:12px">'
                          f'<a href="{BASE}/tries" '
                          f'style="color:var(--rust-tx);text-decoration:'
                          f'underline;text-underline-offset:3px">'
                          f'All {len(try_items)} tries today</a></p>'
                          if len(try_items) > 6 else "")
            watch_rows = "".join(
                f'<a class="watch-item" href="{article_url(a)}">'
                f'<span><b>{html.escape(n)}</b>'
                f'<small>{LANE_SHORT[a["lane"]]}</small></span>'
                f'<span class="stamp">Watch</span></a>'
                for a, n in watch_items)
            watch_panel = ""
            if watch_items:
                watch_panel = (
                    '<div class="watch-panel"><h3>On watch</h3>'
                    f'<p class="sub">{len(watch_items)} of '
                    f'{watch_total} watches in today&rsquo;s briefs, '
                    f'all named — no silent upgrades:</p>'
                    f'<div class="watch-list">{watch_rows}</div>'
                    '<p class="sub" style="margin-top:14px;border-top:'
                    '1px solid var(--line);padding-top:12px">A watch '
                    'stays a watch until the evidence changes the '
                    'verdict — then it moves, in print. '
                    f'<a class="watch-more" href="{BASE}/archive">'
                    f'All briefs</a></p></div>')
            skip_total = sum(verdict_count(a, "skip")
                             for a in today_arts)
            chapter_foot = (
                '<div class="chapter-foot"><div class="nums">'
                f'<div><b>{len(try_items)}</b><span>tries today</span></div>'
                f'<div><b>{watch_total}</b><span>on watch</span></div>'
                f'<div><b>{skip_total}</b><span>skipped</span></div></div>'
                f'<a class="watch-more" href="{BASE}/tries">'
                f'Every try, all lanes</a></div>')
            rail = (
                '<section class="blk" style="padding-top:'
                'clamp(28px,3.5vw,44px)"><div class="rail glass rv">'
                '<div class="rail-head"><span class="seal" '
                'aria-hidden="true">試</span><h2>Try first today</h2>'
                '<p>Each one tested or measured before it earned the '
                'verdict. Effort and evidence attached.</p></div>'
                f'<div class="tries-grid"><div>{chapters or "<p class=empty>Quiet day — no tries.</p>"}{more_tries}{chapter_foot}</div>'
                f'{watch_panel}</div></div></section>')
        wall_arts = earlier[:10]
        rhythm = ["s6", "s3", "s3", "s3", "s3", "s6", "s3", "s3", "s3", "s3"]
        wall_sec = ""
        if wall_arts:
            wall_sec = (
                '<section class="blk" id="wall">'
                + sec_head("The wall",
                           "Every brief is a volume. Covers are generated "
                           "per article — composition, palette and seal "
                           "follow the lane.", "壁")
                + fbar(".tile",
                       [("all", "All")]
                       + [(k, LANE_SHORT[k]) for k in DISPLAY_ORDER]
                       + [("try", "With a try")],
                       count_total=len(wall_arts))
                + '<div class="wall">'
                + "".join(tile(a, rhythm[i])
                          for i, a in enumerate(wall_arts))
                + "</div></section>")
        banners = ""
        for lane, (emoji, name, color, dark) in LANES.items():
            lane_arts = [a for a in articles if a["lane"] == lane]
            if not lane_arts:
                continue
            banners += (
                f'<a class="lane-banner rv" href="{BASE}/lanes/{lane}">'
                + cover_svg(lane_arts[0], art_only=True,
                            comp=lane_comp[lane], vb="0 150 600 420")
                + f'<span class="chrome-seal" aria-hidden="true">'
                  f'{LANE_LETTER[lane]}</span>'
                  f'<span class="chrome-vert" aria-hidden="true">'
                  f'Alden AI Briefs</span>'
                + f'<span class="in"><h3>{LANE_SHORT[lane]}</h3>'
                  f'<p>{LANE_DESC[lane]}</p>'
                  f'<span class="counts">'
                  f'<span class="chip"><b>{len(lane_arts)}</b> briefs</span>'
                  f'<span class="vpill try"><i></i>'
                  f'{sum(verdict_count(x, "try") for x in lane_arts)} tries</span>'
                  f'<span class="vpill watch"><i></i>'
                  f'{sum(verdict_count(x, "watch") for x in lane_arts)} watches</span>'
                  f'</span></span></a>')
        lanes_sec = ('<section class="blk" id="lanes">'
                     + sec_head("Four lanes",
                                "One question each, answered daily.", "道")
                     + f'<div class="lanes">{banners}</div></section>')
        dailies = [a for a in articles if cadence(a) == "Daily"][:12]
        ledger_sec = ('<section class="blk" id="ledger">'
                      + sec_head("The ledger",
                                 "Recent briefs, newest first — for "
                                 "scanning, not shelving.", "録")
                      + ledger(dailies)
                      + f'<nav class="browse" aria-label="Browse">'
                        f'<a href="{BASE}/archive">All briefs in the archive</a>'
                        f'<a href="{BASE}/digests">Weekly digests</a>'
                        f'<a href="{BASE}/search">Search briefs</a></nav>'
                      + "</section>")
        index_body = (hero + '<div class="wrap">' + today_sec + rail
                      + wall_sec + lanes_sec + ledger_sec + "</div>")
    else:
        index_body = ('<div class="wrap"><div class="page-head">'
                      '<h1>Latest</h1><p class="page-dek">No articles yet.'
                      '</p></div></div>')
    (out / "index.html").write_text(page(
        "Latest", index_body, canonical=f"{BASE}/", current="latest",
        site_h1=False, app_js=True), encoding="utf-8")

    def page_head(title, dek, seal="", art=None, comp=None,
                  stats=(), crumbs=""):
        """Utility hero (loop4): motif band + stat rail, no void."""
        seal_html = (f'<span class="util-seal" aria-hidden="true">'
                     f'{seal}</span>' if seal else "")
        art_html = (cover_svg(art, art_only=True, comp=comp,
                              vb="0 140 600 440") if art else "")
        rail = ""
        if stats:
            rail = ('<div class="stat-rail">' + "".join(
                f'<div><b>{n}</b><span>{label}</span></div>'
                for n, label in stats) + "</div>")
        return (f'<div class="util-hero">{art_html}'
                f'<div class="util-in"><div>{crumbs}'
                f'<h1>{seal_html}{title}</h1>'
                f'<p class="page-dek">{dek}</p></div>{rail}'
                f'</div></div>')

    (out / "archive.html").write_text(page(
        "Archive",
        '<div class="wrap">'
        + page_head("Archive",
                    f'Every brief, newest first. Filter by lane, '
                    f'cadence or verdict, or '
                    f'<a href="{BASE}/search">search by topic</a>.', "録",
                    art=articles[0] if articles else None, comp="moon",
                    stats=[(len(articles), "briefs"), (4, "lanes"),
                           (sum(verdict_count(a, "try")
                                for a in articles), "tries")])
        + '<section class="blk" style="padding-top:26px">'
          '<div data-filter-root>' + filter_bar(articles)
        + (_day_groups(articles, heading=2)
           or '<p class="empty">No articles yet.</p>')
        + "</div></section></div>",
        canonical=f"{BASE}/archive", current="archive", app_js=True,
        description=f"Every brief from {SITE}, newest first."),
        encoding="utf-8")

    # ---- Tries: chapter rows, item level ----
    # try_rows/row_comps computed before cover emission (above).
    week_ago = ""
    if latest:
        week_ago = (datetime.date.fromisoformat(latest)
                    - datetime.timedelta(days=6)).isoformat()
    today_tries = sum(1 for a, *_ in try_rows
                      if str(a["date"]) == latest)
    week_tries = sum(1 for a, *_ in try_rows
                     if str(a["date"]) >= week_ago)
    sections, seen_dates = [], []
    for a, name_, effort, evidence in try_rows:
        if str(a["date"]) not in seen_dates:
            seen_dates.append(str(a["date"]))
    for date in seen_dates:
        rows = []
        for ri, (a, name_, effort, evidence) in enumerate(try_rows):
            if str(a["date"]) != date:
                continue
            rows.append(
                f'<li class="try-row lane-{a["lane"]}" data-card '
                f'data-lane="{a["lane"]}" '
                f'data-cadence="{cadence(a).split()[0].lower()}" '
                f'data-verdict="try">'
                f'<span class="artbox crop-{ri % 4}"><img class="cover-art" src="{cover_url(a, comp=row_comps[ri])}" alt="" loading="lazy" width="600" height="800"></span>'
                f'<div><div class="meta">'
                f'<span class="lane-name">{LANE_SHORT[a["lane"]]}</span>'
                + (f'<span class="cadence">{cadence(a)}</span>'
                   if cadence(a) != "Daily" else "")
                + f'</div><h3><a href="{article_url(a)}">'
                  f'{html.escape(name_)}</a></h3>'
                  f'<p class="from">Effort: {html.escape(effort)} · '
                  f'Evidence: {html.escape(evidence)} · from '
                  f'<a href="{article_url(a)}">'
                  f'{html.escape(str(a["title"]))}</a></p></div>'
                  f'<span class="try-stamp">Try</span></li>')
        sections.append(
            f'<section class="day"><div class="day-head">'
            f'<h2>{_rel_date(date)}</h2>'
            f'<span class="count">{_fmt_date(date)} · {len(rows)} '
            f'{"try" if len(rows) == 1 else "tries"}</span></div>'
            f'<ul class="try-list">{"".join(rows)}</ul></section>')
    tries_body = (
        '<div class="wrap">'
        + page_head("Tries",
                    "Every pick worth trying, across all four lanes, "
                    "newest first. Each links to the brief with the "
                    "evidence and the countercase.", "試",
                    art=articles[0] if articles else None, comp="stairs",
                    stats=[(len(try_rows), "tries"), (4, "lanes"),
                           (len(articles), "briefs")])
        + f'<div class="stat-row"><div><b>{today_tries}</b>'
          f'<span>tries in the latest briefs</span></div>'
          f'<div><b>{week_tries}</b><span>tries in the last 7 days</span>'
          f'</div><div><b>{len(try_rows)}</b><span>tries all time</span>'
          f'</div></div>'
          '<section class="blk" style="padding-top:26px">'
          '<div data-filter-root>'
        + filter_bar(articles, verdict=False, unit='tries',
                     total=len(try_rows))
        + ("".join(sections) or '<p class="empty">No tries yet.</p>')
        + "</div></section></div>")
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
            tag_names.setdefault(tag_slug(t), tag_label(t))
    tag_items = "".join(
        f'<li><a href="{BASE}/topics/{slug}">{html.escape(tag_names[slug])}'
        f'<span class="n">{n}</span></a></li>'
        for slug, n in sorted(tag_counts.items(),
                              key=lambda kv: (-kv[1], kv[0])))
    (out / "topics.html").write_text(page(
        "Topics",
        '<div class="wrap">'
        + page_head("Topics",
                    "Briefs grouped by topic across lanes. Counts show "
                    "how often a topic has come up.", "道",
                    art=articles[0] if articles else None, comp="enso",
                    stats=[(len(tag_counts), "topics"),
                           (len(articles), "briefs"), (4, "lanes")])
        + f'<section class="blk" style="padding-top:26px">'
          f'<ul class="tag-list">{tag_items}</ul></section></div>', 
        canonical=f"{BASE}/topics", current="topics", app_js=True,
        description=f"Topics covered by {SITE}."),
        encoding="utf-8")
    for slug in sorted(tag_counts):
        tagged = [a for a in articles
                  if slug in [tag_slug(t) for t in _tags(a)]]
        body = ('<div class="wrap">'
                + page_head(
                    html.escape(tag_names[slug]),
                    f'Briefs tagged {html.escape(tag_names[slug])}, '
                    f'newest first.', "道",
                    art=tagged[0] if tagged else None,
                    comp=COMPS[_seed(slug) % len(COMPS)],
                    stats=[(len(tagged), "briefs"),
                           (len({a["lane"] for a in tagged}), "lanes"),
                           (sum(verdict_count(a, "try") for a in tagged),
                            "tries")],
                    crumbs=(f'<nav class="crumbs" '
                            f'aria-label="Breadcrumb">'
                            f'<a href="{BASE}/topics">Topics</a>'
                            f'<span aria-hidden="true">·</span>'
                            f'<span>{html.escape(tag_names[slug])}'
                            f'</span></nav>'))
                + '<section class="blk" style="padding-top:26px">'
                '<div data-filter-root>'
                + filter_bar(tagged)
                + _day_groups(tagged, heading=2)
                + "</div></section></div>")
        (out / "topics" / f"{slug}.html").write_text(page(
            tag_names[slug], body, canonical=f"{BASE}/topics/{slug}",
            current="topics", app_js=True,
            description=f"Briefs tagged {tag_names[slug]} from {SITE}."),
            encoding="utf-8")

    # ---- Digests ----
    digests = [a for a in articles if cadence(a) != "Daily"]
    (out / "digests.html").write_text(page(
        "Digests",
        '<div class="wrap">'
        + page_head("Digests",
                    'Weekly and monthly roundups: what survived the '
                    'week, what aged badly, and what to check next. '
                    f'Daily briefs live in the '
                    f'<a href="{BASE}/archive">archive</a>.', "録",
                    art=digests[0] if digests else None, comp="wave",
                    stats=[(len(digests), "digests"),
                           (sum(1 for a in digests
                                if cadence(a).startswith("Weekly")),
                            "weekly"),
                           (sum(1 for a in digests
                                if cadence(a).startswith("Monthly")),
                            "monthly")])
        + '<section class="blk" style="padding-top:26px">'
        + (_day_groups(digests, heading=2)
           or '<p class="empty">No digests yet.</p>')
        + "</section></div>", 
        canonical=f"{BASE}/digests", current="digests", app_js=True,
        description=f"Weekly and monthly digests from {SITE}."),
        encoding="utf-8")

    # ---- Search page + index ----
    search_body = (
        '<div class="wrap">'
        + page_head("Search",
                    "Search titles, topics and picks across every brief.",
                    "壁", art=articles[0] if articles else None,
                    comp="slash",
                    stats=[(len(articles), "briefs"),
                           (len(tag_counts), "topics"), (4, "lanes")])
        + f'<form class="search-box" data-search-form '
          f'data-index="{_asset_root()}/search-index.json" role="search">'
          '<label class="sr-only" for="q">Search briefs</label>'
          '<input id="q" name="q" type="search" autocomplete="off" '
          'placeholder="Try: mcp, checker, cache">'
          '<button type="submit">Search</button></form>'
          '<p class="search-status" data-search-status role="status">'
          'Loading the index…</p>'
          '<nav class="browse" aria-label="Popular searches">'
        + "".join(f'<a href="{BASE}/search?q={q}">{q}</a>'
                  for q in ("mcp", "checker", "cache", "permissions",
                            "skills", "agents"))
        + '</nav><nav class="browse" aria-label="Browse lanes">'
        + "".join(f'<a href="{BASE}/lanes/{k}">{LANE_SHORT[k]} lane</a>'
                  for k in DISPLAY_ORDER)
        + f'<a href="{BASE}/topics">All topics</a></nav>'
          '<section class="blk" style="padding-top:30px">'
          '<div class="grid" data-search-results></div></section>'
          '<noscript><p class="empty">Search needs JavaScript. '
        + f'The <a href="{BASE}/archive">archive</a> and '
          f'<a href="{BASE}/topics">topics</a> list every brief.</p>'
          '</noscript></div>')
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
            "motif": _comp_for(a),
            "headings": heads + picks,
        })
    (out / "search-index.json").write_text(
        json.dumps(index, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8")
    (out / "404.html").write_text(page(
        "Not found",
        '<div class="wrap">'
        + page_head("Not found",
                    "That page is not in the brief. Search it, or "
                    "start from the latest volumes.", "壁",
                    art=articles[0] if articles else None, comp="gate",
                    crumbs=('<nav class="crumbs" aria-label="Breadcrumb">'
                            '<span>404</span><span aria-hidden="true">·'
                            '</span><span>Not found</span></nav>'))
        + f'<form class="search-box" action="{BASE}/search" '
          f'method="get" role="search">'
          '<label class="sr-only" for="q404">Search briefs</label>'
          '<input id="q404" name="q" type="search" autocomplete="off" '
          'placeholder="Try: mcp, checker, cache">'
          '<button type="submit">Search</button></form>'
          '<section class="blk" style="padding-top:34px">'
        + sec_head("Latest briefs", "Newest volumes first.", "今")
        + ledger(articles[:4])
        + f'<nav class="browse" aria-label="Browse">'
          f'<a href="{BASE}/">Latest briefs</a>'
          f'<a href="{BASE}/archive">Archive</a>'
          f'<a href="{BASE}/topics">Topics</a></nav>'
          '</section></div>',
        canonical="",
        extra_meta='<meta name="robots" content="noindex">',
        app_js=True), encoding="utf-8")
    (out / ".nojekyll").write_text("", encoding="utf-8")
    (out / "sitemap.xml").write_text(sitemap_xml(articles),
                                     encoding="utf-8")
    (out / "robots.txt").write_text(robots_txt(), encoding="utf-8")
    (out / "og.png").write_bytes(og_png())
    (out / "rss.xml").write_text(rss(
        articles, SITE, f"{BASE}/", f"{BASE}/rss.xml", TAGLINE,
        MAIN_FEED_CAP), encoding="utf-8")
    (out / "rss.xsl").write_text(rss_xsl(), encoding="utf-8")
    (out / "rss.css").write_text(rss_css(), encoding="utf-8")
    (out / "logo.png").write_bytes(logo_png())
    (out / "apple-touch-icon.png").write_bytes(logo_png(180))
    (out / "icon-512.png").write_bytes(logo_png(512))
    (out / "manifest.webmanifest").write_text(json.dumps({
        "name": SITE, "short_name": "Alden Briefs",
        "start_url": "/", "display": "standalone",
        "background_color": "#0A0908", "theme_color": "#0A0908",
        "icons": [
            {"src": "/logo.png", "sizes": "144x144",
             "type": "image/png", "purpose": "any"},
            {"src": "/apple-touch-icon.png", "sizes": "180x180",
             "type": "image/png", "purpose": "any"},
            {"src": "/icon-512.png", "sizes": "512x512",
             "type": "image/png", "purpose": "any maskable"},
        ]}, indent=2) + "\n", encoding="utf-8")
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
                 "rss.xml", "rss.xsl", "rss.css", "logo.png",
                 "apple-touch-icon.png", "icon-512.png",
                 "manifest.webmanifest",
                 "sitemap.xml",
                 "robots.txt", "og.png",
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
    # Referenced covers only: every article's full cover (RSS
    # thumbnail + search index) plus the art variants the tries page
    # actually links. Read from tries.html rather than recomputing
    # row compositions, so verify stays independent of motif state
    # and catches emission/tries drift either way (orphan or missing).
    want_covers = {f"{a['slug']}.svg" for a in articles}
    tries_path = out / "tries.html"
    if tries_path.exists():
        want_covers |= set(re.findall(
            r'src="[^"]*covers/([^"/]+\.svg)"',
            tries_path.read_text(encoding="utf-8")))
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
        font_files = (list((out / "assets").glob("font-*.woff2"))
                      if (out / "assets").exists() else [])
        if len(font_files) != 2:
            problems.append(f"assets: {len(font_files)} font files, want 2")
        for banned in ("theme-toggle", "data-theme", "light-dark(",
                       "prefers-color-scheme"):
            if banned in index_text:
                problems.append(f"index.html: dark-only redesign must "
                                f"not ship {banned!r}")
        for needle in ("article.prose h2:target,article.prose h3:target",
                       ".footnotes li:target", "scroll-margin-top:5.5rem",
                       "article.prose caption{text-align:left",
                       "color-scheme:dark", "min-height:100svh",
                       "@font-face"):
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
            if not re.search(r"<table[\s>]", text):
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
