# -*- coding: utf-8 -*-
# Copyright (c) 2026 SCTG Development - Ronan Le Meillat
# SPDX-License-Identifier: MIT
"""
EN: FreeCAD 26.3 assembly generator for Bartec GUB / GUBW enclosures (datasheet 413607).
FR: Générateur d'assemblage FreeCAD 26.3 des boîtiers Bartec GUB / GUBW (datasheet 413607).

EN: See README.md for the concept and the usage.
FR: Voir README.md (en anglais) pour le concept et l'utilisation.
"""
import math
import os
import sys

import FreeCAD as App
import Part  # noqa: F401
import Spreadsheet  # noqa: F401

# EN: Importing Part and Spreadsheet registers their object types in FreeCAD.
# FR: L'import de Part et Spreadsheet enregistre leurs types d'objets dans FreeCAD.
V = App.Vector

# ===========================================================================
# EN: 0. Language and colours
# FR: 0. Langue et couleurs
# ===========================================================================
# EN: "en", "fr", or None to follow the FreeCAD interface language.
# FR: "en", "fr", ou None pour suivre la langue de l'interface FreeCAD.
LANG = None

# EN: sRGB screen approximations of the RAL shades (the first one is the default).
# FR: Approximations sRGB à l'écran des teintes RAL (la première est la couleur par défaut).
COLORS = {
    "RAL 2004": "#E25303",  # EN: pure orange   / FR: orangé pur
    "RAL 7047": "#D0D0D0",  # EN: telegrey 4    / FR: telegris 4
    "RAL 5012": "#0089B6",  # EN: light blue    / FR: bleu clair
}


def detect_language():
    """EN: Return "fr" for a French FreeCAD, "en" otherwise.
    FR: Renvoie "fr" si FreeCAD est en français, "en" sinon."""
    # EN: Read the language chosen in the FreeCAD preferences.
    # FR: Lit la langue choisie dans les préférences FreeCAD.
    pref = App.ParamGet("User parameter:BaseApp/Preferences/General").GetString("Language")
    return "fr" if pref.lower().startswith("fr") else "en"


def tr(english, french):
    """EN: Pick the text matching the active language (both versions stay side by side).
    FR: Choisit le texte selon la langue active (les deux versions restent côte à côte)."""
    return french if (LANG or detect_language()) == "fr" else english


def say(text):
    """EN: Console output that survives an ASCII-only terminal.
    FR: Affichage console qui supporte un terminal limité à l'ASCII."""
    try:
        print(text, flush=True)
    except UnicodeEncodeError:
        print(text.encode("ascii", "replace").decode(), flush=True)


# ===========================================================================
# EN: 1. Datasheet values (never edited: they are the reference)
# FR: 1. Valeurs de la datasheet (non modifiées : elles font foi)
# ===========================================================================
# EN: ref, A, B, C, D, E, F, G, H, I, L, M, N, plate X, plate Y, mass (kg), drawing detail
# FR: réf, A, B, C, D, E, F, G, H, I, L, M, N, platine X, platine Y, masse (kg), vue de détail
DATA = [
    ("GUB00", 135, 135, 110, 96, 150, 110, 7, 116, 50, 110, 110, None, 90, 90, 2.00, "C"),
    ("GUB0", 173, 170, 141.5, 125, 190, 145, 9, 142, 75, 142, 145, None, 110, 110, 4.00, "E"),
    ("GUB1", 200, 200, 153, 133, 225, 170, 9, 178, 86, 172, 172, None, 150, 150, 5.00, "E"),
    ("GUB03", 280, 305, 228, 202, 270, 308, 13, 275, 133, 248, 270, None, 200, 220, 13.50, "A"),
    ("GUB23", 310, 270, 174, 153, 235, 335, 12, 244, 100, 243, 283, None, 180, 180, 9.80, "A"),
    ("GUB4", 420, 420, 281, 230, 380, 460, 14, 410, 147, 384, 384, None, 280, 280, 31.70, "A"),
    ("GUB5", 600, 600, 379, 313, 545, 640, 14, 580, 208, 550, 550, None, 490, 490, 105.60, "A"),
    ("GUBW1", 200, 200, 153, 133, 170, 225, 9, 178, 86, 172, 172, 90, 150, 150, 5.10, "F"),
    ("GUBW03", 280, 305, 233, 202, 270, 308, 13, 275, 133, 248, 270, 195, 200, 220, 14.20, "B"),
    ("GUBW23", 310, 270, 174, 153, 235, 335, 12, 244, 100, 243, 283, 150, 180, 180, 10.30, "B"),
    ("GUBW4", 420, 420, 281, 230, 380, 460, 14, 410, 147, 384, 384, 230, 280, 280, 30.00, "B"),
]
REFS = [row[0] for row in DATA]

# EN: Window diameter N assumed for GUB models (GUBW twin when it exists, else a ratio).
# FR: Diamètre N de hublot supposé pour les GUB (jumeau GUBW s'il existe, sinon proportion).
N_ESTIMATE = {"GUB00": 60, "GUB0": 80, "GUB1": 90, "GUB03": 195, "GUB23": 150, "GUB4": 230, "GUB5": 320}

# EN: Number of cover ribs seen on each detail view.
# FR: Nombre de nervures du couvercle relevé sur chaque vue de détail.
RIBS = {"A": 6, "B": 8, "C": 4, "E": 6, "F": 6}

# EN: Lug layout: 0 = four side lugs, 1 = diagonal top-right/bottom-left, 2 = top-left/bottom-right.
# FR: Pattes : 0 = quatre latérales, 1 = diagonale haut-droit/bas-gauche, 2 = haut-gauche/bas-droit.
LUGS = {"A": 0, "B": 0, "C": 2, "E": 1, "F": 1}

# ===========================================================================
# EN: 2. Global parameters (not given by the datasheet, estimated from the pictures)
# FR: 2. Paramètres globaux (absents de la datasheet, estimés d'après les images)
# ===========================================================================
# EN: (alias, default value, English description, French description)
# FR: (alias, valeur par défaut, description anglaise, description française)
PARAMS = [
    ("g_pitch", 3.0, "ISO metric thread pitch (mm)", "Pas du filetage ISO métrique (mm)"),
    ("g_clearance", 0.3, "Diametral thread clearance (mm)", "Jeu diamétral du filetage (mm)"),
    ("g_rho_alu", 2.70, "Cast aluminium density (g/cm3)", "Masse volumique fonte d'aluminium (g/cm3)"),
    ("g_rho_glass", 2.50, "Glass density (g/cm3)", "Masse volumique verre (g/cm3)"),
    ("g_rho_plate", 7.85, "Mounting plate density, galvanised steel", "Masse volumique platine, acier galvanisé"),
    ("g_k_corner", 1.5, "Outer corner radius / wall", "Rayon d'angle extérieur / épaisseur"),
    ("g_k_front", 1.2, "Front face edge radius / wall", "Rayon des arêtes de façade / épaisseur"),
    ("g_k_lug_width", 2.4, "Lug width / G", "Largeur de patte / G"),
    ("g_k_lug_thk", 1.1, "Lug thickness / wall", "Épaisseur de patte / paroi"),
    ("g_standoff", 6.0, "Plate standoff height (mm)", "Hauteur des bossages de platine (mm)"),
    ("g_plate_thk", 2.0, "Mounting plate thickness (mm)", "Épaisseur de platine (mm)"),
    ("g_k_rib_h", 0.25, "Rib height / (C-D), kept in 3..10 mm", "Saillie des nervures / (C-D), 3 à 10 mm"),
    ("g_k_rib_w", 0.04, "Rib width / H", "Largeur des nervures / H"),
    ("g_k_rib_l", 0.09, "Rib radial length / H", "Longueur radiale des nervures / H"),
    ("g_k_glass_thk", 0.085, "Glass thickness / N (min 8 mm)", "Épaisseur de vitre / N (mini 8 mm)"),
    ("g_k_glass_lap", 0.05, "Glass overlap / N (min 6 mm)", "Recouvrement de vitre / N (mini 6 mm)"),
    ("g_ring_thk", 4.0, "Retaining ring thickness (mm)", "Épaisseur de la bague de maintien (mm)"),
    ("g_k_edge", 0.08, "Solid cover: edge radius / H", "Couvercle plein : rayon de bord / H"),
    ("g_k_sag", 0.045, "Solid cover: dome sag / H", "Couvercle plein : flèche du bombé / H"),
    ("g_k_edge_win", 0.09, "Window cover: edge radius / H", "Couvercle à hublot : rayon de bord / H"),
    ("g_k_sag_win", 0.02, "Window cover: dome sag / H", "Couvercle à hublot : flèche du bombé / H"),
    ("g_fix_gubw1", 1, "1 = swap back the GUBW1 E/F values; 0 = raw",
     "1 = corrige l'inversion E/F du GUBW1 ; 0 = brut"),
]

