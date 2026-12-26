/* Page des résultats : propose l'autre aéroport (Charleroi / Zaventem, Beauvais / Paris) et le meilleur prix connu.
 * Constat du 26/12/2026 : une recherche « Bruxelles » rate souvent les billets de Charleroi (Nador : 146 € au lieu de 53 €). */
(function () {
  var AUTRE = { BRU: "CRL", CRL: "BRU", PAR: "BVA", CDG: "BVA", ORY: "BVA", BVA: "PAR" };
  var NOM = { BRU: ["Zaventem", "زافنتم"], CRL: ["Charleroi", "شارلروا"], PAR: ["Paris CDG et Orly", "باريس"], BVA: ["Beauvais", "بوفي"] };
  var MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"];
  var boite = document.getElementById("autre-aeroport"), prix = null, vu = "";
  if (!boite) return;
  function url(o, a, d, r, n) { return "/resultats.html?flightSearch=" + o + a + d + (r || "") + n; }
  function jj(iso) { return iso.slice(8, 10) + iso.slice(5, 7); }
  function dit(iso, ar) { return ar ? iso.slice(8, 10) + "/" + iso.slice(5, 7) : parseInt(iso.slice(8, 10), 10) + " " + MOIS[parseInt(iso.slice(5, 7), 10) - 1]; }
  function bouton(h, t, fort) { return '<a href="' + h + '" style="display:block;text-decoration:none;font-weight:700;font-size:16px;line-height:1.35;padding:14px 16px;border-radius:12px;margin-top:10px;' + (fort ? "background:#EE7B33;color:#14202E" : "background:#fff;color:#14202E;border:1px solid #cfd6de") + '">' + t + "</a>"; }
  function rendre(force) {
    var m = /[?&]flightSearch=([A-Z]{3})(\d{4})([A-Z]{3})(\d{4})?(\d{1,3})(?:&|$)/.exec(location.search);
    var ar = document.documentElement.getAttribute("lang") === "ar", cle = location.search + ar;
    if (!force && cle === vu) return; vu = cle;
    if (!m) { boite.innerHTML = ""; return; }
    var o = m[1], a = m[2], d = m[3], r = m[4] || "", n = m[5], h = "";
    var o2 = AUTRE[o], d2 = AUTRE[d];
    if (o2 && NOM[o2]) h += bouton(url(o2, a, d, r, n), ar ? "✈ قارن أيضًا انطلاقًا من " + NOM[o2][1] + "، نفس التواريخ" : "✈ Comparer aussi au départ de " + NOM[o2][0] + ", mêmes dates", true);
    if (d2 && NOM[d2]) h += bouton(url(o, a, d2, r, n), ar ? "✈ قارن أيضًا الوصول إلى " + NOM[d2][1] + "، نفس التواريخ" : "✈ Comparer aussi l'arrivée à " + NOM[d2][0] + ", mêmes dates", true);
    var l = prix && (o === "BRU" || o === "CRL") && prix.routes[d];
    var x = l && (r ? l.rt[0] : l.out[0]);
    if (x) {
      var u = url(x.from, jj(x.date), x.to, x.ret ? jj(x.ret) : "", n);
      if (location.search.indexOf(u.split("?")[1]) < 0)
        h += bouton(u, ar ? "💡 أرخص سعر رُصد هذه الأيام: <b>" + x.price + " €</b> (" + dit(x.date, 1) + (x.ret ? " - " + dit(x.ret, 1) : "") + "، " + (NOM[x.from] || [0, x.from])[1] + ")"
          : "💡 Dates flexibles ? Prix le plus bas vu ces jours-ci : <b>" + x.price + " €</b> (" + dit(x.date) + (x.ret ? " au " + dit(x.ret) : "") + ", " + (NOM[x.from] || [x.from])[0] + ")", false);
    }
    boite.innerHTML = h ? '<div style="background:#FBE7D4;border-radius:16px;padding:16px;margin:16px 0"><b style="font-size:16px;color:#14202E">' + (ar ? "قد يكون السعر أرخص بكثير من مطار آخر" : "Le prix peut être bien plus bas depuis l'autre aéroport") + "</b>" + h + "</div>" : "";
  }
  rendre(); setInterval(rendre, 1000);
  fetch("/compare.json").then(function (r) { return r.ok ? r.json() : null; }).then(function (j) { prix = j; rendre(true); }).catch(function () {});
})();
