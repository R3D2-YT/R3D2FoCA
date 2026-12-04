#!/usr/bin/env python3
"""Extract space-unit balance stats (cost / hull / shields / firepower) from the mod XML.

Usage:  python3 tools/unit_stats.py [--csv out.csv]   (run from DATA/XML)

Firepower = sustained DPS, ignoring armor/shield damage modifiers:
    per weapon: projectile_damage * pulse_count / (avg_recharge + pulse_count * pulse_delay)
Hardpoint health is reported separately from hull (Tactical_Health).
Squadrons aggregate their member fighters.
"""
import csv, os, re, sys
from collections import OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # DATA/XML
UNIT_TAGS = ("SpaceUnit", "UniqueUnit", "Squadron", "StarBase")
WARN = []

# ---------- tolerant parsing ----------
def strip_comments(t):
    return re.sub(r"<!--.*?-->", "", t, flags=re.S)

OBJ_RE = re.compile(r'<(\w+)\s+Name\s*=\s*"([^"]+)"[^>]*>(.*?)</\1\s*>', re.S)
FIELD_RE = re.compile(r"<(\w+)>([^<]*)</\1\s*>")

def parse_objects(path):
    try:
        text = open(path, encoding="utf-8", errors="replace").read()
    except OSError:
        return []
    out = []
    for tag, name, body in OBJ_RE.findall(strip_comments(text)):
        fields = {}
        for k, v in FIELD_RE.findall(body):
            fields.setdefault(k.lower(), []).append(v.strip())
        out.append((tag, name, fields, os.path.relpath(path, ROOT)))
    return out

def ci_path(rel):
    """Resolve a Windows-style, case-insensitive path under ROOT."""
    cur = ROOT
    for part in rel.replace("\\", "/").split("/"):
        try:
            match = next((e for e in os.listdir(cur) if e.lower() == part.lower()), None)
        except OSError:
            return None
        if match is None:
            return None
        cur = os.path.join(cur, match)
    return cur

def file_list(index_file):
    p = ci_path(index_file)
    text = strip_comments(open(p, encoding="utf-8", errors="replace").read())
    return [f.strip() for f in re.findall(r"<File>([^<]*)</File>", text)]

def load(index_file, tags):
    objs = OrderedDict()
    missing = []
    for rel in file_list(index_file):
        p = ci_path(rel)
        if p is None:
            missing.append(rel)
            continue
        for tag, name, fields, src in parse_objects(p):
            if tags is None or tag in tags:
                objs[name.lower()] = dict(tag=tag, name=name, f=fields, src=src)
    return objs, missing

# ---------- helpers ----------
def first(obj, key, objs, depth=0):
    """Field lookup with Variant_Of_Existing_Type inheritance."""
    if obj is None or depth > 10:
        return None
    if key.lower() in obj["f"]:
        return obj["f"][key.lower()][0]
    parent = obj["f"].get("variant_of_existing_type", [None])[0]
    return first(objs.get(parent.lower()), key, objs, depth + 1) if parent else None

def all_vals(obj, key, objs, depth=0):
    if obj is None or depth > 10:
        return []
    if key.lower() in obj["f"]:
        return obj["f"][key.lower()]
    parent = obj["f"].get("variant_of_existing_type", [None])[0]
    return all_vals(objs.get(parent.lower()), key, objs, depth + 1) if parent else []

def num(v, default=0.0):
    try:
        return float(str(v).split(",")[0])
    except (TypeError, ValueError):
        return default

def split_list(v):
    return [x.strip() for x in re.split(r"[,\s]+", v or "") if x.strip()]

# ---------- firepower ----------
def proj_damage(pname, projs, ctx):
    """-> (damage, damage_type)"""
    p = projs.get(pname.lower())
    if p is None:
        WARN.append(f"{ctx}: projectile '{pname}' not found in mod files")
        return 0.0, "Damage_Default"
    return (num(first(p, "Projectile_Damage", projs)),
            (first(p, "Damage_Type", projs) or "Damage_Default").strip())

def hardpoint_dps(hp, hps, projs, ctx):
    pt = first(hp, "Fire_Projectile_Type", hps)
    if not pt:
        return 0.0, None
    dmg, dtype = proj_damage(pt, projs, ctx)
    pulses = max(num(first(hp, "Fire_Pulse_Count", hps), 1), 1)
    delay = num(first(hp, "Fire_Pulse_Delay_Seconds", hps))
    rmin = num(first(hp, "Fire_Min_Recharge_Seconds", hps), 1)
    rmax = num(first(hp, "Fire_Max_Recharge_Seconds", hps), rmin)
    cycle = (rmin + rmax) / 2 + pulses * delay
    return (dmg * pulses / cycle if cycle > 0 else 0.0), dtype

