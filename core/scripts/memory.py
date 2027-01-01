#!/usr/bin/env python3
"""Agent Harness specialist memory CLI: SQLite FTS5 search, 1-shot context bundle, hit tracking, and health audit.

Stdlib-only, Python 3.9+ compatible.
"""
import argparse
import collections
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from platform_io import file_lock

HOME = Path(__file__).resolve().parents[2]
CORE = HOME / "core"
SPECIALISTS = HOME / "specialists"

ROLES = ("reviewer", "plan-critic", "security-reviewer", "ui-reviewer")
CATEGORIES = ("feedback", "bitter_lessons", "lessons")
ALL_CATEGORIES = (*CATEGORIES, "archive")
CATEGORY_ORDER = {name: idx for idx, name in enumerate(ALL_CATEGORIES)}

MAX_MANDATORY_BYTES = 18 * 1024   # ROLE.md + mandatory cards + full 1-line catalog of remaining cards
MAX_TOTAL_MEMORY_BYTES = 32 * 1024
MAX_CARD_BYTES = 2048

WEIGHT_LEVELS = ("critical", "high", "normal")
WEIGHT_MULTIPLIER = {"critical": 3.0, "high": 1.8, "normal": 1.0}
DEFAULT_WEIGHT_BY_CATEGORY = {
    "feedback": "critical",
    "bitter_lessons": "high",
    "lessons": "normal",
    "archive": "normal",
}

CARD_FILE_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}\.md$")
TAG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,31}$")
TOKEN_RE = re.compile(r"[0-9A-Za-zА-Яа-яІіЇїЄєҐґ_]{2,}")
META_LINE_RE = re.compile(r"^([a-z_]+):[ \t]*(.*)$")


class MemoryError(ValueError):
    pass


def require(ok, reason):
    if not ok:
        raise MemoryError(reason)


def parse_tags(raw):
    if not raw or not str(raw).strip():
        return []
    seen = set()
    tags = []
    for part in re.split(r"[,;\s]+", str(raw).strip()):
        tag = part.strip().lower()
        if not tag:
            continue
        require(TAG_RE.fullmatch(tag), f"invalid card tag: {tag}")
        if tag not in seen:
            seen.add(tag)
            tags.append(tag)
    return tags


def parse_card(rel_path, category, body, role):
    header, _, _ = body.partition("\n\n")
    meta = {}
    role_labels = []
    for line in header.splitlines():
        m = META_LINE_RE.match(line)
        if not m:
            continue
        key, val = m.group(1), m.group(2).strip()
        if key == "role":
            role_labels.append(val)
        elif key not in meta:
            meta[key] = val
    require(not role_labels or role_labels == [role], f"card role mismatch in {rel_path}: {role_labels}")
    raw_weight = meta.get("weight", "").lower()
    if raw_weight:
        require(raw_weight in WEIGHT_LEVELS, f"invalid card weight '{raw_weight}' in {rel_path}")
        weight = raw_weight
    else:
        weight = DEFAULT_WEIGHT_BY_CATEGORY[category]
    tags = parse_tags(meta.get("tags", ""))
    stem = Path(rel_path).stem
    card_id = f"{category}/{stem}"
    size_bytes = len(body.encode("utf-8"))
    require(size_bytes <= MAX_CARD_BYTES, f"card exceeds {MAX_CARD_BYTES}B: {rel_path} ({size_bytes}B)")
    mandatory = category != "archive" and (category == "feedback" or weight == "critical")
    return {
        "id": card_id,
        "stem": stem,
        "path": rel_path,
        "category": category,
        "role": role,
        "weight": weight,
        "mandatory": mandatory,
        "tags": tags,
        "status": meta.get("status", ""),
        "date": meta.get("date", ""),
        "applies_when": meta.get("applies_when", ""),
        "does_not_apply_when": meta.get("does_not_apply_when", ""),
        "size_bytes": size_bytes,
        "sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
        "body": body,
    }


