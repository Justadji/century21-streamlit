"""Page « Performances des modèles » : validation croisée, test, erreurs et coefficients."""
from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st

import interface as ui

projet = ui.charger()
M, retenu = projet.metriques, projet.bundle["nom_modele"]

ui.entete("Évaluation comparative des modèles de prédiction du prix")

with st.spinner("Validation croisée des six modèles (une seule fois, puis gardée en cache)…"):
    cv, plis, test, taille = ui.evaluer_modeles(projet.donnees)
r_cv, r_test = cv.set_index("modele"), test.set_index("modele")

ui.indicateurs([
    ("MAPE sur le test", ui.fr_pct(M["mape_test"]), "indigo",
     f"IC 95 % : {ui.fr_pct(M['ic_test'][0])} à {ui.fr_pct(M['ic_test'][1])}"),
    ("Gain sur la règle prix/sq ft", ui.fr_ecart(M["mape_test"] - M["mape_test_ref"]), "emeraude",
     f"règle métier : {ui.fr_pct(M['mape_test_ref'])}"),
    ("R² sur le log du prix (test)", ui.fr_nombre(r_test.loc[retenu, "R2_log"], 2), "ambre"),
    ("Erreur moyenne en dollars (test)", ui.usd(r_test.loc[retenu, "MAE_$"]), "rose", "MAE"),
])

ecart = abs(r_cv.loc[retenu, "MAPE_%"] - M["mape_cv"])
if ecart < 0.05:
    st.success(f"Contrôle de reproductibilité : la MAPE recalculée en validation croisée pour {retenu} "
               f"({ui.fr_pct(M['mape_cv'], 2)}) est identique à celle du notebook.", icon=":material/verified:")
else:
    st.warning(f"La MAPE recalculée diffère de {ui.fr_nombre(ecart, 2)} point de celle du notebook : vérifier que "
               "`c21_nettoye.csv` et le modèle viennent de la même exécution.", icon=":material/warning:")

col_g, col_d = st.columns([1.2, 1], gap="large")
with col_g:
    with ui.carte("comparaison", height="stretch"):
        st.subheader("Six modèles comparés en validation croisée", anchor=False)
        ui.afficher(ui.points_modeles(cv, plis, retenu), "comparaison")
        st.caption("Gros point : MAPE moyenne sur les 5 plis, avec ± un écart-type ; points gris : chaque pli. "
                   "Ambre : références naïves ; vert foncé : modèle retenu.")
with col_d:
    with ui.carte("modeles", ton="indigo", height="stretch"):
        st.subheader("Les modèles", anchor=False)
        st.markdown(
            "- **Prix médian** : prédit toujours le prix médian de l'entraînement.\n"
            "- **Prix/sq ft × surface** : prix médian au pied carré multiplié par la surface, la règle d'un agent immobilier.\n"
            "- **Ridge** : régression linéaire pénalisée (L2) ; coefficients interprétables.\n"
            "- **Forêt aléatoire** : 300 arbres moyennés ; capte non-linéarités et interactions.\n"
            "- **Gradient boosting** : arbres construits successivement pour corriger les erreurs.\n"
            "- **Vote Ridge + forêt** : moyenne des deux prédictions."
        )
        candidats = cv[~cv.modele.str.startswith("Baseline")].reset_index(drop=True)
        if len(candidats) > 1:
            av = candidats.loc[1, "MAPE_%"] - candidats.loc[0, "MAPE_%"]
            proche = av < candidats.loc[0, "MAPE_ecart_type"]
            st.markdown(
                f"**{ui.NOMS_MODELES[candidats.loc[0, 'modele']]}** devance **{ui.NOMS_MODELES[candidats.loc[1, 'modele']]}** "
                f"de {ui.fr_nombre(av, 1)} point"
                + (", moins que la variation entre plis : les deux modèles sont proches, et le plus simple est retenu."
                   if proche else "."))

col_g, col_d = st.columns([1.2, 1], gap="large")
if projet.pred_test is not None:
    p = projet.pred_test.copy()
    p["erreur_abs"] = p["erreur_%"].abs()
    with col_g:
        with ui.carte("predit_reel", ton="ambre", height="stretch"):
            st.subheader("Prix prédit contre prix réel (test)", anchor=False)
            ui.afficher(ui.predit_contre_reel(p), "predit_reel")
    with col_d:
        with ui.carte("erreurs", height="stretch"):
            st.subheader("Distribution des erreurs (test)", anchor=False)
            ui.afficher(ui.histogramme_erreurs(p["erreur_%"]), "erreurs")

    ui.indicateurs([
        ("Erreur médiane", ui.fr_pct(p.erreur_abs.median()), "emeraude"),
        ("Prédites à moins de 10 %", ui.fr_pct(100 * (p.erreur_abs <= 10).mean(), 0), "indigo"),
        ("Prédites à moins de 20 %", ui.fr_pct(100 * (p.erreur_abs <= 20).mean(), 0), "ambre"),
        ("Erreur au-delà de 30 %", ui.fr_pct(100 * (p.erreur_abs > 30).mean(), 0), "rose", f"sur {len(p)} annonces de test"),
    ])

    with ui.carte("par_ville", ton="indigo"):
        st.subheader("Erreur selon la ville et la visibilité de l'adresse (test)", anchor=False)
        c1, c2 = st.columns([1.4, 1], gap="large")
        pv = p.groupby("city").agg(mape=("erreur_abs", "mean"), n=("reel", "size")).sort_values("mape", ascending=False)
        with c1:
            ui.afficher(ui.barres_horizontales(
                pv.index.tolist(), pv.mape.tolist(), ui.BLEU, "MAPE (%)",
                [f"{ui.fr_pct(v)} ({n})" for v, n in zip(pv.mape, pv.n)], 42, "%{y} : %{x:.1f} %"), "par_ville")
        if "address_masquee" in p:
            pm = (p.assign(a=np.where(p.address_masquee.astype(str).str.lower() == "true", "Adresse masquée", "Adresse visible"))
                  .groupby("a").agg(mape=("erreur_abs", "mean"), n=("reel", "size")).sort_values("mape", ascending=False))
            with c2:
                ui.afficher(ui.barres_horizontales(
                    pm.index.tolist(), pm.mape.tolist(), ui.ORANGE, "MAPE (%)",
                    [f"{ui.fr_pct(v)} ({n})" for v, n in zip(pm.mape, pm.n)], 60, "%{y} : %{x:.1f} %"), "masquee")
        st.caption("Entre parenthèses, le nombre d'annonces de test : avec peu d'annonces, la moyenne est très incertaine.")

