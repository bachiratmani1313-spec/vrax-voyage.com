#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Vrax Voyage — comparateur Aller + Retour (l'idée phare de Bachir).

Pour chaque ligne et chaque durée de séjour, on compare :
  A) DEUX allers simples (compagnies et aéroports différents autorisés)
  B) l'aller-retour classique le moins cher
et on affiche le gagnant. La saison avance toute seule (les prochains mois).

Sorties : pairs.json (page Aller + Retour) et compare.json (pages par ligne).
"""
import json, datetime
from concurrent.futures import ThreadPoolExecutor
from vrax_api import TOKEN, fetch, real_trip, is_fresh, seen_on, partner_link, live_link, CITY, AIRLINES

MONTHS_AHEAD = 6
MAX_PER_COMM = 8
# Durées de séjour comparées : (clé, jours mini, jours maxi)
STAYS = [("court", 4, 10), ("moyen", 11, 20), ("long", 21, 45)]
ORIGINS = [("BRU", "Bruxelles"), ("PAR", "Paris"), ("LYS", "Lyon"), ("MRS", "Marseille"),
           ("TLS", "Toulouse"), ("LIL", "Lille")]
# Autres lignes qui ont aussi leur page (voir build_pages.py)
AUTRES = {("PAR", "ALG"), ("PAR", "RAK"), ("MRS", "ALG")}
COMMUNITIES = {
    "maroc": {"label": "Maroc", "flag": "🇲🇦",
              "dests": [("NDR", "Nador"), ("TNG", "Tanger"), ("OUD", "Oujda"), ("CMN", "Casablanca"),
                        ("RAK", "Marrakech"), ("FEZ", "Fès"), ("AGA", "Agadir"), ("RBA", "Rabat")]},
    "algerie": {"label": "Algérie", "flag": "🇩🇿",
                "dests": [("ALG", "Alger"), ("ORN", "Oran"), ("CZL", "Constantine"), ("BJA", "Béjaïa")]},
    "tunisie": {"label": "Tunisie", "flag": "🇹🇳", "dests": [("TUN", "Tunis"), ("DJE", "Djerba")]},
    "omra": {"label": "Omra", "flag": "🕋", "dests": [("JED", "Djeddah"), ("MED", "Médine")]},
}
MOIS = ["", "janvier", "février", "mars", "avril", "mai", "juin",
        "juillet", "août", "septembre", "octobre", "novembre", "décembre"]


def months():
    t = datetime.date.today()
    return [f"{t.year + (t.month - 1 + i) // 12:04d}-{(t.month - 1 + i) % 12 + 1:02d}" for i in range(MONTHS_AHEAD)]


def fr_date(iso):
    return f"{int(iso[8:10])} {MOIS[int(iso[5:7])]}"


def clean(items, o, d, rt):
    """Billets exploitables, au format du site. Le moins cher par date (et aéroports)."""
    tomorrow = (datetime.date.today() + datetime.timedelta(days=1)).isoformat()
    best = {}
    for it in items:
        dep, ret = (it.get("departure_at") or "")[:10], (it.get("return_at") or "")[:10]
        try:
            price = round(float(it.get("price") or 0))
        except Exception:
            continue
        if price <= 0 or dep < tomorrow or (rt and ret <= dep) or not is_fresh(it.get("link")):
            continue
        t = real_trip(it, o, d, rt)
        code = it.get("airline") or ""
        x = {"price": price, "date": dep, "date_fr": fr_date(dep), "air": AIRLINES.get(code, code),
             "seen": seen_on(it.get("link")), "link": partner_link(it, o, d), **t}
        x["live"] = live_link(t["from"], dep, t["to"], ret if rt else "")
        if rt:
            x.update(ret=ret, ret_fr=fr_date(ret), gap=days(dep, ret))
        k = (dep, ret, t["from"], t["to"])
        if k not in best or price < best[k]["price"]:
            best[k] = x
    return sorted(best.values(), key=lambda x: x["price"])


def days(a, b):
    return (datetime.date.fromisoformat(b) - datetime.date.fromisoformat(a)).days


def compare(outs, rets, rts):
    """Pour chaque durée : meilleure paire de deux allers simples, et meilleur aller-retour."""
    res = {}
    for key, lo, hi in STAYS:
        pair = None
        for a in outs:
            for r in rets:
                tot = a["price"] + r["price"]
                if pair and tot >= pair["total"]:
                    break                                   # listes triées : inutile d'aller plus loin
                if lo <= days(a["date"], r["date"]) <= hi:
                    pair = {"aller": a, "retour": r, "total": tot, "gap": days(a["date"], r["date"])}
                    break
        rt = next((x for x in rts if lo <= x["gap"] <= hi), None)
        if pair or rt:
            res[key] = {"pair": pair, "rt": rt}
    return res


def collect(o, d, ms, pool):
    # Marché français en plus : les Belges et la diaspora cherchent aussi sur les sites .fr
    def get(a, b, one_way):
        jobs = [(a, b, m, one_way, mk) for m in ms for mk in (None, "fr")]
        return [x for part in pool.map(lambda j: fetch(*j), jobs) for x in part]
    return (clean(get(o, d, True), o, d, False), clean(get(d, o, True), d, o, False),
            clean(get(o, d, False), o, d, True))


def by_month(items):
    b = {}
    for x in items:
        b.setdefault(x["date"][:7], x)
    return b


def main():
    if not TOKEN:
        raise SystemExit("❌ TRAVELPAYOUTS_TOKEN manquant.")
    ms, today = months(), datetime.date.today().isoformat()
    result, routes, autres, total = {}, {}, {}, 0
    with ThreadPoolExecutor(8) as pool:
        for ck, comm in COMMUNITIES.items():
            pairs = []
            for d, city in comm["dests"]:
                for o, o_city in ORIGINS:
                    outs, rets, rts = collect(o, d, ms, pool)
                    cmp_ = compare(outs, rets, rts)
                    print(f"  {o}→{d} : {len(outs)} allers, {len(rets)} retours, {len(rts)} A/R")
                    if o == "BRU" or (o, d) in AUTRES:
                        ap = {}
                        for x in outs:
                            ap.setdefault(x["from"], x)
                        (routes if o == "BRU" else autres)[d if o == "BRU" else f"{o}-{d}"] = {"city": city, "comm": ck, "out": outs[:6], "ret": rets[:6], "rt": rts[:6],
                                     "stays": cmp_, "by_airport": ap, "out_m": by_month(outs),
                                     "ret_m": by_month(rets), "rt_m": by_month(rts),
                                     "airlines": sorted({x["air"] for x in outs + rets + rts if x["stops"] == 0 and x["air"]})}
                    cand = [(c["pair"], c["rt"]) for c in cmp_.values() if c["pair"]]
                    if cand:
                        p, rt = min(cand, key=lambda c: c[0]["total"])
                        if rts and rts[0]["price"] < p["total"]:
                            rt = rts[0]          # un A/R moins cher existe : on le dit toujours
                        a = p["aller"]
                        pairs.append({"o": a["from"], "o_city": CITY.get(a["from"], o_city), "d": d, "city": city,
                                      "aller": a, "retour": p["retour"], "total": p["total"], "gap": p["gap"],
                                      "month": a["date"][:7], "rt": rt,
                                      "save": max(0, rt["price"] - p["total"]) if rt else 0})
            # Belgique d'abord (la maison), puis les moins chers ; coup de cœur = la moins chère de Belgique
            pairs.sort(key=lambda p: (p["o"] not in ("BRU", "CRL"), p["total"]))
            be = [p for p in pairs if p["o"] in ("BRU", "CRL")]
            top = be + [p for p in pairs if p not in be][:max(4, MAX_PER_COMM - len(be))]
            if top:
                top[0]["hero"] = True
            total += len(top)
            result[ck] = {"label": comm["label"], "flag": comm["flag"], "pairs": top}
    if not total:
        raise SystemExit("❌ Aucun prix reçu : on garde les fichiers précédents.")
    for f, data in (("pairs.json", {"updated": today, "communities": result}),
                    ("compare.json", {"updated": today, "routes": routes, "autres": autres})):
        with open(f, "w", encoding="utf-8") as h:
            json.dump(data, h, ensure_ascii=False, indent=1)
    print(f"✅ {total} combinaisons, {len(routes)} lignes depuis la Belgique")


if __name__ == "__main__":
    main()
