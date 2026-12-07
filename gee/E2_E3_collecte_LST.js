/******************************************************************************/
/* E2–E3 : COLLECTE ET PRÉTRAITEMENT DE LA LST — MARSEILLE (2003–2025)       */
/* Projet : SUHI Marseille — MODIS / VIIRS                                    */
/*                                                                            */
/* Objectif : partir des produits LST 8 jours, appliquer le contrôle qualité  */
/* et le masque eau, puis construire des composites mensuels et saisonniers,  */
/* de jour et de nuit, prêts pour le calcul du SUHI (étape E4).               */
/*                                                                            */
/* Utilisation : coller ce script dans https://code.earthengine.google.com    */
/* Règle : tout ce qui est marqué [À VÉRIFIER] doit être contrôlé dans la     */
/* fiche produit du catalogue GEE avant de fiabiliser les résultats.          */
/******************************************************************************/

/* ============================ 0. PARAMÈTRES ============================== */

// Zone d'étude provisoire : rectangle englobant Marseille et sa périphérie.
// [À VÉRIFIER / AJUSTER] : dessiner le vrai polygone à la main dans le Code
// Editor (outil de dessin) et remplacer, ou importer un shapefile de la
// commune / de la métropole (étape E1, BD TOPO).
var ROI = ee.Geometry.Rectangle([5.20, 43.10, 5.60, 43.45]);

var START = '2003-01-01';   // début de la série (MODIS : plein depuis 2000/2002)
var END   = '2025-12-31';   // fin de la série — [À VÉRIFIER] : dernière date disponible au moment du run

Map.centerObject(ROI, 9);
Map.addLayer(ROI, {color: 'red', fillColor: '00000000'}, 'Zone d\'étude (à ajuster)');

/* ==================== 1. E2 : CHARGEMENT DES COLLECTIONS ================= */

// MODIS Terra, produit 8 jours, 1 km, deux passages par jour (~10h30 / ~22h30
// locales — [À VÉRIFIER] heure exacte dans la fiche produit).
// [À VÉRIFIER] : la version 061 est la plus récente au moment de la rédaction ;
// contrôler dans le catalogue (chercher « MOD11A2 ») s'il en existe une plus récente.
var MOD11 = ee.ImageCollection('MODIS/061/MOD11A2')
    .filterBounds(ROI)
    .filterDate(START, END);

// MODIS Aqua, même produit, passages ~13h30 / ~01h30 locales [À VÉRIFIER].
// Intérêt pour ce projet : Aqua et VIIRS ont des heures de passage proches
// en journée → comparaison MODIS/VIIRS plus cohérente (étape E8).
var MYD11 = ee.ImageCollection('MODIS/061/MYD11A2')
    .filterBounds(ROI)
    .filterDate(START, END);

/* ================= 2. E3a : CONTRÔLE QUALITÉ (masque QC) ================= */

// Principe : chaque pixel MODIS vient avec une bande QC (Quality Control)
// où chaque groupe de bits décrit la qualité. Pour MOD11 :
//   bits 0–1 : qualité LST (00 = meilleure qualité, 01 = qualité autre,
//              10 = non déterminée, 11 = nuage)
//   bits 2–3 : qualité des données d'entrée, bits 4–5 : erreur d'émissivité,
//   bits 6–7 : erreur LST.  [À VÉRIFIER] : détail des bits dans le guide du
//   produit MOD11 (User Guide, C6.1).
//
// Choix retenu (prudent) : on garde uniquement bits 0–1 = 00.
// Alternative plus permissive (garde 00 et 01, retient plus de pixels mais
// moins sûrs) : remplacer .eq(0) par .lte(1). Tester les deux et comparer
// le nombre d'observations valides (tableau de validation T1).
function masqueQcModis(img, bandeQc) {
  var ok = img.select(bandeQc).bitwiseAnd(3).eq(0); // bits 0–1 == 00
  return img.updateMask(ok);
}

// Jour Terra
var lstJour = MOD11.map(function (img) {
  return masqueQcModis(img, 'QC_Day')
      // Facteur d'échelle 0.02 : la bande LST est stockée en entiers
      // (Kelvin × 50) ; il faut la multiplier pour obtenir des Kelvin.
      // [À VÉRIFIER] : facteur d'échelle dans la fiche produit MOD11A2.
      .select('LST_Day_1km').multiply(0.02);
});

