"""Éléments d'interface partagés : style, chargement des fichiers, formats français, calculs et graphiques Plotly.
"""
from __future__ import annotations

import json
from html import escape
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# --- Paramètres à adapter ---------------------------------------------------------------------------
MEMBRES = [
    ("NGANONGO Juste Adji", "", "NJ", "#065F46"),
]
ENCADRANT = "Dr.-Ing. Aurelle TCHAGNA KOUANOU"
COURS = "Web Scraping"
DATE_PROJET = "novembre 2026"

# --- Charte ----------------------------------------------------------------------------------------
DOSSIER = Path(__file__).resolve().parent
DOSSIER_ASSETS = DOSSIER / "assets"
# Palette « émeraude et ambre » (les noms historiques BLEU, ORANGE… sont gardés pour ne pas toucher aux graphiques)
BLEU, VERT, ROUGE, ORANGE, VIOLET = "#059669", "#059669", "#E11D48", "#D97706", "#4F46E5"
BLEU_FONCE, BLEU_CLAIR = "#065F46", "#6EE7B7"
ENCRE, SECONDAIRE, FILET, GRIS = "#0F172A", "#334155", "#D1FAE5", "#94A3B8"
TAILLE_MIN = 16
CONFIG_PLOTLY = {"displayModeBar": False, "responsive": True, "scrollZoom": False}
TONS = {  # fond clair, couleur franche
    "emeraude": ("#D1FAE5", "#059669"), "indigo": ("#E0E7FF", "#4F46E5"),
    "rose": ("#FFE4E6", "#E11D48"), "ambre": ("#FEF3C7", "#D97706"),
}
TICKS_PRIX = [2e5, 3e5, 5e5, 7.5e5, 1e6, 1.5e6, 2e6, 3e6]
TEXTES_PRIX = ["200 k$", "300 k$", "500 k$", "750 k$", "1 M$", "1,5 M$", "2 M$", "3 M$"]
LIBELLES = {"condos": "Condo", "townhouses": "Townhouse"}
COULEUR_TYPE = {"condos": BLEU, "townhouses": ORANGE}
REF = "Baseline prix/sqft × surface"
NOMS_MODELES = {
    "Baseline prix médian": "Prix médian",
    REF: "Prix/sq ft × surface",
    "Ridge": "Ridge",
    "RandomForest": "Forêt aléatoire",
    "HistGradientBoosting": "Gradient boosting",
    "Voting Ridge + RandomForest": "Vote Ridge + forêt",
}

