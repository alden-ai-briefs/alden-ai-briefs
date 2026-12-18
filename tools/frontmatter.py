#!/usr/bin/env python3
"""Shared frontmatter parser for the AI-briefs blog build and lints.

Single source of truth so build.py and the article/ledger lints cannot
drift on quoting or list syntax. Stdlib only.

Usage (from tools/ or with tools/ on sys.path):
    from frontmatter import parse_frontmatter, parse_file
    meta, body = parse_frontmatter(text)          # meta: dict, body: str
    meta, body = parse_file(path)                  # slug defaults to stem

Rules:
- Frontmatter is a leading ``---`` fenced block; absent fence -> ({}, text).
- Matched single/double quotes around a value are stripped (the old build
  leaked literal quotes into <title>/RSS). Unmatched quotes are kept.
  Double-quoted YAML escapes (``\\n``, ``\\t``, ``\\u2014``, ``\\x41`` …)
  decode single-pass (round37: they shipped literally); single-quoted
  and plain scalars keep backslashes literal, unknown/invalid escapes
  stay verbatim.
- ``tags: [a, b]``, ``tags: a, b`` and block lists (``tags:\\n  - a``)
  all parse to a list of strings. Any ``[..]`` value parses to a list.
- Blank/comment lines between block-list items do not end the
  list, and an empty ``-`` item parses to ``""`` instead of
  dropping itself and every following item (cron15).
- ``try``/``watch``/``skip`` parse to int when they look like ints.
- YAML trailing comments (``title: Hi # draft``) are stripped, quote-
  and bracket-aware: ``#`` inside quotes, glued to a word (``C#``), or
  in a URL fragment is content, not a comment (round20: comments
  shipped in titles, mangled ``tags: [a, b] # x`` into ``['[a', …]``
  and turned ``try: 3 # x`` into a string).
- Block scalars (``description: >`` folded / ``|`` literal, with
  ``-``/``+`` chomping) read their indented lines instead of shipping
  the literal ``>``/``|`` as the value (round20).
- Wrapped values read their indented continuation lines instead of
  truncating at line 1 and silently dropping the rest (round23):
  flow lists (``tags: [a,`` / ``b]``), single/double-quoted scalars,
  plain scalars (single newline folds to a space, blank line to a
  paragraph break), and wrapped block-list items (which also used to
  swallow every following item). An unclosed quote/flow list rolls
  back unconsumed, so following keys survive a typo exactly as
  before; continuations must be indented past the key/dash.
- Keys this parser does not type (e.g. ``scale``, ``window``,
  ``skill_version``) pass through untouched as strings. That is a
  parser property, not optionality: per blog-writer skill v2.15.0
  those three are required on articles dated >= 2026-12-18 (WARN
  before the cutover), ``scale`` is one of
  normal|quiet|watch-only|big|weekly|monthly, ``window`` is
  ``YYYY-MM-DD[/YYYY-MM-DD]`` and ``skill_version`` is bare semver
  (2.15.0 at drafting now) — all enforced by article_lint.py, not
  here. Truly unknown keys also pass through this parser, but
  article_lint's exact-keys check rejects them.
- ``slug`` is NOT invented here except by parse_file (filename stem) when
  the frontmatter has none; a frontmatter slug always wins.
"""
import pathlib
import re

_INT_KEYS = {"try", "watch", "skip"}
_LIST_KEYS = {"tags"}


def _fold(value):
    """YAML line folding: single newline -> space, blank line -> \\n.

    Each line's surrounding whitespace is trimmed (continuation
    indent is syntax, not content). No newline -> value unchanged.
    """
    if "\n" not in value:
        return value
    out = []
    for line in value.split("\n"):
        line = line.strip()
        if not line:
            out.append("\n")
        elif out and not out[-1].endswith("\n"):
            out.append(" " + line)
        else:
            out.append(line)
    return "".join(out).strip("\n") if out else value.strip()


# YAML double-quoted escapes (round37: only \" and \\ decoded, so
# "\u2014" / "\n" shipped literally into <title>/RSS). \x/\u/\U
# take 2/4/8 hex digits; anything else after a backslash is kept
# verbatim -- visible in the output, never silently dropped, and
# a lone surrogate / out-of-range code point stays verbatim too
# rather than crashing a later utf-8 write.
_YAML_ESCAPES = {"0": "\0", "a": "\a", "b": "\b", "t": "\t",
                 "\t": "\t", "n": "\n", "v": "\v", "f": "\f",
                 "r": "\r", "e": "\x1b", " ": " ", '"': '"',
                 "/": "/", "\\": "\\", "N": "\x85", "_": "\xa0",
                 "L": "\u2028", "P": "\u2029"}
_YAML_HEX = {"x": 2, "u": 4, "U": 8}