# EN: Columns of the model table: (English title, French title, alias of the active row, estimated?)
# FR: Colonnes de la table des modèles : (titre anglais, titre français, alias, estimée ?)
COLS = [
    ("Code", "Code", "p_ref", False), ("A", "A", "p_A", False), ("B", "B", "p_B", False),
    ("C", "C", "p_C", False), ("D", "D", "p_D", False), ("E", "E", "p_E", False),
    ("F", "F", "p_F", False), ("G dia.", "Ø G", "p_G", False), ("H", "H", "p_H", False),
    ("I", "I", "p_I", False), ("L", "L", "p_L", False), ("M", "M", "p_M", False),
    ("N dia.", "Ø N", "p_N", False), ("Plate X", "Platine X", "p_PX", False),
    ("Plate Y", "Platine Y", "p_PY", False), ("Mass kg", "Masse kg", "p_mass", False),
    ("Detail", "Détail", "p_detail", False), ("Wall t", "Épaisseur t", "p_t", True),
    ("Ribs", "Nervures", "p_ribs", True), ("Lug layout", "Type pattes", "p_lugs", True),
    ("Corner radius", "Rayon angle", "p_corner", True), ("Lug width", "Larg. patte", "p_lw", True),
    ("Lug thick.", "Ép. patte", "p_lt", True), ("Rib height", "Saillie nerv.", "p_rh", True),
    ("Rib width", "Larg. nerv.", "p_rw", True), ("Rib length", "Long. nerv.", "p_rl", True),
    ("Glass thick.", "Ép. vitre", "p_gt", True), ("Glass overlap", "Recouvr. vitre", "p_gl", True),
    ("Plate radius", "Rayon platine", "p_pr", True), ("Edge radius", "Rayon bord", "p_er", True),
    ("Dome sag", "Flèche", "p_sag", True), ("Edge radius win.", "Rayon bord hublot", "p_erw", True),
    ("Dome sag win.", "Flèche hublot", "p_sagw", True), ("Front radius", "Rayon façade", "p_fr", True), ("Window", "Hublot série", "p_w", False),
]
# EN: Column holding the calibrated wall thickness.
# FR: Colonne qui contient l'épaisseur calée.
WALL_COLUMN = [c[2] for c in COLS].index("p_t")


def col(index):
    """EN: Spreadsheet column name from a 0-based index (0 -> A, 26 -> AA).
    FR: Nom de colonne du tableur à partir d'un indice (0 -> A, 26 -> AA)."""
    # EN: Base-26 conversion without a zero digit, as in any spreadsheet.
    # FR: Conversion en base 26 sans zéro, comme dans tout tableur.
    name = ""
    index += 1
    while index:
        index, rest = divmod(index - 1, 26)
        name = chr(65 + rest) + name
    return name


# ===========================================================================
# EN: 3. Configuration object and spreadsheets (the parametric table)
# FR: 3. Objet de configuration et feuilles de calcul (la table paramétrique)
# ===========================================================================
def make_configuration(doc):
    """EN: Drop-down lists driving the whole model.
    FR: Listes déroulantes qui pilotent tout le modèle."""
    cfg = doc.addObject("App::VarSet", "Configuration")
    group = tr("Enclosure", "Boitier")
    # EN: Expressions read the *index* of each list, so labels can be translated freely.
    # FR: Les expressions lisent l'*indice* de chaque liste : les libellés sont traduisibles.
    choices = [
        ("Reference", REFS, tr("Bartec reference", "Référence Bartec")),
        ("Window", [tr("As catalogue", "Selon reference"), tr("With", "Avec"), tr("Without", "Sans")],
         tr("Window option", "Option hublot")),
        ("Wall", [tr("Uniform thickness (mass)", "Epaisseur uniforme (masse)"),
                  tr("L x M cavity", "Cavite L x M")], tr("Cavity rule", "Règle de la cavité")),
        ("Color", list(COLORS), tr("Paint colour", "Couleur de peinture")),
    ]
    for name, values, hint in choices:
        cfg.addProperty("App::PropertyEnumeration", name, group, hint)
        setattr(cfg, name, values)
    return cfg


def make_parameters(doc, overrides):
    """EN: One row per global parameter, addressable by its alias.
    FR: Une ligne par paramètre global, accessible par son alias."""
    sheet = doc.addObject("Spreadsheet::Sheet", "Parameters")
    sheet.Label = tr("Parameters", "Parametres")
    # EN: Header row; a leading apostrophe stores the cell as plain text.
    # FR: Ligne d'en-tête ; une apostrophe initiale force le texte.
    sheet.set("A1", "'Alias")
    sheet.set("B1", "'" + tr("Value", "Valeur"))
    sheet.set("C1", "'Description")
    # EN: Each value cell receives the alias used by the expressions.
    # FR: Chaque cellule de valeur reçoit l'alias utilisé par les expressions.
    for row, (alias, value, english, french) in enumerate(PARAMS, start=2):
        sheet.set("A%d" % row, "'" + alias)
        sheet.set("B%d" % row, str(overrides.get(alias, value)))
        sheet.setAlias("B%d" % row, alias)
        sheet.set("C%d" % row, "'" + tr(english, french))
    sheet.setColumnWidth("A", 130)
    sheet.setColumnWidth("C", 420)
    return sheet


def make_models(doc):
    """EN: Table of all models; row 3 mirrors the selected reference.
    FR: Table de tous les modèles ; la ligne 3 recopie la référence choisie."""
    sheet = doc.addObject("Spreadsheet::Sheet", "Models")
    sheet.Label = tr("Models", "Gamme")
    sheet.set("A1", "'" + tr("Row 3 = active model. Rows 5-15 = range. Blue = estimated, editable.",
                             "Ligne 3 = modèle actif. Lignes 5 à 15 = gamme. Bleu = estimé, modifiable."))
    # EN: Titles are written twice: above the active row and above the range.
    # FR: Titres écrits deux fois : au-dessus de la ligne active et de la gamme.
    for i, (english, french, _, _) in enumerate(COLS):
        for row in (2, 4):
            sheet.set("%s%d" % (col(i), row), "'" + tr(english, french))
    # EN: One spreadsheet row per catalogue model, starting at row 5.
    # FR: Une ligne de tableur par modèle du catalogue, à partir de la ligne 5.
    for n, data in enumerate(DATA):
        row = n + 5
        ref, A, B, C, D, E, F, G, H, I, L, M, N, PX, PY, mass, detail = data
        window = N is not None
        p = "Parameters."
        values = ["'" + ref, A, B, C, D, E, F, G, H, I, L, M, N if window else N_ESTIMATE[ref],
                  PX, PY, mass, "'" + detail]
        # EN: The table gives E < F for GUBW1 although view F shows E > F, as on GUB1.
        # FR: La table donne E < F pour le GUBW1 alors que la vue F montre E > F, comme le GUB1.
        if ref == "GUBW1":
            values[5] = "=%sg_fix_gubw1 == 1 ? 225 : 170" % p
            values[6] = "=%sg_fix_gubw1 == 1 ? 170 : 225" % p
        # EN: Estimated columns are formulas: overwrite any cell to force a value.
        # FR: Les colonnes estimées sont des formules : écraser une cellule impose une valeur.
        values += [
            10.0, RIBS[detail], LUGS[detail],
            "=%sg_k_corner * R{r}" % p,
            "=%sg_k_lug_width * H{r}" % p,
            "=%sg_k_lug_thk * R{r}" % p,
            "=max(3; min(10; %sg_k_rib_h * (D{r} - E{r})))" % p,
            "=max(5; %sg_k_rib_w * I{r})" % p,
            "=%sg_k_rib_l * I{r}" % p,
            "=max(8; %sg_k_glass_thk * M{r})" % p,
            "=max(6; %sg_k_glass_lap * M{r})" % p,
            # EN: GUB00 has a round plate (diameter 90, page 4).
            # FR: Le GUB00 a une platine ronde (diamètre 90, page 4).
            PX / 2.0 - 0.05 if ref == "GUB00" else 5,
            "=%sg_k_edge * I{r}" % p,
            "=%sg_k_sag * I{r}" % p,
            "=%sg_k_edge_win * I{r}" % p,
            "=%sg_k_sag_win * I{r}" % p,
            "=%sg_k_front * R{r}" % p,
            1 if window else 0,
        ]
        assert len(values) == len(COLS)
        for i, value in enumerate(values):
            cell = "%s%d" % (col(i), row)
            sheet.set(cell, str(value).replace("{r}", str(row)))
            if COLS[i][3] or (i == 12 and not window):
                sheet.setBackground(cell, (0.80, 0.90, 1.0))
    # EN: Native "configuration table" binding: row 3 follows the drop-down list.
    # FR: Liaison native de « table de configuration » : la ligne 3 suit la liste déroulante.
    last = col(len(COLS) - 1)
    sheet.setExpression(
        ".cells.Bind.A3.%s3" % last,
        "tuple(.cells; <<A>> + str(hiddenref(Configuration.Reference) + 5); "
        "<<%s>> + str(hiddenref(Configuration.Reference) + 5))" % last)
    # EN: Recompute before naming the cells, so that the bound values exist.
    # FR: Recalcul avant de nommer les cellules, pour que les valeurs existent.
    doc.recompute()
    for i, (_, _, alias, _) in enumerate(COLS):
        sheet.setAlias("%s3" % col(i), alias)
    doc.recompute()
    return sheet


