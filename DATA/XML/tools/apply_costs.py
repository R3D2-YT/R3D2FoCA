#!/usr/bin/env python3
"""Write balance_report's proposed costs into the game XML.

Usage (from DATA/XML):
    python3 tools/apply_costs.py            # dry run: show what would change
    python3 tools/apply_costs.py --write    # apply

- Edits Build_Cost_Credits / Tactical_Build_Cost_Multiplayer where each value is actually
  defined (in place, preserving formatting; commented-out tags are ignored).
- A variant that inherits the field gets its own override only when its price differs
  from what it would inherit.
- Units with cost 0 (spawned/story-only) and units without a proposal are left alone.
"""
import collections, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_stats as us
import balance_report as br

FIELDS = (("Build_Cost_Credits", "new_cost", "cost"),
          ("Tactical_Build_Cost_Multiplayer", "new_mp", "mp_cost"))

def comment_spans(text):
    return [(m.start(), m.end()) for m in re.finditer(r"<!--.*?-->", text, re.S)]

def in_spans(pos, spans):
    return any(a <= pos < b for a, b in spans)

def index_blocks():
    """name.lower() -> [(path, body_start, body_end)] for every live definition."""
    idx = collections.defaultdict(list)
    texts = {}
    for rel in us.file_list("GAMEOBJECTFILES.XML"):
        p = us.ci_path(rel)
        if not p or p in texts:
            continue
        raw = open(p, encoding="utf-8", errors="surrogateescape", newline="").read()
        texts[p] = raw
        spans = comment_spans(raw)
        for m in us.OBJ_RE.finditer(raw):
            if not in_spans(m.start(), spans):
                idx[m.group(2).lower()].append((p, m.start(3), m.end(3)))
    return idx, texts

def main():
    write = "--write" in sys.argv
    rows = br.compute()[0]
    objs, _ = us.load("GAMEOBJECTFILES.XML", None)
    idx, texts = index_blocks()

    targets = {}  # (name.lower(), field) -> value
    for r in rows:
        if not r.get("new_cost") or r["cost"] <= 0:
            continue
        for field, newk, oldk in FIELDS:
            if r.get(newk) and r[oldk] > 0:
                targets[(r["name"].lower(), field)] = r[newk]

    def parent(name):
        o = objs.get(name)
        v = o["f"].get("variant_of_existing_type", [None])[0] if o else None
        return v.lower() if v else None

    def defines(name, field):
        o = objs.get(name)
        return bool(o and field.lower() in o["f"])

    def effective_after(name, field, depth=0):
        """Value the object will have after edits (target or own or inherited)."""
        if depth > 10 or name is None:
            return None
        if (name, field) in targets and defines(name, field):
            return targets[(name, field)]
        if defines(name, field):
            return us.num(objs[name]["f"][field.lower()][0])
        if (name, field) in targets:  # will be inserted
            return targets[(name, field)]
        return effective_after(parent(name), field, depth + 1)

    edits = collections.defaultdict(list)  # path -> [(start, end, text)]
    log, inserted, missing = [], [], []
    for (name, field), val in sorted(targets.items()):
        blocks = idx.get(name, [])
        if not blocks:
            missing.append(f"{name}: no live definition found")
            continue
        if not defines(name, field):
            inherited = effective_after(parent(name), field)
            if inherited is not None and int(inherited) == int(val):
                continue  # parent's new value already covers it
        for path, bs, be in blocks:
            raw = texts[path]
            spans = comment_spans(raw)
            pat = re.compile(rf"<{field}>([^<]*)</{field}\s*>", re.I)
            hits = [m for m in pat.finditer(raw, bs, be) if not in_spans(m.start(), spans)]
            if hits:
                m = hits[0]
                inner = m.group(1)
                old = inner.strip()
                new_inner = re.sub(r"-?[\d.]+", str(val), inner, count=1)
                if new_inner != inner:
                    edits[path].append((m.start(1), m.end(1), new_inner))
                    log.append((os.path.relpath(path, us.ROOT), objs[name]["name"], field, old, val))
            else:
                # insert after the Variant_Of_Existing_Type line (or at block start)
                vm = re.search(r"[^\S\n]*<Variant_Of_Existing_Type>[^<]*</Variant_Of_Existing_Type>[^\n]*\n",
                               raw[bs:be], re.I)
                nl = "\r\n" if "\r\n" in raw else "\n"
                if vm:
                    indent = re.match(r"[^\S\n]*", vm.group(0)).group(0)
                    pos = bs + vm.end()
                else:
                    first = re.search(r"\n([^\S\n]*)<", raw[bs:be])
                    indent = first.group(1) if first else "\t\t"
                    pos = bs + (first.start() + 1 if first else 0)
                edits[path].append((pos, pos, f"{indent}<{field}>{val}</{field}>{nl}"))
                inserted.append((os.path.relpath(path, us.ROOT), objs[name]["name"], field, val))

    # Objects outside the report that inherit a changed value without overriding it.
    changed = {(n, f) for (n, f) in targets}
    side = []
    for name, o in objs.items():
        if o["tag"] not in us.UNIT_TAGS:
            continue
        for field, _, _ in FIELDS:
            if (name, field) in targets or defines(name, field):
                continue
            p, d = parent(name), 0
            while p and not defines(p, field) and d < 10:
                p, d = parent(p), d + 1
            if p and (p, field) in changed:
                side.append(f"{o['name']} inherits {field} from {objs[p]['name']} -> {targets[(p, field)]}")

    print(f"{len(log)} in-place edits, {len(inserted)} new overrides, in {len(edits)} files")
    for f, n, fld, old, new in log:
        print(f"  {f}: {n} {fld.replace('Tactical_Build_Cost_Multiplayer', 'MP')} {old} -> {new}")
    for f, n, fld, new in inserted:
        print(f"  + {f}: {n} adds {fld} {new}")
    if side:
        print("\nAlso affected via inheritance (not in report):")
        for s in sorted(side):
            print("  " + s)
    for m in missing:
        print("  ! " + m)

    if write:
        for path, es in edits.items():
            raw = texts[path]
            for s, e, t in sorted(es, key=lambda x: -x[0]):
                raw = raw[:s] + t + raw[e:]
            open(path, "w", encoding="utf-8", errors="surrogateescape", newline="").write(raw)
        print(f"\nwrote {len(edits)} files")
    else:
        print("\n(dry run - pass --write to apply)")

if __name__ == "__main__":
    main()