_CSS = """
<style>
.stApp { background: linear-gradient(180deg, #F0FDF4 0%, #F8FAFC 100%); }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p,
[data-testid="stWidgetLabel"] p, [data-testid="stMetricLabel"] p,
[data-testid="stSidebarNav"] span, [data-testid="stTable"] td, [data-testid="stTable"] th,
[data-baseweb="tab"] p, [data-testid="stExpander"] summary p,
button p, textarea, input, [data-baseweb="select"] div { font-size: 1rem !important; }
.block-container { padding-top: 4.4rem; max-width: 1280px; }
[data-testid="stSidebar"] { background: #059669; }
[data-testid="stSidebar"] * { color: #FFFFFF !important; }
[data-testid="stSidebarHeader"] img { background: #FFFFFF; padding: 6px 10px; border-radius: 10px; }
[data-testid="stSidebarNav"] a { border-radius: 10px; margin-bottom: 4px; }
[data-testid="stSidebarNav"] a[aria-current="page"] { background: #065F46; font-weight: 700; }
[data-testid="stSidebarNav"] a:hover { background: rgba(255,255,255,.18); }
[data-testid="stSidebarContent"] { display: flex; flex-direction: column; }
[data-testid="stSidebarUserContent"] { margin-top: auto; }
.bandeau { background: #065F46; color: #FFFFFF; border-radius: 14px; padding: 1.25rem 1.8rem; margin: 0 0 1.3rem;
  box-shadow: 0 4px 14px rgba(6,95,70,.28); }
.bandeau h1 { color: #FFFFFF !important; font-size: 2rem; line-height: 1.25; margin: 0; padding: 0; letter-spacing: -0.01em; }
[class*="st-key-carte_"] { background: #FFFFFF; border: 1px solid #A7F3D0 !important; border-top: 5px solid #059669 !important;
  border-radius: 12px; box-shadow: 0 2px 10px rgba(5,150,105,.10); }
[class*="st-key-carte_indigo_"] { border-top-color: #4F46E5 !important; }
[class*="st-key-carte_rose_"] { border-top-color: #E11D48 !important; }
[class*="st-key-carte_ambre_"] { border-top-color: #D97706 !important; }
[data-testid="stMetric"] { background: #FFFFFF; border-radius: 10px; }
h2, h3 { color: #064E3B !important; }
@media (max-width: 640px) { .bandeau h1 { font-size: 1.5rem !important; } }
.kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr)); gap: 1rem; margin: 0 0 1.2rem; }
.kpi { border-radius: 12px; padding: .9rem 1.1rem; border-left: 8px solid; }
.kpi .k-lib { font-size: 1rem; color: #334155; font-weight: 600; }
.kpi .k-val { font-size: 2.1rem; font-weight: 700; color: #0F172A; line-height: 1.2; }
.kpi .k-det { font-size: 1rem; color: #334155; }
[data-testid="stExpander"] { background: #FFFFFF; border: 1px solid #A7F3D0; border-radius: 12px; margin-top: 1.5rem; }
[data-testid="stTable"] th { background: #D1FAE5; color: #064E3B; }
.heros { position: relative; border-radius: 16px; overflow: hidden; background: linear-gradient(135deg, #065F46 0%, #059669 100%);
  color: #FFFFFF; padding: 2.4rem 2rem 4.6rem; text-align: center; box-shadow: 0 6px 20px rgba(6,95,70,.30); margin-bottom: 1.4rem; }
.heros svg.ville { position: absolute; left: 0; right: 0; bottom: 0; width: 100%; height: 70px; opacity: .22; }
.heros .contenu { position: relative; }
.heros img.logo { height: 84px; background: #FFFFFF; padding: 8px 14px; border-radius: 12px; margin-bottom: 1rem; }
.heros h1 { color: #FFFFFF !important; font-size: 2.15rem; line-height: 1.25; margin: 0 auto .6rem; max-width: 56rem; }
.heros .sous { font-size: 1.25rem; color: #D1FAE5; font-weight: 600; }
.pipeline { display: flex; flex-wrap: wrap; justify-content: center; align-items: stretch; gap: .5rem; margin: .4rem 0 1.4rem; }
.etape { background: #FFFFFF; border: 1px solid #A7F3D0; border-top: 5px solid #059669; border-radius: 12px; width: 138px;
  padding: .7rem .4rem; text-align: center; box-shadow: 0 2px 8px rgba(5,150,105,.10); }
.etape .ico { font-size: 2rem; line-height: 1.2; }
.etape .lib { font-size: 1rem; font-weight: 600; color: #064E3B; line-height: 1.25; }
.fleche { align-self: center; color: #059669; font-size: 1.6rem; font-weight: 700; }
.contexte { background: #FFFFFF; border-left: 8px solid #059669; border-radius: 12px; padding: 1.1rem 1.4rem; font-size: 1.1rem;
  line-height: 1.65; color: #0F172A; box-shadow: 0 2px 10px rgba(5,150,105,.10); margin-bottom: 1.4rem; }
.equipe { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 260px)); justify-content: center; gap: 1rem; margin-bottom: .8rem; }
.membre { background: #FFFFFF; border: 1px solid #A7F3D0; border-radius: 14px; padding: 1rem .6rem; text-align: center;
  box-shadow: 0 2px 10px rgba(5,150,105,.10); }
.avatar { width: 84px; height: 84px; border-radius: 50%; margin: 0 auto .6rem; display: flex; align-items: center; justify-content: center;
  color: #FFFFFF; font-size: 1.9rem; font-weight: 700; }
.membre .nom { font-weight: 700; font-size: 1.05rem; color: #0F172A; }
.membre .role { color: #065F46; font-weight: 600; font-size: 1rem; }
.mention { text-align: center; color: #064E3B; font-size: 1.1rem; font-weight: 600; margin-bottom: 1rem; }
.prix-estime { text-align: center; padding: .4rem 0 .2rem; }
.prix-estime .lib { color: #334155; font-weight: 600; font-size: 1.05rem; }
.prix-estime .val { color: #065F46; font-size: 3rem; font-weight: 800; line-height: 1.15; }
.prix-estime .fourchette { color: #0F172A; font-size: 1.15rem; }
.code-carte { background: #F8FAFC; border: 1px solid #D1FAE5; border-radius: 10px; padding: .8rem 1rem;
  font-family: ui-monospace, Menlo, Consolas, monospace; font-size: .92rem; white-space: pre; overflow-x: auto; color: #0F172A; }
</style>
"""


def appliquer_style() -> None:
    """CSS court : ce que le thème natif (.streamlit/config.toml) ne permet pas de régler."""
    st.html(_CSS)


# --- Formats français -------------------------------------------------------------------------------

def fr_entier(x) -> str:
    return f"{x:,.0f}".replace(",", " ")


def fr_nombre(x, decimales: int = 1) -> str:
    return f"{x:,.{decimales}f}".replace(",", " ").replace(".", ",")


def fr_pct(x, decimales: int = 1) -> str:
    """x déjà exprimé en pourcentage (14.3 → « 14,3 % »)."""
    return f"{fr_nombre(x, decimales)} %"


def usd(x) -> str:
    return f"{fr_entier(x)} $"


def fr_ecart(valeur: float, decimales: int = 1) -> str:
    signe = "+" if valeur > 0 else ("−" if valeur < 0 else "")
    return f"{signe}{fr_nombre(abs(valeur), decimales)} pt"


# --- Chargement -------------------------------------------------------------------------------------

