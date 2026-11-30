"""Page « Accueil » : présentation du projet, du pipeline et de l'équipe."""
from __future__ import annotations

import base64
from html import escape

import streamlit as st

import interface as ui

projet = ui.charger()
d, j, m = projet.donnees, projet.journal, projet.metriques


@st.cache_data(show_spinner=False)
def _image_base64(chemin: str) -> str:
    with open(chemin, "rb") as f:
        return base64.b64encode(f.read()).decode()


# Silhouette d'immeubles dessinée en SVG (aucune image externe).
VILLE = (
    '<svg class="ville" viewBox="0 0 1200 70" preserveAspectRatio="none" fill="#FFFFFF">'
    '<rect x="0" y="40" width="70" height="30"/><rect x="80" y="18" width="50" height="52"/><rect x="140" y="30" width="80" height="40"/>'
    '<rect x="230" y="8" width="45" height="62"/><rect x="285" y="35" width="90" height="35"/><rect x="385" y="22" width="60" height="48"/>'
    '<rect x="455" y="45" width="70" height="25"/><rect x="535" y="12" width="55" height="58"/><rect x="600" y="32" width="85" height="38"/>'
    '<rect x="695" y="20" width="50" height="50"/><rect x="755" y="42" width="75" height="28"/><rect x="840" y="5" width="48" height="65"/>'
    '<rect x="898" y="28" width="90" height="42"/><rect x="998" y="16" width="58" height="54"/><rect x="1066" y="38" width="70" height="32"/>'
    '<rect x="1146" y="24" width="54" height="46"/></svg>'
)
logo = _image_base64(str(ui.DOSSIER_ASSETS / "logo_ISSEA.png"))
st.html(
    '<div class="heros">'
    f'{VILLE}<div class="contenu">'
    f'<img class="logo" alt="Logo de l\'ISSEA" src="data:image/png;base64,{logo}">'
    "<h1>Collecte des annonces d'appartements et prédiction du prix dans la région de Santa Clara</h1>"
    '<div class="sous">Application des méthodes de web scraping et d\'apprentissage automatique</div>'
    "</div></div>"
)

ETAPES = [
    ("⚙️", "Configuration des recherches"), ("🌐", "Collecte avec Selenium"), ("🔎", "Extraction BeautifulSoup"),
    ("🧹", "Nettoyage"), ("📊", "Analyse descriptive"), ("🤖", "Modélisation"), ("💻", "Application"),
]
morceaux = []
for i, (icone, libelle) in enumerate(ETAPES):
    if i:
        morceaux.append('<div class="fleche">→</div>')
    morceaux.append(f'<div class="etape"><div class="ico">{icone}</div><div class="lib">{escape(libelle)}</div></div>')
st.html(f'<div class="pipeline">{"".join(morceaux)}</div>')

ui.indicateurs([
    ("Cartes collectées", ui.fr_entier(j.get("cartes_extraites", 0)), "emeraude", f"sur {projet.n_listes} listes de résultats"),
    ("Annonces retenues", ui.fr_entier(len(d)), "indigo", "après dédoublonnage et nettoyage"),
    ("Villes · codes postaux", f"{d.city.nunique()} · {d.zip.nunique()}", "ambre", "condos et townhouses"),
    ("Erreur du modèle (test)", ui.fr_pct(m["mape_test"]), "rose", f"contre {ui.fr_pct(m['mape_test_ref'])} pour la règle prix/sq ft"),
])

encadrement = f" du {ui.ENCADRANT}" if ui.ENCADRANT else ""
st.html(
    '<div class="contexte">'
    f"Cette application a été réalisée dans le cadre du cours de {escape(ui.COURS)}{escape(encadrement)}, à l'Institut "
    f"Sous-régional de Statistique et d'Économie Appliquée (ISSEA) de Yaoundé, en {escape(ui.DATE_PROJET)}. Les annonces "
    "d'appartements (condos et townhouses) publiées sur le site century21.com ont été collectées automatiquement dans "
    f"{projet.villes_texte} de la Silicon Valley : {escape(', '.join(d.city.value_counts().index))}. Le site étant construit en JavaScript, la collecte "
    f"utilise un navigateur piloté par Selenium. Après nettoyage, {ui.fr_entier(len(d))} annonces ont servi à décrire le marché "
    "et à entraîner un modèle qui estime le prix demandé d'un appartement à partir de sa surface, de ses pièces, de son code "
    "postal et de son type."
    "</div>"
)

cartes = "".join(
    f'<div class="membre"><div class="avatar" style="background:{couleur}">{initiales}</div>'
    f'<div class="nom">{escape(nom)}</div>{f"<div class=role>{escape(role)}</div>" if role else ""}</div>'
    for nom, role, initiales, couleur in ui.MEMBRES
)
st.html(f'<div class="equipe">{cartes}</div>')
st.html('<div class="mention">Élèves ingénieurs statisticiens économistes (ISE), classe ISE3 Data Science et Marketing</div>')

ui.commentaire(projet, [
    "**Ce qui est présenté.** La page d'accueil rappelle le titre du projet, le cadre du cours, la chaîne de traitement "
    "suivie, de la configuration des recherches à l'application, et les chiffres clés du travail.",
    "**Comment la lire.** Les sept étapes se lisent de gauche à droite. Les pages du menu à gauche détaillent la collecte, "
    "le marché observé, les performances des modèles, l'estimation d'un prix et la méthodologie.",
    "**Erreur du modèle.** Il s'agit de la MAPE (erreur relative moyenne entre le prix prédit et le prix demandé), mesurée "
    f"sur {m['n_test']} annonces d'immeubles jamais vus pendant l'entraînement.",
])
