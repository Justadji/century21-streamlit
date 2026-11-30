"""Génère les slides de la soutenance à partir des fichiers exportés par le notebook.

Usage (depuis le dossier de l'application) :
    python presentation/generer.py                       # écrit presentation/chiffres.json et presentation/slides/
    python presentation/generer.py --sortie AUTRE_DOSSIER

Les chiffres ne sont jamais écrits à la main dans les slides : chaque gabarit de presentation/gabarits/
contient des variables {{ ... }} remplies par ce script. Les phrases d'interprétation (« Ridge l'emporte »,
« les arbres font moins bien »…) reposent sur des hypothèses ; la section VERIFICATIONS les contrôle et
signale celles que les nouvelles données contredisent, pour que le texte soit relu.
"""
from __future__ import annotations

import argparse
import json
import sys
import warnings
from datetime import date
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from jinja2 import Environment, FileSystemLoader, StrictUndefined

ICI = Path(__file__).resolve().parent
APP = ICI.parent
sys.path.insert(0, str(APP))

NOMS = {  # nom du modèle dans le notebook -> libellé des slides
    "Baseline prix médian": "Prix médian",
    "Baseline prix/sqft × surface": "Règle prix/sq ft × surface",
    "Ridge": "Ridge",
    "RandomForest": "Forêt aléatoire",
    "HistGradientBoosting": "Gradient boosting",
    "Voting Ridge + RandomForest": "Vote Ridge + forêt",
}
REFERENCES = ["Baseline prix médian", "Baseline prix/sqft × surface"]
ARBRES = ["RandomForest", "HistGradientBoosting"]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
        "novembre", "décembre"]
LETTRES = ["zéro", "une", "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf", "dix", "onze", "douze",
           "treize", "quatorze", "quinze", "seize", "dix-sept", "dix-huit", "dix-neuf", "vingt"]


# --- Mise en forme française --------------------------------------------------------------------------

def nb(x: float, d: int = 1) -> str:
    """12 345,6 : espace pour les milliers, virgule décimale."""
    s = f"{x:,.{d}f}".replace(",", " ").replace(".", ",")
    return s.replace("-", "−")


def ent(x: float) -> str:
    return nb(round(x), 0)


def pct(x: float, d: int = 1) -> str:
    return f"{nb(x, d)} %"


def signe(x: float, d: int = 1) -> str:
    return ("+" if x >= 0 else "") + pct(x, d)


def lettres(n: int) -> str:
    return LETTRES[n] if 0 <= n < len(LETTRES) else ent(n)


def date_fr(iso: str) -> str:
    j = date.fromisoformat(iso[:10])
    return f"{j.day} {MOIS[j.month - 1]} {j.year}"


def liste_fr(elements: list[str]) -> str:
    return elements[0] if len(elements) == 1 else ", ".join(elements[:-1]) + " et " + elements[-1]


# --- Calcul des chiffres ------------------------------------------------------------------------------

def lire(nom: str) -> Path:
    for dossier in (APP, APP / "sorties_c21"):
        if (dossier / nom).exists():
            return dossier / nom
    raise FileNotFoundError(f"{nom} introuvable dans {APP}")