# Les fichiers exportés par le notebook. Ils sont cherchés dans le dossier de l'application puis dans
# notebooks/sorties_c21/ : la version la plus récente est utilisée, sans recopie manuelle.
FICHIERS_DONNEES = ("modele_prix.joblib", "c21_nettoye.csv", "c21_brut.csv", "predictions_test.csv",
                    "manifest.json", "stats_collecte.json")
DOSSIERS_DONNEES = (DOSSIER, DOSSIER / "sorties_c21", DOSSIER / "notebooks" / "sorties_c21")
# Un fichier d'un autre dossier ne l'emporte que s'il est plus récent de plus de 5 s : après un
# git clone, tous les fichiers ont la même date et le dossier de l'application garde la priorité.
MARGE_SECONDES = 5


def chemin(nom: str) -> Path | None:
    meilleur = None
    for dossier in DOSSIERS_DONNEES:
        p = dossier / nom
        if not p.exists():
            continue
        if meilleur is None or p.stat().st_mtime - meilleur.stat().st_mtime > MARGE_SECONDES:
            meilleur = p
    return meilleur


def _signature(nom: str):
    """(chemin, date de modification, taille) : change dès que le fichier est remplacé."""
    p = chemin(nom)
    if p is None:
        return None
    try:
        st_ = p.stat()
    except OSError:
        return None
    return (str(p), st_.st_mtime_ns, st_.st_size)


def signature_donnees() -> tuple:
    """Empreinte de tous les fichiers de données ; sert à détecter une nouvelle collecte."""
    return tuple(_signature(nom) for nom in FICHIERS_DONNEES)


# Les caches sont indexés par la signature du fichier : un fichier remplacé est relu tout seul.
@st.cache_resource(show_spinner="Chargement du modèle…", max_entries=2)
def _lire_modele(signature):
    return joblib.load(signature[0])


@st.cache_data(show_spinner=False, max_entries=8)
def _lire_csv(signature):
    return pd.read_csv(signature[0], dtype={"zip": str})


@st.cache_data(show_spinner=False, max_entries=4)
def _lire_json(signature):
    return json.loads(Path(signature[0]).read_text(encoding="utf-8"))


def _charger_modele():
    return _lire_modele(_signature("modele_prix.joblib"))


def _charger_csv(nom: str):
    sig = _signature(nom)
    return _lire_csv(sig) if sig else None


def _charger_json(nom: str):
    sig = _signature(nom)
    return _lire_json(sig) if sig else None


_LETTRES = ["zéro", "une", "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf", "dix", "onze", "douze",
            "treize", "quatorze", "quinze", "seize", "dix-sept", "dix-huit", "dix-neuf", "vingt"]


def en_lettres(n: int) -> str:
    """Nombre en toutes lettres jusqu'à vingt (au féminin pour « une ville »), en chiffres au-delà."""
    return _LETTRES[n] if 0 <= n < len(_LETTRES) else fr_entier(n)


class Projet:
    """Tous les fichiers du projet, chargés une seule fois."""

    def __init__(self):
        self.bundle = _charger_modele()
        self.donnees = _charger_csv("c21_nettoye.csv")
        self.brut = _charger_csv("c21_brut.csv")
        self.pred_test = _charger_csv("predictions_test.csv")
        self.manifest = _charger_json("manifest.json") or {}
        self.stats_collecte = _charger_json("stats_collecte.json") or self.manifest.get("controle_collecte") or {}
        self.journal = self.manifest.get("journal", {})
        self.metriques = self.bundle["metriques"]

    @property
    def date_collecte(self) -> str:
        d = str(self.bundle.get("date_collecte", ""))[:10]
        return f"{d[8:10]}/{d[5:7]}/{d[:4]}" if len(d) == 10 else "date inconnue"

    @property
    def n_listes(self) -> int:
        return len(self.stats_collecte) or len(self.manifest.get("urls", {}))

    def _listes(self) -> list[list[str]]:
        return [k.split(" | ") for k in (self.stats_collecte or self.manifest.get("urls", {}))]

    @property
    def villes_cibles(self) -> list[str]:
        """Villes demandées à la collecte (clés « ville | type »), à défaut celles des données."""
        villes = sorted({k[0] for k in self._listes() if len(k) == 2})
        return villes or sorted(self.donnees.city.dropna().unique())

    @property
    def villes_completees(self) -> list[str]:
        """Villes dont la liste a été complétée par code postal (liste plafonnée par le site)."""
        return sorted({k[0] for k in self._listes() if len(k) == 3})

    @property
    def n_types(self) -> int:
        return len({k[1] for k in self._listes() if len(k) >= 2}) or self.donnees.property_type.nunique()

    @property
    def villes_texte(self) -> str:
        """« six villes », « quinze villes »… pour les phrases de l'application."""
        n = len(self.villes_cibles)
        return f"{en_lettres(n)} ville{'s' if n > 1 else ''}"

    @property
    def ville_la_moins_fournie(self) -> tuple[str, int]:
        n = self.donnees.city.value_counts()
        return n.index[-1], int(n.iloc[-1])