def load_role_cards(base, role, *, include_archive=False):
    require(role in ROLES, f"unknown role '{role}'; expected one of {', '.join(ROLES)}")
    base = Path(base)
    role_file = base / role / "ROLE.md"
    require(role_file.is_file(), f"missing ROLE.md for {role}")
    method = role_file.read_text(encoding="utf-8-sig").strip()
    require(bool(method), f"empty ROLE.md for {role}")
    cats = ALL_CATEGORIES if include_archive else CATEGORIES
    cards = []
    for kind in cats:
        folder = base / role / "memory" / kind
        if not folder.is_dir():
            continue
        for file in sorted(folder.iterdir()):
            if file.name.lower() == "readme.md" or file.name.startswith("."):
                continue
            require(CARD_FILE_RE.fullmatch(file.name), f"invalid card filename: {file.name}")
            rel = file.relative_to(base).as_posix()
            text = file.read_text(encoding="utf-8-sig")
            require(bool(text.strip()), f"empty card: {rel}")
            cards.append(parse_card(rel, kind, text, role))
    cards.sort(key=lambda c: (CATEGORY_ORDER[c["category"]], c["id"]))
    return method, cards


def resolve_card_ref(cards, ref):
    key = ref.strip().removesuffix(".md")
    require(bool(key), "empty card identifier")
    exact = [c for c in cards if c["id"] == key or c["path"] == ref.strip()]
    if len(exact) == 1:
        return exact[0]
    by_stem = [c for c in cards if c["stem"] == key]
    if len(by_stem) == 1:
        return by_stem[0]
    if len(by_stem) > 1:
        raise MemoryError(f"ambiguous card id '{ref}': matches {', '.join(c['id'] for c in by_stem)}")
    raise MemoryError(f"unknown card id: {ref}")


def _fts_query(text):
    tokens = []
    seen = set()
    for tok in TOKEN_RE.findall((text or "").lower()):
        if tok not in seen:
            seen.add(tok)
            tokens.append(tok)
    if not tokens:
        return ""
    return " OR ".join(f'"{t}"*' for t in tokens)


def search_cards(cards, query="", *, tags=(), scope="active", limit=8):
    if scope == "active":
        pool = [c for c in cards if c["category"] != "archive"]
    elif scope == "archive":
        pool = [c for c in cards if c["category"] == "archive"]
    else:
        pool = list(cards)

    req_tags = parse_tags(",".join(tags) if isinstance(tags, (list, tuple, set)) else tags)
    query_str = (query or "").strip()
    fts_scores = {}
    fts_expr = _fts_query(query_str)
    if query_str and pool:
        if fts_expr:
            con = sqlite3.connect(":memory:")
            try:
                con.execute(
                    "CREATE VIRTUAL TABLE cards_fts USING fts5("
                    "card_id UNINDEXED, stem, tags, applies_when, body, "
                    "tokenize='unicode61 remove_diacritics 2')"
                )
                con.executemany(
                    "INSERT INTO cards_fts (card_id, stem, tags, applies_when, body) VALUES (?, ?, ?, ?, ?)",
                    [(c["id"], c["stem"].replace("-", " "), " ".join(c["tags"]), c["applies_when"], c["body"])
                     for c in pool],
                )
                rows = con.execute(
                    "SELECT card_id, bm25(cards_fts, 0.0, 2.0, 3.0, 2.5, 1.0) "
                    "FROM cards_fts WHERE cards_fts MATCH ?",
                    (fts_expr,),
                ).fetchall()
                for card_id, raw_bm25 in rows:
                    fts_scores[card_id] = max(0.05, -float(raw_bm25))
            finally:
                con.close()
        needle = query_str.casefold()
        for c in pool:
            if c["id"] not in fts_scores and needle in c["body"].casefold():
                fts_scores[c["id"]] = 0.5

    ranked = []
    for c in pool:
        matched_tags = sorted(set(req_tags) & set(c["tags"]))
        tag_score = len(matched_tags) * 3.0
        text_score = fts_scores.get(c["id"], 0.0)
        if not query_str and not req_tags:
            score = WEIGHT_MULTIPLIER[c["weight"]]
            reason = f"weight:{c['weight']}"
        else:
            raw = text_score + tag_score
            if raw <= 0.0:
                continue
            score = round(raw * WEIGHT_MULTIPLIER[c["weight"]], 4)
            parts = []
            if matched_tags:
                parts.append("tags:" + ",".join(matched_tags))
            if text_score > 0:
                parts.append(f"fts:{text_score:.2f}")
            parts.append(f"w:{c['weight']}")
            reason = " ".join(parts)
        ranked.append((score, WEIGHT_MULTIPLIER[c["weight"]], c["status"] == "confirmed", c, reason))

    ranked.sort(key=lambda item: (-item[0], -item[1], not item[2], item[3]["id"]))
    sliced = ranked if limit == 0 else ranked[:limit]
    return {
        "total": len(ranked),
        "shown": len(sliced),
        "results": [
            {
                "id": c["id"],
                "weight": c["weight"],
                "mandatory": c["mandatory"],
                "tags": c["tags"],
                "status": c["status"],
                "applies_when": c["applies_when"],
                "size_bytes": c["size_bytes"],
                "score": score,
                "reason": reason,
            }
            for score, _, _, c, reason in sliced
        ],
    }


