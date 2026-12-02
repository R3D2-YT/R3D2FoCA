#!/usr/bin/env python3
"""Propose costs so every space unit has a consistent value-per-credit within its class.

    value      = sqrt(effective_eHP * effective_DPS)
    cost       = class_rate * value              (class_rate = median cost/value of the class today)

effective_DPS : raw DPS of each weapon x its Damage_To_Armor_Mod against a reference target mix
effective_eHP : (hull + shields) / average damage multiplier the unit takes from a reference attacker mix
Shields are absorbed first: vs. a target, multiplier = (S+H) / (S/m_shield + H/m_hull).

Usage (from DATA/XML):  python3 tools/balance_report.py [--csv out.csv]
Report only - nothing is written to the game XML.
"""
import collections, csv, json, os, re, statistics, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_stats as us

# ---- tunables ----------------------------------------------------------------
TARGET_MIX = {"squadron": 0.25, "corvette": 0.15, "frigate": 0.35, "capital": 0.25}
CLASSES = ["squadron", "corvette", "frigate", "capital", "super"]
EXCLUDE = re.compile(r"^(Promote_|New_Fleet_Initiative|Research_Dummy|Tier_.*Shipyard)|_OLD$|Cinematic", re.I)
# Credits per value point. Size premium: bigger hulls pay more per point to offset
# concentrated firepower. Set a class to None to fall back to its current median.
# Super-class ships are priced by hand.
CLASS_RATES = {"squadron": 3.5, "corvette": 5.0, "frigate": 6.0, "capital": 7.0}
# Carrier hangars are priced at the squadrons' own formula price (not the carrier's class rate).
# Starting squadrons count in full; reserves are discounted (they only matter in long fights
# and launch one at a time on Spawned_Squadron_Delay_Seconds).
STARTING_WEIGHT = 1.0
RESERVE_WEIGHT = 0.25   # confirmed by user 2026-11-30
# Multiplayer price = GC price x this ratio. Frozen from the pre-rework XML medians so
# re-running after costs are written doesn't drift. Revisit when MP pricing is reworked.
MP_RATIO = {"squadron": 1.4667, "corvette": 2.0606, "frigate": 1.0, "capital": 1.0}
# Units priced by hand: their worth is strategic, not combat (e.g. Interdictors block retreat
# and pull fleets out of hyperspace). The formula reports them but never proposes a price.
MANUAL_PRICE = re.compile(r"Interdictor", re.I)
# The reference mix (what damage types attackers use, and how each damage type fares against the
# fleet) is frozen in tools/reference_mix.json so adding a new design doesn't reprice every other
# unit. Regenerate deliberately with:  python3 tools/balance_report.py --refreeze
REFERENCE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reference_mix.json")
REFREEZE_EXCLUDE = re.compile(r"$^")   # designs to leave out of the pool when refreezing
ROUND_TO = 5
TOLERANCE = 0.10  # deviations within +/-10% are reported as OK
# -----------------------------------------------------------------------------

def armor_table():
    t = us.strip_comments(open(us.ci_path("GAMECONSTANTS.XML"), errors="replace").read())
    tbl = {}
    for d, a, v in re.findall(r"<Damage_To_Armor_Mod>\s*([^,<]+),\s*([^,<]+),\s*([^<]+)</", t):
        tbl[(d.strip(), a.strip())] = float(v)
    return tbl

def mult(tbl, dtype, armor, sarmor, hull, shields):
    mh = tbl.get((dtype, armor), 1.0)
    ms = tbl.get((dtype, sarmor), 1.0)
    if hull + shields <= 0:
        return mh
    t = (shields / ms if ms else float("inf")) + (hull / mh if mh else float("inf"))
    return (hull + shields) / t if t else 0.0

