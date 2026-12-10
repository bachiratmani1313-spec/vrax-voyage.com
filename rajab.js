/* 🕊️ Rajab — « Retiens cette invocation » (10/12/2026, demande de Bachir).
 * Même bandeau que sur L'Imam Virtuel : tout en haut de chaque page, une invocation différente à chaque page.
 * S'affiche seulement pendant le mois de Rajab (calendrier Umm al-Qura du navigateur), puis disparaît seul.
 * Invocations : at-Tirmidhî 3451, Riyad as-Salihin 1489 et 1479 (Muslim), al-Bukhârî 6307 + une invocation personnelle. */
(function () {
  try {
    var m = new Intl.DateTimeFormat("en-u-ca-islamic-umalqura", { month: "numeric" }).format(new Date());
    if (parseInt(m, 10) !== 7) return;
  } catch (e) { return; }

  var D = [
    { ta: "عند رؤية الهلال (أول الشهر)", ra: "رواه الترمذي 3451 (حسن)", t: "En voyant le nouveau croissant (début du mois)", ar: "اللَّهُمَّ أَهْلِلْهُ عَلَيْنَا بِالْيُمْنِ وَالْإِيمَانِ، وَالسَّلَامَةِ وَالْإِسْلَامِ، رَبِّي وَرَبُّكَ اللَّهُ", ph: "Allâhumma ahlilhu 'alaynâ bil-yumni wal-îmân, was-salâmati wal-islâm, rabbî wa rabbuka-llâh.", s: "« Ô Allah, fais-le se lever sur nous avec le bonheur et la foi, la paix et l'islam. Mon Seigneur et ton Seigneur est Allah. »", r: "at-Tirmidhî n° 3451 (hasan)" },
    { ta: "للبركة حتى رمضان · دعاء عام", ra: "دعاء حسن يدعو به كثير من المسلمين في هذا الشهر.", t: "Pour la baraka jusqu'au Ramadan · Invocation personnelle", ar: "اللَّهُمَّ بَارِكْ لَنَا فِي رَجَبٍ وَشَعْبَانَ، وَبَلِّغْنَا رَمَضَانَ", ph: "Allâhumma bârik lanâ fî Rajabin wa Cha'bân, wa ballighnâ Ramadân.", s: "« Ô Allah, bénis pour nous Rajab et Cha'bane, et fais-nous atteindre le Ramadan. »", r: "Une belle demande que beaucoup de musulmans font en ce mois." },
    { ta: "لتثبيت الإيمان", ra: "رياض الصالحين 1489، رواه الترمذي (حسن)", t: "Pour affermir la foi", ar: "يَا مُقَلِّبَ الْقُلُوبِ، ثَبِّتْ قَلْبِي عَلَى دِينِكَ", ph: "Yâ Muqallib al-qulûb, thabbit qalbî 'alâ dînik.", s: "« Ô Toi qui fais tourner les cœurs, affermis mon cœur sur Ta religion. »", r: "Riyad as-Salihin n° 1489, at-Tirmidhî (hasan)" },
    { ta: "لتزكية النفس · من دعاء النبي ﷺ", ra: "رياض الصالحين 1479، رواه مسلم", t: "Pour purifier l'âme · Extrait d'une invocation du Prophète ﷺ", ar: "اللَّهُمَّ آتِ نَفْسِي تَقْوَاهَا، وَزَكِّهَا أَنْتَ خَيْرُ مَنْ زَكَّاهَا، أَنْتَ وَلِيُّهَا وَمَوْلَاهَا", ph: "Allâhumma âti nafsî taqwâhâ, wa zakkihâ, Anta khayru man zakkâhâ, Anta waliyyuhâ wa mawlâhâ.", s: "« Ô Allah, accorde à mon âme sa piété et purifie-la, Tu es le meilleur à la purifier, Tu es son Protecteur et son Maître. »", r: "Riyad as-Salihin n° 1479, rapporté par Muslim" },
    { ta: "للتوبة والاستغفار", ra: "صحيح البخاري 6307", t: "Pour se repentir (istighfâr)", ar: "أَسْتَغْفِرُ اللَّهَ وَأَتُوبُ إِلَيْهِ", ph: "Astaghfirullâha wa atûbu ilayh.", s: "« Je demande pardon à Allah et je me repens à Lui. »", r: "Sahîh al-Bukhârî n° 6307" }
  ];
  var OR = "#e8c56a";

  function rendre() {
    var n = 0;
    try { n = (parseInt(sessionStorage.getItem("rajab-n") || "-1", 10) + 1) % D.length; sessionStorage.setItem("rajab-n", String(n)); } catch (e) {}
    var d = D[n];
    var AR = (document.documentElement.lang || "").slice(0, 2) === "ar";
    var b = document.getElementById("bandeau-rajab");
    if (!b) {
      b = document.createElement("aside");
      b.id = "bandeau-rajab";
      b.setAttribute("aria-label", "Rajab");
      b.dir = AR ? "rtl" : "ltr";
      b.style.cssText = "background:linear-gradient(160deg,#0b2a1d,#092C24);border-bottom:2px solid " + OR + ";padding:10px 14px;color:#f5f0de;font-family:Inter,system-ui,sans-serif;position:relative;z-index:60";
      document.body.insertBefore(b, document.body.firstChild);
    }
    b.dir = AR ? "rtl" : "ltr";
    b.innerHTML = AR ?
      '<div style="max-width:760px;margin:0 auto;text-align:right">' +
      '<div style="font-size:13px;font-weight:800;color:' + OR + '">🕊️ نحن في رجب، شهر من الأشهر الحرم · احفظ هذا الدعاء وقُله في سجودك</div>' +
      '<div style="font-size:12px;color:#bfcfc6;margin-top:2px">' + d.ta + '</div>' +
      '<div lang="ar" style="font-family:Amiri,\'Scheherazade New\',serif;font-size:20px;line-height:1.8;color:#fff">' + d.ar + '</div>' +
      '<div style="font-size:11.5px;color:#bfcfc6">📚 ' + d.ra + '</div>' +
      '<a href="https://limamvirtuel.com/sakina" target="_blank" rel="noopener" style="display:inline-block;margin-top:6px;color:' + OR + ';font-size:13px;font-weight:800;text-decoration:underline">🤲 أدعية أخرى في تطبيق الإمام الافتراضي ←</a>' +
      '</div>'
    :
      '<div style="max-width:760px;margin:0 auto">' +
      '<div style="font-size:12.5px;font-weight:800;color:' + OR + '">🕊️ Nous sommes en Rajab, un mois sacré · Retiens cette invocation, dis-la dans ton sujûd</div>' +
      '<div style="font-size:12px;color:#bfcfc6;margin-top:2px">' + d.t + '</div>' +
      '<div dir="rtl" lang="ar" style="font-family:Amiri,\'Scheherazade New\',serif;font-size:19px;line-height:1.8;text-align:right;color:#fff">' + d.ar + '</div>' +
      '<div style="font-size:13px;font-style:italic;color:#e8dfc2">' + d.ph + '</div>' +
      '<details style="margin-top:4px;font-size:13px"><summary style="cursor:pointer;color:' + OR + ';font-weight:700">Sens et source</summary>' +
      '<div style="margin-top:4px;line-height:1.5">' + d.s + '</div><div style="font-size:11.5px;color:#bfcfc6;margin-top:3px">📚 ' + d.r + '</div></details>' +
      '<a href="https://limamvirtuel.com/sakina" target="_blank" rel="noopener" style="display:inline-block;margin-top:6px;color:' + OR + ';font-size:12.5px;font-weight:800;text-decoration:underline">🤲 D\'autres invocations sur L\'Imam Virtuel →</a>' +
      '</div>';
  }

  function demarrer() {
    rendre();
    // sites à une seule page (L'Écho du Matin) : nouvelle invocation à chaque changement de page
    var chemin = location.pathname;
    setInterval(function () { if (location.pathname !== chemin) { chemin = location.pathname; rendre(); } }, 800);
  }
  if (document.body) demarrer(); else document.addEventListener("DOMContentLoaded", demarrer);
})();