def charger() -> Projet:
    """Renvoie le projet chargé, ou arrête la page avec un message clair."""
    manquants = [f for f in ("modele_prix.joblib", "c21_nettoye.csv") if chemin(f) is None]
    if manquants:
        st.error(
            f"Fichier(s) manquant(s) : {', '.join(manquants)}. Exécuter le notebook jusqu'à la cellule "
            "d'export (section 7) : l'application les trouve ensuite toute seule.", icon=":material/error:")
        st.stop()
    try:
        return Projet()
    except Exception as e:  # fichier peut-être en cours d'écriture : la page se relance dès qu'il change
        st.info("Les données ne sont pas lisibles pour l'instant (mise à jour en cours ?). "
                "La page se rechargera automatiquement.", icon=":material/sync:")
        st.caption(f"Détail : {type(e).__name__}: {e}")
        st.stop()


# --- Composants -------------------------------------------------------------------------------------

def entete(titre: str) -> None:
    """Bandeau de titre vert foncé, texte blanc, en haut de chaque page."""
    st.html(f'<div class="bandeau"><h1>{escape(titre)}</h1></div>')


def carte(nom: str, parent=None, ton: str = "emeraude", **options):
    """Conteneur à bordure sur fond blanc, liseré coloré en haut. La clé sert de crochet CSS."""
    return (parent or st).container(border=True, key=f"carte_{ton}_{nom}", **options)


def indicateurs(lignes: list[tuple]) -> None:
    """Rangée de cartes colorées : (libellé, valeur, ton) ou (libellé, valeur, ton, détail)."""
    cartes = ""
    for ligne in lignes:
        libelle, valeur, ton = ligne[:3]
        detail = f'<div class="k-det">{escape(ligne[3])}</div>' if len(ligne) > 3 else ""
        fond, bord = TONS.get(ton, TONS["emeraude"])  # ton inconnu : émeraude, au lieu d'une erreur
        cartes += (
            f'<div class="kpi" style="background:{fond};border-color:{bord}"><div class="k-lib">{escape(libelle)}</div>'
            f'<div class="k-val">{escape(str(valeur))}</div>{detail}</div>'
        )
    st.html(f'<div class="kpis">{cartes}</div>')


def commentaire(projet: Projet, paragraphes: list[str]) -> None:
    """Unique bloc de commentaire de la page, fermé par défaut : contenu, lecture, source et date."""
    with st.expander("Commentaire de la page"):
        for texte in paragraphes:
            st.markdown(texte)
        st.markdown(
            f"**Source et date.** Annonces publiées sur century21.com, collectées le {projet.date_collecte}. "
            "Les prix sont des prix demandés par les vendeurs, pas des prix de vente."
        )


# --- Modélisation (recalcul de la section 6 du notebook) ---------------------------------------------

@st.cache_data(show_spinner=False)
def evaluer_modeles(df: pd.DataFrame):
    """Même découpage par immeuble, mêmes modèles, mêmes graines que le notebook."""
    from sklearn.base import BaseEstimator, RegressorMixin, clone
    from sklearn.compose import ColumnTransformer
    from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor, VotingRegressor
    from sklearn.impute import SimpleImputer
    from sklearn.linear_model import Ridge
    from sklearn.metrics import mean_absolute_error, r2_score
    from sklearn.model_selection import GroupKFold, GroupShuffleSplit
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

    data = df[df.sqft.notna() & df.sqft.gt(0)].copy()
    NUM, CAT = ["sqft", "beds", "baths"], ["zip", "property_type"]
    X, y, groupes = data[NUM + CAT], np.log(data.price), data.building
    idx_dev, idx_test = next(GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42).split(X, y, groupes))
    X_dev, y_dev = X.iloc[idx_dev], y.iloc[idx_dev]
    X_test, y_test = X.iloc[idx_test], y.iloc[idx_test]
    plis = list(GroupKFold(n_splits=5).split(X_dev, y_dev, groupes.iloc[idx_dev]))

    def prep(scale):
        log_sqft = ColumnTransformer([("log", FunctionTransformer(np.log), [0])], remainder="passthrough")
        etapes = [SimpleImputer(strategy="median"), log_sqft] + ([StandardScaler()] if scale else [])
        return ColumnTransformer([("num", make_pipeline(*etapes), NUM),
                                  ("cat", OneHotEncoder(handle_unknown="ignore", min_frequency=3), CAT)],
                                 sparse_threshold=0)

    class MedianPrice(BaseEstimator, RegressorMixin):
        def fit(self, X, y):
            self.m_ = np.median(y)
            return self

        def predict(self, X):
            return np.full(len(X), self.m_)

    class MedianPricePerSqft(BaseEstimator, RegressorMixin):
        def fit(self, X, y):
            self.p_ = np.median(np.exp(y) / X["sqft"])
            return self

        def predict(self, X):
            return np.log(self.p_ * X["sqft"].to_numpy())

    def rf():
        return make_pipeline(prep(False), RandomForestRegressor(n_estimators=300, min_samples_leaf=3, random_state=42))

    modeles = {
        "Baseline prix médian": MedianPrice(),
        REF: MedianPricePerSqft(),
        "Ridge": make_pipeline(prep(True), Ridge(alpha=1.0)),
        "RandomForest": rf(),
        "HistGradientBoosting": make_pipeline(prep(False), HistGradientBoostingRegressor(
            max_iter=200, learning_rate=0.05, min_samples_leaf=10, random_state=42)),
        "Voting Ridge + RandomForest": VotingRegressor([("ridge", make_pipeline(prep(True), Ridge(alpha=1.0))), ("rf", rf())]),
    }

    def met(y_log, p_log):
        r, p = np.exp(y_log), np.exp(p_log)
        return {"MAE_$": mean_absolute_error(r, p), "MAPE_%": 100 * np.mean(np.abs(r - p) / r),
                "R2_log": r2_score(y_log, p_log)}

    lignes, par_pli = [], []
    for nom, m in modeles.items():
        res = []
        for k, (tr, va) in enumerate(plis, 1):
            mm = clone(m).fit(X_dev.iloc[tr], y_dev.iloc[tr])
            r = met(y_dev.iloc[va], mm.predict(X_dev.iloc[va]))
            res.append(r)
            par_pli.append({"modele": nom, "pli": k, **r})
        res = pd.DataFrame(res)
        lignes.append({"modele": nom, **res.mean().to_dict(), "MAPE_ecart_type": res["MAPE_%"].std()})
    cv = pd.DataFrame(lignes).sort_values("MAPE_%").reset_index(drop=True)
    test = []
    for nom in modeles:
        mm = clone(modeles[nom]).fit(X_dev, y_dev)
        test.append({"modele": nom, **met(y_test, mm.predict(X_test))})
    taille = {"annonces": len(data), "immeubles": int(groupes.nunique()), "dev": len(idx_dev), "test": len(idx_test)}
    return cv, pd.DataFrame(par_pli), pd.DataFrame(test), taille


