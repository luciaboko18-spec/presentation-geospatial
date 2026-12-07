# -*- coding: utf-8 -*-
"""
Génération du squelette PowerPoint du projet SUHI Marseille.
Hypothèses : python-pptx installé ; polices standard (Calibri) disponibles
à l'affichage chez l'utilisatrice (sinon substitution automatique).
À vérifier/adapter : les textes marqués [À VÉRIFIER] et les emplacements
de figures, à remplacer par les cartes/issues des étapes E1-E10.
"""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn

# ---------------------------------------------------------------- palette
NAVY   = RGBColor(0x16, 0x32, 0x4F)   # bleu nuit (fond titres)
NAVY2  = RGBColor(0x1F, 0x4E, 0x79)   # bleu moyen
TERRA  = RGBColor(0xE2, 0x72, 0x5B)   # terracotta (accent)
SAND   = RGBColor(0xF5, 0xF1, 0xE8)   # sable (fond clair)
INK    = RGBColor(0x2B, 0x2B, 0x2B)   # texte principal
GREY   = RGBColor(0x8A, 0x8A, 0x8A)   # texte secondaire
TEAL   = RGBColor(0x2E, 0x86, 0xAB)   # accent secondaire
WHITE  = RGBColor(0xFF, 0xFF, 0xFF)

FONT = "Calibri"
SW, SH = Inches(13.333), Inches(7.5)   # 16:9

prs = Presentation()
prs.slide_width, prs.slide_height = SW, SH
BLANK = prs.slide_layouts[6]

# ---------------------------------------------------------------- helpers
def add_slide(bg=WHITE):
    s = prs.slides.add_slide(BLANK)
    r = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SW, SH)
    r.fill.solid(); r.fill.fore_color.rgb = bg; r.line.fill.background()
    r.shadow.inherit = False
    return s

def box(slide, x, y, w, h, fill=None, line=None, line_w=0.75, shape=MSO_SHAPE.RECTANGLE, dash=None):
    sp = slide.shapes.add_shape(shape, x, y, w, h)
    if fill is None: sp.fill.background()
    else: sp.fill.solid(); sp.fill.fore_color.rgb = fill
    if line is None: sp.line.fill.background()
    else:
        sp.line.color.rgb = line; sp.line.width = Pt(line_w)
        if dash:
            ln = sp.line._get_or_add_ln(); d = ln.makeelement(qn('a:prstDash'), {'val': dash}); ln.append(d)
    sp.shadow.inherit = False
    return sp

