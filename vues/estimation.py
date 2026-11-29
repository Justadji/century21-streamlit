"""Page « Estimer un prix » : saisie d'un bien, prix estimé, fourchette et annonces comparables."""
from __future__ import annotations

from html import escape

import numpy as np
import streamlit as st

import interface as ui

projet = ui.charger()
b, donnees = projet.bundle, projet.donnees

ui.entete("Estimation du prix d'un appartement")

col_saisie, col_resultat = st.columns([1, 1.5], gap="large")
with col_saisie:
    with ui.carte("saisie", height="stretch"):
        st.subheader("Caractéristiques du bien", anchor=False)
        typ = st.segmented_control("Type de bien", b["types"], default=b["types"][0], format_func=ui.LIBELLES.get) or b["types"][0]
        zip_code = st.selectbox("Code postal", b["zips"], format_func=lambda z: f"{z} · {b['zip_ville'].get(z, '?')}")
        sqft = st.number_input("Surface (sq ft)", min_value=200, max_value=6000, value=1000, step=50)
        c1, c2 = st.columns(2)
        beds = c1.number_input("Chambres", min_value=0, max_value=8, value=2, step=1)
        baths = c2.number_input("Salles de bain", min_value=1.0, max_value=8.0, value=2.0, step=0.5)
        st.caption(f"{ui.fr_entier(sqft)} sq ft ≈ {ui.fr_entier(sqft * 0.092903)} m²")

prix, bas, haut = ui.predire(projet, typ, zip_code, sqft, beds, baths)
n_zip = int(((donnees.zip == str(zip_code)) & (donnees.property_type == typ)).sum())
med_zip = donnees.loc[(donnees.zip == str(zip_code)) & (donnees.property_type == typ), "price_sqft"].median()

with col_resultat:
    with ui.carte("resultat", ton="indigo", height="stretch"):
        st.html(
            '<div class="prix-estime"><div class="lib">Prix demandé estimé</div>'
            f'<div class="val">{escape(ui.usd(prix))}</div>'
            f'<div class="fourchette">Fourchette à 80 % : <b>{escape(ui.usd(bas))}</b> à <b>{escape(ui.usd(haut))}</b></div></div>'
        )
        ui.indicateurs([
            ("Par pied carré", f"{ui.fr_entier(prix / sqft)} $", "emeraude"),
            ("Médiane du code postal", f"{ui.fr_entier(med_zip)} $" if not np.isnan(med_zip) else "–", "ambre",
             f"{n_zip} annonce(s) de ce type"),
        ])
        plage = b["plages"].get(typ, {})
        if plage and not (plage["sqft"][0] <= sqft <= plage["sqft"][1]):
            st.warning(f"Surface hors de la plage observée pour ce type ({ui.fr_entier(plage['sqft'][0])} à "
                       f"{ui.fr_entier(plage['sqft'][1])} sq ft) : estimation peu fiable.", icon=":material/warning:")
        if plage and not (plage["beds"][0] <= beds <= plage["beds"][1]):
            st.warning(f"Nombre de chambres hors de la plage observée ({plage['beds'][0]:.0f} à {plage['beds'][1]:.0f}).",
                       icon=":material/warning:")
        if n_zip < 5:
            st.info(f"Seulement {n_zip} annonce(s) de ce type dans le code postal {zip_code} : l'effet du quartier est "
                    "mal connu du modèle.", icon=":material/info:")

sous = donnees[donnees.property_type == typ]
with ui.carte("position", ton="ambre"):
    st.subheader("Position de l'estimation parmi les annonces", anchor=False)
    ui.afficher(ui.nuage_estimation(sous.dropna(subset=["sqft", "price"]), zip_code, sqft, prix, bas, haut), "position")

with ui.carte("proches"):
    st.subheader("Annonces les plus comparables", anchor=False)
    d = sous.copy()
    d["distance"] = (np.abs(np.log(sqft / d.sqft)) + 0.15 * np.abs(beds - d.beds.fillna(beds))
                     + 0.15 * np.abs(baths - d.baths.fillna(baths)) + 0.30 * (d.zip != str(zip_code)))
    proches = d.sort_values("distance").head(8)[["price", "sqft", "beds", "baths", "zip", "status", "address", "url"]]
    st.dataframe(proches, hide_index=True, column_config={
        "price": st.column_config.NumberColumn("Prix demandé ($)", format="%d"),
        "sqft": st.column_config.NumberColumn("Surface (sq ft)", format="%d"),
        "beds": "Chambres", "baths": "Salles de bain", "zip": "Code postal", "status": "Statut",
        "address": "Adresse", "url": st.column_config.LinkColumn("Fiche", display_text="Ouvrir")})

ui.commentaire(projet, [
    f"**Ce qui est présenté.** Le prix demandé estimé par le modèle {b['nom_modele']} pour le bien saisi, avec une fourchette, "
    "sa position parmi les annonces du même type et les huit annonces les plus comparables.",
    "**Fourchette.** Elle vient des erreurs hors échantillon du modèle (10e et 90e centiles) : pour dix biens semblables, "
    "environ huit ont un prix demandé dans cette fourchette.",
    "**Annonces comparables.** La proximité combine l'écart de surface (en log), de chambres, de salles de bain et un malus si le "
    "code postal diffère. Les annonces « Pending » sont incluses ; leur prix peut ne plus être à jour.",
    "**Avertissement.** Estimation indicative fondée sur des prix demandés ; elle ne remplace pas l'avis d'un professionnel.",
])