// Nuit Terra
var lstNuit = MOD11.map(function (img) {
  return masqueQcModis(img, 'QC_Night')
      .select('LST_Night_1km').multiply(0.02);
});

// Jour Aqua (gardé séparé : utile pour la comparaison avec VIIRS en E8)
var lstJourAqua = MYD11.map(function (img) {
  return masqueQcModis(img, 'QC_Day')
      .select('LST_Day_1km').multiply(0.02);
});

/* ==================== 3. E3b : MASQUE EAU (obligatoire) ================== */

// La mer et l'étang de Berre sont beaucoup plus froids que la terre : sans
// masque, toute la référence « rurale » serait biaisée (cf. choix méthodo).
// Deux masques complémentaires :
//  a) JRC Global Surface Water : eau de surface intérieure (occurrence 0–100).
//     [À VÉRIFIER] : identifiant exact (JRC/GSW1_4/GlobalSurfaceWater) et seuil.
var gsw = ee.Image('JRC/GSW1_4/GlobalSurfaceWater');
var eauInterieure = gsw.select('occurrence').gt(80); // seuil à ajuster

//  b) La mer : SRTM attribue ~0 m à l'océan. On masque donc les pixels
//     d'altitude ≤ 0. [À VÉRIFIER] : sur le littoral, vérifier que les
//     quartiers bas de Marseille (port) ne sont pas masqués par erreur —
//     contrôler visuellement la couche sur la carte.
var dem = ee.Image('USGS/SRTMGL1_003'); // SRTM 30 m — [À VÉRIFIER] dans le catalogue
var mer = dem.lte(0);

var masqueEau = eauInterieure.or(mer);

Map.addLayer(masqueEau.selfMask(), {palette: ['2233dd']}, 'Masque eau (vérifier visuellement)');

// Application du masque eau à toutes les collections LST.
lstJour    = lstJour.map(function (img) { return img.updateMask(masqueEau.not()); });
lstNuit    = lstNuit.map(function (img) { return img.updateMask(masqueEau.not()); });
lstJourAqua = lstJourAqua.map(function (img) { return img.updateMask(masqueEau.not()); });

/* ============ 4. E3c : COMPOSITES MENSUELS PUIS SAISONNIERS ============== */

// Pourquoi moyenner : le SUHI varie avec la météo de fond (vent, brise de
// mer). Moyenner sur un mois ou une saison stabilise le signal — c'est le
// rôle de ces composites. Hypothèse : moyenne arithmétique des observations
// valides (après masque). Alternative : médiane (plus robuste aux valeurs
// extrêmes) — à tester en sensibilité.

// 4a. Composite mensuel : moyenne de tous les produits 8 jours du mois.
function compositeMensuel(collection) {
  var nbMois = ee.Date(END).difference(ee.Date(START), 'month').floor();
  var months = ee.List.sequence(0, nbMois);
  return ee.ImageCollection.fromImages(months.map(function (m) {
    var s = ee.Date(START).advance(m, 'month');
    var img = collection.filterDate(s, s.advance(1, 'month')).mean();
    // Hypothèse : un mois sans observation valide donne un image entièrement
    // masqué (pas d'erreur bloquante, mais le mois sera absent des stats).
    return img.set('system:time_start', s.millis())
              .set('periode', s.format('YYYY-MM'));
  }));
}

var mensuelJour = compositeMensuel(lstJour);
var mensuelNuit = compositeMensuel(lstNuit);

// 4b. Composites saisonniers (définitions météorologiques standard :
// hiver DJF, printemps MAM, été JJA, automne SON).
// Choix : moyenne de tous les produits 8 jours de la saison, toutes années
// confondues pour la « climatologie », ou année par année pour les tendances
// (E5). Ici : année par année, pour nourrir les séries temporelles.
function compositesSaisonniersAnnee(collection, annee) {
  var saisons = ee.Dictionary({
    'hiver':      [12, 2],   // déc. année-1 → févr. : hypothèse à documenter
    'printemps':  [3, 5],
    'ete':        [6, 8],
    'automne':    [9, 11]
  });
  var annees = ee.List([
    collection.filterDate(annee + '-12-01', annee + '-12-31'),
    collection.filter(ee.Filter.calendarRange(annee, annee, 'year'))
  ]);
  return collection
      .filter(ee.Filter.calendarRange(annee, annee, 'year'))
      .filter(ee.Filter.or(
          ee.Filter.calendarRange(6, 8, 'month'),
          ee.Filter.calendarRange(3, 5, 'month'),
          ee.Filter.calendarRange(9, 11, 'month')))
      .mean();
}