def calculer() -> dict:
    import interface as ui  # même découpage et mêmes modèles que le notebook

    d = pd.read_csv(lire("c21_nettoye.csv"), dtype={"zip": str})
    brut = pd.read_csv(lire("c21_brut.csv"), dtype={"zip": str})
    p = pd.read_csv(lire("predictions_test.csv"), dtype={"zip": str})
    manifest = json.loads(lire("manifest.json").read_text(encoding="utf-8"))
    stats = json.loads(lire("stats_collecte.json").read_text(encoding="utf-8")) if (APP / "stats_collecte.json").exists() \
        else manifest.get("controle_collecte", {})
    b = joblib.load(lire("modele_prix.joblib"))
    M, j = b["metriques"], manifest["journal"]

    # Collecte
    cles = [k.split(" | ") for k in (stats or manifest["urls"])]
    villes = list(dict.fromkeys(k[0] for k in cles if len(k) == 2))
    tronquees = sorted(((k, v) for k, v in stats.items() if v.get("plafond_site")),
                       key=lambda kv: kv[1].get("total_declare", 0) - kv[1].get("cartes", 0), reverse=True)
    collecte = {
        "n_listes": len(cles), "villes": villes, "n_villes": len(villes), "villes_texte": f"{lettres(len(villes))} villes",
        "villes_liste": liste_fr(villes), "n_types": len({k[1] for k in cles}),
        "villes_completees": liste_fr(sorted({k[0] for k in cles if len(k) == 3})) if any(len(k) == 3 for k in cles) else "",
        "cartes": j["cartes_extraites"], "max_pages": manifest["parametres"]["max_pages"],
        "max_scrolls": manifest["parametres"]["max_scrolls"], "pause": manifest["parametres"]["pause_s"],
        "tronquees": [{"liste": k.replace(" | ", " "), "phrase": " de ".join(k.split(" | ")[1::-1]), "affichees": v["cartes"], "annoncees": v["total_declare"]}
                      for k, v in tronquees],
        "date": date_fr(b["date_collecte"]),
    }

    # Nettoyage
    etapes = [("Cartes extraites", "cartes_extraites"), ("Après dédoublonnage", "apres_dedoublonnage"),
              ("Sans parcelle ni prix manquant", "apres_retrait_parcelles_et_sans_prix"),
              (f"Dans les {collecte['villes_texte']}", "apres_retrait_hors_zone"), ("Sans prix aberrant", "apres_retrait_prix_aberrants")]
    valeurs = [j[k] for _, k in etapes]
    nettoyage = {
        "etapes": [{"nom": nom, "n": v, "retrait": (valeurs[i - 1] - v) if i else None, "largeur": round(880 * v / valeurs[0])}
                   for i, ((nom, _), v) in enumerate(zip(etapes, valeurs))],
        "doublons": valeurs[0] - valeurs[1], "parcelles": valeurs[1] - valeurs[2], "hors_zone": valeurs[2] - valeurs[3],
        "aberrants": valeurs[3] - valeurs[4], "n": valeurs[4],
    }

    # Marché
    par_ville = d.groupby("city").agg(n=("price", "size"), pps=("price_sqft", "median")).sort_values("pps", ascending=False)
    lignes = [{"ville": v, "n": int(r.n), "pps": r.pps} for v, r in par_ville.iterrows()]
    tableau = lignes if len(lignes) <= 7 else lignes[:3] + [{"ellipse": len(lignes) - 6}] + lignes[-3:]
    effectifs = d.city.value_counts()
    types = d.groupby("property_type").price.agg(["size", "median"])
    marche = {
        "prix_median": d.price.median(), "surface_median": d.sqft.median(), "surface_m2": d.sqft.median() * 0.09290304,
        "correlation": np.corrcoef(np.log(d.sqft), np.log(d.price))[0, 1], "pps_median": d.price_sqft.median(),
        "tableau": tableau, "chere": lignes[0], "moins_chere": lignes[-1],
        "ecart_villes": 100 * (lignes[0]["pps"] / lignes[-1]["pps"] - 1),
        "ville_max": effectifs.index[0], "n_ville_max": int(effectifs.iloc[0]), "part_ville_max": 100 * effectifs.iloc[0] / len(d),
        "ville_min": effectifs.index[-1], "n_ville_min": int(effectifs.iloc[-1]),
        "condos": int(types.loc["condos", "size"]), "condos_median": types.loc["condos", "median"],
        "townhouses": int(types.loc["townhouses", "size"]), "townhouses_median": types.loc["townhouses", "median"],
        "asymetrie": d.price.skew(), "pending": 100 * (d.status == "Pending").mean(), "beds_manquants": int(d.beds.isna().sum()),
        "n": len(d),
    }

    # Modèles (validation croisée recalculée, identique au notebook)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        cv, par_pli, _, taille = ui.evaluer_modeles.__wrapped__(d) if hasattr(ui.evaluer_modeles, "__wrapped__") \
            else ui.evaluer_modeles(d)
    retenu = b["nom_modele"]
    cv_dict = dict(zip(cv.modele, cv["MAPE_%"]))
    pire = cv["MAPE_%"].max()
    second = cv[cv.modele != retenu].iloc[0]
    ecart_type = float(cv.loc[cv.modele == retenu, "MAPE_ecart_type"].iloc[0])
    modeles = {
        "retenu": NOMS.get(retenu, retenu), "retenu_brut": retenu, "n": len(cv),
        "classement": [{"nom": NOMS.get(m, m), "mape": v, "largeur": round(1000 * v / pire),
                        "reference": m in REFERENCES, "retenu": m == retenu} for m, v in zip(cv.modele, cv["MAPE_%"])],
        "mape_cv": M["mape_cv"], "mape_cv_ref": M["mape_cv_ref"], "mape_prix_median": cv_dict["Baseline prix médian"],
        "second": NOMS.get(second.modele, second.modele), "mape_second": second["MAPE_%"],
        "ecart_second": second["MAPE_%"] - M["mape_cv"], "ecart_type": ecart_type,
        "mape_foret": cv_dict["RandomForest"], "mape_vote": cv_dict["Voting Ridge + RandomForest"],
        "immeubles": taille["immeubles"], "dev": taille["dev"], "test": taille["test"],
    }

    # Test
    err = p["erreur_%"].abs()
    masque = p.address_masquee.astype(str).str.lower() == "true"
    par_ville_test = p.city.value_counts()
    test = {
        "mape": M["mape_test"], "mape_ref": M["mape_test_ref"], "ic_bas": M["ic_test"][0], "ic_haut": M["ic_test"][1],
        "sous_20": 100 * (err <= 20).mean(), "sous_10": 100 * (err <= 10).mean(),
        "r2_log": 1 - ((np.log(p.reel) - np.log(p.predit)) ** 2).sum() / ((np.log(p.reel) - np.log(p.reel).mean()) ** 2).sum(),
        "mae": (p.reel - p.predit).abs().mean(), "n": len(p),
        "masque_err": err[masque].mean(), "masque_n": int(masque.sum()), "autres_err": err[~masque].mean(), "autres_n": int((~masque).sum()),
        "petites_min": int(par_ville_test.iloc[1:].min()), "petites_max": int(par_ville_test.iloc[1:].max()),
        "gain_points": M["mape_test_ref"] - M["mape_test"],
    }

    # Interprétation (Ridge seulement)
    appris = {}
    coefs = ui.coefficients_ridge(b["modele"]) if retenu == "Ridge" else None
    if coefs is not None:
        sc = b["modele"].steps[0][1].named_transformers_["num"].steps[-1][1]
        zips = coefs[coefs.variable.str.match(r"Code postal \d")].sort_values("effet", ascending=False)
        z = [{"zip": v.split()[-1], "ville": b["zip_ville"].get(v.split()[-1], ""), "effet": e}
             for v, e in zip(zips.variable, zips.effet)]
        appris = {"surface_10": 100 * (1.1 ** (coefs.coef.iloc[0] / sc.scale_[0]) - 1),
                  "chambre": 100 * (np.exp(coefs.coef.iloc[1] / sc.scale_[1]) - 1),
                  "zips": z[:2] + z[-2:], "zip_haut": z[0], "zip_bas": z[-1]}

    q10, q90 = b["residus_log"]["q10"], b["residus_log"]["q90"]
    chiffres = {"collecte": collecte, "nettoyage": nettoyage, "marche": marche, "modeles": modeles, "test": test,
                "appris": appris, "fourchette": {"bas": np.exp(q10), "haut": np.exp(q90)}, "sklearn": b["sklearn"],
                "date_collecte_iso": b["date_collecte"][:10]}
    chiffres["verifications"] = verifier(chiffres, cv)
    return chiffres