def _catalog_lines(cards):
    ordered = sorted(cards, key=lambda c: (-WEIGHT_MULTIPLIER[c["weight"]], c["id"]))
    lines = []
    for c in ordered:
        tags = ",".join(c["tags"]) if c["tags"] else "-"
        summary = c["applies_when"] or c["body"].partition("\n\n")[2].strip().splitlines()[0]
        if len(summary) > 140:
            summary = summary[:137].rstrip() + "..."
        lines.append(f"- {c['id']} [{c['weight']}] tags:{tags} — {summary}")
    return lines


def select_cards(base, role, *, query="", tags=(), include=(), limit=8, all_cards=False,
                 enforce_budget=True, compact=False, include_method=True):
    method, active = load_role_cards(base, role, include_archive=False)
    included_cards = [resolve_card_ref(active, ref) for ref in include]
    mandatory = [c for c in active if c["mandatory"]]
    mandatory_ids = {c["id"] for c in mandatory}
    remaining = [c for c in active if c["id"] not in mandatory_ids]

    matched = None
    selected = []
    selected_ids = set()
    if all_cards:
        selected = list(remaining)
        selected_ids = {c["id"] for c in selected}
    else:
        for c in included_cards:
            if c["id"] not in mandatory_ids and c["id"] not in selected_ids:
                selected.append(c)
                selected_ids.add(c["id"])
        if (query and query.strip()) or tags:
            pool = [c for c in remaining if c["id"] not in selected_ids]
            found = search_cards(pool, query=query, tags=tags, scope="active", limit=limit)
            matched = found["total"]
            by_id = {c["id"]: c for c in pool}
            for row in found["results"]:
                if limit and len(selected) >= limit + len(included_cards):
                    break
                c = by_id[row["id"]]
                selected.append(c)
                selected_ids.add(c["id"])

    catalog = [c for c in remaining if c["id"] not in selected_ids]
    parts = [method] if include_method else []
    if compact:
        parts.append(f"Memory: loaded={len(mandatory)+len(selected)}/{len(active)} "
                     f"mandatory={len(mandatory)} matched={matched if matched is not None else 'n/a'}")
    for c in mandatory:
        parts.extend([f"## Card: {c['id']} [mandatory]", c["body"].rstrip()])

    core_bytes = len(("\n\n".join(parts) + "\n").encode("utf-8"))
    if enforce_budget and core_bytes > MAX_MANDATORY_BYTES:
        raise MemoryError(f"mandatory layer exceeds budget: {core_bytes}B > {MAX_MANDATORY_BYTES}B")

    catalog_shown = 0
    if catalog and (not compact or (matched == 0 and not selected)):
        header = (
            "## Other active cards (1-line catalog)\n\n"
            f"Read any relevant card in full via: `python3 \"{Path(__file__).resolve()}\" show {role} <card_id>`\n"
        )
        cat_lines = _catalog_lines(catalog)
        kept = []
        for line in cat_lines:
            cand = "\n\n".join([*parts, header + "\n" + "\n".join([*kept, line])]) + "\n"
            if not enforce_budget or len(cand.encode("utf-8")) <= MAX_MANDATORY_BYTES:
                kept.append(line)
            else:
                break
        catalog_shown = len(kept)
        omitted = len(cat_lines) - catalog_shown
        if omitted > 0:
            kept.append(f"... and {omitted} more cards (use `search {role} <query>`)")
        parts.append(header + "\n" + "\n".join(kept))

    mandatory_bytes = len(("\n\n".join(parts) + "\n").encode("utf-8"))
    for c in selected:
        parts.extend([f"## Card: {c['id']} [selected]", c["body"].rstrip()])

    rendered = "\n\n".join(parts) + "\n"
    total_bytes = len(rendered.encode("utf-8"))
    if enforce_budget and total_bytes > MAX_TOTAL_MEMORY_BYTES:
        raise MemoryError(f"total memory bundle exceeds budget: {total_bytes}B > {MAX_TOTAL_MEMORY_BYTES}B")

    return {
        "role": role,
        "rendered": rendered,
        "active_total": len(active),
        "mode": "full" if all_cards else "targeted" if matched is not None or include else "base",
        "mandatory": mandatory,
        "selected": selected,
        "catalog_count": catalog_shown,
        "catalog_omitted": len(catalog) - catalog_shown,
        "mandatory_bytes": mandatory_bytes,
        "total_bytes": total_bytes,
    }