def _decode_double_quoted(inner):
    """Decode YAML escapes in a double-quoted scalar, single pass.

    Decoded characters ride through _fold as placeholders: an
    escaped \\n is a real newline (folding would turn it into a
    space) and an escaped space is content (folding/trimming
    would eat it). Backslash-newline is a line continuation (no
    space, round23) -- but only a lone backslash: "a\\\\<newline>b"
    is an escaped backslash plus a folding line break.
    """
    sentinel = next(c for c in ["\x00"] + [chr(x) for x in
                    range(0xE000, 0xF900)] if c not in inner)
    decoded, out, i = [], [], 0
    while i < len(inner):
        ch = inner[i]
        if ch != "\\" or i + 1 >= len(inner):
            out.append(ch)
            i += 1
            continue
        nxt = inner[i + 1]
        cont = re.match(r"[ \t]*\n[ \t]*", inner[i + 1:])
        if cont:  # line continuation: joins tight
            i += 1 + cont.end()
            continue
        if nxt in _YAML_HEX:
            digits = inner[i + 2:i + 2 + _YAML_HEX[nxt]]
            if len(digits) == _YAML_HEX[nxt] and \
                    all(c in "0123456789abcdefABCDEF" for c in digits):
                code = int(digits, 16)
                if code <= 0x10FFFF and not 0xD800 <= code <= 0xDFFF:
                    decoded.append(chr(code))
                    out.append(f"{sentinel}{len(decoded) - 1}{sentinel}")
                    i += 2 + len(digits)
                    continue
            out.append(inner[i:i + 2])  # invalid: verbatim
            i += 2
            continue
        if nxt in _YAML_ESCAPES:
            decoded.append(_YAML_ESCAPES[nxt])
            out.append(f"{sentinel}{len(decoded) - 1}{sentinel}")
            i += 2
            continue
        out.append(inner[i:i + 2])  # unknown escape: verbatim
        i += 2
    folded = _fold("".join(out))
    return re.sub(re.escape(sentinel) + r"(\d+)" + re.escape(sentinel),
                  lambda m: decoded[int(m.group(1))], folded)


def strip_quotes(value):
    """Strip one layer of matched surrounding quotes; keep unmatched."""
    v = value.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
        inner = v[1:-1]
        if v[0] == '"':
            return _decode_double_quoted(inner)
        return _fold(inner.replace("''", "'"))
    return v


def _unquote_fold(value):
    """strip_quotes + fold, folding exactly once.

    Quoted values fold inside strip_quotes; folding again would
    collapse the paragraph newline that folding just produced
    (``"para one`` / blank / ``para two"`` -> one line, round23).
    """
    v = value.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
        return strip_quotes(v)
    return _fold(v)


def _split_list(inner):
    """Split an inline-list body on commas outside quotes."""
    parts, cur, quote, i = [], [], None, 0
    while i < len(inner):
        ch = inner[i]; i += 1
        if quote:
            cur.append(ch)
            if quote == '"' and ch == "\\" and i < len(inner):
                # Escaped quote inside a double-quoted item is not
                # the closing quote: ["a\",b", c] split at the
                # escaped quote and mangled both tags (round13).
                cur.append(inner[i]); i += 1
            elif ch == quote:
                if quote == "'" and i < len(inner) and inner[i] == "'":
                    cur.append(inner[i]); i += 1  # doubled '' escape
                else:
                    quote = None
        elif ch in ("'", '"') and not "".join(cur).strip():
            # A quote opens only at item start: [don't, beta] is two
            # plain items, not one quoted item (round23).
            quote = ch
            cur.append(ch)
        elif ch == ",":
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    if cur or inner.strip():
        parts.append("".join(cur))
    return [_unquote_fold(p) for p in parts if p.strip()]


def _strip_comment(raw):
    """Drop a YAML trailing comment from a raw value.

    ``#`` starts a comment only at the start or after whitespace,
    and never inside a leading quoted scalar or quoted flow-list
    item. Quotes in a plain scalar (``it's fine # note``) are not
    special in YAML, so they do not shield the comment.
    """
    v = raw.strip()
    if v[:1] in ("'", '"'):
        quote, i = v[0], 1
        while i < len(v):
            if quote == '"' and v[i] == "\\":
                i += 2
                continue
            if v[i] == quote:
                if quote == "'" and v[i + 1:i + 2] == "'":
                    i += 2
                    continue
                rest = v[i + 1:]
                if re.fullmatch(r"[ \t]+#.*", rest, re.S):
                    return v[:i + 1]
                return v
            i += 1
        return v  # unmatched quote: keep whole, strip_quotes agrees
    quote, depth, i = None, 0, 0
    while i < len(v):
        ch = v[i]
        if quote:
            if quote == '"' and ch == "\\":
                i += 1  # escaped char cannot close the quote
            elif ch == quote:
                if quote == "'" and v[i + 1:i + 2] == "'":
                    i += 1  # doubled '' escape, not the close
                else:
                    quote = None
        elif depth and ch in ("'", '"') \
                and v[:i].rstrip()[-1:] in ("[", ","):
            quote = ch  # item-start only; [don't] opens no quote
        elif ch == "[":
            depth += 1
        elif ch == "]":
            depth = max(0, depth - 1)
        elif ch == "#" and (i == 0 or v[i - 1] in " \t\n"):
            # A comment ends at the newline, not the value: in a
            # wrapped flow list (``[a, # picks`` / ``b]``) returning
            # here dropped every later item and the bracket (round23).
            end = v.find("\n", i)
            if end < 0:
                return v[:i].rstrip()
            v = v[:i].rstrip() + v[end:]
            continue
        i += 1
    return v