def unit_weapon_dps(u, units, projs):
    """Weapons defined directly on the unit (fighters, corvettes)."""
    types = split_list(first(u, "Projectile_Types", units))
    if not types:
        return 0.0, None
    pulses = max(num(first(u, "Projectile_Fire_Pulse_Count", units), 1), 1)
    delay = num(first(u, "Projectile_Fire_Pulse_Delay_Seconds", units))
    rech = num(first(u, "Projectile_Fire_Recharge_Seconds", units), 1)
    dmg, dtype = proj_damage(types[0], projs, u["name"])
    cycle = rech + pulses * delay
    return (dmg * pulses / cycle if cycle > 0 else 0.0), dtype

def unit_row(u, units, hps, projs):
    name = u["name"]
    hp_names = []
    for v in all_vals(u, "HardPoints", units):
        hp_names += split_list(v)
    hp_health = 0.0
    wlist = []  # (damage_type, raw_dps)
    for h in hp_names:
        hp = hps.get(h.lower())
        if hp is None:
            WARN.append(f"{name}: hardpoint '{h}' not found in mod files")
            continue
        hp_health += num(first(hp, "Health", hps))
        # Swap-weapons units (ROCKET_ATTACK) carry two loadouts; price the normal-mode one only.
        if (first(hp, "Fire_When_In_Normal_Attack_Mode", hps) or "yes").strip().lower() in ("no", "false"):
            continue
        d, dt = hardpoint_dps(hp, hps, projs, f"{name}/{h}")
        if d:
            wlist.append((dt, d))
    d, dt = unit_weapon_dps(u, units, projs)
    if d:
        wlist.append((dt, d))
    dps = sum(x for _, x in wlist)
    return dict(
        name=name, tag=u["tag"], src=u["src"],
        cls=(first(u, "Ship_Class", units) or "").lower(),
        cost=num(first(u, "Build_Cost_Credits", units)),
        mp_cost=num(first(u, "Tactical_Build_Cost_Multiplayer", units)),
        hull=num(first(u, "Tactical_Health", units)),
        shields=num(first(u, "Shield_Points", units)),
        shield_regen=num(first(u, "Shield_Refresh_Rate", units)),
        hp_health=hp_health, weapons=len(wlist), dps=dps, wlist=wlist,
        armor=(first(u, "Armor_Type", units) or "Armor_Default").strip(),
        shield_armor=(first(u, "Shield_Armor_Type", units) or "Shield_Default").strip(),
        pop=num(first(u, "Population_Value", units)),
        ai_power=num(first(u, "AI_Combat_Power", units)),
        spawn_start=parse_spawns(spawn_vals(u, "Starting_Spawned_Units_Tech_0", units)),
        spawn_reserve=parse_spawns(spawn_vals(u, "Reserve_Spawned_Units_Tech_0", units)),
    )

def spawn_vals(obj, key, objs):
    """Spawned squadrons ADD UP through Variant_Of_Existing_Type in the game (a child does not replace its parent's
    list), so collect them from every level. Carriers must derive from a fighter-free (*_No_Fighters) parent; warn if not."""
    out, levels, o, depth = [], [], obj, 0
    while o is not None and depth < 20:
        v = o["f"].get(key.lower())
        if v:
            out += v; levels.append(o["name"])
        parent = (o["f"].get("variant_of_existing_type") or [None])[0]
        o = objs.get(parent.strip().lower()) if parent else None
        depth += 1
    if len(levels) > 1:
        WARN.append(f"{obj['name']}: {key} defined on {' and '.join(levels)} - squadrons add up (double fighters); "
                    f"derive it from a *_No_Fighters parent")
    return out

def parse_spawns(vals):
    """['TIE_Fighter_Squadron, 3', ...] -> [('TIE_Fighter_Squadron', 3), ...]"""
    out = []
    for v in vals:
        parts = [p.strip() for p in v.split(",") if p.strip()]
        for i in range(0, len(parts) - 1, 2):
            out.append((parts[i], int(num(parts[i + 1], 0))))
    return out

