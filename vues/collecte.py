"""Page « Collecte des données » : sources, bilan par liste, nettoyage et précautions."""
from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st

import interface as ui

projet = ui.charger()
j = projet.journal
params = projet.manifest.get("parametres", {})

ui.entete("Collecte automatique des annonces sur century21.com")

ui.indicateurs([
    ("Listes parcourues", ui.fr_entier(projet.n_listes), "emeraude", f"{len(projet.villes_cibles)} villes × {projet.n_types} types, plus des codes postaux"),
    ("Cartes extraites", ui.fr_entier(j.get("cartes_extraites", 0)), "ambre", "avant dédoublonnage"),
    ("Annonces retenues", ui.fr_entier(j.get("apres_retrait_prix_aberrants", len(projet.donnees))), "indigo"),
    ("Pause entre deux actions", f"{params.get('pause_s', '–')} s", "rose",
     f"{params.get('max_pages', '–')} pages et {params.get('max_scrolls', '–')} défilements au plus"),
])

col_a, col_b = st.columns([1, 1.15], gap="large")
with col_a:
    with ui.carte("methode", height="stretch"):
        st.subheader("Pourquoi Selenium ?", anchor=False)
        st.markdown(
            "Les pages de résultats de century21.com sont construites par JavaScript (application React) : le HTML renvoyé "
            "par une simple requête `requests` ne contient qu'un conteneur vide. Selenium pilote un vrai navigateur :\n"
            "1. ouverture de l'URL de recherche (ville ou code postal, type de bien) ;\n"
            "2. attente explicite de l'affichage des cartes d'annonces ;\n"
            "3. défilement jusqu'à ce que le nombre de cartes ne bouge plus ;\n"
            "4. passage à la page suivante, en attendant que l'ancienne page disparaisse ;\n"
            "5. mise en cache du HTML rendu, pour relancer le notebook sans retélécharger."
        )
with col_b:
    with ui.carte("structure", ton="indigo", height="stretch"):
        st.subheader("Structure HTML d'une carte d'annonce", anchor=False)
        st.html('<div class="code-carte">li.container-card\n'
                '└── a.single-property-info           → lien vers la fiche\n'
                '    └── div.bottom-container\n'
                '        ├── div.price-line             → "$699,988  Active"\n'
                '        ├── div.property-details-line  → "2 beds 2 baths 946 sq. ft."\n'
                '        ├── h3.address                 → "2250 Monroe St #391, Santa Clara, CA 95050"\n'
                '        └── div.additional-property-info → "MLS# ML82065328  Listed by …"</div>')
        st.markdown("Chaque champ est lu avec BeautifulSoup puis découpé par expressions régulières "
                    "(prix, statut, chambres, salles de bain avec décimales, surface, MLS, agence).")

if j.get("cartes_par_source"):
    with ui.carte("sources", ton="ambre"):
        st.subheader("Cartes extraites par ville et par type de bien", anchor=False)
        cps = pd.DataFrame([(*k.split(" | ")[:2], v) for k, v in j["cartes_par_source"].items()],
                           columns=["city", "property_type", "cartes"])
        ordre = cps.groupby("city").cartes.sum().sort_values().index.tolist()
        cps["city"] = pd.Categorical(cps.city, ordre, ordered=True)
        ui.afficher(ui.barres_groupees_types(cps.sort_values("city"), "city", "cartes", "Cartes extraites (avant dédoublonnage)",
                                             "", horizontal=True, hauteur=380), "sources")

def record_prix_sqft() -> str:
    """Phrase sur la plus forte valeur de prix/sq ft écartée, calculée sur les données brutes."""
    if projet.brut is None or not {"price", "sqft"} <= set(projet.brut.columns):
        return ""
    v = (projet.brut.price / projet.brut.sqft).dropna().drop_duplicates().nlargest(2)
    if len(v) < 2 or v.iloc[0] <= 2000:
        return ""
    return (f" La plus forte valeur écartée atteignait {ui.fr_entier(v.iloc[0])} $/sq ft, "
            f"{ui.fr_nombre(v.iloc[0] / v.iloc[1], 1)} fois la suivante.")