def parse_value(key, raw):
    v = _strip_comment(raw)
    if v.startswith("[") and v.endswith("]"):
        return _split_list(v[1:-1])
    if key in _LIST_KEYS:
        if not v:
            return []
        return _split_list(v) if "," in v else [_unquote_fold(v)]
    v = _unquote_fold(v)
    if key in _INT_KEYS:
        try:
            return int(v)
        except ValueError:
            return v
    return v


def _wrapped_complete(raw):
    """True if a flow-list/quoted raw value closes within itself."""
    v = raw.strip()
    if v[:1] in ("'", '"'):
        quote, i = v[0], 1
        while i < len(v):
            if quote == '"' and v[i] == "\\":
                i += 2
                continue
            if v[i] == quote:
                if quote == "'" and v[i + 1:i + 2] == "'":
                    i += 2
                    continue
                return True
            i += 1
        return False
    quote, depth, i = None, 0, 0
    while i < len(v):
        ch = v[i]
        if quote:
            if quote == '"' and ch == "\\":
                i += 1
            elif ch == quote:
                if quote == "'" and v[i + 1:i + 2] == "'":
                    i += 1
                else:
                    quote = None
        elif ch == "#" and (i == 0 or v[i - 1] in " \t\n"):
            end = v.find("\n", i)
            if end < 0:
                break
            i = end
        elif ch in ("'", '"') and v[:i].rstrip()[-1:] in ("[", ","):
            quote = ch  # item-start only; [don't] opens no quote
        elif ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
            if depth == 0:
                return True
        i += 1
    return False


def _collect_wrapped(first, lines, i, min_indent):
    """Join indented continuation lines onto a raw value (round23).

    Flow lists and quoted scalars collect until they close; plain
    scalars collect every more-indented line (blank lines only when
    an indented continuation follows them). If a flow/quoted value
    never closes, roll back unconsumed: an unmatched quote or
    bracket is a typo, and the following keys must survive it
    exactly as they did before continuations were read.
    Returns (joined_raw, next_index).
    """
    v = first.strip()
    kind = ("quoted" if v[:1] in ("'", '"')
            else "flow" if v.startswith("[") else "plain")
    if kind != "plain" and _wrapped_complete(first):
        return first, i
    joined, start = first, i
    while True:
        j = i
        while j < len(lines) and not lines[j].strip():
            j += 1
        if j >= len(lines):
            break
        line = lines[j]
        indent = len(line) - len(line.lstrip(" \t"))
        if indent < min_indent:
            break
        if kind == "plain" and line.lstrip().startswith("#"):
            i = j + 1  # comment line: neither content nor a break
            continue
        if kind == "plain" and re.match(r"\s*-\s", line):
            break  # a list item is not plain-scalar continuation
        joined += "\n" * (j - i + 1) + line.strip()
        i = j + 1
        if kind != "plain" and _wrapped_complete(joined):
            return joined, i
    if kind != "plain":
        return first, start
    return joined, i