def verifier(c: dict, cv: pd.DataFrame) -> list[dict]:
    """Hypothèses sur lesquelles reposent les phrases des slides. ok=False : relire la slide indiquée."""
    m, t = c["modeles"], c["test"]
    mape = dict(zip(cv.modele, cv["MAPE_%"]))
    vrais = [k for k in mape if k not in REFERENCES]
    capture = json.loads((ICI / "capture.json").read_text())["date_collecte"] if (ICI / "capture.json").exists() else None
    controles = [
        {"ok": cv.modele.iloc[0] == m["retenu_brut"], "slides": "resultats, conclusion, qr2",
         "texte": "Le modèle retenu a la meilleure MAPE de validation croisée."},
        {"ok": m["retenu_brut"] == "Ridge", "slides": "appris, conclusion, qr2",
         "texte": "Le modèle retenu est Ridge (slide d'interprétation des coefficients, « modèle simple et lisible »)."},
        {"ok": all(mape[k] < m["mape_cv_ref"] for k in vrais), "slides": "resultats",
         "texte": "Tous les vrais modèles font mieux que la règle prix/sq ft (« Tous les vrais modèles font mieux »)."},
        {"ok": all(mape[k] > m["mape_cv"] for k in ARBRES), "slides": "resultats, conclusion",
         "texte": "Les modèles à base d'arbres font moins bien que le modèle retenu."},
        {"ok": t["mape"] < t["mape_ref"], "slides": "test, conclusion, qr2",
         "texte": "Le modèle retenu bat la règle prix/sq ft sur le jeu de test."},
        {"ok": t["masque_err"] > t["autres_err"], "slides": "test",
         "texte": "Les annonces à adresse masquée sont moins bien prédites que les autres."},
        {"ok": m["second"] == "Vote Ridge + forêt", "slides": "qr2",
         "texte": "Le vote Ridge + forêt est le deuxième modèle (« Le vote est proche »)."},
        {"ok": capture == c["date_collecte_iso"], "slides": "appli",
         "texte": "La capture d'écran de l'application correspond à la collecte actuelle (sinon, refaire la capture)."},
    ]
    return [{**v, "ok": bool(v["ok"])} for v in controles]


# --- Rendu des gabarits -------------------------------------------------------------------------------

def rendre(chiffres: dict, sortie: Path) -> None:
    env = Environment(loader=FileSystemLoader(ICI / "gabarits"), undefined=StrictUndefined,
                      keep_trailing_newline=True, autoescape=False)
    env.filters.update(nb=nb, ent=ent, pct=pct, signe=signe, lettres=lettres)
    sortie.mkdir(parents=True, exist_ok=True)
    for gabarit in sorted((ICI / "gabarits").glob("*.html")):
        texte = env.get_template(gabarit.name).render(**chiffres)
        (sortie / gabarit.name).write_text(texte, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sortie", type=Path, default=ICI / "slides")
    args = parser.parse_args()
    chiffres = calculer()
    (ICI / "chiffres.json").write_text(json.dumps(chiffres, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    rendre(chiffres, args.sortie)
    print(f"Slides écrites dans {args.sortie}\n\nVérifications :")
    for v in chiffres["verifications"]:
        print(f"  {'OK ' if v['ok'] else 'À RELIRE'}  {v['texte']}  [{v['slides']}]")


if __name__ == "__main__":
    main()
