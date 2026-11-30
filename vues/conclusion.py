"""Page « Méthodologie et limites » : étapes de l'étude, bilan, limites et pistes."""
from __future__ import annotations

import streamlit as st

import interface as ui

projet = ui.charger()
d, j, M, b = projet.donnees, projet.journal, projet.metriques, projet.bundle
q10, q90 = b["residus_log"]["q10"], b["residus_log"]["q90"]

ui.entete("Méthodologie de l'étude et limites des résultats")

ETAPES = [
    ("1. Collecte", "emeraude", [
        f"{projet.n_listes} listes de résultats de century21.com ({len(projet.villes_cibles)} villes × condos et townhouses"
        + (f", plus des codes postaux de {', '.join(projet.villes_completees)})." if projet.villes_completees else ")."),
        "Selenium pour le rendu JavaScript, défilement jusqu'à stabilité, pagination, cache du HTML rendu.",
        f"{ui.fr_entier(j.get('cartes_extraites', 0))} cartes extraites le {projet.date_collecte}.",
    ]),
    ("2. Nettoyage", "indigo", [
        "Dédoublonnage par numéro MLS (à défaut, URL de la fiche).",
        f"Retrait des parcelles, des annonces sans prix et hors des {projet.villes_texte}.",
        f"Prix aberrants écartés par règle métier : {ui.fr_entier(len(d))} annonces retenues.",
    ]),
    ("3. Variables", "ambre", [
        "Cible : logarithme du prix demandé (écarts relatifs, distribution plus symétrique).",
        "Surface (en log), chambres, salles de bain ; code postal et type en one-hot, codes rares regroupés.",
        "Imputation par la médiane, apprise dans chaque pli.",
    ]),
    ("4. Modèles", "emeraude", [
        "Deux références : prix médian et prix/sq ft médian × surface.",
        "Ridge, forêt aléatoire, gradient boosting et vote Ridge + forêt.",
        f"Modèle retenu : {b['nom_modele']}, choisi sur la MAPE de validation croisée.",
    ]),
    ("5. Évaluation", "indigo", [
        "Test = 20 % des immeubles, ouvert une seule fois ; validation croisée à 5 plis groupés par immeuble.",
        f"MAPE de {ui.fr_pct(M['mape_cv'])} en validation croisée et {ui.fr_pct(M['mape_test'])} sur le test "
        f"(IC 95 % : {ui.fr_pct(M['ic_test'][0])} à {ui.fr_pct(M['ic_test'][1])}).",
        f"Fourchette à 80 % : prix prédit × {ui.fr_nombre(2.718281828 ** q10, 2)} à × {ui.fr_nombre(2.718281828 ** q90, 2)}.",
    ]),
    ("6. Application", "ambre", [
        "Application Streamlit en six pages, alimentée par les fichiers exportés du notebook.",
        "Le modèle n'est pas réentraîné : il est chargé depuis `modele_prix.joblib`.",
        "La validation croisée est recalculée pour vérifier la reproductibilité.",
    ]),
]
for debut in range(0, len(ETAPES), 3):
    for colonne, (titre, ton, puces) in zip(st.columns(3, gap="large"), ETAPES[debut:debut + 3]):
        with ui.carte(f"etape_{titre[0]}", colonne, ton=ton, height="stretch"):
            st.subheader(titre, anchor=False)
            st.markdown("\n".join(f"- {p}" for p in puces))

with ui.carte("bilan", ton="indigo"):
    st.subheader("Conclusion", anchor=False)
    st.markdown(
        f"La collecte automatisée a permis de constituer un jeu de {ui.fr_entier(len(d))} annonces propres et traçables à partir "
        f"d'un site entièrement dynamique. Le prix médian observé est de {ui.usd(d.price.median())} pour "
        f"{ui.fr_entier(d.sqft.median())} sq ft, et la localisation fait fortement varier le prix au pied carré. "
        f"Le modèle {b['nom_modele']} réduit l'erreur relative de {ui.fr_pct(M['mape_test_ref'])} à {ui.fr_pct(M['mape_test'])} "
        "sur des immeubles jamais vus, par rapport à la règle « prix/sq ft × surface » : un modèle linéaire simple suffit "
        "à faire mieux que la règle métier, sans que les modèles plus complexes n'apportent de gain net."
    )

st.subheader("Limites", anchor=False)
limites = [
    ("Prix demandés", "Ce sont les prix affichés par les vendeurs, pas les prix de vente ; une partie des annonces sont « Pending »."),
    ("Instantané", f"Les données décrivent le marché au {projet.date_collecte}. Le modèle vieillit avec le marché."),
    ("Échantillon déséquilibré",
     f"{d.city.value_counts().index[0]} domine l'échantillon ({ui.fr_entier(d.city.value_counts().iloc[0])} annonces sur "
     f"{ui.fr_entier(len(d))}) ; {projet.ville_la_moins_fournie[0]} n'en compte que {ui.fr_entier(projet.ville_la_moins_fournie[1])}."),
    ("Variables absentes", "Étage, année de construction, état, charges de copropriété et parking ne figurent pas sur les cartes."),
    ("Domaine de validité", f"{projet.villes_texte.capitalize()}, deux types de bien et les plages de surfaces observées ; hors de ce cadre, l'estimation est peu fiable."),
    ("Fragilité du scraping", "Une modification de la structure HTML du site obligerait à mettre à jour les sélecteurs."),
]
tons = ["emeraude", "indigo", "ambre", "rose", "emeraude", "indigo"]
for i in range(0, len(limites), 3):
    for k, (colonne, (titre, texte)) in enumerate(zip(st.columns(3), limites[i:i + 3])):
        with ui.carte(f"limite_{i + k}", colonne, ton=tons[i + k], height="stretch"):
            st.markdown(f"**{titre}**")
            st.markdown(texte)

with ui.carte("pistes", ton="ambre"):
    st.subheader("Pistes d'amélioration", anchor=False)
    st.markdown(
        "- Collecter les **fiches détaillées** (année de construction, charges, parking) pour enrichir les variables.\n"
        "- Répéter la collecte dans le temps pour suivre l'évolution des prix et observer les prix de vente.\n"
        "- Ajouter une localisation plus fine (coordonnées, distance aux transports et aux écoles).\n"
        "- Régler les hyperparamètres par validation croisée imbriquée."
    )

ui.commentaire(projet, [
    "**Ce qui est présenté.** La chaîne complète de l'étude, de la collecte à l'application, la conclusion chiffrée et les limites "
    "connues des données et du modèle.",
    "**Comment lire.** Les six blocs colorés suivent l'ordre du travail. Tous les chiffres sont lus dans les fichiers exportés "
    "par le notebook : ils se mettent à jour après une nouvelle collecte.",
])