def make_calc(doc):
    """EN: Derived dimensions, all computed by FreeCAD expressions.
    FR: Cotes dérivées, toutes calculées par des expressions FreeCAD."""
    sheet = doc.addObject("Spreadsheet::Sheet", "Calc")
    sheet.Label = tr("Calculations", "Calcul")
    m, p = "Models.", "Parameters."
    # EN: (alias, formula, English meaning, French meaning); Z=0 is the mounting face.
    # FR: (alias, formule, sens anglais, sens français) ; Z=0 est la face de pose.
    rows = [
        ("win", "=Configuration.Window == 0 ? Models.p_w : (Configuration.Window == 1 ? 1 : 0)",
         "Window fitted", "Hublot présent"),
        ("wall", "=Models.p_t", "Uniform wall thickness", "Épaisseur uniforme"),
        ("zcav", "=wall + %sg_standoff + %sg_plate_thk + %sp_I" % (p, p, m),
         "Front face of the cavity", "Face avant de la cavité"),
        ("zbox", "=zcav + wall", "Front face of the box", "Face avant du caisson"),
        # EN: The larger of L and M follows the larger outer side.
        # FR: La plus grande des cotes L et M suit le plus grand côté extérieur.
        ("Lx", "=%sp_A >= %sp_B ? max(%sp_L; %sp_M) : min(%sp_L; %sp_M)" % ((m,) * 6),
         "L/M along X", "Cote L/M suivant X"),
        ("Ly", "=%sp_A >= %sp_B ? min(%sp_L; %sp_M) : max(%sp_L; %sp_M)" % ((m,) * 6),
         "L/M along Y", "Cote L/M suivant Y"),
        ("cx", "=Configuration.Wall == 0 ? %sp_A - 2 * wall : Lx" % m, "Cavity X", "Cavité X"),
        ("cy", "=Configuration.Wall == 0 ? %sp_B - 2 * wall : Ly" % m, "Cavity Y", "Cavité Y"),
        ("plx", "=%sp_A >= %sp_B ? max(%sp_PX; %sp_PY) : min(%sp_PX; %sp_PY)" % ((m,) * 6),
         "Plate along X", "Platine suivant X"),
        ("ply", "=%sp_A >= %sp_B ? min(%sp_PX; %sp_PY) : max(%sp_PX; %sp_PY)" % ((m,) * 6),
         "Plate along Y", "Platine suivant Y"),
        ("rc", "=%sp_corner" % m, "Outer corner radius", "Rayon d'angle extérieur"),
        ("rci", "=max(2; rc - (%sp_A - cx) / 2)" % m, "Inner corner radius", "Rayon d'angle intérieur"),
        # EN: The front radius stays below the vertical corner radius; inside it shrinks by one wall.
        # FR: Le rayon de façade reste sous le rayon des angles ; à l'intérieur il perd une paroi.
        ("rf", "=max(0.5; min(%sp_fr; rc - 0.5))" % m, "Front edge radius", "Rayon des arêtes de façade"),
        ("rfi", "=max(0.5; min(rf - wall; rci - 0.5))", "Inner front radius", "Rayon de façade intérieur"),
        # EN: ISO 68-1 thread diameters; the nominal size keeps one wall thickness in the neck.
        # FR: Diamètres ISO 68-1 ; le nominal laisse une épaisseur de paroi au col.
        ("pitch", "=%sg_pitch" % p, "Pitch", "Pas"),
        ("dn", "=floor(%sp_H - 2 * wall)" % m, "Thread nominal diameter", "Diamètre nominal"),
        ("d1i", "=dn - 1.082532 * pitch", "Internal thread minor dia. D1", "Ø intérieur écrou D1"),
        ("de", "=dn - %sg_clearance" % p, "External thread major dia.", "Ø extérieur vis"),
        ("d1e", "=de - 1.082532 * pitch", "External thread core dia.", "Ø noyau vis"),
        ("cid", "=d1e - 2 * wall", "Cover inner diameter", "Ø intérieur du couvercle"),
        ("zskirt", "=zcav + 1", "Bottom of the threaded skirt", "Bas de la jupe filetée"),
        # EN: The two helices are shifted by half a pitch so the flanks interlock.
        # FR: Les deux hélices sont décalées d'un demi-pas pour que les flancs s'emboîtent.
        ("zi", "=zcav + pitch", "Internal helix start", "Départ hélice écrou"),
        ("ze", "=zcav + 1.5 * pitch", "External helix start", "Départ hélice vis"),
        ("li", "=%sp_D - zi - 0.5 * pitch" % m, "Internal helix length", "Longueur hélice écrou"),
        ("le", "=%sp_D - ze - 0.5 * pitch" % m, "External helix length", "Longueur hélice vis"),
        ("threads", "=(%sp_D - ze) / pitch" % m, "Engaged threads (min. 5)", "Filets en prise (mini 5)"),
        # EN: Domed cover: a sphere cap tangent to a toroidal edge, fitted within C-D.
        # FR: Couvercle bombé : calotte sphérique tangente à un bord torique, inscrite dans C-D.
        ("room", "=%sp_C - %sp_D - (win == 1 ? %sp_rh : 0)" % (m, m, m),
         "Height available for the dome", "Hauteur disponible pour le galbe"),
        ("r0", "=win == 1 ? %sp_erw : %sp_er" % (m, m), "Wanted edge radius", "Rayon de bord souhaité"),
        ("s0", "=win == 1 ? %sp_sagw : %sp_sag" % (m, m), "Wanted sag", "Flèche souhaitée"),
        ("ks", "=min(1; 0.9 * room / (r0 + s0))", "Reduction if C-D is short", "Réduction si C-D court"),
        ("rb", "=r0 * ks", "Edge radius", "Rayon de bord"),
        # EN: The sag never reaches zero, otherwise the sphere radius would be infinite.
        # FR: La flèche n'est jamais nulle, sinon le rayon de la sphère serait infini.
        ("sag", "=max(0.5; win == 1 ? min(s0 * ks; 0.8 * %sp_rh) : s0 * ks)" % m, "Dome sag", "Flèche"),
        ("zf", "=win == 1 ? %sp_C - %sp_rh + sag : %sp_C" % (m, m, m), "Dome apex", "Sommet du bombé"),
        ("z0", "=zf - sag - rb", "Torus centre height", "Niveau du centre du tore"),
        ("ab", "=%sp_H / 2 - rb" % m, "Torus centre radius", "Rayon du centre du tore"),
        ("rs", "=(ab * ab + sag * sag + 2 * rb * sag) / (2 * sag)", "Dome radius", "Rayon du bombé"),
        ("zc", "=zf - rs", "Sphere centre", "Centre de la sphère"),
        ("rt", "=rs * ab / (rs - rb)", "Tangency circle radius", "Rayon du cercle de tangence"),
        # EN: The flat glass seats against the spherical ceiling along its rim.
        # FR: La vitre plane s'appuie par son bord contre le plafond sphérique.
        ("dglass", "=%sp_N + 2 * %sp_gl" % (m, m), "Glass diameter", "Ø vitre"),
        ("zglass", "=zc + sqrt((rs - wall) * (rs - wall) - dglass * dglass / 4) - %sp_gt" % m,
         "Rear face of the glass", "Face arrière de la vitre"),
        ("margin", "=max(6; 0.06 * plx)", "Plate screw margin", "Marge des vis de platine"),
        ("sx", "=%sp_pr > 0.4 * plx ? 0.34 * plx : plx / 2 - margin" % m, "Plate screw X", "Vis platine X"),
        ("sy", "=%sp_pr > 0.4 * plx ? 0.34 * ply : ply / 2 - margin" % m, "Plate screw Y", "Vis platine Y"),
        ("dscrew", "=max(4; 0.6 * %sp_G)" % m, "Plate hole diameter", "Ø perçage platine"),
    ]
    sheet.set("A1", "'Alias")
    sheet.set("B1", "'" + tr("Value", "Valeur"))
    sheet.set("C1", "'" + tr("Meaning", "Signification"))
    for row, (alias, formula, english, french) in enumerate(rows, start=2):
        sheet.set("A%d" % row, "'" + alias)
        sheet.setAlias("B%d" % row, alias)
        sheet.set("B%d" % row, formula)
        sheet.set("C%d" % row, "'" + tr(english, french))
    # EN: Human-readable thread designation, for instance M252x3.
    # FR: Désignation lisible du filetage, par exemple M252x3.
    row = len(rows) + 2
    sheet.set("A%d" % row, "'" + tr("Thread", "Filetage"))
    sheet.set("B%d" % row, "=<<M>> + str(dn) + <<x>> + str(pitch)")
    sheet.setColumnWidth("C", 300)
    doc.recompute()
    return sheet


