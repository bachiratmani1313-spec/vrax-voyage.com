#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Vrax Voyage — moteur de bons plans.

1) Cible les PROCHAINS mois réels de voyage (fini le "tout septembre").
2) Garde un historique des prix (price_history.json) et détecte les PROMOS :
   un prix qui chute nettement sous sa moyenne récente est marqué promo=true
   et remonte en tête. C'est l'avantage de Vrax sur les comparateurs.

Token : secret GitHub TRAVELPAYOUTS_TOKEN — jamais exposé au public.
"""
import os, json, time, datetime, statistics, urllib.parse, urllib.request
from vrax_api import real_trip, is_fresh, seen_on, live_link, CITY

TOKEN    = os.environ.get("TRAVELPAYOUTS_TOKEN", "")
MARKER   = os.environ.get("TP_MARKER", "704469")   # identifiant partenaire (paie Bachir)
CURRENCY = "eur"

# --- Réglages que Bachir peut ajuster facilement ---
WINDOW_MONTHS   = 4      # nb de mois interrogés à partir d'aujourd'hui
ACTIVE_WINDOW   = 2      # mois "imminents" affichés en priorité (relevance)
PROMO_DROP      = 0.20   # baisse mini pour qu'un prix devienne une PROMO (20%)
PROMO_MIN_HIST  = 4      # nb mini de relevés avant de pouvoir crier "promo"
HIST_MAX        = 40     # longueur max de l'historique par route+mois
MAX_DEALS       = 16     # nb de cartes affichées sur le site (allers + retours)
HIST_FILE       = "price_history.json"

# (origine, destination, ville). Priorité : Belgique <-> Maghreb, Charleroi <-> Algérie.
ROUTES = [
    ("BRU", "RAK", "Marrakech"), ("BRU", "CMN", "Casablanca"), ("BRU", "NDR", "Nador"),
    ("BRU", "TNG", "Tanger"),    ("BRU", "FEZ", "Fès"),        ("BRU", "OUD", "Oujda"),
    ("BRU", "AGA", "Agadir"),    ("BRU", "RBA", "Rabat"),
    ("BRU", "ALG", "Alger"),     ("BRU", "ORN", "Oran"),       ("BRU", "TUN", "Tunis"),
    ("BRU", "DJE", "Djerba"),
    ("CRL", "ALG", "Alger"),     ("CRL", "CZL", "Constantine"),("CRL", "ORN", "Oran"),
    ("CRL", "BJA", "Béjaïa"),    ("CRL", "NDR", "Nador"),      ("CRL", "TNG", "Tanger"),
    ("CRL", "FEZ", "Fès"),       ("CRL", "OUD", "Oujda"),      ("CRL", "RAK", "Marrakech"),
]
_FR_ORIGINS = ["CDG", "ORY", "LYS", "MRS", "TLS", "LIL"]   # Paris, Lyon, Marseille, Toulouse, Lille
_MAGHREB = [
    ("RAK", "Marrakech"), ("CMN", "Casablanca"), ("NDR", "Nador"), ("TNG", "Tanger"),
    ("FEZ", "Fès"), ("OUD", "Oujda"), ("AGA", "Agadir"), ("ALG", "Alger"),
    ("ORN", "Oran"), ("CZL", "Constantine"), ("TUN", "Tunis"), ("DJE", "Djerba"),
]
for _o in _FR_ORIGINS:
    for _d, _city in _MAGHREB:
        ROUTES.append((_o, _d, _city))

# --- RETOURS (Maghreb -> Europe), ALLER SIMPLE — vague fin de vacances ---
_RETURN_EU = [
    ("BRU", "Bruxelles"), ("CRL", "Charleroi"), ("CDG", "Paris"),
    ("ORY", "Paris"),     ("LYS", "Lyon"),
]
REVERSE_ROUTES = []
_seen_rev = set()
for _mg, _mgcity in _MAGHREB:
    for _eu, _eucity in _RETURN_EU:
        if (_mg, _eu) in _seen_rev:
            continue
        _seen_rev.add((_mg, _eu))
        REVERSE_ROUTES.append((_mg, _eu, _eucity))

MOIS = ["", "Jan", "Fév", "Mar", "Avr", "Mai", "Juin", "Juil", "Aoû", "Sep", "Oct", "Nov", "Déc"]


def target_months():
    """Renvoie les prochains mois 'YYYY-MM' à partir d'aujourd'hui."""
    today = datetime.date.today()
    out, y, m = [], today.year, today.month
    for _ in range(WINDOW_MONTHS):
        out.append(f"{y:04d}-{m:02d}")
        m += 1
        if m > 12:
            m, y = 1, y + 1
    return out


def cheapest(origin, dest, month, one_way="false", prefer_direct=True):
    """Vol le moins cher pour un mois (departure_at = YYYY-MM).
    Si prefer_direct : on privilégie un vol SANS ESCALE quand il en existe un,
    et on ne retombe sur un vol avec escale que si aucun direct n'est dispo."""
    q = urllib.parse.urlencode({
        "origin": origin, "destination": dest, "currency": CURRENCY,
        "departure_at": month, "sorting": "price", "direct": "false",
        "limit": 30, "one_way": one_way, "token": TOKEN,
    })
    url = "https://api.travelpayouts.com/aviasales/v3/prices_for_dates?" + q
    try:
        req = urllib.request.Request(url, headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=25) as r:
            j = json.load(r)
        data = [x for x in (j.get("data") or []) if is_fresh(x.get("link"))]   # prix trop vieux : écartés
        if not data:
            return None
        data.sort(key=lambda x: x.get("price", 10**9))
        if prefer_direct:
            def _is_direct(x):
                out  = int(x.get("transfers", 0) or 0) == 0
                back = (one_way == "true") or int(x.get("return_transfers", 0) or 0) == 0
                return out and back
            directs = [x for x in data if _is_direct(x)]
            if directs:
                return directs[0]        # le moins cher SANS escale
        return data[0]                   # sinon, le moins cher tout court
    except Exception as e:
        print("  ⚠️", origin, dest, month, "→", e)
        return None