def coefficients_ridge(modele) -> pd.DataFrame | None:
    """Coefficients du Ridge final, avec des noms lisibles, convertis en effet sur le prix (%)."""
    try:
        reg = modele.steps[-1][1]
        ohe = modele.steps[0][1].named_transformers_["cat"]
        noms = ["Surface (log)", "Chambres", "Salles de bain"]
        noms += [n.replace("zip_", "Code postal ").replace("property_type_", "Type : ")
                 .replace("infrequent_sklearn", "rares (regroupés)")
                 for n in ohe.get_feature_names_out(["zip", "property_type"])]
        if len(noms) != len(reg.coef_):
            return None
        return pd.DataFrame({"variable": noms, "coef": reg.coef_, "effet": 100 * (np.exp(reg.coef_) - 1)})
    except Exception:
        return None


def predire(projet: Projet, typ: str, zip_code: str, sqft: float, beds: float, baths: float):
    b = projet.bundle
    x = pd.DataFrame([{"sqft": float(sqft), "beds": float(beds), "baths": float(baths),
                       "zip": str(zip_code), "property_type": typ}])
    log_pred = float(b["modele"].predict(x)[0])
    return (float(np.exp(log_pred)), float(np.exp(log_pred + b["residus_log"]["q10"])),
            float(np.exp(log_pred + b["residus_log"]["q90"])))


# --- Graphiques -------------------------------------------------------------------------------------

def _style(figure: go.Figure, hauteur: int, marges: dict | None = None, legende: bool = False) -> go.Figure:
    figure.update_layout(
        height=hauteur,
        margin=marges or {"l": 8, "r": 8, "t": 8, "b": 8},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "Source Sans, Source Sans Pro, sans-serif", "size": TAILLE_MIN, "color": ENCRE},
        hoverlabel={"font_size": TAILLE_MIN, "bgcolor": "#FFFFFF", "bordercolor": FILET, "font_color": ENCRE},
        separators=", ",
        showlegend=legende,
        dragmode=False,
    )
    if legende:
        figure.update_layout(legend={"orientation": "h", "x": 0, "y": 1.1, "font_size": TAILLE_MIN})
    figure.update_xaxes(gridcolor=FILET, zeroline=False, fixedrange=True)
    figure.update_yaxes(gridcolor=FILET, zeroline=False, fixedrange=True)
    return figure


def afficher(figure: go.Figure, cle: str, description: str = "") -> None:
    st.plotly_chart(figure, key=cle, theme=None, config=CONFIG_PLOTLY)