/* ============ 5. E3d : TABLEAU DE VALIDATION T1 (qualité des données) ==== */

// Nombre d'observations valides par pixel après masque QC + masque eau.
// Indispensable pour documenter la fiabilité spatiale (bord de mer souvent
// plus pauvre en observations à cause des nuages marins).
var nbValidJour = lstJour.count();
var nbValidNuit = lstNuit.count();

Map.addLayer(nbValidJour, {min: 0, max: 800, palette: ['ff0000', 'ffff00', '00ff00']},
    'T1 : nb obs valides (jour, produit 8j)');
// → À exporter et joindre au tableau T1 du rapport : Export.image.toDrive.

/* ================== 6. VIIRS (pour l'étape E8, à préparer) =============== */

// [À VÉRIFIER — IMPORTANT] : l'identifiant exact du produit VIIRS LST dans le
// catalogue GEE (chercher « VNP21 »). Le squelette ci-dessous suppose une
// collection 8 jours ; les noms de bandes et le facteur d'échelle diffèrent
// probablement de MODIS : les afficher d'abord avec print(...) et adapter.
var VIIRS_ID = 'NOAA/VIIRS/001/VNP21A2D'; // ⚠️ PLACEHOLDER — à vérifier absolument
try {
  var viirs = ee.ImageCollection(VIIRS_ID).filterBounds(ROI).filterDate('2012-01-01', END);
  print('VIIRS — première image :', viirs.first());
  print('VIIRS — noms de bandes :', viirs.first().bandNames()); // à adapter si erreur
} catch (e) {
  print('VIIRS : identifiant à corriger dans le catalogue GEE (chercher VNP21).');
}

/* ==================== 7. CONTROLES VISUELS ET EXPORTS ==================== */

// 7a. Contrôle visuel d'un composite d'été (palette thermique).
var ete2003 = lstJour.filterDate('2003-06-01', '2003-09-01').mean();
Map.addLayer(ete2003, {min: 290, max: 330, palette: ['000080', '00ffff', 'ffff00', 'ff0000']},
    'LST jour — été 2003 (K)');

// 7b. Série temporelle sur un point urbain (contrôle de cohérence de la série).
var pointUrbain = ee.Geometry.Point([5.38, 43.30]); // [À AJUSTER] : centre-ville de Marseille
var chart = ui.Chart.image.series(mensuelJour, pointUrbain, ee.Reducer.mean(), 1000);
print(chart);
// → Vérifier : continuité de la série, trous hivernaux possibles (nuages),
//   sauts éventuels si changement de version du produit MODIS.

// 7c. Exemple d'export vers Google Drive (un composite, à décliner).
Export.image.toDrive({
  image: ete2003,
  description: 'LST_jour_ete_2003',
  folder: 'suhi_marseille',
  region: ROI,
  scale: 1000,           // résolution native MODIS — [À VÉRIFIER] 1 km
  maxPixels: 1e13
});

/* ============================ A VÉRIFIER — RÉCAP ========================== */
// 1. IDs de collections : MOD11A2 / MYD11A2 (version 061), JRC GSW, SRTM.
// 2. Facteur d'échelle LST (0.02) et unités (Kelvin).
// 3. Lecture des bits QC (0–1) et du seuil retenu (prudent vs permissif).
// 4. Heures de passage locales (10h30/22h30, 13h30/01h30).
// 5. ID produit VIIRS + noms de bandes + facteur d'échelle + lecture du QF.
// 6. ROI exacte (E1) et point de contrôle urbain.
// 7. Seuil d'occurrence d'eau (80) et masque mer (altitude ≤ 0) sur le littoral.
/******************************************************************************/