# ===========================================================================
# EN: 4. Expression-driven primitives
# FR: 4. Primitives pilotées par expressions
# ===========================================================================
def expand(expression):
    """EN: Shorthands: $x = Models.p_x, @x = Calc.x, %x = Parameters.g_x.
    FR: Raccourcis : $x = Models.p_x, @x = Calc.x, %x = Parameters.g_x."""
    # EN: These prefixes keep the geometry formulas short and readable.
    # FR: Ces préfixes gardent les formules de géométrie courtes et lisibles.
    return expression.replace("$", "Models.p_").replace("@", "Calc.").replace("%", "Parameters.g_")


class Kit:
    """EN: Small factory creating native Part objects bound to the spreadsheets.
    FR: Petite fabrique d'objets Part natifs liés aux feuilles de calcul."""

    def __init__(self, doc):
        self.doc = doc
        self.group = doc.addObject("App::DocumentObjectGroup", "Construction")

    def add(self, type_name, name):
        """EN: Create an object in the construction group.
        FR: Crée un objet dans le groupe de construction."""
        obj = self.doc.addObject(type_name, name)
        self.group.addObject(obj)
        return obj

    def bind(self, obj, **expressions):
        """EN: Attach expressions; x, y, z are aliases of the placement.
        FR: Attache des expressions ; x, y, z désignent le placement."""
        for key, value in expressions.items():
            prop = {"x": ".Placement.Base.x", "y": ".Placement.Base.y",
                    "z": ".Placement.Base.z"}.get(key, key)
            obj.setExpression(prop, expand(str(value)))
        return obj

    def cylinder(self, name, diameter, height, z, x="0", y="0"):
        """EN: Cylinder defined by its diameter, along Z.
        FR: Cylindre défini par son diamètre, suivant Z."""
        return self.bind(self.add("Part::Cylinder", name), Radius="(%s) / 2" % diameter,
                         Height=height, x=x, y=y, z=z)

    def box(self, name, lx, ly, lz, x, y, z):
        """EN: Box placed by its corner.
        FR: Pavé positionné par son coin."""
        return self.bind(self.add("Part::Box", name), Length=lx, Width=ly, Height=lz, x=x, y=y, z=z)

    def prism(self, name, lx, ly, radius, z, height):
        """EN: Centred rounded prism: plane, 2D offset, then extrusion (no edge references).
        FR: Prisme arrondi centré : plan, décalage 2D puis extrusion (sans références d'arêtes)."""
        plane = self.add("Part::Plane", name + "_plane")
        self.bind(plane, Length="(%s) - 2 * (%s)" % (lx, radius), Width="(%s) - 2 * (%s)" % (ly, radius),
                  x="-((%s) / 2 - (%s))" % (lx, radius), y="-((%s) / 2 - (%s))" % (ly, radius), z=z)
        outline = self.add("Part::Offset2D", name + "_outline")
        outline.Source, outline.Join, outline.Mode, outline.Fill = plane, "Arc", "Skin", False
        self.bind(outline, Value=radius)
        solid = self.add("Part::Extrusion", name)
        solid.Base, solid.DirMode, solid.Dir, solid.Solid = outline, "Custom", V(0, 0, 1), True
        return self.bind(solid, LengthFwd=height)

    def fuse(self, name, shapes):
        """EN: Boolean union. Refine stays off: it breaks solids carrying a helical thread.
        FR: Union booléenne. Refine reste désactivé : il invalide les solides filetés."""
        obj = self.add("Part::MultiFuse", name)
        obj.Shapes = shapes
        obj.Refine = False
        return obj

    def boolean(self, type_name, name, base, tool):
        """EN: Binary boolean (Part::Cut or Part::Common).
        FR: Booléenne à deux opérandes (Part::Cut ou Part::Common)."""
        obj = self.add(type_name, name)
        obj.Base, obj.Tool = base, tool
        obj.Refine = False
        return obj

    def ridge(self, name, r_root, r_crest, w_root, w_crest, z0, length):
        """EN: Helical thread tooth: a trapezium (ruled face between 2 lines) swept on a helix.
        FR: Filet hélicoïdal : trapèze (surface réglée entre 2 droites) balayé sur une hélice."""
        lines = []
        for tag, radius, width in (("root", r_root, w_root), ("crest", r_crest, w_crest)):
            line = self.add("Part::Line", "%s_%s" % (name, tag))
            self.bind(line, X1=radius, Z1="(%s) - (%s) / 2" % (z0, width),
                      X2=radius, Z2="(%s) + (%s) / 2" % (z0, width))
            lines.append(line)
        face = self.add("Part::RuledSurface", name + "_profile")
        face.Curve1, face.Curve2 = (lines[0], [""]), (lines[1], [""])
        helix = self.add("Part::Helix", name + "_helix")
        helix.SegmentLength = 0
        self.bind(helix, Pitch="@pitch", Height=length, Radius=r_root, z=z0)
        sweep = self.add("Part::Sweep", name)
        sweep.Sections, sweep.Spine = [face], (helix, [])
        sweep.Solid, sweep.Frenet = True, True
        return sweep


# ===========================================================================
# EN: 5. Parts
# FR: 5. Pièces
# ===========================================================================
def rounded_front(kit, name, width, height, corner, radius, z_back, z_front):
    """EN: Rounded prism whose front edges are filleted, without referencing any edge.
    FR: Prisme arrondi dont les arêtes avant ont un congé, sans référencer aucune arête."""
    # EN: A core shrunk by the radius, then offset in 3D, rounds every convex edge.
    # FR: Un noyau réduit du rayon puis décalé en 3D arrondit toutes les arêtes convexes.
    core = kit.prism(name + "_core", "(%s) - 2 * (%s)" % (width, radius),
                     "(%s) - 2 * (%s)" % (height, radius), "(%s) - (%s)" % (corner, radius),
                     "(%s) - 2 * (%s)" % (z_back, radius),
                     "(%s) - (%s) + (%s)" % (z_front, z_back, radius))
    grown = kit.add("Part::Offset", name + "_offset")
    grown.Source, grown.Join, grown.Mode, grown.Fill = core, "Arc", "Skin", False
    kit.bind(grown, Value=radius)
    # EN: The slab cuts the back rounding off, so the rear face stays sharp.
    # FR: La tranche supprime l'arrondi arrière : la face de pose reste à arêtes vives.
    slab = kit.box(name + "_slab", width, height, "(%s) - (%s)" % (z_front, z_back),
                   "-(%s) / 2" % width, "-(%s) / 2" % height, z_back)
    return kit.boolean("Part::Common", name, grown, slab)


