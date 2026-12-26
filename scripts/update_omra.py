#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Vrax Voyage — vols pour la Omra (Djeddah, Médine) : l'aller-retour le moins cher par ville de départ.
Sortie : omra.json, lu par l'application L'Imam Virtuel."""
import json, datetime
from concurrent.futures import ThreadPoolExecutor
from vrax_api import TOKEN, fetch
from update_pairs import months, clean

DEPARTS = ["BRU", "PAR", "LYS", "MRS", "ALG", "ORN", "CZL", "CMN", "TUN"]
JOURS = (5, 40)        # durée de séjour acceptée


def main():
    if not TOKEN:
        raise SystemExit("❌ TRAVELPAYOUTS_TOKEN manquant.")
    vols = []
    with ThreadPoolExecutor(8) as pool:
        for o in DEPARTS:
            for d in ("JED", "MED"):
                jobs = [(o, d, m, False, mk) for m in months() for mk in (None, "fr")]
                rts = clean([x for p in pool.map(lambda j: fetch(*j), jobs) for x in p], o, d, True)
                rts = [x for x in rts if JOURS[0] <= x["gap"] <= JOURS[1]]
                print(f"  {o}→{d} : {len(rts)} aller-retour" + (f", dès {rts[0]['price']} €" if rts else ""))
                if rts:
                    x = rts[0]
                    vols.append({"o": o, "d": d, "price": x["price"], "depart": x["date"], "ret": x["ret"], "gap": x["gap"],
                                 "from": x["from"], "stops": max(x["stops"], x["ret_stops"]), "chg": bool(x["chg"] or x["ret_chg"]),
                                 "air": x["air"], "seen": x["seen"], "link": x["link"]})
    if not vols:
        raise SystemExit("❌ Aucun prix Omra reçu : on garde le fichier précédent.")
    with open("omra.json", "w", encoding="utf-8") as h:
        json.dump({"updated": datetime.date.today().isoformat(), "vols": vols}, h, ensure_ascii=False, indent=1)
    print(f"✅ {len(vols)} vols Omra")


if __name__ == "__main__":
    main()