def compute():
    tbl = armor_table()
    everything = us.collect(include_unpriced=True)
    by_name = {r["name"].lower(): r for r in everything}
    rows = [r for r in everything
            if not r["unpriced"] and r["cls"] in CLASSES and not EXCLUDE.search(r["name"])]

    frozen = None
    if os.path.exists(REFERENCE_FILE) and "--refreeze" not in sys.argv:
        frozen = json.load(open(REFERENCE_FILE))
    if frozen:
        atk = collections.Counter(frozen["attacker_mix"])
        vs_cache = dict(frozen["vs_mix"])
        def vs_mix(dtype):
            if dtype not in vs_cache:
                raise SystemExit(f"damage type {dtype} not in {REFERENCE_FILE}; run with --refreeze")
            return vs_cache[dtype]
    else:
        # Representative pool per class: one entry per distinct design (defences + weapons), so
        # faction variants that only change affiliation/hangar never shift the reference mix,
        # and the result doesn't depend on file load order.
        pool = collections.defaultdict(dict)
        for r in rows:
            if REFREEZE_EXCLUDE.search(r["name"]):
                continue
            weapons = tuple(sorted((dt, round(d, 3)) for dt, d in r["wlist"]))
            pool[r["cls"]].setdefault((r["armor"], r["shield_armor"], r["hull"], r["shields"], weapons), r)
        # Attacker damage-type mix: DPS-weighted within class, then class-weighted.
        atk = collections.Counter()
        for c, w in TARGET_MIX.items():
            dist = collections.Counter()
            for r in pool[c].values():
                for dt, d in r["wlist"]:
                    dist[dt] += d
            tot = sum(dist.values()) or 1
            for dt, d in dist.items():
                atk[dt] += w * d / tot

        vs_cache = {}
        def vs_mix(dtype):
            if dtype not in vs_cache:
                v = 0.0
                for c, w in TARGET_MIX.items():
                    ts = list(pool[c].values())
                    v += w * statistics.mean(
                        mult(tbl, dtype, t["armor"], t["shield_armor"], t["hull"], t["shields"]) for t in ts)
                vs_cache[dtype] = v
            return vs_cache[dtype]
        all_types = {dt for r in everything for dt, _ in r["wlist"]} | set(atk)
        for dt in all_types:
            vs_mix(dt)
        if "--refreeze" in sys.argv or not os.path.exists(REFERENCE_FILE):
            json.dump({"attacker_mix": dict(atk), "vs_mix": vs_cache}, open(REFERENCE_FILE, "w"), indent=1, sort_keys=True)
            print(f"froze reference mix -> {REFERENCE_FILE}", file=sys.stderr)

    for r in everything:
        r["edps"] = sum(d * vs_mix(dt) for dt, d in r["wlist"])
        inc = sum(w * mult(tbl, dt, r["armor"], r["shield_armor"], r["hull"], r["shields"])
                  for dt, w in atk.items())
        r["eehp"] = (r["hull"] + r["shields"]) / inc if inc else 0.0
        r["value"] = (r["edps"] * r["eehp"]) ** 0.5

    # Class rate: CLASS_RATES if set, else median credits per value point today.
    # MP rate keeps each class's current MP/GC price ratio.
    rates, mp_rates, cur_rates = {}, {}, {}
    for c in CLASSES:
        g = [r for r in rows if r["cls"] == c and r["value"] > 0 and not r["carrier"]]
        g_unique = list({(r["cost"], round(r["value"], 3)): r for r in g if r["cost"] > 0}.values())
        if g_unique:
            cur_rates[c] = statistics.median(r["cost"] / r["value"] for r in g_unique)
        rate = CLASS_RATES.get(c) or cur_rates.get(c)
        if rate is None:
            continue
        rates[c] = rate
        if c in MP_RATIO:
            mp_rates[c] = rate * MP_RATIO[c]

    def formula_price(u):
        rate = rates.get(u["cls"])
        if u["cls"] in ("fighter", "bomber"):
            rate = rates.get("squadron")
        return rate * u["value"] if rate else None

    unknown_spawns = set()
    def hangar_price(r):
        total = 0.0
        for lst, w in ((r["spawn_start"], STARTING_WEIGHT), (r["spawn_reserve"], RESERVE_WEIGHT)):
            for name, n in lst:
                u = by_name.get(name.lower())
                p = formula_price(u) if u else None
                if p is None:
                    unknown_spawns.add(f"{r['name']} -> {name}")
                    continue
                total += w * n * p
        return total

    rnd = lambda x: int(round(x / ROUND_TO) * ROUND_TO)
    for r in rows:
        r["note"] = ""
        r["hull_price"] = formula_price(r) if r["cls"] in rates else None
        r["hangar_price"] = hangar_price(r) if r["carrier"] else 0.0
        if r["hull_price"] is None:
            r["new_cost"] = r["new_mp"] = r["dev"] = None
            r["note"] = "price manually (no class rate)"
            continue
        if MANUAL_PRICE.search(r["name"]):
            r["new_cost"] = r["new_mp"] = r["dev"] = None
            r["note"] = "priced manually (strategic value)"
            continue
        if r["value"] <= 0 and not r["carrier"]:
            r["new_cost"] = r["new_mp"] = r["dev"] = None
            r["note"] = "no weapons - support, price manually"
            continue
        r["new_cost"] = rnd(r["hull_price"] + r["hangar_price"])
        mp_ratio = mp_rates[r["cls"]] / rates[r["cls"]] if r["cls"] in mp_rates else None
        r["new_mp"] = rnd(r["new_cost"] * mp_ratio) if mp_ratio and r["mp_cost"] else None
        r["dev"] = (r["cost"] / r["new_cost"] - 1) if r["cost"] and r["new_cost"] else None
        if r["carrier"]:
            r["note"] = f"hull {rnd(r['hull_price'])} + hangar {rnd(r['hangar_price'])}"
            if r["value"] <= 0:
                r["note"] += " (unarmed hull: durability unpriced)"
        if r["cost"] == 0:
            r["note"] = (r["note"] + "; " if r["note"] else "") + "hero/unbuildable (cost 0)"

    return rows, rates, mp_rates, cur_rates, atk, unknown_spawns