def aviasales_link(item, o, d):
    link = item.get("link") or ""
    url = ("https://www.aviasales.com" + link) if link else \
          ("https://www.aviasales.com/search/" + o + d)
    url += ("&" if "?" in url else "?") + "marker=" + MARKER
    return url


def mois_label(iso, suffix=" · A/R"):
    try:
        return MOIS[int(iso[5:7])] + suffix
    except Exception:
        return suffix.strip()


def load_history():
    try:
        with open(HIST_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def main():
    if not TOKEN:
        print("❌ TRAVELPAYOUTS_TOKEN manquant.")
        return

    months = target_months()
    active = set(months[:ACTIVE_WINDOW])      # mois imminents (affichés en priorité)
    today_iso = datetime.date.today().isoformat()
    history = load_history()
    candidates = []

    _JOBS = [(o, d, ville, "false", "aller",  True) for (o, d, ville) in ROUTES] + \
            [(o, d, ville, "true",  "retour", True) for (o, d, ville) in REVERSE_ROUTES]
    for o, d, ville, _ow, _dir, _pd in _JOBS:
        for month in months:
            item = cheapest(o, d, month, _ow, _pd)
            time.sleep(0.25)                  # on reste poli avec l'API
            if not item:
                continue
            try:
                price = round(float(item.get("price", 0)))
            except Exception:
                price = 0
            if price <= 0:
                continue

            key = f"{o}-{d}-{month}"
            hist = history.get(key, [])
            past = [h["p"] for h in hist][-14:]     # 14 derniers relevés

            promo, baseline, discount = False, None, 0
            if len(past) >= PROMO_MIN_HIST:
                baseline = round(statistics.median(past))
                if baseline > 0 and price <= baseline * (1 - PROMO_DROP):
                    promo = True
                    discount = round((baseline - price) / baseline * 100)

            # on enregistre le relevé du jour (1 par route+mois/jour)
            if not hist or hist[-1].get("date") != today_iso:
                hist.append({"date": today_iso, "p": price})
            else:
                hist[-1]["p"] = min(hist[-1]["p"], price)
            history[key] = hist[-HIST_MAX:]

            # Vrai trajet (l'API répond pour TOUTE la ville : « BRU » peut partir de Charleroi)
            _t = real_trip(item, o, d, _dir == "aller")
            _tr, _rt = _t["stops"], _t.get("ret_stops", 0)
            _esc = lambda n: str(n) + " escale" + ("s" if n > 1 else "")
            if not _tr and not _rt:
                _stops = "direct"
            elif _tr and _rt:
                _stops = _esc(max(_tr, _rt))
            elif _rt:
                _stops = _esc(_rt) + " au retour"
            else:
                _stops = _esc(_tr) + (" à l'aller" if _dir == "aller" else "")
            if _t["chg"] or _t.get("ret_chg"):
                _stops += " · changement d'aéroport"
            _suf = " · aller simple" if _dir == "retour" else " · A/R"
            _ville = ville if _dir == "aller" else CITY.get(_t["to"], ville)
            candidates.append({
                "o": _t["from"], "d": _t["to"], "city": _ville, "price": price,
                "depart": (item.get("departure_at") or "")[:10],
                "ret": (item.get("return_at") or "")[:10],
                "when": mois_label(item.get("departure_at") or "", _suf) + " · " + _stops,
                "link": aviasales_link(item, o, d),
                "month": month, "active": month in active,
                "promo": promo, "baseline": baseline, "discount": discount,
                "live": live_link(_t["from"], (item.get("departure_at") or "")[:10], _t["to"], (item.get("return_at") or "")[:10] if _dir == "aller" else ""),
                "dir": _dir, "stops": max(_tr, _rt), "seen": seen_on(item.get("link")),
            })
            tag = f" 🔥-{discount}%" if promo else ""
            print(f"  ✓ {o}→{d} {month} : {price}€{tag}")

    # un même billet trouvé via Bruxelles ET Charleroi (ou CDG et Orly) ne compte qu'une fois
    _u = {}
    for c in candidates:
        _u.setdefault((c["o"], c["d"], c["depart"], c["ret"], c["price"]), c)
    candidates = list(_u.values())

    def _mkey(x):
        return x["d"] if x.get("dir", "aller") == "aller" else x["o"]

    # promos par sens (les retours neufs n'en ont pas encore, c'est normal)
    promos_a = sorted([c for c in candidates if c["promo"] and c.get("dir", "aller") == "aller"],
                      key=lambda c: c["discount"], reverse=True)
    promos_r = sorted([c for c in candidates if c["promo"] and c.get("dir", "aller") == "retour"],
                      key=lambda c: c["discount"], reverse=True)

    # meilleurs prix, un par ville (dédoublonné côté Maghreb)
    def _best(pred):
        b = {}
        for x in sorted([c for c in candidates if not c["promo"] and pred(c)], key=lambda c: c["price"]):
            if _mkey(x) not in b:
                b[_mkey(x)] = x
        return list(b.values())
    norm_a = _best(lambda c: c.get("dir", "aller") == "aller" and c["active"]) \
             or _best(lambda c: c.get("dir", "aller") == "aller")
    norm_r = sorted(_best(lambda c: c.get("dir", "aller") == "retour"), key=lambda c: c["price"])

    # file d'attente par sens : promos d'abord, puis meilleurs prix (dédoublonnées)
    def _queue(pr, no):
        q, seen = [], set()
        for x in pr + no:
            sig = (x["o"], x["d"], x["dir"])      # une seule carte par ligne et par sens
            if sig in seen:
                continue
            seen.add(sig); q.append(x)
        return q
    q_a = _queue(promos_a, norm_a)
    q_r = _queue(promos_r, norm_r)

    # ENTRELACEMENT 1 aller / 1 retour -> les RETOURS sont toujours visibles
    seen, deals, i, j = set(), [], 0, 0
    while len(deals) < MAX_DEALS and (i < len(q_a) or j < len(q_r)):
        if i < len(q_a):
            x = q_a[i]; i += 1
            sig = (x["o"], x["d"], x["month"])
            if sig not in seen:
                seen.add(sig); deals.append(x)
        if len(deals) >= MAX_DEALS:
            break
        if j < len(q_r):
            x = q_r[j]; j += 1
            sig = (x["o"], x["d"], x["month"])
            if sig not in seen:
                seen.add(sig); deals.append(x)

    out = {"updated": today_iso, "deals": deals}
    with open("deals.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    with open(HIST_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)

    n_promo = sum(1 for d in deals if d["promo"])
    print(f"✅ {len(deals)} bons plans écrits ({n_promo} promo) dans deals.json")
    print(f"🗂️  historique : {len(history)} routes/mois suivis")


if __name__ == "__main__":
    main()