def make_body(kit):
    """EN: Box + threaded neck + lugs, hollowed out, plus standoffs and internal thread.
    FR: Caisson + col taraudé + pattes, évidé, puis bossages et taraudage."""
    # EN: Box from the back face up to the start of the round neck.
    # FR: Caisson depuis la face arrière jusqu'au départ du col rond.
    outer = rounded_front(kit, "B_box", "$A", "$B", "@rc", "@rf", "0", "@zbox")
    # EN: The neck starts below the fillet: where it is wider than the flat face, no gap remains.
    # FR: Le col part sous le congé : s'il déborde de la face plane, aucun vide ne subsiste.
    neck = kit.cylinder("B_neck", "$H", "$D - @zbox + @rf + 1", "@zbox - @rf - 1")
    solids, holes = [outer, neck], []
    # EN: The four quadrants: two diagonals.
    # FR: Les quatre quadrants : deux diagonales.
    signs = [(1, 1), (-1, -1), (-1, 1), (1, -1)]
    for i, (sign_x, sign_y) in enumerate(signs):
        # EN: Layout 2 mirrors the diagonal; lugs 3 and 4 only exist in layout 0.
        # FR: Le type 2 met la diagonale en miroir ; les pattes 3 et 4 n'existent qu'en type 0.
        sx = "($lugs == 2 ? %d : %d)" % (-sign_x, sign_x) if i < 2 else str(sign_x)
        sy = str(sign_y)
        used = "1 == 1" if i < 2 else "$lugs == 0"
        hole_x, hole_y = "%s * $F / 2" % sx, "%s * $E / 2" % sy
        side = "$lugs == 0"
        # EN: Side lugs run along X, diagonal lugs run along Y.
        # FR: Les pattes latérales partent suivant X, les diagonales suivant Y.
        in_x, in_y = "($A / 2 - 0.9 * @wall)", "($B / 2 - 0.9 * @wall)"
        x_side = "min(%s * %s; %s)" % (sx, in_x, hole_x)
        len_side = "max(0.1; abs(%s - %s * %s))" % (hole_x, sx, in_x)
        y_vert = "min(%s * %s; %s)" % (sy, in_y, hole_y)
        len_vert = "max(0.1; abs(%s - %s * %s))" % (hole_y, sy, in_y)

        # EN: An unused lug shrinks and hides inside the back wall (no visible effect).
        # FR: Une patte inutilisée rétrécit et se noie dans le fond (aucun effet visible).
        def when_used(value, otherwise, condition=used):
            return "(%s) ? (%s) : (%s)" % (condition, value, otherwise)

        # EN: A lug is a flat arm ending in a round ear drilled at diameter G.
        # FR: Une patte est un bras plat terminé par une oreille percée au diamètre G.
        arm = kit.box("B_lug%d" % i,
                      when_used("(%s) ? (%s) : $lw" % (side, len_side), "2"),
                      when_used("(%s) ? $lw : (%s)" % (side, len_vert), "2"),
                      when_used("$lt", "0.4 * @wall"),
                      when_used("(%s) ? (%s) : (%s) - $lw / 2" % (side, x_side, hole_x), "0"),
                      when_used("(%s) ? (%s) - $lw / 2 : (%s)" % (side, hole_y, y_vert), "0"),
                      when_used("0", "0.3 * @wall"))
        ear = kit.cylinder("B_ear%d" % i, when_used("$lw", "2"), when_used("$lt", "0.4 * @wall"),
                           when_used("0", "0.3 * @wall"), when_used(hole_x, "0"), when_used(hole_y, "0"))
        hole = kit.cylinder("B_hole%d" % i, "$G", "$lt + 2", when_used("-1", "-100 - 20 * %d" % i),
                            when_used(hole_x, "0"), when_used(hole_y, "0"))
        solids += [arm, ear]
        holes.append(hole)
    # EN: Merge everything first, then remove cavity, bore and holes at once.
    # FR: Fusion d'abord, puis retrait simultané de la cavité, de l'alésage et des trous.
    raw = kit.fuse("B_raw", solids)
    cavity = rounded_front(kit, "B_cavity", "@cx", "@cy", "@rci", "@rfi", "@wall", "@zcav")
    bore = kit.cylinder("B_bore", "@dn", "$D - @zcav + 2", "@zcav - 1")
    shell = kit.boolean("Part::Cut", "B_shell", raw, kit.fuse("B_tools", [cavity, bore] + holes))
    # EN: Standoffs are added after hollowing, so they survive the cut.
    # FR: Les bossages sont ajoutés après évidement pour ne pas être coupés.
    parts = [shell]
    for i, (sign_x, sign_y) in enumerate(signs):
        parts.append(kit.cylinder("B_standoff%d" % i, "2 * @dscrew", "%standoff + 0.5", "@wall - 0.5",
                                  "%d * @sx" % sign_x, "%d * @sy" % sign_y))
    # EN: ISO internal thread: 0.875 P wide at the root (D), P/4 at the crest (D1).
    # FR: Taraudage ISO : largeur 0,875 P au fond (D), P/4 au sommet (D1).
    parts.append(kit.ridge("B_thread", "@dn / 2 + 0.1", "@d1i / 2",
                           "0.875 * @pitch + 0.1155", "0.25 * @pitch", "@zi", "@li"))
    # EN: The thread must remain the last operand (the calibration relies on it).
    # FR: Le filet doit rester le dernier opérande (le calage en dépend).
    return kit.fuse("Body_solid", parts)


def make_dome(kit, name, offset):
    """EN: Domed solid of revolution: cylinder + toroidal edge + tangent sphere cap.
    FR: Solide bombé de révolution : cylindre + bord torique + calotte sphérique tangente."""
    # EN: Straight flange resting on the neck at height D.
    # FR: Collerette droite en appui sur le col à la cote D.
    base = kit.cylinder(name + "_cyl", "$H", "@z0 - $D + (%s)" % offset, "$D")
    # EN: Only the upper half of the torus is kept to round the edge.
    # FR: Seule la moitié haute du tore sert à arrondir le bord.
    torus = kit.add("Part::Torus", name + "_torus")
    kit.bind(torus, Radius1="@ab", Radius2="@rb", z="@z0 + (%s)" % offset)
    half = kit.cylinder(name + "_half", "$H + 2", "@rb + 0.01", "@z0 + (%s)" % offset)
    edge = kit.boolean("Part::Common", name + "_edge", torus, half)
    # EN: The sphere is clipped at the circle where it is tangent to the torus.
    # FR: La sphère est limitée au cercle où elle est tangente au tore.
    sphere = kit.add("Part::Sphere", name + "_sphere")
    kit.bind(sphere, Radius="@rs", z="@zc + (%s)" % offset)
    clip = kit.cylinder(name + "_clip", "2 * @rt", "@zf - @z0 + 1", "@z0 + (%s)" % offset)
    cap = kit.boolean("Part::Common", name + "_cap", sphere, clip)
    return kit.fuse(name, [base, edge, cap])


