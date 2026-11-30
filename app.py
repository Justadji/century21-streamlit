"""Point d'entrée de l'application Streamlit : navigation entre les six pages.

Lancement, depuis ce dossier :
    streamlit run app.py
"""
from __future__ import annotations

import sys
from pathlib import Path

DOSSIER_APP = Path(__file__).resolve().parent
if str(DOSSIER_APP) not in sys.path:
    sys.path.insert(0, str(DOSSIER_APP))

import sklearn  # noqa: E402
import streamlit as st  # noqa: E402

from interface import appliquer_style, charger, signature_donnees  # noqa: E402

st.set_page_config(page_title="Appartements Century 21", page_icon=":material/apartment:", layout="wide")
appliquer_style()
st.logo(str(DOSSIER_APP / "assets" / "logo_ISSEA.png"), size="large")

# Rechargement automatique : toutes les 20 s, on compare l'empreinte des fichiers exportés par le notebook
# à celle de la session ; dès qu'elle change (nouvelle collecte), l'application se relance et relit tout.
# Placé avant charger() pour rester actif même si un fichier est momentanément illisible.
st.session_state["signature_donnees"] = signature_donnees()


@st.fragment(run_every="20s")
def surveiller_donnees() -> None:
    if signature_donnees() != st.session_state.get("signature_donnees"):
        st.rerun()


surveiller_donnees()

# Chargement : les caches sont indexés par fichier et date de modification, donc toujours à jour.
projet = charger()

pages = [
    st.Page("vues/accueil.py", title="Accueil", icon=":material/home:", default=True),
    st.Page("vues/collecte.py", title="Collecte des données", icon=":material/travel_explore:"),
    st.Page("vues/descriptive.py", title="Analyse descriptive", icon=":material/bar_chart:"),
    st.Page("vues/modelisation.py", title="Performances des modèles", icon=":material/monitoring:"),
    st.Page("vues/estimation.py", title="Estimer un prix", icon=":material/calculate:"),
    st.Page("vues/conclusion.py", title="Méthodologie et limites", icon=":material/menu_book:"),
]
page = st.navigation(pages)
with st.sidebar:
    st.markdown("**Appartements Century 21**")
    st.markdown("Web Scraping, ISSEA, ISE3 Data Science et Marketing")
    st.caption(f"Données collectées le {projet.date_collecte}")
    if projet.bundle.get("sklearn") != sklearn.__version__:
        st.warning(f"Modèle entraîné avec scikit-learn {projet.bundle.get('sklearn')}, "
                   f"application sous {sklearn.__version__}.", icon=":material/warning:")
page.run()
