# -*- coding: utf-8 -*-
"""Vrax Voyage — outils communs aux robots de prix (lecture API + lecture du vrai trajet)."""
import os, re, json, time, threading, datetime, urllib.parse, urllib.request, urllib.error

TOKEN    = os.environ.get("TRAVELPAYOUTS_TOKEN", "")
MARKER   = os.environ.get("TP_MARKER", "704469")
MAX_AGE  = 5          # jours : un prix vu il y a plus longtemps n'est plus affiché
RATE     = 7.0        # appels par seconde maximum, tous fils confondus
API      = "https://api.travelpayouts.com/aviasales/v3/prices_for_dates?"

AIRPORTS = {"BRU": "Bruxelles-Zaventem", "CRL": "Charleroi", "CDG": "Paris CDG", "ORY": "Paris Orly",
            "BVA": "Paris Beauvais", "LYS": "Lyon", "MRS": "Marseille", "TLS": "Toulouse", "LIL": "Lille"}
CITY = {"BRU": "Bruxelles", "CRL": "Charleroi", "CDG": "Paris", "ORY": "Paris", "BVA": "Paris",
        "LYS": "Lyon", "MRS": "Marseille", "TLS": "Toulouse", "LIL": "Lille"}
AIRLINES = {"FR": "Ryanair", "TB": "TUI fly", "3O": "Air Arabia Maroc", "AT": "Royal Air Maroc",
            "SN": "Brussels Airlines", "HV": "Transavia", "TO": "Transavia France", "VY": "Vueling",
            "AH": "Air Algérie", "TU": "Tunisair", "BJ": "Nouvelair", "AF": "Air France", "U2": "easyJet",
            "EC": "easyJet", "LH": "Lufthansa", "IB": "Iberia", "TP": "TAP Air Portugal", "SV": "Saudia",
            "TK": "Turkish Airlines", "PC": "Pegasus", "MS": "EgyptAir", "W6": "Wizz Air", "W4": "Wizz Air",
            "BY": "TUI", "XQ": "SunExpress", "RJ": "Royal Jordanian", "QR": "Qatar Airways",
            "EK": "Emirates", "EY": "Etihad", "ME": "MEA", "XY": "flynas", "KL": "KLM", "UX": "Air Europa",
            "A3": "Aegean", "AZ": "ITA Airways", "V7": "Volotea", "5O": "ASL Airlines", "LX": "SWISS",
            "OS": "Austrian", "VF": "AJet", "NT": "Binter", "BA": "British Airways", "SF": "Tassili Airlines"}

_lock, _next = threading.Lock(), [0.0]


def _wait():
    with _lock:
        now = time.monotonic()
        t = max(now, _next[0])
        _next[0] = t + 1.0 / RATE
    if t > now:
        time.sleep(t - now)


def fetch(origin, dest, month, one_way, market=None, limit=100):
    p = {"origin": origin, "destination": dest, "currency": "eur", "departure_at": month,
         "sorting": "price", "direct": "false", "limit": limit,
         "one_way": "true" if one_way else "false", "token": TOKEN}
    if market:
        p["market"] = market
    for essai in range(3):
        _wait()
        try:
            req = urllib.request.Request(API + urllib.parse.urlencode(p), headers={"Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.load(r).get("data") or []
        except urllib.error.HTTPError as e:
            if e.code != 429:
                print("  ⚠️", origin, dest, month, "HTTP", e.code)
                return []
            time.sleep(8 * (essai + 1))
        except Exception as e:
            print("  ⚠️", origin, dest, month, type(e).__name__)
            time.sleep(1)
    return []


def legs(link):
    """Vrai trajet lu dans le lien : [['CRL','NDR'], ['NDR','CRL']] (aller, puis retour)."""
    m = re.search(r"[?&]t=([^_&]+)", link or "")
    if not m:
        return []
    return [re.findall("...", c) for c in re.findall(r"(?<=\d)((?:[A-Z]{3}){2,})", m.group(1))]


def seen_on(link):
    """Date à laquelle ce prix a été vu par un voyageur."""
    m = re.search(r"search_date=(\d{2})(\d{2})(\d{4})", link or "")
    try:
        return datetime.date(int(m.group(3)), int(m.group(2)), int(m.group(1))).isoformat()
    except Exception:
        return ""


def is_fresh(link, today=None):
    s = seen_on(link)
    if not s:
        return True       # date inconnue : l'API ne renvoie que des recherches récentes
    return ((today or datetime.date.today()) - datetime.date.fromisoformat(s)).days <= MAX_AGE


def partner_link(item, o, d):
    link = item.get("link") or ""
    url = "https://www.aviasales.com" + (link or ("/search/" + o + d))
    return url + ("&" if "?" in url else "?") + "marker=" + MARKER


def live_link(o, dep, d, ret=""):
    """Recherche en direct sur Vrax, au bon aéroport et aux bonnes dates (le code partenaire est dans le module)."""
    j = lambda iso: iso[8:10] + iso[5:7]
    return f"/resultats.html?flightSearch={o}{j(dep)}{d}{j(ret) if ret else ''}1"


def real_trip(item, o, d, round_trip):
    """Aéroports réels, escales et changements d'aéroport, aller et retour."""
    L = legs(item.get("link"))
    out = L[0] if L else [item.get("origin_airport") or o, item.get("destination_airport") or d]
    s1 = int(item.get("transfers") or 0)
    t = {"from": out[0], "to": out[-1], "stops": s1, "chg": len(out) > s1 + 2}
    if round_trip:
        s2 = int(item.get("return_transfers") or 0)
        ret = L[1] if len(L) > 1 else []
        t.update(ret_stops=s2, ret_to=ret[-1] if ret else t["from"], ret_chg=bool(ret) and len(ret) > s2 + 2)
    return t