def make_cover(kit):
    """EN: Domed cover with curved ribs, threaded skirt and optional window opening.
    FR: Couvercle bombé à nervures galbées, jupe filetée et ouverture de hublot optionnelle."""
    # EN: Outer shape and threaded skirt, which enters the neck.
    # FR: Forme extérieure et jupe filetée qui pénètre dans le col.
    dome = make_dome(kit, "C_dome", "0")
    skirt = kit.cylinder("C_skirt", "@d1e", "$D - @zskirt + 0.5", "@zskirt")
    boxes = []
    for i in range(8):
        angle = "%d * 360 / $ribs" % i
        used = "%d < $ribs" % i
        inner = "($H / 2 - $rl)"
        hidden_radius, hidden_angle = "(0.45 * $H)", "%d" % (i * 45 + 20)

        # EN: Eight boxes are created; the unused ones hide inside the cover wall.
        # FR: Huit pavés sont créés ; les inutiles se cachent dans la paroi du couvercle.
        def when_used(value, otherwise, condition=used):
            return "(%s) ? (%s) : (%s)" % (condition, value, otherwise)

        rib = kit.box(
            "C_rib%d" % i,
            when_used("$rl", "1"), when_used("$rw", "1"), when_used("$C - @z0 + @wall", "1"),
            when_used("%s * cos(%s) + $rw / 2 * sin(%s)" % (inner, angle, angle),
                      "%s * cos(%s)" % (hidden_radius, hidden_angle)),
            when_used("%s * sin(%s) - $rw / 2 * cos(%s)" % (inner, angle, angle),
                      "%s * sin(%s)" % (hidden_radius, hidden_angle)),
            when_used("@z0 - @wall", "$D + 0.5"))
        rib.Placement = App.Placement(V(), App.Rotation(V(0, 0, 1), 0))
        rib.setExpression(".Placement.Rotation.Angle", expand(when_used(angle, "0")))
        boxes.append(rib)
    # EN: Curved ribs = boxes clipped by the same dome raised by the rib height, trimmed at C.
    # FR: Nervures galbées = pavés découpés par le même dôme relevé de la saillie, arasés à C.
    limit = kit.cylinder("C_limit", "$H", "$C - $D", "$D")
    envelope = kit.boolean("Part::Common", "C_envelope", make_dome(kit, "C_ribdome", "$rh"), limit)
    ribs = kit.boolean("Part::Common", "C_ribs", kit.fuse("C_boxes", boxes), envelope)
    # EN: Outer skin of the cover before hollowing.
    # FR: Peau extérieure du couvercle avant évidement.
    raw = kit.fuse("C_raw", [dome, skirt, ribs])
    # EN: The inside is concentric with the outer sphere, so the wall stays uniform.
    # FR: L'intérieur est concentrique à la sphère extérieure : la paroi reste uniforme.
    ceiling = kit.add("Part::Sphere", "C_ceiling")
    kit.bind(ceiling, Radius="@rs - @wall", z="@zc")
    inside = kit.cylinder("C_inside", "@cid", "@zf - @zskirt + 1", "@zskirt - 1")
    hollow = kit.boolean("Part::Common", "C_hollow", ceiling, inside)
    # EN: Without window the cutting cylinder is simply moved out of the way.
    # FR: Sans hublot, le cylindre de découpe est simplement écarté.
    opening = kit.cylinder("C_opening", "$N", "$C - @zglass - $gt + 5",
                           "@win == 1 ? @zglass + $gt - 1 : $C + 500")
    shell = kit.boolean("Part::Cut", "C_shell", raw, kit.fuse("C_tools", [hollow, opening]))
    # EN: ISO external thread: 0.75 P wide at the core (d1), P/8 at the crest (d).
    # FR: Filetage ISO mâle : largeur 0,75 P au noyau (d1), P/8 au sommet (d).
    thread = kit.ridge("C_thread", "@d1e / 2 - 0.1", "@de / 2",
                       "0.75 * @pitch + 0.1155", "0.125 * @pitch", "@ze", "@le")
    return kit.fuse("Cover_solid", [shell, thread])


def make_accessories(kit):
    """EN: Glass, retaining ring and drilled mounting plate.
    FR: Vitre, bague de maintien et platine percée."""
    # EN: A Compound keeps an identity placement, which App::Link requires to stay in place.
    # FR: Un Compound garde un placement identité, indispensable pour qu'App::Link reste en place.
    glass = kit.add("Part::Compound", "Glass_solid")
    glass.Links = [kit.cylinder("G_disc", "@dglass", "$gt", "@zglass")]
    # EN: The ring holds the glass from behind.
    # FR: La bague maintient la vitre par l'arrière.
    ring = kit.boolean("Part::Cut", "Ring_solid",
                       kit.cylinder("R_outer", "@cid - 0.4", "%ring_thk", "@zglass - %ring_thk"),
                       kit.cylinder("R_inner", "$N", "%ring_thk + 2", "@zglass - %ring_thk - 1"))
    # EN: The plate rests on the standoffs; dimensions come from page 4.
    # FR: La platine repose sur les bossages ; cotes issues de la page 4.
    z = "@wall + %standoff"
    sheet_metal = kit.prism("P_sheet", "@plx", "@ply", "$pr", z, "%plate_thk")
    holes = [kit.cylinder("P_hole%d" % i, "@dscrew", "%plate_thk + 2", z + " - 1",
                          "%d * @sx" % a, "%d * @sy" % b)
             for i, (a, b) in enumerate([(1, 1), (-1, -1), (-1, 1), (1, -1)])]
    plate = kit.boolean("Part::Cut", "Plate_solid", sheet_metal, kit.fuse("P_holes", holes))
    return glass, ring, plate


# ===========================================================================
# EN: 6. Assembly and report
# FR: 6. Assemblage et bilan
# ===========================================================================
def make_painted(doc, name, source):
    """EN: One pre-coloured link per RAL shade; only the selected one is visible.
    FR: Un lien précoloré par teinte RAL ; seul celui de la teinte choisie est visible."""
    # EN: Colours cannot take expressions, but visibility can: no macro is needed afterwards.
    # FR: Une couleur n'accepte pas d'expression, la visibilité si : plus besoin de macro.
    holder = doc.addObject("App::Part", name + "_paint")
    holder.Label = name + "_paint"
    for i, shade in enumerate(COLORS):
        link = doc.addObject("App::Link", "%s_ral%d" % (name, i))
        link.LinkedObject = source
        link.Label = "%s %s" % (name, shade)
        holder.addObject(link)
        link.setExpression("Visibility", "Configuration.Color == %d" % i)
    # EN: The holder is only a template; the assembly shows it through its own link.
    # FR: Le conteneur n'est qu'un modèle ; l'assemblage l'affiche par son propre lien.
    holder.Visibility = False
    return holder


def make_assembly(doc, finals):
    """EN: Assembly of links to the finished solids, with joints.
    FR: Assemblage de liens vers les solides finis, avec liaisons."""
    assembly = doc.addObject("Assembly::AssemblyObject", "Assembly")
    assembly.Label = tr("Assembly", "Assemblage")
    # EN: Internal names stay English; displayed labels follow the language.
    # FR: Les noms internes restent en anglais ; les libellés suivent la langue.
    labels = {"Body": "Corps", "Cover": "Couvercle", "Plate": "Platine", "Glass": "Vitre", "Ring": "Bague"}
    links = {}
    # EN: Links keep the construction tree separate from the assembly tree.
    # FR: Les liens séparent l'arbre de construction de celui de l'assemblage.
    for name, source in finals:
        link = assembly.newObject("App::Link", name)
        link.LinkedObject = source
        link.Label = tr(name, labels[name])
        links[name] = link
    # EN: Glass and ring are only shown on window versions.
    # FR: La vitre et la bague ne sont visibles que sur les versions à hublot.
    for name in ("Glass", "Ring"):
        links[name].setExpression("Visibility", "Calc.win == 1")
    doc.recompute()
    try:
        import JointObject

        joints = assembly.newObject("Assembly::JointGroup", "Joints")
        ground = joints.newObject("App::FeaturePython", "Ground_body")
        JointObject.GroundedJoint(ground, links["Body"])
        if App.GuiUp:
            JointObject.ViewProviderGroundedJoint(ground.ViewObject)
        # EN: The cover slides and turns (screwing); the other parts are fixed.
        # FR: Le couvercle coulisse et tourne (vissage) ; les autres pièces sont fixes.
        for label, first, second, kind in (("Screw_cover", "Body", "Cover", "Cylindrical"),
                                           ("Fix_plate", "Body", "Plate", "Fixed"),
                                           ("Fix_glass", "Cover", "Glass", "Fixed"),
                                           ("Fix_ring", "Cover", "Ring", "Fixed")):
            joint = joints.newObject("App::FeaturePython", label)
            JointObject.Joint(joint, JointObject.JointTypes.index(kind))
            if App.GuiUp:
                JointObject.ViewProviderJoint(joint.ViewObject)
            # EN: Referencing component origins survives any change of size.
            # FR: Référencer les origines des composants résiste à tout changement de taille.
            joint.Proxy.setJointConnectors(joint, [[links[first], ["", ""]], [links[second], ["", ""]]])
    except Exception as error:  # noqa: BLE001
        # EN: The assembly stays usable even if the joint API changes.
        # FR: L'assemblage reste utilisable même si l'API des liaisons change.
        App.Console.PrintWarning(tr("Joints not created: %s\n", "Liaisons non créées : %s\n") % error)
    return assembly


