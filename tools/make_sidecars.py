#!/usr/bin/env python3
"""Canonical ledger + structured sidecars for Alden AI Briefs.

Research item 2 (2026-12-24): slug-as-identity and prose-as-database
are retired. Every article gets an immutable canonical ID

    ab-YYYYMMDD-<lane>-NN        e.g. ab-20261224-design-ui-agents-01

(date + lane + per-date/lane sequence; daily before weekly/monthly
on first assignment). IDs live sidecar-only -- article prose and
frontmatter are never rewritten by this tool, and URLs/GUIDs stay
slug-based. Once an ID is in the registry it is never renumbered:
this tool reads the existing registry first and only assigns fresh
sequence numbers to articles it has never seen. An optional ``id:``
frontmatter key is accepted by article_lint.py and cross-checked by
build.py when present, but it is not required.

Outputs (all under blog/content/, so the publish set carries them):
  aliases.json          the alias registry: id -> {slug, source,
                        date, lane, cadence}, alias -> id (current
                        slug, filename stem, known old slugs, and
                        unambiguous date/lane), plus a quarantine
                        list for score rows that name no article.
  ab-<...>.json         one structured sidecar per article:
                        verdicts, tries (name/effort/evidence),
                        watches (name/effort/evidence/trigger),
                        skips count, tags, lane, date, score.

Tries/watches are extracted from verdict lines plus the watch-tail
tables ("| Pick | Verdict | Effort | Evidence | Promotion trigger |")
that carry grouped watches; counts must reconcile with frontmatter
or nothing is written. A watch trigger is the tail-table cell, else
the promote/revisit/recheck sentence in the prose above its verdict
line, else null -- never invented.

A frozen cover pin (``cover: {comp, variant, palette,
floor_score, floor_passed}``, item 10) already in a sidecar is
preserved verbatim across regeneration, like a carried score, so
published covers never churn; build.py assigns semantic/floor
covers only to articles without a pin.

Scores come from tools/scores.csv, resolved through the alias
registry (current slug, filename stem, known old slug, or bare lane
name on the article's date). The final score is the last
non-contaminated blind row in file (append) order; contaminated rows
are counted and excluded. An article whose only rows are
contaminated gets final=null with the reason -- decontamination is
not guesswork. ``hash_match_current`` records whether the scored
bytes are the bytes on disk now (false after any later edit, e.g.
the 2026-12-24 neutral-voice rewrite). If scores.csv is absent
(published repo), existing sidecar score blocks are carried over
unchanged instead of being wiped.

Idempotent and deterministic: no timestamps, stable ordering, files
written only when their bytes change. ``--check`` writes nothing
and exits 1 if any output would change (the freshness gate).

Usage: python3 tools/make_sidecars.py [--check]
Run after promoting a new article to blog/content/, before build.py.
build.py excludes any article with no registry/sidecar entry once
aliases.json exists, so skipping this step holds the article back
instead of publishing it unregistered.
"""
import csv
import hashlib
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CONTENT = ROOT / "blog" / "content"
SCORES = ROOT / "tools" / "scores.csv"
REGISTRY = CONTENT / "aliases.json"
SCHEMA = 1
LANES = ("claude-code-agents", "skills-plugins-mcp",
         "design-ui-agents", "workflow-optimization")
ID_RE = re.compile(r"^ab-(\d{8})-([a-z-]+)-(\d{2,})$")
# Old slugs that appear in scores.csv but were never a filename stem.
# overlapping-... was the 2026-12-17 design article's slug before it
# became one-design-skill-per-surface (same date, only design brief
# that day; its rows precede the renamed slug's rows in scores.csv).
OLD_ALIASES = {
    "overlapping-design-skills-make-worse-ui":
        "2026-12-17-design-ui-agents.md",
}
# Score-row slugs that name no published article: quarantined, never
# silently attached to a real brief.
QUARANTINE = {
    "24-holdout-skills-second-batch":
        "holdout draft, never published as an article",
}
VERDICT_RE = re.compile(
    r"^\*\*Verdict: (try(?: first| second| third)?|watch),?\s*"
    r"(?:(\d+)\.\s*)?(.+?)\*\*\s*·\s*Effort:\s*(.+?)\s*·\s*"
    r"Evidence:\s*(.+)$", re.M)