def barres_horizontales(noms: list[str], valeurs: list[float], couleur=BLEU, titre_x: str = "",
                        textes: list[str] | None = None, hauteur_ligne: int = 42, survol: str = "%{y} : %{x}") -> go.Figure:
    """Barres horizontales triées par l'appelant (la première en haut)."""
    figure = go.Figure(go.Bar(
        x=valeurs[::-1], y=noms[::-1], orientation="h",
        marker={"color": couleur[::-1] if isinstance(couleur, list) else couleur, "cornerradius": 4},
        text=(textes or [fr_entier(v) for v in valeurs])[::-1], textposition="outside", cliponaxis=False,
        hovertemplate=survol + "<extra></extra>",
    ))
    figure.update_xaxes(title_text=titre_x, range=[0, max(valeurs) * 1.5])
    figure.update_yaxes(automargin=True, showgrid=False)
    return _style(figure, hauteur_ligne * len(noms) + 70, {"l": 8, "r": 20, "t": 6, "b": 52})


def entonnoir(etapes: list[tuple[str, int]]) -> go.Figure:
    noms, valeurs = [e[0] for e in etapes], [e[1] for e in etapes]
    couleurs = [BLEU_CLAIR] + [BLEU] * (len(etapes) - 2) + [BLEU_FONCE]
    textes = [fr_entier(valeurs[0])] + [
        f"{fr_entier(v)}  (−{fr_entier(valeurs[i] - v)})" for i, v in enumerate(valeurs[1:])]
    return barres_horizontales(noms, valeurs, couleurs, "Nombre d'annonces", textes, 52, "%{y} : %{x} annonces")


def barres_groupees_types(df: pd.DataFrame, x: str, y: str, titre_x: str, titre_y: str, horizontal: bool = False,
                          hauteur: int = 360) -> go.Figure:
    """Une série par type de bien (condo en émeraude, townhouse en ambre)."""
    figure = go.Figure()
    for typ in ["condos", "townhouses"]:
        sel = df[df.property_type == typ]
        if sel.empty:
            continue
        figure.add_trace(go.Bar(
            x=sel[y] if horizontal else sel[x], y=sel[x] if horizontal else sel[y],
            orientation="h" if horizontal else "v", name=LIBELLES[typ],
            marker={"color": COULEUR_TYPE[typ], "cornerradius": 4},
            hovertemplate=f"{LIBELLES[typ]} · %{{{'y' if horizontal else 'x'}}} : %{{{'x' if horizontal else 'y'}}}<extra></extra>",
        ))
    figure.update_layout(barmode="group", bargap=0.25)
    figure.update_xaxes(title_text=titre_x, type="category" if not horizontal else "-")
    figure.update_yaxes(title_text=titre_y, automargin=True)
    return _style(figure, hauteur, {"l": 8, "r": 10, "t": 40, "b": 52}, legende=True)


def histogramme_prix(df: pd.DataFrame, log: bool) -> go.Figure:
    figure = go.Figure()
    for typ in ["condos", "townhouses"]:
        v = df.loc[df.property_type == typ, "price"]
        if v.empty:
            continue
        figure.add_trace(go.Histogram(
            x=np.log10(v) if log else v / 1000, name=LIBELLES[typ], marker={"color": COULEUR_TYPE[typ]},
            opacity=0.62, nbinsx=35,
            hovertemplate=f"{LIBELLES[typ]}<br>%{{y}} annonces<extra></extra>",
        ))
    figure.update_layout(barmode="overlay", bargap=0.03)
    if log:
        ticks = [3e5, 5e5, 1e6, 2e6, 3e6]
        figure.update_xaxes(title_text="Prix demandé (échelle logarithmique)", tickvals=np.log10(ticks),
                            ticktext=["300 k$", "500 k$", "1 M$", "2 M$", "3 M$"])
    else:
        figure.update_xaxes(title_text="Prix demandé (milliers de $)", ticksuffix=" k$")
    figure.update_yaxes(title_text="Nombre d'annonces")
    return _style(figure, 360, {"l": 70, "r": 10, "t": 40, "b": 56}, legende=True)


def nuage_prix_surface(df: pd.DataFrame) -> go.Figure:
    figure = go.Figure()
    for typ in ["condos", "townhouses"]:
        sel = df[df.property_type == typ]
        if sel.empty:
            continue
        figure.add_trace(go.Scatter(
            x=sel.sqft, y=sel.price, mode="markers", name=LIBELLES[typ],
            marker={"size": 8, "color": COULEUR_TYPE[typ], "opacity": 0.55, "line": {"color": "#FFFFFF", "width": 0.6}},
            customdata=np.c_[sel.address.fillna("Adresse masquée"), sel.city, sel.beds.fillna(-1), sel.baths.fillna(-1)],
            hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]}<br>%{y:,.0f} $ · %{x:,.0f} sq ft"
                          "<br>%{customdata[2]} ch. · %{customdata[3]} sdb<extra></extra>",
        ))
    figure.update_xaxes(type="log", title_text="Surface (sq ft, échelle log)")
    figure.update_xaxes(tickvals=[500, 750, 1000, 1500, 2000, 3000])
    figure.update_yaxes(type="log", title_text="Prix demandé ($, échelle log)", tickvals=TICKS_PRIX, ticktext=TEXTES_PRIX)
    return _style(figure, 430, {"l": 90, "r": 10, "t": 40, "b": 60}, legende=True)