def make_report(doc):
    """EN: Live mass budget compared with the datasheet.
    FR: Bilan de masse en direct, comparé à la datasheet."""
    sheet = doc.addObject("Spreadsheet::Sheet", "Report")
    sheet.Label = tr("Report", "Bilan")
    # EN: Volumes are in mm3 and densities in g/cm3.
    # FR: Les volumes sont en mm3 et les masses volumiques en g/cm3.
    rows = [
        (tr("Body (kg)", "Corps (kg)"), "=Body_solid.Shape.Volume * Parameters.g_rho_alu / 1000000"),
        (tr("Cover (kg)", "Couvercle (kg)"), "=Cover_solid.Shape.Volume * Parameters.g_rho_alu / 1000000"),
        (tr("Plate (kg)", "Platine (kg)"), "=Plate_solid.Shape.Volume * Parameters.g_rho_plate / 1000000"),
        (tr("Glass + ring (kg)", "Vitre + bague (kg)"),
         "=Calc.win * (Glass_solid.Shape.Volume * Parameters.g_rho_glass + "
         "Ring_solid.Shape.Volume * Parameters.g_rho_alu) / 1000000"),
        ("Total (kg)", "=B1 + B2 + B3 + B4"),
        ("Datasheet (kg)", "=Models.p_mass"),
        (tr("Deviation (%)", "Écart (%)"), "=100 * (B5 - B6) / B6"),
        (tr("Wall t (mm)", "Épaisseur t (mm)"), "=Calc.wall"),
        (tr("Engaged threads", "Filets en prise"), "=Calc.threads"),
    ]
    for row, (label, formula) in enumerate(rows, start=1):
        sheet.set("A%d" % row, "'" + label)
        sheet.set("B%d" % row, formula)
    sheet.setColumnWidth("A", 160)
    return sheet


# ===========================================================================
# EN: 7. Wall thickness calibration from the catalogue mass
# FR: 7. Calage de l'épaisseur de paroi sur la masse catalogue
# ===========================================================================
def thread_volume(calc):
    """EN: Analytical volume of both threads (avoids slow helical booleans while iterating).
    FR: Volume analytique des deux filets (évite les booléennes hélicoïdales en itérant)."""
    total, pitch = 0.0, calc.pitch
    for r0, r1, w0, w1, length in ((calc.dn / 2, calc.d1i / 2, .875 * pitch, .25 * pitch, calc.li),
                                   (calc.d1e / 2, calc.de / 2, .75 * pitch, .125 * pitch, calc.le)):
        # EN: Trapezium area times the path of its centroid (Pappus).
        # FR: Aire du trapèze multipliée par le trajet de son barycentre (Pappus).
        area = (w0 + w1) / 2 * abs(r1 - r0)
        centroid = r0 + (r1 - r0) * (w0 + 2 * w1) / (3 * (w0 + w1))
        total += area * 2 * math.pi * centroid * length / pitch
    return total


def calibrate(doc):
    """EN: Secant search of the uniform wall giving each model its datasheet mass.
    FR: Recherche (sécante) de l'épaisseur uniforme redonnant la masse de chaque modèle."""
    models, cfg = doc.Models, doc.Configuration
    params, calc = doc.Parameters, doc.Calc
    body, cover = doc.Body_solid, doc.Cover_solid
    # EN: Temporarily drop the threads from the booleans; their volume is added analytically.
    # FR: Retire provisoirement les filets des booléennes ; leur volume est ajouté par calcul.
    full = (list(body.Shapes), list(cover.Shapes))
    body.Shapes, cover.Shapes = full[0][:-1], [full[1][0], full[1][0]]
    # EN: Remember the user's selection and calibrate in catalogue condition.
    # FR: Mémorise le choix de l'utilisateur et cale en configuration catalogue.
    saved = (cfg.Reference, cfg.Window, cfg.Wall)
    cfg.Window, cfg.Wall = 0, 0
    try:
        # EN: Each model gets its own thickness, stored in the table.
        # FR: Chaque modèle a sa propre épaisseur, rangée dans la table.
        for n, ref in enumerate(REFS):
            cell = "%s%d" % (col(WALL_COLUMN), n + 5)
            cfg.Reference = ref

            def error(thickness):
                """EN: Model mass minus catalogue mass (kg).
                FR: Masse du modèle moins masse catalogue (kg)."""
                models.set(cell, "%.4f" % thickness)
                doc.recompute()
                grams = (body.Shape.Volume + doc.C_shell.Shape.Volume + thread_volume(calc)) * params.g_rho_alu
                grams += doc.Plate_solid.Shape.Volume * params.g_rho_plate
                if calc.win == 1:
                    grams += doc.Glass_solid.Shape.Volume * params.g_rho_glass
                    grams += doc.Ring_solid.Shape.Volume * params.g_rho_alu
                # EN: mm3 x g/cm3 gives milligrams, hence the 1e6 to reach kilograms.
                # FR: mm3 x g/cm3 donne des milligrammes, d'où le 1e6 vers les kilogrammes.
                return grams / 1e6 - models.p_mass

            # EN: Two starting points, then secant steps bounded to 3..30 mm.
            # FR: Deux points de départ, puis sécantes bornées entre 3 et 30 mm.
            guess = {"GUB00": 7.0, "GUB5": 18.0}.get(ref, 10.0)
            t0, t1 = guess, guess * 1.15
            e0, e1 = error(t0), error(t1)
            for _ in range(8):
                if abs(e1) < 0.004 * models.p_mass or e1 == e0:
                    break
                t0, t1, e0 = t1, min(30.0, max(3.0, t1 - e1 * (t1 - t0) / (e1 - e0))), e1
                e1 = error(t1)
            models.set(cell, str(round(t1, 1)))
            say("  %-7s t = %5.1f mm (%s %+.2f kg)" % (ref, t1, tr("mass error", "écart de masse"), e1))
    # EN: Restore the threads and the selection, even after a failure.
    # FR: Restaure les filets et la sélection, même après un échec.
    finally:
        body.Shapes, cover.Shapes = full
        cfg.Reference, cfg.Window, cfg.Wall = saved
        doc.recompute()


# ===========================================================================
# EN: 8. Colours (view properties: only available with the graphical interface)
# FR: 8. Couleurs (propriétés d'affichage : uniquement avec l'interface graphique)
# ===========================================================================
def rgb(code):
    """EN: "#RRGGBB" to a tuple of floats.
    FR: "#RRGGBB" vers un triplet de réels."""
    return tuple(int(code[i:i + 2], 16) / 255.0 for i in (1, 3, 5))


def paint(doc):
    """EN: Store the colours in the document and hide the construction objects.
    FR: Enregistre les couleurs dans le document et masque les objets de construction."""
    if not App.GuiUp:
        return
    # EN: Each shade is written once on its own link; switching is then handled by FreeCAD.
    # FR: Chaque teinte est écrite une fois sur son lien ; FreeCAD gère ensuite la bascule.
    for part in ("Body", "Cover", "Ring"):
        for i, code in enumerate(COLORS.values()):
            view = doc.getObject("%s_ral%d" % (part, i)).ViewObject
            view.ShapeAppearance = (App.Material(DiffuseColor=rgb(code)),)
            view.OverrideMaterial = True
    # EN: (colour, transparency in percent) of the unpainted parts.
    # FR: (couleur, transparence en pourcent) des pièces non peintes.
    styles = {"Plate_solid": ((0.66, 0.68, 0.70), 0), "Glass_solid": ((0.65, 0.85, 0.95), 70)}
    for name, (diffuse, transparency) in styles.items():
        view = doc.getObject(name).ViewObject
        view.ShapeAppearance = (App.Material(DiffuseColor=diffuse, Transparency=transparency / 100.0),)
        view.Transparency = transparency
    # EN: Joint symbols would hide the model.
    # FR: Les symboles de liaison masqueraient le modèle.
    joints = doc.getObject("Joints")
    if joints:
        for obj in [joints] + joints.Group:
            obj.ViewObject.Visibility = False
    for obj in doc.Construction.Group:
        obj.ViewObject.Visibility = False
    doc.Construction.ViewObject.Visibility = False


# ===========================================================================
# EN: 9. Build, select, check, export
# FR: 9. Construction, sélection, contrôle, export
# ===========================================================================
def is_ours(doc):
    """EN: True for a document produced by this generator.
    FR: Vrai pour un document produit par ce générateur."""
    return bool(doc and doc.getObject("Configuration") and doc.getObject("Cover_paint"))


def build(overrides=None, calibration=True):
    """EN: Create the whole parametric document.
    FR: Crée l'ensemble du document paramétrique."""
    doc = App.newDocument("Bartec_GUB")
    # EN: Order matters: lists, parameters, table, derived sizes, geometry.
    # FR: L'ordre compte : listes, paramètres, table, cotes, géométrie.
    make_configuration(doc)
    make_parameters(doc, overrides or {})
    make_models(doc)
    make_calc(doc)
    kit = Kit(doc)
    body = make_body(kit)
    cover = make_cover(kit)
    glass, ring, plate = make_accessories(kit)
    doc.recompute()
    if calibration:
        say(tr("Calibrating wall thickness on datasheet masses...",
               "Calage des épaisseurs sur les masses de la datasheet..."))
        calibrate(doc)
    # EN: Assemble only once the solids are final.
    # FR: Assemblage seulement une fois les solides définitifs.
    # EN: Painted parts follow the colour list; plate and glass keep their own look.
    # FR: Les pièces peintes suivent la liste des couleurs ; platine et vitre gardent la leur.
    make_assembly(doc, [("Body", make_painted(doc, "Body", body)),
                        ("Cover", make_painted(doc, "Cover", cover)), ("Plate", plate),
                        ("Glass", glass), ("Ring", make_painted(doc, "Ring", ring))])
    make_report(doc)
    doc.recompute()
    paint(doc)
    return doc