etapes = [("Cartes extraites", "cartes_extraites"), ("Après dédoublonnage", "apres_dedoublonnage"),
          ("Sans parcelle ni prix manquant", "apres_retrait_parcelles_et_sans_prix"),
          (f"Dans les {projet.villes_texte}", "apres_retrait_hors_zone"), ("Sans prix aberrant", "apres_retrait_prix_aberrants")]
etapes = [(lib, j[k]) for lib, k in etapes if k in j]
if etapes:
    col_g, col_d = st.columns([1.3, 1], gap="large")
    with col_g:
        with ui.carte("entonnoir", height="stretch"):
            st.subheader("Du brut au nettoyé", anchor=False)
            ui.afficher(ui.entonnoir(etapes), "entonnoir")
    with col_d:
        with ui.carte("regles", ton="rose", height="stretch"):
            st.subheader("Règles de nettoyage", anchor=False)
            st.markdown(
                "- **Doublons** : une annonce peut apparaître dans plusieurs listes (ville et code postal) ; clé = numéro MLS, "
                "à défaut l'URL de la fiche.\n"
                "- **Hors champ** : parcelles (« Apn », surface en acres) et annonces sans prix.\n"
                f"- **Hors zone** : annonces mises en avant situées hors des {projet.villes_texte}.\n"
                "- **Prix aberrants** : prix < 100 000 $ ou prix/sq ft hors de 100 à 2 000 $ (loyers mensuels, erreurs de saisie)."
                + record_prix_sqft()
            )

if projet.stats_collecte:
    s = pd.DataFrame(projet.stats_collecte).T.reset_index().rename(columns={"index": "liste"})
    for col in ["total_declare", "cartes", "pages"]:
        if col in s:
            s[col] = pd.to_numeric(s[col], errors="coerce")
    drapeaux = [c for c in ["plafond_site", "plafond_pages", "plafond_defilement"] if c in s]
    s["tronquee"] = s[drapeaux].fillna(False).astype(bool).any(axis=1) if drapeaux else False
    for r in s[s.tronquee].itertuples():
        st.warning(
            f"Liste tronquée par le site : **{r.liste}**, {ui.fr_entier(r.cartes)} cartes affichées sur "
            f"{ui.fr_entier(r.total_declare)} annoncées. Elle a été complétée par des recherches par code postal ; "
            "les doublons sont ensuite retirés par numéro MLS.", icon=":material/warning:")
    with st.expander("Bilan détaillé des listes de résultats", icon=":material/table_chart:"):
        s["Type de liste"] = np.where(s.liste.str.count(r"\|") >= 2, "par code postal", "par ville")
        st.dataframe(s[["liste", "Type de liste", "total_declare", "cartes", "pages", "tronquee"]], hide_index=True,
                     column_config={"liste": "Liste (ville | type | code postal)", "total_declare": "Annoncées",
                                    "cartes": "Collectées", "pages": "Pages", "tronquee": "Tronquée"})

with st.expander("Précautions éthiques et techniques", icon=":material/gavel:"):
    st.markdown(
        "- **robots.txt** lu avant la collecte : les URL interdites aux robots génériques sont ignorées.\n"
        "- **Volume modéré** : pause entre les pages, nombre de pages plafonné, aucun contournement de blocage anti-robot.\n"
        "- **Usage pédagogique** de données publiques d'annonces ; les prix sont des prix demandés.\n"
        "- **Traçabilité** : `manifest.json` enregistre les URL, les paramètres, la date et le journal de nettoyage."
    )

ui.commentaire(projet, [
    "**Ce qui est présenté.** La méthode de collecte, la structure HTML exploitée, le volume extrait par ville et par type, "
    "puis le nombre d'annonces conservées après chaque étape de nettoyage.",
    "**Comment lire.** Dans l'entonnoir, chaque barre donne le nombre d'annonces restantes et, entre parenthèses, le nombre "
    "retiré par l'étape. Le dédoublonnage retire le plus de lignes, car les recherches par ville et par code postal se recouvrent.",
    "**Calcul.** Les chiffres sont lus dans `manifest.json` et `stats_collecte.json`, écrits par le notebook au moment de la collecte.",
])