TRIGGER_RE = re.compile(r"\bpromot\w*\b|\brevisit\b|\brecheck\b", re.I)

sys.path.insert(0, str(ROOT / "tools"))
import frontmatter  # noqa: E402  (shared parser, do not fork)


def clean_name(raw):
    name = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", raw)
    return re.sub(r"[*`]", "", name).strip()


def clean_trigger(raw):
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", raw)
    text = re.sub(r"[*`]", "", text)
    return re.sub(r"\s+", " ", text).strip() or None


def cadence_of(meta):
    scale = str(meta.get("scale") or "")
    return {"weekly": "weekly", "monthly": "monthly"}.get(scale, "daily")


def extract_picks(body):
    """(tries, watches) from verdict lines + watch-tail tables."""
    tries, watches = [], []
    # Prose segment above each verdict line, for trigger sentences.
    parts = re.split(r"(\*\*Verdict:[^\n]+)", body)
    for i in range(1, len(parts), 2):
        m = VERDICT_RE.match(parts[i])
        if not m:
            continue
        verdict, rank, name, effort, evidence = m.groups()
        item = {"rank": int(rank) if rank else None,
                "name": clean_name(name),
                "effort": effort.strip(),
                "evidence": evidence.strip()}
        if verdict.startswith("try"):
            tries.append(item)
        else:
            chunk = parts[i - 1]
            starts = [s.start() for s in
                      re.finditer(r"\n\d+\.\s|\n#{2,3}\s", chunk)]
            seg = chunk[starts[-1]:] if starts else chunk
            trigger = None
            for sent in re.split(r"(?<=[.!?])\s+",
                                 seg.replace("\n", " ")):
                if TRIGGER_RE.search(sent):
                    trigger = clean_trigger(
                        re.sub(r"^\s*\d+\.\s*", "", sent))
                    break
            item["trigger"] = trigger
            watches.append(item)
    # Watch-tail tables carry the grouped watches (weekly digests,
    # 2026-12-17 big briefs) with an explicit promotion trigger.
    lines = body.splitlines()
    for i, line in enumerate(lines):
        if not re.match(r"\|\s*Pick\s*\|\s*Verdict\s*\|\s*Effort\s*"
                        r"\|\s*Evidence\s*\|", line):
            continue
        for row in lines[i + 2:]:
            if not row.startswith("|"):
                break
            cells = [c.strip() for c in row.strip().strip("|").split("|")]
            if len(cells) < 5 or cells[1] not in ("try", "watch"):
                continue
            rank_m = re.match(r"(\d+)\.\s*(.*)", cells[0])
            item = {"rank": int(rank_m.group(1)) if rank_m else None,
                    "name": clean_name(rank_m.group(2) if rank_m
                                       else cells[0]),
                    "effort": cells[2],
                    "evidence": cells[3]}
            if cells[1] == "try":
                tries.append(item)
            else:
                item["trigger"] = clean_trigger(cells[4])
                watches.append(item)
    for items in (tries, watches):
        items.sort(key=lambda x: (x["rank"] is None, x["rank"] or 0))
        for n, item in enumerate(items, 1):
            if item["rank"] is None:
                item["rank"] = n
    return tries, watches


def load_articles():
    articles = []
    for path in sorted(CONTENT.glob("*.md")):
        if path.name == "README.md":
            continue
        meta, body = frontmatter.parse_file(path)
        articles.append({
            "path": path, "source": path.name, "stem": path.stem,
            "meta": meta, "body": body,
            "slug": str(meta["slug"]).strip(),
            "date": str(meta["date"]), "lane": str(meta["lane"]),
            "cadence": cadence_of(meta),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        })
    # First-assignment order: date, lane, daily before digest, slug.
    rank = {"daily": 0, "weekly": 1, "monthly": 2}
    articles.sort(key=lambda a: (a["date"], a["lane"],
                                 rank[a["cadence"]], a["slug"]))
    return articles


