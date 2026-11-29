"""Page « Analyse descriptive » : prix, surfaces, villes, codes postaux et qualité des données."""
from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st

import interface as ui

projet = ui.charger()
donnees = projet.donnees

ui.entete("Analyse descriptive du marché des appartements")

f1, f2 = st.columns([2, 1])
villes = f1.multiselect("Villes", sorted(donnees.city.unique()), default=sorted(donnees.city.unique()))
types = f2.multiselect("Types de bien", ["condos", "townhouses"], default=["condos", "townhouses"],
                       format_func=ui.LIBELLES.get)
d = donnees[donnees.city.isin(villes) & donnees.property_type.isin(types)].copy()
if d.empty:
    st.warning("Aucune annonce pour cette sélection.", icon=":material/filter_alt_off:")
    st.stop()

ui.indicateurs([
    ("Annonces", ui.fr_entier(len(d)), "emeraude", f"{d.city.nunique()} ville(s), {d.zip.nunique()} codes postaux"),
    ("Prix médian", ui.usd(d.price.median()), "indigo", f"Q1 {ui.usd(d.price.quantile(.25))} · Q3 {ui.usd(d.price.quantile(.75))}"),
    ("Surface médiane (sq ft)", ui.fr_entier(d.sqft.median()), "ambre", f"≈ {ui.fr_entier(d.sqft.median() * 0.092903)} m²"),
    ("Prix/sq ft médian", f"{ui.fr_entier(d.price_sqft.median())} $", "rose",
     f"{ui.fr_pct(100 * (d.status == 'Pending').mean(), 0)} d'annonces « Pending »"),
])

col_a, col_b = st.columns(2, gap="large")
with col_a:
    with ui.carte("prix_lin"):
        st.subheader("Distribution des prix demandés", anchor=False)
        ui.afficher(ui.histogramme_prix(d, log=False), "prix_lin")
with col_b:
    with ui.carte("prix_log", ton="indigo"):
        st.subheader("Les mêmes prix en échelle logarithmique", anchor=False)
        ui.afficher(ui.histogramme_prix(d, log=True), "prix_log")

col_a, col_b = st.columns([1.25, 1], gap="large")
with col_a:
    with ui.carte("nuage", ton="ambre", height="stretch"):
        st.subheader("Prix et surface", anchor=False)
        ui.afficher(ui.nuage_prix_surface(d), "nuage")
        corr = np.corrcoef(np.log(d.sqft), np.log(d.price))[0, 1] if len(d) > 2 else np.nan
        st.caption(f"Corrélation entre log(surface) et log(prix) : {ui.fr_nombre(corr, 2)}.")
with col_b:
    with ui.carte("correlations", height="stretch"):
        st.subheader("Corrélations de rang (Spearman)", anchor=False)
        noms = {"price": "Prix", "sqft": "Surface", "beds": "Chambres", "baths": "Sdb", "price_sqft": "Prix/sq ft"}
        cm = d[list(noms)].corr(method="spearman").rename(index=noms, columns=noms)
        ui.afficher(ui.matrice_correlation(cm), "correlations")

with ui.carte("boites", ton="indigo"):
    st.subheader("Prix au pied carré par ville", anchor=False)
    ui.afficher(ui.boites_prix_sqft(d), "boites")

col_a, col_b = st.columns(2, gap="large")
with col_a:
    with ui.carte("zips", ton="rose", height="stretch"):
        st.subheader("Codes postaux les plus chers au pied carré", anchor=False)
        z = (d.groupby("zip").agg(prix_sqft=("price_sqft", "median"), n=("price", "size"),
                                  ville=("city", lambda s: s.mode().iloc[0])).reset_index())
        z = z[z.n >= 5].sort_values("prix_sqft", ascending=False).head(12)
        if len(z):
            ui.afficher(ui.barres_horizontales(
                (z.zip + " · " + z.ville).tolist(), z.prix_sqft.tolist(), ui.BLEU, "Prix/sq ft médian ($)",
                [f"{ui.fr_entier(v)} $ ({n})" for v, n in zip(z.prix_sqft, z.n)], 34,
                "%{y} : %{x:,.0f} $/sq ft"), "zips")
            st.caption("Codes postaux d'au moins 5 annonces ; entre parenthèses, le nombre d'annonces.")
        else:
            st.info("Aucun code postal ne compte au moins 5 annonces dans cette sélection.")