def main():
    rows, rates, mp_rates, cur_rates, atk, unknown_spawns = compute()
    # ---- output ----
    print("Class rates (credits per value point):  " +
          "  ".join(f"{c}={rates[c]:.1f} (now {cur_rates.get(c, 0):.1f})" for c in CLASSES if c in rates))
    print("MP rates:  " + "  ".join(f"{c}={v:.1f}" for c, v in mp_rates.items()))
    print("Attacker damage mix: " + ", ".join(f"{k.replace('Damage_','')} {v:.0%}"
                                              for k, v in atk.most_common(6)))
    print(f"Hangar: starting x{STARTING_WEIGHT}, reserve x{RESERVE_WEIGHT} at squadron formula prices")
    for u in sorted(unknown_spawns):
        print(f"  ! spawn not loaded, hangar priced without it: {u}")
    print()
    hdr = f"{'unit':38} {'class':8} {'eHP':>7} {'eDPS':>7} {'value':>7} {'cost':>6} {'proposed':>8} {'dev':>6}  note"
    for c in CLASSES:
        g = sorted((r for r in rows if r["cls"] == c), key=lambda r: -(abs(r["dev"]) if r["dev"] is not None else -1))
        if not g:
            continue
        print(f"== {c.upper()} ==\n{hdr}")
        for r in g:
            dev = f"{r['dev']:+.0%}" if r["dev"] is not None else "  -"
            flag = " " if r["dev"] is None or abs(r["dev"]) <= TOLERANCE else ("▲" if r["dev"] > 0 else "▼")
            nc = r["new_cost"] if r["new_cost"] is not None else "-"
            print(f"{r['name'][:38]:38} {c:8} {r['eehp']:7.0f} {r['edps']:7.1f} {r['value']:7.0f} "
                  f"{r['cost']:6.0f} {str(nc):>8} {dev:>6}{flag} {r['note']}")
        print()

    if "--csv" in sys.argv:
        out = sys.argv[sys.argv.index("--csv") + 1]
        cols = ["name", "cls", "src", "hull", "shields", "armor", "shield_armor", "dps", "edps",
                "eehp", "value", "hull_price", "hangar_price", "cost", "new_cost", "mp_cost", "new_mp", "dev", "note"]
        with open(out, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            for r in rows:
                w.writerow({k: (round(r[k], 3) if isinstance(r[k], float) else r[k]) for k in cols})
        print(f"wrote {len(rows)} rows -> {out}")

if __name__ == "__main__":
    main()