def boites_prix_sqft(df: pd.DataFrame) -> go.Figure:
    ordre = df.groupby("city").price_sqft.median().sort_values(ascending=False).index.tolist()
    figure = go.Figure()
    for typ in ["condos", "townhouses"]:
        sel = df[df.property_type == typ]
        if sel.empty:
            continue
        figure.add_trace(go.Box(
            x=sel.city, y=sel.price_sqft, name=LIBELLES[typ], marker={"color": COULEUR_TYPE[typ], "size": 4},
            line={"width": 1.6}, boxpoints="outliers",
            hovertemplate=f"{LIBELLES[typ]} · %{{x}}<br>%{{y:,.0f}} $/sq ft<extra></extra>",
        ))
    figure.update_layout(boxmode="group")
    figure.update_xaxes(categoryorder="array", categoryarray=ordre)
    figure.update_yaxes(title_text="Prix par pied carré ($)")
    return _style(figure, 400, {"l": 70, "r": 10, "t": 40, "b": 40}, legende=True)


def matrice_correlation(cm: pd.DataFrame) -> go.Figure:
    noms = list(cm.columns)
    figure = go.Figure(go.Heatmap(
        z=cm.values, x=noms, y=noms, zmin=-1, zmax=1, showscale=False, xgap=3, ygap=3,
        colorscale=[[0, ROUGE], [0.5, "#FFFFFF"], [1, BLEU_FONCE]],
        hovertemplate="%{y} · %{x}<br>ρ = %{z:.2f}<extra></extra>",
    ))
    for i, a in enumerate(noms):
        for j, b in enumerate(noms):
            v = cm.iloc[i, j]
            figure.add_annotation(x=b, y=a, text=fr_nombre(v, 2), showarrow=False,
                                  font={"size": 16, "color": "#FFFFFF" if abs(v) > 0.6 else ENCRE})
    figure.update_xaxes(showgrid=False, tickangle=0)
    figure.update_yaxes(autorange="reversed", showgrid=False, automargin=True)
    return _style(figure, 380, {"l": 8, "r": 8, "t": 8, "b": 40})


def points_modeles(cv: pd.DataFrame, plis: pd.DataFrame, retenu: str) -> go.Figure:
    """MAPE moyenne en validation croisée (gros point) et MAPE de chaque pli (petits points)."""
    cv = cv.sort_values("MAPE_%", ascending=False).reset_index(drop=True)
    pos = {m: i for i, m in enumerate(cv.modele)}
    figure = go.Figure()
    figure.add_trace(go.Scatter(
        x=plis["MAPE_%"], y=plis.modele.map(pos) + np.random.default_rng(0).uniform(-0.12, 0.12, len(plis)),
        mode="markers", marker={"size": 7, "color": GRIS, "opacity": 0.7},
        customdata=np.c_[plis.modele.map(NOMS_MODELES), plis.pli],
        hovertemplate="%{customdata[0]} · pli %{customdata[1]}<br>MAPE : %{x:.1f} %<extra></extra>",
    ))
    figure.add_trace(go.Scatter(
        x=cv["MAPE_%"], y=list(range(len(cv))), mode="markers",
        marker={"size": 17, "color": [BLEU_FONCE if m == retenu else (ORANGE if m.startswith("Baseline") else BLEU_CLAIR)
                                      for m in cv.modele], "line": {"color": "#FFFFFF", "width": 2}},
        error_x={"type": "data", "array": cv.MAPE_ecart_type, "color": SECONDAIRE, "thickness": 1.5, "width": 4},
        customdata=np.c_[cv.modele.map(NOMS_MODELES), cv.MAPE_ecart_type],
        hovertemplate="<b>%{customdata[0]}</b><br>MAPE moyenne : %{x:.2f} %<br>Écart-type entre plis : %{customdata[1]:.2f}<extra></extra>",
    ))
    for i, m in enumerate(cv.modele):
        suffixe = " (retenu)" if m == retenu else ""
        figure.add_annotation(x=0, y=i + 0.3, xanchor="left", yanchor="bottom", showarrow=False, bgcolor="#FFFFFF",
                              text=f"<b>{escape(NOMS_MODELES.get(m, m))}</b>{suffixe}  {fr_pct(cv['MAPE_%'][i])}",
                              font={"size": TAILLE_MIN, "color": ENCRE})
    figure.update_xaxes(range=[0, plis["MAPE_%"].max() * 1.08], ticksuffix=" %", title_text="MAPE en validation croisée (plus bas = meilleur)")
    figure.update_yaxes(visible=False, range=[-0.45, len(cv) - 0.1])
    return _style(figure, 72 * len(cv) + 70, {"l": 8, "r": 12, "t": 4, "b": 58})


