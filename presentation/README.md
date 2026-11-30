# Slides de la soutenance générées à partir des données

Aucun chiffre n'est écrit à la main dans les slides : `gabarits/` contient les 17 slides avec des variables
(`{{ test.mape|pct }}`, `{% for c in modeles.classement %}`…), et `generer.py` les remplit à partir des
fichiers exportés par le notebook (`c21_nettoye.csv`, `c21_brut.csv`, `predictions_test.csv`,
`manifest.json`, `stats_collecte.json`, `modele_prix.joblib`).

```bash
pip install jinja2          # en plus des dépendances de l'application
python presentation/generer.py
```

Le script écrit :
- `chiffres.json` : tous les chiffres utilisés, pour les vérifier ;
- `slides/` : les slides prêtes à publier ;
- dans le terminal, des **vérifications** : les phrases d'interprétation (« Ridge l'emporte », « les arbres
  font moins bien », « adresses masquées moins bien prédites »…) reposent sur des hypothèses. Si une
  nouvelle collecte les contredit, la ligne affiche `À RELIRE` avec les slides concernées.

La validation croisée est recalculée avec `interface.evaluer_modeles`, donc avec le même découpage et les
mêmes graines que le notebook. La capture d'écran de la slide « appli » n'est pas générée : `capture.json`
garde la date de collecte qu'elle montre, et la vérification signale quand elle est périmée.