def _log_dir():
    override = os.environ.get("HARNESS_MEMORY_DIR", "").strip()
    return Path(override).expanduser() if override else (Path.home() / ".agent-harness")


def _append_jsonl(filename, payload, *, optional=False):
    try:
        folder = _log_dir()
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / filename
        line = json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n"
        # Serialize writers before opening the journal. Windows cannot
        # replace an open file, and the lock must survive rotation.
        with file_lock(folder / (filename + ".lock")):
            if filename == "memory-loads.jsonl" and path.exists() and path.stat().st_size >= 1024**2:
                path.replace(folder / (filename + ".1"))
            with path.open("a", encoding="utf-8") as current:
                current.write(line)
    except (OSError, ValueError):
        if not optional:
            raise


def _read_jsonl(filename):
    path = _log_dir() / filename
    if not path.is_file():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            item = json.loads(line)
            if isinstance(item, dict):
                rows.append(item)
        except ValueError:
            continue
    return rows


def _now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def csv_items(raw):
    return [p.strip() for p in (raw or "").split(",") if p.strip()]


def log_load(res):
    loaded_ids = [c["id"] for c in (*res["mandatory"], *res["selected"])]
    if loaded_ids or res["mode"] == "targeted":
        _append_jsonl("memory-loads.jsonl", {"ts": _now(), "role": res["role"],
                      "mode": res["mode"], "cards": loaded_ids,
                      "memory_sha256": hashlib.sha256(res["rendered"].encode("utf-8")).hexdigest()}, optional=True)


def cmd_bundle(base, args):
    res = select_cards(
        base,
        args.role,
        query=args.query or "",
        tags=csv_items(args.tags),
        include=csv_items(args.cards),
        limit=args.limit,
        all_cards=args.all_cards,
        compact=args.compact,
        enforce_budget=not args.no_budget,
    )
    if not args.no_log:
        log_load(res)

    blocks = []
    if args.include_review or (args.role == "reviewer" and not args.no_review_protocol):
        review_md = CORE / "REVIEW.md"
        if review_md.is_file():
            blocks.append(review_md.read_text(encoding="utf-8").strip())
    blocks.append(res["rendered"].strip())
    blocks.append(
        "---\nWhen a card directly uncovers a concrete finding, include `CARD_HIT: <card_id>` at the end of your report."
    )
    return "\n\n".join(blocks)


def cmd_index(base, args):
    method, active = load_role_cards(base, args.role, include_archive=False)
    res = select_cards(base, args.role, enforce_budget=False)
    if args.json:
        return {
            "role": args.role,
            "active_total": len(active),
            "mandatory_bytes": res["mandatory_bytes"],
            "mandatory_limit": MAX_MANDATORY_BYTES,
            "mandatory": [c["id"] for c in res["mandatory"]],
            "catalog_count": res["catalog_count"],
            "catalog_omitted": res["catalog_omitted"],
        }
    lines = [
        f"# {args.role} ({len(active)} active cards; mandatory={res['mandatory_bytes']}B/{MAX_MANDATORY_BYTES}B)",
    ]
    if res["mandatory"]:
        lines.append("\n## Mandatory (always preloaded)")
        lines.extend(_catalog_lines(res["mandatory"]))
    rest = [c for c in active if not c["mandatory"]]
    if rest:
        lines.append("\n## Searchable catalog")
        lines.extend(_catalog_lines(rest))
    return "\n".join(lines)