coefs = ui.coefficients_ridge(projet.bundle["modele"]) if retenu == "Ridge" else None
if coefs is not None:
    col_g, col_d = st.columns([1, 1.4], gap="large")
    with col_g:
        with ui.carte("coef_num", height="stretch"):
            st.subheader("Effet des variables numériques", anchor=False)
            st.table(pd.DataFrame({
                "Variable": coefs.variable[:3],
                "Effet d'un écart-type de plus": [ui.fr_ecart(e).replace(" pt", " %") for e in coefs.effet[:3]],
            }).set_index("Variable"))
            st.markdown("À chambres et salles de bain égales, la surface pèse de loin le plus. À surface égale, une pièce de "
                        "plus signifie des pièces plus petites : son effet propre reste faible.")
    with col_d:
        with ui.carte("coef_cat", ton="indigo", height="stretch"):
            st.subheader("Codes postaux et type : effets les plus marqués", anchor=False)
            cat = coefs.iloc[3:].sort_values("effet")
            cat = pd.concat([cat.head(7), cat.tail(7)]).drop_duplicates()
            ui.afficher(ui.barres_effets(cat), "coef_cat")

with st.expander("Scores détaillés de tous les modèles", icon=":material/table_chart:"):
    st.markdown("**Validation croisée** (5 plis groupés par immeuble, sur 80 % des immeubles)")
    st.table(pd.DataFrame({
        "Modèle": cv.modele.map(ui.NOMS_MODELES), "MAPE": cv["MAPE_%"].map(lambda v: ui.fr_pct(v, 2)),
        "Écart-type entre plis": cv.MAPE_ecart_type.map(lambda v: ui.fr_nombre(v, 2)),
        "MAE": cv["MAE_$"].map(ui.usd), "R² (log)": cv.R2_log.map(lambda v: ui.fr_nombre(v, 3)),
    }).set_index("Modèle"))
    t = test.sort_values("MAPE_%")
    st.markdown("**Test** (pour information : le choix a été fait en validation croisée, avant d'ouvrir le test)")
    st.table(pd.DataFrame({
        "Modèle": t.modele.map(ui.NOMS_MODELES), "MAPE": t["MAPE_%"].map(lambda v: ui.fr_pct(v, 2)),
        "MAE": t["MAE_$"].map(ui.usd), "R² (log)": t.R2_log.map(lambda v: ui.fr_nombre(v, 3)),
    }).set_index("Modèle"))
    if projet.pred_test is not None:
        st.markdown("**Les dix plus grosses erreurs du test**")
        st.dataframe(p.sort_values("erreur_abs", ascending=False).head(10)
                     [["address", "city", "property_type", "status", "sqft", "beds", "baths", "reel", "predit", "erreur_%"]].round(1),
                     hide_index=True)

ui.commentaire(projet, [
    f"**Ce qui est présenté.** {ui.fr_entier(taille['annonces'])} annonces réparties dans {ui.fr_entier(taille['immeubles'])} "
    f"immeubles. 20 % des immeubles ({ui.fr_entier(taille['test'])} annonces) forment le jeu de test, ouvert une seule fois ; "
    f"les six modèles sont comparés par validation croisée à 5 plis sur les {ui.fr_entier(taille['dev'])} autres annonces.",
    "**Pourquoi grouper par immeuble.** Plusieurs appartements d'un même immeuble ont des surfaces et des prix presque "
    "identiques. Les séparer entre entraînement et test reviendrait à montrer la réponse au modèle et gonflerait ses scores.",
    "**Comment lire.** La MAPE est l'écart relatif moyen entre prix prédit et prix demandé : plus elle est basse, mieux c'est. "
    "Dans le nuage, un point sur la diagonale est parfaitement prédit. Les effets sont calculés par exp(coefficient) − 1 et se "
    "lisent « toutes choses égales par ailleurs », par rapport à la moyenne des codes postaux.",
    "**Calcul.** La validation croisée est recalculée par l'application avec le même découpage et les mêmes graines que le "
    "notebook ; les prédictions de test viennent de `predictions_test.csv`.",
])
