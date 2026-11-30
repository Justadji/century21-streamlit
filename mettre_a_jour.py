"""Met l'application à jour après une collecte : synchronise les exports du notebook, puis (option) publie.

Usage, depuis le dossier de l'application :
    python mettre_a_jour.py             # copie les fichiers exportés vers le dossier de l'application
    python mettre_a_jour.py --publier   # idem, puis git add + commit + push (l'appli en ligne se met à jour)

Les fichiers sont copiés de façon atomique : l'application qui tourne ne lit jamais un fichier à moitié écrit.
Seuls les six fichiers de données sont ajoutés au commit, jamais le reste du dossier.
"""
from __future__ import annotations

import argparse
import filecmp
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

APP = Path(__file__).resolve().parent
SORTIES = APP / "notebooks" / "sorties_c21"
FICHIERS = ("modele_prix.joblib", "c21_nettoye.csv", "c21_brut.csv", "predictions_test.csv",
            "manifest.json", "stats_collecte.json")


def synchroniser(source: Path) -> list[str]:
    """Copie les fichiers exportés qui ont changé ; renvoie la liste des fichiers mis à jour."""
    copies = []
    for nom in FICHIERS:
        src, dst = source / nom, APP / nom
        if not src.exists():
            print(f"  absent des sorties du notebook : {nom}")
            continue
        if dst.exists() and filecmp.cmp(src, dst, shallow=False):
            continue
        tmp = dst.with_name(dst.name + ".tmp")
        shutil.copy2(src, tmp)
        os.replace(tmp, dst)  # remplacement atomique
        copies.append(nom)
    return copies


def git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=APP, check=False, text=True, capture_output=True)


def publier() -> None:
    present = [nom for nom in FICHIERS if (APP / nom).exists()]
    r = git("add", "--", *present)
    if r.returncode:
        sys.exit(f"git add a échoué : {r.stderr.strip()}")
    if git("diff", "--cached", "--quiet").returncode == 0:
        print("Rien de nouveau à publier.")
        return
    r = git("commit", "-m", f"Nouvelle collecte du {datetime.now():%d/%m/%Y %H:%M}")
    if r.returncode:
        sys.exit(f"git commit a échoué : {r.stderr.strip() or r.stdout.strip()}")
    r = git("push")
    if r.returncode:
        sys.exit(f"git push a échoué (le commit est fait, relancer « git push » à la main) : {r.stderr.strip()}")
    print("Publié : l'application en ligne se met à jour toute seule dans la minute.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--source", type=Path, default=SORTIES, help="dossier des exports du notebook")
    parser.add_argument("--publier", action="store_true", help="git add + commit + push des fichiers de données")
    args = parser.parse_args()

    copies = synchroniser(args.source.resolve())
    print(f"Fichiers mis à jour dans l'application : {', '.join(copies) if copies else 'aucun (déjà à jour)'}")
    if args.publier:
        publier()
    else:
        print("L'application locale relit ces fichiers toute seule. Pour la mettre en ligne : "
              "python mettre_a_jour.py --publier")


if __name__ == "__main__":
    main()