def cmd_search(base, args):
    _, cards = load_role_cards(base, args.role, include_archive=(args.scope != "active"))
    found = search_cards(cards, query=args.query, tags=csv_items(args.tags), scope=args.scope, limit=args.limit)
    if args.json:
        return found
    lines = [f"Matches: {found['total']} (showing {found['shown']})"]
    for row in found["results"]:
        tags = ",".join(row["tags"]) if row["tags"] else "-"
        lines.append(f"- {row['id']} [{row['weight']}] score={row['score']} ({row['reason']}) tags:{tags}")
        if row["applies_when"]:
            lines.append(f"  applies_when: {row['applies_when']}")
    return "\n".join(lines)


def cmd_show(base, args):
    _, cards = load_role_cards(base, args.role, include_archive=(args.scope != "active"))
    card = resolve_card_ref(cards, args.card_id)
    if args.json:
        return card
    return f"# {card['path']} [{card['weight']}]\n\n{card['body'].rstrip()}"


def cmd_hit(base, args):
    _, cards = load_role_cards(base, args.role, include_archive=False)
    card = resolve_card_ref(cards, args.card_id)
    entry = {"ts": _now(), "role": args.role, "card_id": card["id"], "note": (args.note or "").strip()}
    _append_jsonl("memory-hits.jsonl", entry)
    return entry if args.json else f"Recorded hit: {args.role} -> {card['id']}"


def _similar_pairs(cards):
    token_sets = {
        c["id"]: set(TOKEN_RE.findall((c["applies_when"] + " " + c["stem"]).lower()))
        for c in cards
    }
    pairs = []
    for i, a in enumerate(cards):
        ta = token_sets[a["id"]]
        if len(ta) < 4:
            continue
        for b in cards[i + 1:]:
            tb = token_sets[b["id"]]
            if len(tb) < 4:
                continue
            union = len(ta | tb)
            if union and (len(ta & tb) / union) >= 0.5:
                pairs.append({"a": a["id"], "b": b["id"], "similarity": round(len(ta & tb) / union, 2)})
    return pairs


def current_role(role):
    return {"acceptance": "reviewer", "code-auditor": "reviewer",
            "security-auditor": "security-reviewer", "ui-sweeper": "ui-reviewer",
            "ui-verifier": "ui-reviewer", "ui-auditor": "ui-reviewer"}.get(role, role)