with col_b:
    with ui.carte("chambres", ton="ambre", height="stretch"):
        st.subheader("Nombre de chambres", anchor=False)
        ch = d.dropna(subset=["beds"]).groupby(["property_type", "beds"]).size().reset_index(name="n")
        ch["beds"] = ch.beds.astype(int).astype(str)
        ui.afficher(ui.barres_groupees_types(ch, "beds", "n", "Chambres", "Annonces", hauteur=420), "chambres")

with ui.carte("synthese"):
    st.subheader("Synthèse par ville et par type", anchor=False)
    resume = (d.groupby(["city", "property_type"])
              .agg(n=("price", "size"), prix=("price", "median"), surface=("sqft", "median"),
                   psf=("price_sqft", "median")).reset_index().sort_values("n", ascending=False))
    st.table(pd.DataFrame({
        "Ville": resume.city, "Type": resume.property_type.map(ui.LIBELLES), "Annonces": resume.n.map(ui.fr_entier),
        "Prix médian": resume.prix.map(ui.usd), "Surface médiane (sq ft)": resume.surface.map(ui.fr_entier),
        "Prix/sq ft médian": resume.psf.map(ui.usd),
    }).set_index(["Ville", "Type"]))

with st.expander("Statistiques détaillées et valeurs manquantes", icon=":material/table_chart:"):
    variables = {"price": "Prix ($)", "sqft": "Surface (sq ft)", "beds": "Chambres", "baths": "Salles de bain",
                 "price_sqft": "Prix/sq ft ($)"}
    synth = d[list(variables)].describe().T
    synth["manquantes"] = d[list(variables)].isna().sum()
    synth["asymétrie"] = d[list(variables)].skew()
    synth.index = [variables[i] for i in synth.index]
    synth = synth.rename(columns={"count": "n", "mean": "moyenne", "std": "écart-type", "25%": "Q1", "50%": "médiane", "75%": "Q3"})
    st.dataframe(synth.round(2))
    statuts = d.status.value_counts()
    st.markdown("**Statut des annonces** : " + " · ".join(f"{k} {ui.fr_entier(v)}" for k, v in statuts.items()))

with st.expander("Données nettoyées", icon=":material/dataset:"):
    st.dataframe(d.drop(columns=["details_brut", "key"], errors="ignore"), hide_index=True,
                 column_config={"url": st.column_config.LinkColumn("Fiche", display_text="Ouvrir")})
    st.download_button("Télécharger la sélection (CSV)", d.to_csv(index=False).encode("utf-8"),
                       "annonces_selection.csv", "text/csv", icon=":material/download:")

ui.commentaire(projet, [
    f"**Ce qui est présenté.** Les {ui.fr_entier(len(d))} annonces de la sélection : distribution des prix, lien entre prix "
    "et surface, prix au pied carré par ville et par code postal, nombre de chambres. Les filtres en haut de page "
    "s'appliquent à tous les graphiques.",
    f"**Comment lire.** Le prix est très étiré vers les valeurs élevées (asymétrie de {ui.fr_nombre(d.price.skew(), 2)}) ; "
    "en échelle logarithmique, sa distribution devient beaucoup plus symétrique, d'où l'utilisation du log du prix comme cible "
    "du modèle. Dans les boîtes, le trait central est la médiane, la boîte va du premier au troisième quartile et les points "
    "isolés sont les valeurs extrêmes.",
    "**Corrélation de Spearman.** Elle porte sur les rangs : elle mesure si deux variables évoluent dans le même sens, sans "
    "être dominée par quelques biens très chers. À surface égale, l'écart de prix qui reste vient surtout de la localisation.",
])