def select(doc, ref, window="auto", color=None, wall=None):
    """EN: Change the configuration from Python (window: auto, yes or no; wall: 0 or 1).
    FR: Change la configuration depuis Python (window : auto, yes ou no ; wall : 0 ou 1)."""
    cfg = doc.Configuration
    cfg.Reference = ref
    cfg.Window = {"auto": 0, "yes": 1, "no": 2}[window]
    if wall is not None:
        cfg.Wall = wall
    if color is not None:
        cfg.Color = color
    doc.recompute()
    paint(doc)


def check(doc):
    """EN: List the anomalies of the current configuration (empty list = compliant).
    FR: Liste les anomalies de la configuration courante (liste vide = conforme)."""
    problems = []
    names = ["Body_solid", "Cover_solid", "Plate_solid"]
    if doc.Calc.win == 1:
        names += ["Glass_solid", "Ring_solid"]
    for name in names:
        shape = doc.getObject(name).Shape
        if not shape.isValid() or len(shape.Solids) != 1:
            problems.append("%s: valid=%s solids=%d" % (name, shape.isValid(), len(shape.Solids)))
        # EN: Each link must show its part where it was modelled.
        # FR: Chaque lien doit afficher sa pièce là où elle a été modélisée.
        link = doc.Assembly.getObject(name.split("_")[0])
        shown, modelled = Part.getShape(link).BoundBox, shape.BoundBox
        if abs(shown.ZMin - modelled.ZMin) > 0.5 or abs(shown.ZMax - modelled.ZMax) > 0.5:
            problems.append(tr("%s misplaced in assembly", "%s mal placé dans l'assemblage") % link.Label)
    # EN: Any object left in error by the last recompute.
    # FR: Tout objet resté en erreur après le dernier recalcul.
    problems += [tr("%s in error", "%s en erreur") % o.Name for o in doc.Objects
                 if "Invalid" in o.State or "Error" in o.State]
    if doc.Calc.threads < 5:
        problems.append(tr("fewer than 5 engaged threads", "moins de 5 filets en prise"))
    if doc.Calc.win == 1 and doc.Calc.dglass > doc.Calc.cid - 0.4:
        problems.append(tr("glass larger than the cover", "vitre plus grande que le couvercle"))
    return problems


def export_step(doc, path):
    """EN: Export only the fitted parts, once each, in the selected colour.
    FR: Exporte uniquement les pièces montées, une fois chacune, dans la teinte choisie."""
    import Import

    # EN: The assembly also holds hidden links, so plain copies go to a scratch document.
    # FR: L'assemblage contient des liens masqués : on copie les pièces dans un document temporaire.
    parts = ["Body", "Cover", "Plate"] + (["Glass", "Ring"] if doc.Calc.win == 1 else [])
    scratch = App.newDocument("Bartec_STEP", hidden=True, temp=True)
    copies = []
    for part in parts:
        copy = scratch.addObject("Part::Feature", part)
        copy.Shape = doc.getObject(part + "_solid").Shape
        if App.GuiUp:
            color = rgb(COLORS[doc.Configuration.Color])
            diffuse = {"Plate": (0.66, 0.68, 0.70), "Glass": (0.65, 0.85, 0.95)}.get(part, color)
            copy.ViewObject.ShapeColor = diffuse
        copies.append(copy)
    scratch.recompute()
    Import.export(copies, path)
    App.closeDocument(scratch.Name)
    App.setActiveDocument(doc.Name)


def export(doc, folder, name, step):
    """EN: Save the FCStd file and optionally a STEP file of the assembly.
    FR: Enregistre le fichier FCStd et, en option, un STEP de l'assemblage."""
    doc.saveAs(os.path.join(folder, name + ".FCStd"))
    if step:
        export_step(doc, os.path.join(folder, name + ".step"))


def parse_arguments():
    """EN: freecadcmd keeps command-line options for itself, so they come from BARTEC_ARGS.
    FR: freecadcmd garde les options de ligne de commande, elles viennent donc de BARTEC_ARGS."""
    import argparse
    import shlex

    parser = argparse.ArgumentParser(prog="bartec_gub", description="Bartec GUB / GUBW")
    parser.add_argument("--ref", choices=REFS, help="model / modèle (default GUB03)")
    parser.add_argument("--window", default="auto", choices=["auto", "yes", "no"], help="hublot")
    parser.add_argument("--color", default="2004", choices=["2004", "7047", "5012"], help="RAL")
    parser.add_argument("--pitch", type=float, help="thread pitch / pas (mm)")
    parser.add_argument("--param", action="append", default=[], metavar="name=value",
                        help="global parameter / paramètre global")
    parser.add_argument("--lang", choices=["en", "fr"], help="language / langue")
    parser.add_argument("--all", action="store_true", help="all 22 variants / les 22 variantes")
    parser.add_argument("--step", action="store_true", help="also STEP / aussi en STEP")
    parser.add_argument("--no-calibration", action="store_true", help="t = 10 mm")
    parser.add_argument("--out", help="output folder / dossier de sortie")
    args = parser.parse_args(shlex.split(os.environ.get("BARTEC_ARGS", ""), posix=os.name != "nt"))
    # EN: Reject unknown parameter names instead of silently ignoring them.
    # FR: Refuse les noms de paramètres inconnus au lieu de les ignorer.
    known = {p[0] for p in PARAMS}
    args.overrides = {}
    for item in args.param:
        key, _, value = item.partition("=")
        key = key if key.startswith("g_") else "g_" + key
        if key not in known:
            parser.error("unknown parameter / paramètre inconnu : %s (%s)" % (key, ", ".join(sorted(known))))
        args.overrides[key] = float(value)
    if args.pitch:
        args.overrides["g_pitch"] = args.pitch
    return args


def main():
    """EN: Entry point, both for the macro menu and for freecadcmd.
    FR: Point d'entrée, depuis le menu Macro comme depuis freecadcmd."""
    global LANG
    args = parse_arguments()
    LANG = args.lang or LANG
    # EN: Run on an already generated document (no arguments): just repaint it.
    # FR: Lancé sur un document déjà généré (sans argument) : on le repeint seulement.
    if App.GuiUp and not os.environ.get("BARTEC_ARGS") and is_ours(App.ActiveDocument):
        paint(App.ActiveDocument)
        say(tr("Styles applied; save the document to keep them.",
               "Styles appliqués ; enregistrez le document pour les conserver."))
        return
    # EN: Default output lives in the FreeCAD user data folder.
    # FR: La sortie par défaut est dans le dossier de données FreeCAD.
    folder = args.out or os.path.join(App.getUserAppDataDir(), "BartecGUB")
    os.makedirs(folder, exist_ok=True)
    doc = build(args.overrides, calibration=not args.no_calibration)
    if args.all:
        variants = [(ref, window) for ref in REFS for window in ("yes", "no")]
    else:
        variants = [(args.ref or "GUB03", args.window)]
    # EN: Select, verify and save each requested variant.
    # FR: Sélectionne, contrôle et enregistre chaque variante demandée.
    for ref, window in variants:
        select(doc, ref, window, color="RAL " + args.color)
        name = "Bartec_%s_%s" % (ref, "window" if doc.Calc.win == 1 else "solid")
        problems = check(doc)
        export(doc, folder, name, args.step)
        say("%s: %.2f kg, %s -> %s" % (name, doc.Report.B5, "OK" if not problems else "; ".join(problems),
                                       folder))
    if App.GuiUp:
        import FreeCADGui as Gui

        Gui.activeDocument().activeView().viewIsometric()
        Gui.SendMsgToActiveView("ViewFit")


# EN: BARTEC_IMPORT lets test scripts import this module without building anything.
# FR: BARTEC_IMPORT permet aux scripts de test d'importer ce module sans rien construire.
if __name__ in ("__main__", "bartec_gub") and not os.environ.get("BARTEC_IMPORT"):
    main()