def squadron_row(sq, units, hps, projs):
    members = []
    for line in all_vals(sq, "Squadron_Units", units):
        members += [m.strip() for m in line.split(",") if m.strip()]
    hull = shields = dps = 0.0
    wlist, armor, sarmor = [], "Armor_Fighter", "Shield_Fighter"
    for m in members:
        mu = units.get(m.lower())
        if mu is None:
            WARN.append(f"{sq['name']}: squadron member '{m}' not found in mod files")
            continue
        r = unit_row(mu, units, hps, projs)
        hull += r["hull"]; shields += r["shields"]; dps += r["dps"]
        wlist += r["wlist"]; armor, sarmor = r["armor"], r["shield_armor"]
    return dict(
        name=sq["name"], tag="Squadron", src=sq["src"], cls="squadron",
        cost=num(first(sq, "Build_Cost_Credits", units)),
        mp_cost=num(first(sq, "Tactical_Build_Cost_Multiplayer", units)),
        hull=hull, shields=shields, shield_regen=0, hp_health=0,
        weapons=len(members), dps=dps, wlist=wlist, armor=armor, shield_armor=sarmor,
        pop=num(first(sq, "Population_Value", units)),
        ai_power=num(first(sq, "AI_Combat_Power", units)), spawn_start=[], spawn_reserve=[],
    )

def collect(include_unpriced=False):
    """Return list of buildable combat-relevant rows (space)."""
    units, miss_u = load("GAMEOBJECTFILES.XML", None)
    hps, miss_h = load("HARDPOINTDATAFILES.XML", ("HardPoint",))
    projs = OrderedDict((k, v) for k, v in units.items() if v["tag"] == "Projectile")
    for m in miss_u + miss_h:
        WARN.append(f"index lists '{m}' but no such file in mod (vanilla MEG or broken path)")

    rows = []
    for u in units.values():
        if u["tag"] not in UNIT_TAGS:
            continue
        if u["tag"] == "Squadron":
            r = squadron_row(u, units, hps, projs)
        else:
            r = unit_row(u, units, hps, projs)
        r["unpriced"] = r["cost"] <= 0 and r["mp_cost"] <= 0
        if r["unpriced"] and not include_unpriced:
            continue  # not buildable: skip story/props/variants without cost
        r["carrier"] = bool(r["spawn_start"] or r["spawn_reserve"])
        if r["tag"] == "SpaceUnit" and r["cls"] == "fighter":
            continue  # counted via squadrons
        ehp = r["hull"] + r["shields"]
        cost = r["cost"] or r["mp_cost"] or float("inf")
        r["ehp"] = ehp
        r["ehp_per_1k"] = ehp / cost * 1000
        r["dps_per_1k"] = r["dps"] / cost * 1000
        r["value_per_1k"] = (ehp * r["dps"]) ** 0.5 / cost * 1000 if ehp and r["dps"] else 0
        rows.append(r)
    return rows

def main():
    rows = collect()
    cols = ["name", "tag", "cls", "cost", "mp_cost", "hull", "shields", "shield_regen",
            "hp_health", "weapons", "dps", "ehp", "ehp_per_1k", "dps_per_1k",
            "value_per_1k", "pop", "ai_power", "src"]
    if "--csv" in sys.argv:
        out = sys.argv[sys.argv.index("--csv") + 1]
        with open(out, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=cols)
            w.writeheader()
            for r in rows:
                w.writerow({k: (round(r[k], 2) if isinstance(r[k], float) else r[k]) for k in cols})
        print(f"wrote {len(rows)} rows -> {out}")
    else:
        print(f"{'name':42} {'class':10} {'cost':>6} {'hull':>6} {'shld':>6} {'dps':>7} {'eHP/1k':>7} {'DPS/1k':>7} {'val/1k':>7}")
        for r in sorted(rows, key=lambda r: (r["cls"], r["cost"])):
            print(f"{r['name'][:42]:42} {r['cls'][:10]:10} {r['cost']:6.0f} {r['hull']:6.0f} "
                  f"{r['shields']:6.0f} {r['dps']:7.1f} {r['ehp_per_1k']:7.0f} {r['dps_per_1k']:7.2f} {r['value_per_1k']:7.1f}")
    print(f"\n{len(WARN)} warnings", file=sys.stderr)
    for w in sorted(set(WARN)):
        print("  " + w, file=sys.stderr)

if __name__ == "__main__":
    main()