def parse_frontmatter(text):
    """Return (meta dict, body str). No fence -> ({}, text)."""
    # BOM would hide the opening fence and exclude the whole article.
    # Lone-\r (old-Mac) line endings hid the fence the same way.
    text = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    # Empty fence (---\n---\nBody) is frontmatter with no keys, not
    # body text: the old regex required a line between fences and
    # leaked both fences into the article (round11).
    m = re.match(r"---[ \t]*\n(?:(.*?)\n)?---[ \t]*\n?(.*)", text, re.S)
    if not m:
        return {}, text
    meta = {}
    lines = (m.group(1) or "").splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        i += 1
        if not line.strip() or line.lstrip().startswith("#") or ":" not in line:
            continue
        if line[:1] in (" ", "\t"):  # stray indent, not a block item
            continue
        key, raw = line.split(":", 1)
        key, raw = key.strip(), raw.strip()
        block = re.fullmatch(r"([>|])([+-]?)(\d?)[ \t]*(?:#.*)?", raw) \
            or re.fullmatch(r"([>|])(\d)([+-]?)[ \t]*(?:#.*)?", raw)
        if block:
            # Block scalar: indented/blank lines are the value; the
            # old parser shipped the literal ">" and skipped them.
            style = block.group(1)
            chomp = block.group(2) if block.group(2) in "+-" \
                else block.group(3)
            # Explicit indentation indicator (|2, >2-, |-2): the
            # digit was captured by the regex then ignored, so
            # the min-indent dedent below ate the intentional
            # leading spaces the indicator exists to preserve
            # (cron20). Digit is relative to the key (indent 0).
            _digit = block.group(3) if block.group(2) in "+-" \
                or not block.group(2) else block.group(2)
            collected = []
            while i < len(lines) and (not lines[i].strip()
                                      or lines[i][:1] in (" ", "\t")):
                collected.append(lines[i])
                i += 1
            trailing = 0
            while collected and not collected[-1].strip():
                collected.pop()
                trailing += 1
            indent = int(_digit) if _digit else min(
                (len(l) - len(l.lstrip())
                 for l in collected if l.strip()), default=0)
            rows = [l[indent:] if l.strip() else "" for l in collected]
            if style == "|":
                value = "\n".join(rows)
            else:
                # Folded (cron20): a single break folds to a
                # space, a run of blank lines to that many
                # literal breaks, and breaks beside a
                # more-indented line are preserved -- the old
                # regex folded code lines into the paragraph
                # with stray spaces and kept paragraph breaks
                # doubled.
                value, _i = "", 0
                while _i < len(rows):
                    if not rows[_i]:
                        _j = _i
                        while _j < len(rows) and not rows[_j]:
                            _j += 1
                        if value or _j < len(rows):
                            value += "\n" * (_j - _i)
                        _i = _j
                        continue
                    if value and not value.endswith("\n") \
                            and _i and rows[_i - 1]:
                        _more = rows[_i][:1] in (" ", "\t") \
                            or rows[_i - 1][:1] in (" ", "\t")
                        value += "\n" if _more else " "
                    value += rows[_i]
                    _i += 1
            if rows and chomp == "+":
                value += "\n" * (trailing + 1)
            elif rows and chomp != "-":
                value += "\n"
            meta[key] = value
        elif not _strip_comment(raw):
            # Empty or comment-only value: possible block list.
            # Blank/comment lines between items are YAML-legal and
            # used to end the list, silently dropping every later
            # item (skipped as stray indent); an empty `-` item
            # did the same to itself and all following items
            # (cron15). Skip blank/comment lines only when an item
            # actually follows, so a list ending at the next key
            # is unchanged. An empty item stays "" (like the
            # dash-comment item already did): visible to lint,
            # never a silent truncation.
            items = []
            while i < len(lines):
                j = i
                while j < len(lines) and (
                        not lines[j].strip()
                        or lines[j].lstrip().startswith("#")):
                    j += 1
                if j >= len(lines) or not re.match(
                        r"\s*-(?:\s+|$)", lines[j]):
                    break
                i = j
                dash = re.match(r"(\s*)-(?:\s+|$)", lines[i])
                item = lines[i][dash.end():]
                i += 1
                # Wrapped item: its continuation used to break this
                # loop, so every following item was skipped as stray
                # indent too (round23).
                item, i = _collect_wrapped(item, lines, i,
                                           len(dash.group(1)) + 1)
                items.append(_unquote_fold(_strip_comment(item)))
            meta[key] = items if items else ("" if key not in _LIST_KEYS else [])
        else:
            raw, i = _collect_wrapped(raw, lines, i, 1)
            meta[key] = parse_value(key, raw)
    return meta, m.group(2)


def parse_file(path):
    """Parse a Markdown file; slug falls back to the filename stem."""
    path = pathlib.Path(path)
    meta, body = parse_frontmatter(path.read_text(encoding="utf-8"))
    meta.setdefault("slug", path.stem)
    if not isinstance(meta.get("slug"), str) \
            or not meta["slug"].strip():
        # slug: [a, b] parses to a list; str(list) became the slug.
        meta["slug"] = path.stem
    meta["slug"] = meta["slug"].strip()
    return meta, body.strip()


if __name__ == "__main__":  # tiny self-check
    meta, body = parse_frontmatter(
        '---\ntitle: "Quoted: yes"\ntags: [a, "b c"]\ntry: 3\n'
        "scale: normal\nwindow: 2026-12-14/2026-12-17\n"
        "skill_version: 2.15.0\n"
        "---\nBody\n")
    assert meta == {"title": "Quoted: yes", "tags": ["a", "b c"], "try": 3,
                    "scale": "normal", "window": "2026-12-14/2026-12-17",
                    "skill_version": "2.15.0"}, meta
    assert body.strip() == "Body"
    print("frontmatter self-check ok:", meta)
