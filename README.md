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
3. *Advanced settings* → **Python 3.12** (numpy 1.26.4 n'existe pas pour les versions plus récentes).
4. *Deploy*.

## Structure
- `app.py` : point d'entrée et navigation ; `interface.py` : style, calculs et graphiques ; `vues/` : une page par fichier
- Données et modèle exportés par le notebook : `c21_nettoye.csv`, `c21_brut.csv`, `predictions_test.csv`,
  `manifest.json`, `stats_collecte.json`, `modele_prix.joblib` (scikit-learn 1.9.1, version à ne pas changer)

## Notebook
`notebooks/Pipeline_Century21_Appartements.ipynb` : pipeline complet (collecte Selenium, nettoyage, modélisation, export des fichiers).
Il n'est pas utilisé par l'application en ligne ; la collecte demande Chrome et Selenium en local.

## Mettre à jour après une nouvelle collecte
Relancer le notebook, recopier les six fichiers ci-dessus, puis `git add . && git commit -m "Nouvelle collecte" && git push` :
l'application en ligne se met à jour toute seule.