def predit_contre_reel(p: pd.DataFrame) -> go.Figure:
    lim = [min(p.reel.min(), p.predit.min()) * 0.9, max(p.reel.max(), p.predit.max()) * 1.1]
    figure = go.Figure()
    figure.add_trace(go.Scatter(x=lim, y=lim, mode="lines", line={"color": GRIS, "dash": "dash", "width": 2},
                                name="Prédiction parfaite", hoverinfo="skip"))
    for typ in ["condos", "townhouses"]:
        sel = p[p.property_type == typ]
        figure.add_trace(go.Scatter(
            x=sel.reel, y=sel.predit, mode="markers", name=LIBELLES[typ],
            marker={"size": 9, "color": COULEUR_TYPE[typ], "opacity": 0.65, "line": {"color": "#FFFFFF", "width": 0.6}},
            customdata=np.c_[sel.address.fillna("Adresse masquée"), sel.city, sel["erreur_%"]],
            hovertemplate="<b>%{customdata[0]}</b> (%{customdata[1]})<br>Réel : %{x:,.0f} $<br>Prédit : %{y:,.0f} $"
                          "<br>Erreur : %{customdata[2]:.1f} %<extra></extra>",
        ))
    ticks = dict(tickvals=TICKS_PRIX, ticktext=TEXTES_PRIX)
    figure.update_xaxes(type="log", range=np.log10(lim), title_text="Prix demandé réel ($)", **ticks)
    figure.update_yaxes(type="log", range=np.log10(lim), title_text="Prix prédit ($)", **ticks)
    return _style(figure, 430, {"l": 90, "r": 10, "t": 40, "b": 60}, legende=True)


def histogramme_erreurs(erreurs: pd.Series) -> go.Figure:
    figure = go.Figure(go.Histogram(
        x=erreurs, xbins={"size": 5}, marker={"color": BLEU, "line": {"color": "#FFFFFF", "width": 1}},
        hovertemplate="Erreur de %{x} %<br>%{y} annonces<extra></extra>",
    ))
    figure.add_vline(x=0, line_color=SECONDAIRE, line_width=1.5)
    figure.update_xaxes(title_text="Erreur relative (− : sous-estimé, + : surestimé)", ticksuffix=" %")
    figure.update_yaxes(title_text="Annonces")
    return _style(figure, 430, {"l": 70, "r": 10, "t": 10, "b": 60})


def barres_effets(df: pd.DataFrame) -> go.Figure:
    """Effet (%) des variables catégorielles, vert si positif, rouge si négatif."""
    df = df.sort_values("effet")
    figure = go.Figure(go.Bar(
        x=df.effet, y=df.variable, orientation="h",
        marker={"color": [VERT if e > 0 else ROUGE for e in df.effet], "cornerradius": 3},
        text=[fr_ecart(e).replace(" pt", " %") for e in df.effet], textposition="outside", cliponaxis=False,
        hovertemplate="<b>%{y}</b><br>Effet sur le prix : %{x:+.1f} %<extra></extra>",
    ))
    borne = df.effet.abs().max() * 1.45
    figure.add_vline(x=0, line_color=SECONDAIRE, line_width=1)
    figure.update_xaxes(range=[-borne, borne], ticksuffix=" %", title_text="Effet sur le prix")
    figure.update_yaxes(automargin=True, showgrid=False)
    return _style(figure, 30 * len(df) + 80, {"l": 8, "r": 12, "t": 6, "b": 58})


def nuage_estimation(points: pd.DataFrame, zip_code: str, sqft: float, prix: float, bas: float, haut: float) -> go.Figure:
    figure = go.Figure()
    for meme, nom, couleur, opacite in ((False, "Autres codes postaux", BLEU_CLAIR, 0.35),
                                        (True, "Même code postal", BLEU_FONCE, 0.9)):
        sel = points[(points.zip == str(zip_code)) == meme]
        figure.add_trace(go.Scatter(
            x=sel.sqft, y=sel.price, mode="markers", name=nom,
            marker={"size": 8, "color": couleur, "opacity": opacite, "line": {"color": "#FFFFFF", "width": 0.6}},
            customdata=np.c_[sel.address.fillna("Adresse masquée"), sel.zip],
            hovertemplate="<b>%{customdata[0]}</b> (%{customdata[1]})<br>%{y:,.0f} $ · %{x:,.0f} sq ft<extra></extra>",
        ))
    figure.add_trace(go.Scatter(
        x=[sqft], y=[prix], mode="markers", name="Votre bien",
        marker={"size": 18, "color": ROUGE, "symbol": "diamond", "line": {"color": "#FFFFFF", "width": 2}},
        error_y={"type": "data", "symmetric": False, "array": [haut - prix], "arrayminus": [prix - bas],
                 "color": ROUGE, "thickness": 3, "width": 10},
        hovertemplate=f"<b>Votre bien</b><br>{usd(prix)}<br>Fourchette : {usd(bas)} – {usd(haut)}<extra></extra>",
    ))
    figure.update_xaxes(title_text="Surface (sq ft)")
    figure.update_yaxes(title_text="Prix demandé ($)", tickformat="~s", ticksuffix=" $")
    return _style(figure, 430, {"l": 90, "r": 10, "t": 40, "b": 56}, legende=True)