def txt(slide, x, y, w, h, runs, size=18, color=INK, bold=False, align=PP_ALIGN.LEFT,
        anchor=MSO_ANCHOR.TOP, italic=False, spacing=1.0, font=FONT):
    """runs : str OU liste de paragraphes ; chaque paragraphe = str ou liste de (texte, dict_style)."""
    tb = slide.shapes.add_textbox(x, y, w, h); tf = tb.text_frame
    tf.word_wrap = True; tf.vertical_anchor = anchor
    if isinstance(runs, str): runs = [runs]
    for i, para in enumerate(runs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align; p.line_spacing = spacing
        if isinstance(para, str): para = [(para, {})]
        for t, st in para:
            r = p.add_run(); r.text = t
            f = r.font
            f.name = st.get("font", font); f.size = Pt(st.get("size", size))
            f.bold = st.get("bold", bold); f.italic = st.get("italic", italic)
            f.color.rgb = st.get("color", color)
    return tb

def header(slide, title, tag=None, num=None):
    """Bandeau standard des diapos de contenu."""
    box(slide, 0, 0, SW, Inches(0.12), fill=TERRA)
    txt(slide, Inches(0.55), Inches(0.30), Inches(10.8), Inches(0.8), title,
        size=30, color=NAVY, bold=True)
    if tag:
        w = Inches(0.16 * len(tag) + 0.5)
        b = box(slide, SW - w - Inches(0.5), Inches(0.38), w, Inches(0.42),
                fill=NAVY2, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
        tf = b.text_frame; tf.word_wrap = False
        p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = tag; r.font.name = FONT; r.font.size = Pt(12)
        r.font.bold = True; r.font.color.rgb = WHITE
    if num is not None:
        txt(slide, SW - Inches(1.0), SH - Inches(0.45), Inches(0.6), Inches(0.3),
            str(num), size=12, color=GREY, align=PP_ALIGN.RIGHT)

def figure_slot(slide, x, y, w, h, label, step):
    ph = box(slide, x, y, w, h, fill=SAND, line=GREY, line_w=1.25,
             shape=MSO_SHAPE.ROUNDED_RECTANGLE, dash='dash')
    tf = ph.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = "EMPLACEMENT FIGURE"; r.font.name = FONT
    r.font.size = Pt(14); r.font.bold = True; r.font.color.rgb = NAVY2
    p2 = tf.add_paragraph(); p2.alignment = PP_ALIGN.CENTER
    r2 = p2.add_run(); r2.text = label; r2.font.name = FONT
    r2.font.size = Pt(12); r2.font.italic = True; r2.font.color.rgb = INK
    p3 = tf.add_paragraph(); p3.alignment = PP_ALIGN.CENTER
    r3 = p3.add_run(); r3.text = "→ étape " + step; r3.font.name = FONT
    r3.font.size = Pt(11); r3.font.color.rgb = TERRA; r3.font.bold = True

def bullets(slide, x, y, w, h, items, size=16, gap=6):
    tb = slide.shapes.add_textbox(x, y, w, h); tf = tb.text_frame; tf.word_wrap = True
    first = True
    for it in items:
        lvl, text = (it if isinstance(it, tuple) else (0, it))
        p = tf.paragraphs[0] if first else tf.add_paragraph(); first = False
        p.space_after = Pt(gap); p.line_spacing = 1.05
        mark = "•  " if lvl == 0 else "–  "
        r = p.add_run(); r.text = mark
        r.font.name = FONT; r.font.size = Pt(size if lvl == 0 else size - 2)
        r.font.color.rgb = TERRA if lvl == 0 else GREY; r.font.bold = True
        if isinstance(text, str): text = [(text, {})]
        for t, st in text:
            r2 = p.add_run(); r2.text = t
            f = r2.font
            f.name = FONT; f.size = Pt(st.get("size", size if lvl == 0 else size - 2))
            f.bold = st.get("bold", False); f.italic = st.get("italic", False)
            f.color.rgb = st.get("color", INK)
    return tb

def caption(slide, x, y, w, text):
    txt(slide, x, y, w, Inches(0.55), text, size=12, color=GREY, italic=True)

# ================================================================ D1 TITRE
s = add_slide(bg=NAVY)
box(s, 0, SH - Inches(0.55), SW, Inches(0.55), fill=TERRA)
txt(s, Inches(0.9), Inches(1.5), Inches(11.5), Inches(2.4),
    [[("Dynamique de l'îlot de chaleur urbain de surface (SUHI)", {"size": 40, "bold": True, "color": WHITE})],
     [("à Marseille (2003–2025)", {"size": 40, "bold": True, "color": TERRA})],
     [("Analyse multi-capteurs MODIS / VIIRS", {"size": 22, "color": SAND})]],
    spacing=1.1)
box(s, Inches(0.9), Inches(3.9), Inches(2.2), Inches(0.06), fill=TERRA)
txt(s, Inches(0.9), Inches(4.3), Inches(11), Inches(2.2),
    [[("Prénom NOM  ·  Mama NDIEYE  ·  Alice NOM", {"size": 18, "bold": True, "color": WHITE})],
     [("Master 2 Géomatique et Modélisation Spatiale — Aix-Marseille Université", {"size": 15, "color": SAND})],
     [("Advanced Remote Sensing and Spatial Modelling — 2025", {"size": 15, "color": SAND})]],
    spacing=1.2)
txt(s, Inches(0.9), Inches(6.6), Inches(11), Inches(0.5),
    "→ personnaliser les noms, l'année et le visuel de fond", size=11, color=GREY, italic=True)

# ================================================================ D2 PROBLEMATIQUE
s = add_slide(); header(s, "Contexte et problématique", num=2)
box(s, Inches(0.55), Inches(1.35), Inches(6.1), Inches(5.3), fill=SAND, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
txt(s, Inches(0.85), Inches(1.6), Inches(5.5), Inches(4.9),
    [[("Deux notions clés", {"size": 17, "bold": True, "color": NAVY2})],
     [("LST — température de surface :", {"bold": True, "color": INK, "size": 14})],
     [("température « de peau » du sol/bâti/végétation déduite du rayonnement infrarouge capté par le satellite. ≠ température de l'air sous abri.", {"size": 14})],
     [("SUHI — îlot de chaleur urbain de surface :", {"bold": True, "color": INK, "size": 14})],
     [("excès de LST du tissu urbain par rapport à une zone de référence rurale : une différence relative, donc dépendante du choix de la référence.", {"size": 14})]],
    spacing=1.1)
box(s, Inches(6.95), Inches(1.35), Inches(5.85), Inches(2.5), fill=NAVY2, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
txt(s, Inches(7.25), Inches(1.6), Inches(5.3), Inches(2.1),
    [[("Problématique", {"size": 16, "bold": True, "color": TERRA})],
     [("Comment l'intensité et la répartition spatiale du SUHI à Marseille ont-elles évolué entre 2003 et 2025, de jour et de nuit, selon les saisons — et quels facteurs (occupation du sol, morphologie, littoral) l'expliquent ?", {"size": 14, "color": WHITE})]],
    spacing=1.12)
bullets(s, Inches(6.95), Inches(4.15), Inches(5.9), Inches(2.6),
        [(0, [("Pourquoi Marseille ?", {"bold": True, "color": NAVY2})]),
         (0, "Ville littorale dense entre mer et reliefs"),
         (0, "Zones industrielles et portuaires au nord"),
         (0, "SUHI littoral encore peu étudié")], size=14)
txt(s, Inches(0.55), SH - Inches(0.5), Inches(9), Inches(0.4),
    "→ à l'oral : développer la problématique complète ; la diapo la synthétise seulement", size=11, color=GREY, italic=True)

# ================================================================ D3 ZONE D'ETUDE
s = add_slide(); header(s, "Zone d'étude : Marseille", tag="Étape E1", num=3)
figure_slot(s, Inches(0.55), Inches(1.45), Inches(7.2), Inches(4.9),
            "Carte de la zone d'étude : emprise urbaine, reliefs, littoral, étang de Berre, zones industrielles (Fos)", "E1 (QGIS)")
bullets(s, Inches(8.1), Inches(1.6), Inches(4.7), Inches(4.8),
        [(0, [("Une géographie qui contraint la méthode :", {"bold": True, "color": NAVY2})]),
         (0, "Mer : beaucoup plus froide → à masquer"),
         (0, "Reliefs encadrant la ville → gradient d'altitude"),
         (0, "Nord « rural » = industries et port → à exclure de la référence"),
         (0, "Ville étirée le long du littoral (pas symétrique)")], size=15)
caption(s, Inches(0.55), Inches(6.55), Inches(7.5),
        "Message : la géographie de Marseille dicte les choix méthodologiques (diapo 5).")

# ================================================================ D4 DONNEES
s = add_slide(); header(s, "Données", tag="Étape E2", num=4)
rows = [
    ("Capteur", "Période", "Résolution", "Heure de passage (locale)"),
    ("MODIS Terra", "2003 → 2025", "1 km", "~10h30 / 22h30  [À VÉRIFIER]"),
    ("MODIS Aqua", "2003 → 2025", "1 km", "~13h30 / 01h30  [À VÉRIFIER]"),
    ("VIIRS S-NPP", "2012 → 2025", "~750 m – 1 km  [À VÉRIFIER]", "~13h30 / 01h30  [À VÉRIFIER]"),
]
tbl = s.shapes.add_table(len(rows), 4, Inches(0.55), Inches(1.5), Inches(12.2), Inches(2.4)).table
tbl.columns[0].width = Inches(2.6); tbl.columns[1].width = Inches(2.6)
tbl.columns[2].width = Inches(3.2); tbl.columns[3].width = Inches(3.8)
for i, row in enumerate(rows):
    for j, val in enumerate(row):
        c = tbl.cell(i, j); c.text = val
        c.fill.solid()
        c.fill.fore_color.rgb = NAVY2 if i == 0 else (SAND if i % 2 == 0 else WHITE)
        for p in c.text_frame.paragraphs:
            p.alignment = PP_ALIGN.CENTER
            for r in p.runs:
                r.font.name = FONT; r.font.size = Pt(13)
                r.font.bold = (i == 0); r.font.color.rgb = WHITE if i == 0 else INK
txt(s, Inches(0.55), Inches(4.15), Inches(12), Inches(0.4),
    "Produits LST utilisés : IDs du catalogue Google Earth Engine — à vérifier avant figer.", size=13, color=TERRA, bold=True)
bullets(s, Inches(0.55), Inches(4.75), Inches(12.2), Inches(2.0),
        [(0, [("Données complémentaires :", {"bold": True, "color": NAVY2})]),
         (0, "BD TOPO IGN / OpenStreetMap : bâti, zones industrielles et portuaires"),
         (0, "INSEE (IRIS, Filosofi) : revenus, densité, âge   ·   MNT (reliefs)   ·   CO₂ spatialisé [source à vérifier]")], size=14)

# ================================================================ D5 METHODOLOGIE
s = add_slide(); header(s, "Méthodologie", tag="Étapes E2–E10", num=5)
steps = [("E2-E3", "Collecte GEE\nmasque QC\ncomposites"), ("E4", "Référence\nurbain / rural\n→ calcul SUHI"),
         ("E5", "Tendances\n2003–2025"), ("E6-E7", "Facteurs : bâti,\nlittoral, IRIS, CO₂"),
         ("E8-E9", "MODIS vs VIIRS\nvalidation"), ("E10", "Cartes + WebGIS")]
cw, ch, y0 = Inches(1.92), Inches(1.55), Inches(1.7)
x = Inches(0.55)
for i, (tag, label) in enumerate(steps):
    b = box(s, x, y0, cw, ch, fill=NAVY2 if i % 2 == 0 else TEAL, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    tf = b.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = tag; r.font.name = FONT; r.font.size = Pt(14)
    r.font.bold = True; r.font.color.rgb = TERRA
    p2 = tf.add_paragraph(); p2.alignment = PP_ALIGN.CENTER
    r2 = p2.add_run(); r2.text = label; r2.font.name = FONT; r2.font.size = Pt(11.5)
    r2.font.color.rgb = WHITE
    if i < len(steps) - 1:
        a = box(s, x + cw + Inches(0.015), y0 + ch / 2 - Inches(0.09), Inches(0.15), Inches(0.18),
                fill=TERRA, shape=MSO_SHAPE.ISOSCELES_TRIANGLE)
        a.rotation = 90
    x += cw + Inches(0.18)
box(s, Inches(0.55), Inches(3.75), Inches(12.2), Inches(2.6), fill=SAND, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
txt(s, Inches(0.85), Inches(3.95), Inches(11.6), Inches(2.3),
    [[("Choix clé : une référence rurale fixe dans le temps", {"size": 16, "bold": True, "color": NAVY2})],
     [("Urbain = densité de bâti > seuil (emprise 2003, constante)  ·  Rural = hors emprise, terres uniquement :", {"size": 14})],
     [("masque eau strict", {"size": 14, "bold": True, "color": TERRA}),
      (" (mer + étang) · ", {"size": 14}),
      ("exclusion industries/port", {"size": 14, "bold": True, "color": TERRA}),
      (" · altitudes comparables à la ville", {"size": 14})],
     [("Séries ainsi comparables entre 2003 et 2025 (le SUHI mesure alors le climat, pas l'expansion urbaine).", {"size": 14, "italic": True, "color": INK})],
     [("+ analyse de sensibilité : 2–3 définitions alternatives de la référence, comparées dans un tableau.", {"size": 14, "italic": True, "color": INK})]],
    spacing=1.15)

# ================================================================ D6 RESULTAT 1
s = add_slide(); header(s, "Résultats 1 : SUHI jour / nuit", tag="Étape E4", num=6)
figure_slot(s, Inches(0.55), Inches(1.45), Inches(6.0), Inches(4.6), "Carte LST / SUHI moyenne — JOUR (été, à remplir)", "E4 (GEE)")
figure_slot(s, Inches(6.8), Inches(1.45), Inches(6.0), Inches(4.6), "Carte LST / SUHI moyenne — NUIT (été, à remplir)", "E4 (GEE)")
caption(s, Inches(0.55), Inches(6.25), Inches(12.2),
        "À écrire après calcul — la littérature suggère souvent des patterns nocturnes plus nets : à vérifier sur Marseille.")

# ================================================================ D7 RESULTAT 2
s = add_slide(); header(s, "Résultats 2 : saisonnalité et tendance 2003–2025", tag="Étape E5", num=7)
figure_slot(s, Inches(0.55), Inches(1.45), Inches(7.4), Inches(4.6), "Courbe d'intensité SUHI par saison, jour et nuit, 2003 → 2025", "E5 (Python)")
bullets(s, Inches(8.3), Inches(1.7), Inches(4.5), Inches(4.4),
        [(0, "Le signal saisonnier est-il stable ?"),
         (0, "Tendance par pixel (régression, Mann-Kendall)"),
         (0, "Lecture prudente : météo de fond, brise de mer")], size=15)

# ================================================================ D8 RESULTAT 3
s = add_slide(); header(s, "Résultats 3 : MODIS vs VIIRS (2012–2025)", tag="Étape E8", num=8)
figure_slot(s, Inches(0.55), Inches(1.45), Inches(6.6), Inches(4.6), "Nuage de points MODIS vs VIIRS + droite 1:1", "E8 (Python)")
box(s, Inches(7.4), Inches(1.45), Inches(5.4), Inches(2.5), fill=SAND, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
txt(s, Inches(7.65), Inches(1.6), Inches(5.0), Inches(2.3),
    [[("Tableau comparatif (à remplir)", {"size": 15, "bold": True, "color": NAVY2})],
     [("Biais  ·  RMSE  ·  r", {"size": 14})],
     [("par saison, jour / nuit", {"size": 14, "color": GREY, "italic": True})],
     [("→ livrable 3 : tableau de validation T2", {"size": 13, "color": TERRA, "bold": True})]],
    spacing=1.2)
bullets(s, Inches(7.4), Inches(4.3), Inches(5.5), Inches(2.2),
        [(0, "Heures de passage proches le jour (Aqua ~ VIIRS)"),
         (0, "Nuit : 22h30 vs 01h30 → biais à quantifier"),
         (0, "= la diapo qui justifie l'option « profil continu »")], size=14)

# ================================================================ D9 RESULTAT 4
s = add_slide(); header(s, "Résultats 4 : facteurs explicatifs, inégalités, CO₂", tag="Étapes E6-E7", num=9)
figure_slot(s, Inches(0.55), Inches(1.45), Inches(6.3), Inches(4.6), "SUHI moyen par IRIS + variables socio-démographiques et CO₂", "E6-E7 (Python/QGIS)")
bullets(s, Inches(7.2), Inches(1.7), Inches(5.6), Inches(4.4),
        [(0, [("Variables :", {"bold": True, "color": NAVY2})]),
         (0, "Densité de bâti, distance à la mer, industries"),
         (0, "Revenu médian, part de personnes âgées (INSEE)"),
         (0, "Émissions de CO₂ spatialisées [source à vérifier]"),
         (0, [("Prudence obligatoire :", {"bold": True, "color": TERRA})]),
         (0, "Corrélation ≠ causalité"),
         (0, "À 1 km, pas d'attribution au niveau du quartier fin ou de l'individu")], size=14)

# ================================================================ D10 LIMITES
s = add_slide(); header(s, "Limites", num=10)
limits = [("LST ≠ température de l'air", "on mesure un îlot de chaleur de surface, pas la température ressentie"),
          ("Résolution ~1 km", "pixels mixtes en bordure d'agglomération"),
          ("Contexte littoral", "brise de mer et gradient maritime mêlés à l'effet urbain, surtout le jour"),
          ("Nuages résiduels", "même après masque QC → nombre d'observations valides documenté (tableau T1)"),
          ("Masque urbain fixe (2003)", "l'expansion urbaine postérieure n'est pas comptée dans le SUHI")]
y = Inches(1.5)
for i, (t, d) in enumerate(limits):
    c = box(s, Inches(0.55), y, Inches(0.55), Inches(0.55), fill=TERRA, shape=MSO_SHAPE.OVAL)
    tf = c.text_frame; p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = str(i + 1); r.font.name = FONT; r.font.size = Pt(16)
    r.font.bold = True; r.font.color.rgb = WHITE
    txt(s, Inches(1.35), y - Inches(0.02), Inches(11.4), Inches(0.6),
        [[(t + "  —  ", {"bold": True, "color": NAVY, "size": 16}), (d, {"size": 15, "color": INK})]])
    y += Inches(1.02)

# ================================================================ D11 WEBGIS
s = add_slide(); header(s, "Livrables : SIG et WebGIS interactif", tag="Étape E10", num=11)
figure_slot(s, Inches(0.55), Inches(1.45), Inches(7.4), Inches(4.6), "Capture d'écran du WebGIS : slider temporel, couches SUHI, popups IRIS", "E10 (Leaflet)")
bullets(s, Inches(8.3), Inches(1.7), Inches(4.6), Inches(4.4),
        [(0, [("Cinq livrables remis :", {"bold": True, "color": NAVY2})]),
         (0, "PowerPoint"),
         (0, "Workflow complet + codes (GEE, Python, QGIS)"),
         (0, "Tableaux de validation"),
         (0, "SIG complet (QGIS)"),
         (0, "WebGIS interactif")], size=15)

# ================================================================ D12 CONCLUSION
s = add_slide(bg=NAVY)
box(s, 0, SH - Inches(0.4), SW, Inches(0.4), fill=TERRA)
txt(s, Inches(0.9), Inches(0.8), Inches(11.5), Inches(0.9), "Conclusion et perspectives",
    size=34, bold=True, color=WHITE)
box(s, Inches(0.9), Inches(1.9), Inches(2.2), Inches(0.06), fill=TERRA)
txt(s, Inches(0.9), Inches(2.3), Inches(11.5), Inches(1.2),
    [[("→ Réponse en 3 points à la problématique", {"size": 18, "bold": True, "color": TERRA})],
     [("À rédiger une fois les résultats calculés (diapos 6–9).", {"size": 14, "color": SAND, "italic": True})]],
    spacing=1.2)
txt(s, Inches(0.9), Inches(3.9), Inches(11.5), Inches(2.6),
    [[("Perspectives", {"size": 18, "bold": True, "color": TERRA})],
     [("• LST à plus haute résolution (Landsat, Sentinel — à vérifier) pour descendre sous le kilomètre", {"size": 15, "color": WHITE})],
     [("• Relier LST et température de l'air (stations, ERA5-Land) pour approcher l'îlot ressenti", {"size": 15, "color": WHITE})],
     [("• Vulnérabilité : croiser SUHI et population sensible par IRIS", {"size": 15, "color": WHITE})]],
    spacing=1.3)

prs.save("/workspace/SUHI_Marseille_Trame.pptx")
print("OK — diapos générées :", len(prs.slides._sldIdLst))
