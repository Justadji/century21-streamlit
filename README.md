# Appartements Century 21 – collecte et prédiction du prix (ISSEA, ISE3 DSM)

Application Streamlit de présentation du projet : collecte des annonces sur century21.com (Selenium),
nettoyage, analyse descriptive, comparaison de modèles et estimation du prix d'un appartement.

## Lancer en local
```
pip install -r requirements.txt
streamlit run app.py
```

## Déployer sur Streamlit Community Cloud
1. Pousser ce dossier sur un dépôt GitHub (tous les fichiers, y compris le dossier caché `.streamlit/`).
2. Sur https://share.streamlit.io : *Create app* → *Yup, I have an app* → dépôt, branche `main`, fichier `app.py`.
3. *Advanced settings* → Python 3.12 conseillé (testé aussi sous 3.13 et 3.14).
4. *Deploy*.

## Structure
- `app.py` : point d'entrée et navigation ; `interface.py` : style, calculs et graphiques ; `vues/` : une page par fichier
- Données et modèle exportés par le notebook : `c21_nettoye.csv`, `c21_brut.csv`, `predictions_test.csv`,
  `manifest.json`, `stats_collecte.json`, `modele_prix.joblib` (scikit-learn 1.9.1, version à ne pas changer)

## Notebook
`notebooks/Pipeline_Century21_Appartements.ipynb` : pipeline complet (collecte Selenium, nettoyage, modélisation, export des fichiers).
Il n'est pas utilisé par l'application en ligne ; la collecte demande Chrome et Selenium en local.

## Mettre à jour après une nouvelle collecte
1. Relancer le notebook : sa dernière cellule d'export (7.2) copie elle-même les six fichiers dans le dossier de l'application.
2. En local, l'application se recharge toute seule (contrôle toutes les 20 s) : plus de redémarrage ni de recopie.
3. En ligne : passer `PUBLIER = True` dans la cellule 7.2, ou lancer `python mettre_a_jour.py --publier`
   (copie, puis `git add` des seuls fichiers de données, `commit` et `push`). Streamlit Community Cloud redéploie ensuite seul.

Sans notebook, `python mettre_a_jour.py` seul resynchronise les fichiers depuis `notebooks/sorties_c21/`.