def assign_ids(articles, existing):
    """Keep registry IDs forever; assign next seq only to new files."""
    by_source = {v["source"]: k for k, v in existing.items()}
    by_slug = {v["slug"]: k for k, v in existing.items()}
    used_seq = {}
    for aid in existing:
        m = ID_RE.match(aid)
        if m:
            key = (m.group(1), m.group(2))
            used_seq[key] = max(used_seq.get(key, 0), int(m.group(3)))
    for a in articles:
        aid = by_source.get(a["source"]) or by_slug.get(a["slug"])
        if aid is None:
            key = (a["date"].replace("-", ""), a["lane"])
            seq = used_seq.get(key, 0) + 1
            used_seq[key] = seq
            aid = f"ab-{key[0]}-{a['lane']}-{seq:02d}"
        a["id"] = aid
    ids = [a["id"] for a in articles]
    if len(ids) != len(set(ids)):
        raise SystemExit(f"duplicate canonical IDs assigned: {ids}")


def build_aliases(articles):
    aliases = {}
    date_lane = {}
    for a in articles:
        date_lane.setdefault((a["date"], a["lane"]), []).append(a)
    for a in articles:
        names = [a["slug"], a["stem"]]
        names += [old for old, src in OLD_ALIASES.items()
                  if src == a["source"]]
        if len(date_lane[(a["date"], a["lane"])]) == 1:
            names.append(f"{a['date']}/{a['lane']}")
        a["aliases"] = sorted(set(names))
        for name in a["aliases"]:
            if name in aliases and aliases[name] != a["id"]:
                raise SystemExit(f"alias {name!r} claimed by "
                                 f"{aliases[name]} and {a['id']}")
            aliases[name] = a["id"]
    return dict(sorted(aliases.items()))


def resolve_scores(articles, aliases):
    """slug-in-scores.csv -> article, via registry + date/lane rule."""
    by_id = {a["id"]: a for a in articles}
    rows = {a["id"]: [] for a in articles}
    unresolved = {}
    if not SCORES.exists():
        return rows, unresolved, False
    with SCORES.open(newline="", encoding="utf-8") as fh:
        for lineno, row in enumerate(csv.DictReader(fh), start=2):
            slug = (row.get("slug") or "").strip()
            aid = aliases.get(slug)
            if aid is None and slug in LANES:
                # Bare lane name: only resolvable with the row date.
                hits = [a for a in articles
                        if a["lane"] == slug
                        and a["date"] == (row.get("date") or "").strip()
                        and a["cadence"] == "daily"]
                aid = hits[0]["id"] if len(hits) == 1 else None
            if aid is None:
                unresolved.setdefault(slug, []).append(lineno)
                continue
            row["_line"] = lineno
            row["_alias"] = slug
            rows[aid].append(row)
    return rows, unresolved, True


def score_block(article, rows, carried):
    if rows is None:  # scores.csv absent: carry the old block over
        return carried or {"final": None, "status": "unscored",
                           "reason": "no scores.csv and no prior "
                                     "sidecar score on record"}
    clean = [r for r in rows
             if "contaminated" not in (r.get("scorer_type") or "")]
    contaminated = len(rows) - len(clean)
    if not clean:
        reason = ("only contaminated blind row(s) on record "
                  f"({contaminated}); no decontaminated score is "
                  "determinable" if rows else
                  "no score row resolves to this article")
        return {"final": None, "status": "unscored", "reason": reason,
                "rows_considered": len(rows),
                "contaminated_excluded": contaminated}
    last = clean[-1]  # append order: last clean row is the final
    total = float(last["total"])
    return {
        "final": int(total) if total == int(total) else total,
        "status": "scored",
        "rubric": last.get("rubric_ver") or None,
        "scorer_type": last.get("scorer_type") or None,
        "scored_on": last.get("date") or None,
        "resolved_via_alias": last["_alias"],
        "scores_csv_line": last["_line"],
        "rows_considered": len(rows),
        "contaminated_excluded": contaminated,
        "hash_match_current":
            bool(last.get("sha256")) and
            last["sha256"] == article["sha256"],
    }


