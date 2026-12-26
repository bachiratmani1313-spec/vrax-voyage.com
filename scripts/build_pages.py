#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Vrax Voyage — pages EN FRANÇAIS, une par ligne au départ de Bruxelles/Charleroi.
Les prix sont écrits dans la page (Google peut les lire) et refaits à chaque passage du robot.
Met aussi à jour : la liste des lignes sur l'accueil et sitemap.xml.
"""
import json, os, re, glob, datetime, statistics
from html import escape as E

SITE = "https://vrax-voyage.com/"
SLUG = {"NDR": "nador", "TNG": "tanger", "OUD": "oujda", "CMN": "casablanca", "RAK": "marrakech", "FEZ": "fes",
        "AGA": "agadir", "RBA": "rabat", "ALG": "alger", "ORN": "oran", "CZL": "constantine", "BJA": "bejaia",
        "TUN": "tunis", "DJE": "djerba", "JED": "djeddah", "MED": "medine"}
ARABE = {"NDR": "bruxelles-nador.html", "TNG": "bruxelles-tanger.html", "RAK": "bruxelles-marrakech.html",
         "ALG": "bruxelles-alger.html", "TUN": "bruxelles-tunis.html"}
MOIS = ["", "janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
        "novembre", "décembre"]
STAY = {"court": "4 à 10 jours", "moyen": "11 à 20 jours", "long": "3 à 6 semaines"}
AIR = {"BRU": "Zaventem", "CRL": "Charleroi", "CDG": "Paris CDG", "ORY": "Orly", "BVA": "Beauvais", "MRS": "Marseille"}
# départ : nom, adresse, phrase d'accroche, aéroports (historique), « entre … et »
ORIG = {"BRU": ("Bruxelles", "bruxelles", "Départ de Zaventem ou de Charleroi.", ("BRU", "CRL"), "la Belgique"),
        "PAR": ("Paris", "paris", "Départ de Paris CDG, Orly ou Beauvais.", ("CDG", "ORY"), "Paris"),
        "MRS": ("Marseille", "marseille", "Départ de Marseille Provence.", ("MRS",), "Marseille")}
WA = "https://whatsapp.com/channel/0029Vb7Pp9x9Bb64TG0GCS2K"

CSS = """*{box-sizing:border-box;margin:0;padding:0}body{font-family:Inter,system-ui,sans-serif;background:#FAF7F2;color:#14202E;line-height:1.6}
.w{width:min(860px,92vw);margin:0 auto}a{color:#0f6f63}header{background:#0E1A2B;padding:14px 0}header .w{display:flex;justify-content:space-between;align-items:center;gap:14px}
header a{color:#fff;text-decoration:none;font-weight:700}header .l a{font-size:14px;font-weight:600;color:#cdd6e2;margin-left:16px}
.h{background:#0E1A2B;color:#fff;padding:34px 0 40px}h1{font-size:clamp(27px,6vw,42px);line-height:1.15;margin-bottom:12px}.h p{color:#c8d4e2;max-width:60ch}
.b{display:inline-block;background:#EE7B33;color:#14202E;font-weight:700;text-decoration:none;padding:13px 20px;border-radius:12px;margin-top:18px}
h2{font-size:23px;line-height:1.25;margin:38px 0 12px}p+p{margin-top:10px}.g{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:14px}
.c{background:#fff;border:1px solid #e3ded5;border-radius:16px;padding:18px}.c b.p{display:block;font-size:31px;line-height:1.2;color:#A8480C}.c span{font-size:14px;color:#4d5a68;display:block}
.c a{display:inline-block;margin-top:10px;font-weight:700}.win{border:2px solid #168A7C}.tag{display:inline-block!important;background:#168A7C;color:#fff!important;font-size:12px!important;font-weight:700;border-radius:99px;padding:2px 10px;margin-bottom:6px}
.t{overflow-x:auto;background:#fff;border:1px solid #e3ded5;border-radius:16px}table{border-collapse:collapse;width:100%}th,td{padding:11px 13px;text-align:left;border-bottom:1px solid #eee7dc;font-size:15px}th{font-size:13px;color:#4d5a68}tr:last-child td{border:0}
.n{font-size:14px;color:#4d5a68;margin-top:10px}.r a{display:inline-block;background:#fff;border:1px solid #e3ded5;border-radius:12px;padding:9px 14px;margin:0 6px 8px 0;text-decoration:none;font-weight:600}
footer{background:#0E1A2B;color:#b7c4d3;font-size:13.5px;padding:28px 0;margin-top:46px}footer a{color:#fff}"""


def fr(iso, year=False):
    return f"{int(iso[8:10])} {MOIS[int(iso[5:7])]}" + (f" {iso[:4]}" if year else "")


def mois(ym):
    return f"{MOIS[int(ym[5:7])]} {ym[:4]}"


def ap(c):
    return AIR.get(c, c)


def esc_txt(n, chg):
    t = "direct" if not n else f"{n} escale" + ("s" if n > 1 else "")
    return t + (", changement d'aéroport" if chg else "")


def go(link, txt):
    return f'<a href="{E(link)}" target="_blank" rel="nofollow sponsored noopener">{txt}</a>'


def seen(x):
    return f"prix vu le {fr(x['seen'])}" if x.get("seen") else "prix récent"


def card(title, x, line, win=False, tag=""):
    t = f'<span class="tag">{tag}</span>' if tag else ""
    return f'<div class="c{" win" if win else ""}">{t}<span>{title}</span><b class="p">{x["price"]} €</b>{line}<span>{seen(x)}</span>{go(x["link"], "Vérifier ce prix en direct →")}</div>'


def leg_line(x, sens):
    a, b = (ap(x["from"]), x["_c"]) if sens == "aller" else (x["_c"], ap(x["to"]))
    return f'<span>{fr(x["date"])} · {E(a)} → {E(b)}</span><span>{E(x["air"])} · {esc_txt(x["stops"], x["chg"])}</span>'


def rt_line(x):
    s = f'<span>{fr(x["date"])} → {fr(x["ret"])} ({x["gap"]} jours)</span><span>Départ {E(ap(x["from"]))}'
    if x["ret_to"] != x["from"]:
        s += f', retour à {E(ap(x["ret_to"]))}'
    return s + f' · {E(x["air"])}</span><span>Aller {esc_txt(x["stops"], x["chg"])} · retour {esc_txt(x["ret_stops"], x["ret_chg"])}</span>'


def trend(hist, d, oris=("BRU", "CRL")):
    """Prix aller-retour du moment comparé à nos propres relevés (price_history.json)."""
    today = datetime.date.today()
    out = []
    for i in range(1, 4):
        ym = f"{today.year + (today.month - 1 + i) // 12:04d}-{(today.month - 1 + i) % 12 + 1:02d}"
        h = {}
        for o in oris:
            for r in hist.get(f"{o}-{d}-{ym}", []):
                h[r["date"]] = min(r["p"], h.get(r["date"], 10**9))
        if len(h) >= 6:
            v = [h[k] for k in sorted(h)]
            last = max(h)
            if (today - datetime.date.fromisoformat(last)).days <= 3:
                out.append((ym, v[-1], round(statistics.median(v[:-1])), min(v), len(v)))
    return out


def page(d, r, hist, others, updated, o="BRU"):
    city = r["city"]
    ville, vs, depart, oris, pays = ORIG[o]
    slug = f"{vs}-{SLUG[d]}"
    arabe = ARABE.get(d) if o == "BRU" else f"{slug}.html"
    omra = r["comm"] == "omra"
    for k in ("out", "ret", "rt"):
        for x in r[k]:
            x["_c"] = city
    for s in r["stays"].values():
        if s["pair"]:
            s["pair"]["aller"]["_c"] = s["pair"]["retour"]["_c"] = city
    out, ret, rt = (r[k][0] if r[k] else None for k in ("out", "ret", "rt"))
    title = (f"Vol {ville} – {city} pas cher : dès {rt['price']} € aller-retour !" if rt else
             f"Vol {ville} – {city} pas cher : dès {out['price']} € l'aller !")
    lien_ar = (f'''<a href="/{arabe}" hreflang="ar" lang="ar" onclick="try{{localStorage.setItem(&#39;vraxLangChoix&#39;,&#39;ar&#39;)}}catch(e){{}}">العربية</a>''' if arabe else "")
    bits = []
    if out: bits.append(f"aller simple dès {out['price']} €")
    if ret: bits.append(f"retour dès {ret['price']} €")
    if rt: bits.append(f"aller-retour dès {rt['price']} €")
    desc = f"{'Bruxelles-Zaventem ou Charleroi' if o == 'BRU' else ville} vers {city} : {', '.join(bits)}. Deux allers simples ou un aller-retour ? On compare pour vous."
    H = [f"""<!DOCTYPE html>
<html lang="fr" dir="ltr">
<head>
<!-- Hello Travelpayouts -->
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{SITE}vol-{slug}.html">
<link rel="alternate" hreflang="fr" href="{SITE}vol-{slug}.html">"""]
    if arabe:
        H.append(f'<link rel="alternate" hreflang="ar" href="{SITE}{arabe}">')
    H.append(f"""<meta property="og:type" content="website"><meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{SITE}vol-{slug}.html">
<meta property="og:image" content="{SITE}images/vrax-og.jpg"><meta name="twitter:card" content="summary_large_image">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
<style>{CSS}</style>
<script>try{{if(!localStorage.getItem('vraxLangChoix'))localStorage.setItem('vraxLangChoix','fr')}}catch(e){{}}</script>
<script async src="https://tpembars.com/NDk5ODAy.js?t=499802"></script>
<script src="/rajab.js" defer></script>
</head>
<body>
<header><div class="w"><a href="/">✈ Vrax Voyage</a><div class="l"><a href="/paires-ete.html">Aller + Retour</a><a href="/guides.html">Guides</a>{lien_ar}</div></div></header>
<div class="h"><div class="w"><h1>Vol {ville} – {E(city)} pas cher !</h1>
<p>{depart} Nous relevons les prix chaque jour et nous comparons l'aller-retour classique avec deux allers simples. Mis à jour le {fr(updated, True)}.</p>
<a class="b" href="/#recherche">Chercher mes dates en direct</a></div></div>
<main class="w">""")
    H.append("<h2>Les prix les plus bas en ce moment</h2><div class=\"g\">")
    if out: H.append(card("Aller simple", out, leg_line(out, "aller")))
    if ret: H.append(card("Retour simple", ret, leg_line(ret, "retour")))
    if rt: H.append(card("Aller-retour", rt, rt_line(rt)))
    H.append('</div><p class="n">« À partir de », par adulte, souvent sans valise en soute. Ces prix ont été vus par des voyageurs ces derniers jours : ils peuvent avoir changé, vérifiez-les avant de réserver.</p>')

    if r["stays"]:
        H.append("<h2>Aller-retour ou deux allers simples ?</h2>")
        for k in ("court", "moyen", "long"):
            s = r["stays"].get(k)
            if not s: continue
            p, a = s["pair"], s["rt"]
            H.append(f'<p style="margin:18px 0 8px"><b>Séjour de {STAY[k]}</b></p><div class="g">')
            pw = bool(p and a and p["total"] < a["price"]); aw = bool(p and a and a["price"] < p["total"])
            if p:
                x, y = p["aller"], p["retour"]
                g = f'<span class="tag">{a["price"] - p["total"]} € de moins</span>' if pw else ""
                H.append(f'<div class="c{" win" if pw else ""}">{g}<span>Deux allers simples</span><b class="p">{p["total"]} €</b>'
                         f'<span>Aller {fr(x["date"])} : {x["price"]} €, {E(ap(x["from"]))}, {E(x["air"])}, {esc_txt(x["stops"], x["chg"])}</span>'
                         f'<span>Retour {fr(y["date"])} : {y["price"]} €, {E(ap(y["to"]))}, {E(y["air"])}, {esc_txt(y["stops"], y["chg"])}</span>'
                         f'{go(x["link"], "Voir l’aller →")} &nbsp; {go(y["link"], "Voir le retour →")}</div>')
            if a:
                H.append(card("Aller-retour classique", a, rt_line(a), aw, f'{p["total"] - a["price"]} € de moins' if aw else ""))
            H.append("</div>")
        H.append('<p class="n">Les dates ne sont pas les mêmes dans les deux cas : ce sont les moins chères pour cette durée. Attention, deux allers simples sont deux réservations séparées : si un vol est annulé, l\'autre billet n\'est pas remboursé.</p>')

    b = r["by_airport"]
    if "BRU" in b and "CRL" in b:
        x, y = b["BRU"], b["CRL"]
        c = "Charleroi" if y["price"] < x["price"] else "Zaventem"
        H.append("<h2>Zaventem ou Charleroi, lequel est le moins cher ?</h2>")
        verdict = (f"Pour l'instant, c'est <b>{c}</b>" if x["price"] != y["price"] else "Pour l'instant, les deux sont <b>au même prix</b>")
        H.append(f'<p>{verdict} : l\'aller simple commence à {x["price"]} € depuis Zaventem ({fr(x["date"])}, {E(x["air"])}) et à {y["price"]} € depuis Charleroi ({fr(y["date"])}, {E(y["air"])}). Ajoutez le trajet jusqu\'à l\'aéroport et le prix de la valise avant de choisir.</p>')

    ms = sorted(set(r["out_m"]) | set(r["ret_m"]) | set(r["rt_m"]))
    if ms:
        c = lambda t, m: f'{t[m]["price"]} € <span class="n">({fr(t[m]["date"])})</span>' if m in t else "–"
        H.append("<h2>Le mois le moins cher pour partir</h2><div class=\"t\"><table><tr><th>Mois</th><th>Aller</th><th>Retour</th><th>Aller-retour</th></tr>")
        H += [f'<tr><td>{mois(m).capitalize()}</td><td>{c(r["out_m"], m)}</td><td>{c(r["ret_m"], m)}</td><td>{c(r["rt_m"], m)}</td></tr>' for m in ms]
        H.append('</table></div><p class="n">La date entre parenthèses est le jour de départ. « – » : aucun prix récent trouvé pour ce mois.</p>')

    tr = trend(hist, d, oris)
    if tr:
        H.append("<h2>Est-ce le bon moment pour acheter ?</h2>")
        for ym, now, med, low, n in tr:
            e = "moins cher que d'habitude" if now < med * .9 else "plus cher que d'habitude" if now > med * 1.1 else "au niveau habituel"
            H.append(f"<p><b>{mois(ym).capitalize()}</b> : aller-retour à {now} €, {e} (prix habituel dans nos relevés : {med} €, plus bas vu : {low} €, sur {n} jours de relevés).</p>")

    if r["airlines"]:
        H.append(f"<h2>Qui vole en direct entre {pays} et {E(city)} ?</h2><p>Dans nos relevés récents : {E(', '.join(r['airlines']))}. La liste change selon la saison.</p>")
    if omra:
        H.append("<h2>Avant de réserver pour la Omra</h2><p>Vérifiez les conditions d'entrée et de visa en Arabie saoudite auprès des sites officiels avant d'acheter un billet non remboursable. Comparez aussi Djeddah et Médine : arriver dans une ville et repartir de l'autre peut éviter un trajet.</p>")
    H.append(f'<h2>Recevoir les bons prix</h2><p>Les meilleurs tarifs partent vite. <a href="{WA}" target="_blank" rel="noopener">Rejoignez la chaîne WhatsApp Les Pépites de Bachir</a>.</p>')
    H.append('<h2>Autres vols depuis Bruxelles</h2><div class="r">' + "".join(f'<a href="/vol-bruxelles-{SLUG[k]}.html">{E(c)}</a>' for k, c in others if o != "BRU" or k != d) + "</div>")
    H.append("""</main>
<footer><div class="w"><p>© 2026 Vrax Voyage. Les réservations se font chez nos partenaires. Nous pouvons recevoir une commission, sans surcoût pour vous.</p>
<p><a href="/">Accueil</a> · <a href="/guide-preparer-vol-maghreb.html">Préparer son vol</a> · <a href="/mentions-legales.html">Mentions légales</a> · <a href="/politique-confidentialite.html">Confidentialité</a></p></div></footer>
</body>
</html>
""")
    return "\n".join(H)


def between(html, name, new):
    a, b = f"<!-- {name}:DEBUT -->", f"<!-- {name}:FIN -->"
    if a not in html or b not in html:
        raise SystemExit(f"❌ repère {name} absent de index.html")
    return html[:html.index(a) + len(a)] + "\n" + new + "\n" + html[html.index(b):]


def main():
    data = json.load(open("compare.json", encoding="utf-8"))
    hist = json.load(open("price_history.json", encoding="utf-8"))
    R = {d: r for d, r in data["routes"].items() if d in SLUG and (r["out"] or r["rt"])}
    # une page déjà publiée dont les prix ont disparu : on la garde dans la liste, sans la réécrire
    have = [(d, r["city"]) for d, r in data["routes"].items() if d in R or os.path.exists(f"vol-bruxelles-{SLUG[d]}.html")]
    for d, r in R.items():
        with open(f"vol-bruxelles-{SLUG[d]}.html", "w", encoding="utf-8") as f:
            f.write(page(d, r, hist, have, data["updated"]))
    for cle, r in data.get("autres", {}).items():
        o, d = cle.split("-")
        if r["out"] or r["rt"]:
            with open(f"vol-{ORIG[o][1]}-{SLUG[d]}.html", "w", encoding="utf-8") as f:
                f.write(page(d, r, hist, have, data["updated"], o))
    # Accueil : liste des lignes, avec le prix du jour
    li = []
    for d, city in have:
        x = R.get(d)
        p = min([z[0]["price"] for z in (x["out"], x["rt"]) if z], default=None) if x else None
        li.append(f'      <a class="hb" href="/vol-bruxelles-{SLUG[d]}.html" hreflang="fr">Bruxelles → {E(city)}' + (f' <span style="color:#A8480C">dès {p} €</span>' if p else "") + "</a>")
    s = open("index.html", encoding="utf-8").read()
    open("index.html", "w", encoding="utf-8").write(between(s, "LIGNES", "\n".join(li)))
    # Plan du site : seulement des pages qui existent
    today = data["updated"]
    skip = {"go.html", "resultats.html"}
    urls = []
    for f in sorted(glob.glob("*.html")):
        if f in skip or f.startswith("google"): continue
        daily = f in ("index.html", "paires-ete.html") or f.startswith("vol-")
        urls.append(f"  <url><loc>{SITE}{'' if f == 'index.html' else f}</loc>" + (f"<lastmod>{today}</lastmod>" if daily else "") + "</url>")
    open("sitemap.xml", "w", encoding="utf-8").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>\n")
    print(f"✅ {len(R)} pages françaises, {len(urls)} adresses dans le plan du site")


if __name__ == "__main__":
    main()