def cmd_audit(base, args):
    hits_by_role = collections.Counter(
        (current_role(row["role"]), row["card_id"]) for row in _read_jsonl("memory-hits.jsonl")
        if isinstance(row.get("role"), str) and isinstance(row.get("card_id"), str))
    loads = _read_jsonl("memory-loads.jsonl.1") + _read_jsonl("memory-loads.jsonl")

    roles = [args.role] if args.role else list(ROLES)
    report = []
    for role in roles:
        _, all_cards = load_role_cards(base, role, include_archive=True)
        active = [c for c in all_cards if c["category"] != "archive"]
        res = select_cards(base, role, enforce_budget=False)
        dupes = _similar_pairs(active)
        promote = [
            {"id": c["id"], "hits": hits_by_role[(role, c["id"])]}
            for c in active
            if hits_by_role[(role, c["id"])] >= 3 and not c["mandatory"]
        ]
        optional = {c["id"] for c in active if not c["mandatory"]}
        counts = collections.Counter()
        modes = collections.Counter()
        for row in loads:
            if not isinstance(row.get("role"), str) or current_role(row["role"]) != role:
                continue
            if not isinstance(row.get("cards"), list):
                continue
            # Untyped historical records cannot distinguish full and targeted runs reliably.
            mode = row.get("mode")
            if mode in ("full", "targeted"):
                modes[mode] += 1
            if mode == "targeted":
                counts.update(optional.intersection(x for x in row["cards"] if isinstance(x, str)))
        unseen = sorted(optional - counts.keys()) if modes["targeted"] else []
        no_hits = sorted(card for card in counts if not hits_by_role[role, card])
        report.append({
            "role": role,
            "active": len(active),
            "archive": len(all_cards) - len(active),
            "mandatory_bytes": res["mandatory_bytes"],
            "mandatory_limit": MAX_MANDATORY_BYTES,
            "mandatory_ok": res["mandatory_bytes"] <= MAX_MANDATORY_BYTES,
            "catalog_omitted": res["catalog_omitted"],
            "untagged": sum(not c["tags"] for c in active),
            "targeted_loads": modes["targeted"], "full_loads": modes["full"],
            "selected_counts": dict(counts.most_common()), "unseen": unseen,
            "selected_without_hits": no_hits,
            "promote": promote,
            "dupes": dupes,
        })
    if args.json:
        return {"roles": report}
    lines = []
    for r in report:
        status = "OK" if r["mandatory_ok"] and r["catalog_omitted"] == 0 else "WARN"
        lines.append(
            f"{r['role']:18s} active={r['active']:2d} arch={r['archive']:2d} "
            f"mandatory={r['mandatory_bytes']:5d}/{r['mandatory_limit']}B [{status}] "
            f"omitted={r['catalog_omitted']} untagged={r['untagged']} "
            f"promote={len(r['promote'])} dupes={len(r['dupes'])} "
            f"targeted={r['targeted_loads']} full={r['full_loads']} unseen={len(r['unseen'])} "
            f"selected_without_hits={len(r['selected_without_hits'])}"
        )
        for p in r["promote"]:
            lines.append(f"  promote -> {p['id']} (hits={p['hits']})")
        for d in r["dupes"]:
            lines.append(f"  dupe    -> {d['a']} ~ {d['b']} ({d['similarity']})")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Agent Harness specialist memory CLI.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_bun = sub.add_parser("bundle", help="Render methodology + mandatory + matching cards in one shot")
    p_bun.add_argument("role", choices=ROLES)
    p_bun.add_argument("query", nargs="?", default="")
    p_bun.add_argument("--tags", default="")
    p_bun.add_argument("--cards", default="")
    p_bun.add_argument("--limit", type=int, default=8)
    p_bun.add_argument("--all-cards", action="store_true")
    p_bun.add_argument("--include-review", action="store_true")
    p_bun.add_argument("--no-review-protocol", action="store_true")
    p_bun.add_argument("--no-budget", action="store_true")
    p_bun.add_argument("--compact", action="store_true", help="Skip the catalog unless a targeted search finds no extra cards")
    p_bun.add_argument("--no-log", action="store_true")

    p_idx = sub.add_parser("index", help="Show 1-line active card catalog and byte budget")
    p_idx.add_argument("role", choices=ROLES)
    p_idx.add_argument("--json", action="store_true")

    p_sea = sub.add_parser("search", help="Search cards via SQLite FTS5 + tags + weight")
    p_sea.add_argument("role", choices=ROLES)
    p_sea.add_argument("query", nargs="?", default="")
    p_sea.add_argument("--tags", default="")
    p_sea.add_argument("--scope", choices=("active", "archive", "all"), default="active")
    p_sea.add_argument("--limit", type=int, default=8)
    p_sea.add_argument("--json", action="store_true")

    p_sho = sub.add_parser("show", help="Print full card by id or stem")
    p_sho.add_argument("role", choices=ROLES)
    p_sho.add_argument("card_id")
    p_sho.add_argument("--scope", choices=("active", "archive", "all"), default="active")
    p_sho.add_argument("--json", action="store_true")

    p_hit = sub.add_parser("hit", help="Record that a card uncovered a real finding")
    p_hit.add_argument("role", choices=ROLES)
    p_hit.add_argument("card_id")
    p_hit.add_argument("--note", default="")
    p_hit.add_argument("--json", action="store_true")

    p_aud = sub.add_parser("audit", help="Check memory budgets, duplicates, and promotion candidates")
    p_aud.add_argument("role", nargs="?", choices=ROLES)
    p_aud.add_argument("--json", action="store_true")

    args = parser.parse_args()
    handlers = {
        "bundle": cmd_bundle,
        "index": cmd_index,
        "search": cmd_search,
        "show": cmd_show,
        "hit": cmd_hit,
        "audit": cmd_audit,
    }
    out = handlers[args.cmd](SPECIALISTS, args)
    print(out if isinstance(out, str) else json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, MemoryError) as err:
        sys.exit(f"ah memory: {err}")