def dump(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    check = argv == ["--check"]
    if argv and not check:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    existing = {}
    if REGISTRY.exists():
        existing = json.loads(
            REGISTRY.read_text(encoding="utf-8")).get("articles", {})
    articles = load_articles()
    assign_ids(articles, existing)
    aliases = build_aliases(articles)
    rows_by_id, unresolved, have_scores = resolve_scores(articles,
                                                         aliases)
    quarantine = [{"alias": slug, "reason": reason}
                  for slug, reason in sorted(QUARANTINE.items())]
    for slug in sorted(unresolved):
        if slug not in QUARANTINE:
            quarantine.append({
                "alias": slug,
                "reason": "score row(s) resolve to no published "
                          f"article (scores.csv lines "
                          f"{unresolved[slug]})"})
    outputs = {}
    registry = {
        "schema": SCHEMA,
        "id_scheme": "ab-YYYYMMDD-<lane>-NN (immutable; sequence "
                     "assigned once, daily before weekly/monthly)",
        "articles": {a["id"]: {"slug": a["slug"],
                               "source": a["source"],
                               "date": a["date"], "lane": a["lane"],
                               "cadence": a["cadence"]}
                     for a in articles},
        "aliases": aliases,
        "quarantine": quarantine,
    }
    outputs[REGISTRY] = dump(registry)
    errors = []
    for a in articles:
        meta = a["meta"]
        tries, watches = extract_picks(a["body"])
        want = {k: int(meta.get(k) or 0)
                for k in ("try", "watch", "skip")}
        if len(tries) != want["try"] or len(watches) != want["watch"]:
            errors.append(
                f"{a['source']}: extracted {len(tries)} tries / "
                f"{len(watches)} watches, frontmatter says "
                f"{want['try']} / {want['watch']}")
            continue
        carried = None
        cover_pin = None
        sidecar_path = CONTENT / f"{a['id']}.json"
        if sidecar_path.exists():
            existing_sidecar = json.loads(sidecar_path.read_text(
                encoding="utf-8"))
            cover_pin = existing_sidecar.get("cover")
            if not have_scores:
                carried = existing_sidecar.get("score")
        tags = meta.get("tags") or []
        sidecar = {
            "schema": SCHEMA,
            "id": a["id"],
            "slug": a["slug"],
            "source_file": a["source"],
            "title": str(meta.get("title") or ""),
            "date": a["date"],
            "lane": a["lane"],
            "cadence": a["cadence"],
            "scale": str(meta.get("scale") or "") or None,
            "tags": [str(t) for t in tags] if isinstance(tags, list)
                    else [str(tags)],
            "aliases": a["aliases"],
            "verdicts": want,
            "tries": tries,
            "watches": watches,
            "skips_count": want["skip"],
            "score": score_block(a, rows_by_id[a["id"]]
                                 if have_scores else None, carried),
            "content_sha256": a["sha256"],
        }
        if cover_pin is not None:
            # Frozen cover assignment (item 10): preserved verbatim,
            # never recomputed here.
            sidecar["cover"] = cover_pin
            sidecar = {k: sidecar[k] for k in (
                "schema", "id", "slug", "source_file", "title", "date",
                "lane", "cadence", "scale", "tags", "aliases",
                "verdicts", "tries", "watches", "skips_count", "score",
                "cover", "content_sha256")}
        outputs[sidecar_path] = dump(sidecar)
    if errors:
        print("make_sidecars: count mismatch, nothing written:",
              file=sys.stderr)
        for e in errors:
            print(f"  {e}", file=sys.stderr)
        return 1
    # Orphan generated sidecars (article removed) are pruned so the
    # ledger never describes briefs that no longer exist.
    keep = {p.name for p in outputs}
    orphans = [p for p in CONTENT.glob("ab-*.json")
               if p.name not in keep]
    changed = []
    for path, text in sorted(outputs.items()):
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            changed.append(path.name)
            if not check:
                path.write_text(text, encoding="utf-8")
    for path in orphans:
        changed.append(f"{path.name} (orphan, removed)")
        if not check:
            path.unlink()
    scored = sum(1 for a in articles
                 if json.loads(outputs[CONTENT / f"{a['id']}.json"])
                 ["score"]["final"] is not None)
    tries = sum(len(json.loads(outputs[CONTENT / f"{a['id']}.json"])
                    ["tries"]) for a in articles)
    watches = sum(len(json.loads(outputs[CONTENT / f"{a['id']}.json"])
                      ["watches"]) for a in articles)
    verb = "would change" if check else "changed"
    print(f"sidecars: {len(articles)} articles, {tries} tries, "
          f"{watches} watches, scores joined {scored}/{len(articles)}; "
          f"{len(changed)} file(s) {verb}"
          + (f": {', '.join(changed)}" if changed else ""))
    return 1 if check and changed else 0


if __name__ == "__main__":
    sys.exit(main())
